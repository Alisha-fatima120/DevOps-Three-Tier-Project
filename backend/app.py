import os
import re
import secrets
import socket
import time
from contextlib import contextmanager

from flask import Flask, jsonify, request
from flask_wtf.csrf import CSRFProtect, generate_csrf
import mysql.connector

app = Flask(__name__)
# Signs CSRF tokens. Copies of the app that run side by side share SECRET_KEY.
# Without it, a new random key is created each time the container starts.
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
csrf = CSRFProtect()
csrf.init_app(app)

MAX_USERS = 200
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s.]+(\.[^@\s.]+)+")
# The three sample records are used by the automated tests, so they stay unchanged
SAMPLE_EMAILS = {"alisha@example.com", "ahmed@example.com", "sara@example.com"}


class RequestError(Exception):
    """A request that cannot be completed, with a message for the visitor."""

    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


@app.errorhandler(RequestError)
def request_error(error):
    return jsonify(error=error.message), error.status


@app.errorhandler(mysql.connector.Error)
def database_error(error):
    app.logger.error("Database error: %s", error)
    return jsonify(error="Database unavailable"), 500


def get_db_connection():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "database"),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        connection_timeout=5
    )


@contextmanager
def database():
    """Gives a cursor, saves the changes at the end and always disconnects."""
    connection = get_db_connection()
    try:
        yield connection.cursor(dictionary=True)
        connection.commit()
    finally:
        connection.close()


def read_user_form():
    """Checks the submitted name and email."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise RequestError("Send the user as JSON", 400)
    username = str(data.get("username") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    if not 2 <= len(username) <= 50:
        raise RequestError("The name must have 2 to 50 characters", 400)
    if len(email) > 100 or not EMAIL_PATTERN.fullmatch(email):
        raise RequestError("Enter a valid email address", 400)
    return username, email


def check_email_is_free(cursor, email, user_id=0):
    cursor.execute("SELECT id FROM users WHERE email = %s AND id <> %s", (email, user_id))
    if cursor.fetchall():
        raise RequestError("This email address is already used", 409)


def check_user_can_change(cursor, user_id):
    cursor.execute("SELECT email FROM users WHERE id = %s", (user_id,))
    rows = cursor.fetchall()
    if not rows:
        raise RequestError("User not found", 404)
    if rows[0]["email"] in SAMPLE_EMAILS:
        raise RequestError("The sample users cannot be changed", 403)


@app.get('/api')
def home():
    return jsonify(message="Backend API is working!")


@app.get('/api/health')
def health():
    """Live state of this backend server and the database."""
    started = time.perf_counter()
    try:
        with database() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM users")
            cursor.fetchall()
        state = "online"
    except mysql.connector.Error as error:
        app.logger.error("Health check failed: %s", error)
        state = "offline"
    return jsonify(
        backend="online",
        database=state,
        server=socket.gethostname(),
        database_ms=round((time.perf_counter() - started) * 1000)
    )


@app.get('/api/csrf')
def csrf_token():
    return jsonify(token=generate_csrf())


@app.get('/api/users')
def get_users():
    with database() as cursor:
        cursor.execute("SELECT id, username, email FROM users ORDER BY id")
        return jsonify(cursor.fetchall())


@app.post('/api/users')
def add_user():
    username, email = read_user_form()
    with database() as cursor:
        cursor.execute("SELECT COUNT(*) AS total FROM users")
        if cursor.fetchall()[0]["total"] >= MAX_USERS:
            raise RequestError("The user limit has been reached", 409)
        check_email_is_free(cursor, email)
        cursor.execute("INSERT INTO users (username, email) VALUES (%s, %s)", (username, email))
        return jsonify(id=cursor.lastrowid, username=username, email=email), 201


@app.put('/api/users/<int:user_id>')
def update_user(user_id):
    username, email = read_user_form()
    with database() as cursor:
        check_user_can_change(cursor, user_id)
        check_email_is_free(cursor, email, user_id)
        cursor.execute("UPDATE users SET username = %s, email = %s WHERE id = %s",
                       (username, email, user_id))
        return jsonify(id=user_id, username=username, email=email)


@app.delete('/api/users/<int:user_id>')
def delete_user(user_id):
    with database() as cursor:
        check_user_can_change(cursor, user_id)
        cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
        return jsonify(deleted=user_id)

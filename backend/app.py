import os
import secrets

from flask import Flask, jsonify
from flask_wtf.csrf import CSRFProtect
import mysql.connector

app = Flask(__name__)
# Signs CSRF tokens. A new random key is created each time the container starts.
app.config['SECRET_KEY'] = secrets.token_hex(32)
csrf = CSRFProtect()
csrf.init_app(app)

def get_db_connection():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "database"),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"]
    )

@app.route('/api')
def home():
    return jsonify(message="Backend API is working!")

@app.route('/api/users')
def get_users():
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT * FROM users")
        users = cursor.fetchall()

        cursor.close()
        connection.close()

        return jsonify(users)

    except Exception as error:
        return jsonify(error=str(error)), 500

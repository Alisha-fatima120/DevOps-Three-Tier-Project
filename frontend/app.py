import os
import secrets

from flask import Flask, render_template, jsonify, request
from flask_wtf.csrf import CSRFProtect
import requests

app = Flask(__name__)
# Signs CSRF tokens. Copies of the app that run side by side share SECRET_KEY.
# Without it, a new random key is created each time the container starts.
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config['SESSION_COOKIE_SAMESITE'] = "Lax"
csrf = CSRFProtect()
csrf.init_app(app)

BACKEND = 'http://backend/api'
TIMEOUT = 8


@app.errorhandler(requests.RequestException)
def backend_unavailable(error):
    app.logger.error("Backend request failed: %s", error)
    return jsonify(error="Backend unavailable"), 503


def read(path):
    response = requests.get(f'{BACKEND}/{path}', timeout=TIMEOUT)
    return jsonify(response.json()), response.status_code


def change(method, path, data=None):
    """Sends a change to the backend together with a CSRF token from the backend."""
    with requests.Session() as session:
        token = session.get(f'{BACKEND}/csrf', timeout=TIMEOUT).json()["token"]
        response = session.request(method, f'{BACKEND}/{path}', json=data,
                                   headers={"X-CSRFToken": token}, timeout=TIMEOUT)
        return jsonify(response.json()), response.status_code


@app.get('/')
def home():
    return render_template('index.html')


@app.get('/api/health')
def health():
    return read('health')


@app.get('/api/users')
def users():
    return read('users')


@app.post('/api/users')
def add_user():
    return change('POST', 'users', request.get_json(silent=True))


@app.put('/api/users/<int:user_id>')
def update_user(user_id):
    return change('PUT', f'users/{user_id}', request.get_json(silent=True))


@app.delete('/api/users/<int:user_id>')
def delete_user(user_id):
    return change('DELETE', f'users/{user_id}')

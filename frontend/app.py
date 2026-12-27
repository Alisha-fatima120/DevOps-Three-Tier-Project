import secrets

from flask import Flask, render_template, jsonify
from flask_wtf.csrf import CSRFProtect
import requests

app = Flask(__name__)
# Signs CSRF tokens. A new random key is created each time the container starts.
app.config['SECRET_KEY'] = secrets.token_hex(32)
csrf = CSRFProtect()
csrf.init_app(app)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/users')
def users():
    try:
        response = requests.get(
            'http://backend/api/users',
            timeout=5
        )
        return jsonify(response.json()), response.status_code

    except requests.RequestException:
        return jsonify(error="Backend unavailable"), 503


from flask import Flask, render_template, jsonify
import requests

app = Flask(__name__)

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

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)

import json
import os
import secrets
from datetime import date
from pathlib import Path

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect
import requests

app = Flask(__name__)
# Signs the visitor's cart and CSRF tokens. Copies of the app that run side by side
# share SECRET_KEY. Without it, a new random key is created when the container starts.
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config['SESSION_COOKIE_SAMESITE'] = "Lax"
csrf = CSRFProtect()
csrf.init_app(app)

BACKEND = 'http://backend/api'
TIMEOUT = 8

CATALOG = json.loads((Path(__file__).parent / 'catalog.json').read_text(encoding='utf-8'))
CATEGORIES = CATALOG['categories']
PRODUCTS = {product['slug']: product for product in CATALOG['products']}
SORTING = {
    'popular': ('Most popular', lambda product: not product['popular']),
    'low': ('Price: low to high', lambda product: product['price']),
    'high': ('Price: high to low', lambda product: -product['price']),
    'name': ('Name', lambda product: product['name']),
}
MAX_QUANTITY = 10
DELIVERY = 200
FREE_DELIVERY_FROM = 3000


# ---------- Backend API ----------

@app.errorhandler(requests.RequestException)
def backend_unavailable(error):
    app.logger.error("Backend request failed: %s", error)
    return jsonify(error="Backend unavailable"), 503


def read(path):
    response = requests.get(f'{BACKEND}/{path}', timeout=TIMEOUT)
    return jsonify(response.json()), response.status_code


def send(method, path, data=None):
    """Sends a change to the backend together with a CSRF token from the backend."""
    with requests.Session() as connection:
        token = connection.get(f'{BACKEND}/csrf', timeout=TIMEOUT).json()["token"]
        response = connection.request(method, f'{BACKEND}/{path}', json=data,
                                      headers={"X-CSRFToken": token}, timeout=TIMEOUT)
        return response.json(), response.status_code


def change(method, path, data=None):
    result, status = send(method, path, data)
    return jsonify(result), status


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


# ---------- Store ----------

@app.template_filter('rupees')
def rupees(amount):
    return f'Rs {amount:,}'


def cart_lines():
    """The products in the visitor's cart, with quantity and total."""
    return [{'product': PRODUCTS[slug], 'quantity': quantity, 'total': PRODUCTS[slug]['price'] * quantity}
            for slug, quantity in session.get('cart', {}).items() if slug in PRODUCTS]


def cart_totals(lines):
    subtotal = sum(line['total'] for line in lines)
    delivery = 0 if subtotal >= FREE_DELIVERY_FROM else DELIVERY
    return {'subtotal': subtotal, 'delivery': delivery, 'total': subtotal + delivery}


@app.context_processor
def shared_values():
    return {
        'categories': CATEGORIES,
        'cart_count': sum(session.get('cart', {}).values()),
        'customer': session.get('customer'),
        'free_delivery_from': FREE_DELIVERY_FROM,
        'delivery_price': DELIVERY,
    }


@app.get('/')
def home():
    popular = [product for product in PRODUCTS.values() if product['popular']]
    return render_template('home.html', popular=popular, products=PRODUCTS)


@app.get('/shop')
def shop():
    category = request.args.get('category', '')
    search = request.args.get('q', '').strip()[:50]
    sort = request.args.get('sort', 'popular')
    if category and category not in CATEGORIES:
        abort(404)
    if sort not in SORTING:
        sort = 'popular'
    words = search.lower().split()
    found = [product for product in PRODUCTS.values()
             if category in ('', product['category'])
             and all(word in f"{product['name']} {product['text']}".lower() for word in words)]
    return render_template('shop.html', products=sorted(found, key=SORTING[sort][1]),
                           category=category, search=search, sort=sort, sorting=SORTING)


@app.get('/product/<slug>')
def product_page(slug):
    product = PRODUCTS.get(slug) or abort(404)
    related = [other for other in PRODUCTS.values()
               if other['category'] == product['category'] and other is not product]
    return render_template('product.html', product=product, related=related[:4], max_quantity=MAX_QUANTITY)


@app.get('/cart')
def cart():
    lines = cart_lines()
    return render_template('cart.html', lines=lines, totals=cart_totals(lines), max_quantity=MAX_QUANTITY)


def read_quantity():
    return min(max(request.form.get('quantity', 1, type=int), 0), MAX_QUANTITY)


@app.post('/cart/add/<slug>')
def add_to_cart(slug):
    product = PRODUCTS.get(slug) or abort(404)
    items = session.get('cart', {})
    items[slug] = min(items.get(slug, 0) + max(read_quantity(), 1), MAX_QUANTITY)
    session['cart'] = items
    flash(f"{product['name']} is in your cart.")
    return redirect(url_for('cart'))


@app.post('/cart/change/<slug>')
def change_cart(slug):
    items = session.get('cart', {})
    quantity = read_quantity()
    if quantity:
        items[slug] = quantity
    else:
        items.pop(slug, None)
    session['cart'] = {key: value for key, value in items.items() if key in PRODUCTS}
    return redirect(url_for('cart'))


def save_customer(form):
    """Saves a new customer in the database. Returns an error message, or None."""
    data = {'username': form.get('name', '').strip(), 'email': form.get('email', '').strip().lower()}
    try:
        result, status = send('POST', 'users', data)
    except requests.RequestException as error:
        app.logger.error("The customer could not be saved: %s", error)
        return "Accounts are not available right now. Try again in a minute."
    if status != 201:
        return result.get('error', 'The account could not be created')
    session['customer'] = {'name': result['username'], 'email': result['email']}
    return None


@app.route('/account', methods=['GET', 'POST'])
def account():
    error = None
    if request.method == 'POST':
        error = save_customer(request.form)
        if error is None:
            flash("Your account is ready.")
            return redirect(url_for('checkout' if session.get('cart') else 'account'))
    return render_template('account.html', error=error, form=request.form,
                           orders=session.get('orders', [])), 400 if error else 200


@app.post('/account/leave')
def leave_account():
    session.pop('customer', None)
    flash("You have left your account on this device.")
    return redirect(url_for('home'))


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    lines = cart_lines()
    if not lines:
        return redirect(url_for('cart'))
    if 'customer' not in session:
        flash("Create an account first, then place your order.")
        return redirect(url_for('account'))
    totals = cart_totals(lines)
    if request.method == 'GET':
        return render_template('checkout.html', lines=lines, totals=totals)
    order = {
        'number': secrets.token_hex(3).upper(),
        'date': date.today().strftime('%d %B %Y'),
        'items': {line['product']['slug']: line['quantity'] for line in lines},
        'total': totals['total'],
    }
    # The browser keeps the last five orders, because a cookie holds only 4 KB
    session['orders'] = [order, *session.get('orders', [])][:5]
    session.pop('cart')
    return redirect(url_for('order_page', number=order['number']))


@app.get('/order/<number>')
def order_page(number):
    for order in session.get('orders', []):
        if order['number'] == number:
            return render_template('order.html', order=order, products=PRODUCTS)
    return abort(404)


@app.get('/about')
def about():
    return render_template('about.html')


@app.get('/help')
def help_page():
    return render_template('help.html')


@app.get('/admin')
def admin():
    return render_template('index.html')


@app.errorhandler(404)
def not_found(error):
    if request.path.startswith('/api/'):
        return jsonify(error="Not found"), 404
    app.logger.info("Page not found: %s", error)
    return render_template('404.html'), 404

from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
from extensions import db
from flask_wtf.csrf import CSRFProtect

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///workshop.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev_key'
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static/uploads')

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

csrf = CSRFProtect(app)
db.init_app(app)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

with app.app_context():
    from models import Client, Product, Service, Order, OrderItem, OrderImage
    db.create_all()

@app.route('/')
def index():
    return render_template('index.html')

# Clients
@app.route('/clients')
def list_clients():
    clients = Client.query.all()
    return render_template('clients/list.html', clients=clients)

@app.route('/clients/new', methods=['GET', 'POST'])
def create_client():
    if request.method == 'POST':
        client = Client(
            name=request.form['name'],
            phone=request.form['phone'],
            email=request.form['email'],
            address=request.form['address']
        )
        db.session.add(client)
        db.session.commit()
        flash('Cliente creado exitosamente', 'success')
        return redirect(url_for('list_clients'))
    return render_template('clients/form.html', client=None)

@app.route('/clients/<int:id>/edit', methods=['GET', 'POST'])
def edit_client(id):
    client = Client.query.get_or_404(id)
    if request.method == 'POST':
        client.name = request.form['name']
        client.phone = request.form['phone']
        client.email = request.form['email']
        client.address = request.form['address']
        db.session.commit()
        flash('Cliente actualizado', 'success')
        return redirect(url_for('list_clients'))
    return render_template('clients/form.html', client=client)

@app.route('/clients/<int:id>/delete')
def delete_client(id):
    client = Client.query.get_or_404(id)
    db.session.delete(client)
    db.session.commit()
    flash('Cliente eliminado', 'success')
    return redirect(url_for('list_clients'))

# Products
@app.route('/products')
def list_products():
    products = Product.query.all()
    return render_template('products/list.html', products=products)

@app.route('/products/new', methods=['GET', 'POST'])
def create_product():
    if request.method == 'POST':
        product = Product(
            name=request.form['name'],
            description=request.form['description'],
            price=float(request.form['price']) if request.form['price'] else 0.0
        )
        db.session.add(product)
        db.session.commit()
        flash('Producto creado', 'success')
        return redirect(url_for('list_products'))
    return render_template('products/form.html', product=None)

@app.route('/products/<int:id>/edit', methods=['GET', 'POST'])
def edit_product(id):
    product = Product.query.get_or_404(id)
    if request.method == 'POST':
        product.name = request.form['name']
        product.description = request.form['description']
        product.price = float(request.form['price']) if request.form['price'] else 0.0
        db.session.commit()
        flash('Producto actualizado', 'success')
        return redirect(url_for('list_products'))
    return render_template('products/form.html', product=product)

@app.route('/products/<int:id>/delete')
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    flash('Producto eliminado', 'success')
    return redirect(url_for('list_products'))

# Services
@app.route('/services')
def list_services():
    services = Service.query.all()
    return render_template('services/list.html', services=services)

@app.route('/services/new', methods=['GET', 'POST'])
def create_service():
    if request.method == 'POST':
        service = Service(
            name=request.form['name'],
            description=request.form['description'],
            price=float(request.form['price']) if request.form['price'] else 0.0
        )
        db.session.add(service)
        db.session.commit()
        flash('Servicio creado', 'success')
        return redirect(url_for('list_services'))
    return render_template('services/form.html', service=None)

@app.route('/services/<int:id>/edit', methods=['GET', 'POST'])
def edit_service(id):
    service = Service.query.get_or_404(id)
    if request.method == 'POST':
        service.name = request.form['name']
        service.description = request.form['description']
        service.price = float(request.form['price']) if request.form['price'] else 0.0
        db.session.commit()
        flash('Servicio actualizado', 'success')
        return redirect(url_for('list_services'))
    return render_template('services/form.html', service=service)

@app.route('/services/<int:id>/delete')
def delete_service(id):
    service = Service.query.get_or_404(id)
    db.session.delete(service)
    db.session.commit()
    flash('Servicio eliminado', 'success')
    return redirect(url_for('list_services'))

# Orders
@app.route('/orders')
def list_orders():
    orders = Order.query.all()
    return render_template('orders/list.html', orders=orders)

@app.route('/orders/new', methods=['GET', 'POST'])
def create_order():
    if request.method == 'POST':
        client_id = request.form['client_id']
        order = Order(client_id=client_id)
        db.session.add(order)
        db.session.flush() # Get ID

        # Process Items
        items_data = {}
        for key, value in request.form.items():
            if key.startswith('items-'):
                parts = key.split('-')
                row_id = parts[1]
                field = parts[2]
                if row_id not in items_data:
                    items_data[row_id] = {}
                items_data[row_id][field] = value

        total = 0
        for row_id, item_info in items_data.items():
            item_type = item_info.get('type')
            item_id = int(item_info.get('id'))
            quantity = int(item_info.get('quantity', 1))

            name = ""
            price = 0.0

            if item_type == 'product':
                prod = Product.query.get(item_id)
                if prod:
                    name = prod.name
                    price = prod.price
            elif item_type == 'service':
                serv = Service.query.get(item_id)
                if serv:
                    name = serv.name
                    price = serv.price

            order_item = OrderItem(
                order_id=order.id,
                item_type=item_type,
                item_id=item_id,
                name=name,
                price=price,
                quantity=quantity
            )
            db.session.add(order_item)
            total += price * quantity

        order.total = total

        # Process Images
        files = request.files.getlist('images')
        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = int(datetime.now().timestamp())
                filename = f"{timestamp}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

                order_image = OrderImage(
                    order_id=order.id,
                    filepath=f"uploads/{filename}"
                )
                db.session.add(order_image)

        db.session.commit()
        flash('Orden creada exitosamente', 'success')
        return redirect(url_for('list_orders'))

    clients = Client.query.all()

    # Serialize for JS
    products = [{'id': p.id, 'name': p.name, 'price': p.price} for p in Product.query.all()]
    services = [{'id': s.id, 'name': s.name, 'price': s.price} for s in Service.query.all()]

    return render_template('orders/create.html', clients=clients, products=products, services=services)

@app.route('/orders/<int:id>')
def view_order(id):
    order = Order.query.get_or_404(id)
    return render_template('orders/detail.html', order=order)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3000, debug=True)

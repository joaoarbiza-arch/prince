import unittest
from app import app, db
from models import Client, Product, Service, Order
from io import BytesIO
import os

class OrderTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        # Use a temporary upload folder for tests
        app.config['UPLOAD_FOLDER'] = 'static/test_uploads'
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

        self.app = app.test_client()
        with app.app_context():
            db.create_all()
            # Create dummy data
            c = Client(name="Test Client", phone="123")
            p = Product(name="Test Product", price=10.0)
            s = Service(name="Test Service", price=20.0)
            db.session.add_all([c, p, s])
            db.session.commit()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()
        # Clean up test uploads
        import shutil
        if os.path.exists(app.config['UPLOAD_FOLDER']):
            shutil.rmtree(app.config['UPLOAD_FOLDER'])

    def test_create_order(self):
        data = {
            'client_id': 1,
            'items-0-type': 'product',
            'items-0-id': 1,
            'items-0-quantity': 2,
            'images': (BytesIO(b'my file contents'), 'test.jpg')
        }
        response = self.app.post('/orders/new', data=data, follow_redirects=False, content_type='multipart/form-data')
        self.assertEqual(response.status_code, 302)

        with app.app_context():
            order = Order.query.first()
            self.assertIsNotNone(order)
            self.assertEqual(order.client_id, 1)
            self.assertEqual(len(order.items), 1)
            self.assertEqual(order.items[0].price, 10.0)
            self.assertEqual(order.total, 20.0)
            self.assertEqual(len(order.images), 1)
            self.assertIn('test.jpg', order.images[0].filepath)

    def test_view_order(self):
        with app.app_context():
            # Create order first
            c = Client.query.first()
            order = Order(client_id=c.id, total=100.0)
            db.session.add(order)
            db.session.commit()
            order_id = order.id

        response = self.app.get(f'/orders/{order_id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Detalle de Orden', response.data)

        response = self.app.get('/orders')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Ordenes', response.data)

    def test_upload_bad_file(self):
        with app.app_context():
            c = Client.query.first()
            client_id = c.id

        data = {
            'client_id': client_id,
            'images': (BytesIO(b'bad file'), 'test.exe')
        }
        response = self.app.post('/orders/new', data=data, follow_redirects=False, content_type='multipart/form-data')
        self.assertEqual(response.status_code, 302)

        with app.app_context():
            order = Order.query.order_by(Order.id.desc()).first()
            # Image should NOT be added
            self.assertEqual(len(order.images), 0)

if __name__ == '__main__':
    unittest.main()

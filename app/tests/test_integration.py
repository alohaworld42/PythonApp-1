import unittest
from unittest import mock
from app import create_app, db
from app.models import User, Product
from flask import url_for

class IntegrationTestCase(unittest.TestCase):
    def setUp(self):
        # Config must be passed in, otherwise tearDown drops the real database.
        self.app = create_app({
            'TESTING': True,
            'WTF_CSRF_ENABLED': False,
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_register_login(self):
        # Test user registration
        response = self.client.post('/register', data={
            'email': 'test@example.com',
            'password': 'password',
            'confirm_password': 'password'
        })
        self.assertEqual(response.status_code, 302)  # Redirect to dashboard

        # Test user login
        response = self.client.post('/login', data={
            'email': 'test@example.com',
            'password': 'password'
        })
        self.assertEqual(response.status_code, 302)  # Redirect to dashboard

    def test_fetch_shopify(self):
        self.test_register_login()
        with mock.patch('app.routes.data_integration.fetch_products_from_shopify',
                        return_value=[{'title': 'A', 'images': []}]):
            response = self.client.get('/fetch_shopify')
        self.assertEqual(response.status_code, 200)

    def test_fetch_woocommerce(self):
        self.test_register_login()
        with mock.patch('app.routes.data_integration.fetch_products_from_woocommerce',
                        return_value=[{'name': 'A', 'images': []}]):
            response = self.client.get('/fetch_woocommerce')
        self.assertEqual(response.status_code, 200)

    def test_fetch_magento(self):
        self.test_register_login()
        with mock.patch('app.routes.data_integration.fetch_products_from_magento',
                        return_value=[{'name': 'A'}]):
            response = self.client.get('/fetch_magento')
        self.assertEqual(response.status_code, 200)

if __name__ == '__main__':
    unittest.main()

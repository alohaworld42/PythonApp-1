"""Isolated memory SQLite + synthetic provider fixtures; no real API or DB."""
import re
import unittest
from unittest.mock import patch
from werkzeug.security import check_password_hash
from app import create_app, db
from app.models import User, Product

class IntegrationTestCase(unittest.TestCase):
    def setUp(self):
        self.payload = {
            'shopify':[{'id':11,'title':'Fixture Shopify','body_html':'<script>synthetic</script>','images':[]}],
            'woocommerce':[{'id':11,'name':'Fixture Woo','description':'test','images':[]}],
            'magento':[{'id':'sku-test','name':'Fixture Magento','custom_attributes':[{'attribute_code':'description','value':'hello'}]}],
        }
        self.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
            'SECRET_KEY':'synthetic-only-testing-key',
            'PRODUCT_IMPORTERS':{k:lambda k=k:self.payload[k] for k in self.payload},
        })
        self.client=self.app.test_client()
        self.network=patch('requests.sessions.Session.request',side_effect=AssertionError('No real provider requests allowed'))
        self.network.start()
        self.addCleanup(self.network.stop)
        with self.app.app_context(): db.create_all()

    def token(self, client, path):
        response=client.get(path)
        self.assertEqual(response.status_code,200)
        return re.search(r'name="csrf_token"[^>]*value="([^"]+)"',response.get_data(as_text=True)).group(1)

    def register(self,client,email='alice@example.com',username='alice'):
        token=self.token(client,'/register')
        return client.post('/register',data={'csrf_token':token,'email':email,'username':username,'password':'fixture-password','confirm_password':'fixture-password'})

    def post_import(self,client,provider):
        return client.post('/fetch_'+provider,data={'csrf_token':self.token(client,'/dashboard')})

    def test_auth_csrf_password_hash_and_post_logout(self):
        self.assertEqual(self.client.get('/dashboard').status_code,302)
        self.assertEqual(self.client.post('/register',data={'email':'alice@example.com'}).status_code,400)
        self.assertEqual(self.register(self.client).status_code,302)
        with self.app.app_context():
            user=User.query.one()
            self.assertTrue(check_password_hash(user.password,'fixture-password'))
            self.assertNotEqual(user.password,'fixture-password')
        self.assertEqual(self.client.get('/logout').status_code,405)
        self.assertEqual(self.client.post('/logout',data={'csrf_token':self.token(self.client,'/dashboard')}).status_code,302)
        self.assertEqual(self.client.get('/dashboard').status_code,302)
        token=self.token(self.client,'/login')
        wrong=self.client.post('/login',data={'csrf_token':token,'email':'alice@example.com','password':'wrong'})
        self.assertIn(b'Invalid credentials',wrong.data)
        token=self.token(self.client,'/login')
        self.assertEqual(self.client.post('/login',data={'csrf_token':token,'email':'alice@example.com','password':'fixture-password'}).status_code,302)

    def test_duplicate_account_rolls_back(self):
        self.assertEqual(self.register(self.client).status_code,302)
        b=self.app.test_client()
        self.assertEqual(self.register(b,'alice@example.com','other').status_code,409)
        self.assertEqual(self.register(b,'bob@example.com','bob').status_code,302)
        with self.app.app_context(): self.assertEqual(User.query.count(),2)

    def test_import_default_disabled_and_readonly_method(self):
        self.register(self.client)
        self.assertEqual(self.client.get('/fetch_shopify').status_code,405)
        self.assertEqual(self.post_import(self.client,'shopify').status_code,503)
        self.assertEqual(self.client.post('/fetch_shopify').status_code,400)
        with self.app.app_context(): self.assertEqual(Product.query.count(),0)

    def test_all_provider_shapes_idempotent_and_isolated(self):
        self.app.config['ENABLE_PROVIDER_IMPORTS']=True
        self.register(self.client)
        for provider in self.payload:
            self.assertEqual(self.post_import(self.client,provider).json,{'imported':1})
            self.assertEqual(self.post_import(self.client,provider).json,{'imported':1})
        r=self.client.get('/dashboard')
        self.assertIn(b'Fixture Shopify',r.data)
        self.assertNotIn(b'<script>synthetic</script>',r.data)
        self.assertIn(b'&lt;script&gt;synthetic&lt;/script&gt;',r.data)
        b=self.app.test_client();self.register(b,'bob@example.com','bob')
        self.assertNotIn(b'Fixture Shopify',b.get('/dashboard').data)
        self.assertEqual(self.post_import(b,'shopify').status_code,200)
        with self.app.app_context():
            self.assertEqual(Product.query.count(),4)
            self.assertEqual(Product.query.filter_by(provider='shopify').count(),2)

    def test_invalid_provider_payload_never_partially_commits(self):
        self.app.config['ENABLE_PROVIDER_IMPORTS']=True
        self.register(self.client)
        self.post_import(self.client,'shopify')
        self.payload['shopify']=[{'id':11,'title':'changed'},{'title':'missing id'}]
        self.assertEqual(self.post_import(self.client,'shopify').status_code,502)
        with self.app.app_context(): self.assertEqual(Product.query.one().title,'Fixture Shopify')

    def test_refuses_remote_database(self):
        with self.assertRaises(RuntimeError):
            create_app({'SQLALCHEMY_DATABASE_URI':'postgresql://localhost/never'})

if __name__ == '__main__': unittest.main()

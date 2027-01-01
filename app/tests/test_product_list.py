"""Read-only local list tests using isolated synthetic rows and sessions only."""
import re
import unittest
from unittest.mock import patch
from app import create_app, db
from app.models import User, Product

class ProductListTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
                               'SECRET_KEY': 'synthetic-only-product-list'})
        self.client = self.app.test_client()
        self.network = patch('requests.sessions.Session.request',
                             side_effect=AssertionError('No real provider requests allowed'))
        self.network.start()
        self.addCleanup(self.network.stop)
        with self.app.app_context():
            db.create_all()
            own = User(username='fixture-own', email='own@example.invalid', password='unused-fixture')
            other = User(username='fixture-other', email='other@example.invalid', password='unused-fixture')
            db.session.add_all([own, other])
            db.session.flush()
            self.owner = own.id
            for i in range(65):
                title = f'Fixture Product {i:03}'
                if i == 12: title = 'Fixture Needle 100% literal_under_score'
                db.session.add(Product(owner_id=own.id, provider=['shopify', 'woocommerce', 'magento'][i % 3],
                                       external_id=str(i), title=title, description='Local fixture description'))
            db.session.add(Product(owner_id=other.id, provider='shopify', external_id='other', title='Hidden Needle'))
            db.session.commit()
        with self.client.session_transaction() as session:
            session['_user_id'] = str(self.owner)
            session['_fresh'] = True

    def page(self, **args):
        r = self.client.get('/dashboard', query_string=args)
        self.assertEqual(r.status_code, 200)
        return r.get_data(as_text=True)

    def test_pagination_is_bounded_and_stable(self):
        titles = []
        for page, size in [(1, 24), (2, 24), (3, 17)]:
            html = self.page(page=page)
            self.assertIn(f'65 matching products · Page {page} of 3', html)
            found = re.findall(r'<article><h3>(.*?)</h3>', html)
            self.assertEqual(len(found), size)
            titles.extend(found)
        self.assertEqual(len(set(titles)), 65)
        self.assertEqual(titles, sorted(titles))
        self.assertNotIn('Hidden Needle', titles)
        self.assertIn('Page 3 of 3', self.page(page=10**100))
        self.assertIn('Page 1 of 3', self.page(page=-3))
        self.assertIn('Page 1 of 3', self.page(page='not-a-number'))

    def test_search_provider_and_owner_scope(self):
        html = self.page(q='NEEDLE')
        self.assertIn('1 matching products', html)
        self.assertIn('Fixture Needle', html)
        self.assertNotIn('Hidden Needle', html)
        self.assertIn('No products match these filters.', self.page(q='needle',provider='woocommerce'))
        self.assertIn('1 matching products', self.page(q='needle',provider='shopify'))
        self.assertIn('65 matching products', self.page(provider='unknown'))
        self.assertIn('65 matching products', self.page(q='LOCAL FIXTURE DESCRIPTION'))

    def test_search_wildcards_are_literal(self):
        self.assertIn('1 matching products', self.page(q='%'))
        self.assertIn('1 matching products', self.page(q='_'))
        self.assertIn('0 matching products', self.page(q='missing%'))
        html = self.page(q='<script>nope</script>')
        self.assertNotIn('<script>nope</script>', html)
        self.assertIn('&lt;script&gt;nope&lt;/script&gt;', html)

    def test_no_write_or_provider_work(self):
        self.page(q='fixture', page=2)
        with self.app.app_context():
            self.assertEqual(Product.query.count(),66)

if __name__ == '__main__':
    unittest.main()

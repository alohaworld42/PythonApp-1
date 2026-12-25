import unittest
from unittest.mock import patch, Mock
from app.services.provider_http import shopify_products, woocommerce_products, magento_products

class ProviderHTTPTest(unittest.TestCase):
    def test_explicit_shopify_configuration_and_no_redirects(self):
        env={'SHOPIFY_SHOP_NAME':'fixture-shop','SHOPIFY_API_VERSION':'2026-10','SHOPIFY_ACCESS_TOKEN':'synthetic'}
        with patch.dict('os.environ',env,clear=True),patch('requests.get') as req:
            req.return_value=Mock(status_code=200,json=lambda:{'products':[{'id':1}]})
            self.assertEqual(shopify_products(),[{'id':1}])
            self.assertTrue(req.call_args.args[0].startswith('https://fixture-shop.myshopify.com/'))
            self.assertEqual(req.call_args.kwargs['timeout'],(5,15))
            self.assertFalse(req.call_args.kwargs['allow_redirects'])
            req.return_value.status_code=302
            with self.assertRaises(ValueError): shopify_products()
    def test_missing_or_invalid_config_never_calls_http(self):
        with patch.dict('os.environ',{'SHOPIFY_SHOP_NAME':'example.test/path','SHOPIFY_API_VERSION':'2026-10'},clear=True),patch('requests.get') as req:
            with self.assertRaises(ValueError): shopify_products()
            with self.assertRaises(ValueError): magento_products()
            req.assert_not_called()
    def test_other_provider_shapes(self):
        env={'WC_STORE_URL':'https://fixture.example','WC_CONSUMER_KEY':'fake','WC_CONSUMER_SECRET':'fake','MAGENTO_BASE_URL':'https://fixture.example','MAGENTO_API_KEY':'fake'}
        with patch.dict('os.environ',env,clear=True),patch('requests.get') as req:
            req.return_value=Mock(status_code=200,json=lambda:[{'id':1}])
            self.assertEqual(woocommerce_products(),[{'id':1}])
            req.return_value=Mock(status_code=200,json=lambda:{'items':[{'id':2}]})
            self.assertEqual(magento_products(),[{'id':2}])
            self.assertTrue(all(c.kwargs['allow_redirects'] is False for c in req.call_args_list))

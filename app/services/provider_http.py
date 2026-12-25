"""Explicitly configured read-only provider requests. Never loads .env."""
import os
import re
from urllib.parse import urlsplit
import requests

def configured(name):
    value = os.getenv(name)
    if not value:
        raise ValueError(f'{name} is not configured')
    return value

def https_origin(value):
    p = urlsplit(value)
    if p.scheme != 'https' or not p.hostname or p.username or p.password or p.query or p.fragment:
        raise ValueError('Provider URL must be an explicit HTTPS site')
    return value.rstrip('/')

def request_json(url, **kwargs):
    response = requests.get(url, timeout=(5, 15), allow_redirects=False, **kwargs)
    if not 200 <= response.status_code < 300:
        raise ValueError('Provider request failed')
    return response.json()

def shopify_products():
    shop = configured('SHOPIFY_SHOP_NAME')
    version = configured('SHOPIFY_API_VERSION')
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9-]*', shop) or not re.fullmatch(r'\d{4}-\d{2}', version):
        raise ValueError('Invalid Shopify configuration')
    data = request_json(f'https://{shop}.myshopify.com/admin/api/{version}/products.json',
                        headers={'X-Shopify-Access-Token': configured('SHOPIFY_ACCESS_TOKEN')})
    return data['products']

def woocommerce_products():
    url = https_origin(configured('WC_STORE_URL'))
    return request_json(f'{url}/wp-json/wc/v3/products',
                        auth=(configured('WC_CONSUMER_KEY'), configured('WC_CONSUMER_SECRET')))

def magento_products():
    url = https_origin(configured('MAGENTO_BASE_URL'))
    return request_json(f'{url}/rest/V1/products?searchCriteria=',
                        headers={'Authorization': 'Bearer '+configured('MAGENTO_API_KEY')})['items']

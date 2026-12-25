from flask import Blueprint, render_template, jsonify, current_app
from flask_login import login_required, current_user
from app.models import Product
from app import db
from app.services.provider_http import shopify_products, woocommerce_products, magento_products
from sqlalchemy.exc import SQLAlchemyError
from requests.exceptions import RequestException

data_integration = Blueprint('data_integration', __name__)
PROVIDERS = {'shopify': shopify_products, 'woocommerce': woocommerce_products, 'magento': magento_products}

def normalize(provider, payload):
    if not isinstance(payload, list) or len(payload) > 500:
        raise ValueError('Invalid or oversized product list')
    rows = {}
    for p in payload:
        if not isinstance(p, dict):
            raise ValueError('Invalid product')
        external = p.get('id')
        title = p.get('title' if provider == 'shopify' else 'name')
        if not isinstance(external, (str, int)) or isinstance(external, bool) or not str(external).strip() or not isinstance(title, str) or not title.strip():
            raise ValueError('Product requires an ID and title')
        key = str(external)
        if len(key) > 150 or len(title) > 200:
            raise ValueError('Product value too long')
        description = p.get('body_html' if provider == 'shopify' else 'description')
        if provider == 'magento':
            attrs = p.get('custom_attributes')
            if isinstance(attrs, list):
                description = next((a.get('value') for a in attrs if isinstance(a,dict) and a.get('attribute_code') == 'description'), None)
        if description is not None and (not isinstance(description,str) or len(description)>100000):
            raise ValueError('Invalid description')
        images = p.get('images')
        image = images[0].get('src') if isinstance(images,list) and images and isinstance(images[0],dict) else None
        if not isinstance(image,str) or len(image)>500 or not image.startswith('https://'):
            image = None
        rows[key] = (title, description, image)
    return rows

@data_integration.route('/dashboard')
@login_required
def dashboard():
    products=Product.query.filter_by(owner_id=current_user.id).order_by(Product.title).all()
    return render_template('dashboard.html', products=products)

@data_integration.route('/fetch_<provider>', methods=['POST'])
@login_required
def fetch_provider(provider):
    if provider not in PROVIDERS:
        return jsonify(error='Unknown provider'), 404
    if not current_app.config['ENABLE_PROVIDER_IMPORTS']:
        return jsonify(error='Live provider imports are disabled in this demo'), 503
    importer=current_app.config['PRODUCT_IMPORTERS'].get(provider,PROVIDERS[provider])
    try:
        rows=normalize(provider, importer())
        for external,(title,description,image) in rows.items():
            product=Product.query.filter_by(owner_id=current_user.id,provider=provider,external_id=external).first()
            if product is None:
                product=Product(owner_id=current_user.id,provider=provider,external_id=external)
                db.session.add(product)
            product.title,product.description,product.image_url=title,description,image
        db.session.commit()
    except (ValueError, KeyError, TypeError, RequestException, SQLAlchemyError):
        db.session.rollback()
        return jsonify(error='Import failed; no products were changed'), 502
    return jsonify(imported=len(rows)), 200

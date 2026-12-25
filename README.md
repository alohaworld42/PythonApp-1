# Legacy Python BuyRoll prototype

This is a historical isolated Flask demo, **not the current Shopfollow/Buyroll
production application**. It uses a fresh SQLite schema with local sign-up,
login, per-account product storage and read-only provider adapter definitions.
Merchant imports are deliberately disabled by default; no live provider calls
or database migrations are part of the demo startup.

## Local setup

Use Python 3.12 and a fresh virtual environment, then:

```sh
python -m pip install -r requirements.txt
python -m flask --app app init-demo-db
python -m flask --app app run --host 127.0.0.1
```

The demo database is `instance/legacy-demo.sqlite3`. Never point this code at
an existing account/merchant database. The legacy secret may be supplied by
`LEGACY_DEMO_SECRET_KEY`; otherwise a new random local session secret is
generated. The demo does not load .env or inherit DATABASE_URL. Existing
external provider adapter functions are not called until explicitly enabled
through application configuration. Enabling real imports would require
verified API versions, per-account credentials, privacy review and independent
integration tests; do not enable as a production service.

## Tests

```sh
python -m unittest discover -s app/tests -v
```

Tests create disposable in-memory SQLite before initializing SQLAlchemy,
block external HTTP, and use synthetic product data. Browser smoke:
install Playwright separately and run `node tests/browser-demo.mjs` with
`PYTHON` pointing to the test virtual environment, if required.

## Branch consolidation

The old `dev` branch uses a different application namespace and customer
metadata schema. Its authentication model exposes the password hash in its
representation and its routes are incomplete; copying it over this prototype
would regress the repaired account isolation. The branch is retained as
historical reference, not merged into a live schema. Legacy unrelated
configuration/database helpers are not imported by this app.

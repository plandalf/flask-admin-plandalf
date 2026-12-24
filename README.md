# Plandalf for Flask-Admin 2

Setup guide with screenshots: https://plandalf.com/docs/frameworks/flask-admin

Use Flask-Admin to place a Buy button, inline Checkout or Deadline timer on a page. Sellers need a Plandalf account. Free for your first $2k in sales.

## Install

In your Flask app environment run:

```sh
python -m pip install https://github.com/plandalf/flask-admin-plandalf/releases/download/v1.0.0/flask_admin_plandalf-1.0.0-py3-none-any.whl
```

Set Flask’s SECRET_KEY and keep the instance folder writable, private and shared across servers. In your SQLAlchemy Page model add these columns and apply your normal migration:

```python
buy = db.Column(db.JSON(none_as_null=True))
checkout = db.Column(db.JSON(none_as_null=True))
timer = db.Column(db.JSON(none_as_null=True))
```

In the module defining your protected Flask-Admin ModelView, add the following. Keep your own access check and CSRF protection. The example assumes admin, app, Page and db already exist and ProtectedPageView is your secured SQLAlchemy view.

```python
import flask_admin_plandalf as pd

class Pages(ProtectedPageView):
    can_view_details = True
    form_extra_fields = {
        "buy": pd.BuyField(),
        "checkout": pd.CheckoutField(),
        "timer": pd.TimerField(),
    }
    form_columns = ["title", *form_extra_fields]
    column_list = column_details_list = form_columns
    column_formatters = column_formatters_detail = {
        name: pd.summary for name in form_extra_fields
    }

pages = Pages(Page, db)
admin.add_view(pages)
pd.Plandalf().init_app(app, admin, access=pages.is_accessible)
```

Keep any other fields you need in those lists. Only reuse that check if everyone who can edit pages may also change shop settings. Otherwise supply a stricter callable. Without a callable the settings view denies everyone. Restart the app and open **Plandalf settings**. Settings are stored in instance/plandalf.json.

## Use

Defaults are admin.plandalf.dev, Live and Load on every page off. For example, choose YOUR-ORG.plandalf.dev and Test. Add your site’s address in Plandalf under Settings > Advanced > Test domains and connect a Stripe test account. Without both the checkout is live even when you choose Test.

On a page, paste a Checkout link or slug. Enter Button text to open a Checkout in a panel or use the inline field to show the Checkout in the page. To show time remaining, use a Timer slug with your shop’s own host. Clear the link or standalone Timer slug to remove an element.

In each public Jinja template, including any separate mobile layout, place elements outside paragraphs. Call the scripts helper at the end of the body:

```jinja
{% if plandalf_buy is defined %}
  {{ plandalf_buy(page.buy) }}
  {{ plandalf_checkout(page.checkout) }}
  {{ plandalf_timer(page.timer) }}
  {{ plandalf_scripts() }}
{% endif %}
```

The visitor’s browser loads https://YOUR-ORG.plandalf.dev/js/plandalf-sdk.js asynchronously once on pages with an element or on every page if selected. The server makes no requests to Plandalf. Pass the page nonce to plandalf_scripts if needed. See https://plandalf.com/docs/help/troubleshooting#csp and flask_admin_plandalf.csp.sources(host). Cache whole pages and purge them after settings changes.

To remove, undo the view and app registration changes including imports, run `python -m pip uninstall flask-admin-plandalf`, restart and clear page caches. The guarded template and JSON columns can stay.

MIT. Run `python tests/unit.py` with the package installed. Tested Flask-Admin 2.2.1, Flask 3.1.3, Flask-SQLAlchemy 3.1.1, SQLAlchemy 2.1.10 and WTForms 3.3.2 on Python 3.11.15, 3.12.13 and 3.13.12.

import json
import sys
from pathlib import Path

from flask_admin_plandalf.core import render, script, settings_for

assert (
    settings_for(None)
    == settings_for({"host": None, "mode": None})
    == ("admin.plandalf.dev", "live")
)
for host in [
    "evil.test",
    "-x.plandalf.dev",
    "plandalf.dev",
    "a..plandalf.dev",
    "x.plandalf.dev/",
    'x.plandalf.dev"',
]:
    try:
        settings_for({"host": host})
    except ValueError:
        continue
    raise AssertionError(host)
for key in ["link", "timer", "frame", "align", "size", "mode"]:
    assert not render("button", {"link": "sale", key: '"><'}, None)
assert not render("inline", None, None)
assert not render("timer", {"timer": "<bad>"}, None)
assert "margin" not in render("timer", {"timer": "sale", "frame": "bar"}, None)
html = render(
    "button",
    {
        "link": " &nbsp;https://example.test/sale/?x=1\n",
        "timer": "sale",
        "label": "<img>",
        "css": 'x" onclick="bad',
    },
    None,
)
assert 'onclick="' not in html and "&lt;img&gt;" in html and "background:" not in html
assert 'data-plandalf-apply-promo="sale"' in html
assert 'nonce="&quot;"' in script({}, '"')
for path in sys.argv[1:]:
    try:
        data = json.loads(Path(path).read_text())
        if not render(data["kind"], data, None):
            raise ValueError
    except (TypeError, KeyError, ValueError):
        sys.exit(f"{path}: Invalid Checkout link, Timer slug or options.")
print("markup passed")
from flask import Flask
from flask_admin import Admin

from flask_admin_plandalf import Plandalf

app = Flask(__name__)
Plandalf().init_app(app, Admin(app))
assert app.test_client().get("/admin/plandalf_settings/").status_code == 403

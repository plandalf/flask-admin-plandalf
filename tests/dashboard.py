import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup

url = "http://127.0.0.1:19085"
session = requests.Session()
session.auth = ("admin", Path(".sandbox/admin.private").read_text())
shop = "/admin/plandalf_settings/"
slug = "photography-course-bundle-ZJqYbR5lP36"
host = "webflow-review-studio.plandalf.dev"


def get(path, client=session):
    result = client.get(url + path, timeout=5)
    assert result.status_code == 200, (path, result.status_code)
    if client is requests and "plandalf-sdk" in result.text:
        policy = result.headers["Content-Security-Policy"]
        for source in (
            host,
            "js.stripe.com",
            "*.js.stripe.com",
            "hooks.stripe.com",
            "api.stripe.com",
            "*.paypal.com",
            "*.paypalobjects.com",
            "fonts.googleapis.com",
            "fonts.gstatic.com",
            "countdown.plandalf.dev",
            "*.r2.cloudflarestorage.com",
            "unsafe-inline",
            "data:",
            "https://plandalf.dev",
        ):
            assert source in policy, source
    return BeautifulSoup(result.content.decode("utf8"), "html5lib")


import sqlite3

db = sqlite3.connect(".sandbox/school.sqlite")


def submit(path, changes, error=None):
    page = get(path)
    form = page.select_one("[name=csrf_token]").find_parent("form")
    data = {}
    for node in form.select("input[name],select[name]"):
        if node.get("type") in ("submit", "checkbox", "radio") and not node.has_attr(
            "checked"
        ):
            continue
        option = node.select_one("option[selected]") or node.select_one("option")
        data[node["name"]] = (option or node).get("value", "")
    data.update(changes)
    result = session.post(url + path, data=data, timeout=5, allow_redirects=False)
    if not error:
        assert result.status_code in (302, 303), (path, result.status_code)
        return
    doc = BeautifulSoup(result.content.decode(), "html5lib")
    assert len(doc.select("nav")) == len(doc.select("title")) == 1
    if error == "csrf":
        assert "csrf" in doc.text.lower()
        return
    wrong = doc.select(".is-invalid")
    messages = doc.select(".invalid-feedback")
    print(
        error, [w.get("name") for w in wrong], [m.text.strip()[:90] for m in messages]
    )
    assert len(wrong) == len(messages) == 1 and wrong[0]["name"] == error
    assert (
        messages[0] in wrong[0].parent.descendants
        and doc.text.count(messages[0].text.strip()) == 1
    )
    if path != shop:
        assert doc.select_one("[name=title]")["value"] == "Retained"


def admin():
    db.execute("update page set buy=null,checkout=null,timer=null,title=slug")
    db.commit()
    assert requests.get(url + shop, timeout=5).status_code == 403
    assert get("/admin/").select_one('a[href*="plandalf_settings"] i.fa-shopping-cart')
    settings = get(shop)
    assert "Without both" in settings.text and "shop’s own" in settings.text
    submit(shop, {"csrf_token": None}, "csrf")
    submit(shop, {"host": "evil.test"}, "host")
    submit(shop, {"host": host, "mode": "test", "everywhere": "y"})
    assert get("/plain", requests).select_one("script[async]")
    submit(shop, {"everywhere": None})
    first = "/admin/page/edit/?id=1"
    for i, key in enumerate(["buy-link", "checkout-link", "timer-timer"], 1):
        path = f"/admin/page/edit/?id={i}"
        page = get(path)
        assert all(
            label in page.text
            for label in [
                "Centred box",
                "Full screen",
                "Centre",
                "starter style",
                "Without both",
                "shop’s own",
                "Strip at the top of the page",
            ]
        )
        submit(path, {key: "bad link", "title": "Retained"}, key)
        submit(
            path,
            {
                key: "spring" if i == 3 else f"https://example.test/{slug}/?v=1",
                "buy-label": "Buy now",
            },
        )
        assert ("Buy now", slug, "spring")[i - 1] in get(
            f"/admin/page/details/?id={i}"
        ).text
    assert "Buy now" in get("/admin/page/").text
    submit("/admin/page/edit/?id=4", {"title": "No elements"})
    assert db.execute(
        "select title,buy,checkout,timer from page where slug='plain'"
    ).fetchone() == ("No elements", None, None, None)
    submit(first, {"buy-link": "", "title": "Edited"})
    assert db.execute("select title,buy from page where slug='buy'").fetchone() == (
        "Edited",
        None,
    )
    assert "data-plandalf-" not in str(get("/buy", requests))
    submit(first, {"buy-link": slug, "buy-label": "", "title": "Retained"}, "buy-label")
    submit(first, {"buy-link": slug, "buy-label": "Buy now"})


def public(on):
    for i, path in enumerate(("buy", "inline", "timer", "plain", "comment")):
        page = get("/" + path, requests)
        assert (
            page.h1.text == "Aperture School"
            and page.p.text == "Photography course · $249"
        )
        assert str(BeautifulSoup(str(page), "html5lib")) == str(page)
        if path == "comment":
            assert "<plandalf" in page.text and not page.select("plandalf")
        if on and i < 3:
            attr = "data-plandalf-" + ("present", "mount", "promo")[i]
            node = page.select_one("[" + attr + "]")
            assert node and node[attr] == (slug if i < 2 else "spring")
            assert i == 2 or node["data-plandalf-mode"] == "test"
            assert [el["src"] for el in page.select("script[async]")] == [
                "https://" + host + "/js/plandalf-sdk.js"
            ]
            assert (
                len(
                    page.select(
                        "[data-plandalf-present],[data-plandalf-mount],[data-plandalf-promo]"
                    )
                )
                == 1
            )
            print(node.parent if i == 0 else node)
        else:
            assert "data-plandalf-" not in str(page) and "plandalf-sdk" not in str(page)
        print(path, "passed")


if sys.argv[1] == "admin":
    admin()
public(sys.argv[1] != "off")

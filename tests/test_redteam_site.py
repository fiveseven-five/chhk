"""RED TEAM: the public site (reserve form, BOM links, copy buttons, XSS).

Static checks over the shipped website source. The page has no server and no
router: the reserve form is local-only, BOM links are constant Amazon searches,
and every dynamic value is written with textContent. Each assertion maps to one
attacked claim.

Run: python -m pytest tests/redteam_site.py -q
"""
import os
import re

import pytest

SITE = os.environ.get(
    "CHHK_SITE",
    "/Users/willpatterson/factory/projects/chhk-ship-round/website-v2")

pytestmark = pytest.mark.skipif(
    not os.path.exists(os.path.join(SITE, "index.html")),
    reason="website-v2 source not present on this machine")


def _read(name):
    with open(os.path.join(SITE, name), encoding="utf-8") as fh:
        return fh.read()


def test_reserve_form_has_no_server_action_and_no_method():
    html = _read("index.html")
    form = re.search(r"<form[^>]*id=\"reserveForm\"[^>]*>", html)
    assert form, "reserve form missing"
    tag = form.group(0)
    assert "action=" not in tag, "reserve form posts to a server"
    assert "method=" not in tag, "reserve form declares a method"
    assert "novalidate" in tag
    # the note tells the visitor the truth: nothing is sent
    assert "nothing is sent" in html.lower() or "Nothing was sent" in _read("app.js")


def test_form_submission_is_localstorage_only_and_rendered_with_textcontent():
    js = _read("app.js")
    assert "localStorage.setItem" in js
    assert "note.textContent" in js
    # the submitted address is only ever concatenated into a text node
    assert re.search(r"note\.textContent\s*=\s*'[^']*'\s*\+\s*value", js)
    for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write",
                 "eval(", "new Function"):
        assert sink not in js, f"DOM-XSS sink present: {sink}"


def test_no_url_parameter_reflection():
    for name in ("index.html", "app.js"):
        src = _read(name)
        assert "location.search" not in src
        assert "URLSearchParams" not in src
        assert "location.hash" not in src


def test_bom_links_are_constant_amazon_searches():
    html = _read("index.html")
    links = re.findall(r'href="(https://www\.amazon\.com/s\?k=[^"]*)"', html)
    assert len(links) >= 20
    for link in links:
        assert link.startswith("https://www.amazon.com/s?k=")
        assert "javascript:" not in link.lower()
    # every BOM add-link opens a new tab without an opener
    for tag in re.findall(r"<a class=\"bl-add\"[^>]*>", html):
        assert 'rel="noopener"' in tag


def test_copy_buttons_copy_text_not_markup():
    js = _read("app.js")
    assert "navigator.clipboard.writeText" in js
    assert "textContent" in js
    # the parts-list builder reads innerText/textContent, never HTML
    assert ".innerHTML" not in js


def test_no_inline_event_handlers_or_third_party_scripts():
    html = _read("index.html")
    assert not re.search(r"<script[^>]+src=\"https?://", html), "remote script tag"
    assert not re.search(r"\son(click|error|load|submit)=", html, re.I), "inline handler"

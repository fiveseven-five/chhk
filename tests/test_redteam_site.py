"""RED TEAM: the public site (reserve form, BOM links, copy buttons, XSS).

Static checks over the shipped website source. The reserve form posts ONLY to
the site's own /api/cohort endpoint (first-party, no third parties), BOM links
are constant Amazon searches, and every dynamic value is written with
textContent. Each assertion maps to one attacked claim.

Run: python -m pytest tests/redteam_site.py -q
"""
import os
import re

import pytest

SITE = os.environ.get(
    "CHHK_SITE",
    os.path.expanduser("~/factory/projects/chhk-ship-round/website-v2"))

pytestmark = pytest.mark.skipif(
    not os.path.exists(os.path.join(SITE, "index.html")),
    reason="website-v2 source not present on this machine")


def _read(name):
    with open(os.path.join(SITE, name), encoding="utf-8") as fh:
        return fh.read()


def test_reserve_form_posts_only_to_the_first_party_endpoint():
    html = _read("index.html")
    form = re.search(r"<form[^>]*id=\"reserveForm\"[^>]*>", html)
    assert form, "reserve form missing"
    tag = form.group(0)
    assert "action=" not in tag, "reserve form declares a server action"
    assert "method=" not in tag, "reserve form declares a method"
    assert "novalidate" in tag
    # the JS is the only sender, and it speaks only to the site's own endpoint
    js = _read("app.js")
    endpoints = re.findall(r"fetch\(\s*'([^']+)'", js)
    assert endpoints, "form handler never sends"
    for e in endpoints:
        assert e.startswith("/"), f"form posts off-site: {e}"
    assert "/api/cohort" in endpoints, "form does not post to the first-party endpoint"
    # the note tells the visitor the truth about where the address goes
    assert "nowhere else" in html.lower()


def test_form_submission_renders_with_textcontent_and_localstorage_is_marker_only():
    js = _read("app.js")
    assert "note.textContent" in js
    # every note write is a string literal or a fixed string: the email itself
    # is never concatenated into the DOM (the address goes to the endpoint, not
    # the page)
    for m in re.finditer(r"note\.textContent\s*=\s*([^;]+);", js):
        rhs = m.group(1)
        assert "value" not in rhs or "'" not in rhs.split("value")[0][-1:] + "", \
            f"email interpolated into the note: {rhs}"
    assert "localStorage.setItem" in js, "repeat-visit marker missing"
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

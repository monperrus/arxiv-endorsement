"""Diagnostics of endorse_merged_request.py when arXiv returns no confirmation form."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("endorse", ROOT / "scripts" / "endorse_merged_request.py")
endorse = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(endorse)


def test_login_page_is_named():
    page = """<html><head><title>Login | arXiv e-print repository</title></head>
    <body><div class="user-banner">Hello jane.doe@example.org</div>
    <form><input name="username"><input name="password" type="password"></form></body></html>"""
    d = endorse.describe_page(page, "https://arxiv.org/login?next_page=x")
    assert "Login | arXiv" in d and "/login" in d and "login form" in d
    assert "jane.doe" not in d and "next_page" not in d  # no personal data, no query string


def test_error_text_is_reported():
    page = """<html><head><title>Endorse</title></head><body>
    <p class="error">  The endorsement code
      is invalid or has expired. </p><p>Signed in as Jane Doe</p></body></html>"""
    d = endorse.describe_page(page, "https://arxiv.org/auth/endorse.php?x=ABC")
    assert "The endorsement code is invalid or has expired." in d
    assert "Jane" not in d and "login form" not in d and "x=ABC" not in d


def test_plain_page_without_title():
    assert "title: (none)" in endorse.describe_page("<p>hi</p>", "https://arxiv.org/user")


def test_refusal_reason_is_reported():
    page = """<html><head><title>Cannot endorse for category cs.SE</title></head><body>
    <h1>Cannot endorse for category cs.SE</h1>
    <p>You are not allowed to endorse
       for this category.</p><ul><li>Contact help@arxiv.org</li></ul></body></html>"""
    d = endorse.describe_page(page, "https://arxiv.org/auth/endorse.php?x=ABC")
    assert "You are not allowed to endorse for this category." in d
    assert "help@arxiv.org" not in d and "<email>" in d


def test_body_text_is_hidden_off_a_refusal_page():
    page = "<html><head><title>Endorse</title></head><body><p>Signed in as Jane Doe</p></body></html>"
    assert "Jane" not in endorse.describe_page(page, "https://arxiv.org/auth/endorse.php")


def test_monthly_limit_is_recognized():
    page = """<p>You are not allowed to endorse arXiv users for category cs.SE (Software
    Engineering) for the following reason: Users are limited to no more than 5
    endorsements per month..</p>"""
    match = endorse.MONTHLY_LIMIT_RE.search(page)
    assert match and match.group(1) == "5"
    assert not endorse.MONTHLY_LIMIT_RE.search("You are not allowed to endorse for cs.SE")

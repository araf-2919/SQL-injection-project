"""Each attack from the README must work on the vulnerable page and fail on the safe one."""

import pytest

import app as demo
from setup_db import create_db

BYPASS = "' OR '1'='1' --"
UNION = "x' UNION SELECT id, username || ':' || password FROM users --"


@pytest.fixture
def client(tmp_path):
    db = create_db(tmp_path / "test.db")
    demo.app.config.update(TESTING=True, DATABASE=str(db))
    with demo.app.test_client() as client:
        yield client


def login(client, route, username, password=""):
    return client.post(route, data={"username": username, "password": password}).get_data(as_text=True)


def test_index_links_every_page(client):
    html = client.get("/").get_data(as_text=True)
    for route in ["/vuln_login", "/safe_login", "/search_vuln", "/search_safe"]:
        assert route in html


@pytest.mark.parametrize("route", ["/vuln_login", "/safe_login"])
def test_real_credentials_work(client, route):
    assert "Logged in as alice" in login(client, route, "alice", "wonderland123")


@pytest.mark.parametrize("route", ["/vuln_login", "/safe_login"])
def test_wrong_password_fails(client, route):
    assert "Login failed" in login(client, route, "alice", "guess")


def test_bypass_logs_in_on_the_vulnerable_page(client):
    html = login(client, "/vuln_login", BYPASS, "anything")
    assert "Logged in as alice" in html
    assert "returned 2 rows" in html  # every user came back


def test_comment_skips_the_password_check(client):
    assert "Logged in as alice" in login(client, "/vuln_login", "alice' --")


def test_bypass_fails_on_the_safe_page(client):
    html = login(client, "/safe_login", BYPASS, "anything")
    assert "Login failed" in html
    assert "username = ? AND password = ?" in html


def test_vulnerable_page_shows_the_rewritten_query(client):
    html = login(client, "/vuln_login", BYPASS)
    assert "username = &#39;&#39; OR &#39;1&#39;=&#39;1&#39; --" in html


def test_union_dumps_credentials_on_the_vulnerable_search(client):
    html = client.get("/search_vuln", query_string={"q": UNION}).get_data(as_text=True)
    assert "alice:wonderland123" in html
    assert "bob:builder" in html


def test_union_finds_nothing_on_the_safe_search(client):
    html = client.get("/search_safe", query_string={"q": UNION}).get_data(as_text=True)
    assert "No products found" in html
    assert "wonderland123" not in html


@pytest.mark.parametrize("route", ["/search_vuln", "/search_safe"])
def test_normal_search(client, route):
    html = client.get(route, query_string={"q": "widget"}).get_data(as_text=True)
    for title in ["Red widget", "Blue widget", "Green widget", "Widget pro"]:
        assert title in html
    assert "Demo Kit" not in html


def test_stray_quote_breaks_only_the_vulnerable_query(client):
    assert "Database error" in client.get("/search_vuln?q='").get_data(as_text=True)
    assert "Database error" not in client.get("/search_safe?q='").get_data(as_text=True)


@pytest.mark.parametrize("route", ["/search_vuln", "/search_safe"])
def test_input_is_escaped_in_the_page(client, route):
    html = client.get(route, query_string={"q": "<script>alert(1)</script>"}).get_data(as_text=True)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_missing_database_is_created(tmp_path):
    demo.app.config.update(TESTING=True, DATABASE=str(tmp_path / "fresh.db"))
    with demo.app.test_client() as client:
        assert "Red widget" in client.get("/search_safe").get_data(as_text=True)

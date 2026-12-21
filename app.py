"""A deliberately vulnerable Flask app that shows SQL injection next to the fix.

Every feature exists twice: a vulnerable version that pastes user input into the SQL
string, and a safe version that uses a parameterized query. Each page shows the exact SQL
the server ran, so you can see how an input changes the query.

For learning only: it listens on 127.0.0.1. Don't deploy it.
"""

import sqlite3
from pathlib import Path

from flask import Flask, g, request
from markupsafe import escape

from setup_db import DB_PATH, create_db

app = Flask(__name__)
app.config["DATABASE"] = str(DB_PATH)


def get_db():
    if "db" not in g:
        path = Path(app.config["DATABASE"])
        if not path.exists():
            create_db(path)
        g.db = sqlite3.connect(path)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# ---------- HTML helpers. Everything that came from the user or the database is escaped. ----------

STYLE = """
body { margin: 0; background: #14181d; color: #e6e1d8; font: 16px/1.55 system-ui, sans-serif; }
nav { padding: 14px 24px; border-bottom: 1px solid #2a323b; font-size: 14px; }
nav a { color: #9fb3c8; margin-right: 18px; text-decoration: none; }
nav a:hover { color: #e6e1d8; }
main { max-width: 760px; margin: 0 auto; padding: 24px; }
h1 { font-size: 24px; margin: 8px 0 4px; }
.tag { display: inline-block; font-size: 12px; letter-spacing: .06em; text-transform: uppercase; margin-bottom: 4px; }
.tag.vuln { color: #ef8a7a; } .tag.safe { color: #8fcf8f; }
p.lead { color: #a7aeb6; margin-top: 4px; }
form { margin: 18px 0; display: grid; gap: 8px; max-width: 420px; }
label { display: grid; gap: 4px; font-size: 14px; color: #a7aeb6; }
input { font: 15px ui-monospace, Consolas, monospace; padding: 7px 9px; background: #0e1115; color: #e6e1d8;
        border: 1px solid #3a4550; border-radius: 3px; }
input[type=submit] { width: max-content; cursor: pointer; background: #222a33; }
code, pre { font: 14px ui-monospace, Consolas, monospace; }
code { color: #f0b48a; }
pre { background: #0e1115; border: 1px solid #2a323b; padding: 12px 14px; white-space: pre-wrap; word-break: break-word; }
h2 { font-size: 15px; text-transform: uppercase; letter-spacing: .06em; color: #a7aeb6; margin-top: 28px; }
.good { color: #8fcf8f; } .bad { color: #ef8a7a; }
table { border-collapse: collapse; margin-top: 8px; }
td, th { border-bottom: 1px solid #2a323b; padding: 4px 16px 4px 0; text-align: left; font-family: ui-monospace, Consolas, monospace; font-size: 14px; }
ul.results { padding-left: 18px; font-family: ui-monospace, Consolas, monospace; font-size: 14px; }
"""

NAV = [
    ("/", "Home"),
    ("/vuln_login", "Vulnerable login"),
    ("/safe_login", "Safe login"),
    ("/search_vuln", "Vulnerable search"),
    ("/search_safe", "Safe search"),
]


def page(title, tag, lead, body):
    links = "".join(f'<a href="{href}">{label}</a>' for href, label in NAV)
    tag_html = f'<span class="tag {tag}">{"Vulnerable" if tag == "vuln" else "Parameterized"}</span>' if tag else ""
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{escape(title)} · SQL injection demo</title><style>{STYLE}</style></head>"
        f"<body><nav>{links}</nav><main>{tag_html}<h1>{escape(title)}</h1>"
        f"<p class='lead'>{lead}</p>{body}</main></body></html>"
    )


def sql_block(query, params=None):
    shown = escape(query) if params is None else f"{escape(query)}\nparameters: {escape(repr(params))}"
    return f"<h2>SQL the server ran</h2><pre>{shown}</pre>"


def rows_table(rows):
    columns = rows[0].keys()
    head = "".join(f"<th>{escape(c)}</th>" for c in columns)
    body = "".join("<tr>" + "".join(f"<td>{escape(row[c])}</td>" for c in columns) + "</tr>" for row in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


def login_form(username):
    return (
        "<form method='post'>"
        f"<label>Username <input name='username' value='{escape(username)}' autocomplete='off'></label>"
        "<label>Password <input name='password' type='password'></label>"
        "<input type='submit' value='Log in'></form>"
    )


def login_result(rows):
    if not rows:
        return "<h2>Result</h2><p class='bad'>Login failed.</p>"
    return (
        f"<h2>Result</h2><p class='good'>Logged in as {escape(rows[0]['username'])}.</p>"
        f"<p>The query returned {len(rows)} row{'s' if len(rows) != 1 else ''}:</p>{rows_table(rows)}"
    )


def search_form(q):
    return (
        "<form method='get'>"
        f"<label>Search products <input name='q' value='{escape(q)}' autocomplete='off'></label>"
        "<input type='submit' value='Search'></form>"
    )


def search_result(rows):
    if not rows:
        return "<h2>Results</h2><p>No products found.</p>"
    items = "".join(f"<li>{escape(row['id'])}: {escape(row['title'])}</li>" for row in rows)
    return f"<h2>Results</h2><ul class='results'>{items}</ul>"


def error_block(error):
    return f"<h2>Result</h2><p class='bad'>Database error: {escape(error)}</p>"


# ---------- pages ----------


@app.route("/")
def index():
    body = (
        "<ul>"
        "<li><a href='/vuln_login'>Vulnerable login</a>: the query is built with string formatting.</li>"
        "<li><a href='/safe_login'>Safe login</a>: the same form with a parameterized query.</li>"
        "<li><a href='/search_vuln?q=widget'>Vulnerable search</a>: the input is pasted into a <code>LIKE</code> pattern.</li>"
        "<li><a href='/search_safe?q=widget'>Safe search</a>: the same search, parameterized.</li>"
        "</ul>"
        "<p>Each page shows the SQL the server ran. Reset the data any time with <code>python setup_db.py</code>.</p>"
    )
    return page("SQL injection demo", None, "Two features, each built the wrong way and the right way.", body)


@app.route("/vuln_login", methods=["GET", "POST"])
def vuln_login():
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    result = ""
    if request.method == "POST":
        # Intentionally vulnerable: the input becomes part of the SQL text.
        query = "SELECT * FROM users WHERE username = '%s' AND password = '%s';" % (username, password)
        try:
            result = login_result(get_db().execute(query).fetchall())
        except sqlite3.Error as error:
            result = error_block(error)
        result += sql_block(query)
    bypass, as_alice = "' OR '1'='1' --", "alice' --"
    hint = (
        f"<p>Try the username <code>{escape(bypass)}</code> with any password, "
        f"or <code>{escape(as_alice)}</code> to log in as alice.</p>"
    )
    lead = "The username and password are pasted straight into the SQL string."
    return page("Vulnerable login", "vuln", lead, login_form(username) + hint + result)


@app.route("/safe_login", methods=["GET", "POST"])
def safe_login():
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    result = ""
    if request.method == "POST":
        # Safe: placeholders send the input to SQLite as data, never as SQL.
        query = "SELECT * FROM users WHERE username = ? AND password = ?;"
        params = (username, password)
        result = login_result(get_db().execute(query, params).fetchall()) + sql_block(query, params)
    lead = "The same login with placeholders. Injection payloads are just unusual usernames here."
    return page("Safe login", "safe", lead, login_form(username) + result)


@app.route("/search_vuln")
def search_vuln():
    q = request.args.get("q", "")
    # Intentionally vulnerable: the input is pasted into the LIKE pattern.
    query = "SELECT * FROM products WHERE title LIKE '%%%s%%';" % q
    try:
        result = search_result(get_db().execute(query).fetchall())
    except sqlite3.Error as error:
        result = error_block(error)
    payload = "x' UNION SELECT id, username || ':' || password FROM users --"
    hint = f"<p>Try <code>{escape(payload)}</code> to list every username and password.</p>"
    lead = "The search text is pasted into the query's LIKE pattern."
    return page("Vulnerable search", "vuln", lead, search_form(q) + hint + result + sql_block(query))


@app.route("/search_safe")
def search_safe():
    q = request.args.get("q", "")
    query = "SELECT id, title FROM products WHERE title LIKE ?;"
    params = (f"%{q}%",)
    result = search_result(get_db().execute(query, params).fetchall())
    lead = "The same search with a placeholder."
    return page("Safe search", "safe", lead, search_form(q) + result + sql_block(query, params))


if __name__ == "__main__":
    print("SQL injection demo on http://127.0.0.1:5000 (local only)")
    app.run(host="127.0.0.1", port=5000, debug=False)

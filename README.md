# SQL injection demo

[![tests](https://github.com/araf-2919/SQL-injection-project/actions/workflows/tests.yml/badge.svg)](https://github.com/araf-2919/SQL-injection-project/actions/workflows/tests.yml)

A small Flask and SQLite app that shows SQL injection working, and the fix that stops it. Each
feature exists twice:
- a vulnerable version that builds its query by pasting user input into the SQL string
- a safe version that uses a parameterized query

Every page prints the exact SQL the server ran, so you can see how an input changes the query.

> For learning only. The app listens on 127.0.0.1 and is meant to run on your own machine. Don't
> deploy it, and don't try these inputs on systems you don't own or have permission to test.

![Logging in as every user at once with ' OR '1'='1' --](docs/login-bypass.png)

## Run it

Requires Python 3.10 or later. SQLite is built into Python, so Flask is the only dependency.

```bash
pip install -r requirements.txt
python app.py          # serves the demo on http://127.0.0.1:5000
```

The first request creates `demo.db` with two users and five products. To reset the data, run
`python setup_db.py`.

## Pages

| Route | What it does |
| --- | --- |
| `/vuln_login` | Login form whose query is built with string formatting |
| `/safe_login` | The same form, using a parameterized query |
| `/search_vuln?q=...` | Product search that pastes the input into a `LIKE` pattern |
| `/search_safe?q=...` | The same search, parameterized |

## Try it

**Log in without a password.** On `/vuln_login`, enter this as the username, with any password:

```text
' OR '1'='1' --
```

The query becomes:

```sql
SELECT * FROM users WHERE username = '' OR '1'='1' --' AND password = 'x';
```

`'1'='1'` is always true, and `--` turns the password check into a comment. Every user comes back,
so the login succeeds. `alice' --` does the same for one chosen account. On `/safe_login` the same
inputs fail, because the parameterized query treats them as unusual usernames.

**Read the users table through the search box.** Search for:

```text
x' UNION SELECT id, username || ':' || password FROM users --
```

The `UNION` appends rows from `users` to the product results, so the page lists every username and
password. On `/search_safe`, the same input returns nothing.

![The search page listing every username and password](docs/union-dump.png)

**Read the database's error messages.** A single `'` in the vulnerable search breaks the query, and
the page shows SQLite's error. Attackers use those errors to learn the query's structure. The safe
search just looks for a product with a quote in its name.

Stacked queries such as `'; DROP TABLE users; --` fail here, because Python's `sqlite3` runs one
statement per `execute` call. Many other database drivers allow them, which makes the same mistake
far more dangerous.

## The fix

```python
# Vulnerable: the input becomes part of the SQL text
query = "SELECT * FROM users WHERE username = '%s' AND password = '%s';" % (u, p)
db.execute(query)

# Safe: placeholders send the input as data, so it can never change the query
db.execute("SELECT * FROM users WHERE username = ? AND password = ?;", (u, p))
```

Escaping quotes by hand, or blocking words like `UNION`, is not a fix: there is always another
encoding or syntax that gets through. Placeholders work because the query's structure is fixed
before the input arrives.

## Tests

```bash
pip install pytest
pytest
```

The tests run every attack above against both versions:
- each attack must succeed on the vulnerable page and fail on the safe one
- real credentials must work on both
- user input must come back HTML-escaped, so the demo has no cross-site scripting bug of its own

They run on every push through GitHub Actions.

## Notes

- Passwords are stored in plain text, to keep the demo small and to make the `UNION` leak easy to
  read. A real application stores only salted password hashes.
- The app runs with Flask's debug mode off. The interactive debugger must never be reachable from a
  network.

## Files

- `app.py`: the Flask app with all four pages
- `setup_db.py`: creates `demo.db` with the sample users and products
- `tests/test_app.py`: the attacks, run against both versions

More of my security and AI work: [araf-2919.github.io/Personal-portfolio](https://araf-2919.github.io/Personal-portfolio/)

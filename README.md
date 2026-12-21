# SQL injection demo

A small Flask and SQLite app that shows SQL injection working, and the fix that stops it. Each
feature exists twice: a vulnerable version that builds its query by pasting user input into the SQL
string, and a safe version that uses a parameterized query.

> For learning only. The app listens on 127.0.0.1 and is meant to run on your own machine. Don't
> deploy it, and don't try these inputs on systems you don't own or have permission to test.

## Run it

You need Python 3. SQLite is built into Python, so Flask is the only package to install.

```
pip install flask
python setup_db.py   # creates demo.db with two users and five products
python app.py        # serves the demo on http://127.0.0.1:5000
```

## Endpoints

| Route | What it does |
| --- | --- |
| `/vuln_login` | Login form whose query is built with string interpolation |
| `/safe_login` | The same form, using a parameterized query |
| `/search_vuln?q=...` | Product search that inserts the input into a `LIKE` pattern, then prints the exact SQL it ran |
| `/search_safe?q=...` | The same search, parameterized |

## Try it

**Log in without a password.** On `/vuln_login`, enter this as the username and leave the password
empty:

```
' OR '1'='1' --
```

The query becomes:

```sql
SELECT * FROM users WHERE username = '' OR '1'='1' --' AND password = '';
```

`'1'='1'` is always true and `--` turns the password check into a comment, so every user comes back
and the login succeeds. The same input on `/safe_login` fails, because the parameterized query treats
it as a literal username.

**Read the users table through the search box.** Open this address:

```
http://127.0.0.1:5000/search_vuln?q=x' UNION SELECT id, username || ':' || password FROM users --
```

The `UNION` appends rows from `users` to the product results, so the page lists every username and
password, and the printed SQL shows how the input rewrote the query. On `/search_safe`, the same input
returns nothing.

## The fix

```python
# Vulnerable: the input becomes part of the SQL
query = "SELECT * FROM users WHERE username = '%s' AND password = '%s';" % (u, p)
db.execute(query)

# Safe: placeholders keep the input as data
db.execute("SELECT * FROM users WHERE username = ? AND password = ?;", (u, p))
```

## Notes

- Passwords are stored in plain text to keep the demo small. A real application would store only salted
  password hashes.
- `app.py` runs Flask with `debug=True`, which is fine on your own machine and never safe on a public
  server.

## Files

- `app.py`: the Flask app with all four endpoints
- `setup_db.py`: creates `demo.db` with the sample users and products

More of my security and AI work: [araf-2919.github.io/Personal-portfolio](https://araf-2919.github.io/Personal-portfolio/)

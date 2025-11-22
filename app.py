from flask import Flask, request, g
import sqlite3

DATABASE = 'demo.db'
app = Flask(__name__)

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

INDEX_HTML = (
    "<h2>SQL INJECTION DEMO</h2>"
    "<ul>"
        "<li><a href=\"/vuln_login\">- vulnerable login(string interpolation) (vuln_login)</a></li>"
        "<li><a href=\"/safe_login\"> Safe login(parameterized query) (safe_login)</a></li>"
        "<li><a href=\"/search_vuln?q=Widget\">Vulnerable search (search_vuln)</a></li>"
        "<li><a href=\"/search_safe?q=Widget\">Safe search (Search_safe)</a></li>"
    "</ul>"

    "<p>Open links above to test the demo endpoints</p>"
)

@app.route('/')
def index():
    return INDEX_HTML   

@app.route('/vuln_login', methods=['GET','POST'])
def vuln_login():
    form = (
        "<h3>Vulnerable Login</h3>"
        "<form method='POST'>"
        "Username: <input name='username' type='text'><br>"
        "Password: <input name='password' type='password'><br>"
        "<input type='submit' value='Login'>"
        "</form><pre>{}</pre>"
    )
    if request.method == 'POST':
        u = request.form.get('username', '')
        p = request.form.get('password', '')
        db = get_db()
        #<---intentionally vulnerable: direct string interpolation-->
        query = "SELECT * FROM users WHERE username = '%s' AND password = '%s';"%(u,p)
        try:
            cur = db.execute(query)
            rows = cur.fetchall()
            if rows:
                return form.format("SUCCESS: " + str([dict(r) for r in rows]))
            else:
                return form.format("FAILED")
        except Exception as e:
            return form.format("ERROR: " + str(e))
    return form.format("")

@app.route('/safe_login', methods=['GET','POST'])
def safe_login():
    form = (
        "<h3>Safe login (parameterized)</h3>"
        "<form method = 'POST'>"
        "username: <input name = 'username'><br>"
        "password: <input name = 'password'><br>"
        "<input type = 'submit' value = 'Login'>"
        "</form><pre>{}</pre>"
    )
    if request.method == 'POST':
        u  = request.form.get('username', '')
        p = request.form.get('password', '')
        db = get_db()
        #<---safe: parameterized query-->
        cur = db.execute("SELECT * FROM users WHERE username = ? AND password = ?;", (u, p))
        rows = cur.fetchall()
        if rows:
            return form.format("SUCCESS: " + str([dict(r) for r in rows]))
        else:
            return form.format("FAILED")
    return form.format("")

@app.route('/search_vuln')
def search_vuln():
    q = request.args.get('q','')
    db = get_db()
    #still illustrative/vulnerable: naive insertion into LIKE pattern
    query = "SELECT * FROM products WHERE title LIKE '%%%s%%';" % (q)
    try:
        cur = db.execute(query)
        rows = cur.fetchall()
        items = "<br>".join([f"{r['id']}: {r['title']}" for r in rows])
        return "<h3>Vulnerable search </h3>" + items + "<hr><pre>" + query + "</pre>"
    except Exception as e:
        return "<pre>ERROR: " + str(e) + "</pre>"
    
@app.route('/search_safe')
def search_safe():
    q = request.args.get('q','')
    db = get_db()
    #paramiterized LIKE
    cur = db.execute("SELECT id, title FROM products WHERE title LIKE ?;", (f"%{q}%",))
    rows = cur.fetchall()
    items = "<br>".join([f"{r['id']}: {r['title']}" for r in rows])
    return "<h3>Safe search </h3>" + items

if __name__ == '__main__':
    print("Run setup_db.py first to create demo.db, then run this server locally")
    app.run(host='127.0.0.1', port=5000, debug=True)

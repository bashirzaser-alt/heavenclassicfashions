import os
import sqlite3
from flask import Flask, request, redirect, session, send_file, g
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

app = Flask(__name__)
app.secret_key = "heaven-secret-123"
DATABASE_URL = os.environ.get("DATABASE_URL")
USE_PG = bool(DATABASE_URL)

def kampala_now():
    return datetime.now(ZoneInfo("Africa/Kampala"))

def get_db():
    if "db" not in g:
        if USE_PG:
            import psycopg2
            g.db = psycopg2.connect(DATABASE_URL, sslmode="require")
            g.db.autocommit = True
        else:
            g.db = sqlite3.connect("sales.db")
            g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    cur = db.cursor()
    if USE_PG:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id SERIAL PRIMARY KEY, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id SERIAL PRIMARY KEY, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
    cur.close()

def q(sql, params=()):
    init_db()
    db = get_db()
    if USE_PG:
        import psycopg2.extras
        cur = db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        sql_pg = sql.replace("?", "%s")
        cur.execute(sql_pg, params)
        if sql.strip().upper().startswith("SELECT"):
            rows = cur.fetchall()
            cur.close()
            return rows
        cur.close()
        return []
    else:
        cur = db.cursor()
        cur.execute(sql, params)
        if sql.strip().upper().startswith("SELECT"):
            rows = cur.fetchall()
            cur.close()
            return rows
        db.commit()
        cur.close()
        return []

SHOPS = {"1234": "Shop 1", "5678": "Shop 2", "9999": "ADMIN"}

STYLE = "<style>body{font-family:Arial;background:#f4f4f4;margin:0;padding:15px}.card{background:white;padding:15px;border-radius:10px;max-width:900px;margin:auto;box-shadow:0 2px 8px #ccc}h1,h2,h3{text-align:center}input{width:100%;padding:10px;margin:5px 0;border:1px solid #ccc;border-radius:8px;box-sizing:border-box}button{width:100%;padding:12px;background:#1a237e;color:white;border:none;border-radius:8px;font-size:16px}table{width:100%;border-collapse:collapse}th,td{padding:8px;border-bottom:1px solid #ddd;text-align:left}.del{color:red;text-decoration:none}a{color:#1a237e}</style>"

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if code in SHOPS:
            session["shop"] = SHOPS[code]
            if session["shop"] == "ADMIN":
                return redirect("/admin")
            return redirect("/shop")
        page = STYLE + '<div class="card"><h1>HEAVEN CLASSIC FASHIONS</h1><p style="color:red;text-align:center">Wrong code, try again</p><form method="POST"><input name="code" placeholder="Enter Shop Code" required><button>Login</button></form></div>'
        return page
    page = STYLE + '<div class="card"><h1>HEAVEN CLASSIC FASHIONS</h1><p style="text-align:center">Enter Shop Code</p><form method="POST"><input name="code" placeholder="Enter Shop Code" required><button>Login</button></form></div>'
    return page

@app.route("/shop", methods=["GET", "POST"])
def shop():
    if "shop" not in session or session["shop"] == "ADMIN":
        return redirect("/")
    shop_name = session["shop"]
    today = kampala_now().strftime("%Y-%m-%d")
    if request.method == "POST":
        item = request.form.get("item", "").strip()
        qty = int(request.form.get("qty", 1) or 1)
        price = int(request.form.get("price", 0) or 0)
        now = kampala_now()
        q("INSERT INTO sales (shop, item, qty, price, date, time) VALUES (?,?,?,?,?,?)", (shop_name, item, qty, price, today, now.strftime("%H:%M")))
        return redirect("/shop")
    sales = q("SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC", (shop_name, today))
    total = sum(s["qty"] * s["price"] for s in sales)
    rows = ""
    for s in sales:
        rows += "<tr><td>" + str(s["time"]) + "</td><td>" + str(s["item"]) + "</td><td>" + str(s["qty"]) + "</td><td>" + str(s["qty"] * s["price"]) + "</td><td><a class='del' href='/delete/" + str(s["id"]) + "'>Delete</a></td></tr>"
    if not rows:
        rows = "<tr><td colspan='5'>No sales yet today</td></tr>"
    page = STYLE + '<div class="card"><h2>HEAVEN CLASSIC FASHIONS<br>' + shop_name + '</h2>'
    page += '<p style="text-align:center">' + today + ' | Today Total: UGX ' + str(total) + '</p>'
    page += '<form method="POST"><input name="item" placeholder="Item name - e.g. Long Dress" required><input name="qty" type="number" placeholder="Qty" value="1" required><input name="price" type="number" placeholder="Price UGX - per one" required><button>Add Sale</button></form>'
    page += '<table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>' + rows + '</table>'
    page += '<p style="text-align:center"><a href="/messages">Messages to Boss</a> | <a href="/logout">Logout</a></p></div>'
    return page

@app.route("/admin")
def admin():
    if "shop" not in session or session["shop"] != "ADMIN":
        return redirect("/")
    today = kampala_now().strftime("%Y-%m-%d")
    sales = q("SELECT * FROM sales WHERE date=? ORDER BY id DESC", (today,))
    shop1_sales = [s for s in sales if s["shop"] == "Shop 1"]
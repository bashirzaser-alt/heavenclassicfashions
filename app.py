import os
import sqlite3
from flask import Flask
from flask import request
from flask import redirect
from flask import session
from flask import g
from datetime import datetime
from zoneinfo import ZoneInfo
app = Flask(__name__)
app.secret_key = "heaven-123"
DATABASE_URL = os.environ.get("DATABASE_URL")
USE_PG = bool(DATABASE_URL)
def kampala_now():
    return datetime.now(ZoneInfo("Africa/Kampala"))
def get_db():
    if "db" not in g:
        if USE_PG:
            import psycopg2
            g.db = psycopg2.connect(DATABASE_URL)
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
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
    cur.close()
def q(sql, params=()):
    init_db()
    db = get_db()
    if USE_PG:
        import psycopg2.extras
        cur = db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(sql.replace("?", "%s"), params)
    else:
        cur = db.cursor()
        cur.execute(sql, params)
    if sql.strip().upper().startswith("SELECT"):
        rows = cur.fetchall()
        cur.close()
        return rows
    if not USE_PG:
        db.commit()
    cur.close()
    return []
SHOPS = {"1234": "Shop 1", "5678": "Shop 2", "9999": "ADMIN"}
def header(t):
    return "<h1>HEAVEN CLASSIC FASHIONS</h1><p>" + t + "</p><hr>"
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if code in SHOPS:
            session["shop"] = SHOPS[code]
            if session["shop"] == "ADMIN":
                return redirect("/admin")
            return redirect("/shop")
        return header("WELCOME") + "<p>Wrong code</p>"
    return header("ELEGANCE - CLASS - FASHION") + "<h2>Welcome</h2><form method=POST><input name=code placeholder=Code required><button>Login</button></form>"
@app.route("/shop", methods=["GET", "POST"])
def shop():
    if "shop" not in session:
        return redirect("/")
    if session["shop"] == "ADMIN":
        return redirect("/")
    shop_name = session["shop"]
    today = kampala_now().strftime("%Y-%m-%d")
    if request.method == "POST":
        item = request.form.get("item", "").strip()
        qty = int(request.form.get("qty", 1) or 1)
        price = int(request.form.get("price", 0) or 0)
        tm = kampala_now().strftime("%H:%M")
        q("INSERT INTO sales (shop, item, qty, price, date, time) VALUES (?,?,?,?,?,?)", (shop_name, item, qty, price, today, tm))
        return redirect("/shop")
    sales = q("SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC", (shop_name, today))
    total = 0
    rows = ""
    for s in sales:
        amt = s["qty"] * s["price"]
        total = total + amt
        rows = rows + "<p>" + str(s["time"]) + " " + str(s["item"]) + " x " + str(s["qty"]) + " = UGX " + str(amt) + "</p>"
    if rows == "":
        rows = "<p>No sales yet</p>"
    page = header(shop_name + " - " + today)
    page = page + "<h2>" + shop_name + "</h2><b>Total: UGX " + str(total) + "</b>"
    page = page + "<form method=POST><input name=item placeholder=Item required><input name=qty type=number value=1 required><input name=price type=number placeholder=Price required><button>Add Sale</button></form>"
    page = page + "<h3>What You Sold Today</h3>" + rows
    page = page + "<p><a href=/logout>Logout</a></p>"
    return page
@app.route("/admin")
def admin():
    if "shop" not in session:
        return redirect("/")
    if session["shop"] != "ADMIN":
        return redirect("/")
    today = kampala_now().strftime("%Y-%m-%d")
    sales = q("SELECT * FROM sales WHERE date=? ORDER BY id DESC", (today,))
    t1 = 0
    t2 = 0
    list1 = ""
    list2 = ""
    for s in sales:
        amt = s["qty"] * s["price"]
        txt = "<p>" + str(s["time"]) + " " + str(s["item"]) + " x " + str(s["qty"]) + " = UGX " + str(amt) + "</p>"
        if s["shop"] == "Shop 1":
            t1 = t1 + amt
            list1 = list1 + txt
        else:
            t2 = t2 + amt
            list2 = list2 + txt
    if list1 == "":
        list1 = "<p>Nothing sold yet</p>"
    if list2 == "":
        list2 = "<p>Nothing sold yet</p>"
    page = header("BOSS DASHBOARD - " + today)
    page = page + "<h2>Admin</h2><p>Shop 1: UGX " + str(t1) + "</p><p>Shop 2: UGX " + str(t2) + "</p><p><b>Grand: UGX " + str(t1 + t2) + "</b></p>"
    page = page + "<h3>SHOP 1 SOLD:</h3>" + list1 + "<h3>SHOP 2 SOLD:</h3>" + list2
    page = page + "<p><a href=/logout>Logout</a></p>"
    return page
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
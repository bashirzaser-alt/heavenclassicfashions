import os
import sqlite3
from flask import Flask
from flask import request
from flask import redirect
from flask import session
from flask import send_file
from flask import g
from datetime import datetime
from datetime import timedelta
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
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id SERIAL PRIMARY KEY, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
        cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS msg_type TEXT")
        cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS audio_data TEXT")
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
        try:
            cur.execute("ALTER TABLE messages ADD COLUMN msg_type TEXT")
        except:
            pass
        try:
            cur.execute("ALTER TABLE messages ADD COLUMN audio_data TEXT")
        except:
            pass
    cur.close()


def q(sql, params=()):
    init_db()
    db = get_db()
    cur = db.cursor()
    if USE_PG:
        sql2 = sql.replace("?", "%s")
        cur.execute(sql2, params)
    else:
        cur.execute(sql, params)
    s = sql.strip().upper()
    is_select = s.startswith("SELECT")
    if is_select:
        rows = cur.fetchall()
        if USE_PG:
            cols = [desc[0] for desc in cur.description]
            out = [dict(zip(cols, r)) for r in rows]
            cur.close()
            return out
        cur.close()
        return rows
    if not USE_PG:
        db.commit()
    cur.close()
    return []


SHOPS = {"1234": "Shop 1", "5678": "Shop 2", "9999": "ADMIN"}


def header(t):
    return "<div class=top><h1>HEAVEN CLASSIC FASHIONS</h1><p>" + t + "</p></div>"


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if code in SHOPS:
            session["shop"] = SHOPS[code]
            if session["shop"] == "ADMIN":
                return redirect("/admin")
            return redirect("/shop")
        return header("WELCOME") + "<div class=card><h2>Login</h2><p style=color:red;text-align:center>Wrong code</p><form method=POST><input name=code placeholder=Enter-Shop-Code required><button>Login</button></form></div>"
    return header("ELEGANCE - CLASS - FASHION") + "<div class=card><h2>Welcome Back</h2><p style=text-align:center;color:#666>Enter your shop code</p><form method=POST><input name=code placeholder=Enter-Shop-Code required><button>Login</button></form></div>"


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
        now = kampala_now()
        tm = now.strftime("%H:%M")
        q("INSERT INTO sales (shop, item, qty, price, date, time) VALUES (?,?,?,?,?,?)", (shop_name, item, qty, price, today, tm))
        return redirect("/shop")
    sales = q("SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC", (shop_name, today))
    total = 0
    rows = ""
    for s in sales:
        amt = s["qty"] * s["price"]
        total = total + amt
        rows = rows + "<tr><td>" + str(s["time"]) + "</td><td>" + str(s["item"]) + "</td><td>" + str(s["qty"]) + "</td><td>UGX " + str(amt) + "</td><td><a class=del href=/delete/" + str(s["id"]) + ">Delete</a></td></tr>"
    if rows == "":
        rows = "<tr><td colspan=5>No sales yet today</td></tr>"
    page = header(shop_name.upper() + " - TODAY")
    return page

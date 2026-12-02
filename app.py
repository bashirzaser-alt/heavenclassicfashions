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
STYLE1 = "<meta name=viewport content=width=device-width,initial-scale=1.0>"
STYLE2 = "<style>body{font-family:Arial;background:#0f1663;margin:0;padding:12px}"
STYLE3 = ".top{text-align:center;color:white}.top h1{margin:0;font-size:26px}"
STYLE4 = ".top p{color:#FFD700;font-weight:bold}.logo{width:70px;height:70px}"
STYLE5 = "background:#FFD700;color:#0f1663;border-radius:50%;display:flex;"
STYLE6 = "align-items:center;justify-content:center;font-size:36px;font-weight:900;"
STYLE7 = "margin:0 auto 8px;border:3px solid white}.card{background:white;"
STYLE8 = "padding:20px;border-radius:22px;max-width:520px;margin:14px auto}"
STYLE9 = "h2,h3{text-align:center;color:#0f1663}input{width:100%;padding:14px;"
STYLE10 = "margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}"
STYLE11 = "button{width:100%;padding:15px;background:#0f1663;color:white;border:none;"
STYLE12 = "border-radius:13px;font-size:17px;font-weight:bold}table{width:100%;}"
STYLE13 = "th,td{padding:10px;border-bottom:1px solid #eee;text-align:left}"
STYLE14 = ".del{color:red;text-decoration:none}a{color:#0f1663;font-weight:bold}"
STYLE15 = ".nav{display:flex;gap:8px;margin-top:14px}.nav a{flex:1;text-align:center;"
STYLE16 = "background:#eef0ff;padding:12px;border-radius:13px;font-size:14px}"
STYLE17 = ".msg{border:1px solid #eee;padding:11px;border-radius:13px;margin-bottom:9px}"
STYLE18 = ".swipe{display:flex;overflow-x:auto;gap:14px}.swipe>div{min-width:100%}"
STYLE19 = "@media(min-width:760px){.card{max-width:980px}}</style>"
STYLE = STYLE1 + STYLE2 + STYLE3 + STYLE4 + STYLE5 + STYLE6 + STYLE7 + STYLE8 + STYLE9 + STYLE10 + STYLE11 + STYLE12 + STYLE13 + STYLE14 + STYLE15 + STYLE16 + STYLE17 + STYLE18 + STYLE19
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
        sql2 = sql.replace("?", "%s")
        cur.execute(sql2, params)
    else:
        cur = db.cursor()
        cur.execute(sql, params)
    s = sql.strip().upper()
    if s.startswith("SELECT"):
        rows = cur.fetchall()
        cur.close()
        return rows
    if not USE_PG:
        db.commit()
    cur.close()
    return []
SHOPS = {"1234": "Shop 1", "5678": "Shop 2", "9999": "ADMIN"}
def header(t):
    h = STYLE
    h = h + "<div class=top><div class=logo>H</div>"
    h = h + "<h1>HEAVEN CLASSIC FASHIONS</h1><p>" + t + "</p></div>"
    return h
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if code in SHOPS:
            session["shop"] = SHOPS[code]
            if session["shop"] == "ADMIN":
                return redirect("/admin")
            return redirect("/shop")
        return header
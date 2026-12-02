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
        cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS msg_type TEXT DEFAULT 'text'")
        cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS audio_data TEXT DEFAULT ''")
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
        try:
            cur.execute("ALTER TABLE messages ADD COLUMN msg_type TEXT DEFAULT 'text'")
        except:
            pass
        try:
            cur.execute("ALTER TABLE messages ADD COLUMN audio_data TEXT DEFAULT ''")
        except:
            pass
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

STYLE = "<meta name='viewport' content='width=device-width, initial-scale=1.0'><style>*{box-sizing:border-box}body{font-family:Arial,sans-serif;background:linear-gradient(180deg,#1a237e,#3949ab);margin:0;padding:12px;min-height:100vh}.top{text-align:center;color:white;margin:6px 0 12px}.top h1{margin:0;font-size:24px;letter-spacing:1px}.top p{margin:4px 0 0;color:#FFD700;font-weight:bold;font-size:13px}.card{background:white;padding:16px;border-radius:18px;max-width:520px;margin:auto;box-shadow:0 8px 25px rgba(0,0,0,0.25)}h2{text-align:center;margin:6px 0;font-size:20px;color:#1a237e}h3{text-align:center;color:#1a237e}input{width:100%;padding:13px;margin:6px 0;border:2px solid #e0e0e0;border-radius:12px;font-size:16px}input:focus{border-color:#1a237e;outline:none}button{width:100%;padding:14px;background:#1a237e;color:white;border:none;border-radius:12px;font-size:17px;font-weight:bold;cursor:pointer}button:active{transform:scale(0.98)}.gold{background:#FFD700!important;color:#1a237e!important}.red{background:#b71c1c!important}.green{background:#1b5e20!important}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:9px;border-bottom:1px solid #eee;text-align:left}.del{color:#d32f2f;text-decoration:none;font-weight:bold}a{color:#1a237e;font-weight:bold;text-decoration:none}.totals{display:flex;gap:10px;text-align:center}.totals div{flex:1;padding:14px;border-radius:14px;color:white}.nav{display:flex;gap:8px;margin-top:12px}.nav a{flex:1;text-align:center;background:#f0f0f0;padding:11px;border-radius:12px;font-size:14px}.msg{border:1px solid #eee;padding:10px;border-radius:12px;margin-bottom:8px;background:#fafafa}.swipe{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:14px;padding-bottom:10px}.swipe>div{min-width:100%;scroll-snap-align:start;border-radius:14px;padding:12px}audio{width:100%}@media(min-width:750px){.card{max-width:920px}.top h1{font-size:32px}.top p{font-size:15px}}</style>"

def header(title):
    return "<div class='top'><h1>HEAVEN CLASSIC FASHIONS</h1><p>" + title + "</p></div>"

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if code in SHOPS:
            session["shop"] = SHOPS[code]
            if session["shop"] == "ADMIN":
                return redirect("/admin")
            return redirect("/shop")
        page = header("WELCOME") + '<div class="card"><h2>Login</h2><p style="color:red;text-align:center">Wrong code, try again</p><form method="POST"><input name="code" placeholder="Enter Shop Code" required><button>Login</button></form></div>'
        return page
    page = header("ELEGANCE • CLASS • FASHION") + '<div class="card"><h2>Welcome Back</h2><p style="text-align:center;color:#666">Enter your shop code to continue</p><form method="POST"><input name="code" placeholder="Enter Shop Code - e.g. 1234" required><button>Login</button></form><p style="text-align:center;color:#999;font-size:12px;margin-top:10px">Shop 1 • Shop 2 • Boss Only</p></div>'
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
        rows += "<tr><td>" + str(s["time"]) + "</td><td>" + str(s["item"]) + "</td><td>" + str(s["qty"]) + "</td><td>UGX " + str(s["qty"] * s["price"]) + "</td><td><a class='del' href='/delete/" + str(s["id"]) + "'>Delete</a></td></tr>"
    if not rows:
        rows = "<tr><td colspan='5'>No sales yet today - Add your first sale</td></tr>"
    page = header(shop_name.upper() + " • TODAY") + '<div class="card"><h2>' + shop_name + '</h2>'
    page += '<div style="text-align:center;background:#e8eaf6;padding:12px;border-radius:12px"><small>' + today + '</small><br><b style="font-size:22px;color:#1a237e">Today Total: UGX ' + str(total) + '</b></div>'
    page += '<form method="POST" style="margin-top:12px"><input name="item" placeholder="Item name - e.g. Long Dress" required><input name="qty" type="number" placeholder="Qty" value="1" required><input name="price" type="number" placeholder="Price UGX - per one" required><button class="gold">+ Add Sale</button></form>'
    page += '<h3>Today Sales</h3><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>' + rows + '</table>'
    page += '<div class="nav"><a href="/messages">Messages to Boss</a><a href="/logout">Logout</a></div></div>'
    return page

@app.route("/admin")
def admin():
    if "shop" not in session or session["shop"] != "ADMIN":
        return redirect("/")
    today = kampala_now().strftime("%Y-%m-%d")
    sales = q("SELECT * FROM sales WHERE date=? ORDER BY id DESC", (today,))
    shop1_sales = [s for s in sales if s["shop"] == "Shop 1"]
    shop2_sales = [s for s in sales if s["shop"] == "Shop 2"]
    shop1_total = sum(s["qty"] * s["price"] for s in shop1_sales)
    shop2_total = sum(s["qty"] * s["price"] for s in shop2_sales)
    grand_total = shop1_total + shop2_total
    def best_seller(shop_sales):
        if not shop_sales:
            return "No sales yet"
        counts = {}
        for s in shop_sales:
            counts[s["item"]] = counts.get(s["item"], 0) + s["qty"]
        best = max(counts, key=counts.get)
        return str(best) + " - " + str(counts[best]) + " sold"
    best1 = best_seller(shop1_sales)
    best2 = best_seller(shop2_sales)
    winner = "Tie today"
    winner_color = "#666"
    if shop1_total > shop2_total:
        winner = "Shop 1 is winning today"
        winner_color = "#1a237e"
    elif shop2_total > shop1_total:
        winner = "Shop 2 is winning today"
        winner_color = "#b71c1c"
    def make_rows(shop_sales):
        rows = ""
        for s in shop_sales:
            rows += "<tr><td>" + str(s["time"]) + "</td><td>" + str(s["item"]) + "</td><td>" + str(s["qty"]) + "</td><td>UGX " + str(s["qty"] * s["price"]) + "</td><td><a class='del' href='/delete/" + str(s["id"]) + "'>Delete</a></td></tr>"
        if not rows:
            rows = "<tr><td colspan='5'>No sales yet</td></tr>"
        return rows
    rows1 = make_rows(shop1_sales)
    rows2 = make_rows(shop2_sales)
    page = header("BOSS DASHBOARD • " + today) + '<div class="card"><h2>Admin - Boss Only</h2>'
    page += '<div class="totals"><div style="background:#1a237e"><small>SHOP 1 TOTAL</small><br><b style="font-size:19px">UGX ' + str(shop1_total) + '</b></div><div style="background:#b71c1c"><small>SHOP 2 TOTAL</small><br><b style="font-size:19px">UGX ' + str(shop2_total) + '</b></div></div>'
    page += '<div style="text-align:center;background:#FFF8E1;padding:12px;border-radius:12px;margin-top:10px"><small>GRAND TOTAL TODAY</small><br><b style="font-size:24px;color:#1a237e">UGX ' + str(grand_total) + '</b><br><b style="color:' + winner_color + '">' + winner + '</b></div>'
    page += '<p style="text-align:center;font-size:14px">Best Seller Shop 1: <b>' + best1 + '</b><br>Best Seller Shop 2: <b>' + best2 + '</b></p>'
    page += '<p style="text-align:center;color:#888;font-size:13px">Swipe sideways to see Shop 1 / Shop 2</p>'
    page += '<div class="swipe">'
    page += '<div style="background:#eef2ff"><h3>SHOP 1 - Sales List</h3><p style="text-align:center">Total: UGX ' + str(shop1_total) + ' | Best: ' + best1 + '</p><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>' + rows1 + '</table></div>'
    page += '<div style="background:#ffeeee"><h3>SHOP 2 - Sales List</h3><p style="text-align:center">Total: UGX ' + str(shop2_total) + ' | Best: ' + best2 + '</p><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>' + rows2 + '</table></div>'
    page += '</div>'
    page += '<div class="nav"><a href="/messages">Messages</a><a href="/records">Records 30 Days</a><a href="/logout">Logout</a></div></div>'
    return page

@app.route("/messages", methods=["GET", "POST"])
def messages():
    if "shop" not in session:
        return redirect("/")
    me = session["shop"]
    if request.method == "POST":
        to_shop = request.form.get("to")
        msg = request.form.get("message", "").strip()
        audio_data = request.form.get("audio_data", "")
        if me != "ADMIN":
            to_shop = "ADMIN"
        now = kampala_now()
        if audio_data:
            q("INSERT INTO messages (sender, receiver, message, date, time, msg_type, audio_data) VALUES (?,?,?,?,?,?,?)", (me, to_shop, "Voice message", now.strftime("%Y-%m-%d"), now.strftime("%H:%M"), "voice", audio_data))
        elif msg:
            q("INSERT INTO messages (sender, receiver, message, date, time, msg_type, audio_data) VALUES (?,?,?,?,?,?,?)", (me, to_shop, msg, now.strftime("%Y-%m-%d"), now.strftime("%H:%M"), "text", ""))
        return redirect("/messages")
    if me == "ADMIN":
        all_msgs = q("SELECT * FROM messages ORDER BY id DESC")
    else:
        all_msgs = q("SELECT * FROM messages WHERE sender=? OR receiver=? ORDER BY id DESC", (me, me))
    chat1 = [m for m in all_msgs if m["sender"] in ("ADMIN", "Shop 1") and m["receiver"] in ("ADMIN", "Shop 1")]
    chat2 = [m for m in all_msgs if m["sender"] in ("ADMIN", "Shop 2") and m["receiver"] in ("ADMIN", "Shop 2")]
    def make_chat(msgs, chat_id):
        html = ""
        for m in reversed(msgs):
            who = "YOU (Boss)" if m["sender"] == "ADMIN" else m["sender"]
            mtype = "text"
            try:
                mtype = m["msg_type"]
            except:
                mtype = "text"
            if mtype == "voice":
                audio = ""
                try:
                    audio = m["audio_data"]
                except:
                    audio = ""
                html += "<div class='msg'><b>" + str(who) + "</b> <small>" + str(m["date"]) + " " + str(m["time"]) + " - VOICE</small><br><audio controls src='" + str(audio) + "'></audio></div>"
            else:
                html += "<div class='msg'><b>" + str(who) + "</b> <small>" + str(m["date"]) + " " + str(m["time"]) + "</small><br>" + str(m["message"]) + "</div>"
        if not html:
            html = "<p style='text-align:center;color:#888'>No messages yet - Say hello</p>"
        html += "<form method='POST' id='form-" + chat_id + "'><input type='hidden' name='to' value='" + chat_id + "'><input type='hidden' name='audio_data' id='audio-" + chat_id + "'><input name='message' placeholder='Type message...'><button type='submit'>Send Text</button></form>"
        html += "<button type='button' onclick=\"startRec('" + chat_id + "')\" id='btn-" + chat_id + "' class='red' style='margin-top:8px'>Tap to Record Voice - Tap Again to Stop & Send</button><p
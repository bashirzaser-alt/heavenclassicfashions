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

# ---------- DB ----------
def get_db():
    if "db" not in g:
        if USE_PG:
            import psycopg2, psycopg2.extras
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
        import psycopg2, psycopg2.extras
        cur = db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        # convert ? to %s for postgres if needed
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

STYLE = """
<style>
body{font-family:Arial;background:#f4f4f4;margin:0;padding:15px}
.card{background:white;padding:15px;border-radius:10px;max-width:900px;margin:auto;box-shadow:0 2px 8px #ccc}
h1,h2,h3{text-align:center}
input{width:100%;padding:10px;margin:5px 0;border:1px solid #ccc;border-radius:8px;box-sizing:border-box}
button{width:100%;padding:12px;background:#1a237e;color:white;border:none;border-radius:8px;font-size:16px}
table{width:100%;border-collapse:collapse}
th,td{padding:8px;border-bottom:1px solid #ddd;text-align:left}
.del{color:red;text-decoration:none}
a{color:#1a237e}
</style>
"""

# ---------- LOGIN ----------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if code in SHOPS:
            session["shop"] = SHOPS[code]
            if session["shop"] == "ADMIN":
                return redirect("/admin")
            return redirect("/shop")
        return f"""{STYLE}<div class="card"><h1>HEAVEN CLASSIC FASHIONS</h1><p style="color:red;text-align:center">Wrong code, try again</p><form method="POST"><input name="code" placeholder="Enter Shop Code" required><button>Login</button></form></div>"""
    return f"""{STYLE}<div class="card"><h1>HEAVEN CLASSIC FASHIONS</h1><p style="text-align:center">Enter Shop Code</p><form method="POST"><input name="code" placeholder="Enter Shop Code" required><button>Login</button></form></div>"""

# ---------- SHOP PAGE ----------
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
        rows += f"<tr><td>{s['time']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>{s['qty']*s['price']:,}</td><td><a class='del' href='/delete/{s['id']}'>Delete</a></td></tr>"
    if not rows:
        rows = "<tr><td colspan='5'>No sales yet today</td></tr>"

    return f"""{STYLE}<div class="card"><h2>HEAVEN CLASSIC FASHIONS<br>{shop_name}</h2>
    <p style="text-align:center">{today} | Today's Total: UGX {total:,}</p>
    <form method="POST"><input name="item" placeholder="Item name - e.g. Long Dress" required><input name="qty" type="number" placeholder="Qty" value="1" required><input name="price" type="number" placeholder="Price UGX - per one" required><button>Add Sale</button></form>
    <table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>{rows}</table>
    <p style="text-align:center"><a href="/messages">Messages to Boss</a> | <a href="/logout">Logout</a></p></div>"""

# ---------- ADMIN - SPLIT BY SHOP + SWIPE ----------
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
        return f"{best} - {counts[best]} sold"

    best1 = best_seller(shop1_sales)
    best2 = best_seller(shop2_sales)
    winner = "Tie today"
    if shop1_total > shop2_total:
        winner = "Shop 1 is winning today"
    elif shop2_total > shop1_total:
        winner = "Shop 2 is winning today"

    def make_rows(shop_sales):
        rows = ""
        for s in shop_sales:
            rows += f"<tr><td>{s['time']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>{s['qty']*s['price']:,}</td><td><a class='del' href='/delete/{s['id']}'>Delete</a></td></tr>"
        return rows if rows else "<tr><td colspan='5'>No sales yet</td></tr>"

    rows1 = make_rows(shop1_sales)
    rows2 = make_rows(shop2_sales)

    return f"""{STYLE}<div class="card"><h2>HEAVEN CLASSIC FASHIONS<br>Admin - Boss Only</h2>
    <p style="text-align:center">{today}</p>
    <div style="display:flex;gap:10px;text-align:center">
      <div style="flex:1;background:#1a237e;color:white;padding:12px;border-radius:10px"><b>SHOP 1 TOTAL</b><br>UGX {shop1_total:,}</div>
      <div style="flex:1;background:#b71c1c;color:white;padding:12px;border-radius:10px"><b>SHOP 2 TOTAL</b><br>UGX {shop2_total:,}</div>
    </div>
    <h3>GRAND TOTAL: UGX {grand_total:,}</h3>
    <p style="text-align:center"><b>{winner}</b></p>
    <p style="text-align:center">Best Seller Shop 1: {best1}<br>Best Seller Shop 2: {best2}</p>
    <p style="text-align:center">Swipe sideways 👉 👈</p>
    <div style="display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:15px;padding-bottom:10px">
      <div style="min-width:95%;scroll-snap-align:start;background:#eef2ff;padding:10px;border-radius:10px">
        <h3>SHOP 1 - Sales List</h3><p>Total: UGX {shop1_total:,} | Best: {best1}</p>
        <table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>{rows1}</table>
      </div>
      <div style="min-width:95%;scroll-snap-align:start;background:#ffeeee;padding:10px;border-radius:10px">
        <h3>SHOP 2 - Sales List</h3><p>Total: UGX {shop2_total:,} | Best: {best2}</p>
        <table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>{rows2}</table>
      </div>
    </div>
    <p style="text-align:center"><a href="/messages">Messages</a> | <a href="/records">Records (30 Days)</a> | <a href="/logout">Logout</a></p></div>"""

# ---------- MESSAGES ----------
@app.route("/messages", methods=["GET", "POST"])
def messages():
    if "shop" not in session:
        return redirect("/")
    me = session["shop"]

    if request.method == "POST":
        to_shop = request.form.get("to")
        msg = request.form.get("message", "").strip()
        if msg:
            if me != "ADMIN":
                to_shop = "ADMIN"
            now = kampala_now()
            q("INSERT INTO messages (sender, receiver, message, date, time) VALUES (?,?,?,?,?)", (me, to_shop, msg, now.strftime("%Y-%m-%d"), now.strftime("%H:%M")))
        return redirect("/messages")

    if me == "ADMIN":
        all_msgs = q("SELECT * FROM messages ORDER BY id DESC")
    else:
        all_msgs = q("SELECT * FROM messages WHERE sender=? OR receiver=? ORDER BY id DESC", (me, me))

    chat1 = [m for m in all_msgs if m["sender"] in ("ADMIN", "Shop 1") and m["receiver"] in ("ADMIN", "Shop 1")]
    chat2 = [m for m in all_msgs if m["sender"] in ("ADMIN", "Shop 2") and m["receiver"] in ("ADMIN", "Shop 2")]

    def make_chat(msgs):
        html = ""
        for m in reversed(msgs):
            who = "YOU (Boss)" if m["sender"] == "ADMIN" else m["sender"]
            html += f"<div style='border:1px solid #ddd;padding:8px;border-radius:8px;margin-bottom:6px'><b>{who}</b> <small>{m['date']} {m['time']}</small><br>{m['message']}</div>"
        return html if html else "<p>No messages yet</p>"

    if me == "ADMIN":
        return f"""{STYLE}<div class="card"><h2>HEAVEN CLASSIC FASHIONS<br>Messages - Boss</h2>
        <p style="text-align:center">Swipe sideways 👉 👈</p>
        <div style="display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:15px">
          <div style="min-width:95%;scroll-snap-align:start;background:#eef2ff;padding:10px;border-radius:10px">
            <h3>Chat: Boss ↔ Shop 1</h3>{make_chat(chat1)}
            <form method="POST"><input type="hidden" name="to" value="Shop 1"><input name="message" placeholder="Message Shop 1..." required><button>Send to Shop 1</button></form>
          </div>
          <div style="min-width:95%;scroll-snap-align:start;background:#ffeeee;padding:10px;border-radius:10px">
            <h3>Chat: Boss ↔ Shop 2</h3>{make_chat(chat2)}
            <form method="POST"><input type="hidden" name="to" value="Shop 2"><input name="message" placeholder="Message Shop 2..." required><button>Send to Shop 2</button></form>
          </div>
        </div>
        <p style="text-align:center"><a href="/admin">Back to Admin</a></p></div>"""
    else:
        my_chat = chat1 if me == "Shop 1" else chat2
        return f"""{STYLE}<div class="card"><h2>HEAVEN CLASSIC FASHIONS<br>Messages - {me}</h2>
        <h3>Chat with Boss</h3>{make_chat(my_chat)}
        <form method="POST"><input name="message" placeholder="Message Boss..." required><button>Send to Boss</button></form>
        <p style="text-align:center"><a href="/shop">Back to Shop</a></p></div>"""

# ---------- RECORDS 30 DAYS - SPLIT ----------
@app.route("/records")
def records():
    if "shop" not in session:
        return redirect("/")
    if session["shop"] != "ADMIN":
        return redirect("/shop")
    start = (kampala_now() - timedelta(days=30)).strftime("%Y-%m-%d")
    sales = q("SELECT * FROM sales WHERE date>=? ORDER BY id DESC", (start,))
    # Group by date + shop
    from collections import defaultdict
    daily = defaultdict(lambda: {"Shop 1": 0, "Shop 2": 0})
    for s in sales:
        daily[s["date"]][s["shop"]] += s["qty"] * s["price"]
    rows = ""
    for d in sorted(daily.keys(), reverse=True):
        s1 = daily[d]["Shop 1"]
        s2 = daily[d]["Shop 2"]
        rows += f"<tr><td>{d}</td><td>{s1:,}</td><td>{s2:,}</td><td>{s1+s2:,}</td></tr>"
    if not rows:
        rows = "<tr><td colspan='4'>No records</td></tr>"
    return f"""{STYLE}<div class="card"><h2>HEAVEN CLASSIC FASHIONS<br>Records - Last 30 Days</h2>
    <table><tr><th>Date</th><th>Shop 1 Total</th><th>Shop 2 Total</th><th>Grand Total</th></tr>{rows}</table>
    <p style="text-align:center"><a href="/admin">Back to Admin</a></p></div>"""

# ---------- DELETE / LOGOUT ----------
@app.route("/delete/<int:sid>")
def delete(sid):
    if "shop" not in session:
        return redirect("/")
    if session["shop"] == "ADMIN":
        q("DELETE FROM sales WHERE id=?", (sid,))
        return redirect("/admin")
    else:
        q("DELETE FROM sales WHERE id=? AND shop=?", (sid, session["shop"]))
        return redirect("/shop")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/
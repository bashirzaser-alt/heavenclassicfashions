import os
import smtplib
from email.mime.text import MIMEText
import sqlite3
from flask import Flask
from flask import request
from flask import redirect
from flask import session
from flask import g
from datetime import datetime
from datetime import timedelta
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
def send_monthly_report():
    now = datetime.now()
    last = now.replace(day=1) - timedelta(days=1)
    month_str = last.strftime("%Y-%m")
    month_name = last.strftime("%B %Y")
    sales = q("SELECT * FROM sales WHERE date LIKE ?", (month_str + "%",))
    if not sales:
        return "No sales last month"
    total = sum(s["qty"] * s["price"] for s in sales)
    text = f"Heaven Classic Fashions - {month_name}\n\n"
    for s in sales:
        text += f"{s['date']} - {s['shop']} - {s['item']} - {s['qty']} x {s['price']:,} = {s['qty']*s['price']:,} UGX\n"
    text += f"\nTOTAL: {total:,} UGX"
    msg = MIMEText(text)
    msg["Subject"] = f"Heaven Sales Report - {month_name}"
    msg["From"] = os.environ.get("EMAIL_USER")
    msg["To"] = os.environ.get("REPORT_TO")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(os.environ.get("EMAIL_USER"), os.environ.get("EMAIL_PASS"))
        server.send_message(msg)
    q("DELETE FROM sales WHERE date LIKE ?", (month_str + "%",))
    return f"Sent {month_name} and deleted it"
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
    db = get_db()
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
with app.app_context():
    q("DROP TABLE IF EXISTS messages")
    if USE_PG:
        q("CREATE TABLE IF NOT EXISTS messages (id SERIAL PRIMARY KEY, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
    else:
        q("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")

def header(t):
    s = ""
    s = s + "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
    s = s + "<title>" + t + "</title><style>"
    s = s + "body{background:#0f1663;"
    s = s + "font-family:Arial;"
    s = s + "margin:0;padding:0}"
    s = s + "body{min-height:100vh;"
    s = s + "display:flex;flex-direction:column}"
    s = s + ".card{flex:1;display:flex;"
    s = s + "flex-direction:column;"
    s = s + "justify-content:center}"
    s = s + ".top{text-align:center;"
    s = s + "color:white;"
    s = s + "margin:0;"
    s = s + "padding:18px 14px 14px}"
    s = s + ".top h1{font-family:Georgia,'Times New Roman',serif;"
    s = s + "font-weight:400;"
    s = s + "font-size:34px;"
    s = s + "line-height:1.15;"
    s = s + "letter-spacing:4px;"
    s = s + "color:#FFD700;"
    s = s + "text-shadow:0 2px 8px rgba(0,0,0,.4);"
    s = s + "margin:12px 0 0;"
    s = s + "text-transform:uppercase}"
    s = s + ".brand-line{width:70px;"
    s = s + "height:2px;"
    s = s + "background:linear-gradient(90deg,transparent,#FFD700,transparent);"
    s = s + "margin:12px auto 0}"
    s = s + ".logo{width:82px;"
    s = s + "height:82px;"
    s = s + "background:linear-gradient(135deg,#FFF176,#FFD700,#FF8F00);"
    s = s + "border-radius:50%;"
    s = s + "display:flex;"
    s = s + "align-items:center;"
    s = s + "justify-content:center;"
    s = s + "font-size:42px;"
    s = s + "font-weight:900;"
    s = s + "font-family:Georgia,serif;"
    s = s + "color:#0f1663;"
    s = s + "margin:0 auto;"
    s = s + "border:3px solid #fff;"
    s = s + "box-shadow:0 10px 25px rgba(0,0,0,.35),"
    s = s + "inset 0 2px 6px rgba(255,255,255,.8);"
    s = s + "text-shadow:0 1px 0 #fff}"
    s = s + ".card{background:white;"
    s = s + "border-radius:0;"
    s = s + "max-width:100%;"
    s = s + "margin:0;"
    s = s + "padding:22px;"
    s = s + "color:#222}"
    s = s + "h2,h3{text-align:center;"
    s = s + "color:#0f1663}"
    s = s + "input{width:100%;"
    s = s + "padding:14px;"
    s = s + "margin:7px 0;"
    s = s + "border:2px solid #e0e0e0;"
    s = s + "border-radius:13px;"
    s = s + "font-size:16px}"
    s = s + "button{width:100%;"
    s = s + "padding:15px;"
    s = s + "background:#0f1663;"
    s = s + "color:white;"
    s = s + "border:none;"
    s = s + "border-radius:13px;"
    s = s + "font-size:17px;"
    s = s + "font-weight:bold}"
    s = s + "table{width:100%;"
    s = s + "border-collapse:collapse;"
    s = s + "font-size:15px}"
    s = s + "th,td{padding:10px;"
    s = s + "border-bottom:1px solid #eee;"
    s = s + "text-align:left}"
    s = s + "a{color:#0f1663;"
    s = s + "font-weight:bold;"
    s = s + "text-decoration:none}"
    s = s + ".del{color:#d32f2f;"
    s = s + "background:#ffebeb;"
    s = s + "border:1px solid #ffcaca;"
    s = s + "padding:7px 14px;"
    s = s + "border-radius:9px;"
    s = s + "display:inline-block;"
    s = s + "text-decoration:none;"
    s = s + "font-size:14px;"
    s = s + "font-weight:bold;"
    s = s + "white-space:nowrap}"
    s = s + ".msg{border:1px solid #eee;"
    s = s + "padding:11px;"
    s = s + "border-radius:13px;"
    s = s + "margin-bottom:9px;"
    s = s + "box-sizing:border-box}"
    s = s + "*{box-sizing:border-box}"
    s = s + "body{overflow-x:hidden}"
    s = s + "@media(min-width:768px){"
    s = s + "body{background:#0a0f4d;padding:28px}"
    s = s + ".top{padding:16px 0 22px}"
    s = s + ".top h1{font-size:44px;letter-spacing:8px}"
    s = s + ".card{max-width:1100px;"
    s = s + "margin:0 auto;"
    s = s + "padding:36px 42px;"
    s = s + "border-radius:22px;"
    s = s + "box-shadow:0 20px 50px rgba(0,0,0,.35)}"
    s = s + "input{font-size:18px}"
    s = s + "table{font-size:17px}"
    s = s + "th,td{padding:14px 12px}}"
    s = s + "</style></head><body>"
    s = s + "<div class='top'>"
    s = s + "<div class='logo'>H</div>"
    s = s + "<h1>HEAVEN CLASSIC FASHIONS</h1>"
    s = s + "<div class='brand-line'></div></div>"
    s = s + "<div class='card'>"
    return s
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if code in SHOPS:
            session["shop"] = SHOPS[code]
            if session["shop"] == "ADMIN":
                return redirect("/admin")
            return redirect("/shop")
        return header("WELCOME") + "<div class=card><h2>Login</h2><p>Wrong code</p></div>"
    p = "<div class=card><h2>Welcome Back</h2>"
    p = p + "<form method=POST>"
    p = p + "<input name=code "
    p = p + "placeholder=Enter-Shop-Code required>"
    p = p + "<button>Login</button></form></div>"
    return header("ELEGANCE - CLASS - FASHION") + p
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
        line = "<tr><td>" + str(s["time"]) + "</td>"
        line = line + "<td>" + str(s["item"]) + "</td>"
        line = line + "<td>" + str(s["qty"]) + "</td>"
        line = line + "<td>UGX " + str(amt) + "</td>"
        line = line + "<td><a class=del href=/delete/"
        line = line + str(s["id"]) + ">Delete</a></td></tr>"
        rows = rows + line
    if rows == "":
        rows = "<tr><td colspan=5>No sales yet today</td></tr>"
    page = header(shop_name.upper() + " - TODAY")
    page = page + "<div class=card><h2>" + shop_name + "</h2>"
    page = page + "<p>" + today + "</p>"
    page = page + "<p><b>Today Total: UGX " + str(total) + "</b></p>"
    page = page + "<form method=POST>"
    page = page + "<input name=item placeholder=Item-name required>"
    page = page + "<input name=qty type=number placeholder=Qty required>"
    page = page + "<input name=price type=number placeholder=Price-UGX required>"
    page = page + "<button>+ Add Sale</button></form>"
    page = page + "<h3>What You Sold Today</h3><table>"
    page = page + "<tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"
    page = page + rows + "</table>"
    page = page + "<p><a href=/messages>Messages</a> | "
    page = page + "<a href=/logout>Logout</a></p></div>"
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
    sum1 = {}
    sum2 = {}
    for s in sales:
        amt = s["qty"] * s["price"]
        txt = "<tr><td>" + str(s["time"]) + "</td>"
        txt = txt + "<td>" + str(s["item"]) + "</td>"
        txt = txt + "<td>" + str(s["qty"]) + "</td>"
        txt = txt + "<td>UGX " + str(amt) + "</td>"
        txt = txt + "<td><a class=del href=/delete/"
        txt = txt + str(s["id"]) + ">Delete</a></td></tr>"
        if s["shop"] == "Shop 1":
            t1 = t1 + amt
            list1 = list1 + txt
            sum1[s["item"]] = sum1.get(s["item"], 0) + s["qty"]
        else:
            t2 = t2 + amt
            list2 = list2 + txt
            sum2[s["item"]] = sum2.get(s["item"], 0) + s["qty"]
    if list1 == "":
        list1 = "<tr><td colspan=5>No sales yet</td></tr>"
    if list2 == "":
        list2 = "<tr><td colspan=5>No sales yet</td></tr>"
    s1txt = ""
    for k in sum1:
        s1txt = s1txt + str(k) + " x " + str(sum1[k]) + "<br>"
    s2txt = ""
    for k in sum2:
        s2txt = s2txt + str(k) + " x " + str(sum2[k]) + "<br>"
    if s1txt == "":
        s1txt = "Nothing sold yet"
    if s2txt == "":
        s2txt = "Nothing sold yet"
    page = header("BOSS DASHBOARD - " + today)
    page = page + "<div class=card><h2>Admin - Boss Only</h2>"
    page = page + "<p>Shop 1 Total: UGX " + str(t1) + "</p>"
    page = page + "<p>Shop 2 Total: UGX " + str(t2) + "</p>"
    page = page + "<p><b>Grand Total: UGX " + str(t1 + t2) + "</b></p>"
    page = page + "<h3>What Each Shop Sold</h3>"
    page = page + "<p><b>SHOP 1 SOLD:</b><br>" + s1txt + "</p>"
    page = page + "<p><b>SHOP 2 SOLD:</b><br>" + s2txt + "</p>"
    page = page + "<h3>SHOP 1 Full List</h3><table>" + list1 + "</table>"
    page = page + "<h3>SHOP 2 Full List</h3><table>" + list2 + "</table>"
    page = page + "<p><a href=/messages>Messages</a> | "
    page = page + "<a href=/records>Records</a> | "
    page = page + "<a href=/logout>Logout</a></p></div>"
    return page
@app.route("/messages", methods=["GET", "POST"])
def messages():
    if "shop" not in session:
        return redirect("/")
    me = session["shop"]
    msg = ""
    try:
        cutoff = (kampala_now() - timedelta(days=1)).strftime("%Y-%m-%d")
        q("DELETE FROM messages WHERE date < ?", (cutoff,))
    except:
        pass
    if request.method == "POST":
        msg = request.form.get("message", "").strip()
        now = kampala_now()
        d = now.strftime("%Y-%m-%d")
        tm = now.strftime("%H:%M")
    if msg != "":
        recv = request.form.get("receiver", "ALL") if me == "ADMIN" else "ADMIN"
        q("INSERT INTO messages (sender, receiver, message, date, time) VALUES (%s,%s,%s,%s,%s)", (me, recv, msg, d, tm))
        return redirect("/messages")
    if me == "ADMIN":
        all_msgs = q("SELECT * FROM messages ORDER BY id DESC")
    else:
        all_msgs = q("SELECT * FROM messages WHERE sender=%s OR receiver=%s OR receiver='ALL' OR sender='ADMIN' ORDER BY id DESC", (me, me))
    html = ""
    for m in reversed(all_msgs):
        html = html + "<div class=msg><b>" + str(m["sender"]) + "</b> "
        html = html + "<small>" + str(m["date"]) + " " + str(m["time"]) + "</small><br>"
        html = html + str(m["message"]) + "</div>"
    if html == "":
           html = "<p>No messages yet</p>"
    shops = set()
    for m in all_msgs:
        if m["sender"] != "ADMIN":
            shops.add(m["sender"])
        if m["receiver"] not in ("ADMIN", "ALL"):
            shops.add(m["receiver"])
    shop_select = "<select name=receiver><option value=ALL>ALL Shops</option>" + "".join([f"<option>{s}</option>" for s in sorted(shops)]) + "</select>" if me == "ADMIN" else ""
    page = header("MESSAGES - " + me)
    page = page + "<div class=card><h2>Messages</h2>" + html
    page = page + "<form method=POST>" + shop_select + "<br>"
    page = page + "<input name=message placeholder=Type-message>"
    page = page + "<button>Send Text</button></form>"
    page = page + "<p><a href=/shop>Shop</a> | "
    page = page + "<a href=/admin>Admin</a> | "
    page = page + "<a href=/logout>Logout</a></p></div>"
    return page
@app.route("/records")
def records():
    if "shop" not in session:
        return redirect("/")
    if session["shop"] != "ADMIN":
        return redirect("/shop")
    start = (kampala_now() - timedelta(days=30)).strftime("%Y-%m-%d")
    sales = q("SELECT * FROM sales WHERE date>=? ORDER BY id DESC", (start,))
    from collections import defaultdict
    daily = defaultdict(lambda: {"Shop 1": 0, "Shop 2": 0})
    items = defaultdict(lambda: {"Shop 1": {}, "Shop 2": {}})
    for s in sales:
        daily[s["date"]][s["shop"]] = daily[s["date"]][s["shop"]] + s["qty"] * s["price"]
        dd = items[s["date"]][s["shop"]]
        if s["item"] in dd:
            dd[s["item"]] = dd[s["item"]] + s["qty"]
        else:
            dd[s["item"]] = s["qty"]
    rows = ""
    for d in sorted(daily.keys(), reverse=True):
        s1 = daily[d]["Shop 1"]
        s2 = daily[d]["Shop 2"]
        t1 = ""
        for k in items[d]["Shop 1"]:
            t1 = t1 + str(k) + " x " + str(items[d]["Shop 1"][k]) + "<br>"
        t2 = ""
        for k in items[d]["Shop 2"]:
            t2 = t2 + str(k) + " x " + str(items[d]["Shop 2"][k]) + "<br>"
        if t1 == "":
            t1 = "Nothing"
        if t2 == "":
            t2 = "Nothing"
        line = "<tr><td><b>" + str(d) + "</b></td>"
        line = line + "<td>" + t1 + "<b>UGX " + str(s1) + "</b></td>"
        line = line + "<td>" + t2 + "<b>UGX " + str(s2) + "</b></td>"
        line = line + "<td><b>UGX " + str(s1 + s2) + "</b></td></tr>"
        rows = rows + line
    if rows == "":
        rows = "<tr><td colspan=4>No records</td></tr>"
    page = header("RECORDS - LAST 30 DAYS")
    page = page + "<div class=card><h2>Records</h2>"
    page = page + "<table><tr><th>Date</th><th>Shop 1</th><th>Shop 2</th><th>Total</th></tr>"
    page = page + rows + "</table>"
    page = page + "<p><a href=/admin>Back</a> | "
    page = page + "<a href=/logout>Logout</a></p></div>"
    return page
@app.route("/delete/<int:sid>")
def delete(sid):
    if "shop" not in session:
        return redirect("/")
    if session["shop"] == "ADMIN":
        q("DELETE FROM sales WHERE id=?", (sid,))
        return redirect("/admin")
    q("DELETE FROM sales WHERE id=? AND shop=?", (sid, session["shop"]))
    return redirect("/shop")
@app.route("/send-report")
def send_report_route():
    if "shop" not in session or session["shop"] != "ADMIN":
        return redirect("/")
    return send_monthly_report()
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
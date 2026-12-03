import os
import smtplib
import base64
from email.mime.text import MIMEText
import sqlite3
from flask import Flask, request, redirect, session, g
from datetime import datetime, timedelta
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
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id SERIAL PRIMARY KEY, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS photos (id SERIAL PRIMARY KEY, shop TEXT, caption TEXT, image TEXT, date TEXT, time TEXT)")
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS photos (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, caption TEXT, image TEXT, date TEXT, time TEXT)")
    if not USE_PG:
        db.commit()
    cur.close()

def q(sql, params=()):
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

def send_monthly_report():
    now = kampala_now()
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

SHOPS = {"1234": "Shop 1", "5678": "Shop 2", "9999": "ADMIN"}

def one_message_box(m):
    return f"<div style='background:white;padding:10px;border-radius:10px;margin-bottom:8px'><b>{m['sender']}</b> <small>{m['date']} {m['time']}</small><br>{m['message']}</div>"

def messages_box(me):
    try:
        cutoff = (kampala_now() - timedelta(days=1)).strftime("%Y-%m-%d")
        q("DELETE FROM messages WHERE date < ?", (cutoff,))
    except Exception:
        pass
    if me != "ADMIN":
        msgs = q("SELECT * FROM messages WHERE sender='ADMIN' OR receiver='ALL' ORDER BY id DESC LIMIT 5", ())
        html = "<div style='background:#fff3cd;padding:12px;border-radius:12px;margin-bottom:12px'><b>Messages</b><br><br>"
        if not msgs:
            html += "No new messages"
        else:
            for m in msgs:
                html += one_message_box(m)
        html += "</div>"
        return html
    msgs1 = q("SELECT * FROM messages WHERE sender='Shop 1' OR receiver='Shop 1' OR receiver='ALL' ORDER BY id DESC LIMIT 5", ())
    msgs2 = q("SELECT * FROM messages WHERE sender='Shop 2' OR receiver='Shop 2' ORDER BY id DESC LIMIT 5", ())
    html = "<div style='background:#eef1ff;padding:12px;border-radius:12px;margin-bottom:12px'><b>SHOP 1 MESSAGES</b><br><br>"
    if not msgs1:
        html += "No messages from Shop 1"
    else:
        for m in msgs1:
            html += one_message_box(m)
    html += "<form method=POST action=/quick-reply><input type=hidden name=receiver value='Shop 1'><input name=message placeholder='Type message...' required><button>Reply</button></form></div>"
    html += "<div style='background:#fff3cd;padding:12px;border-radius:12px;margin-bottom:12px'><b>SHOP 2 MESSAGES</b><br><br>"
    if not msgs2:
        html += "No messages from Shop 2"
    else:
        for m in msgs2:
            html += one_message_box(m)
    html += "<form method=POST action=/quick-reply><input type=hidden name=receiver value='Shop 2'><input name=message placeholder='Type message...' required><button>Reply</button></form></div>"
    return html

@app.route("/quick-reply", methods=["POST"])
def quick_reply():
    if "shop" not in session:
        return redirect("/")
    me = session["shop"]
    msg = request.form.get("message", "").strip()
    if msg != "":
        now = kampala_now()
        q("INSERT INTO messages (sender, receiver, message, date, time) VALUES (?,?,?,?,?)", (me, request.form.get("receiver", "ALL") if me == "ADMIN" else "ADMIN", msg, now.strftime("%Y-%m-%d"), now.strftime("%H:%M")))
    if me == "ADMIN":
        return redirect("/admin")
    return redirect("/shop")

@app.route("/upload-photo", methods=["POST"])
def upload_photo():
    if "shop" not in session:
        return redirect("/")
    if session["shop"] == "ADMIN":
        return redirect("/admin")
    me = session["shop"]
    caption = request.form.get("caption", "").strip()
    f = request.files.get("photo")
    if f and f.filename != "":
        data = f.read()
        if len(data) <= 800000:
            b64 = base64.b64encode(data).decode()
            mime = f.mimetype or "image/jpeg"
            img = f"data:{mime};base64,{b64}"
            now = kampala_now()
            q("INSERT INTO photos (shop, caption, image, date, time) VALUES (?,?,?,?,?)", (me, caption, img, now.strftime("%Y-%m-%d"), now.strftime("%H:%M")))
    return redirect("/shop")

@app.route("/send-whatsapp", methods=["POST"])
def send_whatsapp():
    if "shop" not in session:
        return redirect("/")
    if session["shop"] == "ADMIN":
        return redirect("/admin")
    me = session["shop"]
    now = kampala_now()
    d = now.strftime("%Y-%m-%d")
    tm = now.strftime("%H:%M")
    msg = request.form.get("message", "").strip()
    if msg != "":
        q("INSERT INTO messages (sender, receiver, message, date, time) VALUES (?,?,?,?,?)", (me, "ADMIN", msg, d, tm))
    f = request.files.get("photo")
    if f and f.filename != "":
        data = f.read()
        if len(data) <= 800000:
            b64 = base64.b64encode(data).decode()
            mime = f.mimetype or "image/jpeg"
            img = f"data:{mime};base64,{b64}"
            caption = msg if msg != "" else "Photo"
            q("INSERT INTO photos (shop, caption, image, date, time) VALUES (?,?,?,?,?)", (me, caption, img, d, tm))
    return redirect("/shop")

def photos_box(me):
    try:
        cutoff = (kampala_now() - timedelta(days=1)).strftime("%Y-%m-%d")
        q("DELETE FROM photos WHERE date < ?", (cutoff,))
    except Exception:
        pass
    if me != "ADMIN":
        return ""
    html = ""
    for shopname in ["Shop 1", "Shop 2"]:
        msgs = q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC LIMIT 5", (shopname,))
        html += f"<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px'><b>PHOTOS FROM {shopname.upper()}</b><br><br>"
        if not msgs:
            html += "No photos yet"
        else:
            for p in msgs:
                html += f"<div style='background:white;padding:8px;border-radius:10px;margin-bottom:8px'><b>{p['caption']}</b> <small>{p['date']} {p['time']}</small><br><img src=\"{p['image']}\" style='width:100%;border-radius:10px;margin-top:6px'></div>"
        html += "</div>"
    return html

def whatsapp_box(me):
    if me == "ADMIN":
        return messages_box(me) + photos_box(me)
    try:
        cutoff = (kampala_now() - timedelta(days=1)).strftime("%Y-%m-%d")
        q("DELETE FROM messages WHERE date < ?", (cutoff,))
        q("DELETE FROM photos WHERE date < ?", (cutoff,))
    except Exception:
        pass
    html = messages_box(me)
    html += """
    <form method=POST action=/send-whatsapp enctype=multipart/form-data style='display:flex;gap:6px;align-items:center;background:white;padding:8px;border-radius:30px;border:1px solid #ddd'>
      <input name=message placeholder='Type message...' style='flex:1;border:none;outline:none;margin:0;padding:12px 10px;font-size:16px;border-radius:20px;background:#f0f0f0'>
      <input type=file id=camInput name=photo accept='image/*' capture='environment' style='display:none' onchange="document.getElementById('photoName').innerText='Photo ready';document.getElementById('photoName').style.display='block'">
      <label for=camInput style='width:48px;height:48px;min-width:48px;background:#e8f5e9;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:24px;cursor:pointer'>📷</label>
      <button type=submit style='width:48px;height:48px;min-width:48px;border-radius:50%;padding:0;font-size:20px'>➤</button>
    </form>
    <p id=photoName style='display:none;text-align:center;color:green;font-weight:bold;margin:6px 0 0'></p>
    """
    pics = q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC LIMIT 3", (me,))
    if pics:
        for p in pics:
            html += f"<div style='background:white;padding:8px;border-radius:10px;margin-top:8px'><b>{p['caption']}</b><br><img src=\"{p['image']}\" style='width:100%;border-radius:10px;margin-top:6px'></div>"
    return html

def header(t):
    s = ""
    s = s + "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
    s = s + "<title>" + t + "</title><style>"
    s = s + "body{background:#0f1663;font-family:Arial;margin:0;padding:0}"
    s = s + "body{min-height:100vh;display:flex;flex-direction:column}"
    s = s + ".top{text-align:center;color:white;margin:0;padding:18px 14px 14px}"
    s = s + ".top h1{font-family:Georgia,'Times New Roman',serif;font-weight:400;font-size:34px;line-height:1.15;letter-spacing:4px;color:#FFD700;text-shadow:0 2px 8px rgba(0,0,0,.4);margin:12px 0 0;text-transform:uppercase}"
    s = s + ".brand-line{width:70px;height:2px;background:linear-gradient(90deg,transparent,#FFD700,transparent);margin:12px auto 0}"
    s = s + ".logo{width:82px;height:82px;background:linear-gradient(135deg,#FFF176,#FFD700,#FF8F00);border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:42px;font-weight:900;font-family:Georgia,serif;color:#0f1663;margin:0 auto;border:3px solid #fff;box-shadow:0 10px 25px rgba(0,0,0,.35),inset 0 2px 6px rgba(255,255,255,.8);text-shadow:0 1px 0 #fff}"
    s = s + ".card{background:white;border-radius:0;max-width:100%;margin:0;padding:22px;color:#222}"
    s = s + "h2,h3{text-align:center;color:#0f1663}"
    s = s + "input,select{width:100%;padding:14px;margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}"
    s = s + "button{width:100%;padding:15px;background:#0f1663;color:white;border:none;border-radius:13px;font-size:17px;font-weight:bold}"
    s = s + "table{width:100%;border-collapse:collapse;font-size:15px}"
    s = s + "th,td{padding:10px;border-bottom:1px solid #eee;text-align:left}"
    s = s + "a{color:#0f1663;font-weight:bold;text-decoration:none}"
    s = s + ".del{color:#d32f2f;background:#ffebeb;border:1px solid #ffcaca;padding:7px 14px;border-radius:9px;display:inline-block;text-decoration:none;font-size:14px;font-weight:bold;white-space:nowrap}"
    s = s + ".msg{border:1px solid #eee;padding:11px;border-radius:13px;margin-bottom:9px;box-sizing:border-box}"
    s = s + "*{box-sizing:border-box}"
    s = s + "body{overflow-x:hidden}"
    s = s + "@media(min-width:768px){body{background:#0a0f4d;padding:28px}.top{padding:16px 0 22px}.top h1{font-size:44px;letter-spacing:8px}.card{max-width:1100px;margin:0 auto;padding:36px 42px;border-radius:22px;box-shadow:0 20px 50px rgba(0,0,0,.35)}input{font-size:18px}table{font-size:17px}th,td{padding:14px 12px}}"
    s = s + "</style></head><body>"
    s = s + "<div class='top'><div class='logo'>H</div><h1>HEAVEN CLASSIC FASHIONS</h1><div class='brand-line'></div></div>"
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
        return header("WELCOME") + "<div class=card><h2>Login</h2><p style='text-align:center;color:red'>Wrong code</p><p style='text-align:center'><a href=/>Try Again</a></p></div>"
    p = "<div class=card><h2>Welcome Back</h2>"
    p = p + "<form method=POST>"
    p = p + "<input name=code placeholder=Enter-Shop-Code required>"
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
        rows += f"<tr><td>{s['time']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>UGX {amt:,}</td><td><a class=del href=/delete/{s['id']}>Delete</a></td></tr>"
    if rows == "":
        rows = "<tr><td colspan=5>No sales yet today</td></tr>"
    page = header(shop_name.upper() + " - TODAY")
    page += f"<div class=card><h2>{shop_name}</h2><p>{today}</p>"
    page += f"<p><b>Today Total: UGX {total:,}</b></p>"
    page += "<form method=POST><input name=item placeholder=Item-name required><input name=qty type=number placeholder=Qty required><input name=price type=number placeholder=Price-UGX required><button>+ Add Sale</button></form>"
    page += whatsapp_box(shop_name)
    page += "<h3>What You Sold Today</h3><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>" + rows + "</table>"
    page += "<p><a href=/messages>Messages</a> | <a href=/logout>Logout</a></p></div>"
    return page

@app.route("/admin")
def admin():
    try:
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
            try:
                qty = int(s["qty"] or 0)
                price = int(s["price"] or 0)
                amt = qty * price
                shopname = str(s["shop"] or "")
                itemname = str(s["item"] or "")
                timetxt = str(s["time"] or "")
                sid = s["id"]
            except Exception:
                continue
            txt = f"<tr><td>{timetxt}</td><td>{itemname}</td><td>{qty}</td><td>UGX {amt:,}</td><td><a class=del href=/delete/{sid}>Delete</a></td></tr>"
            if shopname == "Shop 1":
                t1 = t1 + amt
                list1 = list1 + txt
                sum1[itemname] = sum1.get(itemname, 0) + qty
            else:
                t2 = t2 + amt
                list2 = list2 + txt
                sum2[itemname] = sum2.get(itemname, 0) + qty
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
        page += "<div class=card><h2>Admin - Boss Only</h2>"
        page += f"<p>Shop 1 Total: UGX {t1:,}</p><p>Shop 2 Total: UGX {t2:,}</p><p><b>Grand Total: UGX {t1 + t2:,}</b></p>"
        page += messages_box("ADMIN")
        page += photos_box("ADMIN")
        page += "<h3>What Each Shop Sold</h3>"
        page += f"<p><b>SHOP 1 SOLD:</b><br>{s1txt}</p>"
        page += f"<p><b>SHOP 2 SOLD:</b><br>{s2txt}</p>"
        page += f"<h3>SHOP 1 Full List</h3><table>{list1}</table>"
        page += f"<h3>SHOP 2 Full List</h3><table>{list2}</table>"
        page += "<p><a href=/messages>Messages</a> | <a href=/records>Records</a> | <a href=/logout>Logout</a></p></div>"
        return page
    except Exception as e:
        return f"ADMIN ERROR: {e}"

@app.route("/messages", methods=["GET", "POST"])
def messages():
    if "shop" not in session:
        return redirect("/")
    me = session["shop"]
    try:
        cutoff = (kampala_now() - timedelta(days=1)).strftime("%Y-%m-%d")
        q("DELETE FROM messages WHERE date < ?", (cutoff,))
    except Exception:
        pass
    if request.method == "POST":
        msg = request.form.get("message", "").strip()
        if msg != "":
            now = kampala_now()
            recv = request.form.get("receiver", "ALL") if me == "ADMIN" else "ADMIN"
            q("INSERT INTO messages (sender, receiver, message, date, time) VALUES (?,?,?,?,?)", (me, recv, msg, now.strftime("%Y-%m-%d"), now.strftime("%H:%M")))
            return redirect("/messages")
    if me == "ADMIN":
        all_msgs = q("SELECT * FROM messages ORDER BY id DESC")
    else:
        all_msgs = q("SELECT * FROM messages WHERE sender=? OR receiver=? OR receiver='ALL' OR sender='ADMIN' ORDER BY id DESC", (me, me))
    html = ""
    for m in reversed(all_msgs):
        html = html + "<div class=msg><b>" + str(m["sender"]) + "</b> "
        html = html + "<small>" + str(m["date"]) + " " + str(m["time"]) + "</small><br>"
        html = html + str(m["message"]) + "</div>"
    if html == "":
        html = "<p>No messages yet</p>"
    page = header("MESSAGES")
    page = page + "<div class=card><h2>Messages</h2>"
    page = page + "<form method=POST><input name=message placeholder='Type message...' required>"
    if me == "ADMIN":
        page = page + "<select name=receiver><option value='ALL'>ALL Shops</option><option value='Shop 1'>Shop 1</option><option value='Shop 2'>Shop 2</option></select>"
    page = page + "<button>Send Message</button></form><hr>" + html
    back = "/admin" if me == "ADMIN" else "/shop"
    page = page + f"<p><a href={back}>Back</a> | <a href=/logout>Logout</a></p></div>"
    return page
@app.route("/delete/<int:sale_id>")
def delete_sale(sale_id):
    if "shop" not in session:
        return redirect("/")
    q("DELETE FROM sales WHERE id=?", (sale_id,))
    if session["shop"] == "ADMIN":
        return redirect("/admin")
    return redirect("/shop")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/records")
def records():
    if "shop" not in session:
        return redirect("/")
    if session["shop"] != "ADMIN":
        return redirect("/")
    sales = q("SELECT * FROM sales ORDER BY date DESC, id DESC LIMIT 200")
    rows = ""
    total = 0
    for s in sales:
        amt = s["qty"] * s["price"]
        total = total + amt
        rows = rows + f"<tr><td>{s['date']}</td><td>{s['time']}</td><td>{s['shop']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>UGX {amt:,}</td></tr>"
    if rows == "":
        rows = "<tr><td colspan=6>No records yet</td></tr>"
    page = header("RECORDS")
    page = page + f"<div class=card><h2>All Records</h2><p><b>Total (last 200): UGX {total:,}</b></p>"
    page = page + "<table><tr><th>Date</th><th>Time</th><th>Shop</th><th>Item</th><th>Qty</th><th>Total</th></tr>" + rows + "</table>"
    page = page + "<p><a href=/admin>Back to Admin</a> | <a href=/logout>Logout</a></p></div>"
    return page

@app.route("/send-report")
def send_report_route():
    if "shop" not in session or session["shop"] != "ADMIN":
        return redirect("/")
    return send_monthly_report()

with app.app_context():
    init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
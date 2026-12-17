import os
import smtplib
import base64
from email.mime.text import MIMEText
import sqlite3
from flask import Flask, request, redirect, session, g, jsonify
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
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id SERIAL PRIMARY KEY, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT, client_id TEXT UNIQUE)")
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id SERIAL PRIMARY KEY, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS photos (id SERIAL PRIMARY KEY, shop TEXT, caption TEXT, image TEXT, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS orders (id SERIAL PRIMARY KEY, customer TEXT, item TEXT, qty INTEGER, price INTEGER, total INTEGER, paid INTEGER, balance INTEGER, status TEXT, shop TEXT, date TEXT, time TEXT)")
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT, client_id TEXT UNIQUE)")
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS photos (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, caption TEXT, image TEXT, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT, item TEXT, qty INTEGER, price INTEGER, total INTEGER, paid INTEGER, balance INTEGER, status TEXT, shop TEXT, date TEXT, time TEXT)")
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

SHOPS = {"1234": "Shop 1", "5678": "Shop 2", "9999": "ADMIN"}
# ============ NEW LOGO - HEAVEN CLASS FASHIONS ============
LOGO_HTML = """
<div style='text-align:center;padding:18px 10px 8px'>
  <div style='width:110px;height:110px;margin:0 auto;background:linear-gradient(145deg,#FFF8C5,#FFD700 40%,#FF8F00 75%,#B8860B);border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;border:3px solid #fff;box-shadow:0 12px 28px rgba(0,0,0,.4), inset 0 3px 8px rgba(255,255,255,.9);position:relative'>
    <div style='font-size:22px;line-height:1;margin-top:-6px'>👑</div>
    <div style='font-family:Georgia,serif;font-size:28px;font-weight:900;color:#0f1663;letter-spacing:1px;line-height:1;margin-top:2px'>HCF</div>
    <div style='font-size:16px;line-height:1'>👗</div>
    <div style='position:absolute;bottom:8px;font-size:8px;letter-spacing:2px;color:#0f1663;font-weight:bold'>EST • KAMPALA</div>
  </div>
  <h1 style="font-family:Georgia,'Times New Roman',serif;font-weight:400;font-size:30px;line-height:1.1;letter-spacing:4px;color:#FFD700;text-shadow:0 2px 8px rgba(0,0,0,.5);margin:12px 0 0;text-transform:uppercase">HEAVEN CLASS<br><span style='font-size:20px;letter-spacing:8px'>FASHIONS</span></h1>
  <div style='width:90px;height:2px;background:linear-gradient(90deg,transparent,#FFD700,transparent);margin:10px auto 0'></div>
  <div style='color:#fff;font-size:11px;letter-spacing:4px;margin-top:6px;opacity:.9'>ELEGANCE • CLASS • FASHION • INTERNATIONAL</div>
</div>
"""

def header(t):
    s = "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
    s += "<title>" + t + " - HEAVEN CLASS FASHIONS</title><style>"
    s += "body{background:#0f1663;font-family:Arial;margin:0;padding:0;min-height:100vh;display:flex;flex-direction:column}"
    s += ".card{background:white;border-radius:0;max-width:100%;margin:0;padding:22px;color:#222}"
    s += "h2,h3{text-align:center;color:#0f1663}"
    s += "input,select{width:100%;padding:14px;margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}"
    s += "button{width:100%;padding:15px;background:#0f1663;color:white;border:none;border-radius:13px;font-size:17px;font-weight:bold}"
    s += "table{width:100%;border-collapse:collapse;font-size:15px}"
    s += "th,td{padding:10px;border-bottom:1px solid #eee;text-align:left}"
    s += "
@app.route("/shop", methods=["GET", "POST"])
def shop():
    if "shop" not in session:
        return redirect("/")
    if session["shop"] == "ADMIN":
        return redirect("/admin")
    shop_name = session["shop"]
    today = kampala_now().strftime("%Y-%m-%d")
    if request.method == "POST":
        item = request.form.get("item", "").strip()
        qty = int(request.form.get("qty", 1) or 1)
        price = int(request.form.get("price", 0) or 0)
        tm = kampala_now().strftime("%H:%M")
        cid = f"{shop_name}-{today}-{tm}-{item}-{qty}-{price}-{datetime.now().timestamp()}"
        q("INSERT INTO sales (shop, item, qty, price, date, time, client_id) VALUES (?,?,?,?,?,?,?)", (shop_name, item, qty, price, today, tm, cid))
        return redirect("/shop")
    sales = q("SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC", (shop_name, today))
    total = sum(s["qty"]*s["price"] for s in sales)
    rows = ""
    for s in sales:
        amt = s["qty"] * s["price"]
        rows += f"<tr><td>{s['time']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>UGX {amt:,}</td><td><a class=del href=/delete/{s['id']}>Delete</a></td></tr>"
    if rows == "":
        rows = "<tr><td colspan=5>No sales yet today</td></tr>"
    page = header(shop_name.upper() + " - HEAVEN CLASS FASHIONS")
    page += NET_BAR
    page += f"<div class=card><h2>{shop_name} - HEAVEN CLASS FASHIONS</h2><p style='text-align:center'>{today}</p>"
    page += f"<p style='text-align:center'><b>Today Total: UGX {total:,}</b></p>"
    page += "<form id=hcf-sale-form method=POST><input id=hcf-item name=item placeholder='Item name - e.g. Kataayi Long' required><input id=hcf-qty name=qty type=number placeholder='Qty' required><input id=hcf-price name=price type=number placeholder='Price UGX' required><button>+ Add Sale ✅</button></form>"
    page += "<h3>What You Sold Today</h3><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>" + rows + "</table>"
    page += "<p style='text-align:center'><a href=/logout>Logout</a></p></div>"
    page += """
<script>
document.getElementById('hcf-sale-form').addEventListener('submit', function(e){
  if(!navigator.onLine){
    e.preventDefault();
    let item=document.getElementById('hcf-item').value.trim();
    let qty=parseInt(document.getElementById('hcf-qty').value||1);
    let price=parseInt(document.getElementById('hcf-price').value||0);
    if(!item||!price){ alert('Enter item and price'); return; }
    let now=new Date();
    let sale={shop:"SHOPNAME", item:item, qty:qty, price:price, date:now.toISOString().slice(0,10), time:now.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}), client_id:'offline-'+Date.now()+'-'+Math.random()};
    let p=hcfGetPending(); p.push(sale); hcfSetPending(p);
    alert('Sale Saved OFFLINE ✅ Will sync when data comes back');
    document.getElementById('hcf-item').value=''; document.getElementById('hcf-price').value='';
    hcfShowBar(); location.reload();
  }
});
</script>
""".replace("SHOPNAME", shop_name)
    page += OFFLINE_JS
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

@app.route("/admin")
def admin():
    if "shop" not in session or session["shop"] != "ADMIN":
        return redirect("/shop")
    today = kampala_now().strftime("%Y-%m-%d")
    sales = q("SELECT * FROM sales WHERE date=? ORDER BY id DESC", (today,))
    t1=0; t2=0; list
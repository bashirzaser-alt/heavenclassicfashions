import os, sqlite3, io
from flask import Flask, request, redirect, session, send_file
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

app = Flask(__name__)
app.secret_key = "heaven-secret-123"

DATABASE_URL = os.environ.get("DATABASE_URL")
USE_PG = bool(DATABASE_URL)

def kampala_now():
    return datetime.now(ZoneInfo("Africa/Kampala"))

# --- DB ---
from flask import g
def get_db():
    if USE_PG:
        import psycopg2, psycopg2.extras
        if "db" not in g:
            g.db = psycopg2.connect(DATABASE_URL, sslmode="require")
            g.db.autocommit = True
        return g.db
    else:
        if "db" not in g:
            g.db = sqlite3.connect("sales.db")
            g.db.row_factory = sqlite3.Row
        return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db: db.close()

def init_db():
    db = get_db()
    cur = db.cursor()
    if USE_PG:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id SERIAL PRIMARY KEY, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
        db.commit()
    cur.close()

def q(sql, params=()):
    init_db()
    db = get_db()
    if USE_PG:
        import psycopg2.extras
        cur = db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        sql = sql.replace("?", "%s")
        cur.execute(sql, params)
        if sql.strip().upper().startswith("SELECT"):
            rows = cur.fetchall(); cur.close(); return rows
        else:
            cur.close(); return []
    else:
        cur = db.cursor()
        cur.execute(sql, params)
        if sql.strip().upper().startswith("SELECT"):
            rows = cur.fetchall(); cur.close(); return rows
        else:
            db.commit(); cur.close(); return []

SHOPS = {"1234":"Shop 1","5678":"Shop 2"}
ADMIN = "9999"

STYLE = """
<meta name='viewport' content='width=device-width, initial-scale=1.0'>
<link rel='manifest' href='/manifest.json'>
<meta name='theme-color' content='#1a237e'>
<link rel='apple-touch-icon' href='/icon.png'>
<link rel='icon' href='/icon.png'>
<style>
body{font-family:Arial;background:#f4f6ff;margin:0;padding:15px}
.card{background:white;padding:15px;border-radius:12px;box-shadow:0 2px 8px #ccc;margin-bottom:15px}
h1{color:#1a237e;text-align:center}
h2{color:#1a237e}
input,button{padding:12px;width:100%;margin:5px 0;border-radius:8px;border:1px solid #ccc;font-size:16px;box-sizing:border-box}
button{background:#1a237e;color:white;border:none;font-weight:bold}
table{width:100%;border-collapse:collapse} td,th{padding:8px;border-bottom:1px solid #eee;text-align:left}
.del{background:#e53935;color:white;padding:5px 10px;border-radius:6px;text-decoration:none;font-size:14px}
.total{font-size:22px;font-weight:bold;color:#1a237e;text-align:center}
a{color:#1a237e}
</style>
"""

@app.route("/", methods=["GET","POST"])
def login():
    if request.method=="POST":
        code=request.form.get("code","").strip()
        if code in SHOPS:
            session["shop"]=SHOPS[code]; return redirect("/shop")
        if code==ADMIN:
            session["shop"]="ADMIN"; return redirect("/admin")
        return STYLE+"<div class='card'><h1>Heaven Classic Fashions</h1><p style='color:red;text-align:center'>Wrong code!</p><a href='/'>Try again</a></div>"
    return STYLE+"""<div class='card'><h1>👗 Heaven Classic Fashions</h1><p style='text-align:center'>Enter Shop Code</p>
    <form method='post'><input name='code' placeholder='Enter code' inputmode='numeric'><button>Login</button></form></div>"""

@app.route("/shop", methods=["GET","POST"])
def shop():
    if "shop" not in session or session["shop"]=="ADMIN": return redirect("/")
    shop=session["shop"]
    today=kampala_now().strftime("%Y-%m-%d")
    if request.method=="POST":
        item=request.form.get("item","").strip()
        qty=int(request.form.get("qty",1) or 1)
        price=int(request.form.get("price",0) or 0)
        now=kampala_now().strftime("%H:%M")
        q("INSERT INTO sales (shop,item,qty,price,date,time) VALUES (?,?,?,?,?,?)",(shop,item,qty,price,today,now))
        return redirect("/shop")
    sales=q("SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC",(shop,today))
    total=sum(s["qty"]*s["price"] for s in sales)
    rows=""
    for s in sales:
        rows+=f"<tr><td>{s['time']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>{s['qty']*s['price']:,}</td><td><a class='del' href='/delete/{s['id']}'>❌</a></td></tr>"
    return STYLE+f"""<div class='card'><h2>{shop} - Today</h2><div class='total'>Today's Total: UGX {total:,}</div><p style='text-align:center'>📅 {today} | 🕐 Kampala Time</p>
    <a href='/records'>📅 Records (30 Days)</a> | <a href='/logout'>Logout</a></div>
    <div class='card'><form method='post'><input name='item' placeholder='Item name' required><input name='qty' type='number' placeholder='Qty' value='1' required><input name='price' type='number' placeholder='Price UGX' required><button>Add Sale</button></form></div>
    <div class='card'><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>{rows}</table></div>"""

@app.route("/delete/<int:sid>")
def delete(sid):
    if "shop" not in session: return redirect("/")
    shop=session["shop"]
    if shop=="ADMIN":
        q("DELETE FROM sales WHERE id=?",(sid,))
        return redirect("/admin")
    else:
        q("DELETE FROM sales WHERE id=? AND shop=?",(sid,shop))
        return redirect("/shop")

@app.route("/records")
def records():
    if "shop" not in session: return redirect("/")
    shop=session["shop"]
    html=STYLE+f"<div class='card'><h2>📅 Records - {shop}</h2><a href='/shop'>Back to Shop</a> | <a href='/logout'>Logout</a></div>"
    for i in range(30):
        d=(kampala_now()-timedelta(days=i)).strftime("%Y-%m-%d")
        if shop=="ADMIN":
            sales=q("SELECT * FROM sales WHERE date=? ORDER BY id DESC",(d,))
        else:
            sales=q("SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC",(shop,d))
        if not sales: continue
        total=sum(s["qty"]*s["price"] for s in sales)
        rows=""
        for s in sales:
            rows+=f"<tr><td>{s['shop']}</td><td>{s['time']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>{s['qty']*s['price']:,}</td><td><a class='del' href='/delete/{s['id']}'>❌</a></td></tr>"
        html+=f"<div class='card'><h3>{d} - Total: UGX {total:,}</h3><table><tr><th>Shop</th><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>{rows}</table></div>"
    return html

@app.route("/admin")
def admin():
    if session.get("shop")!="ADMIN": return redirect("/")
    today=kampala_now().strftime("%Y-%m-%d")
    sales=q("SELECT * FROM sales WHERE date=? ORDER BY id DESC",(today,))
    total=sum(s["qty"]*s["price"] for s in sales)
    rows=""
    for s in sales:
        rows+=f"<tr><td>{s['shop']}</td><td>{s['time']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>{s['qty']*s['price']:,}</td><td><a class='del' href='/delete/{s['id']}'>❌</a></td></tr>"
    return STYLE+f"""<div class='card'><h2>👑 Admin - Boss Only</h2><div class='total'>Today's Total (All Shops): UGX {total:,}</div><p style='text-align:center'>📅 {today} | 🕐 Kampala Time</p>
    <a href='/records'>📅 Records (30 Days)</a> | <a href='/logout'>Logout</a></div>
    <div class='card'><table><tr><th>Shop</th><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>{rows}</table></div>"""

@app.route("/logout")
def logout():
    session.clear(); return redirect("/")

@app.route("/manifest.json")
def manifest():
    return {"name":"Heaven Classic Fashions","short_name":"Heaven","start_url":"/","display":"standalone","background_color":"#1a237e","theme_color":"#1a237e","icons":[{"src":"/icon.png","sizes":"512x512","type":"image/png"}]}

@app.route("/icon.png")
def icon():
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (512,512), "#1a237e")
    d = ImageDraw.Draw(img)
    d.ellipse([30,30,482,482], outline="#FFD700", width=12)
    try: font = ImageFont.truetype("DejaVuSans-Bold.ttf", 280)
    except: font = ImageFont.load_default()
    d.text((256,256), "H", fill="#FFD700", font=font, anchor="mm")
    buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
    return send_file(buf, mimetype="image/png")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",10000)))
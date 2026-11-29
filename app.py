from flask import Flask, render_template_string, request, redirect, session
from datetime import date
import json, os
app = Flask(__name__)
app.secret_key = "heaven"

CODE_SHOP1 = "1234"
CODE_SHOP2 = "4321"
CODE_ADMIN = "2222"
DATA_FILE = "sales_data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                d = json.load(f)
                return d.get("shop1", []), d.get("shop2", [])
        except:
            return [], []
    return [], []

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump({"shop1": sales_shop1, "shop2": sales_shop2}, f)

sales_shop1, sales_shop2 = load_data()

# PHONE + DESKTOP DESIGN - Works on both
STYLE = """
<meta name='viewport' content='width=device-width, initial-scale=1.0'>
<style>
* { box-sizing: border-box; }
body { font-family: Arial, sans-serif; text-align:center; background:#f0f2f5; margin:0; padding:10px; }
h1 { color:#1a237e; font-size:26px; margin:15px 0; }
h2 { font-size:20px; }
.box { background:white; padding:20px; margin:15px auto; max-width:520px; border-radius:16px; box-shadow:0 2px 10px rgba(0,0,0,0.1); }
button { background:#1a237e; color:white; border:none; padding:16px 30px; border-radius:25px; font-size:18px; width:100%; max-width:320px; cursor:pointer; }
button:active { background:#283593; }
input { padding:15px; margin:8px 0; width:100%; border-radius:10px; border:1px solid #ccc; font-size:17px; }
.green { color:#2e7d32; }
.big { font-size:32px; }
.sale-row { background:#f9f9f9; padding:10px; margin:6px 0; border-radius:10px; text-align:left; font-size:15px; }
a { color:#1a237e; font-size:16px; }
/* DESKTOP - Make it wider and nicer on big screen */
@media (min-width: 768px) {
  h1 { font-size:34px; }
  .box { padding:30px; }
  button { width:auto; padding:14px 45px; }
}
</style>
"""

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        code = request.form["code"]
        if code == CODE_SHOP1:
            session["shop"] = "shop1"
            return redirect("/mysales")
        if code == CODE_SHOP2:
            session["shop"] = "shop2"
            return redirect("/mysales")
        if code == CODE_ADMIN:
            session["shop"] = "admin"
            return redirect("/admin")
        return render_template_string(STYLE + "<h1>Heaven Classic Fashions</h1><div class='box'><h2>Wrong Code!</h2><a href='/'><button>Try Again</button></a></div>")
    return render_template_string(STYLE + """
    <h1>👗 Heaven Classic Fashions</h1>
    <div class='box'><h2>Put In Your Password</h2>
    <form method='POST'><input name='code' type='password' placeholder='Enter your code' required><br><br>
    <button>ENTER ➡️</button></form></div>
    <p style='color:#888; font-size:13px;'>Heaven Classic Fashions • Kampala</p>
    """)

@app.route("/mysales", methods=["GET", "POST"])
def mysales():
    shop = session.get("shop")
    if shop not in ["shop1", "shop2"]:
        return redirect("/")
    sales = sales_shop1 if shop == "shop1" else sales_shop2
    name = "SHOP 1" if shop == "shop1" else "SHOP 2"
    if request.method == "POST":
        item = request.form["item"]
        qty = int(request.form["qty"])
        price = int(request.form["price"])
        sales.append({"item": item, "qty": qty, "price": price, "total": qty*price, "date": str(date.today())})
        save_data()
        return redirect("/mysales")
    today_total = sum(s["total"] for s in sales if s["date"] == str(date.today()))
    rows = "".join([f"<div class='sale-row'>{s['item']} - {s['qty']} pcs x {s['price']:,} = <b>{s['total']:,} UGX</b></div>" for s in sales[-10:][::-1]])
    return render_template_string(STYLE + f"""
    <h1>👗 {name}</h1>
    <div class='box'><h2 class='green'>Today: {today_total:,} UGX</h2></div>
    <div class='box'><h2>Record Sale</h2><form method='POST'>
    <input name='item' placeholder='What did you sell? e.g. Dress' required><br>
    <input name='qty' type='number' placeholder='How many?' required><br>
    <input name='price' type='number' placeholder='At how much each? UGX' required><br><br>
    <button>💾 SAVE SALE</button></form></div>
    <div class='box'><h3>My Sales Today</h3>{rows or '<p>No sales yet</p>'}</div>
    <p><a href='/'>Logout</a></p>
    """)

@app.route("/admin")
def admin():
    if session.get("shop") != "admin":
        return redirect("/")
    t1 = sum(s["total"] for s in sales_shop1 if s["date"] == str(date.today()))
    t2 = sum(s["total"] for s in sales_shop2 if s["date"] == str(date.today()))
    total_all = sum(s["total"] for s in sales_shop1 + sales_shop2)
    r1 = "".join([f"<div class='sale-row'>{s['date']} - {s['item']} - {s['qty']} x {s['price']:,} = {s['total']:,} UGX</div>" for s in sales_shop1[::-1]])
    r2 = "".join([f"<div class='sale-row'>{s['date']} - {s['item']} - {s['qty']} x {s['price']:,} = {s['total']:,} UGX</div>" for s in sales_shop2[::-1]])
    return render_template_string(STYLE + f"""
    <h1>👑 ADMIN - Boss Only</h1>
    <div class='box'><h2>Today</h2><h2>Shop 1: {t1:,} UGX</h2><h2>Shop 2: {t2:,} UGX</h2><h1 class='green big'>Total Today: {t1+t2:,} UGX</h1><h3>All Time: {total_all:,} UGX</h3></div>
    <div class='box'><h2>Shop 1 All Sales</h2>{r1 or 'No sales'}</div>
    <div class='box'><h2>Shop 2 All Sales</h2>{r2 or 'No sales'}</div>
    <p><a href='/'>Logout</a></p>
    """)

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
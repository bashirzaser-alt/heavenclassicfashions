from flask import Flask, render_template_string, request, redirect, session
from datetime import date, timedelta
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

def save_data(s1, s2):
    with open(DATA_FILE, "w") as f:
        json.dump({"shop1": s1, "shop2": s2}, f)

sales_shop1, sales_shop2 = load_data()

STYLE = """
<meta name='viewport' content='width=device-width, initial-scale=1.0'>
<style>
* {box-sizing:border-box}
body {font-family:Arial,sans-serif;text-align:center;background:#f2f5f9;margin:0;padding:10px}
.box {background:white;max-width:520px;margin:15px auto;padding:20px;border-radius:10px;box-shadow:0 2px 10px rgba(0,0,0,0.1)}
h1 {color:#1a237e;font-size:26px;margin:5px}
h2 {color:#333}
input {width:100%;padding:14px;margin:8px 0;border:1px solid #ccc;border-radius:8px;font-size:16px}
button {background:#1a237e;color:white;border:none;padding:14px 30px;border-radius:8px;font-size:18px;width:100%;cursor:pointer}
button:active {background:#283593}
.green {color:green}
.big {font-size:32px}
.sale-row {background:#f9f9f9;padding:10px;margin:6px 0;border-radius:8px;display:flex;justify-content:space-between;align-items:center;text-align:left}
.del-btn {background:#e53935 !important;width:auto !important;padding:6px 12px !important;font-size:14px !important;margin-left:8px}
a {color:#1a237e;font-size:16px}
.nav a {display:inline-block;margin:5px 10px;font-weight:bold}
.day-box {background:#eef2ff;padding:12px;margin:10px 0;border-radius:8px;text-align:left}
@media (min-width:768px){ .box{max-width:650px;padding:30px} h1{font-size:34px} }
</style>
"""

@app.route("/", methods=["GET","POST"])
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
        return render_template_string(STYLE + "<h1>Heaven Classic Fashions</h1><div class='box'><h2>Wrong Code!</h2><a href='/'>Try Again</a></div>")
    return render_template_string(STYLE + """<h1>Heaven Classic Fashions - Kampala</h1><div class='box'><h2>Put In Your Code</h2><form method='POST'><input name='code' type='password' placeholder='Enter your code' required><button>ENTER</button></form></div>""")

@app.route("/mysales", methods=["GET","POST"])
def mysales():
    shop = session.get("shop")
    if shop not in ["shop1","shop2"]:
        return redirect("/")
    s1, s2 = load_data()
    sales = s1 if shop == "shop1" else s2
    if request.method == "POST":
        item = request.form["item"]
        qty = int(request.form["qty"])
        price = int(request.form["price"])
        total = qty * price
        sales.append({"item":item,"qty":qty,"price":price,"total":total,"date":str(date.today())})
        if shop == "shop1":
            save_data(sales, s2)
        else:
            save_data(s1, sales)
        return redirect("/mysales")
    today = str(date.today())
    today_sales = [s for s in sales if s.get("date")==today]
    today_total = sum(s["total"] for s in today_sales)
    # Show today first, with delete button - index is global index in sales list
    rows = ""
    for idx, s in enumerate(sales):
        if s.get("date")==today:
            rows += f"<div class='sale-row'><span>{s['item']} - {s['qty']} x {s['price']:,} = <b>{s['total']:,} UGX</b></span><form method='POST' action='/delete/{shop}/{idx}' onsubmit=\"return confirm('Delete this sale?')\"><button class='del-btn' type='submit'>❌</button></form></div>"
    if not rows:
        rows = "<p>No sales yet</p>"
    return render_template_string(STYLE + f"""<h1>Heaven Classic Fashions</h1><div class='nav'><a href='/mysales'>My Sales</a> | <a href='/records'>📅 Records (30 Days)</a> | <a href='/logout'>Logout</a></div><div class='box'><h2>My Sales Today - {shop}</h2><h2>Total Today: {today_total:,} UGX</h2><h3>{rows}</h3></div><div class='box'><h2>Record Sale</h2><form method='POST'><input name='item' placeholder='What did you sell?' required><input name='qty' type='number' placeholder='How many?' required><input name='price' type='number' placeholder='How much each? UGX' required><button>ADD SALE</button></form><p style='color:#888;font-size:13px'>Tip: If you make a mistake, press ❌ next to that sale only. It will NOT delete the whole day.</p></div>""")

@app.route("/delete/<shop>/<int:idx>", methods=["POST"])
def delete_sale(shop, idx):
    # Only allow owner of shop or admin
    me = session.get("shop")
    if me not in ["shop1","shop2","admin"]:
        return redirect("/")
    if me in ["shop1","shop2"] and me != shop:
        return redirect("/mysales")
    s1, s2 = load_data()
    sales = s1 if shop=="shop1" else s2
    if 0 <= idx < len(sales):
        del sales[idx]
        if shop=="shop1":
            save_data(sales, s2)
        else:
            save_data(s1, sales)
    if me=="admin":
        return redirect("/admin")
    return redirect("/mysales")

@app.route("/records")
def records():
    shop = session.get("shop")
    if shop not in ["shop1","shop2","admin"]:
        return redirect("/")
    s1, s2 = load_data()
    # Choose sales to show
    if shop=="shop1":
        all_sales = [(i,s,"Shop 1") for i,s in enumerate(s1)]
    elif shop=="shop2":
        all_sales = [(i,s,"Shop 2") for i,s in enumerate(s2)]
    else:
        all_sales = [(i,s,"Shop 1") for i,s in enumerate(s1)] + [(i,s,"Shop 2") for i,s in enumerate(s2)]
    # Group by date, last 30 days
    from collections import defaultdict
    grouped = defaultdict(list)
    for idx, s, label in all_sales:
        grouped[s.get("date","No Date")].append((idx,s,label))
    # Sort dates newest first
    dates = sorted(grouped.keys(), reverse=True)[:30]
    html_days = ""
    for d in dates:
        items = grouped[d]
        day_total = sum(s["total"] for _,s,_ in items)
        rows = ""
        for idx, s, label in items:
            shop_key = "shop1" if label=="Shop 1" else "shop2"
            rows += f"<div class='sale-row'><span>{label}: {s['item']} - {s['qty']} x {s['price']:,} = <b>{s['total']:,} UGX</b></span><form method='POST' action='/delete/{shop_key}/{idx}' onsubmit=\"return confirm('Delete this sale?')\"><button class='del-btn' type='submit'>❌</button></form></div>"
        html_days += f"<div class='day-box'><h3>{d} — Total: {day_total:,} UGX ({len(items)} sales)</h3>{rows}</div>"
    if not html_days:
        html_days = "<p>No records yet</p>"
    back = "/admin" if shop=="admin" else "/mysales"
    return render_template_string(STYLE + f"<h1>Records - Last 30 Days</h1><div class='nav'><a href='{back}'>Back</a> | <a href='/logout'>Logout</a></div><div class='box'><h2>All Days</h2>{html_days}</div>")

@app.route("/admin")
def admin():
    if session.get("shop") != "admin":
        return redirect("/")
    s1, s2 = load_data()
    today = str(date.today())
    t1 = sum(s["total"] for s in s1 if s.get("date")==today)
    t2 = sum(s["total"] for s in s2 if s.get("date")==today)
    total_all = sum(s["total"] for s in s1+s2)
    def make_rows(sales, shop_key):
        rows=""
        for idx,s in enumerate(sales):
            if s.get("date")==today:
                rows += f"<div class='sale-row'><span>{s['item']} - {s['qty']} x {s['price']:,} = <b>{s['total']:,} UGX</b></span><form method='POST' action='/delete/{shop_key}/{idx}' onsubmit=\"return confirm('Delete?')\"><button class='del-btn' type='submit'>❌</button></form></div>"
        return rows or "<p>No sales yet</p>"
    r1 = make_rows(s1,"shop1")
    r2 = make_rows(s2,"shop2")
    return render_template_string(STYLE + f"<h1>Admin - Boss Only</h1><div class='nav'><a href='/records'>📅 Records (30 Days)</a> | <a href='/logout'>Logout</a></div><div class='box'><h2>Today's Total</h2><h2>Shop 1: {t1:,} UGX</h2><h2>Shop 2: {t2:,} UGX</h2><h1 class='green big'>Total Today: {t1+t2:,} UGX</h1><h2>All Time: {total_all:,} UGX</h2></div><div class='box'><h2>Shop 1 All Sales Today</h2>{r1}</div><div class='box'><h2>Shop 2 All Sales Today</h2>{r2}</div>")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
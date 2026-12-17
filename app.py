import os,sqlite3,base64,smtplib
from email.mime.text import MIMEText
from flask import Flask,request,redirect,session,g,jsonify
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
app=Flask(__name__)
app.secret_key="heaven-123"
DATABASE_URL=os.environ.get("DATABASE_URL")
USE_PG=bool(DATABASE_URL)
def kampala_now():
 return datetime.now(ZoneInfo("Africa/Kampala"))
def get_db():
 if "db" not in g:
  if USE_PG:
   import psycopg2
   g.db=psycopg2.connect(DATABASE_URL)
   g.db.autocommit=True
  else:
   g.db=sqlite3.connect("sales.db")
   g.db.row_factory=sqlite3.Row
 return g.db
@app.teardown_appcontext
def close_db(e=None):
 db=g.pop("db",None)
 if db is not None: db.close()
def init_db():
 db=get_db();cur=db.cursor()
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
 if not USE_PG: db.commit()
 cur.close()
def q(sql,params=()):
 db=get_db()
 if USE_PG:
  import psycopg2.extras
  cur=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
  cur.execute(sql.replace("?","%s"),params)
 else:
  cur=db.cursor();cur.execute(sql,params)
 if sql.strip().upper().startswith("SELECT"):
  rows=cur.fetchall();cur.close();return rows
 if not USE_PG: db.commit()
 cur.close();return []
SHOPS={"1234":"Shop 1","5678":"Shop 2","9999":"ADMIN"}
LOGO="<div style='text-align:center;padding:16px 10px 8px'>"
LOGO+="<div style='width:105px;height:105px;margin:0 auto;background:linear-gradient(145deg,#FFF8C5,#FFD700 40%,#FF8F00);border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;border:3px solid #fff'>"
LOGO+="<div style='font-size:20px'>👑</div>"
LOGO+="<div style='font-family:Georgia,serif;font-size:26px;font-weight:900;color:#0f1663'>HCF</div>"
LOGO+="<div style='font-size:15px'>👗</div></div>"
LOGO+="<h1 style='font-family:Georgia,serif;font-size:28px;letter-spacing:4px;color:#FFD700;margin:10px 0 0'>HEAVEN CLASS<br><span style='font-size:19px;letter-spacing:8px'>FASHIONS</span></h1></div>"
def header(t):
 s="<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
 s+="<title>"+t+"</title>"
 s+="<link rel='manifest' href='/manifest.json'>"
 s+="<meta name='theme-color' content='#0f1663'>"
 s+="<style>"
 s+="body{background:#0f1663;font-family:Arial;margin:0;padding:0}"
 s+=".card{background:white;padding:22px;color:#222}"
 s+="h2,h3{text-align:center;color:#0f1663}"
 s+="input,select{width:100%;padding:14px;margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}"
 s+="button{width:100%;padding:15px;background:#0f1663;color:white;border:none;border-radius:13px;font-size:17px;font-weight:bold}"
 s+="table{width:100%;border-collapse:collapse;font-size:15px}"
 s+="th,td{padding:10px;border-bottom:1px solid #eee;text-align:left}"
 s+="a{color:#0f1663;font-weight:bold;text-decoration:none}"
 s+=".del{color:#d32f2f;background:#ffebeb;border:1px solid #ffcaca;padding:7px 14px;border-radius:9px;display:inline-block;font-size:14px;font-weight:bold}"
 s+="*{box-sizing:border-box}</style></head><body>"+LOGO
 return s
OFF="<script>"
OFF+="function hcfGet(){try{return JSON.parse(localStorage.getItem('hcf_pending')||'[]')}catch(e){return []}}"
OFF+="function hcfSet(a){localStorage.setItem('hcf_pending',JSON.stringify(a))}"
OFF+="function hcfBar(){let el=document.getElementById('hcf-net');if(!el)return;let p=hcfGet();if(!navigator.onLine){el.innerHTML='🔴 OFFLINE - Saved ('+p.length+')';el.style.background='#f8d7da'}else if(p.length>0){el.innerHTML='🟡 Syncing '+p.length;el.style.background='#fff3cd'}else{el.innerHTML='🟢 ONLINE';el.style.background='#d4edda'}}"
OFF+="async function hcfSync(){let p=hcfGet();if(p.length==0){hcfBar();return}if(!navigator.onLine)return;try{let r=await fetch('/api/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sales:p})});let j=await r.json();if(j.ok){hcfSet([]);hcfBar();setTimeout(()=>location.reload(),800)}}catch(e){}}"
OFF+="window.addEventListener('online',()=>{hcfBar();hcfSync()});window.addEventListener('offline',hcfBar);setInterval(hcfSync,15000);document.addEventListener('DOMContentLoaded',()=>{hcfBar();hcfSync()});"
OFF+="</script>"
NOTIF="<script>"
NOTIF+="if('Notification' in window && Notification.permission=='default'){Notification.requestPermission()}"
NOTIF+="let lastMsg=localStorage.getItem('hcf_lastmsg')||'';"
NOTIF+="async function checkMsg(){try{let r=await fetch('/api/lastmsg');let j=await r.json();if(j.msg && j.msg!=lastMsg && lastMsg!=''){if(Notification.permission=='granted'){new Notification('Heaven Class Fashions',{body:j.msg})} if(navigator.vibrate){navigator.vibrate([200,100,200])}} if(j.msg){localStorage.setItem('hcf_lastmsg',j.msg)}}catch(e){}}"
NOTIF+="setInterval(checkMsg,30000);"
NOTIF+="</script>"
INSTALL_JS="<script>"
INSTALL_JS+="let hcfInstall=null;"
INSTALL_JS+="window.addEventListener('beforeinstallprompt',function(e){e.preventDefault();hcfInstall=e;let b=document.getElementById('hcf-install-btn');if(b){b.style.display='block'}});"
INSTALL_JS+="function hcfInstallApp(){if(hcfInstall){hcfInstall.prompt()}}"
INSTALL_JS+="</script>"
INSTALL_BTN="<button id='hcf-install-btn' onclick='hcfInstallApp()' style='display:none;background:#FFD700;color:#000;margin:10px 0'>📱 Install HCF App</button>"
NET="<div id='hcf-net' style='text-align:center;padding:10px;font-weight:bold;background:#d4edda'>🟢 ONLINE</div>"
@app.route("/manifest.json")
def manifest():
 return jsonify({"name":"Heaven Class Fashions","short_name":"HCF","start_url":"/","display":"standalone","background_color":"#0f1663","theme_color":"#0f1663"})
@app.route("/api/lastmsg")
def api_lastmsg():
 if "shop" not in session: return jsonify({"msg":""})
 me=session["shop"]
 if me=="ADMIN": msgs=q("SELECT * FROM messages WHERE sender!='ADMIN' ORDER BY id DESC LIMIT 1")
 else: msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL') ORDER BY id DESC LIMIT 1",(me,))
 if not msgs: return jsonify({"msg":""})
 return jsonify({"msg":str(msgs[0]["message"])[:100]})
@app.route("/api/sync",methods=["POST"])
def api_sync():
 if "shop" not in session: return jsonify({"ok":False}),401
 data=request.get_json(force=True,silent=True) or {}
 saved=0
 for s in data.get("sales",[]):
  try:
   shop=s.get("shop") or session["shop"];item=str(s.get("item","")).strip();qty=int(s.get("qty",1) or 1);price=int(s.get("price",0) or 0);date=s.get("date") or kampala_now().strftime("%Y-%m-%d");tm=s.get("time") or kampala_now().strftime("%H:%M");cid=s.get("client_id") or "x"
   if not item or price<=0: continue
   if q("SELECT * FROM sales WHERE client_id=?",(cid,)): continue
   q("INSERT INTO sales (shop,item,qty,price,date,time,client_id) VALUES (?,?,?,?,?,?,?)",(shop,item,qty,price,date,tm,cid));saved+=1
  except Exception: continue
 return jsonify({"ok":True,"saved":saved})
@app.route("/",methods=["GET","POST"])
def login():
 if request.method=="POST":
  code=request.form.get("code","").strip()
  if code in SHOPS:
   session["shop"]=SHOPS[code]
   return redirect("/admin") if session["shop"]=="ADMIN" else redirect("/shop")
  return header("WELCOME")+"<div class=card><h2>Wrong code</h2><p style='text-align:center'><a href=/>Try Again</a></p></div>"
 p="<div class=card><h2>Welcome Back</h2><p style='text-align:center'>HEAVEN CLASS FASHIONS</p>"
 p+=INSTALL_BTN
 p+="<form method=POST><input name=code placeholder='Enter Shop Code' required><button>Login</button></form><p style='text-align:center;font-size:12px'>Shop 1:1234 | Shop 2:5678 | Admin:9999</p></div>"
 return header("HEAVEN CLASS FASHIONS")+p+OFF+NOTIF+INSTALL_JS
def send_monthly_report():
 now=kampala_now()
 last=now.replace(day=1)-timedelta(days=1)
 month_str=last.strftime("%Y-%m")
 month_name=last.strftime("%B %Y")
 sales=q("SELECT * FROM sales WHERE date LIKE ?", (month_str+"%",))
 if not sales:
  return "No sales last month"
 total=sum(s["qty"]*s["price"] for s in sales)
 text=f"Heaven Class Fashions - {month_name}\n\n"
 for s in sales:
  amt=s["qty"]*s["price"]
  text+=f"{s['date']} - {s['shop']} - {s['item']} - {s['qty']} x {s['price']:,} = {amt:,} UGX\n"
 text+=f"\nTOTAL: {total:,} UGX"
 msg=MIMEText(text)
 msg["Subject"]=f"Heaven Sales Report - {month_name}"
 msg["From"]=os.environ.get("EMAIL_USER")
 msg["To"]=os.environ.get("REPORT_TO")
 with smtplib.SMTP_SSL("smtp.gmail.com",465) as server:
  server.login(os.environ.get("EMAIL_USER"),os.environ.get("EMAIL_PASS"))
  server.send_message(msg)
 q("DELETE FROM sales WHERE date LIKE ?", (month_str+"%",))
 return f"Sent {month_name} and deleted it"
@app.route("/send-report")
def send_report_route():
 if "shop" not in session or session["shop"]!="ADMIN":
  return redirect("/")
 return send_monthly_report()
def bell_box(me):
 if me=="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN' ORDER BY id DESC LIMIT 1")
 else:
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL') ORDER BY id DESC LIMIT 1",(me,))
 if not msgs:
  return "<div style='text-align:center;background:#fff;padding:10px;border-radius:12px;margin:10px 0'>🔔 No new messages</div>"
 m=msgs[0];txt=str(m["message"])[:80]
 return "<a href=/messages style='display:block;text-align:center;background:#fff3cd;padding:12px;border-radius:12px;margin:10px 0;text-decoration:none;color:#000'><b>🔔 You have a message!</b><br>"+txt+"<br><small>Tap to open Messages</small></a>"
@app.route("/shop",methods=["GET","POST"])
def shop():
 if "shop" not in session: return redirect("/")
 if session["shop"]=="ADMIN": return redirect("/admin")
 shop_name=session["shop"];today=kampala_now().strftime("%Y-%m-%d")
 if request.method=="POST":
  item=request.form.get("item","").strip();qty=int(request.form.get("qty",1) or 1);price=int(request.form.get("price",0) or 0);tm=kampala_now().strftime("%H:%M");cid=f"{shop_name}-{today}-{tm}-{item}-{qty}-{price}-{datetime.now().timestamp()}"
  q("INSERT INTO sales (shop,item,qty,price,date,time,client_id) VALUES (?,?,?,?,?,?,?)",(shop_name,item,qty,price,today,tm,cid));return redirect("/shop")
 sales=q("SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC",(shop_name,today));total=sum(s["qty"]*s["price"] for s in sales);rows=""
 for s in sales:
  amt=s["qty"]*s["price"];rows+=f"<tr><td>{s['time']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>UGX {amt:,}</td><td><a class=del href=/delete/{s['id']}>Delete</a></td></tr>"
 if rows=="": rows="<tr><td colspan=5>No sales yet</td></tr>"
 page=header(shop_name)+NET+bell_box(shop_name)+f"<div class=card><h2>{shop_name}</h2><p style='text-align:center'>{today}</p><p style='text-align:center'><b>Today: UGX {total:,}</b></p>"
 page+="<form id=hcf-sale-form method=POST><input id=hcf-item name=item placeholder='Item name' required><input id=hcf-qty name=qty type=number placeholder='Qty' required><input id=hcf-price name=price type=number placeholder='Price UGX' required><button>+ Add Sale</button></form>"
 page+="<h3>What You Sold Today</h3><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"+rows+"</table><p style='text-align:center'><a href=/messages>Messages</a> | <a href=/logout>Logout</a></p></div>"
 page+="<script>"
 page+="document.getElementById('hcf-sale-form').addEventListener('submit',function(e){"
 page+="if(!navigator.onLine){"
 page+="e.preventDefault();"
 page+="let item=document.getElementById('hcf-item').value.trim();"
 page+="let qty=parseInt(document.getElementById('hcf-qty').value||1);"
 page+="let price=parseInt(document.getElementById('hcf-price').value||0);"
 page+="if(!item||!price){alert('Enter item and price');return}"
 page+="let now=new Date();"
 page+="let sale={shop:'SHOPNAME',item:item,qty:qty,price:price,date:now.toISOString().slice(0,10),time:now.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}),client_id:'offline-'+Date.now()};"
 page+="let p=hcfGet();p.push(sale);hcfSet(p);alert('Saved OFFLINE');location.reload()}});"
 page+="</script>"
 page=page.replace("SHOPNAME",shop_name)
 page+=OFF+NOTIF+INSTALL_JS;return page
@app.route("/delete/<int:sale_id>")
def delete_sale(sale_id):
 if "shop" not in session: return redirect("/")
 q("DELETE FROM sales WHERE id=?",(sale_id,))
 return redirect("/admin") if session["shop"]=="ADMIN" else redirect("/shop")
@app.route("/logout")
def logout():
 session.clear();return redirect("/")
@app.route("/admin")
def admin():
 if "shop" not in session or session["shop"]!="ADMIN": return redirect("/shop")
 today=kampala_now().strftime("%Y-%m-%d");sales=q("SELECT * FROM sales WHERE date=? ORDER BY id DESC",(today,));t1=0;t2=0;list1="";list2="";sum1={};sum2={}
 for s in sales:
  qty=int(s["qty"] or 0);price=int(s["price"] or 0);amt=qty*price;shopname=str(s["shop"] or "");itemname=str(s["item"] or "");timetxt=str(s["time"] or "");sid=s["id"]
  txt=f"<tr><td>{timetxt}</td><td>{itemname}</td><td>{qty}</td><td>UGX {amt:,}</td><td><a class=del href=/delete/{sid}>Delete</a></td></tr>"
  if shopname=="Shop 1": t1+=amt;list1+=txt;sum1[itemname]=sum1.get(itemname,0)+qty
  else: t2+=amt;list2+=txt;sum2[itemname]=sum2.get(itemname,0)+qty
 if list1=="": list1="<tr><td colspan=5>No sales yet</td></tr>"
 if list2=="": list2="<tr><td colspan=5>No sales yet</td></tr>"
 s1txt="".join([f"{k} x {v}<br>" for k,v in sum1.items()]) or "Nothing sold yet"
 s2txt="".join([f"{k} x {v}<br>" for k,v in sum2.items()]) or "Nothing sold yet"
 try:
  ao=q("SELECT * FROM orders ORDER BY id DESC");ot=sum(o["total"] for o in ao);op=sum(o["paid"] for o in ao);ob=sum(o["balance"] for o in ao)
 except Exception: ot=op=ob=0
 page=header("ADMIN")+NET+bell_box("ADMIN")+"<div class=card><h2>👑 Admin - Boss Only</h2>"
 page+=f"<p style='text-align:center'>Today: {today}</p><p style='text-align:center'><b>Shop 1: UGX {t1:,}</b><br><b>Shop 2: UGX {t2:,}</b><br><b>Grand: UGX {t1+t2:,}</b></p>"
 page+=f"<div style='background:#FFF8E7;border:1px solid #f0e6c8;border-radius:12px;padding:12px;text-align:center'><b>ORDERS</b><br>Made: UGX {ot:,} | Paid: UGX {op:,} | <b style='color:#d32f2f'>Balance: UGX {ob:,}</b><br><a href=/orders>Open Orders</a></div>"
 page+=f"<h3>SHOP 1 SOLD</h3><p>{s1txt}</p><h3>SHOP 2 SOLD</h3><p>{s2txt}</p><h3>SHOP 1 List</h3><table>{list1}</table><h3>SHOP 2 List</h3><table>{list2}</table>"
 page+="<p style='text-align:center'><a href=/messages>Messages</a> | <a href=/records>Records</a> | <a href=/orders>Orders</a> | <a href=/send-report>Send Monthly Report</a> | <a href=/logout>Logout</a></p></div>"+OFF+NOTIF+INSTALL_JS
 return page
@app.route("/records")
def records():
 if "shop" not in session: return redirect("/")
 if session["shop"]!="ADMIN": return redirect("/shop")
 shop_filter=request.args.get("shop","ALL")
 one_month_ago=(kampala_now()-timedelta(days=30)).strftime("%Y-%m-%d")
 if shop_filter in ["Shop 1","Shop 2"]:
  sales=q("SELECT * FROM sales WHERE shop=? AND date>=? ORDER BY date DESC, id DESC",(shop_filter,one_month_ago))
 else:
  sales=q("SELECT * FROM sales WHERE date>=? ORDER BY date DESC, id DESC",(one_month_ago,))
 s1=q("SELECT * FROM sales WHERE shop='Shop 1' AND date>=? ORDER BY date DESC, id DESC",(one_month_ago,))
 s2=q("SELECT * FROM sales WHERE shop='Shop 2' AND date>=? ORDER BY date DESC, id DESC",(one_month_ago,))
 t1=sum(s["qty"]*s["price"] for s in s1);t2=sum(s["qty"]*s["price"] for s in s2)
 def mk(data):
  r=""
  for s in data:
   amt=s["qty"]*s["price"];r+=f"<tr><td>{s['date']}</td><td>{s['time']}</td><td>{s['shop']}</td><td>{s['item']}</td><td>{s['qty']}</td><td>UGX {amt:,}</td></tr>"
  return r or "<tr><td colspan=6>No records</td></tr>"
 page=header("RECORDS")+NET+bell_box("ADMIN")+"<div class=card><h2>📚 Records - ADMIN ONLY - Last 1 Month</h2>"
 page+=f"<p style='text-align:center'><b>Shop 1: UGX {t1:,}</b> | <b>Shop 2: UGX {t2:,}</b> | <b>Grand: UGX {t1+t2:,}</b></p>"
 page+="<p style='text-align:center'><a href=/records?shop=ALL>ALL</a> | <a href=/records?shop=Shop%201>SHOP 1 ONLY</a> | <a href=/records?shop=Shop%202>SHOP 2 ONLY</a></p>"
 if shop_filter in ["Shop 1","Shop 2"]:
  page+=f"<h3>{shop_filter.upper()} - FULL 1 MONTH</h3><table><tr><th>Date</th><th>Time</th><th>Shop</th><th>Item</th><th>Qty</th><th>Total</th></tr>"+mk(sales)+"</table>"
 else:
  page+=f"<h3>SHOP 1 - FULL 1 MONTH - UGX {t1:,}</h3><table><tr><th>Date</th><th>Time</th><th>Shop</th><th>Item</th><th>Qty</th><th>Total</th></tr>"+mk(s1)+"</table>"
  page+=f"<h3>SHOP 2 - FULL 1 MONTH - UGX {t2:,}</h3><table><tr><th>Date</th><th>Time</th><th>Shop</th><th>Item</th><th>Qty</th><th>Total</th></tr>"+mk(s2)+"</table>"
 page+="<p style='text-align:center'><a href=/admin>Back</a> | <a href=/orders>Orders</a> | <a href=/send-report>Send Monthly Report</a></p></div>"+OFF+NOTIF+INSTALL_JS
 return page
@app.route("/orders",methods=["GET","POST"])
def orders():
 if "shop" not in session: return redirect("/")
 if session["shop"]!="ADMIN": return redirect("/shop")
 if request.method=="POST":
  customer=request.form.get("customer","").strip();item=request.form.get("item","").strip();qty=int(request.form.get("qty",1) or 1);price=int(request.form.get("price",0) or 0);paid=int(request.form.get("paid",0) or 0);shop=request.form.get("shop","Shop 1");total=qty*price;balance=total-paid
  if balance<=0: status="PAID ✅";balance=0
  elif paid>0: status="PARTIAL 🟡"
  else: status="NOT PAID 🔴"
  now=kampala_now();q("INSERT INTO orders (customer,item,qty,price,total,paid,balance,status,shop,date,time) VALUES (?,?,?,?,?,?,?,?,?,?,?)",(customer,item,qty,price,total,paid,balance,status,shop,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")));return redirect("/orders")
 ao=q("SELECT * FROM orders ORDER BY id DESC");to=sum(o["total"] for o in ao);tp=sum(o["paid"] for o in ao);tb=sum(o["balance"] for o in ao);rows=""
 for o in ao:
  rows+=f"<tr><td>{o['date']}</td><td><a href=/customer/{o['customer']}>{o['customer']}</a><br>{o['shop']}</td><td>{o['item']}<br>{o['qty']} x {o['price']:,}</td><td>UGX {o['total']:,}</td><td>UGX {o['paid']:,}</td><td><b>UGX {o['balance']:,}</b></td><td>{o['status']}</td><td><a href=/order-pay/{o['id']}>Add Payment</a><br><a class=del href=/order-delete/{o['id']}>Delete</a></td></tr>"
 if rows=="": rows="<tr><td colspan=8>No orders yet</td></tr>"
 page=header("ORDERS")+NET+bell_box("ADMIN")+"<div class=card><h2>🧾 ORDERS - ADMIN ONLY</h2>"
 page+=f"<p style='text-align:center'><b>Made: UGX {to:,}</b><br><b>Paid: UGX {tp:,}</b><br><b style='color:#d32f2f'>Balance: UGX {tb:,}</b></p>"
 page+="<h3>Add New Order</h3><form method=POST><input name=customer placeholder='Customer - e.g. Mum Rahim' required><input name=item placeholder='Item' required><input name=qty type=number placeholder='Qty' required><input name=price type=number placeholder='Price per pc' required><input name=paid type=number placeholder='Paid now (0 if not paid)' value='0'><select name=shop><option>Shop 1</option><option>Shop 2</option></select><button>+ Save Order</button></form>"
 page+="<h3>All Orders</h3><table><tr><th>Date</th><th>Customer</th><th>Item</th><th>Total</th><th>Paid</th><th>Balance</th><th>Status</th><th></th></tr>"+rows+"</table><p style='text-align:center'><a href=/admin>Back</a></p></div>"+OFF+NOTIF+INSTALL_JS
 return page
@app.route("/customer/<name>")
def customer_view(name):
 if "shop" not in session or session["shop"]!="ADMIN": return redirect("/shop")
 co=q("SELECT * FROM orders WHERE customer=? ORDER BY id DESC",(name,));total=sum(o["total"] for o in co);paid=sum(o["paid"] for o in co);balance=sum(o["balance"] for o in co);rows="";ct=f"HEAVEN CLASS FASHIONS - {name}\nTotal: {total:,} | Paid: {paid:,} | Balance: {balance:,}\n---\n"
 for o in co:
  rows+=f"<tr><td>{o['date']}</td><td>{o['item']}<br>{o['qty']} x {o['price']:,}</td><td>UGX {o['total']:,}</td><td>UGX {o['paid']:,}</td><td><b>UGX {o['balance']:,}</b></td><td>{o['status']}</td></tr>";ct+=f"{o['date']} - {o['item']} - {o['qty']} x {o['price']:,} = {o['total']:,} | Paid {o['paid']:,} | Bal {o['balance']:,}\n"
 if rows=="": rows="<tr><td colspan=6>No orders</td></tr>"
 page=header(name)+NET+f"<div class=card><h2>👤 {name}</h2><p style='text-align:center'><b>Total: UGX {total:,}</b><br><b>Paid: UGX {paid:,}</b><br><b style='color:#d32f2f;font-size:18px'>TOTAL BALANCE: UGX {balance:,}</b></p>"
 page+=f"<h3>Copy To WhatsApp</h3><textarea id='hcf-copy' style='width:100%;height:140px;padding:12px'>{ct}---\nThank you, Heaven Class Fashions</textarea>"
 page+="<button onclick=\"let t=document.getElementById('hcf-copy');t.select();document.execCommand('copy');alert('Copied - Paste in WhatsApp')\" style='background:#1ABC9C'>📋 Copy All</button>"
 page+="<h3>All Orders For This Customer</h3><table><tr><th>Date</th><th>Item</th><th>Total</th><th>Paid</th><th>Balance</th><th>Status</th></tr>"+rows+"</table>"
 page+=f"<h3>Add New Order For {name}</h3><form method=POST action=/orders><input type=hidden name=customer value='{name}'><input name=item placeholder='Item' required><input name=qty type=number placeholder='Qty' required><input name=price type=number placeholder='Price' required><input name=paid type=number placeholder='Paid now' value='0'><select name=shop><option>Shop 1</option><option>Shop 2</option></select><button>+ Add New Order - Balance Adds Automatically</button></form>"
 page+=f"<p style='text-align:center'>Old Balance UGX {balance:,} + new = new total automatically.</p><p style='text-align:center'><a href=/orders>Back</a></p></div>"+OFF+NOTIF+INSTALL_JS
 return page
@app.route("/order-pay/<int:oid>",methods=["GET","POST"])
def order_pay(oid):
 if "shop" not in session or session["shop"]!="ADMIN": return redirect("/shop")
 o=q("SELECT * FROM orders WHERE id=?",(oid,))
 if not o: return redirect("/orders")
 o=o[0]
 if request.method=="POST":
  add=int(request.form.get("add_paid",0) or 0);np=o["paid"]+add;nb=o["total"]-np
  if nb<=0: nb=0;st="PAID ✅"
  else: st="PARTIAL 🟡"
  q("UPDATE orders SET paid=?,balance=?,status=? WHERE id=?",(np,nb,st,oid));return redirect("/orders")
 page=header("ADD PAYMENT")+f"<div class=card><h2>Add Payment</h2><p style='text-align:center'><b>{o['customer']}</b> - {o['item']}<br>Total: UGX {o['total']:,} | Paid: UGX {o['paid']:,} | Balance: UGX {o['balance']:,}</p><form method=POST><input name=add_paid type=number placeholder='Amount paying now' required><button>Save Payment</button></form><p style='text-align:center'><a href=/orders>Back</a></p></div>"
 return page
@app.route("/order-delete/<int:oid>")
def order_delete(oid):
 if "shop" not in session or session["shop"]!="ADMIN": return redirect("/shop")
 q("DELETE FROM orders WHERE id=?",(oid,));return redirect("/orders")
def msg_preview(me):
 if me!="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL') ORDER BY id DESC LIMIT 5",(me,))
  if not msgs:
   return "<div style='background:#fff3cd;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>💬 Messages</b><br><small>No new</small><br><a href=/messages>Open Messages</a></div>"
  last=msgs[0]
  return f"<div style='background:#fff3cd;padding:12px;border-radius:12px;margin-bottom:12px'><b>💬 {len(msgs)} new</b><br><div style='background:white;padding:10px;border-radius:10px'>{last['sender']}<br>{str(last['message'])[:80]}</div><a href=/messages>Open - Show More</a></div>"
 html=""
 for shopname in ["Shop 1","Shop 2"]:
  msgs=q("SELECT * FROM messages WHERE sender=? ORDER BY id DESC LIMIT 5",(shopname,))
  if not msgs:
   html+=f"<div style='background:#eef1ff;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>{shopname} 💬 No messages</b></div>"
  else:
   last=msgs[0]
   html+=f"<div style='background:#eef1ff;padding:12px;border-radius:12px;margin-bottom:12px'><b>{shopname} 💬 {len(msgs)} new</b><br><div style='background:white;padding:10px;border-radius:10px'>{last['sender']}<br>{str(last['message'])[:80]}</div><a href=/messages>Open</a></div>"
 return html
def photo_preview(me):
 if me!="ADMIN":
  pics=q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC LIMIT 5",(me,))
  if pics:
   return f"<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>📷 {len(pics)} photo(s) available</b><br><a href=/messages>View in Messages</a></div>"
  return ""
 html=""
 for shopname in ["Shop 1","Shop 2"]:
  pics=q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC LIMIT 5",(shopname,))
  if not pics:
   html+=f"<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>📷 {shopname} - No photos</b></div>"
  else:
   html+=f"<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>📷 {shopname} - {len(pics)} photo(s) available</b><br><a href=/messages>View</a></div>"
 return html
def whatsapp_box(me):
 if me=="ADMIN":
  return msg_preview(me)+photo_preview(me)
 html=msg_preview(me)+photo_preview(me)
 html+="<form method=POST action=/send-whatsapp"
 html+=" enctype=multipart/form-data"
 html+=" style='background:white;padding:8px;border-radius:30px'>"
 html+="<input id='hcf-msg' name=message"
 html+=" placeholder='Type message...'"
 html+=" style='flex:1;border:none;outline:none;padding:12px;background:#f0f0f0'>"
 html+="<input type=file id=camInput name=photo"
 html+=" accept='image/*' capture='environment' style='display:none'>"
 html+="<label for=camInput"
 html+=" style='width:48px;height:48px;background:#e8f5e9;border-radius:50%'>📷</label>"
 html+="<button type=submit"
 html+=" style='width:48px;height:48px;border-radius:50%;font-size:20px'>➤</button>"
 html+="</form>"
 html+="<div id='hcf-prev' style='display:none;text-align:center'>"
 html+="<img id='hcf-prev-img' style='width:100%;border-radius:12px'>"
 html+="<p>✅ Photo ready - press ➤ to SEND</p></div>"
 html+="<script>"
 html+="document.getElementById('camInput').addEventListener('change',function(e){"
 html+="let f=e.target.files[0];if(!f)return;"
 html+="document.getElementById('hcf-prev-img').src=URL.createObjectURL(f);"
 html+="document.getElementById('hcf-prev').style.display='block';"
 html+="});"
 html+="</script>"
 return html
@app.route("/send-whatsapp",methods=["POST"])
def send_whatsapp():
 if "shop" not in session: return redirect("/")
 if session["shop"]=="ADMIN": return redirect("/admin")
 me=session["shop"];now=kampala_now();d=now.strftime("%Y-%m-%d");tm=now.strftime("%H:%M");msg=request.form.get("message","").strip()
 if msg!="":
  q("INSERT INTO messages (sender,receiver,message,date,time) VALUES (?,?,?,?,?)",(me,"ADMIN",msg,d,tm))
 f=request.files.get("photo")
 if f and f.filename!="":
  data=f.read()
  if len(data)<=5000000:
   b64=base64.b64encode(data).decode();mime=f.mimetype or "image/jpeg";img=f"data:{mime};base64,{b64}";cap=msg if msg!="" else "Photo";q("INSERT INTO photos (shop,caption,image,date,time) VALUES (?,?,?,?,?)",(me,cap,img,d,tm))
 return redirect("/shop")
@app.route("/delete-photo/<int:photo_id>")
def delete_photo(photo_id):
 if "shop" not in session: return redirect("/")
 q("DELETE FROM photos WHERE id=?",(photo_id,))
 return redirect("/admin") if session["shop"]=="ADMIN" else redirect("/shop")
@app.route("/messages",methods=["GET","POST"])
def messages():
 if "shop" not in session: return redirect("/")
 me=session["shop"]
 if request.method=="POST":
  msg=request.form.get("message","").strip()
  if msg!="":
   now=kampala_now();recv=request.form.get("receiver","ALL") if me=="ADMIN" else "ADMIN";q("INSERT INTO messages (sender,receiver,message,date,time) VALUES (?,?,?,?,?)",(me,recv,msg,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")));return redirect("/messages")
 if me=="ADMIN":
  all_msgs=q("SELECT * FROM messages ORDER BY id DESC");all_photos=q("SELECT * FROM photos ORDER BY id DESC")
 else:
  all_msgs=q("SELECT * FROM messages WHERE sender=? OR receiver=? OR receiver='ALL' ORDER BY id DESC",(me,me));all_photos=q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC",(me,))
 html=""
 if all_msgs:
  html+=f"<div class='msg'><b>{all_msgs[0]['sender']}</b> <small>{all_msgs[0]['date']} {all_msgs[0]['time']}</small
import os,sqlite3,base64,smtplib
from email.mime.text import MIMEText
from flask import Flask,request,redirect,session,g,jsonify,Response
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
app=Flask(__name__)
app.secret_key="heaven-999-new"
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
 if db is not None:
  db.close()
def init_db():
 db=get_db()
 cur=db.cursor()
 if USE_PG:
  cur.execute("CREATE TABLE IF NOT EXISTS sales(id SERIAL PRIMARY KEY,shop TEXT,item TEXT,qty INTEGER,price INTEGER,date TEXT,time TEXT,client_id TEXT UNIQUE)")
  cur.execute("CREATE TABLE IF NOT EXISTS messages(id SERIAL PRIMARY KEY,sender TEXT,receiver TEXT,message TEXT,date TEXT,time TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS photos(id SERIAL PRIMARY KEY,shop TEXT,caption TEXT,image TEXT,date TEXT,time TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS orders(id SERIAL PRIMARY KEY,customer TEXT,item TEXT,qty INTEGER,price INTEGER,total INTEGER,paid INTEGER,balance INTEGER,status TEXT,shop TEXT,date TEXT,time TEXT)")
 else:
  cur.execute("CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY AUTOINCREMENT,shop TEXT,item TEXT,qty INTEGER,price INTEGER,date TEXT,time TEXT,client_id TEXT UNIQUE)")
  cur.execute("CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT,sender TEXT,receiver TEXT,message TEXT,date TEXT,time TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS photos(id INTEGER PRIMARY KEY AUTOINCREMENT,shop TEXT,caption TEXT,image TEXT,date TEXT,time TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,customer TEXT,item TEXT,qty INTEGER,price INTEGER,total INTEGER,paid INTEGER,balance INTEGER,status TEXT,shop TEXT,date TEXT,time TEXT)")
 if not USE_PG:
  db.commit()
 cur.close()
def q(sql,params=()):
 db=get_db()
 if USE_PG:
  import psycopg2.extras
  cur=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
  cur.execute(sql.replace("?","%s"),params)
 else:
  cur=db.cursor()
  cur.execute(sql,params)
 if sql.strip().upper().startswith("SELECT"):
  rows=cur.fetchall()
  cur.close()
  return rows
 if not USE_PG:
  db.commit()
 cur.close()
 return []
SHOPS={"1234":"Shop 1","5678":"Shop 2","9999":"ADMIN"}
LOGO="<div style='text-align:center;padding:16px 10px 8px'>"
LOGO+="<div style='width:105px;height:105px;margin:0 auto;background:#FFD700;border-radius:50%;display:flex;align-items:center;justify-content:center;border:3px solid #fff'>"
LOGO+="<div style='font-family:Georgia,serif;font-size:30px;font-weight:900;color:#0f1663'>HCF</div>"
LOGO+="</div>"
LOGO+="<h1 style='font-family:Georgia,serif;font-size:28px;letter-spacing:4px;color:#FFD700;margin:10px 0 0'>HEAVEN CLASS<br><span style='font-size:19px;letter-spacing:8px'>FASHIONS</span></h1></div>"
def header(t):
 s="<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
 s+="<title>"+t+"</title>"
 s+="<link rel='manifest' href='/manifest.json'>"
 s+="<link rel='icon' href='/icon.svg'>"
 s+="<link rel='apple-touch-icon' href='/icon.svg'>"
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
OFF+="function hcfBar(){let el=document.getElementById('hcf-net');if(!el)return;let p=hcfGet();if(!navigator.onLine){el.innerHTML='OFFLINE Saved ('+p.length+')';el.style.background='#f8d7da'}else if(p.length>0){el.innerHTML='Syncing '+p.length;el.style.background='#fff3cd'}else{el.innerHTML='ONLINE';el.style.background='#d4edda'}}"
OFF+="async function hcfSync(){let p=hcfGet();if(p.length==0){hcfBar();return}if(!navigator.onLine)return;try{let r=await fetch('/api/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sales:p})});let j=await r.json();if(j.ok){hcfSet([]);hcfBar();setTimeout(()=>location.reload(),800)}}catch(e){}}"
OFF+="window.addEventListener('online',()=>{hcfBar();hcfSync()});window.addEventListener('offline',hcfBar);setInterval(hcfSync,15000);document.addEventListener('DOMContentLoaded',()=>{hcfBar();hcfSync()});"
OFF+="if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}"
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
INSTALL_BTN="<button id='hcf-install-btn' onclick='hcfInstallApp()' style='display:none;background:#FFD700;color:#000;margin:10px 0'>Install HCF App</button>"
NET="<div id='hcf-net' style='text-align:center;padding:10px;font-weight:bold;background:#d4edda'>ONLINE</div>"
def topbar(me):
 if me=="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN'")
  pics=q("SELECT * FROM photos")
 else:
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL')",(me,))
  pics=q("SELECT * FROM photos WHERE shop=?",(me,))
 mc=len(msgs)
 pc=len(pics)
 total=mc+pc
 b1=""
 if mc>0:
  b1="<span style='position:absolute;top:-6px;right:-6px;background:red;color:white;font-size:11px;padding:2px 6px;border-radius:50%'>"+str(mc)+"</span>"
 b2=""
 if pc>0:
  b2="<span style='position:absolute;top:-6px;right:-6px;background:red;color:white;font-size:11px;padding:2px 6px;border-radius:50%'>"+str(pc)+"</span>"
 b3=""
 if total>0:
  b3="<span style='position:absolute;top:-6px;right:-6px;background:red;color:white;font-size:11px;padding:2px 6px;border-radius:50%'>"+str(total)+"</span>"
 t="<div style='background:#0f1663;display:flex;justify-content:space-around;align-items:center;padding:12px 5px;position:sticky;top:0;z-index:99'>"
 t+="<a href=/shop style='color:white;font-size:18px'>HOME</a>"
 t+="<a href=/messages style='color:white;font-size:18px;position:relative'>MSG"+b1+"</a>"
 t+="<a href=/messages style='color:white;font-size:18px;position:relative'>PHOTO"+b2+"</a>"
 t+="<a href=/messages style='color:white;font-size:18px;position:relative'>BELL"+b3+"</a>"
 t+="</div>"
 return t
@app.route("/icon.svg")
def icon_svg():
 svg="<svg xmlns='http://www.w3.org/2000/svg' width='512' height='512'>"
 svg+="<circle cx='256' cy='256' r='250' fill='#FFD700' stroke='white' stroke-width='10'/>"
 svg+="<text x='256' y='240' font-family='Georgia' font-size='110' font-weight='900' fill='#0f1663' text-anchor='middle'>HCF</text>"
 svg+="<text x='256' y='320' font-family='Georgia' font-size='38' font-weight='bold' fill='#0f1663' text-anchor='middle'>HEAVEN CLASS</text>"
 svg+="<text x='256' y='365' font-family='Georgia' font-size='38' font-weight='bold' fill='#0f1663' text-anchor='middle'>FASHIONS</text>"
 svg+="</svg>"
 return Response(svg,mimetype="image/svg+xml")
@app.route("/sw.js")
def sw_js():
 js="self.addEventListener('install',e=>{self.skipWaiting()});"
 js+="self.addEventListener('activate',e=>{self.clients.claim()});"
 js+="self.addEventListener('fetch',e=>{e.respondWith(fetch(e.request).catch(()=>new Response('Offline - data saved on phone')))});"
 return Response(js,mimetype="application/javascript")
@app.route("/manifest.json")
def manifest():
 d={}
 d["name"]="Heaven Class Fashions"
 d["short_name"]="HCF"
 d["start_url"]="/"
 d["display"]="standalone"
 d["background_color"]="#0f1663"
 d["theme_color"]="#0f1663"
 d["icons"]=[{"src":"/icon.svg","sizes":"512x512","type":"image/svg+xml","purpose":"any maskable"}]
 return jsonify(d)
@app.route("/api/lastmsg")
def api_lastmsg():
 if "shop" not in session:
  return jsonify({"msg":""})
 me=session["shop"]
 if me=="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN' ORDER BY id DESC LIMIT 1")
 else:
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL') ORDER BY id DESC LIMIT 1",(me,))
 if not msgs:
  return jsonify({"msg":""})
 txt=str(msgs[0]["message"])[:100]
 return jsonify({"msg":txt})
@app.route("/api/sync",methods=["POST"])
def api_sync():
 if "shop" not in session:
  return jsonify({"ok":False}),401
 data=request.get_json(force=True,silent=True) or {}
 saved=0
 for s in data.get("sales",[]):
  try:
   shop=s.get("shop") or session["shop"]
   item=str(s.get("item","")).strip()
   qty=int(s.get("qty",1) or 1)
   price=int(s.get("price",0) or 0)
   date=s.get("date") or kampala_now().strftime("%Y-%m-%d")
   tm=s.get("time") or kampala_now().strftime("%H:%M")
   cid=s.get("client_id") or "x"
   if not item or price<=0:
    continue
   if q("SELECT * FROM sales WHERE client_id=?",(cid,)):
    continue
   q("INSERT INTO sales (shop,item,qty,price,date,time,client_id) VALUES (?,?,?,?,?,?,?)",(shop,item,qty,price,date,tm,cid))
   saved+=1
  except Exception:
   continue
 return jsonify({"ok":True,"saved":saved})
@app.route("/",methods=["GET","POST"])
def login():
 if request.method=="POST":
  code=request.form.get("code","").strip()
  if code in SHOPS:
   session["shop"]=SHOPS[code]
   if session["shop"]=="ADMIN":
    return redirect("/admin")
   return redirect("/shop")
  p2=header("WELCOME")
  p2+="<div class=card><h2>Wrong code</h2>"
  p2+="<p style='text-align:center'><a href=/>Try Again</a></p></div>"
  return p2
 p="<div class=card><h2>Welcome Back</h2>"
 p+="<p style='text-align:center'>HEAVEN CLASS FASHIONS</p>"
 p+=INSTALL_BTN
 p+="<form method=POST>"
 p+="<input name=code placeholder='Enter Shop Code' required>"
 p+="<button>Login</button></form>"
 p+="<p style='text-align:center;font-size:12px'>Shop 1:1234 | Shop 2:5678 | Admin:9999</p></div>"
 return header("HEAVEN CLASS FASHIONS")+p+OFF+NOTIF+INSTALL_JS
def send_monthly_report():
 now=kampala_now()
 last=now.replace(day=1)-timedelta(days=1)
 month_str=last.strftime("%Y-%m")
 month_name=last.strftime("%B %Y")
 sales=q("SELECT * FROM sales WHERE date LIKE ?", (month_str+"%",))
 if not sales:
  return "No sales last month"
 total=0
 text="Heaven Class Fashions - "+month_name+"\n\n"
 for s in sales:
  qty=int(s["qty"] or 0)
  price=int(s["price"] or 0)
  amt=qty*price
  total+=amt
  line=str(s["date"])+" - "+str(s["shop"])
  line+=" - "+str(s["item"])
  line+=" - "+str(qty)+" x "+str(price)
  line+=" = "+str(amt)+" UGX\n"
  text+=line
 text+="\nTOTAL: "+str(total)+" UGX"
 msg=MIMEText(text)
 msg["Subject"]="Heaven Sales Report - "+month_name
 msg["From"]=os.environ.get("EMAIL_USER")
 msg["To"]=os.environ.get("REPORT_TO")
 with smtplib.SMTP_SSL("smtp.gmail.com",465) as server:
  server.login(os.environ.get("EMAIL_USER"),os.environ.get("EMAIL_PASS"))
  server.send_message(msg)
 q("DELETE FROM sales WHERE date LIKE ?", (month_str+"%",))
 return "Sent "+month_name+" and deleted it"
@app.route("/send-report")
def send_report_route():
 if "shop" not in session:
  return redirect("/")
 if session["shop"]!="ADMIN":
  return redirect("/")
 return send_monthly_report()
def bell_box(me):
 if me=="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN' ORDER BY id DESC LIMIT 1")
 else:
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL') ORDER BY id DESC LIMIT 1",(me,))
 if not msgs:
  b="<div style='text-align:center;background:#fff;padding:10px;border-radius:12px;margin:10px 0'>"
  b+="No new messages</div>"
  return b
 m=msgs[0]
 txt=str(m["message"])[:80]
 b="<a href=/messages style='display:block;text-align:center;background:#fff3cd;padding:12px;border-radius:12px;margin:10px 0;text-decoration:none;color:#000'>"
 b+="<b>You have a message!</b><br>"+txt
 b+="<br><small>Tap to open Messages</small></a>"
 return b
@app.route("/shop",methods=["GET","POST"])
def shop():
 if "shop" not in session:
  return redirect("/")
 if session["shop"]=="ADMIN":
  return redirect("/admin")
 shop_name=session["shop"]
 today=kampala_now().strftime("%Y-%m-%d")
 if request.method=="POST":
  item=request.form.get("item","").strip()
  qty=int(request.form.get("qty",1) or 1)
  price=int(request.form.get("price",0) or 0)
  tm=kampala_now().strftime("%H:%M")
  cid=shop_name+"-"+today+"-"+tm+"-"+item+"-"+str(qty)+"-"+str(price)+"-"+str(datetime.now().timestamp())
  q("INSERT INTO sales (shop,item,qty,price,date,time,client_id) VALUES (?,?,?,?,?,?,?)",(shop_name,item,qty,price,today,tm,cid))
  return redirect("/shop")
 sales=q("SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC",(shop_name,today))
 total=0
 rows=""
 for s in sales:
  qty=int(s["qty"] or 0)
  price=int(s["price"] or 0)
  amt=qty*price
  total+=amt
  sid=s["id"]
  rows+="<tr><td>"+str(s["time"])+"</td>"
  rows+="<td>"+str(s["item"])+"</td>"
  rows+="<td>"+str(qty)+"</td>"
  rows+="<td>UGX "+str(amt)+"</td>"
  rows+="<td><a class=del href=/delete/"+str(sid)+">Delete</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=5>No sales yet</td></tr>"
 page=header(shop_name)+topbar(shop_name)+NET+bell_box(shop_name)
 page+="<div class=card><h2>"+shop_name+"</h2>"
 page+="<p style='text-align:center'>"+today+"</p>"
 page+="<p style='text-align:center'><b>Today: UGX "+str(total)+"</b></p>"
 page+="<form id=hcf-sale-form method=POST>"
 page+="<input id=hcf-item name=item placeholder='Item name' required>"
 page+="<input id=hcf-qty name=qty type=number placeholder='Qty' required>"
 page+="<input id=hcf-price name=price type=number placeholder='Price UGX' required>"
 page+="<button>+ Add Sale</button></form>"
 page+="<h3>What You Sold Today</h3>"
 page+="<table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"
 page+=rows+"</table>"
 page+="<p style='text-align:center'><a href=/messages>Messages</a> | <a href=/logout>Logout</a></p></div>"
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
 page+=OFF+NOTIF+INSTALL_JS
 return page
@app.route("/delete/<int:sale_id>")
def delete_sale(sale_id):
 if "shop" not in session:
  return redirect("/")
 q("DELETE FROM sales WHERE id=?",(sale_id,))
 if session["shop"]=="ADMIN":
  return redirect("/admin")
 return redirect("/shop")
@app.route("/logout")
def logout():
 session.clear()
 return redirect("/")
@app.route("/admin")
def admin():
 if "shop" not in session:
  return redirect("/shop")
 if session["shop"]!="ADMIN":
  return redirect("/shop")
 today=kampala_now().strftime("%Y-%m-%d")
 sales=q("SELECT * FROM sales WHERE date=? ORDER BY id DESC",(today,))
 t1=0
 t2=0
 list1=""
 list2=""
 sum1={}
 sum2={}
 for s in sales:
  qty=int(s["qty"] or 0)
  price=int(s["price"] or 0)
  amt=qty*price
  shopname=str(s["shop"] or "")
  itemname=str(s["item"] or "")
  timetxt=str(s["time"] or "")
  sid=s["id"]
  row="<tr><td>"+timetxt+"</td>"
  row+="<td>"+itemname+"</td>"
  row+="<td>"+str(qty)+"</td>"
  row+="<td>UGX "+str(amt)+"</td>"
  row+="<td><a class=del href=/delete/"+str(sid)+">Delete</a></td></tr>"
  if shopname=="Shop 1":
   t1+=amt
   list1+=row
   sum1[itemname]=sum1.get(itemname,0)+qty
  else:
   t2+=amt
   list2+=row
   sum2[itemname]=sum2.get(itemname,0)+qty
 if list1=="":
  list1="<tr><td colspan=5>No sales yet</td></tr>"
 if list2=="":
  list2="<tr><td colspan=5>No sales yet</td></tr>"
 s1txt=""
 for k,v in sum1.items():
  s1txt+=k+" x "+str(v)+"<br>"
 if s1txt=="":
  s1txt="Nothing sold yet"
 s2txt=""
 for k,v in sum2.items():
  s2txt+=k+" x "+str(v)+"<br>"
 if s2txt=="":
  s2txt="Nothing sold yet"
 try:
  ao=q("SELECT * FROM orders ORDER BY id DESC")
  ot=0
  op=0
  ob=0
  for o in ao:
   ot+=int(o["total"] or 0)
   op+=int(o["paid"] or 0)
   ob+=int(o["balance"] or 0)
 except Exception:
  ot=0
  op=0
  ob=0
 page=header("ADMIN")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card><h2>Admin - Boss Only</h2>"
 page+="<p style='text-align:center'>Today: "+today+"</p>"
 page+="<p style='text-align:center'><b>Shop 1: UGX "+str(t1)+"</b><br>"
 page+="<b>Shop 2: UGX "+str(t2)+"</b><br>"
 page+="<b>Grand: UGX "+str(t1+t2)+"</b></p>"
 page+="<div style='background:#FFF8E7;border:1px solid #f0e6c8;border-radius:12px;padding:12px;text-align:center'>"
 page+="<b>ORDERS</b><br>Made: UGX "+str(ot)+" | Paid: UGX "+str(op)
 page+=" | <b style='color:#d32f2f'>Balance: UGX "+str(ob)+"</b><br>"
 page+="<a href=/orders>Open Orders</a></div>"
 page+="<h3>SHOP 1 SOLD</h3><p>"+s1txt+"</p>"
 page+="<h3>SHOP 2 SOLD</h3><p>"+s2txt+"</p>"
 page+="<h3>SHOP 1 List</h3><table>"+list1+"</table>"
 page+="<h3>SHOP 2 List</h3><table>"+list2+"</table>"
 page+="<p style='text-align:center'><a href=/messages>Messages</a> | "
 page+="<a href=/records>Records</a> | <a href=/orders>Orders</a> | "
 page+="<a href=/send-report>Send Monthly Report</a> | <a href=/logout>Logout</a></p></div>"
 page+=OFF+NOTIF+INSTALL_JS
 return page
@app.route("/records")
def records():
 if "shop" not in session:
  return redirect("/")
 if session["shop"]!="ADMIN":
  return redirect("/shop")
 shop_filter=request.args.get("shop","ALL")
 one_month_ago=(kampala_now()-timedelta(days=30)).strftime("%Y-%m-%d")
 if shop_filter in ["Shop 1","Shop 2"]:
  sales=q("SELECT * FROM sales WHERE shop=? AND date>=? ORDER BY date DESC, id DESC",(shop_filter,one_month_ago))
 else:
  sales=q("SELECT * FROM sales WHERE date>=? ORDER BY date DESC, id DESC",(one_month_ago,))
 s1=q("SELECT * FROM sales WHERE shop='Shop 1' AND date>=? ORDER BY date DESC, id DESC",(one_month_ago,))
 s2=q("SELECT * FROM sales WHERE shop='Shop 2' AND date>=? ORDER BY date DESC, id DESC",(one_month_ago,))
 t1=0
 t2=0
 for s in s1:
  t1+=int(s["qty"] or 0)*int(s["price"] or 0)
 for s in s2:
  t2+=int(s["qty"] or 0)*int(s["price"] or 0)
 def mk(data):
  r=""
  for s in data:
   amt=int(s["qty"] or 0)*int(s["price"] or 0)
   r+="<tr><td>"+str(s["date"])+"</td>"
   r+="<td>"+str(s["time"])+"</td>"
   r+="<td>"+str(s["shop"])+"</td>"
   r+="<td>"+str(s["item"])+"</td>"
   r+="<td>"+str(s["qty"])+"</td>"
   r+="<td>UGX "+str(amt)+"</td></tr>"
  if r=="":
   r="<tr><td colspan=6>No records</td></tr>"
  return r
 page=header("RECORDS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card><h2>Records - ADMIN ONLY - Last 1 Month</h2>"
 page+="<p style='text-align:center'><b>Shop 1: UGX "+str(t1)+"</b> | "
 page+="<b>Shop 2: UGX "+str(t2)+"</b> | <b>Grand: UGX "+str(t1+t2)+"</b></p>"
 page+="<p style='text-align:center'><a href=/records?shop=ALL>ALL</a> | "
 page+="<a href=/records?shop=Shop%201>SHOP 1 ONLY</a> | "
 page+="<a href=/records?shop=Shop%202>SHOP 2 ONLY</a></p>"
 if shop_filter in ["Shop 1","Shop 2"]:
  page+="<h3>"+shop_filter.upper()+" - FULL 1 MONTH</h3>"
  page+="<table><tr><th>Date</th><th>Time</th><th>Shop</th><th>Item</th><th>Qty</th><th>Total</th></tr>"
  page+=mk(sales)+"</table>"
 else:
  page+="<h3>SHOP 1 - FULL 1 MONTH - UGX "+str(t1)+"</h3>"
  page+="<table><tr><th>Date</th><th>Time</th><th>Shop</th><th>Item</th><th>Qty</th><th>Total</th></tr>"
  page+=mk(s1)+"</table>"
  page+="<h3>SHOP 2 - FULL 1 MONTH - UGX "+str(t2)+"</h3>"
  page+="<table><tr><th>Date</th><th>Time</th><th>Shop</th><th>Item</th><th>Qty</th><th>Total</th></tr>"
  page+=mk(s2)+"</table>"
 page+="<p style='text-align:center'><a href=/admin>Back</a> | <a href=/orders>Orders</a> | "
 page+="<a href=/send-report>Send Monthly Report</a></p></div>"
 page+=OFF+NOTIF+INSTALL_JS
 return page
@app.route("/orders",methods=["GET","POST"])
def orders():
 if "shop" not in session:
  return redirect("/")
 if session["shop"]!="ADMIN":
  return redirect("/shop")
 if request.method=="POST":
  customer=request.form.get("customer","").strip()
  item=request.form.get("item","").strip()
  qty=int(request.form.get("qty",1) or 1)
  price=int(request.form.get("price",0) or 0)
  paid=int(request.form.get("paid",0) or 0)
  shop=request.form.get("shop","Shop 1")
  total=qty*price
  balance=total-paid
  if balance<=0:
   status="PAID"
   balance=0
  elif paid>0:
   status="PARTIAL"
  else:
   status="NOT PAID"
  now=kampala_now()
  q("INSERT INTO orders (customer,item,qty,price,total,paid,balance,status,shop,date,time) VALUES (?,?,?,?,?,?,?,?,?,?,?)",(customer,item,qty,price,total,paid,balance,status,shop,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/orders")
 ao=q("SELECT * FROM orders ORDER BY id DESC")
 to=0
 tp=0
 tb=0
 rows=""
 for o in ao:
  to+=int(o["total"] or 0)
  tp+=int(o["paid"] or 0)
  tb+=int(o["balance"] or 0)
  rows+="<tr><td>"+str(o["date"])+"</td>"
  rows+="<td><a href=/customer/"+str(o["customer"])+">"+str(o["customer"])+"</a><br>"+str(o["shop"])+"</td>"
  rows+="<td>"+str(o["item"])+"<br>"+str(o["qty"])+" x "+str(o["price"])+"</td>"
  rows+="<td>UGX "+str(o["total"])+"</td>"
  rows+="<td>UGX "+str(o["paid"])+"</td>"
  rows+="<td><b>UGX "+str(o["balance"])+"</b></td>"
  rows+="<td>"+str(o["status"])+"</td>"
  rows+="<td><a href=/order-pay/"+str(o["id"])+">Add Payment</a><br>"
  rows+="<a class=del href=/order-delete/"+str(o["id"])+">Delete</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=8>No orders yet</td></tr>"
 page=header("ORDERS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card><h2>ORDERS - ADMIN ONLY</h2>"
 page+="<p style='text-align:center'><b>Made: UGX "+str(to)+"</b><br>"
 page+="<b>Paid: UGX "+str(tp)+"</b><br>"
 page+="<b style='color:#d32f2f'>Balance: UGX "+str(tb)+"</b></p>"
 page+="<h3>Add New Order</h3><form method=POST>"
 page+="<input name=customer placeholder='Customer - e.g. Mum Rahim' required>"
 page+="<input name=item placeholder='Item' required>"
 page+="<input name=qty type=number placeholder='Qty' required>"
 page+="<input name=price type=number placeholder='Price per pc' required>"
 page+="<input name=paid type=number placeholder='Paid now (0 if not paid)' value='0'>"
 page+="<select name=shop><option>Shop 1</option><option>Shop 2</option></select>"
 page+="<button>+ Save Order</button></form>"
 page+="<h3>All Orders</h3><table><tr><th>Date</th><th>Customer</th><th>Item</th><th>Total</th><th>Paid</th><th>Balance</th><th>Status</th><th></th></tr>"
 page+=rows+"</table><p style='text-align:center'><a href=/admin>Back</a></p></div>"
 page+=OFF+NOTIF+INSTALL_JS
 return page
@app.route("/customer/<name>")
def customer_view(name):
 if "shop" not in session:
  return redirect("/shop")
 if session["shop"]!="ADMIN":
  return redirect("/shop")
 co=q("SELECT * FROM orders WHERE customer=? ORDER BY id DESC",(name,))
 total=0
 paid=0
 balance=0
 rows=""
 ct="HEAVEN CLASS FASHIONS - "+name+"\n"
 for o in co:
  total+=int(o["total"] or 0)
  paid+=int(o["paid"] or 0)
  balance+=int(o["balance"] or 0)
  rows+="<tr><td>"+str(o["date"])+"</td>"
  rows+="<td>"+str(o["item"])+"<br>"+str(o["qty"])+" x "+str(o["price"])+"</td>"
  rows+="<td>UGX "+str(o["total"])+"</td>"
  rows+="<td>UGX "+str(o["paid"])+"</td>"
  rows+="<td><b>UGX "+str(o["balance"])+"</b></td>"
  rows+="<td>"+str(o["status"])+"</td></tr>"
  ct+=str(o["date"])+" - "+str(o["item"])+" - "+str(o["qty"])+" x "+str(o["price"])
  ct+=" = "+str(o["total"])+" | Paid "+str(o["paid"])+" | Bal "+str(o["balance"])+"\n"
 ct+="Total: "+str(total)+" | Paid: "+str(paid)+" | Balance: "+str(balance)+"\n"
 ct+="---\nThank you, Heaven Class Fashions"
 if rows=="":
  rows="<tr><td colspan=6>No orders</td></tr>"
 page=header(name)+topbar("ADMIN")+NET
 page+="<div class=card><h2>"+name+"</h2>"
 page+="<p style='text-align:center'><b>Total: UGX "+str(total)+"</b><br>"
 page+="<b>Paid: UGX "+str(paid)+"</b><br>"
 page+="<b style='color:#d32f2f;font-size:18px'>TOTAL BALANCE: UGX "+str(balance)+"</b></p>"
 page+="<h3>Copy To WhatsApp</h3>"
 page+="<textarea id='hcf-copy' style='width:100%;height:140px;padding:12px'>"+ct+"</textarea>"
 page+="<button onclick=\"let t=document.getElementById('hcf-copy');t.select();document.execCommand('copy');alert('Copied - Paste in WhatsApp')\" style='background:#1ABC9C'>Copy All</button>"
 page+="<h3>All Orders For This Customer</h3>"
 page+="<table><tr><th>Date</th><th>Item</th><th>Total</th><th>Paid</th><th>Balance</th><th>Status</th></tr>"
 page+=rows+"</table>"
 page+="<h3>Add New Order For "+name+"</h3>"
 page+="<form method=POST action=/orders>"
 page+="<input type=hidden name=customer value='"+name+"'>"
 page+="<input name=item placeholder='Item' required>"
 page+="<input name=qty type=number placeholder='Qty' required>"
 page+="<input name=price type=number placeholder='Price' required>"
 page+="<input name=paid type=number placeholder='Paid now' value='0'>"
 page+="<select name=shop><option>Shop 1</option><option>Shop 2</option></select>"
 page+="<button>+ Add New Order - Balance Adds Automatically</button></form>"
 page+="<p style='text-align:center'>Old Balance UGX "+str(balance)+" + new = new total automatically.</p>"
 page+="<p style='text-align:center'><a href=/orders>Back</a></p></div>"
 page+=OFF+NOTIF+INSTALL_JS
 return page
@app.route("/order-pay/<int:oid>",methods=["GET","POST"])
def order_pay(oid):
 if "shop" not in session:
  return redirect("/shop")
 if session["shop"]!="ADMIN":
  return redirect("/shop")
 o=q("SELECT * FROM orders WHERE id=?",(oid,))
 if not o:
  return redirect("/orders")
 o=o[0]
 if request.method=="POST":
  add=int(request.form.get("add_paid",0) or 0)
  np=int(o["paid"] or 0)+add
  nb=int(o["total"] or 0)-np
  if nb<=0:
   nb=0
   st="PAID"
  else:
   st="PARTIAL"
  q("UPDATE orders SET paid=?,balance=?,status=? WHERE id=?",(np,nb,st,oid))
  return redirect("/orders")
 page=header("ADD PAYMENT")
 page+="<div class=card><h2>Add Payment</h2>"
 page+="<p style='text-align:center'><b>"+str(o["customer"])+"</b> - "+str(o["item"])
 page+="<br>Total: UGX "+str(o["total"])+" | Paid: UGX "+str(o["paid"])
 page+=" | Balance: UGX "+str(o["balance"])+"</p>"
 page+="<form method=POST><input name=add_paid type=number placeholder='Amount paying now' required>"
 page+="<button>Save Payment</button></form>"
 page+="<p style='text-align:center'><a href=/orders>Back</a></p></div>"
 return page
@app.route("/order-delete/<int:oid>")
def order_delete(oid):
 if "shop" not in session:
  return redirect("/shop")
 if session["shop"]!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM orders WHERE id=?",(oid,))
 return redirect("/orders")
def msg_preview(me):
 if me!="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL') ORDER BY id DESC LIMIT 5",(me,))
  if not msgs:
   h="<div style='background:#fff3cd;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'>"
   h+="<b>Messages</b><br><small>No new</small><br><a href=/messages>Open Messages</a></div>"
   return h
  last=msgs[0]
  h="<div style='background:#fff3cd;padding:12px;border-radius:12px;margin-bottom:12px'>"
  h+="<b>"+str(len(msgs))+" new</b><br>"
  h+="<div style='background:white;padding:10px;border-radius:10px'>"
  h+=str(last["sender"])+"<br>"+str(last["message"])[:80]+"</div>"
  h+="<a href=/messages>Open - Show More</a></div>"
  return h
 html=""
 for shopname in ["Shop 1","Shop 2"]:
  msgs=q("SELECT * FROM messages WHERE sender=? ORDER BY id DESC LIMIT 5",(shopname,))
  if not msgs:
   html+="<div style='background:#eef1ff;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'>"
   html+="<b>"+shopname+" No messages</b></div>"
  else:
   last=msgs[0]
   html+="<div style='background:#eef1ff;padding:12px;border-radius:12px;margin-bottom:12px'>"
   html+="<b>"+shopname+" "+str(len(msgs))+" new</b><br>"
   html+="<div style='background:white;padding:10px;border-radius:10px'>"
   html+=str(last["sender"])+"<br>"+str(last["message"])[:80]+"</div>"
   html+="<a href=/messages>Open</a></div>"
 return html
def photo_preview(me):
 if me!="ADMIN":
  pics=q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC LIMIT 5",(me,))
  if pics:
   h="<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'>"
   h+="<b>"+str(len(pics))+" photo(s) available</b><br><a href=/messages>View in Messages</a></div>"
   return h
  return ""
 html=""
 for shopname in ["Shop 1","Shop 2"]:
  pics=q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC LIMIT 5",(shopname,))
  if not pics:
   html+="<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'>"
   html+="<b>"+shopname+" - No photos</b></div>"
  else:
   html+="<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'>"
   html+="<b>"+shopname+" - "+str(len(pics))+" photo(s) available</b><br><a href=/messages>View</a></div>"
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
 html+=" style='width:48px;height:48px;background:#e8f5e9;border-radius:50%'>CAM</label>"
 html+="<button type=submit"
 html+=" style='width:48px;height:48px;border-radius:50%;font-size:20px'>SEND</button>"
 html+="</form>"
 html+="<div id='hcf-prev' style='display:none;text-align:center'>"
 html+="<img id='hcf-prev-img' style='width:100%;border-radius:12px'>"
 html+="<p>Photo ready - press SEND</p></div>"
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
 if "shop" not in session:
  return redirect("/")
 if session["shop"]=="ADMIN":
  return redirect("/admin")
 me=session["shop"]
 now=kampala_now()
 d=now.strftime("%Y-%m-%d")
 tm=now.strftime("%H:%M")
 msg=request.form.get("message","").strip()
 if msg!="":
  q("INSERT INTO messages (sender,receiver,message,date,time) VALUES (?,?,?,?,?)",(me,"ADMIN",msg,d,tm))
 f=request.files.get("photo")
 if f and f.filename!="":
  data=f.read()
  if len(data)<=5000000:
   b64=base64.b64encode(data).decode()
   mime=f.mimetype or "image/jpeg"
   img="data:"+mime+";base64,"+b64
   cap=msg if msg!="" else "Photo"
   q("INSERT INTO photos (shop,caption,image,date,time) VALUES (?,?,?,?,?)",(me,cap,img,d,tm))
 return redirect("/shop")
@app.route("/delete-photo/<int:photo_id>")
def delete_photo(photo_id):
 if "shop" not in session:
  return redirect("/")
 q("DELETE FROM photos WHERE id=?",(photo_id,))
 if session["shop"]=="ADMIN":
  return redirect("/admin")
 return redirect("/shop")
@app.route("/messages",methods=["GET","POST"])
def messages():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"]
 if request.method=="POST":
  msg=request.form.get("message","").strip()
  if msg!="":
   now=kampala_now()
   if me=="ADMIN":
    recv=request.form.get("receiver","ALL")
   else:
    recv="ADMIN"
   q("INSERT INTO messages (sender,receiver,message,date,time) VALUES (?,?,?,?,?)",(me,recv,msg,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
   return redirect("/messages")
 if me=="ADMIN":
  all_msgs=q("SELECT * FROM messages ORDER BY id DESC")
  all_photos=q("SELECT * FROM photos ORDER BY id DESC")
 else:
  all_msgs=q("SELECT * FROM messages WHERE sender=? OR receiver=? OR receiver='ALL' ORDER BY id DESC",(me,me))
  all_photos=q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC",(me,))
 html=""
 if all_msgs:
  m0=all_msgs[0]
  s0=str(m0["sender"])
  d0=str(m0["date"])
  t0=str(m0["time"])
  txt0=str(m0["message"])
  html+="<div class='msg'><b>"+s0+"</b>"
  html+="<br><small>"+d0+" "+t0+"</small>"
  html+="<br>"+txt0+"</div>"
  for m in all_msgs[1:]:
   sm=str(m["sender"])
   dm=str(m["date"])
   tm2=str(m["time"])
   txtm=str(m["message"])
   html+="<div class='msg hcf-msg-item' style='display:none'>"
   html+="<b>"+sm+"</b>"
   html+="<br><small>"+dm+" "+tm2+"</small>"
   html+="<br>"+txtm+"</div>"
  if len(all_msgs)>1:
   html+="<button onclick=\"document.querySelectorAll('.hcf-msg-item').forEach(e=>e.style.display='block');this.style.display='none'\""
   html+=" style='background:#fff3cd;color:#000'>Show More</button>"
 if all_photos:
  html+="<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin:12px 0;text-align:center'>"
  html+="<b>"+str(len(all_photos))+" photo(s) available</b><br>"
  html+="<button onclick=\"document.getElementById('hcf-all-photos').style.display='block';this.style.display='none'\" style='background:#0f1663;color:white'>Show Photos</button></div>"
  html+="<div id='hcf-all-photos' style='display:none'>"
  for p in all_photos:
   pid=p["id"]
   cap=str(p["caption"])
   img=str(p["image"])
   html+="<div style='background:white;padding:8px;border-radius:10px;margin-top:8px'>"
   html+="<b>"+cap+"</b><br>"
   html+="<img src=\""+img+"\" style='width:100%;border-radius:10px'><br>"
   html+="<a class=del href=/delete-photo/"+str(pid)+">Delete Photo</a></div>"
  html+="</div>"
 if html=="":
  html="<p>No messages yet</p>"
 page=header("MESSAGES")+topbar(me)+NET+bell_box(me)
 page+="<div class=card><h2>Messages</h2>"
 page+="<form method=POST>"
 page+="<input name=message placeholder='Type message...' required>"
 if me=="ADMIN":
  page+="<select name=receiver>"
  page+="<option value='ALL'>ALL Shops</option>"
  page+="<option value='Shop 1'>Shop 1</option>"
  page+="<option value='Shop 2'>Shop 2</option>"
  page+="</select>"
 page+="<button>Send Message</button></form><hr>"
 page+=html
 if me=="ADMIN":
  back="/admin"
 else:
  back="/shop"
 page+="<p><a href="+back+">Back</a> | <a href=/logout>Logout</a></p></div>"
 page+="<script>setTimeout(function(){location.reload()},30000)</script>"
 page+=OFF+NOTIF+INSTALL_JS
 return page
with app.app_context():
 init_db()
if __name__=="__main__":
 port=int(os.environ.get("PORT",5000))
 app.run(host="0.0.0.0",port=port)
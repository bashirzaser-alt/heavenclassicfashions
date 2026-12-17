import os
import sqlite3
import smtplib
import time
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
def val(row,key):
 try:
  return row[key]
 except Exception:
  return ""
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
  cur.execute("CREATE TABLE IF NOT EXISTS sales(id SERIAL PRIMARY KEY,shop TEXT,item TEXT,qty INTEGER,price INTEGER,date TEXT,time TEXT,client_id TEXT)")
  cur.execute("ALTER TABLE sales ADD COLUMN IF NOT EXISTS client_id TEXT")
  cur.execute("ALTER TABLE sales ADD COLUMN IF NOT EXISTS shop TEXT")
  cur.execute("ALTER TABLE sales ADD COLUMN IF NOT EXISTS item TEXT")
  cur.execute("ALTER TABLE sales ADD COLUMN IF NOT EXISTS qty INTEGER")
  cur.execute("ALTER TABLE sales ADD COLUMN IF NOT EXISTS price INTEGER")
  cur.execute("ALTER TABLE sales ADD COLUMN IF NOT EXISTS date TEXT")
  cur.execute("ALTER TABLE sales ADD COLUMN IF NOT EXISTS time TEXT")
  cur.execute("CREATE TABLE IF NOT EXISTS messages(id SERIAL PRIMARY KEY,sender TEXT,receiver TEXT,message TEXT,date TEXT,time TEXT)")
  cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS sender TEXT")
  cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS receiver TEXT")
  cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS message TEXT")
  cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS date TEXT")
  cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS time TEXT")
  cur.execute("CREATE TABLE IF NOT EXISTS reads(id SERIAL PRIMARY KEY,msg_id INTEGER,reader TEXT,UNIQUE(msg_id,reader))")
  cur.execute("CREATE TABLE IF NOT EXISTS customers(id SERIAL PRIMARY KEY,name TEXT UNIQUE)")
  cur.execute("CREATE TABLE IF NOT EXISTS orders(id SERIAL PRIMARY KEY,customer TEXT,item TEXT,qty INTEGER,price INTEGER,total INTEGER,paid INTEGER,balance INTEGER,status TEXT,shop TEXT,date TEXT,time TEXT,group_id TEXT)")
  for c in ["customer TEXT","item TEXT","qty INTEGER","price INTEGER","total INTEGER","paid INTEGER","balance INTEGER","status TEXT","shop TEXT","date TEXT","time TEXT","group_id TEXT"]:
   cur.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS "+c)
  cur.execute("CREATE TABLE IF NOT EXISTS credits(id SERIAL PRIMARY KEY,customer TEXT,amount INTEGER,note TEXT,date TEXT,time TEXT)")
  for c in ["customer TEXT","amount INTEGER","note TEXT","date TEXT","time TEXT"]:
   cur.execute("ALTER TABLE credits ADD COLUMN IF NOT EXISTS "+c)
 else:
  cur.execute("CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY AUTOINCREMENT,shop TEXT,item TEXT,qty INTEGER,price INTEGER,date TEXT,time TEXT,client_id TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT,sender TEXT,receiver TEXT,message TEXT,date TEXT,time TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS reads(id INTEGER PRIMARY KEY AUTOINCREMENT,msg_id INTEGER,reader TEXT,UNIQUE(msg_id,reader))")
  cur.execute("CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT UNIQUE)")
  cur.execute("CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,customer TEXT,item TEXT,qty INTEGER,price INTEGER,total INTEGER,paid INTEGER,balance INTEGER,status TEXT,shop TEXT,date TEXT,time TEXT,group_id TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS credits(id INTEGER PRIMARY KEY AUTOINCREMENT,customer TEXT,amount INTEGER,note TEXT,date TEXT,time TEXT)")
  for col in ["client_id TEXT"]:
   try:
    cur.execute("ALTER TABLE sales ADD COLUMN "+col)
   except Exception:
    pass
  for col in ["group_id TEXT"]:
   try:
    cur.execute("ALTER TABLE orders ADD COLUMN "+col)
   except Exception:
    pass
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
def clean_num(txt,default=0):
 txt=str(txt or "").replace(",","").replace(" ","").strip()
 if not txt:
  return default
 try:
  return int(float(txt))
 except Exception:
  return default
def save_customer(name):
 name=str(name or "").strip()
 if not name:
  return
 rows=q("SELECT * FROM customers WHERE name=?",(name,))
 if not rows:
  q("INSERT INTO customers (name) VALUES (?)",(name,))
SHOPS={"1234":"Shop 1","5678":"Shop 2","9999":"ADMIN"}
LOGO="<div style='text-align:center;padding:16px 10px 8px'>"
LOGO+="<div style='width:105px;height:105px;margin:0 auto;background:linear-gradient(145deg,#ffe680,#FFD700,#c9a227);border-radius:50%;display:flex;align-items:center;justify-content:center;border:3px solid #fff;box-shadow:0 6px 18px rgba(0,0,0,.45),inset 0 2px 6px #fff'>"
LOGO+="<div style='font-family:Georgia,serif;font-size:30px;font-weight:900;color:#0f1663;letter-spacing:2px'>HCF</div>"
LOGO+="</div>"
LOGO+="<h1 style='font-family:Georgia,serif;font-size:28px;letter-spacing:4px;color:#FFD700;margin:10px 0 0;text-shadow:0 2px 6px rgba(0,0,0,.5)'>"
LOGO+="HEAVEN CLASS<br>"
LOGO+="<span style='font-size:19px;letter-spacing:8px'>FASHIONS</span></h1>"
LOGO+="<div style='width:120px;height:3px;background:linear-gradient(90deg,transparent,#FFD700,transparent);margin:10px auto 0'></div></div>"
BIG_LOGO="<div style='text-align:center;padding:14px 0 6px'>"
BIG_LOGO+="<div style='width:92px;height:92px;margin:0 auto;background:linear-gradient(145deg,#fff3a6,#FFD700,#b8860b);border-radius:50%;display:flex;align-items:center;justify-content:center;border:3px solid #0f1663;box-shadow:0 8px 20px rgba(0,0,0,.35),inset 0 3px 8px #fff'>"
BIG_LOGO+="<div style='font-family:Georgia,serif;font-size:28px;font-weight:900;color:#0f1663;letter-spacing:2px'>HCF</div></div>"
BIG_LOGO+="<div style='font-family:Georgia,serif;font-size:20px;font-weight:900;letter-spacing:4px;color:#0f1663;margin-top:8px'>HEAVEN CLASS</div>"
BIG_LOGO+="<div style='font-family:Georgia,serif;font-size:14px;letter-spacing:8px;color:#b8860b'>FASHIONS</div>"
BIG_LOGO+="<div style='width:130px;height:3px;background:linear-gradient(90deg,transparent,#FFD700,transparent);margin:10px auto 0'></div></div>"
GOLD_BTN="display:block;text-align:center;background:linear-gradient(180deg,#ffe680,#FFD700,#d4af37);color:#0f1663;font-weight:900;font-size:18px;padding:16px;border-radius:16px;text-decoration:none;box-shadow:0 6px 0 #9c7c12,0 10px 18px rgba(0,0,0,.3);margin:12px 0"
def header(t):
 s="<!DOCTYPE html><html><head>"
 s+="<meta name='viewport' content='width=device-width,initial-scale=1'>"
 s+="<title>"+t+"</title>"
 s+="<link rel='manifest' href='/manifest.json'>"
 s+="<link rel='icon' href='/icon.svg'>"
 s+="<meta name='theme-color' content='#0f1663'>"
 s+="<style>"
 s+="body{background:#0f1663;font-family:Arial;margin:0;padding:0;overflow-x:hidden}"
 s+=".card{background:white;padding:14px;color:#222;overflow:hidden}"
 s+="h2,h3{text-align:center;color:#0f1663}"
 s+="input,select{width:100%;padding:14px;margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}"
 s+="button{width:100%;padding:15px;background:#0f1663;color:white;border:none;border-radius:13px;font-size:17px;font-weight:bold}"
 s+="button:active,a:active{transform:translateY(3px);box-shadow:0 2px 0 #9c7c12 !important}"
 s+="table{width:100%;border-collapse:collapse;font-size:12px}"
 s+="th,td{padding:5px 4px;border-bottom:1px solid #eee;text-align:left;word-break:break-word}"
 s+="a{color:#0f1663;font-weight:bold;text-decoration:none}"
 s+=".del{color:#d32f2f;background:#ffebeb;border:1px solid #ffcaca;padding:7px 14px;border-radius:9px;display:inline-block;font-size:14px;font-weight:bold}"
 s+=".wrap{overflow-x:auto;width:100%}"
 s+="*{box-sizing:border-box}</style></head><body>"+LOGO
 return s
OFF="<script>"
OFF+="function hcfGet(){try{return JSON.parse(localStorage.getItem('hcf_pending')||'[]')}catch(e){return []}}"
OFF+="function hcfSet(a){localStorage.setItem('hcf_pending',JSON.stringify(a))}"
OFF+="function hcfBar(){let el=document.getElementById('hcf-net');if(!el)return;let p=hcfGet();"
OFF+="if(!navigator.onLine){el.innerHTML='OFFLINE Saved ('+p.length+')'}"
OFF+="else if(p.length>0){el.innerHTML='Syncing '+p.length}else{el.innerHTML='ONLINE'}}"
OFF+="async function hcfSync(){let p=hcfGet();if(p.length==0){hcfBar();return}"
OFF+="if(!navigator.onLine)return;"
OFF+="try{let r=await fetch('/api/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sales:p})});"
OFF+="let j=await r.json();if(j.ok){hcfSet([]);hcfBar();setTimeout(()=>location.reload(),800)}}catch(e){}}"
OFF+="window.addEventListener('online',()=>{hcfBar();hcfSync()});"
OFF+="setInterval(hcfSync,300000);"
OFF+="document.addEventListener('DOMContentLoaded',()=>{hcfBar();hcfSync()});"
OFF+="</script>"
NOTIF="<script>"
NOTIF+="let lastMsg=localStorage.getItem('hcf_lastmsg')||'';"
NOTIF+="async function checkMsg(){try{let r=await fetch('/api/lastmsg');let j=await r.json();"
NOTIF+="if(j.msg && j.msg!=lastMsg && lastMsg!=''){"
NOTIF+="if(Notification.permission=='granted'){new Notification('Heaven Class',{body:j.msg})}}"
NOTIF+="if(j.msg){localStorage.setItem('hcf_lastmsg',j.msg)}}catch(e){}}"
NOTIF+="setInterval(checkMsg,300000);"
NOTIF+="</script>"
INSTALL_JS="<script>"
INSTALL_JS+="let hcfInstall=null;"
INSTALL_JS+="window.addEventListener('beforeinstallprompt',function(e){e.preventDefault();hcfInstall=e;"
INSTALL_JS+="let b=document.getElementById('hcf-install-btn');if(b){b.style.display='block'}});"
INSTALL_JS+="function hcfInstallApp(){if(hcfInstall){hcfInstall.prompt()}}"
INSTALL_JS+="</script>"
INSTALL_BTN="<button id='hcf-install-btn' onclick='hcfInstallApp()' "
INSTALL_BTN+="style='display:none;background:#FFD700;color:#000;margin:10px 0'>Install HCF App</button>"
NET="<div id='hcf-net' style='text-align:center;padding:10px;font-weight:bold;background:#d4edda'>ONLINE</div>"
def topbar(me):
 if me=="ADMIN":
  sql="SELECT * FROM messages WHERE sender!='ADMIN' "
  sql+="AND id NOT IN (SELECT msg_id FROM reads WHERE reader='ADMIN')"
  msgs=q(sql)
 else:
  sql="SELECT * FROM messages WHERE sender='ADMIN' "
  sql+="AND (receiver=? OR receiver='ALL') "
  sql+="AND id NOT IN (SELECT msg_id FROM reads WHERE reader=?)"
  msgs=q(sql,(me,me))
 mc=len(msgs)
 badge=""
 if mc>0:
  num=str(mc)
  if mc>9:
   num="9+"
  badge="<span style='position:absolute;top:-8px;right:-10px;background:#ff0000;"
  badge+="color:white;font-size:12px;font-weight:bold;padding:3px 7px;border-radius:50%'>"
  badge+=num+"</span>"
 home="<span style='font-size:26px;color:white'>H</span>"
 mess="<span style='position:relative;display:inline-block;width:34px;height:34px;"
 mess+="background:black;border-radius:50%;text-align:center;line-height:34px;"
 mess+="color:white;font-size:20px;font-weight:bold'>M</span>"
 s1="<span style='font-size:18px;color:white;font-weight:bold'>S1</span>"
 s2="<span style='font-size:18px;color:white;font-weight:bold'>S2</span>"
 t="<div style='background:#0f1663;display:flex;justify-content:space-around;"
 t+="align-items:center;padding:14px 5px;position:sticky;top:0;z-index:99'>"
 t+="<a href=/shop>"+home+"</a>"
 t+="<a href=/messages style='position:relative'>"+mess+badge+"</a>"
 if me=="ADMIN":
  t+="<a href=/records?shop=Shop%201>"+s1+"</a>"
  t+="<a href=/records?shop=Shop%202>"+s2+"</a>"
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
 js+="self.addEventListener('fetch',e=>{});"
 return Response(js,mimetype="application/javascript")
@app.route("/manifest.json")
def manifest():
 d=dict(name="Heaven Class Fashions",short_name="HCF")
 d.update(start_url="/",display="standalone")
 d.update(background_color="#0f1663",theme_color="#0f1663")
 icon=dict(src="/icon.svg",sizes="512x512")
 icon.update(type="image/svg+xml",purpose="any maskable")
 d.update(icons=[icon])
 return jsonify(d)
@app.route("/api/lastmsg")
def api_lastmsg():
 if "shop" not in session:
  return jsonify(dict(msg=""))
 me=session.get("shop")
 if me=="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN' ORDER BY id DESC LIMIT 1")
 else:
  sql="SELECT * FROM messages WHERE sender='ADMIN' "
  sql+="AND (receiver=? OR receiver='ALL') ORDER BY id DESC LIMIT 1"
  msgs=q(sql,(me,))
 if not msgs:
  return jsonify(dict(msg=""))
 return jsonify(dict(msg=str(val(msgs[0],'message'))[:100]))
@app.route("/api/sync",methods=["POST"])
def api_sync():
 if "shop" not in session:
  return jsonify(dict(ok=False)),401
 data=request.get_json(force=True,silent=True) or {}
 saved=0
 for s in data.get("sales",[]):
  try:
   shop=s.get("shop") or session.get("shop")
   item=str(s.get("item","")).strip()
   qty=clean_num(s.get("qty",1),1)
   price=clean_num(s.get("price",0),0)
   date=s.get("date") or kampala_now().strftime("%Y-%m-%d")
   tm=s.get("time") or kampala_now().strftime("%H:%M")
   cid=s.get("client_id") or "x"
   if not item or price<=0:
    continue
   if q("SELECT * FROM sales WHERE client_id=?",(cid,)):
    continue
   sql="INSERT INTO sales (shop,item,qty,price,date,time,client_id) "
   sql+="VALUES (?,?,?,?,?,?,?)"
   q(sql,(shop,item,qty,price,date,tm,cid))
   saved+=1
  except Exception:
   continue
 return jsonify(dict(ok=True,saved=saved))
@app.route("/",methods=["GET","POST"])
def login():
 if request.method=="POST":
  code=request.form.get("code","").strip()
  if code in SHOPS:
   session["shop"]=SHOPS.get(code)
   if session.get("shop")=="ADMIN":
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
 p+="<button>Login</button></form></div>"
 return header("HEAVEN CLASS FASHIONS")+p+OFF+NOTIF+INSTALL_JS
def send_monthly_report():
 now=kampala_now()
 last=now.replace(day=1)-timedelta(days=1)
 mstr=last.strftime("%Y-%m")
 mname=last.strftime("%B %Y")
 sales=q("SELECT * FROM sales WHERE date LIKE ?",(mstr+"%",))
 if not sales:
  return "No sales last month"
 total=0
 text="Heaven Class - "+mname+"\n\n"
 for s in sales:
  qty=int(val(s,'qty') or 0)
  price=int(val(s,'price') or 0)
  amt=qty*price
  total+=amt
  text+=str(val(s,'date'))+" - "+str(val(s,'shop'))+" - "
  text+=str(val(s,'item'))+" - "+str(qty)+" x "+str(price)
  text+=" = "+str(amt)+" UGX\n"
 text+="\nTOTAL: "+str(total)+" UGX"
 msg=MIMEText(text)
 msg["Subject"]="Heaven Sales - "+mname
 msg["From"]=os.environ.get("EMAIL_USER")
 msg["To"]=os.environ.get("REPORT_TO")
 with smtplib.SMTP_SSL("smtp.gmail.com",465) as server:
  server.login(os.environ.get("EMAIL_USER"),os.environ.get("EMAIL_PASS"))
  server.send_message(msg)
 q("DELETE FROM sales WHERE date LIKE ?",(mstr+"%",))
 return "Sent "+mname
@app.route("/send-report")
def send_report_route():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 return send_monthly_report()
def bell_box(me):
 if me=="ADMIN":
  sql="SELECT * FROM messages WHERE sender!='ADMIN' "
  sql+="AND id NOT IN (SELECT msg_id FROM reads WHERE reader='ADMIN') "
  sql+="ORDER BY id DESC LIMIT 1"
  msgs=q(sql)
 else:
  sql="SELECT * FROM messages WHERE sender='ADMIN' "
  sql+="AND (receiver=? OR receiver='ALL') "
  sql+="AND id NOT IN (SELECT msg_id FROM reads WHERE reader=?) "
  sql+="ORDER BY id DESC LIMIT 1"
  msgs=q(sql,(me,me))
 if not msgs:
  b="<div style='text-align:center;background:#fff;padding:10px;"
  b+="border-radius:12px;margin:10px 0'>No new messages</div>"
  return b
 txt=str(val(msgs[0],'message'))[:80]
 if txt.startswith("VOICE:"):
  txt="Voice message"
 b="<a href=/messages style='display:block;text-align:center;"
 b+="background:#fff3cd;padding:12px;border-radius:12px;margin:10px 0;"
 b+="text-decoration:none;color:#000'>"
 b+="<b>You have a message!</b><br>"+txt+"<br>"
 b+="<small>Tap to open Messages</small></a>"
 return b
@app.route("/shop",methods=["GET","POST"])
def shop():
 if "shop" not in session:
  return redirect("/")
 if session.get("shop")=="ADMIN":
  return redirect("/admin")
 shop_name=session.get("shop")
 today=kampala_now().strftime("%Y-%m-%d")
 if request.method=="POST":
  item=request.form.get("item","").strip()
  qty=clean_num(request.form.get("qty","1"),1)
  price=clean_num(request.form.get("price","0"),0)
  if not item or price<=0 or qty<=0:
   return redirect("/shop")
  tm=kampala_now().strftime("%H:%M")
  cid=shop_name+"-"+today+"-"+tm+"-"+item
  cid+="-"+str(qty)+"-"+str(price)
  cid+="-"+str(datetime.now().timestamp())
  sql="INSERT INTO sales (shop,item,qty,price,date,time,client_id) "
  sql+="VALUES (?,?,?,?,?,?,?)"
  q(sql,(shop_name,item,qty,price,today,tm,cid))
  return redirect("/shop")
 sql="SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC"
 sales=q(sql,(shop_name,today))
 total=0
 rows=""
 for s in sales:
  qty=int(val(s,'qty') or 0)
  amt=qty*int(val(s,'price') or 0)
  total+=amt
  rows+="<tr><td>"+str(val(s,'time'))+"</td>"
  rows+="<td>"+str(val(s,'item'))+"</td>"
  rows+="<td>"+str(qty)+"</td>"
  rows+="<td>UGX "+str(amt)+"</td>"
  rows+="<td><a class=del href=/delete/"+str(val(s,'id'))+">Delete</a></td></tr>"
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
 page+="<div class=wrap><table>"
 page+="<tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"
 page+=rows+"</table></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/messages>Messages</a> | <a href=/logout>Logout</a></p></div>"
 page+="<script>"
 page+="document.getElementById('hcf-sale-form')"
 page+=".addEventListener('submit',function(e){"
 page+="if(!navigator.onLine){e.preventDefault();"
 page+="let item=document.getElementById('hcf-item').value.trim();"
 page+="let qty=parseInt(document.getElementById('hcf-qty').value||1);"
 page+="let price=parseInt(document.getElementById('hcf-price').value||0);"
 page+="if(!item||!price){alert('Enter item and price');return}"
 page+="let now=new Date();"
 page+="let sale={shop:'SHOPNAME',item:item,qty:qty,price:price,"
 page+="date:now.toISOString().slice(0,10),"
 page+="time:now.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}),"
 page+="client_id:'offline-'+Date.now()};"
 page+="let p=hcfGet();p.push(sale);hcfSet(p);"
 page+="alert('Saved OFFLINE');location.reload()}});"
 page+="</script>"
 page=page.replace("SHOPNAME",shop_name)
 return page+OFF+NOTIF+INSTALL_JS
@app.route("/delete/<int:sale_id>")
def delete_sale(sale_id):
 if "shop" not in session:
  return redirect("/")
 q("DELETE FROM sales WHERE id=?",(sale_id,))
 return redirect("/admin" if session.get("shop")=="ADMIN" else "/shop")
@app.route("/logout")
def logout():
 session.clear()
 return redirect("/")
@app.route("/admin")
def admin():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 today=kampala_now().strftime("%Y-%m-%d")
 sales=q("SELECT * FROM sales WHERE date=? ORDER BY id DESC",(today,))
 t1=t2=0
 list1=list2=""
 for s in sales:
  qty=int(val(s,'qty') or 0)
  amt=qty*int(val(s,'price') or 0)
  row="<tr><td>"+str(val(s,'time'))+"</td>"
  row+="<td>"+str(val(s,'item'))+"</td>"
  row+="<td>"+str(qty)+"</td>"
  row+="<td>UGX "+str(amt)+"</td>"
  row+="<td><a class=del href=/delete/"+str(val(s,'id'))+">Delete</a></td></tr>"
  if str(val(s,'shop'))=="Shop 1":
   t1+=amt
   list1+=row
  else:
   t2+=amt
   list2+=row
 if list1=="":
  list1="<tr><td colspan=5>No sales yet</td></tr>"
 if list2=="":
  list2="<tr><td colspan=5>No sales yet</td></tr>"
 ao=q("SELECT * FROM orders ORDER BY id DESC")
 ot=sum(int(val(o,'total') or 0) for o in ao)
 op=sum(int(val(o,'paid') or 0) for o in ao)
 ob=sum(int(val(o,'balance') or 0) for o in ao)
 cr=q("SELECT * FROM credits ORDER BY id DESC")
 ct=sum(int(val(c,'amount') or 0) for c in cr)
 page=header("ADMIN")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card>"+BIG_LOGO
 page+="<p style='text-align:center'>Today: "+today+"</p>"
 page+="<p style='text-align:center'>"
 page+="<b>Shop 1: UGX "+str(t1)+"</b><br>"
 page+="<b>Shop 2: UGX "+str(t2)+"</b><br>"
 page+="<b>Grand: UGX "+str(t1+t2)+"</b></p>"
 page+="<h3>SHOP 1 List</h3>"
 page+="<button onclick=\"let e=document.getElementById('list1');"
 page+="if(e.style.display=='none'){e.style.display='block';this.innerText='Show Less'}"
 page+="else{e.style.display='none';this.innerText='Show More'}\" "
 page+="style='"+GOLD_BTN+"'>Show More</button>"
 page+="<div id='list1' style='display:none'><div class=wrap><table>"+list1+"</table></div></div>"
 page+="<h3>SHOP 2 List</h3>"
 page+="<button onclick=\"let e=document.getElementById('list2');"
 page+="if(e.style.display=='none'){e.style.display='block';this.innerText='Show Less'}"
 page+="else{e.style.display='none';this.innerText='Show More'}\" "
 page+="style='"+GOLD_BTN+"'>Show More</button>"
 page+="<div id='list2' style='display:none'><div class=wrap><table>"+list2+"</table></div></div>"
 page+="<div style='background:#FFF8E7;border-radius:16px;"
 page+="padding:16px;text-align:center;margin:16px 0'><b>ORDERS</b><br>"
 page+="Made: UGX "+str(ot)+" | Paid: UGX "+str(op)+" | "
 page+="<b style='color:#d32f2f'>Balance: UGX "+str(ob)+"</b>"
 page+="<a href=/orders style='"+GOLD_BTN+"'>Open Orders</a></div>"
 page+="<div style='background:#e8f5e9;border-radius:16px;"
 page+="padding:16px;text-align:center;margin:16px 0'><b>CREDITS</b><br>"
 page+="Total Credits: <b>UGX "+str(ct)+"</b>"
 page+="<a href=/credits style='"+GOLD_BTN+"'>Open Credits</a></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/messages>Messages</a> | "
 page+="<a href=/records>Records</a> | "
 page+="<a href=/send-report>Send Monthly Report</a> | "
 page+="<a href=/logout>Logout</a></p></div>"
 return page+OFF+NOTIF+INSTALL_JS
@app.route("/records")
def records():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 shop_filter=request.args.get("shop","Shop 1")
 one_month_ago=(kampala_now()-timedelta(days=30)).strftime("%Y-%m-%d")
 sql="SELECT * FROM sales WHERE shop=? AND date>=? "
 sql+="ORDER BY date DESC, id DESC"
 sales=q(sql,(shop_filter,one_month_ago))
 month_total=0
 for s in sales:
  month_total+=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
 from collections import OrderedDict
 by_date=OrderedDict()
 for s in sales:
  d=str(val(s,'date'))
  if d not in by_date:
   by_date[d]=[]
  by_date[d].append(s)
 page=header("RECORDS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card><h2>"+shop_filter+" Records</h2>"
 page+="<p style='text-align:center'>"
 page+="<b>TOTAL THIS MONTH: UGX "+str(month_total)+"</b></p>"
 page+="<p style='text-align:center'>"
 page+="<a href=/records?shop=Shop%201>Shop 1 Records</a> | "
 page+="<a href=/records?shop=Shop%202>Shop 2 Records</a></p>"
 if not by_date:
  page+="<p style='text-align:center'>No records this month</p>"
 for d,items in by_date.items():
  day_total=0
  for s in items:
   day_total+=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
  page+="<h3 style='background:#0f1663;color:white;padding:10px;border-radius:10px'>"
  page+=d+" - TOTAL THAT DAY: UGX "+str(day_total)+"</h3>"
  page+="<div class=wrap><table>"
  page+="<tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th></tr>"
  for s in items:
   amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
   page+="<tr><td>"+str(val(s,'time'))+"</td>"
   page+="<td>"+str(val(s,'item'))+"</td>"
   page+="<td>"+str(val(s,'qty'))+"</td>"
   page+="<td>UGX "+str(amt)+"</td></tr>"
  page+="</table></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/admin>Back</a> | <a href=/orders>Orders</a> | <a href=/credits>Credits</a></p></div>"
 return page+OFF+NOTIF+INSTALL_JS
def order_form(customer):
 p="<form method=POST action=/orders>"
 p+="<input type=hidden name=customer value='"+customer+"'>"
 p+="<div id='types'>"
 p+="<div class='type-row' style='border:1px solid #ddd;padding:10px;border-radius:12px;margin:8px 0'>"
 p+="<b>Type 1</b>"
 p+="<input name=item placeholder='Type name' required>"
 p+="<input name=qty type=number placeholder='How many pieces' required>"
 p+="<input name=price type=number placeholder='Price per piece' required>"
 p+="</div></div>"
 p+="<button type=button onclick='addType()' style='background:#FFD700;color:#000'>+ Add Another Type</button>"
 p+="<input name=paid type=number placeholder='Paid now on total (0 if not paid)' value='0'>"
 p+="<button>+ Save Order</button></form>"
 p+="<script>let tc=1;"
 p+="function addType(){tc++;let d=document.createElement('div');"
 p+="d.className='type-row';"
 p+="d.style='border:1px solid #ddd;padding:10px;border-radius:12px;margin:8px 0';"
 p+="d.innerHTML='<b>Type '+tc+'</b>'"
 p+="+'<input name=item placeholder=\"Type name\">'"
 p+="+'<input name=qty type=number placeholder=\"How many pieces\">'"
 p+="+'<input name=price type=number placeholder=\"Price per piece\">';"
 p+="document.getElementById('types').appendChild(d);}"
 p+="</script>"
 return p
@app.route("/orders",methods=["GET","POST"])
def orders():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 if request.method=="POST":
  customer=request.form.get("customer","").strip()
  new_c=request.form.get("new_customer","").strip()
  if new_c:
   customer=new_c
  if not customer:
   return redirect("/orders")
  save_customer(customer)
  items=request.form.getlist("item")
  if not items or not items[0].strip():
   return redirect("/customer/"+customer)
  qtys=request.form.getlist("qty")
  prices=request.form.getlist("price")
  paid_left=clean_num(request.form.get("paid","0"),0)
  gid="ord-"+str(int(time.time()*1000))
  now=kampala_now()
  for i in range(len(items)):
   item=items[i].strip()
   if not item:
    continue
   qty=clean_num(qtys[i] if i<len(qtys) else "1",1)
   price=clean_num(prices[i] if i<len(prices) else "0",0)
   if qty<=0 or price<=0:
    continue
   total=qty*price
   paid=min(paid_left,total)
   paid_left-=paid
   balance=total-paid
   status="PAID" if balance<=0 else ("PARTIAL" if paid>0 else "NOT PAID")
   sql="INSERT INTO orders "
   sql+="(customer,item,qty,price,total,paid,balance,status,shop,date,time,group_id) "
   sql+="VALUES (?,?,?,?,?,?,?,?,?,?,?,?)"
   vals=(customer,item,qty,price,total,paid,balance,status,"ADMIN")
   vals+=(now.strftime("%Y-%m-%d"),now.strftime("%H:%M"),gid)
   q(sql,vals)
  return redirect("/customer/"+customer)
 cust_rows=q("SELECT * FROM customers ORDER BY name")
 names=[]
 for r in cust_rows:
  names.append(str(val(r,'name')))
 ao=q("SELECT * FROM orders ORDER BY id DESC")
 for o in ao:
  n=str(val(o,'customer'))
  if n and n not in names:
   names.append(n)
   save_customer(n)
 to=sum(int(val(o,'total') or 0) for o in ao)
 tp=sum(int(val(o,'paid') or 0) for o in ao)
 tb=sum(int(val(o,'balance') or 0) for o in ao)
 rows=""
 for n in sorted(names):
  co=[o for o in ao if str(val(o,'customer'))==n]
  bal=sum(int(val(o,'balance') or 0) for o in co)
  rows+="<tr><td><a href=/customer/"+n+">"+n+"</a></td>"
  rows+="<td><b>UGX "+str(bal)+"</b></td>"
  rows+="<td><a href=/customer/"+n+">Open</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=3>No customers yet</td></tr>"
 page=header("ORDERS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card><h2>ORDERS - ADMIN ONLY</h2>"
 page+="<p style='text-align:center'>"
 page+="<b>Made: UGX "+str(to)+"</b><br>"
 page+="<b>Paid: UGX "+str(tp)+"</b><br>"
 page+="<b style='color:#d32f2f'>Balance: UGX "+str(tb)+"</b></p>"
 page+="<a href=/credits style='"+GOLD_BTN+"'>Open Credits</a>"
 page+="<h3>Add New Customer</h3>"
 page+="<form method=POST action=/orders>"
 page+="<input name=new_customer placeholder='New customer name' required>"
 page+="<button>+ Add Customer</button></form>"
 page+="<h3>Saved Customers - Tap To Open</h3>"
 page+="<div class=wrap><table>"
 page+="<tr><th>Customer</th><th>Balance</th><th></th></tr>"
 page+=rows+"</table></div>"
 page+="<p style='text-align:center'><a href=/admin>Back</a></p></div>"
 return page+OFF+NOTIF+INSTALL_JS
@app.route("/customer/<name>")
def customer_view(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 save_customer(name)
 co=q("SELECT * FROM orders WHERE customer=? ORDER BY id ASC",(name,))
 total=sum(int(val(o,'total') or 0) for o in co)
 paid=sum(int(val(o,'paid') or 0) for o in co)
 balance=sum(int(val(o,'balance') or 0) for o in co)
 from collections import OrderedDict
 groups=OrderedDict()
 for o in co:
  gid=str(val(o,'group_id') or ("old-"+str(val(o,'id'))))
  if gid not in groups:
   groups[gid]=[]
  groups[gid].append(o)
 page=header(name)+topbar("ADMIN")+NET
 page+="<div class=card><h2>"+name+"</h2>"
 page+="<p style='text-align:center'>"
 page+="<b>Total: UGX "+str(total)+"</b><br>"
 page+="<b>Paid: UGX "+str(paid)+"</b><br>"
 page+="<b style='color:#d32f2f;font-size:20px'>"
 page+="TOTAL BALANCE: UGX "+str(balance)+"</b></p>"
 page+="<h3>Add Payment</h3>"
 page+="<form method=POST action=/customer-pay/"+name+">"
 page+="<input name=amount type=number placeholder='How much did she pay?' required>"
 page+="<button style='background:#1ABC9C'>+ Add Payment - Subtract Oldest First</button></form>"
 ct="HEAVEN CLASS FASHIONS - "+name+"\n"
 num=0
 for gid,items in groups.items():
  num+=1
  gt=sum(int(val(o,'total') or 0) for o in items)
  gp=sum(int(val(o,'paid') or 0) for o in items)
  gb=sum(int(val(o,'balance') or 0) for o in items)
  st="PAID" if gb<=0 else ("PARTIAL" if gp>0 else "NOT PAID")
  d=str(val(items[0],'date'))
  page+="<div style='border:2px solid #0f1663;border-radius:14px;padding:12px;margin:12px 0'>"
  page+="<b>ORDER "+str(num)+" - "+d+" - "+st+"</b> "
  page+="<a class=del href=/order-group-delete/"+gid+"?customer="+name+">Delete</a>"
  page+="<div class=wrap><table>"
  page+="<tr><th>Type</th><th>Pieces</th><th>Price</th><th>Total</th></tr>"
  ct+="\nORDER "+str(num)+" - "+d+"\n"
  for o in items:
   page+="<tr><td>"+str(val(o,'item'))+"</td>"
   page+="<td>"+str(val(o,'qty'))+"</td>"
   page+="<td>"+str(val(o,'price'))+"</td>"
   page+="<td>UGX "+str(val(o,'total'))+"</td></tr>"
   ct+=str(val(o,'item'))+" - "+str(val(o,'qty'))
   ct+=" x "+str(val(o,'price'))+" = "+str(val(o,'total'))+"\n"
  page+="</table></div>"
  page+="<p><b>Order Total: UGX "+str(gt)+"</b><br>"
  page+="Paid: UGX "+str(gp)+"<br>"
  page+="<b style='color:#d32f2f'>Order Balance: UGX "+str(gb)+"</b></p></div>"
  ct+="Order Total: "+str(gt)+" | Paid: "+str(gp)+" | Balance: "+str(gb)+"\n"
 if not groups:
  page+="<p style='text-align:center'>No orders yet</p>"
 ct+="\nTOTAL BALANCE: "+str(balance)+"\n---\nThank you, Heaven Class Fashions"
 page+="<h3>Copy To WhatsApp</h3>"
 page+="<textarea id='hcf-copy' style='width:100%;height:160px;padding:12px'>"
 page+=ct+"</textarea>"
 page+="<button onclick=\"let t=document.getElementById('hcf-copy');"
 page+="t.select();document.execCommand('copy');alert('Copied')\" "
 page+="style='background:#1ABC9C'>Copy All</button>"
 page+="<h3>Add New Order For "+name+"</h3>"
 page+=order_form(name)
 page+="<p style='text-align:center'><a href=/orders>Back To Customers</a> | <a href=/credits>Credits</a></p></div>"
 return page+OFF+NOTIF+INSTALL_JS
@app.route("/customer-pay/<name>",methods=["POST"])
def customer_pay(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 amount=clean_num(request.form.get("amount","0"),0)
 rows=q("SELECT * FROM orders WHERE customer=? AND balance>0 ORDER BY id ASC",(name,))
 left=amount
 for o in rows:
  if left<=0:
   break
  bal=int(val(o,'balance') or 0)
  pay=min(left,bal)
  left-=pay
  np=int(val(o,'paid') or 0)+pay
  nb=bal-pay
  st="PAID" if nb<=0 else "PARTIAL"
  q("UPDATE orders SET paid=?,balance=?,status=? WHERE id=?",(np,nb,st,val(o,'id')))
 return redirect("/customer/"+name)
@app.route("/order-group-delete/<gid>")
def order_group_delete(gid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 name=request.args.get("customer","")
 if gid.startswith("old-"):
  q("DELETE FROM orders WHERE id=?",(gid[4:],))
 else:
  q("DELETE FROM orders WHERE group_id=?",(gid,))
 if name:
  return redirect("/customer/"+name)
 return redirect("/orders")
@app.route("/credits",methods=["GET","POST"])
def credits():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 if request.method=="POST":
  customer=request.form.get("customer","").strip()
  amount=clean_num(request.form.get("amount","0"),0)
  note=request.form.get("note","").strip()
  if customer and amount>0:
   save_customer(customer)
   now=kampala_now()
   sql="INSERT INTO credits (customer,amount,note,date,time) "
   sql+="VALUES (?,?,?,?,?)"
   vals=(customer,amount,note)
   vals+=(now.strftime("%Y-%m-%d"),now.strftime("%H:%M"))
   q(sql,vals)
  return redirect("/credits")
 cr=q("SELECT * FROM credits ORDER BY id DESC")
 total=sum(int(val(c,'amount') or 0) for c in cr)
 cust_rows=q("SELECT * FROM customers ORDER BY name")
 page=header("CREDITS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card><h2>CREDITS - ADMIN ONLY</h2>"
 page+="<p style='text-align:center'>"
 page+="<b style='color:#d32f2f;font-size:20px'>"
 page+="TOTAL CREDITS: UGX "+str(total)+"</b></p>"
 page+="<a href=/orders style='"+GOLD_BTN+"'>Open Orders</a>"
 page+="<h3>Add Credit</h3>"
 page+="<form method=POST>"
 page+="<input name=customer list='custlist' placeholder='Customer name' required>"
 page+="<datalist id='custlist'>"
 for r in cust_rows:
  page+="<option value='"+str(val(r,'name'))+"'>"
 page+="</datalist>"
 page+="<input name=amount type=number placeholder='Credit amount UGX' required>"
 page+="<input name=note placeholder='Reason / Note'>"
 page+="<button>+ Add Credit</button></form>"
 page+="<h3>All Credits</h3>"
 if not cr:
  page+="<p style='text-align:center'>No credits yet</p>"
 for c in cr:
  page+="<div style='border:2px solid #1ABC9C;border-radius:14px;padding:12px;margin:12px 0'>"
  page+="<b>"+str(val(c,'customer'))+"</b> "
  page+="<a class=del href=/credit-delete/"+str(val(c,'id'))+">Delete</a><br>"
  page+="<small>"+str(val(c,'date'))+" "+str(val(c,'time'))+"</small><br>"
  page+="<b style='font-size:18px'>UGX "+str(val(c,'amount'))+"</b><br>"
  page+=str(val(c,'note'))+"<br>"
  page+="<form method=POST action=/credit-reduce/"+str(val(c,'id'))+">"
  page+="<input name=amount type=number placeholder='Amount taken / cleared'>"
  page+="<button style='background:#1ABC9C'>Subtract From Credit</button></form>"
  page+="</div>"
 page+="<p style='text-align:center'><a href=/admin>Back</a></p></div>"
 return page+OFF+NOTIF+INSTALL_JS
@app.route("/credit-delete/<int:cid>")
def credit_delete(cid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM credits WHERE id=?",(cid,))
 return redirect("/credits")
@app.route("/credit-reduce/<int:cid>",methods=["POST"])
def credit_reduce(cid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 amount=clean_num(request.form.get("amount","0"),0)
 rows=q("SELECT * FROM credits WHERE id=?",(cid,))
 if rows and amount>0:
  left=int(val(rows[0],'amount') or 0)-amount
  if left<=0:
   q("DELETE FROM credits WHERE id=?",(cid,))
  else:
   q("UPDATE credits SET amount=? WHERE id=?",(left,cid))
 return redirect("/credits")
@app.route("/order-delete/<int:oid>")
def order_delete(oid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM orders WHERE id=?",(oid,))
 return redirect("/orders")
@app.route("/messages",methods=["GET","POST"])
def messages():
 if "shop" not in session:
  return redirect("/")
 me=session.get("shop")
 if request.method=="POST":
  msg=request.form.get("message","").strip()
  now=kampala_now()
  d=now.strftime("%Y-%m-%d")
  tm=now.strftime("%H:%M")
  recv=request.form.get("receiver","ALL") if me=="ADMIN" else "ADMIN"
  sql="INSERT INTO messages (sender,receiver,message,date,time) "
  sql+="VALUES (?,?,?,?,?)"
  if msg!="":
   q(sql,(me,recv,msg,d,tm))
  aud=request.form.get("audio_data","")
  if aud!="":
   q(sql,(me,recv,"VOICE:"+aud,d,tm))
  return redirect("/messages")
 if me=="ADMIN":
  all_msgs=q("SELECT * FROM messages ORDER BY id DESC")
 else:
  sql="SELECT * FROM messages WHERE sender=? "
  sql+="OR receiver=? OR receiver='ALL' ORDER BY id DESC"
  all_msgs=q(sql,(me,me))
 for m in all_msgs:
  sql="SELECT * FROM reads WHERE msg_id=? AND reader=?"
  exists=q(sql,(val(m,'id'),me))
  if not exists:
   q("INSERT INTO reads (msg_id,reader) VALUES (?,?)",(val(m,'id'),me))
 html=""
 def show_msg(m):
  txt=str(val(m,'message'))
  h="<div class='msg' style='background:#f7f7f7;"
  h+="padding:12px;border-radius:12px;margin:10px 0'>"
  h+="<b>"+str(val(m,'sender'))+"</b><br>"
  h+="<small>"+str(val(m,'date'))+" "
  h+=str(val(m,'time'))+"</small><br>"
  if txt.startswith("VOICE:"):
   h+="<audio controls src='"+txt[6:]+"'"
   h+=" style='width:100%'></audio></div>"
  else:
   h+=txt+"</div>"
  return h
 if all_msgs:
  html+=show_msg(all_msgs[0])
  for m in all_msgs[1:]:
   one=show_msg(m)
   one=one.replace("class='msg'","class='msg hcf-msg-item' style='display:none'")
   html+=one
  if len(all_msgs)>1:
   html+="<button onclick=\""
   html+="document.querySelectorAll('.hcf-msg-item')"
   html+=".forEach(e=>e.style.display='block');"
   html+="this.style.display='none'\" "
   html+="style='background:#fff3cd;color:#000'>Show More</button>"
 if html=="":
  html="<p>No messages yet</p>"
 page=header("MESSAGES")+topbar(me)+NET
 page+="<div class=card><h2>Messages</h2>"
 page+="<form id=hcf-msg-form method=POST "
 page+="style='display:flex;align-items:center;gap:8px;"
 page+="background:white;padding:8px;border-radius:30px'>"
 page+="<button type=button id=micBtn "
 page+="style='width:44px;background:white;color:#0f1663;"
 page+="font-size:18px;border:1px solid #ddd'>MIC</button>"
 page+="<input type=hidden id=audio_data name=audio_data value=''>"
 if me=="ADMIN":
  page+="<select name=receiver style='width:90px'>"
  page+="<option value='ALL'>ALL</option>"
  page+="<option value='Shop 1'>Shop 1</option>"
  page+="<option value='Shop 2'>Shop 2</option></select>"
 page+="<input name=message placeholder='Message' "
 page+="style='flex:1;border:none;outline:none;"
 page+="background:#f0f0f0;padding:12px;border-radius:20px'>"
 page+="<button style='width:48px;background:#0f1663;"
 page+="border-radius:50%;font-size:16px'>SEND</button></form>"
 page+="<div id='hcf-prev' style='display:none;text-align:center'>"
 page+="<p>Voice ready - press SEND</p></div>"
 page+="<script>"
 page+="let rec=null;let chunks=[];let isRec=false;"
 page+="document.getElementById('micBtn')"
 page+=".addEventListener('click',async function(){"
 page+="if(!isRec){try{"
 page+="let stream=await navigator.mediaDevices.getUserMedia({audio:true});"
 page+="rec=new MediaRecorder(stream);chunks=[];"
 page+="rec.ondataavailable=e=>chunks.push(e.data);"
 page+="rec.onstop=async()=>{"
 page+="let blob=new Blob(chunks,{type:'audio/webm'});"
 page+="let r=new FileReader();"
 page+="r.onload=()=>{"
 page+="document.getElementById('audio_data').value=r.result;"
 page+="document.getElementById('hcf-prev').style.display='block';};"
 page+="r.readAsDataURL(blob);};"
 page+="rec.start();isRec=true;this.innerText='STOP';"
 page+="}catch(e){alert('Allow mic');}}"
 page+="else{rec.stop();isRec=false;this.innerText='MIC';}});"
 page+="</script><hr>"+html
 back="/admin" if me=="ADMIN" else "/shop"
 page+="<p><a href="+back+">Back</a> | "
 page+="<a href=/logout>Logout</a></p></div>"
 page+="<script>setTimeout(function(){location.reload()},300000)</script>"
 return page+OFF+NOTIF+INSTALL_JS
with app.app_context():
 init_db()
if __name__=="__main__":
 port=int(os.environ.get("PORT",5000))
 app.run(host="0.0.0.0",port=port)
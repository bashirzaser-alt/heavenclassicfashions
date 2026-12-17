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
 s+="body{background:#0f1663;font-family:Arial;margin:0;padding:0;overflow-x:hidden}"
 s+=".card{background:white;padding:14px;color:#222;overflow:hidden}"
 s+="h2,h3{text-align:center;color:#0f1663}"
 s+="input,select{width:100%;padding:14px;margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}"
 s+="button{width:100%;padding:15px;background:#0f1663;color:white;border:none;border-radius:13px;font-size:17px;font-weight:bold}"
 s+="table{width:100%;border-collapse:collapse;font-size:12px}"
 s+="th,td{padding:5px 4px;border-bottom:1px solid #eee;text-align:left;word-break:break-word;white-space:normal}"
 s+="a{color:#0f1663;font-weight:bold;text-decoration:none}"
 s+=".del{color:#d32f2f;background:#ffebeb;border:1px solid #ffcaca;padding:7px 14px;border-radius:9px;display:inline-block;font-size:14px;font-weight:bold}"
 s+=".wrap{overflow-x:auto;width:100%}"
 s+="*{box-sizing:border-box}</style></head><body>"+LOGO
 return s
OFF="<script>"
OFF+="function hcfGet(){try{return JSON.parse(localStorage.getItem('hcf_pending')||'[]')}catch(e){return []}}"
OFF+="function hcfSet(a){localStorage.setItem('hcf_pending',JSON.stringify(a))}"
OFF+="function hcfBar(){let el=document.getElementById('hcf-net');if(!el)return;let p=hcfGet();if(!navigator.onLine){el.innerHTML='OFFLINE Saved ('+p.length+')';el.style.background='#f8d7da'}else if(p.length>0){el.innerHTML='Syncing '+p.length;el.style.background='#fff3cd'}else{el.innerHTML='ONLINE';el.style.background='#d4edda'}}"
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
INSTALL_BTN="<button id='hcf-install-btn' onclick='hcfInstallApp()' style='display:none;background:#FFD700;color:#000;margin:10px 0'>Install HCF App</button>"
NET="<div id='hcf-net' style='text-align:center;padding:10px;font-weight:bold;background:#d4edda'>ONLINE</div>"
def topbar(me):
 if me=="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN'")
 else:
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL')",(me,))
 mc=len(msgs)
 badge=""
 if mc>0:
  num=str(mc)
  if mc>9:
   num="9+"
  badge="<span style='position:absolute;top:-8px;right:-10px;background:#ff0000;color:white;font-size:12px;font-weight:bold;padding:3px 7px;border-radius:50%'>"+num+"</span>"
 home="<span style='font-size:26px;color:white'>H</span>"
 mess="<span style='position:relative;display:inline-block;width:34px;height:34px;background:black;border-radius:50%;text-align:center;line-height:34px;color:white;font-size:20px;font-weight:bold'>M</span>"
 s1="<span style='font-size:18px;color:white;font-weight:bold'>S1</span>"
 s2="<span style='font-size:18px;color:white;font-weight:bold'>S2</span>"
 t="<div style='background:#0f1663;display:flex;justify-content:space-around;align-items:center;padding:14px 5px;position:sticky;top:0;z-index:99'>"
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
 p+="</div>"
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
  qty=int(request.form.get("qty
@app.route("/messages",methods=["GET","POST"])
def messages():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"]
 if request.method=="POST":
  msg=request.form.get("message","").strip()
  now=kampala_now()
  d=now.strftime("%Y-%m-%d")
  tm=now.strftime("%H:%M")
  if me=="ADMIN":
   recv=request.form.get("receiver","ALL")
  else:
   recv="ADMIN"
  if msg!="":
   q("INSERT INTO messages (sender,receiver,message,date,time) VALUES (?,?,?,?,?)",(me,recv,msg,d,tm))
  aud=request.form.get("audio_data","")
  if aud!="":
   q("INSERT INTO messages (sender,receiver,message,date,time) VALUES (?,?,?,?,?)",(me,recv,"VOICE:"+aud,d,tm))
  return redirect("/messages")
 if me=="ADMIN":
  all_msgs=q("SELECT * FROM messages ORDER BY id DESC")
 else:
  all_msgs=q("SELECT * FROM messages WHERE sender=? OR receiver=? OR receiver='ALL' ORDER BY id DESC",(me,me))
 html=""
 def show_msg(m):
  s0=str(m["sender"])
  d0=str(m["date"])
  t0=str(m["time"])
  txt=str(m["message"])
  h="<div class='msg' style='background:#f7f7f7;padding:12px;border-radius:12px;margin:10px 0'><b>"+s0+"</b>"
  h+="<br><small>"+d0+" "+t0+"</small><br>"
  if txt.startswith("VOICE:"):
   h+="<audio controls src='"+txt[6:]+"' style='width:100%'></audio></div>"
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
   html+="<button onclick=\"document.querySelectorAll('.hcf-msg-item').forEach(e=>e.style.display='block');this.style.display='none'\""
   html+=" style='background:#fff3cd;color:#000'>Show More</button>"
 if html=="":
  html="<p>No messages yet</p>"
 page=header("MESSAGES")+topbar(me)+NET+bell_box(me)
 page+="<div class=card><h2>Messages</h2>"
 page+="<form id=hcf-msg-form method=POST style='display:flex;align-items:center;gap:8px;background:white;padding:8px;border-radius:30px'>"
 page+="<button type=button id=micBtn style='width:44px;background:white;color:#0f1663;font-size:18px;border:1px solid #ddd'>MIC</button>"
 page+="<input type=hidden id=audio_data name=audio_data value=''>"
 if me=="ADMIN":
  page+="<select name=receiver style='width:90px'><option value='ALL'>ALL</option><option value='Shop 1'>Shop 1</option><option value='Shop 2'>Shop 2</option></select>"
 page+="<input name=message placeholder='Message' style='flex:1;border:none;outline:none;background:#f0f0f0;padding:12px;border-radius:20px'>"
 page+="<button style='width:48px;background:#0f1663;border-radius:50%;font-size:16px'>SEND</button>"
 page+="</form>"
 page+="<div id='hcf-prev' style='display:none;text-align:center'>"
 page+="<p id='hcf-prev-txt'>Voice ready - press SEND</p></div>"
 page+="<script>"
 page+="let rec=null;let chunks=[];let isRec=false;"
 page+="document.getElementById('micBtn').addEventListener('click',async function(){"
 page+="if(!isRec){try{let stream=await navigator
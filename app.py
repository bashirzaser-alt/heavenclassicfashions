import os,time,urllib.parse,smtplib
from datetime import datetime,timedelta,timezone
from email.mime.text import MIMEText
from flask import Flask,request,session,redirect,jsonify,Response
import psycopg2
from psycopg2.extras import RealDictCursor
app=Flask(__name__)
app.secret_key="heaven-classic-secret-2026"
PINS={"1234":"Shop 1","5678":"Shop 2","9999":"ADMIN"}
def kampala_now():
 return datetime.now(timezone.utc)+timedelta(hours=3)
def get_conn():
 url=os.environ.get("DATABASE_URL","")
 if url.startswith("postgres://"):
  url=url.replace("postgres://","postgresql://",1)
 return psycopg2.connect(url)
def q(sql,params=()):
 conn=get_conn()
 cur=conn.cursor(cursor_factory=RealDictCursor)
 cur.execute(sql,params)
 rows=[]
 if cur.description:
  rows=cur.fetchall()
 conn.commit();cur.close();conn.close()
 return rows
def val(row,key):
 try:
  return row[key]
 except:
  return None
def clean_num(v,default=0):
 try:
  return int(str(v).replace(",","").strip() or default)
 except:
  return default
def init_db():
 q("""CREATE TABLE IF NOT EXISTS sales(id SERIAL PRIMARY KEY,shop TEXT,item TEXT,qty INT,price INT,date TEXT,time TEXT,client_id TEXT UNIQUE)""")
 q("""CREATE TABLE IF NOT EXISTS messages(id SERIAL PRIMARY KEY,sender TEXT,receiver TEXT,message TEXT,date TEXT,time TEXT)""")
 q("""CREATE TABLE IF NOT EXISTS reads(id SERIAL PRIMARY KEY,msg_id INT,reader TEXT)""")
 q("""CREATE TABLE IF NOT EXISTS orders(id SERIAL PRIMARY KEY,customer TEXT,item TEXT,qty INT,price INT,total INT,paid INT,balance INT,status TEXT,shop TEXT,date TEXT,time TEXT,group_id TEXT)""")
 q("ALTER TABLE orders ADD COLUMN IF NOT EXISTS group_id TEXT")
 q("""CREATE TABLE IF NOT EXISTS credits(id SERIAL PRIMARY KEY,customer TEXT,amount INT,note TEXT,date TEXT,time TEXT)""")
 q("""CREATE TABLE IF NOT EXISTS customers(id SERIAL PRIMARY KEY,name TEXT UNIQUE)""")
 q("""CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)""")
def save_customer(name):
 name=str(name).strip()
 if name:
  q("INSERT INTO customers(name) VALUES(%s) ON CONFLICT(name) DO NOTHING",(name,))
BIG_LOGO="""<div style='text-align:center;padding:16px 10px 8px'>
<div style='width:104px;height:104px;margin:auto;border-radius:50%;
background:radial-gradient(circle at 30% 25%,#FFF3A0,#FFD700 42%,#B8860B 78%,#7a5600);
display:flex;align-items:center;justify-content:center;font-size:32px;
font-weight:900;letter-spacing:1px;color:#07113d;
box-shadow:0 0 0 4px rgba(255,215,0,.35),0 0 35px rgba(255,215,0,.75),0 18px 35px rgba(0,0,0,.35);
border:2px solid #fff'>HCFI</div>
<div style='font-size:25px;font-weight:900;letter-spacing:1px;color:#07113d;margin-top:12px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:4px;color:#B8860B;font-weight:800;font-size:13px'>FASHIONS INTERNATIONAL</div>
<div style='width:120px;height:3px;margin:10px auto;background:linear-gradient(90deg,transparent,#FFD700,transparent);border-radius:99px'></div>
</div>"""
SMALL_LOGO="""<div style='text-align:center;padding:8px'>
<div style='width:64px;height:64px;margin:auto;border-radius:50%;
background:radial-gradient(circle at 30% 25%,#FFF3A0,#FFD700 45%,#B8860B);
display:flex;align-items:center;justify-content:center;font-size:20px;
font-weight:900;color:#07113d;box-shadow:0 0 25px rgba(255,215,0,.8);border:2px solid #fff'>HCFI</div>
<div style='font-weight:900;color:#07113d;margin-top:6px;letter-spacing:1px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:3px;color:#B8860B;font-weight:800;font-size:10px'>FASHIONS INTERNATIONAL</div></div>"""
GOLD_BTN=("display:block;text-align:center;background:linear-gradient(135deg,#FFE873,#FFD700,#E6A817);"
"color:#07113d;font-weight:900;padding:15px;border-radius:16px;text-decoration:none;"
"margin:12px 0;box-shadow:0 5px 0 #9a6b00,0 12px 25px rgba(255,190,0,.35)")
SMALL_BTN=("display:block;margin:8px auto;background:rgba(255,243,205,.9);color:#07113d;"
"font-weight:800;padding:7px 18px;border:1px solid #FFD700;border-radius:99px;font-size:13px;width:auto")
def nav_bar():
 s=("flex:1;text-align:center;padding:11px 0;font-weight:900;color:#07113d;"
 "text-decoration:none;border-radius:99px;background:linear-gradient(135deg,#FFE873,#FFD700);"
 "box-shadow:0 4px 0 #9a6b00,0 8px 20px rgba(255,190,0,.35)")
 h="<div style='display:flex;gap:8px;max-width:760px;margin:12px auto;padding:8px;"
 h+="background:rgba(255,255,255,.18);backdrop-filter:blur(16px);"
 h+="-webkit-backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,.45);border-radius:99px'>"
 h+="<a href=/admin style='"+s+"'>H</a>"
 h+="<a href='/records?shop=Shop%201' style='"+s+"'>S1</a>"
 h+="<a href='/records?shop=Shop%202' style='"+s+"'>S2</a>"
 h+="<a href=/messages style='"+s+"'>M</a></div>"
 return h
def header(title):
 return f"""<!DOCTYPE html><html><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width,initial-scale=1'>
<title>{title} - Heaven Classic Fashions International</title>
<link rel='manifest' href='/manifest.json'>
<link rel='icon' href='/icon.svg'>
<link rel='apple-touch-icon' href='/icon.svg'>
<meta name='theme-color' content='#07113d'>
<meta name='mobile-web-app-capable' content='yes'>
<meta name='apple-mobile-web-app-capable' content='yes'>
<meta name='apple-mobile-web-app-status-bar-style' content='black-translucent'>
<style>
*{{box-sizing:border-box}}
body{{font-family:Arial,sans-serif;margin:0;padding:14px;color:#101633;min-height:100vh;
background:
linear-gradient(160deg,rgba(3,7,31,.82) 0%,rgba(7,17,61,.72) 42%,rgba(42,10,74,.78) 100%),
url('https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=1600&q=80&auto=format&fit=crop');
background-size:cover;background-position:center;background-attachment:fixed}}
body:before{{content:'';position:fixed;inset:0;pointer-events:none;
background:
radial-gradient(circle at 12% 8%,rgba(255,215,0,.5),transparent 30%),
radial-gradient(circle at 90% 15%,rgba(0,229,255,.38),transparent 32%),
radial-gradient(circle at 50% 100%,rgba(255,215,0,.28),transparent 42%)}}
.card{{position:relative;background:rgba(255,255,255,.82);
backdrop-filter:blur(22px) saturate(160%);
-webkit-backdrop-filter:blur(22px) saturate(160%);
max-width:760px;margin:auto;padding:20px;border-radius:28px;
border:1px solid rgba(255,255,255,.75);
box-shadow:0 28px 65px rgba(0,0,0,.5),inset 0 1px 0 rgba(255,255,255,.95),
inset 0 -18px 35px rgba(255,215,0,.12)}}
h2,h3{{text-align:center;color:#07113d;letter-spacing:.4px}}
input,select,textarea{{width:100%;padding:13px;margin:7px 0;
border:1px solid rgba(255,255,255,.8);border-radius:14px;font-size:16px;
background:rgba(255,255,255,.78);backdrop-filter:blur(10px);outline:none}}
input:focus,textarea:focus{{border-color:#FFD700;box-shadow:0 0 0 3px rgba(255,215,0,.4)}}
button{{width:100%;padding:14px;margin:8px 0;border:none;border-radius:16px;
background:linear-gradient(135deg,#16247c,#07113d);color:white;font-weight:900;
font-size:16px;cursor:pointer;box-shadow:0 10px 22px rgba(7,17,61,.35)}}
button:active,a:active{{transform:translateY(3px)}}
table{{width:100%;border-collapse:collapse}}
th,td{{padding:9px;border-bottom:1px solid rgba(7,17,61,.1);text-align:left}}
th{{background:linear-gradient(135deg,#16247c,#07113d);color:#FFD700}}
.wrap{{overflow-x:auto;border-radius:14px;background:rgba(255,255,255,.55);
backdrop-filter:blur(10px)}}
.del{{color:#d32f2f;font-weight:bold;text-decoration:none}}
.topbar{{position:relative;max-width:760px;margin:0 auto 10px;color:white;
padding:13px 16px;border-radius:18px;display:flex;justify-content:space-between;
align-items:center;font-size:12px;font-weight:800;letter-spacing:.5px;
background:rgba(255,255,255,.16);backdrop-filter:blur(18px);
-webkit-backdrop-filter:blur(18px);
border:1px solid rgba(255,255,255,.45);
box-shadow:0 14px 35px rgba(0,0,0,.3)}}
.topbar b{{color:#FFD700}}
</style></head><body>"""
def topbar(me):
 return ("<div class=topbar><span><b>HCFI</b> HEAVEN CLASSIC FASHIONS INTERNATIONAL</span>"
 "<span>"+str(me)+"</span></div>")
NET="""<div id='net' style='position:relative;text-align:center;font-weight:900;margin:8px;text-shadow:0 2px 8px #000'></div>
<script>function net(){let e=document.getElementById('net');
e.innerText=navigator.onLine?'● Online':'● OFFLINE - sales will save on phone';
e.style.color=navigator.onLine?'#5CFF9D':'#FF6B6B'}
window.addEventListener('online',net);window.addEventListener('offline',net);net();</script>"""
OFF="""<script>
function hcfGet(){try{return JSON.parse(localStorage.getItem('hcf_pending')||'[]')}catch(e){return[]}}
function hcfSet(p){localStorage.setItem('hcf_pending',JSON.stringify(p))}
async function hcfSync(){let p=hcfGet();if(!p.length||!navigator.onLine)return;
try{let r=await fetch('/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(p)});
if(r.ok){hcfSet([]);location.reload()}}catch(e){}}
window.addEventListener('online',hcfSync);setTimeout(hcfSync,1500);
</script></body></html>"""
NOTIF="""<script>if('Notification' in window&&Notification.permission==='default'){
setTimeout(()=>Notification.requestPermission(),2000)}</script>"""
INSTALL_JS="""<script>
if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}
let deferredPrompt=null;
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();deferredPrompt=e});
function hcfCloseInstall(){
 localStorage.setItem('hcf_install_seen','1');
 let p=document.getElementById('hcf-install-pop');
 if(p)p.remove()}
async function hcfDownloadApp(){
 hcfCloseInstall();
 if(deferredPrompt){deferredPrompt.prompt();await deferredPrompt.userChoice;return}
 let ua=navigator.userAgent.toLowerCase();
 if(/iphone|ipad|ipod/.test(ua)){alert('iPhone: tap Share icon below, scroll, tap Add to Home Screen, then Add')}
 else if(/android/.test(ua)){alert('Android: tap Chrome menu top right, tap Install app / Add to Home screen')}
 else{alert('Computer: tap Install icon in Chrome address bar, or menu then Install Heaven Classic')}}
window.addEventListener('load',function(){
 if(localStorage.getItem('hcf_install_seen'))return;
 if(window.matchMedia('(display-mode: standalone)').matches)return;
 if(navigator.standalone)return;
 setTimeout(function(){
  if(localStorage.getItem('hcf_install_seen'))return;
  let p=document.createElement('div');
  p.id='hcf-install-pop';
  p.style='position:fixed;left:14px;right:14px;bottom:16px;z-index:999;max-width:520px;margin:auto;'
   +'background:rgba(7,17,61,.88);backdrop-filter:blur(18px);color:white;'
   +'border:1px solid rgba(255,215,0,.75);border-radius:20px;padding:16px;'
   +'box-shadow:0 20px 45px rgba(0,0,0,.5)';
  p.innerHTML="<div style='display:flex;gap:12px;align-items:center'>"
   +"<img src='/icon.svg' style='width:52px;height:52px;border-radius:14px'>"
   +"<div style='flex:1'><b style='color:#FFD700'>Heaven Classic App</b><br>"
   +"<small>Download this app to your home screen?</small></div></div>"
   +"<div style='display:flex;gap:10px;margin-top:14px'>"
   +"<button onclick='hcfCloseInstall()' style='flex:1;background:rgba(255,255,255,.18);box-shadow:none;margin:0'>Not now</button>"
   +"<button onclick='hcfDownloadApp()' style='flex:1;background:linear-gradient(135deg,#FFE873,#FFD700);color:#07113d;box-shadow:none;margin:0'>Download</button>"
   +"</div>";
  document.body.appendChild(p);
 },1800)});
</script>"""
@app.route("/icon.svg")
def icon():
 svg="""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 512 512'>
<defs><radialGradient id='g' cx='35%' cy='30%'><stop offset='0%' stop-color='#FFF3A0'/>
<stop offset='45%' stop-color='#FFD700'/><stop offset='100%' stop-color='#B8860B'/></radialGradient>
<linearGradient id='b' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#07113d'/>
<stop offset='1' stop-color='#2a0a4a'/></linearGradient></defs>
<rect width='512' height='512' rx='110' fill='url(#b)'/>
<circle cx='256' cy='225' r='150' fill='url(#g)' stroke='white' stroke-width='10'/>
<text x='256' y='255' text-anchor='middle' font-family='Arial' font-size='82' font-weight='900' fill='#07113d'>HCFI</text>
<text x='256' y='435' text-anchor='middle' font-family='Arial' font-size='34' font-weight='900' fill='#FFD700'>HEAVEN CLASSIC</text></svg>"""
 return Response(svg,mimetype="image/svg+xml")
@app.route("/manifest.json")
def manifest():
 return jsonify({"name":"Heaven Classic Fashions International","short_name":"Heaven Classic",
 "start_url":"/","scope":"/","display":"standalone","background_color":"#07113d",
 "theme_color":"#07113d","icons":[
 {"src":"/icon.svg","sizes":"any","type":"image/svg+xml","purpose":"any maskable"}]})
@app.route("/sw.js")
def sw():
 code="""self.addEventListener('install',e=>{self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(clients.claim())});
self.addEventListener('fetch',e=>{e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))})"""
 return Response(code,mimetype="application/javascript")
@app.route("/sync",methods=["POST"])
def sync():
 data=request.get_json(silent=True) or []
 for s in data:
  try:
   q("""INSERT INTO sales(shop,item,qty,price,date,time,client_id)
   VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(client_id) DO NOTHING""",
   (s.get("shop"),s.get("item"),clean_num(s.get("qty"),1),clean_num(s.get("price"),0),
    s.get("date"),s.get("time"),s.get("client_id")))
  except:
   pass
 return jsonify({"ok":True})
@app.route("/",methods=["GET","POST"])
def login():
 if request.method=="POST":
  pin=request.form.get("pin","").strip()
  if pin in PINS:
   session["shop"]=PINS[pin]
   return redirect("/admin" if PINS[pin]=="ADMIN" else "/shop")
  return header("LOGIN")+"<div class=card>"+BIG_LOGO+"<p style='text-align:center;color:red'>Wrong PIN</p><form method=POST><input name=pin type=password inputmode=numeric placeholder='Enter PIN' required><button>Enter</button></form></div>"+INSTALL_JS+OFF
 if session.get("shop")=="ADMIN":
  return redirect("/admin")
 if session.get("shop"):
  return redirect("/shop")
 page=header("LOGIN")+NET+"<div class=card>"+BIG_LOGO
 page+="<form method=POST><input name=pin type=password inputmode=numeric placeholder='Enter PIN' required><button>Enter</button></form></div>"
 return page+INSTALL_JS+NOTIF+OFF
import os,time,urllib.parse,smtplib
from datetime import datetime,timedelta,timezone
from email.mime.text import MIMEText
from flask import Flask,request,session,redirect,jsonify,Response
import psycopg2
from psycopg2.extras import RealDictCursor
app=Flask(__name__)
app.secret_key="heaven-classic-secret-2026"
PINS={"1234":"Shop 1","5678":"Shop 2","9999":"ADMIN"}
def kampala_now():
 return datetime.now(timezone.utc)+timedelta(hours=3)
def get_conn():
 url=os.environ.get("DATABASE_URL","")
 if url.startswith("postgres://"):
  url=url.replace("postgres://","postgresql://",1)
 return psycopg2.connect(url)
def q(sql,params=()):
 conn=get_conn()
 cur=conn.cursor(cursor_factory=RealDictCursor)
 cur.execute(sql,params)
 rows=[]
 if cur.description:
  rows=cur.fetchall()
 conn.commit();cur.close();conn.close()
 return rows
def val(row,key):
 try:
  return row[key]
 except:
  return None
def clean_num(v,default=0):
 try:
  return int(str(v).replace(",","").strip() or default)
 except:
  return default
def init_db():
 q("""CREATE TABLE IF NOT EXISTS sales(id SERIAL PRIMARY KEY,shop TEXT,item TEXT,qty INT,price INT,date TEXT,time TEXT,client_id TEXT UNIQUE)""")
 q("""CREATE TABLE IF NOT EXISTS messages(id SERIAL PRIMARY KEY,sender TEXT,receiver TEXT,message TEXT,date TEXT,time TEXT)""")
 q("""CREATE TABLE IF NOT EXISTS reads(id SERIAL PRIMARY KEY,msg_id INT,reader TEXT)""")
 q("""CREATE TABLE IF NOT EXISTS orders(id SERIAL PRIMARY KEY,customer TEXT,item TEXT,qty INT,price INT,total INT,paid INT,balance INT,status TEXT,shop TEXT,date TEXT,time TEXT,group_id TEXT)""")
 q("ALTER TABLE orders ADD COLUMN IF NOT EXISTS group_id TEXT")
 q("""CREATE TABLE IF NOT EXISTS credits(id SERIAL PRIMARY KEY,customer TEXT,amount INT,note TEXT,date TEXT,time TEXT)""")
 q("""CREATE TABLE IF NOT EXISTS customers(id SERIAL PRIMARY KEY,name TEXT UNIQUE)""")
 q("""CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)""")
def save_customer(name):
 name=str(name).strip()
 if name:
  q("INSERT INTO customers(name) VALUES(%s) ON CONFLICT(name) DO NOTHING",(name,))
BIG_LOGO="""<div style='text-align:center;padding:16px 10px 8px'>
<div style='width:104px;height:104px;margin:auto;border-radius:50%;
background:radial-gradient(circle at 30% 25%,#FFF3A0,#FFD700 42%,#B8860B 78%,#7a5600);
display:flex;align-items:center;justify-content:center;font-size:32px;
font-weight:900;letter-spacing:1px;color:#07113d;
box-shadow:0 0 0 4px rgba(255,215,0,.35),0 0 35px rgba(255,215,0,.75),0 18px 35px rgba(0,0,0,.35);
border:2px solid #fff'>HCFI</div>
<div style='font-size:25px;font-weight:900;letter-spacing:1px;color:#07113d;margin-top:12px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:4px;color:#B8860B;font-weight:800;font-size:13px'>FASHIONS INTERNATIONAL</div>
<div style='width:120px;height:3px;margin:10px auto;background:linear-gradient(90deg,transparent,#FFD700,transparent);border-radius:99px'></div>
</div>"""
SMALL_LOGO="""<div style='text-align:center;padding:8px'>
<div style='width:64px;height:64px;margin:auto;border-radius:50%;
background:radial-gradient(circle at 30% 25%,#FFF3A0,#FFD700 45%,#B8860B);
display:flex;align-items:center;justify-content:center;font-size:20px;
font-weight:900;color:#07113d;box-shadow:0 0 25px rgba(255,215,0,.8);border:2px solid #fff'>HCFI</div>
<div style='font-weight:900;color:#07113d;margin-top:6px;letter-spacing:1px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:3px;color:#B8860B;font-weight:800;font-size:10px'>FASHIONS INTERNATIONAL</div></div>"""
GOLD_BTN=("display:block;text-align:center;background:linear-gradient(135deg,#FFE873,#FFD700,#E6A817);"
"color:#07113d;font-weight:900;padding:15px;border-radius:16px;text-decoration:none;"
"margin:12px 0;box-shadow:0 5px 0 #9a6b00,0 12px 25px rgba(255,190,0,.35)")
SMALL_BTN=("display:block;margin:8px auto;background:rgba(255,243,205,.9);color:#07113d;"
"font-weight:800;padding:7px 18px;border:1px solid #FFD700;border-radius:99px;font-size:13px;width:auto")
def nav_bar():
 s=("flex:1;text-align:center;padding:11px 0;font-weight:900;color:#07113d;"
 "text-decoration:none;border-radius:99px;background:linear-gradient(135deg,#FFE873,#FFD700);"
 "box-shadow:0 4px 0 #9a6b00,0 8px 20px rgba(255,190,0,.35)")
 h="<div style='display:flex;gap:8px;max-width:760px;margin:12px auto;padding:8px;"
 h+="background:rgba(255,255,255,.18);backdrop-filter:blur(16px);"
 h+="-webkit-backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,.45);border-radius:99px'>"
 h+="<a href=/admin style='"+s+"'>H</a>"
 h+="<a href='/records?shop=Shop%201' style='"+s+"'>S1</a>"
 h+="<a href='/records?shop=Shop%202' style='"+s+"'>S2</a>"
 h+="<a href=/messages style='"+s+"'>M</a></div>"
 return h
def header(title):
 return f"""<!DOCTYPE html><html><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width,initial-scale=1'>
<title>{title} - Heaven Classic Fashions International</title>
<link rel='manifest' href='/manifest.json'>
<link rel='icon' href='/icon.svg'>
<link rel='apple-touch-icon' href='/icon.svg'>
<meta name='theme-color' content='#07113d'>
<meta name='mobile-web-app-capable' content='yes'>
<meta name='apple-mobile-web-app-capable' content='yes'>
<meta name='apple-mobile-web-app-status-bar-style' content='black-translucent'>
<style>
*{{box-sizing:border-box}}
body{{font-family:Arial,sans-serif;margin:0;padding:14px;color:#101633;min-height:100vh;
background:
linear-gradient(160deg,rgba(3,7,31,.82) 0%,rgba(7,17,61,.72) 42%,rgba(42,10,74,.78) 100%),
url('https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=1600&q=80&auto=format&fit=crop');
background-size:cover;background-position:center;background-attachment:fixed}}
body:before{{content:'';position:fixed;inset:0;pointer-events:none;
background:
radial-gradient(circle at 12% 8%,rgba(255,215,0,.5),transparent 30%),
radial-gradient(circle at 90% 15%,rgba(0,229,255,.38),transparent 32%),
radial-gradient(circle at 50% 100%,rgba(255,215,0,.28),transparent 42%)}}
.card{{position:relative;background:rgba(255,255,255,.82);
backdrop-filter:blur(22px) saturate(160%);
-webkit-backdrop-filter:blur(22px) saturate(160%);
max-width:760px;margin:auto;padding:20px;border-radius:28px;
border:1px solid rgba(255,255,255,.75);
box-shadow:0 28px 65px rgba(0,0,0,.5),inset 0 1px 0 rgba(255,255,255,.95),
inset 0 -18px 35px rgba(255,215,0,.12)}}
h2,h3{{text-align:center;color:#07113d;letter-spacing:.4px}}
input,select,textarea{{width:100%;padding:13px;margin:7px 0;
border:1px solid rgba(255,255,255,.8);border-radius:14px;font-size:16px;
background:rgba(255,255,255,.78);backdrop-filter:blur(10px);outline:none}}
input:focus,textarea:focus{{border-color:#FFD700;box-shadow:0 0 0 3px rgba(255,215,0,.4)}}
button{{width:100%;padding:14px;margin:8px 0;border:none;border-radius:16px;
background:linear-gradient(135deg,#16247c,#07113d);color:white;font-weight:900;
font-size:16px;cursor:pointer;box-shadow:0 10px 22px rgba(7,17,61,.35)}}
button:active,a:active{{transform:translateY(3px)}}
table{{width:100%;border-collapse:collapse}}
th,td{{padding:9px;border-bottom:1px solid rgba(7,17,61,.1);text-align:left}}
th{{background:linear-gradient(135deg,#16247c,#07113d);color:#FFD700}}
.wrap{{overflow-x:auto;border-radius:14px;background:rgba(255,255,255,.55);
backdrop-filter:blur(10px)}}
.del{{color:#d32f2f;font-weight:bold;text-decoration:none}}
.topbar{{position:relative;max-width:760px;margin:0 auto 10px;color:white;
padding:13px 16px;border-radius:18px;display:flex;justify-content:space-between;
align-items:center;font-size:12px;font-weight:800;letter-spacing:.5px;
background:rgba(255,255,255,.16);backdrop-filter:blur(18px);
-webkit-backdrop-filter:blur(18px);
border:1px solid rgba(255,255,255,.45);
box-shadow:0 14px 35px rgba(0,0,0,.3)}}
.topbar b{{color:#FFD700}}
</style></head><body>"""
def topbar(me):
 return ("<div class=topbar><span><b>HCFI</b> HEAVEN CLASSIC FASHIONS INTERNATIONAL</span>"
 "<span>"+str(me)+"</span></div>")
NET="""<div id='net' style='position:relative;text-align:center;font-weight:900;margin:8px;text-shadow:0 2px 8px #000'></div>
<script>function net(){let e=document.getElementById('net');
e.innerText=navigator.onLine?'● Online':'● OFFLINE - sales will save on phone';
e.style.color=navigator.onLine?'#5CFF9D':'#FF6B6B'}
window.addEventListener('online',net);window.addEventListener('offline',net);net();</script>"""
OFF="""<script>
function hcfGet(){try{return JSON.parse(localStorage.getItem('hcf_pending')||'[]')}catch(e){return[]}}
function hcfSet(p){localStorage.setItem('hcf_pending',JSON.stringify(p))}
async function hcfSync(){let p=hcfGet();if(!p.length||!navigator.onLine)return;
try{let r=await fetch('/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(p)});
if(r.ok){hcfSet([]);location.reload()}}catch(e){}}
window.addEventListener('online',hcfSync);setTimeout(hcfSync,1500);
</script></body></html>"""
NOTIF="""<script>if('Notification' in window&&Notification.permission==='default'){
setTimeout(()=>Notification.requestPermission(),2000)}</script>"""
INSTALL_JS="""<script>
if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}
let deferredPrompt=null;
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();deferredPrompt=e});
function hcfCloseInstall(){
 localStorage.setItem('hcf_install_seen','1');
 let p=document.getElementById('hcf-install-pop');
 if(p)p.remove()}
async function hcfDownloadApp(){
 hcfCloseInstall();
 if(deferredPrompt){deferredPrompt.prompt();await deferredPrompt.userChoice;return}
 let ua=navigator.userAgent.toLowerCase();
 if(/iphone|ipad|ipod/.test(ua)){alert('iPhone: tap Share icon below, scroll, tap Add to Home Screen, then Add')}
 else if(/android/.test(ua)){alert('Android: tap Chrome menu top right, tap Install app / Add to Home screen')}
 else{alert('Computer: tap Install icon in Chrome address bar, or menu then Install Heaven Classic')}}
window.addEventListener('load',function(){
 if(localStorage.getItem('hcf_install_seen'))return;
 if(window.matchMedia('(display-mode: standalone)').matches)return;
 if(navigator.standalone)return;
 setTimeout(function(){
  if(localStorage.getItem('hcf_install_seen'))return;
  let p=document.createElement('div');
  p.id='hcf-install-pop';
  p.style='position:fixed;left:14px;right:14px;bottom:16px;z-index:999;max-width:520px;margin:auto;'
   +'background:rgba(7,17,61,.88);backdrop-filter:blur(18px);color:white;'
   +'border:1px solid rgba(255,215,0,.75);border-radius:20px;padding:16px;'
   +'box-shadow:0 20px 45px rgba(0,0,0,.5)';
  p.innerHTML="<div style='display:flex;gap:12px;align-items:center'>"
   +"<img src='/icon.svg' style='width:52px;height:52px;border-radius:14px'>"
   +"<div style='flex:1'><b style='color:#FFD700'>Heaven Classic App</b><br>"
   +"<small>Download this app to your home screen?</small></div></div>"
   +"<div style='display:flex;gap:10px;margin-top:14px'>"
   +"<button onclick='hcfCloseInstall()' style='flex:1;background:rgba(255,255,255,.18);box-shadow:none;margin:0'>Not now</button>"
   +"<button onclick='hcfDownloadApp()' style='flex:1;background:linear-gradient(135deg,#FFE873,#FFD700);color:#07113d;box-shadow:none;margin:0'>Download</button>"
   +"</div>";
  document.body.appendChild(p);
 },1800)});
</script>"""
@app.route("/icon.svg")
def icon():
 svg="""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 512 512'>
<defs><radialGradient id='g' cx='35%' cy='30%'><stop offset='0%' stop-color='#FFF3A0'/>
<stop offset='45%' stop-color='#FFD700'/><stop offset='100%' stop-color='#B8860B'/></radialGradient>
<linearGradient id='b' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#07113d'/>
<stop offset='1' stop-color='#2a0a4a'/></linearGradient></defs>
<rect width='512' height='512' rx='110' fill='url(#b)'/>
<circle cx='256' cy='225' r='150' fill='url(#g)' stroke='white' stroke-width='10'/>
<text x='256' y='255' text-anchor='middle' font-family='Arial' font-size='82' font-weight='900' fill='#07113d'>HCFI</text>
<text x='256' y='435' text-anchor='middle' font-family='Arial' font-size='34' font-weight='900' fill='#FFD700'>HEAVEN CLASSIC</text></svg>"""
 return Response(svg,mimetype="image/svg+xml")
@app.route("/manifest.json")
def manifest():
 return jsonify({"name":"Heaven Classic Fashions International","short_name":"Heaven Classic",
 "start_url":"/","scope":"/","display":"standalone","background_color":"#07113d",
 "theme_color":"#07113d","icons":[
 {"src":"/icon.svg","sizes":"any","type":"image/svg+xml","purpose":"any maskable"}]})
@app.route("/sw.js")
def sw():
 code="""self.addEventListener('install',e=>{self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(clients.claim())});
self.addEventListener('fetch',e=>{e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))})"""
 return Response(code,mimetype="application/javascript")
@app.route("/sync",methods=["POST"])
def sync():
 data=request.get_json(silent=True) or []
 for s in data:
  try:
   q("""INSERT INTO sales(shop,item,qty,price,date,time,client_id)
   VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(client_id) DO NOTHING""",
   (s.get("shop"),s.get("item"),clean_num(s.get("qty"),1),clean_num(s.get("price"),0),
    s.get("date"),s.get("time"),s.get("client_id")))
  except:
   pass
 return jsonify({"ok":True})
@app.route("/",methods=["GET","POST"])
def login():
 if request.method=="POST":
  pin=request.form.get("pin","").strip()
  if pin in PINS:
   session["shop"]=PINS[pin]
   return redirect("/admin" if PINS[pin]=="ADMIN" else "/shop")
  return header("LOGIN")+"<div class=card>"+BIG_LOGO+"<p style='text-align:center;color:red'>Wrong PIN</p><form method=POST><input name=pin type=password inputmode=numeric placeholder='Enter PIN' required><button>Enter</button></form></div>"+INSTALL_JS+OFF
 if session.get("shop")=="ADMIN":
  return redirect("/admin")
 if session.get("shop"):
  return redirect("/shop")
 page=header("LOGIN")+NET+"<div class=card>"+BIG_LOGO
 page+="<form method=POST><input name=pin type=password inputmode=numeric placeholder='Enter PIN' required><button>Enter</button></form></div>"
 return page+INSTALL_JS+NOTIF+
def monthly_text(mstr,mname):
 sales=q("SELECT * FROM sales WHERE date LIKE %s ORDER BY date,id",(mstr+"%",))
 total=t1=t2=0
 text="HEAVEN CLASSIC FASHIONS INTERNATIONAL\n"
 text+="Monthly Report - "+mname+"\n\n"
 for s in sales:
  qty=int(val(s,'qty') or 0)
  price=int(val(s,'price') or 0)
  amt=qty*price
  total+=amt
  if str(val(s,'shop'))=="Shop 1":
   t1+=amt
  else:
   t2+=amt
  text+=str(val(s,'date'))+" - "+str(val(s,'shop'))
  text+=" - "+str(val(s,'item'))
  text+=" - "+str(qty)+" x "+str(price)
  text+=" = "+str(amt)+" UGX\n"
 text+="\nShop 1 Total: "+str(t1)+" UGX\n"
 text+="Shop 2 Total: "+str(t2)+" UGX\n"
 text+="GRAND TOTAL: "+str(total)+" UGX"
 return text,total,t1,t2,len(sales)
def email_report(mstr,mname):
 text,total,t1,t2,count=monthly_text(mstr,mname)
 user=os.environ.get("EMAIL_USER","").strip()
 pwd=os.environ.get("EMAIL_PASS","").replace(" ","")
 to=os.environ.get("REPORT_TO","").strip()
 if not user or not pwd or not to:
  return "Email not set in Render"
 msg=MIMEText(text)
 msg["Subject"]="Heaven Classic Monthly Report - "+mname
 msg["From"]=user
 msg["To"]=to
 try:
  with smtplib.SMTP_SSL("smtp.gmail.com",465,timeout=20) as server:
   server.login(user,pwd)
   server.send_message(msg)
  return "Email sent: "+mname
 except Exception as e:
  return "Email failed: "+str(e)
def auto_email_last_month():
 now=kampala_now()
 last=now.replace(day=1)-timedelta(days=1)
 mstr=last.strftime("%Y-%m")
 key="emailed_"+mstr
 if q("SELECT * FROM settings WHERE key=%s",(key,)):
  return
 q("INSERT INTO settings(key,value) VALUES(%s,%s) "
   "ON CONFLICT(key) DO NOTHING",(key,"tried"))
 email_report(mstr,last.strftime("%B %Y"))
@app.route("/email-report",methods=["POST"])
def email_report_route():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 now=kampala_now()
 if request.form.get("month")=="last":
  d=now.replace(day=1)-timedelta(days=1)
 else:
  d=now
 result=email_report(d.strftime("%Y-%m"),d.strftime("%B %Y"))
 page=header("EMAIL REPORT")+topbar("ADMIN")+NET
 page+="<div class=card>"+BIG_LOGO
 page+="<h2>Monthly Report Email</h2>"
 page+="<p style='text-align:center'><b>"+result+"</b></p>"
 page+="<p style='text-align:center'>"
 page+="<a href=/admin>Back Home</a></p></div>"
 return page+INSTALL_JS+OFF
@app.route("/send-report")
def send_report_route():
 return redirect("/records?shop=Shop%201")
@app.route("/delete-month",methods=["POST"])
def delete_month():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 mstr=request.form.get("mstr","")
 if mstr:
  q("DELETE FROM sales WHERE date LIKE %s",(mstr+"%",))
 return redirect("/admin")
def bell_box(me):
 if me=="ADMIN":
  sql="SELECT * FROM messages WHERE sender!='ADMIN' "
  sql+="AND id NOT IN (SELECT msg_id FROM reads "
  sql+="WHERE reader='ADMIN') ORDER BY id DESC LIMIT 1"
  msgs=q(sql)
 else:
  sql="SELECT * FROM messages WHERE sender='ADMIN' "
  sql+="AND (receiver=%s OR receiver='ALL') "
  sql+="AND id NOT IN (SELECT msg_id FROM reads "
  sql+="WHERE reader=%s) ORDER BY id DESC LIMIT 1"
  msgs=q(sql,(me,me))
 if not msgs:
  h="<div style='text-align:center;"
  h+="background:rgba(255,255,255,.9);padding:10px;"
  h+="border-radius:14px;margin:10px 0'>"
  h+="No new messages</div>"
  return h
 txt=str(val(msgs[0],'message'))[:80]
 if txt.startswith("VOICE:"):
  txt="Voice message"
 h="<a href=/messages style='display:block;"
 h+="text-align:center;background:#fff3cd;padding:12px;"
 h+="border-radius:14px;margin:10px 0;"
 h+="text-decoration:none;color:#000'>"
 h+="<b>You have a message!</b><br>"+txt
 h+="<br><small>Tap to open Messages</small></a>"
 return h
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
  sql="INSERT INTO sales "
  sql+="(shop,item,qty,price,date,time,client_id) "
  sql+="VALUES (%s,%s,%s,%s,%s,%s,%s)"
  q(sql,(shop_name,item,qty,price,today,tm,cid))
  return redirect("/shop")
 sql="SELECT * FROM sales WHERE shop=%s "
 sql+="AND date=%s ORDER BY id DESC"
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
  rows+="<td><a class=del href=/delete/"
  rows+=str(val(s,'id'))+">Delete</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=5>No sales yet</td></tr>"
 page=header(shop_name)+topbar(shop_name)
 page+=NET+bell_box(shop_name)
 page+="<div class=card>"+SMALL_LOGO
 page+="<h2>"+shop_name+"</h2>"
 page+="<p style='text-align:center'>"+today+"</p>"
 page+="<p style='text-align:center'><b>Today: UGX "
 page+=str(total)+"</b></p>"
 page+="<form id=hcf-sale-form method=POST>"
 page+="<input id=hcf-item name=item "
 page+="placeholder='Item name' required>"
 page+="<input id=hcf-qty name=qty type=number "
 page+="placeholder='Qty' required>"
 page+="<input id=hcf-price name=price type=number "
 page+="placeholder='Price UGX' required>"
 page+="<button>+ Add Sale</button></form>"
 page+="<h3>What You Sold Today</h3>"
 page+="<div class=wrap><table><tr><th>Time</th>"
 page+="<th>Item</th><th>Qty</th><th>Total</th>"
 page+="<th></th></tr>"+rows+"</table></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/messages>Messages</a> | "
 page+="<a href=/logout>Logout</a></p></div>"
 page+="<script>document.getElementById('hcf-sale-form')"
 page+=".addEventListener('submit',function(e){"
 page+="if(!navigator.onLine){e.preventDefault();"
 page+="let item=document.getElementById('hcf-item')"
 page+=".value.trim();"
 page+="let qty=parseInt(document.getElementById"
 page+="('hcf-qty').value||1);"
 page+="let price=parseInt(document.getElementById"
 page+="('hcf-price').value||0);"
 page+="if(!item||!price){alert('Enter item and price');return}"
 page+="let now=new Date();"
 page+="let sale={shop:'SHOPNAME',item:item,qty:qty,"
 page+="price:price,date:now.toISOString().slice(0,10),"
 page+="time:now.toLocaleTimeString('en-GB',"
 page+="{hour:'2-digit',minute:'2-digit'}),"
 page+="client_id:'offline-'+Date.now()};"
 page+="let p=hcfGet();p.push(sale);hcfSet(p);"
 page+="alert('Saved OFFLINE');location.reload()}});"
 page+="</script>"
 return page.replace("SHOPNAME",shop_name)+INSTALL_JS+NOTIF+OFF
@app.route("/delete/<int:sale_id>")
def delete_sale(sale_id):
 if "shop" not in session:
  return redirect("/")
 q("DELETE FROM sales WHERE id=%s",(sale_id,))
 if session.get("shop")=="ADMIN":
  return redirect("/admin")
 return redirect("/shop")
@app.route("/logout")
def logout():
 session.clear()
 return redirect("/")
def shop_list_html(title,rows_list,div_id):
 if not rows_list:
  h="<h3>"+title+"</h3><div class=wrap><table>"
  h+="<tr><td>No sales yet</td></tr></table></div>"
  return h
 first="".join(rows_list[:5])
 rest="".join(rows_list[5:])
 h="<h3>"+title+"</h3><div class=wrap><table>"
 h+="<tr><th>Time</th><th>Item</th><th>Qty</th>"
 h+="<th>Total</th><th></th></tr>"+first+"</table></div>"
 if rest:
  h+="<div id='"+div_id+"' style='display:none'>"
  h+="<div class=wrap><table>"+rest+"</table></div></div>"
  h+="<button onclick=\"let e=document.getElementById"
  h+="('"+div_id+"');"
  h+="if(e.style.display=='none')"
  h+="{e.style.display='block';this.innerText='Show Less'}"
  h+="else{e.style.display='none';"
  h+="this.innerText='Show More'}\" "
  h+="style='"+SMALL_BTN+"'>Show More</button>"
 return h
@app.route("/admin")
def admin():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 try:
  auto_email_last_month()
 except:
  pass
 today=kampala_now().strftime("%Y-%m-%d")
 sales=q("SELECT * FROM sales WHERE date=%s ORDER BY id DESC",(today,))
 t1=t2=0
 rows1=[]
 rows2=[]
 for s in sales:
  qty=int(val(s,'qty') or 0)
  amt=qty*int(val(s,'price') or 0)
  row="<tr><td>"+str(val(s,'time'))+"</td>"
  row+="<td>"+str(val(s,'item'))+"</td>"
  row+="<td>"+str(qty)+"</td>"
  row+="<td>UGX "+str(amt)+"</td>"
  row+="<td><a class=del href=/delete/"
  row+=str(val(s,'id'))+">Delete</a></td></tr>"
  if str(val(s,'shop'))=="Shop 1":
   t1+=amt
   rows1.append(row)
  else:
   t2+=amt
   rows2.append(row)
 ao=q("SELECT * FROM orders ORDER BY id DESC")
 ot=sum(int(val(o,'total') or 0) for o in ao)
 op=sum(int(val(o,'paid') or 0) for o in ao)
 ob=sum(int(val(o,'balance') or 0) for o in ao)
 credits=q("SELECT * FROM credits ORDER BY id DESC")
 ct=sum(int(val(c,'amount') or 0) for c in credits)
 page=header("ADMIN")+topbar("ADMIN")
 page+=nav_bar()+NET+bell_box("ADMIN")
 page+="<div class=card>"+BIG_LOGO
 page+="<p style='text-align:center'>Today: "+today+"</p>"
 page+="<div style='background:linear-gradient"
 page+="(135deg,#07113d,#2a0a4a);color:white;"
 page+="border-radius:20px;padding:16px;text-align:center;"
 page+="box-shadow:0 15px 30px rgba(0,0,0,.3)'>"
 page+="Shop 1: <b style='color:#FFD700'>UGX "
 page+=str(t1)+"</b><br>"
 page+="Shop 2: <b style='color:#FFD700'>UGX "
 page+=str(t2)+"</b><br>"
 page+="<span style='font-size:20px'>Grand: "
 page+="<b style='color:#FFD700'>UGX "
 page+=str(t1+t2)+"</b></span></div>"
 page+=shop_list_html("SHOP 1 List",rows1,"more1")
 page+=shop_list_html("SHOP 2 List",rows2,"more2")
 page+="<div style='background:linear-gradient"
 page+="(135deg,#FFF8E7,#FFEFC2);border-radius:20px;"
 page+="padding:16px;text-align:center;margin:16px 0'>"
 page+="<b>ORDERS</b><br>Made: UGX "+str(ot)
 page+=" | Paid: UGX "+str(op)
 page+=" | <b style='color:#d32f2f'>Balance: UGX "
 page+=str(ob)+"</b>"
 page+="<a href=/orders style='"+GOLD_BTN+"'>"
 page+="Open Orders</a></div>"
 page+="<div style='background:linear-gradient"
 page+="(135deg,#e8fff2,#c9f7dc);border-radius:20px;"
 page+="padding:16px;text-align:center;margin:16px 0'>"
 page+="<b>CREDITS</b><br>Total Credits: <b>UGX "
 page+=str(ct)+"</b>"
 page+="<a href=/credits style='"+GOLD_BTN+"'>"
 page+="Open Credits</a></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/logout>Logout</a></p></div>"
 return page+INSTALL_JS+NOTIF+OFF
@app.route("/records")
def records():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 shop_filter=request.args.get("shop","Shop 1")
 short="S1" if shop_filter=="Shop 1" else "S2"
 now=kampala_now()
 mstr=now.strftime("%Y-%m")
 mname=now.strftime("%B %Y")
 text,mtotal,mt1,mt2,mcount=monthly_text(mstr,mname)
 wa="https://wa.me/?text="+urllib.parse.quote(text)
 ago=(now-timedelta(days=30)).strftime("%Y-%m-%d")
 sql="SELECT * FROM sales WHERE shop=%s "
 sql+="AND date>=%s ORDER BY date DESC,id DESC"
 sales=q(sql,(shop_filter,ago))
 month_total=0
 for s in sales:
  month_total+=int(val(s,'qty') or 0)
  month_total*=1
 month_total=sum(int(val(s,'qty') or 0)*int(val(s,'price') or 0) for s in sales)
 from collections import OrderedDict
 by_date=OrderedDict()
 for s in sales:
  by_date.setdefault(str(val(s,'date')),[]).append(s)
 page=header(short+" RECORDS")+topbar("ADMIN")+NET
 page+="<div class=card>"+SMALL_LOGO
 page+="<h2>"+short+" - "+shop_filter+" Records</h2>"
 page+="<div style='background:linear-gradient"
 page+="(135deg,#07113d,#2a0a4a);color:white;"
 page+="border-radius:20px;padding:16px;text-align:center'>"
 page+="<b style='color:#FFD700'>MONTHLY REPORT - LIVE</b><br>"
 page+=mname+"<br>S1: UGX "+str(mt1)
 page+=" | S2: UGX "+str(mt2)+"<br>"
 page+="<span style='font-size:20px'>Grand: "
 page+="<b style='color:#FFD700'>UGX "
 page+=str(mtotal)+"</b></span><br>"
 page+="<small>Updates every sale, all month</small></div>"
 page+="<textarea id='report' style='height:150px'>"
 page+=text+"</textarea>"
 page+="<a href='"+wa+"' target='_blank' "
 page+="style='display:block;text-align:center;"
 page+="background:#25D366;color:white;font-weight:900;"
 page+="padding:15px;border-radius:16px;"
 page+="text-decoration:none;margin:10px 0'>"
 page+="Send Report To WhatsApp</a>"
 page+="<form method=POST action=/email-report>"
 page+="<input type=hidden name=month value='current'>"
 page+="<button>Send Report To Email</button></form>"
 page+="<button onclick=\"let t=document.getElementById"
 page+="('report');t.select();"
 page+="document.execCommand('copy');alert('Copied')\" "
 page+="style='background:#1ABC9C'>Copy Report</button>"
 page+="<p style='text-align:center'><b>"+short
 page+=" TOTAL THIS MONTH: UGX "+str(month_total)
 page+="</b></p><h3>Daily Totals</h3>"
 if not by_date:
  page+="<p style='text-align:center'>"
  page+="No records this month</p>"
 for d,items in by_date.items():
  day_total=sum(int(val(s,'qty') or 0)*int(val(s,'price') or 0) for s in items)
  page+="<div style='display:flex;"
  page+="justify-content:space-between;"
  page+="background:#FFF3CD;padding:11px;"
  page+="border-radius:12px;margin:6px 0'>"
  page+="<span>"+d+"</span>"
  page+="<b>UGX "+str(day_total)+"</b></div>"
 for d,items in by_date.items():
  day_total=sum(int(val(s,'qty') or 0)*int(val(s,'price') or 0) for s in items)
  page+="<h3 style='background:linear-gradient"
  page+="(135deg,#16247c,#07113d);color:#FFD700;"
  page+="padding:11px;border-radius:12px'>"
  page+=d+" - DAILY TOTAL: UGX "+str(day_total)+"</h3>"
  page+="<div class=wrap><table><tr><th>Time</th>"
  page+="<th>Item</th><th>Qty</th><th>Total</th></tr>"
  for s in items:
   amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
   page+="<tr><td>"+str(val(s,'time'))+"</td>"
   page+="<td>"+str(val(s,'item'))+"</td>"
   page+="<td>"+str(val(s,'qty'))+"</td>"
   page+="<td>UGX "+str(amt)+"</td></tr>"
  page+="</table></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/admin>Back Home</a></p></div>"
 return page+INSTALL_JS+OFF
def order_form(customer):
 p="<form method=POST action=/orders>"
 p+="<input type=hidden name=customer value='"+customer+"'>"
 p+="<div id='types'>"
 p+="<div style='border:1px solid #e3e8ff;padding:12px;"
 p+="border-radius:16px;margin:8px 0;background:#fbfcff'>"
 p+="<b>Type 1</b>"
 p+="<input name=item placeholder='Type name' required>"
 p+="<input name=qty type=number "
 p+="placeholder='How many pieces' required>"
 p+="<input name=price type=number "
 p+="placeholder='Price per piece' required></div></div>"
 p+="<button type=button onclick='addType()' "
 p+="style='background:linear-gradient"
 p+="(135deg,#FFE873,#FFD700);color:#07113d'>"
 p+="+ Add Another Type</button>"
 p+="<input name=paid type=number "
 p+="placeholder='Paid now on total (0 if not paid)' value='0'>"
 p+="<button>+ Save Order</button></form>"
 p+="<script>let tc=1;function addType(){tc++;"
 p+="let d=document.createElement('div');"
 p+="d.style='border:1px solid #e3e8ff;padding:12px;"
 p+="border-radius:16px;margin:8px 0;background:#fbfcff';"
 p+="d.innerHTML='<b>Type '+tc+'</b>"
 p+="<input name=item placeholder=\"Type name\">"
 p+="<input name=qty type=number "
 p+="placeholder=\"How many pieces\">"
 p+="<input name=price type=number "
 p+="placeholder=\"Price per piece\">';"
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
   if balance<=0:
    status="PAID"
   elif paid>0:
    status="PARTIAL"
   else:
    status="NOT PAID"
   sql="INSERT INTO orders (customer,item,qty,price,"
   sql+="total,paid,balance,status,shop,date,time,group_id) "
   sql+="VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
   q(sql,(customer,item,qty,price,total,paid,balance,
    status,"ADMIN",now.strftime("%Y-%m-%d"),
    now.strftime("%H:%M"),gid))
  return redirect("/customer/"+customer)
 names=[str(val(r,'name')) for r in q("SELECT * FROM customers ORDER BY name")]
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
  bal=0
  for o in ao:
   if str(val(o,'customer'))==n:
    bal+=int(val(o,'balance') or 0)
  rows+="<tr><td><a href=/customer/"+n+">"+n+"</a></td>"
  rows+="<td><b>UGX "+str(bal)+"</b></td>"
  rows+="<td><a href=/customer/"+n+">Open</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=3>No customers yet</td></tr>"
 page=header("ORDERS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card>"+SMALL_LOGO
 page+="<h2>ORDERS - ADMIN ONLY</h2>"
 page+="<p style='text-align:center'>"
 page+="<b>Made: UGX "+str(to)+"</b><br>"
 page+="<b>Paid: UGX "+str(tp)+"</b><br>"
 page+="<b style='color:#d32f2f'>Balance: UGX "
 page+=str(tb)+"</b></p>"
 page+="<a href=/credits style='"+GOLD_BTN+"'>Open Credits</a>"
 page+="<h3>Add New Customer</h3>"
 page+="<form method=POST action=/orders>"
 page+="<input name=new_customer "
 page+="placeholder='New customer name' required>"
 page+="<button>+ Add Customer</button></form>"
 page+="<h3>Saved Customers</h3>"
 page+="<div class=wrap><table><tr><th>Customer</th>"
 page+="<th>Balance</th><th></th></tr>"
 page+=rows+"</table></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/admin>Back Home</a></p></div>"
 return page+INSTALL_JS+OFF
@app.route("/customer/<name>")
def customer_view(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 save_customer(name)
 co=q("SELECT * FROM orders WHERE customer=%s ORDER BY id ASC",(name,))
 total=sum(int(val(o,'total') or 0) for o in co)
 paid=sum(int(val(o,'paid') or 0) for o in co)
 balance=sum(int(val(o,'balance') or 0) for o in co)
 from collections import OrderedDict
 groups=OrderedDict()
 for o in co:
  gid=str(val(o,'group_id') or ("old-"+str(val(o,'id'))))
  groups.setdefault(gid,[]).append(o)
 page=header(name)+topbar("ADMIN")+NET
 page+="<div class=card>"+SMALL_LOGO+"<h2>"+name+"</h2>"
 page+="<p style='text-align:center'>"
 page+="<b>Total: UGX "+str(total)+"</b><br>"
 page+="<b>Paid: UGX "+str(paid)+"</b><br>"
 page+="<b style='color:#d32f2f;font-size:20px'>"
 page+="TOTAL BALANCE: UGX "+str(balance)+"</b></p>"
 page+="<h3>Add Payment</h3>"
 page+="<form method=POST action=/customer-pay/"+name+">"
 page+="<input name=amount type=number "
 page+="placeholder='How much did she pay?' required>"
 page+="<button style='background:#1ABC9C'>"
 page+="+ Add Payment - Subtract Oldest First</button></form>"
 ct="HEAVEN CLASSIC FASHIONS INTERNATIONAL - "+name+"\n"
 num=0
 for gid,items in groups.items():
  num+=1
  gt=sum(int(val(o,'total') or 0) for o in items)
  gp=sum(int(val(o,'paid') or 0) for o in items)
  gb=sum(int(val(o,'balance') or 0) for o in items)
  if gb<=0:
   st="PAID"
  elif gp>0:
   st="PARTIAL"
  else:
   st="NOT PAID"
  d=str(val(items[0],'date'))
  page+="<div style='border:2px solid #16247c;"
  page+="border-radius:18px;padding:13px;margin:12px 0;"
  page+="background:rgba(255,255,255,.65)'>"
  page+="<b>ORDER "+str(num)+" - "+d+" - "+st+"</b> "
  page+="<a class=del href=/order-group-delete/"+gid
  page+="?customer="+name+">Delete</a>"
  page+="<div class=wrap><table><tr><th>Type</th>"
  page+="<th>Pieces</th><th>Price</th><th>Total</th></tr>"
  ct+="\nORDER "+str(num)+" - "+d+"\n"
  for o in items:
   page+="<tr><td>"+str(val(o,'item'))+"</td>"
   page+="<td>"+str(val(o,'qty'))+"</td>"
   page+="<td>"+str(val(o,'price'))+"</td>"
   page+="<td>UGX "+str(val(o,'total'))+"</td></tr>"
   ct+=str(val(o,'item'))+" - "+str(val(o,'qty'))
   ct+=" x "+str(val(o,'price'))
   ct+=" = "+str(val(o,'total'))+"\n"
  page+="</table></div>"
  page+="<p><b>Order Total: UGX "+str(gt)+"</b><br>"
  page+="Paid: UGX "+str(gp)+"<br>"
  page+="<b style='color:#d32f2f'>Order Balance: UGX "
  page+=str(gb)+"</b></p></div>"
  ct+="Order Total: "+str(gt)+" | Paid: "+str(gp)
  ct+=" | Balance: "+str(gb)+"\n"
 if not groups:
  page+="<p style='text-align:center'>No orders yet</p>"
 ct+="\nTOTAL BALANCE: "+str(balance)+"\n---\n"
 ct+="Thank you, Heaven Classic Fashions International"
 page+="<h3>Copy To WhatsApp</h3>"
 page+="<textarea id='hcf-copy' style='height:160px'>"
 page+=ct+"</textarea>"
 page+="<button onclick=\"let t=document.getElementById"
 page+="('hcf-copy');t.select();"
 page+="document.execCommand('copy');alert('Copied')\" "
 page+="style='background:#1ABC9C'>Copy All</button>"
 page+="<h3>Add New Order For "+name+"</h3>"
 page+=order_form(name)
 page+="<p style='text-align:center'>"
 page+="<a href=/orders>Back To Customers</a> | "
 page+="<a href=/admin>Home</a></p></div>"
 return page+INSTALL_JS+OFF
@app.route("/customer-pay/<name>",methods=["POST"])
def customer_pay(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 left=clean_num(request.form.get("amount","0"),0)
 sql="SELECT * FROM orders WHERE customer=%s "
 sql+="AND balance>0 ORDER BY id ASC"
 for o in q(sql,(name,)):
  if left<=0:
   break
  bal=int(val(o,'balance') or 0)
  pay=min(left,bal)
  left-=pay
  np=int(val(o,'paid') or 0)+pay
  nb=bal-pay
  st="PAID" if nb<=0 else "PARTIAL"
  sql2="UPDATE orders SET paid=%s,balance=%s,"
  sql2+="status=%s WHERE id=%s"
  q(sql2,(np,nb,st,val(o,'id')))
 return redirect("/customer/"+name)
@app.route("/order-group-delete/<gid>")
def order_group_delete(gid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 name=request.args.get("customer","")
 if gid.startswith("old-"):
  q("DELETE FROM orders WHERE id=%s",(gid[4:],))
 else:
  q("DELETE FROM orders WHERE group_id=%s",(gid,))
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
   sql="INSERT INTO credits "
   sql+="(customer,amount,note,date,time) "
   sql+="VALUES (%s,%s,%s,%s,%s)"
   q(sql,(customer,amount,note,
    now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/credits")
 cr=q("SELECT * FROM credits ORDER BY id DESC")
 total=sum(int(val(c,'amount') or 0) for c in cr)
 page=header("CREDITS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card>"+SMALL_LOGO
 page+="<h2>CREDITS - ADMIN ONLY</h2>"
 page+="<p style='text-align:center'>"
 page+="<b style='color:#d32f2f;font-size:20px'>"
 page+="TOTAL CREDITS: UGX "+str(total)+"</b></p>"
 page+="<a href=/orders style='"+GOLD_BTN+"'>Open Orders</a>"
 page+="<h3>Add Credit</h3><form method=POST>"
 page+="<input name=customer list='custlist' "
 page+="placeholder='Customer name' required>"
 page+="<datalist id='custlist'>"
 for r in q("SELECT * FROM customers ORDER BY name"):
  page+="<option value='"+str(val(r,'name'))+"'>"
 page+="</datalist>"
 page+="<input name=amount type=number "
 page+="placeholder='Credit amount UGX' required>"
 page+="<input name=note placeholder='Reason / Note'>"
 page+="<button>+ Add Credit</button></form>"
 page+="<h3>All Credits</h3>"
 if not cr:
  page+="<p style='text-align:center'>No credits yet</p>"
 for c in cr:
  page+="<div style='border:2px solid #1ABC9C;"
  page+="border-radius:18px;padding:13px;margin:12px 0;"
  page+="background:rgba(255,255,255,.65)'>"
  page+="<b>"+str(val(c,'customer'))+"</b> "
  page+="<a class=del href=/credit-delete/"
  page+=str(val(c,'id'))+">Delete</a><br>"
  page+="<small>"+str(val(c,'date'))+" "
  page+=str(val(c,'time'))+"</small><br>"
  page+="<b style='font-size:18px'>UGX "
  page+=str(val(c,'amount'))+"</b><br>"
  page+=str(val(c,'note'))+"<br>"
  page+="<form method=POST action=/credit-reduce/"
  page+=str(val(c,'id'))+">"
  page+="<input name=amount type=number "
  page+="placeholder='Amount taken / cleared'>"
  page+="<button style='background:#1ABC9C'>"
  page+="Subtract From Credit</button></form></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/admin>Back Home</a></p></div>"
 return page+INSTALL_JS+OFF
@app.route("/credit-delete/<int:cid>")
def credit_delete(cid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM credits WHERE id=%s",(cid,))
 return redirect("/credits")
@app.route("/credit-reduce/<int:cid>",methods=["POST"])
def credit_reduce(cid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 amount=clean_num(request.form.get("amount","0"),0)
 rows=q("SELECT * FROM credits WHERE id=%s",(cid,))
 if rows and amount>0:
  left=int(val(rows[0],'amount') or 0)-amount
  if left<=0:
   q("DELETE FROM credits WHERE id=%s",(cid,))
  else:
   q("UPDATE credits SET amount=%s WHERE id=%s",(left,cid))
 return redirect("/credits")
@app.route("/order-delete/<int:oid>")
def order_delete(oid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM orders WHERE id=%s",(oid,))
 return redirect("/orders")
@app.route("/message-delete/<int:mid>")
def message_delete(mid):
 if "shop" not in session:
  return redirect("/")
 me=session.get("shop")
 rows=q("SELECT * FROM messages WHERE id=%s",(mid,))
 if rows:
  sender=str(val(rows[0],'sender'))
  if me=="ADMIN" or sender==me:
   q("DELETE FROM messages WHERE id=%s",(mid,))
   q("DELETE FROM reads WHERE msg_id=%s",(mid,))
 return redirect("/messages")
@app.route("/message-edit/<int:mid>",methods=["POST"])
def message_edit(mid):
 if "shop" not in session:
  return redirect("/")
 me=session.get("shop")
 new=request.form.get("message","").strip()
 rows=q("SELECT * FROM messages WHERE id=%s",(mid,))
 if rows and new:
  sender=str(val(rows[0],'sender'))
  old=str(val(rows[0],'message'))
  if sender==me and not old.startswith("VOICE:"):
   q("UPDATE messages SET message=%s WHERE id=%s",(new,mid))
 return redirect("/messages")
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
  if me=="ADMIN":
   recv=request.form.get("receiver","ALL")
  else:
   recv="ADMIN"
  sql="INSERT INTO messages "
  sql+="(sender,receiver,message,date,time) "
  sql+="VALUES (%s,%s,%s,%s,%s)"
  if msg!="":
   q(sql,(me,recv,msg,d,tm))
  aud=request.form.get("audio_data","")
  if aud!="":
   q(sql,(me,recv,"VOICE:"+aud,d,tm))
  return redirect("/messages")
 if me=="ADMIN":
  all_msgs=q("SELECT * FROM messages ORDER BY id DESC")
 else:
  sql="SELECT * FROM messages WHERE sender=%s "
  sql+="OR receiver=%s OR receiver='ALL' "
  sql+="ORDER BY id DESC"
  all_msgs=q(sql,(me,me))
 for m in all_msgs:
  sql="SELECT * FROM reads WHERE msg_id=%s AND reader=%s"
  if not q(sql,(val(m,'id'),me)):
   q("INSERT INTO reads (msg_id,reader) VALUES (%s,%s)",
     (val(m,'id'),me))
 def show_msg(m,hidden=False):
  txt=str(val(m,'message'))
  sender=str(val(m,'sender'))
  mine=(sender==me)
  if mine:
   align="margin-left:auto;"
   align+="background:linear-gradient(135deg,#dcf8c6,#b9f2c8)"
  else:
   align="margin-right:auto;background:rgba(255,255,255,.92)"
  style="display:none;" if hidden else ""
  cls="msg hcf-msg-item" if hidden else "msg"
  h="<div class='"+cls+"' style='"+style+align
  h+=";position:relative;max-width:82%;padding:11px 13px;"
  h+="border-radius:18px;margin-top:10px;margin-bottom:10px;"
  h+="box-shadow:0 6px 16px rgba(0,0,0,.14);"
  h+="word-wrap:break-word'>"
  if mine or me=="ADMIN":
   h+="<a href=/message-delete/"+str(val(m,'id'))
   h+=" onclick=\"return confirm('Delete this message?')\" "
   h+="title='Delete' style='position:absolute;top:-4px;"
   h+="right:-4px;width:13px;height:13px;border-radius:50%;"
   h+="background:red;border:2px solid white;"
   h+="box-shadow:0 2px 6px rgba(0,0,0,.35);"
   h+="display:block'></a>"
  h+="<b style='color:#07113d'>"+sender+"</b><br>"
  if txt.startswith("VOICE:"):
   h+="<audio controls src='"+txt[6:]+"' "
   h+="style='width:230px;max-width:100%'></audio>"
  else:
   safe=txt.replace("'","")
   h+="<span style='font-size:16px'>"+txt+"</span>"
   if mine:
    h+=" <span onclick=\"editMsg("
    h+=str(val(m,'id'))+",'"+safe+"')\" "
    h+="style='font-size:10px;color:#777;"
    h+="cursor:pointer;text-decoration:underline'>edit</span>"
  h+="<br><small style='color:#777;float:right'>"
  h+=str(val(m,'date'))+" "+str(val(m,'time'))
  h+="</small><div style='clear:both'></div></div>"
  return h
 html=""
 if all_msgs:
  html+=show_msg(all_msgs[0])
  for m in all_msgs[1:]:
   html+=show_msg(m,hidden=True)
  if len(all_msgs)>1:
   html+="<button onclick=\"document.querySelectorAll"
   html+="('.hcf-msg-item').forEach"
   html+="(e=>e.style.display='block');"
   html+="this.style.display='none'\" "
   html+="style='"+SMALL_BTN+"'>Show More</button>"
 if html=="":
  html="<p style='text-align:center'>No messages yet</p>"
 page=header("MESSAGES")+NET
 page+="<div class=card>"
 page+=SMALL_LOGO
 page+="<h2 style='margin:4px 0 12px'>Messages</h2>"
 page+="<div id='recBar' style='display:none;"
 page+="align-items:center;gap:10px;background:#fff;"
 page+="padding:10px 14px;border-radius:28px;"
 page+="box-shadow:0 10px 25px rgba(0,0,0,.16);"
 page+="margin-bottom:8px'>"
 page+="<span id='trashBtn' style='font-size:24px;"
 page+="cursor:pointer'>🗑️</span>"
 page+="<span style='color:red;font-weight:900'>●</span>"
 page+="<span id='recTime' style='flex:1;font-weight:bold'>"
 page+="0:00</span>"
 page+="<span id='lockInfo' style='font-size:12px;color:#777'>"
 page+="◀ slide to trash &nbsp; ▲ slide to lock 🔒</span>"
 page+="<span id='stopBtn' style='display:none;"
 page+="background:#25D366;color:white;width:42px;height:42px;"
 page+="border-radius:50%;text-align:center;line-height:42px;"
 page+="cursor:pointer;font-size:18px'>➤</span></div>"
 page+="<form id='msgForm' method=POST "
 page+="style='display:flex;align-items:flex-end;gap:6px;"
 page+="background:rgba(255,255,255,.92);padding:8px;"
 page+="border-radius:28px;"
 page+="box-shadow:0 10px 25px rgba(0,0,0,.16);"
 page+="border:1px solid #e6eaff'>"
 page+="<input type=hidden id=audio_data "
 page+="name=audio_data value=''>"
 if me=="ADMIN":
  page+="<select name=receiver "
  page+="style='width:62px;flex:0 0 62px;padding:8px 2px;"
  page+="margin:0;border-radius:99px;background:#FFF3CD;"
  page+="font-weight:900;font-size:12px;text-align:center'>"
  page+="<option value='ALL'>ALL</option>"
  page+="<option value='Shop 1'>S1</option>"
  page+="<option value='Shop 2'>S2</option></select>"
 page+="<textarea id='msgText' name=message rows='1' "
 page+="placeholder='Message' "
 page+="oninput=\"this.style.height='auto';"
 page+="this.style.height=Math.min(this.scrollHeight,120)+'px'\" "
 page+="style='flex:1;min-width:0;border:none;outline:none;"
 page+="background:#f0f2f5;padding:12px 14px;"
 page+="border-radius:22px;margin:0;resize:none;"
 page+="font-size:16px;max-height:120px'></textarea>"
 page+="<span id='micBtn' title='Hold to record' "
 page+="style='width:46px;height:46px;flex:0 0 46px;"
 page+="border-radius:50%;background:#25D366;color:white;"
 page+="font-size:22px;text-align:center;line-height:46px;"
 page+="cursor:pointer;touch-action:none;user-select:none;"
 page+="-webkit-user-select:none;"
 page+="box-shadow:0 8px 18px rgba(37,211,102,.45)'>🎤</span>"
 page+="<button id='sendBtn' title='Send' "
 page+="style='display:none;width:46px;height:46px;"
 page+="flex:0 0 46px;border-radius:50%;background:#25D366;"
 page+="color:white;font-size:20px;padding:0;margin:0;"
 page+="box-shadow:0 8px 18px rgba(37,211,102,.45)'>➤</button>"
 page+="</form>"
 page+="<p style='text-align:center;font-size:11px;color:#555'>"
 page+="Hold 🎤 to record, slide ◀ trash, slide ▲ lock, "
 page+="release to send</p>"
 page+="<script>"
 page+="function editMsg(id,old){"
 page+="let n=prompt('Edit message',old);"
 page+="if(!n||n==old)return;"
 page+="let f=document.createElement('form');"
 page+="f.method='POST';f.action='/message-edit/'+id;"
 page+="let i=document.createElement('input');"
 page+="i.name='message';i.value=n;f.appendChild(i);"
 page+="document.body.appendChild(f);f.submit()}"
 page+="let txt=document.getElementById('msgText');"
 page+="let mic=document.getElementById('micBtn');"
 page+="let send=document.getElementById('sendBtn');"
 page+="txt.addEventListener('input',function(){"
 page+="if(this.value.trim()){mic.style.display='none';"
 page+="send.style.display='block'}"
 page+="else{mic.style.display='block';"
 page+="send.style.display='none'}});"
 page+="let rec=null,chunks=[],stream=null;"
 page+="let startX=0,startY=0,locked=false;"
 page+="let cancelled=false,recording=false,timer=null,sec=0;"
 page+="let bar=document.getElementById('recBar');"
 page+="let timeEl=document.getElementById('recTime');"
 page+="function showBar(){bar.style.display='flex';sec=0;"
 page+="timeEl.innerText='0:00';"
 page+="timer=setInterval(function(){sec++;"
 page+="timeEl.innerText=Math.floor(sec/60)+':'"
 page+"+String(sec%60).padStart(2,'0')},1000)}"
 page+="function hideBar(){bar.style.display='none';"
 page+="clearInterval(timer);"
 page+="document.getElementById('stopBtn')"
 page+=".style.display='none';"
 page+="document.getElementById('lockInfo')"
 page+=".innerText='◀ slide to trash  ▲ slide to lock 🔒'}"
 page+="async function startRec(e){"
 page+="if(recording)return;"
 page+="startX=e.clientX;startY=e.clientY;"
 page+="locked=false;cancelled=false;"
 page+="try{stream=await navigator.mediaDevices"
 page+=".getUserMedia({audio:true})}catch(err){"
 page+="alert('Allow mic');return}"
 page+="rec=new MediaRecorder(stream);chunks=[];"
 page+="rec.ondataavailable=ev=>chunks.push(ev.data);"
 page+="rec.onstop=function(){"
 page+="stream.getTracks().forEach(t=>t.stop());"
 page+="recording=false;hideBar();mic.innerText='🎤';"
 page+="if(cancelled||!chunks.length)return;"
 page+="let blob=new Blob(chunks,{type:'audio/webm'});"
 page+="let r=new FileReader();"
 page+="r.onload=function(){"
 page+="document.getElementById('audio_data').value=r.result;"
 page+="document.getElementById('msgForm').submit()};"
 page+="r.readAsDataURL(blob)};"
 page+="rec.start();recording=true;mic.innerText='🔴';"
 page+="showBar()}"
 page+="function moveRec(e){if(!recording||locked)return;"
 page+="let dx=e.clientX-startX;"
 page+="let dy=e.clientY-startY;"
 page+="if(dx<-70){cancelled=true;"
 page+="document.getElementById('lockInfo')"
 page+=".innerText='🗑️ Release to trash'}"
 page+="else if(dy<-70){locked=true;"
 page+="document.getElementById('lockInfo')"
 page+=".innerText='🔒 Locked';"
 page+="document.getElementById('stopBtn')"
 page+=".style.display='block'}"
 page+="else{cancelled=false;"
 page+="document.getElementById('lockInfo')"
 page+=".innerText='◀ slide to trash  ▲ slide to lock 🔒'}}"
 page+="function endRec(){if(!recording||locked)return;"
 page+="if(rec&&rec.state!='inactive')rec.stop()}"
 page+="mic.addEventListener('pointerdown',function(e){"
 page+="e.preventDefault();"
 page+="mic.setPointerCapture(e.pointerId);startRec(e)});"
 page+="mic.addEventListener('pointermove',moveRec);"
 page+="mic.addEventListener('pointerup',endRec);"
 page+="mic.addEventListener('pointercancel',endRec);"
 page+="document.getElementById('trashBtn')"
 page+=".addEventListener('click',function(){"
 page+="cancelled=true;locked=false;"
 page+="if(rec&&rec.state!='inactive')rec.stop()});"
 page+="document.getElementById('stopBtn')"
 page+=".addEventListener('click',function(){"
 page+="cancelled=false;locked=false;"
 page+="if(rec&&rec.state!='inactive')rec.stop()});"
 page+="</script>"
 page+="<div style='margin-top:14px'>"+html+"</div>"
 back="/admin" if me=="ADMIN" else "/shop"
 page+="<p style='text-align:center'>"
 page+="<a href="+back+">Back</a> | "
 page+="<a href=/logout>Logout</a></p></div>"
 page+="<script>setTimeout(function(){"
 page+="location.reload()},300000)</script>"
 return page+INSTALL_JS+OFF
with app.app_context():
 init_db()
if __name__=="__main__":
 port=int(os.environ.get("PORT",5000))
 app.run(host="0.0.0.0",port=port)
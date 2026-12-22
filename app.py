import os,time,urllib.parse,smtplib
from datetime import datetime,timedelta,timezone
from email.mime.text import MIMEText
from flask import Flask,request,session
from flask import redirect,jsonify,Response
import psycopg2
from psycopg2.extras import RealDictCursor
app=Flask(__name__)
app.secret_key="heaven-classic-secret-2026"
PINS={"1234":"Shop 1","5678":"Shop 2","9999":"ADMIN"}
@app.errorhandler(Exception)
def show_error(e):
 import traceback
 return "<pre>"+traceback.format_exc()+"</pre>",500
def kampala_now():
 return datetime.now(timezone.utc)+timedelta(hours=3)
def fmt(n):
 try:
  return f"{int(n or 0):,}"
 except:
  return str(n)
def u(name):
 return urllib.parse.quote(str(name),safe='')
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
 conn.commit()
 cur.close()
 conn.close()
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
 q("CREATE TABLE IF NOT EXISTS sales("
   "id SERIAL PRIMARY KEY,shop TEXT,item TEXT,"
   "qty INT,price INT,date TEXT,time TEXT,"
   "client_id TEXT UNIQUE)")
 q("CREATE TABLE IF NOT EXISTS messages("
   "id SERIAL PRIMARY KEY,sender TEXT,"
   "receiver TEXT,message TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS reads("
   "id SERIAL PRIMARY KEY,msg_id INT,reader TEXT)")
 q("CREATE TABLE IF NOT EXISTS orders("
   "id SERIAL PRIMARY KEY,customer TEXT,item TEXT,"
   "qty INT,price INT,total INT,paid INT,"
   "balance INT,status TEXT,shop TEXT,"
   "date TEXT,time TEXT,group_id TEXT)")
 q("ALTER TABLE orders ADD COLUMN "
   "IF NOT EXISTS group_id TEXT")
 q("CREATE TABLE IF NOT EXISTS credits("
   "id SERIAL PRIMARY KEY,customer TEXT,"
   "amount INT,note TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS credit_payments("
   "id SERIAL PRIMARY KEY,credit_id INT,"
   "customer TEXT,amount INT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS customers("
   "id SERIAL PRIMARY KEY,name TEXT UNIQUE)")
 q("CREATE TABLE IF NOT EXISTS settings("
   "key TEXT PRIMARY KEY,value TEXT)")
def save_customer(name):
 name=str(name).strip()
 if name:
  q("INSERT INTO customers(name) VALUES(%s) "
    "ON CONFLICT(name) DO NOTHING",(name,))
BIG_LOGO="""
<div style='text-align:center;padding:16px 10px 8px'>
<div style='width:104px;height:104px;margin:auto;
border-radius:50%;
background:radial-gradient(circle at 30% 25%,
#FFF3A0,#FFD700 42%,#B8860B 78%,#7a5600);
display:flex;align-items:center;justify-content:center;
font-size:32px;font-weight:900;letter-spacing:1px;
color:#07113d;
box-shadow:0 0 0 4px rgba(255,215,0,.35),
0 0 35px rgba(255,215,0,.75),
0 18px 35px rgba(0,0,0,.35);
border:2px solid #fff'>HCFI</div>
<div style='font-size:25px;font-weight:900;
letter-spacing:1px;color:#07113d;margin-top:12px'>
HEAVEN CLASSIC</div>
<div style='letter-spacing:4px;color:#B8860B;
font-weight:800;font-size:13px'>
FASHIONS INTERNATIONAL</div>
<div style='width:120px;height:3px;margin:10px auto;
background:linear-gradient(90deg,transparent,
#FFD700,transparent);border-radius:99px'></div>
</div>"""
SMALL_LOGO="""
<div style='text-align:center;padding:8px'>
<div style='width:64px;height:64px;margin:auto;
border-radius:50%;
background:radial-gradient(circle at 30% 25%,
#FFF3A0,#FFD700 45%,#B8860B);
display:flex;align-items:center;justify-content:center;
font-size:20px;font-weight:900;color:#07113d;
box-shadow:0 0 25px rgba(255,215,0,.8);
border:2px solid #fff'>HCFI</div>
<div style='font-weight:900;color:#07113d;
margin-top:6px;letter-spacing:1px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:3px;color:#B8860B;
font-weight:800;font-size:10px'>
FASHIONS INTERNATIONAL</div></div>"""
GOLD_BTN=(
"display:block;text-align:center;"
"background:linear-gradient(135deg,#FFE873,#FFD700,#E6A817);"
"color:#07113d;font-weight:900;padding:15px;"
"border-radius:16px;text-decoration:none;margin:12px 0;"
"box-shadow:0 5px 0 #9a6b00,"
"0 12px 25px rgba(255,190,0,.35)")
SMALL_BTN=(
"display:block;margin:8px auto;"
"background:rgba(255,243,205,.9);color:#07113d;"
"font-weight:800;padding:7px 18px;"
"border:1px solid #FFD700;border-radius:99px;"
"font-size:13px;width:auto")
CLOCK="""
<div style='text-align:center;margin:12px 0;
background:linear-gradient(135deg,#07113d,#2a0a4a);
color:#FFD700;border-radius:18px;padding:12px;
box-shadow:0 12px 25px rgba(0,0,0,.3)'>
<div style='font-size:11px;letter-spacing:3px;
color:white;font-weight:800'>KAMPALA TIME</div>
<div id='hcf-clock' style='font-size:34px;
font-weight:900;letter-spacing:2px'>--:--:--</div>
<div id='hcf-date' style='color:white;
font-size:13px;font-weight:700'></div></div>
<script>
function hcfClock(){
let n=new Date();
let p=x=>String(x).padStart(2,'0');
let e=document.getElementById('hcf-clock');
if(e)e.innerText=p(n.getHours())+':'+
p(n.getMinutes())+':'+p(n.getSeconds());
let d=document.getElementById('hcf-date');
if(d)d.innerText=n.toLocaleDateString('en-GB',
{weekday:'long',day:'numeric',
month:'long',year:'numeric'})}
hcfClock();
setInterval(hcfClock,1000);
</script>"""
def nav_bar():
 s=("flex:1;text-align:center;padding:11px 0;"
 "font-weight:900;color:#07113d;text-decoration:none;"
 "border-radius:99px;"
 "background:linear-gradient(135deg,#FFE873,#FFD700);"
 "box-shadow:0 4px 0 #9a6b00,"
 "0 8px 20px rgba(255,190,0,.35)")
 h="<div style='display:flex;gap:8px;"
 h+="max-width:760px;margin:12px auto;padding:8px;"
 h+="background:rgba(255,255,255,.18);"
 h+="backdrop-filter:blur(16px);"
 h+="-webkit-backdrop-filter:blur(16px);"
 h+="border:1px solid rgba(255,255,255,.45);"
 h+="border-radius:99px'>"
 h+="<a href=/admin style='"+s+"'>H</a>"
 h+="<a href='/records?shop=Shop%201' "
 h+="style='"+s+"'>S1</a>"
 h+="<a href='/records?shop=Shop%202' "
 h+="style='"+s+"'>S2</a>"
 h+="<a href=/messages style='"+s+"'>M</a></div>"
 return h
def header(title):
 h="<!DOCTYPE html><html><head>"
 h+="<meta charset='utf-8'>"
 h+="<meta name='viewport' "
 h+="content='width=device-width,initial-scale=1'>"
 h+="<title>"+title+" - Heaven Classic "
 h+="Fashions International</title>"
 h+="<link rel='manifest' href='/manifest.json'>"
 h+="<link rel='icon' href='/icon.svg'>"
 h+="<link rel='apple-touch-icon' href='/icon.svg'>"
 h+="<meta name='theme-color' content='#07113d'>"
 h+="<meta name='mobile-web-app-capable' content='yes'>"
 h+="<meta name='apple-mobile-web-app-capable' "
 h+="content='yes'>"
 h+="<style>*{box-sizing:border-box}"
 h+="body{font-family:Arial,sans-serif;margin:0;"
 h+="padding:14px;color:#101633;min-height:100vh;"
 h+="background:linear-gradient(160deg,"
 h+="rgba(3,7,31,.82) 0%,rgba(7,17,61,.72) 42%,"
 h+="rgba(42,10,74,.78) 100%),"
 h+="url('https://images.unsplash.com/"
 h+="photo-1441986300917-64674bd600d8"
 h+="?w=1600&q=80&auto=format&fit=crop');"
 h+="background-size:cover;background-position:center;"
 h+="background-attachment:fixed}"
 h+="body:before{content:'';position:fixed;inset:0;"
 h+="pointer-events:none;background:"
 h+="radial-gradient(circle at 12% 8%,"
 h+="rgba(255,215,0,.5),transparent 30%),"
 h+="radial-gradient(circle at 90% 15%,"
 h+="rgba(0,229,255,.38),transparent 32%),"
 h+="radial-gradient(circle at 50% 100%,"
 h+="rgba(255,215,0,.28),transparent 42%)}"
 h+=".card{position:relative;"
 h+="background:rgba(255,255,255,.82);"
 h+="backdrop-filter:blur(22px) saturate(160%);"
 h+="-webkit-backdrop-filter:blur(22px) saturate(160%);"
 h+="max-width:760px;margin:auto;padding:20px;"
 h+="border-radius:28px;"
 h+="border:1px solid rgba(255,255,255,.75);"
 h+="box-shadow:0 28px 65px rgba(0,0,0,.5),"
 h+="inset 0 1px 0 rgba(255,255,255,.95),"
 h+="inset 0 -18px 35px rgba(255,215,0,.12)}"
 h+="h2,h3{text-align:center;color:#07113d}"
 h+="input,select,textarea{width:100%;padding:13px;"
 h+="margin:7px 0;border:1px solid rgba(255,255,255,.8);"
 h+="border-radius:14px;font-size:16px;"
 h+="background:rgba(255,255,255,.78);outline:none}"
 h+="input:focus,textarea:focus{border-color:#FFD700;"
 h+="box-shadow:0 0 0 3px rgba(255,215,0,.4)}"
 h+="button{width:100%;padding:14px;margin:8px 0;"
 h+="border:none;border-radius:16px;"
 h+="background:linear-gradient(135deg,#16247c,#07113d);"
 h+="color:white;font-weight:900;font-size:16px;"
 h+="cursor:pointer;"
 h+="box-shadow:0 10px 22px rgba(7,17,61,.35)}"
 h+="button:active,a:active{transform:translateY(3px)}"
 h+="table{width:100%;border-collapse:collapse}"
 h+="th,td{padding:9px;"
 h+="border-bottom:1px solid rgba(7,17,61,.1);"
 h+="text-align:left}"
 h+="th{background:linear-gradient(135deg,#16247c,#07113d);"
 h+="color:#FFD700}"
 h+=".wrap{overflow-x:auto;border-radius:14px;"
 h+="background:rgba(255,255,255,.55)}"
 h+=".del{color:#d32f2f;font-weight:bold;"
 h+="text-decoration:none}"
 h+=".topbar{position:relative;max-width:760px;"
 h+="margin:0 auto 10px;color:white;padding:13px 16px;"
 h+="border-radius:18px;display:flex;"
 h+="justify-content:space-between;align-items:center;"
 h+="font-size:12px;font-weight:800;letter-spacing:.5px;"
 h+="background:rgba(255,255,255,.16);"
 h+="backdrop-filter:blur(18px);"
 h+="-webkit-backdrop-filter:blur(18px);"
 h+="border:1px solid rgba(255,255,255,.45);"
 h+="box-shadow:0 14px 35px rgba(0,0,0,.3)}"
 h+=".topbar b{color:#FFD700}"
 h+="</style></head><body>"
 return h
def topbar(me):
 h="<div class=topbar><span><b>HCFI</b> "
 h+="HEAVEN CLASSIC FASHIONS INTERNATIONAL</span>"
 h+="<span>"+str(me)+"</span></div>"
 return h
NET="""
<div id='net' style='position:relative;
text-align:center;font-weight:900;margin:8px;
text-shadow:0 2px 8px #000'></div>
<script>
function net(){
let e=document.getElementById('net');
e.innerText=navigator.onLine?
'● Online':'● OFFLINE - sales will save on phone';
e.style.color=navigator.onLine?'#5CFF9D':'#FF6B6B'}
window.addEventListener('online',net);
window.addEventListener('offline',net);
net();
</script>"""
OFF="""
<script>
function hcfGet(){
try{
return JSON.parse(
localStorage.getItem('hcf_pending')||'[]')
}catch(e){return[]}}
function hcfSet(p){
localStorage.setItem('hcf_pending',JSON.stringify(p))}
async function hcfSync(){
let p=hcfGet();
if(!p.length||!navigator.onLine)return;
try{
let r=await fetch('/sync',{
method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify(p)});
if(r.ok){hcfSet([]);location.reload()}
}catch(e){}}
window.addEventListener('online',hcfSync);
setTimeout(hcfSync,1500);
</script></body></html>"""
NOTIF="""
<script>
if('Notification' in window&&
Notification.permission==='default'){
setTimeout(()=>Notification.requestPermission(),2000)}
</script>"""
INSTALL_JS="""
<script>
if('serviceWorker' in navigator){
navigator.serviceWorker.register('/sw.js')}
let deferredPrompt=null;
window.addEventListener('beforeinstallprompt',
e=>{e.preventDefault();deferredPrompt=e});
function hcfCloseInstall(){
localStorage.setItem('hcf_install_seen','1');
let p=document.getElementById('hcf-install-pop');
if(p)p.remove()}
async function hcfDownloadApp(){
hcfCloseInstall();
if(deferredPrompt){
deferredPrompt.prompt();
await deferredPrompt.userChoice;
return}
let ua=navigator.userAgent.toLowerCase();
if(/iphone|ipad|ipod/.test(ua)){
alert('iPhone: tap Share, tap Add to Home Screen')}
else if(/android/.test(ua)){
alert('Android: tap Chrome menu, tap Install app')}
else{
alert('Computer: tap Install in Chrome address bar')}}
window.addEventListener('load',function(){
if(localStorage.getItem('hcf_install_seen'))return;
if(window.matchMedia(
'(display-mode: standalone)').matches)return;
if(navigator.standalone)return;
setTimeout(function(){
if(localStorage.getItem('hcf_install_seen'))return;
let p=document.createElement('div');
p.id='hcf-install-pop';
p.style='position:fixed;left:14px;right:14px;'
+'bottom:16px;z-index:999;max-width:520px;margin:auto;'
+'background:rgba(7,17,61,.88);'
+'backdrop-filter:blur(18px);color:white;'
+'border:1px solid rgba(255,215,0,.75);'
+'border-radius:20px;padding:16px;'
+'box-shadow:0 20px 45px rgba(0,0,0,.5)';
p.innerHTML=
"<div style='display:flex;gap:12px;align-items:center'>"
+"<img src='/icon.svg' "
+"style='width:52px;height:52px;border-radius:14px'>"
+"<div style='flex:1'>"
+"<b style='color:#FFD700'>Heaven Classic App</b><br>"
+"<small>Download this app to your home screen?</small>"
+"</div></div>"
+"<div style='display:flex;gap:10px;margin-top:14px'>"
+"<button onclick='hcfCloseInstall()' "
+"style='flex:1;background:rgba(255,255,255,.18);"
+"box-shadow:none;margin:0'>Not now</button>"
+"<button onclick='hcfDownloadApp()' "
+"style='flex:1;"
+"background:linear-gradient(135deg,#FFE873,#FFD700);"
+"color:#07113d;box-shadow:none;margin:0'>"
+"Download</button></div>";
document.body.appendChild(p);
},1800)});
</script>"""
@app.route("/icon.svg")
def icon():
 svg="<svg xmlns='http://www.w3.org/2000/svg' "
 svg+="viewBox='0 0 512 512'>"
 svg+="<defs>"
 svg+="<radialGradient id='g' cx='35%' cy='30%'>"
 svg+="<stop offset='0%' stop-color='#FFF3A0'/>"
 svg+="<stop offset='45%' stop-color='#FFD700'/>"
 svg+="<stop offset='100%' stop-color='#B8860B'/>"
 svg+="</radialGradient>"
 svg+="<linearGradient id='b' x1='0' y1='0' "
 svg+="x2='1' y2='1'>"
 svg+="<stop offset='0' stop-color='#07113d'/>"
 svg+="<stop offset='1' stop-color='#2a0a4a'/>"
 svg+="</linearGradient></defs>"
 svg+="<rect width='512' height='512' "
 svg+="rx='110' fill='url(#b)'/>"
 svg+="<circle cx='256' cy='225' r='150' "
 svg+="fill='url(#g)' stroke='white' stroke-width='10'/>"
 svg+="<text x='256' y='255' text-anchor='middle' "
 svg+="font-family='Arial' font-size='82' "
 svg+="font-weight='900' fill='#07113d'>HCFI</text>"
 svg+="<text x='256' y='435' text-anchor='middle' "
 svg+="font-family='Arial' font-size='34' "
 svg+="font-weight='900' fill='#FFD700'>"
 svg+="HEAVEN CLASSIC</text></svg>"
 return Response(svg,mimetype="image/svg+xml")
@app.route("/manifest.json")
def manifest():
 return jsonify({
 "name":"Heaven Classic Fashions International",
 "short_name":"Heaven Classic",
 "start_url":"/","scope":"/",
 "display":"standalone",
 "background_color":"#07113d",
 "theme_color":"#07113d",
 "icons":[{
 "src":"/icon.svg","sizes":"any",
 "type":"image/svg+xml",
 "purpose":"any maskable"}]})
@app.route("/sw.js")
def sw():
 code="self.addEventListener('install',"
 code+="e=>{self.skipWaiting()});"
 code+="self.addEventListener('activate',"
 code+="e=>{e.waitUntil(clients.claim())});"
 code+="self.addEventListener('fetch',e=>{"
 code+="e.respondWith(fetch(e.request)"
 code+=".catch(()=>caches.match(e.request)))})"
 return Response(code,mimetype="application/javascript")
@app.route("/sync",methods=["POST"])
def sync():
 data=request.get_json(silent=True) or []
 for s in data:
  try:
   sql="INSERT INTO sales"
   sql+="(shop,item,qty,price,date,time,client_id) "
   sql+="VALUES(%s,%s,%s,%s,%s,%s,%s) "
   sql+="ON CONFLICT(client_id) DO NOTHING"
   q(sql,(s.get("shop"),s.get("item"),
    clean_num(s.get("qty"),1),
    clean_num(s.get("price"),0),
    s.get("date"),s.get("time"),
    s.get("client_id")))
  except:
   pass
 return jsonify({"ok":True})
@app.route("/",methods=["GET","POST"])
def login():
 if request.method=="POST":
  pin=request.form.get("pin","").strip()
  if pin in PINS:
   session["shop"]=PINS[pin]
   if PINS[pin]=="ADMIN":
    return redirect("/admin")
   return redirect("/shop")
  page=header("LOGIN")
  page+="<div class=card>"+BIG_LOGO
  page+="<p style='text-align:center;color:red'>"
  page+="Wrong PIN</p>"
  page+="<form method=POST>"
  page+="<input name=pin type=password "
  page+="inputmode=numeric "
  page+="placeholder='Enter PIN' required>"
  page+="<button>Enter</button></form></div>"
  page+=INSTALL_JS
  page+=OFF
  return page
 if session.get("shop")=="ADMIN":
  return redirect("/admin")
 if session.get("shop"):
  return redirect("/shop")
 page=header("LOGIN")+NET
 page+="<div class=card>"+BIG_LOGO+CLOCK
 page+="<form method=POST>"
 page+="<input name=pin type=password "
 page+="inputmode=numeric "
 page+="placeholder='Enter PIN' required>"
 page+="<button>Enter</button></form></div>"
 page+=INSTALL_JS
 page+=NOTIF
 page+=OFF
 return page
def monthly_text(mstr,mname):
 sql="SELECT * FROM sales WHERE date LIKE %s "
 sql+="ORDER BY date,id"
 sales=q(sql,(mstr+"%",))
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
  text+=" - "+str(qty)+" x "+fmt(price)
  text+=" = "+fmt(amt)+" UGX\n"
 text+="\nShop 1 Total: "+fmt(t1)+" UGX\n"
 text+="Shop 2 Total: "+fmt(t2)+" UGX\n"
 text+="GRAND TOTAL: "+fmt(total)+" UGX"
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
  server=smtplib.SMTP_SSL("smtp.gmail.com",465,timeout=20)
  server.login(user,pwd)
  server.send_message(msg)
  server.quit()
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
 page+=INSTALL_JS
 page+=OFF
 return page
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
  h+="border-radius:14px;margin:10px 0'>No new messages</div>"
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
 return 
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
  rows+="<td>UGX "+fmt(amt)+"</td>"
  rows+="<td><a class=del href=/delete/"
  rows+=str(val(s,'id'))+">Delete</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=5>No sales yet</td></tr>"
 page=header(shop_name)+topbar(shop_name)
 page+=NET+bell_box(shop_name)
 page+="<div class=card>"+SMALL_LOGO+CLOCK
 page+="<h2>"+shop_name+"</h2>"
 page+="<p style='text-align:center'>"+today+"</p>"
 page+="<p style='text-align:center'><b>Today: UGX "
 page+=fmt(total)+"</b></p>"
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
 page+="time:now.toLocaleTimeString('en-GB',"
 page+="{hour:'2-digit',minute:'2-digit'}),"
 page+="client_id:'offline-'+Date.now()};"
 page+="let p=hcfGet();p.push(sale);hcfSet(p);"
 page+="alert('Saved OFFLINE');location.reload()}});"
 page+="</script>"
 page=page.replace("SHOPNAME",shop_name)
 page+=INSTALL_JS
 page+=NOTIF
 page+=OFF
 return page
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
  h+="<button onclick=\"let e=document.getElementById('"+div_id+"');"
  h+="if(e.style.display=='none'){e.style.display='block';"
  h+="this.innerText='Show Less'}else{e.style.display='none';"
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
 sql="SELECT * FROM sales WHERE date=%s ORDER BY id DESC"
 sales=q(sql,(today,))
 t1=t2=0
 rows1=[]
 rows2=[]
 for s in sales:
  qty=int(val(s,'qty') or 0)
  amt=qty*int(val(s,'price') or 0)
  row="<tr><td>"+str(val(s,'time'))+"</td>"
  row+="<td>"+str(val(s,'item'))+"</td>"
  row+="<td>"+str(qty)+"</td>"
  row+="<td>UGX "+fmt(amt)+"</td>"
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
 page+="<div class=card>"+BIG_LOGO+CLOCK
 page+="<p style='text-align:center'>Today: "+today+"</p>"
 page+="<div style='background:linear-gradient(135deg,#07113d,#2a0a4a);"
 page+="color:white;border-radius:20px;padding:16px;text-align:center;"
 page+="box-shadow:0 15px 30px rgba(0,0,0,.3)'>"
 page+="Shop 1: <b style='color:#FFD700'>UGX "+fmt(t1)+"</b><br>"
 page+="Shop 2: <b style='color:#FFD700'>UGX "+fmt(t2)+"</b><br>"
 page+="<span style='font-size:20px'>Grand: "
 page+="<b style='color:#FFD700'>UGX "+fmt(t1+t2)+"</b></span></div>"
 page+=shop_list_html("SHOP 1 List",rows1,"more1")
 page+=shop_list_html("SHOP 2 List",rows2,"more2")
 page+="<div style='background:linear-gradient(135deg,#FFF8E7,#FFEFC2);"
 page+="border-radius:20px;padding:16px;text-align:center;margin:16px 0'>"
 page+="<b>ORDERS</b><br>Made: UGX "+fmt(ot)
 page+=" | Paid: UGX "+fmt(op)
 page+=" | <b style='color:#d32f2f'>Balance: UGX "+fmt(ob)+"</b>"
 page+="<a href=/orders style='"+GOLD_BTN+"'>Open Orders</a></div>"
 page+="<div style='background:linear-gradient(135deg,#e8fff2,#c9f7dc);"
 page+="border-radius:20px;padding:16px;text-align:center;margin:16px 0'>"
 page+="<b>CREDITS</b><br>Total Credits: <b>UGX "+fmt(ct)+"</b>"
 page+="<a href=/credits style='"+GOLD_BTN+"'>Open Credits</a></div>"
 page+="<p style='text-align:center'><a href=/logout>Logout</a></p></div>"
 page+=INSTALL_JS
 page+=NOTIF
 page+=OFF
 return page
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
  month_total+=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
 from collections import OrderedDict
 by_date=OrderedDict()
 for s in sales:
  by_date.setdefault(str(val(s,'date')),[]).append(s)
 page=header(short+" RECORDS")+topbar("ADMIN")+NET
 page+="<div class=card>"+SMALL_LOGO
 page+="<h2>"+short+" - "+shop_filter+" Records</h2>"
 page+="<div style='background:linear-gradient(135deg,#07113d,#2a0a4a);"
 page+="color:white;border-radius:20px;padding:16px;text-align:center'>"
 page+="<b style='color:#FFD700'>MONTHLY REPORT - LIVE</b><br>"
 page+=mname+"<br>S1: UGX "+fmt(mt1)+" | S2: UGX "+fmt(mt2)+"<br>"
 page+="<span style='font-size:20px'>Grand: "
 page+="<b style='color:#FFD700'>UGX "+fmt(mtotal)+"</b></span><br>"
 page+="<small>Updates every sale, all month</small></div>"
 page+="<textarea id='report' style='height:150px'>"+text+"</textarea>"
 page+="<a href='"+wa+"' target='_blank' "
 page+="style='display:block;text-align:center;background:#25D366;"
 page+="color:white;font-weight:900;padding:15px;border-radius:16px;"
 page+="text-decoration:none;margin:10px 0'>Send Report To WhatsApp</a>"
 page+="<form method=POST action=/email-report>"
 page+="<input type=hidden name=month value='current'>"
 page+="<button>Send Report To Email</button></form>"
 page+="<button onclick=\"let t=document.getElementById('report');"
 page+="t.select();document.execCommand('copy');alert('Copied')\" "
 page+="style='background:#1ABC9C'>Copy Report</button>"
 page+="<p style='text-align:center'><b>"+short
 page+=" TOTAL THIS MONTH: UGX "+fmt(month_total)+"</b></p>"
 page+="<h3>Daily Totals</h3>"
 if not by_date:
  page+="<p style='text-align:center'>No records this month</p>"
 for d,items in by_date.items():
  day_total=0
  for s in items:
   day_total+=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
  page+="<div style='display:flex;justify-content:space-between;"
  page+="background:#FFF3CD;padding:11px;border-radius:12px;margin:6px 0'>"
  page+="<span>"+d+"</span><b>UGX "+fmt(day_total)+"</b></div>"
 for d,items in by_date.items():
  day_total=0
  for s in items:
   day_total+=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
  page+="<h3 style='background:linear-gradient(135deg,#16247c,#07113d);"
  page+="color:#FFD700;padding:11px;border-radius:12px'>"
  page+=d+" - DAILY TOTAL: UGX "+fmt(day_total)+"</h3>"
  page+="<div class=wrap><table><tr><th>Time</th>"
  page+="<th>Item</th><th>Qty</th><th>Total</th></tr>"
  for s in items:
   amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
   page+="<tr><td>"+str(val(s,'time'))+"</td>"
   page+="<td>"+str(val(s,'item'))+"</td>"
   page+="<td>"+str(val(s,'qty'))+"</td>"
   page+="<td>UGX "+fmt(amt)+"</td></tr>"
  page+="</table></div>"
 page+="<p style='text-align:center'><a href=/admin>Back Home</a></p></div>"
 page+=INSTALL_JS
 page+=OFF
 return page
def order_form(customer):
 p="<form method=POST action=/orders>"
 p+="<input type=hidden name=customer value='"+customer+"'>"
 p+="<div id='types'>"
 p+="<div style='border:1px solid #e3e8ff;padding:12px;"
 p+="border-radius:16px;margin:8px 0;background:#fbfcff'>"
 p+="<b>Type 1</b>"
 p+="<input name=item placeholder='Type name' required>"
 p+="<input name=qty type=number placeholder='How many pieces' required>"
 p+="<input name=price type=number placeholder='Price per piece' required>"
 p+="</div></div>"
 p+="<button type=button onclick='addType()' "
 p+="style='background:linear-gradient(135deg,#FFE873,#FFD700);color:#07113d'>"
 p+="+ Add Another Type</button>"
 p+="<input name=paid type=number "
 p+="placeholder='Paid now (0 if not paid)' value='0'>"
 p+="<button>+ Save Order</button></form>"
 p+="<script>let tc=1;function addType(){tc++;"
 p+="let d=document.createElement('div');"
 p+="d.style='border:1px solid #e3e8ff;padding:12px;"
 p+="border-radius:16px;margin:8px 0;background:#fbfcff';"
 p+="d.innerHTML='<b>Type '+tc+'</b>"
 p+="<input name=item placeholder=\"Type name\">"
 p+="<input name=qty type=number placeholder=\"How many pieces\">"
 p+="<input name=price type=number placeholder=\"Price per piece\">';"
 p+="document.getElementById('types').appendChild(d);}</script>"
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
   return redirect("/customer/"+u(customer))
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
   sql="INSERT INTO orders (customer,item,qty,price,total,paid,"
   sql+="balance,status,shop,date,time,group_id) "
   sql+="VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
   q(sql,(customer,item,qty,price,total,paid,balance,status,"ADMIN",
    now.strftime("%Y-%m-%d"),now.strftime("%H:%M"),gid))
  return redirect("/customer/"+u(customer))
 names=[]
 for r in q("SELECT * FROM customers ORDER BY name"):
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
  bal=sum(int(val(o,'balance') or 0) for o in ao if str(val(o,'customer'))==n)
  rows+="<tr><td><a href='/customer/"+u(n)+"'>"+n+"</a></td>"
  rows+="<td><b>UGX "+fmt(bal)+"</b></td>"
  rows+="<td><a href='/customer/"+u(n)+"'>Open</a></td>"
  rows+="<td><a class=del href='/customer-delete/"+u(n)+"' "
  rows+="onclick=\"return confirm('Delete "+n+" and all orders?')\">Delete</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=4>No customers yet</td></tr>"
 page=header("ORDERS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card>"+SMALL_LOGO+CLOCK+"<h2>ORDERS - ADMIN ONLY</h2>"
 page+="<p style='text-align:center'><b>Made: UGX "+fmt(to)+"</b><br>"
 page+="<b>Paid: UGX "+fmt(tp)+"</b><br>"
 page+="<b style='color:#d32f2f'>Balance: UGX "+fmt(tb)+"</b></p>"
 page+="<a href=/credits style='"+GOLD_BTN+"'>Open Credits</a>"
 page+="<h3>Add New Customer</h3>"
 page+="<form method=POST action=/orders>"
 page+="<input name=new_customer placeholder='New customer name' required>"
 page+="<button>+ Add Customer</button></form>"
 page+="<h3>Saved Customers</h3>"
 page+="<div class=wrap><table><tr><th>Customer</th>"
 page+="<th>Balance</th><th></th><th></th></tr>"+rows+"</table></div>"
 page+="<p style='text-align:center'><a href=/admin>Back Home</a></p></div>"
 page+=INSTALL_JS
 page+=OFF
 return page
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
 page+="<p style='text-align:center'><b>Total: UGX "+fmt(total)+"</b><br>"
 page+="<b>Paid: UGX "+fmt(paid)+"</b><br>"
 page+="<b style='color:#d32f2f;font-size:20px'>TOTAL BALANCE: UGX "
 page+=fmt(balance)+"</b></p>"+CLOCK
 page+="<h3>Add Payment</h3>"
 page+="<form method=POST action='/customer-pay/"+u(name)+"'>"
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
  st="PAID" if gb<=0 else ("PARTIAL" if gp>0 else "NOT PAID")
  d=str(val(items[0],'date'))
  page+="<div style='border:2px solid #16247c;border-radius:18px;"
  page+="padding:13px;margin:12px 0;background:rgba(255,255,255,.65)'>"
  page+="<b>ORDER "+str(num)+" - "+d+" - "+st+"</b> "
  page+="<a class=del href='/order-group-delete/"+gid
  page+="?customer="+u(name)+"'>Delete</a>"
  page+="<div class=wrap><table><tr><th>Type</th><th>Pieces</th>"
  page+="<th>Price</th><th>Total</th></tr>"
  ct+="\nORDER "+str(num)+" - "+d+"\n"
  for o in items:
   page+="<tr><td>"+str(val(o,'item'))+"</td>"
   page+="<td>"+str(val(o,'qty'))+"</td>"
   page+="<td>"+fmt(val(o,'price'))+"</td>"
   page+="<td>UGX "+fmt(val(o,'total'))+"</td></tr>"
   ct+=str(val(o,'item'))+" - "+str(val(o,'qty'))
   ct+=" x "+fmt(val(o,'price'))+" = "+fmt(val(o,'total'))+"\n"
  page+="</table></div>"
  page+="<p><b>Order Total: UGX "+fmt(gt)+"</b><br>"
  page+="Paid: UGX "+fmt(gp)+"<br>"
  page+="<b style='color:#d32f2f'>Order Balance: UGX "+fmt(gb)+"</b></p></div>"
  ct+="Order Total: "+fmt(gt)+" | Paid: "+fmt(gp)+" | Balance: "+fmt(gb)+"\n"
 if not groups:
  page+="<p style='text-align:center'>No orders yet</p>"
 ct+="\nTOTAL BALANCE: "+fmt(balance)+"\n---\n"
 ct+="Thank you, Heaven Classic Fashions International"
 page+="<h3>Copy To WhatsApp</h3>"
 page+="<textarea id='hcf-copy' style='height:160px'>"+ct+"</textarea>"
 page+="<button onclick=\"let t=document.getElementById('hcf-copy');"
 page+="t.select();document.execCommand('copy');alert('Copied')\" "
 page+="style='background:#1ABC9C'>Copy All</button>"
 page+="<h3>Add New Order For "+name+"</h3>"+order_form(name)
 page+="<p style='text-align:center'><a href=/orders>Back To Customers</a>"
 page+=" | <a href=/admin>Home</a></p></div>"
 page+=INSTALL_JS
 page+=OFF
 return page
@app.route("/customer-pay/<name>",methods=["POST"])
def customer_pay(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 left=clean_num(request.form.get("amount","0"),0)
 sql="SELECT * FROM orders WHERE customer=%s AND balance>0 ORDER BY id ASC"
 for o in q(sql,(name,)):
  if left<=0:
   break
  bal=int(val(o,'balance') or 0)
  pay=min(left,bal)
  left-=pay
  np=int(val(o,'paid') or 0)+pay
  nb=bal-pay
  st="PAID" if nb<=0 else "PARTIAL"
  q("UPDATE orders SET paid=%s,balance=%s,status=%s WHERE id=%s",
    (np,nb,st,val(o,'id')))
 return redirect("/customer/"+u(name))
@app.route("/customer-delete/<name>")
def customer_delete(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM orders WHERE customer=%s",(name,))
 q("DELETE FROM customers WHERE name=%s",(name,))
 return redirect("/orders")
@app.route("/order-group-delete/<gid>")
def order_group_delete(gid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 name=request.args.get("customer","")
 if gid.startswith("old-"):
  q("DELETE FROM orders WHERE id=%s",(gid[4:],))
 else:
  q("DELETE FROM orders WHERE group_id=%s",(gid,))
 return redirect("/customer/"+u(name) if name else "/orders")
@app.route("/credits",methods=["GET","POST"])
def credits():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 if request.method=="POST":
  customer=request.form.get("customer","").strip()
  amount=clean_num(request.form.get("amount","0"),0)
  note=request.form.get("note","").strip()
  if customer and amount>0:
   now=kampala_now()
   sql="INSERT INTO credits (customer,amount,note,date,time) "
   sql+="VALUES (%s,%s,%s,%s,%s)"
   q(sql,(customer,amount,note,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/credits")
 cr=q("SELECT * FROM credits ORDER BY id DESC")
 pays=q("SELECT * FROM credit_payments ORDER BY id DESC")
 total=sum(int(val(c,'amount') or 0) for c in cr)
 page=header("CREDITS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card>"+SMALL_LOGO+CLOCK+"<h2>CREDITS - ADMIN ONLY</h2>"
 page+="<p style='text-align:center'>"
 page+="<b style='color:#d32f2f;font-size:20px'>TOTAL CREDITS: UGX "
 page+=fmt(total)+"</b></p>"
 page+="<a href=/orders style='"+GOLD_BTN+"'>Open Orders</a>"
 page+="<h3>Add Credit</h3><form method=POST>"
 page+="<input name=customer placeholder='Customer name' required>"
 page+="<input name=amount type=number placeholder='Credit amount UGX' required>"
 page+="<input name=note placeholder='Reason / Note'>"
 page+="<button>+ Add Credit</button></form><h3>All Credits</h3>"
 if not cr:
  page+="<p style='text-align:center'>No credits yet</p>"
 for c in cr:
  cid=val(c,'id')
  my=[p for p in pays if val(p,'credit_id')==cid]
  paid_total=sum(int(val(p,'amount') or 0) for p in my)
  page+="<div style='border:2px solid #1ABC9C;border-radius:18px;"
  page+="padding:13px;margin:12px 0;background:rgba(255,255,255,.65)'>"
  page+="<b>"+str(val(c,'customer'))+"</b> "
  page+="<a class=del href=/credit-delete/"+str(cid)+">Delete</a><br>"
  page+="<small>Credit taken: "+str(val(c,'date'))+" "+str(val(c,'time'))+"</small><br>"
  page+="<b style='font-size:18px'>Balance: UGX "+fmt(val(c,'amount'))+"</b><br>"
  page+="Paid so far: <b>UGX "+fmt(paid_total)+"</b><br>"
  page+=str(val(c,'note'))+"<br>"
  page+="<form method=POST action=/credit-reduce/"+str(cid)+">"
  page+="<input name=amount type=number placeholder='Amount paid now'>"
  page+="<button style='background:#1ABC9C'>Subtract From Credit</button>"
  page+="</form>"
  page+="<b>Payment Records:</b><br>"
  if not my:
   page+="<small>No payment yet</small>"
  for p in my:
   page+="<div style='display:flex;justify-content:space-between;"
   page+="background:#e8fff2;padding:8px;border-radius:10px;margin:5px 0'>"
   page+="<span>"+str(val(p,'date'))+" "+str(val(p,'time'))+"</span>"
   page+="<b>UGX "+fmt(val(p,'amount'))+"</b></div>"
  page+="</div>"
 page+="<p style='text-align:center'><a href=/admin>Back Home</a></p></div>"
 page+=INSTALL_JS
 page+=OFF
 return page
@app.route("/credit-delete/<int:cid>")
def credit_delete(cid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM credit_payments WHERE credit_id=%s",(cid,))
 q("DELETE FROM credits WHERE id=%s",(cid,))
 return redirect("/credits")
@app.route("/credit-reduce/<int:cid>",methods=["POST"])
def credit_reduce(cid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 amount=clean_num(request.form.get("amount","0"),0)
 rows=q("SELECT * FROM credits WHERE id=%s",(cid,))
 if rows and amount>0:
  bal=int(val(rows[0],'amount') or 0)
  pay=min(amount,bal)
  if pay>0:
   now=kampala_now()
   q("INSERT INTO credit_payments "
     "(credit_id,customer,amount,date,time) "
     "VALUES (%s,%s,%s,%s,%s)",
     (cid,val(rows[0],'customer'),pay,
      now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
   left=bal-pay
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
  recv=request.form.get("receiver","ALL") if me=="ADMIN" else "ADMIN"
  sql="INSERT INTO messages (sender,receiver,message,date,time) "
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
  sql+="OR receiver=%s OR receiver='ALL' ORDER BY id DESC"
  all_msgs=q(sql,(me,me))
 for m in all_msgs:
  if not q("SELECT * FROM reads WHERE msg_id=%s AND reader=%s",(val(m,'id'),me)):
   q("INSERT INTO reads (msg_id,reader) VALUES (%s,%s)",(val(m,'id'),me))
 def show_msg(m,hidden=False):
  txt=str(val(m,'message'))
  sender=str(val(m,'sender'))
  mine=(sender==me)
  align="margin-left:auto;background:linear-gradient(135deg,#dcf8c6,#b9f2c8)" if mine else "margin-right:auto;background:rgba(255,255,255,.92)"
  style="display:none;" if hidden else ""
  cls="msg hcf-msg-item" if hidden else "msg"
  h="<div class='"+cls+"' style='"+style+align
  h+=";position:relative;max-width:82%;padding:11px 13px;border-radius:18px;"
  h+="margin-top:10px;margin-bottom:10px;box-shadow:0 6px 16px rgba(0,0,0,.14);"
  h+="word-wrap:break-word'>"
  if mine or me=="ADMIN":
   h+="<a href=/message-delete/"+str(val(m,'id'))
   h+=" onclick=\"return confirm('Delete this message?')\" title='Delete' "
   h+="style='position:absolute;top:-4px;right:-4px;width:13px;height:13px;"
   h+="border-radius:50%;background:red;border:2px solid white;"
   h+="box-shadow:0 2px 6px rgba(0,0,0,.35);display:block'></a>"
  h+="<b style='color:#07113d'>"+sender+"</b><br>"
  if txt.startswith("VOICE:"):
   h+="<audio controls src='"+txt[6:]+"' style='width:230px;max-width:100%'></audio>"
  else:
   safe=txt.replace("'","")
   h+="<span style='font-size:16px'>"+txt+"</span>"
   if mine:
    h+=" <span onclick=\"editMsg("+str(val(m,'id'))+",'"+safe+"')\" "
    h+="style='font-size:10px;color:#777;cursor:pointer;text-decoration:underline'>edit</span>"
  h+="<br><small style='color:#777;float:right'>"+str(val(m,'date'))
  h+=" "+str(val(m,'time'))+"</small><div style='clear:both'></div></div>"
  return h
 html=""
 if all_msgs:
  html+=show_msg(all_msgs[0])
  for m in all_msgs[1:]:
   html+=show_msg(m,hidden=True)
  if len(all_msgs)>1:
   html+="<button onclick=\"document.querySelectorAll('.hcf-msg-item')"
   html+=".forEach(e=>e.style.display='block');this.style.display='none'\" "
   html+="style='"+SMALL_BTN+"'>Show More</button>"
 if html=="":
  html="<p style='text-align:center'>No messages yet</p>"
 page=header("MESSAGES")+NET
 page+="<div class=card>"+SMALL_LOGO+CLOCK
 page+="<h2 style='margin:4px 0 12px'>Messages</h2>"
 page+="<div id='recBar' style='display:none;align-items:center;gap:10px;"
 page+="background:#fff;padding:10px 14px;border-radius:28px;"
 page+="box-shadow:0 10px 25px rgba(0,0,0,.16);margin-bottom:8px'>"
 page+="<span id='trashBtn' style='font-size:24px;cursor:pointer'>🗑️</span>"
 page+="<span style='color:red;font-weight:900'>●</span>"
 page+="<span id='recTime' style='flex:1;font-weight:bold'>0:00</span>"
 page+="<span id='lockInfo' style='font-size:12px;color:#777'>"
 page+="◀ slide to trash &nbsp; ▲ slide to lock 🔒</span>"
 page+="<span id='stopBtn' style='display:none;background:#25D366;color:white;"
 page+="width:42px;height:42px;border-radius:50%;text-align:center;"
 page+="line-height:42px;cursor:pointer;font-size:18px'>➤</span></div>"
 page+="<form id='msgForm' method=POST style='display:flex;align-items:flex-end;"
 page+="gap:6px;background:rgba(255,255,255,.92);padding:8px;border-radius:28px;"
 page+="box-shadow:0 10px 25px rgba(0,0,0,.16);border:1px solid #e6eaff'>"
 page+="<input type=hidden id=audio_data name=audio_data value=''>"
 if me=="ADMIN":
  page+="<select name=receiver style='width:62px;flex:0 0 62px;padding:8px 2px;"
  page+="margin:0;border-radius:99px;background:#FFF3CD;font-weight:900;"
  page+="font-size:12px;text-align:center'>"
  page+="<option value='ALL'>ALL</option><option value='Shop 1'>S1</option>"
  page+="<option value='Shop 2'>S2</option></select>"
 page+="<textarea id='msgText' name=message rows='1' placeholder='Message' "
 page+="oninput=\"this.style.height='auto';"
 page+="this.style.height=Math.min(this.scrollHeight,120)+'px'\" "
 page+="style='flex:1;min-width:0;border:none;outline:none;background:#f0f2f5;"
 page+="padding:12px 14px;border-radius:22px;margin:0;resize:none;"
 page+="font-size:16px;max-height:120px'></textarea>"
 page+="<span id='micBtn' title='Hold to record' style='width:46px;height:46px;"
 page+="flex:0 0 46px;border-radius:50%;background:#25D366;color:white;"
 page+="font-size:22px;text-align:center;line-height:46px;cursor:pointer;"
 page+="touch-action:none;user-select:none;-webkit-user-select:none;"
 page+="box-shadow:0 8px 18px rgba(37,211,102,.45)'>🎤</span>"
 page+="<button id='sendBtn' title='Send' style='display:none;width:46px;"
 page+="height:46px;flex:0 0 46px;border-radius:50%;background:#25D366;"
 page+="color:white;font-size:20px;padding:0;margin:0;"
 page+="box-shadow:0 8px 18px rgba(37,211,102,.45)'>➤</button></form>"
 page+="<p style='text-align:center;font-size:11px;color:#555'>"
 page+="Hold 🎤 to record, slide ◀ trash, slide ▲ lock, release to send</p>"
 page+="<script>"
 page+="function editMsg(id,old){let n=prompt('Edit message',old);"
 page+="if(!n||n==old)return;let f=document.createElement('form');"
 page+="f.method='POST';f.action='/message-edit/'+id;"
 page+="let i=document.createElement('input');i.name='message';i.value=n;"
 page+="f.appendChild(i);document.body.appendChild(f);f.submit()}"
 page+="let txt=document.getElementById('msgText');"
 page+="let mic=document.getElementById('micBtn');"
 page+="let send=document.getElementById('sendBtn');"
 page+="txt.addEventListener('input',function(){"
 page+="if(this.value.trim()){mic.style.display='none';send.style.display='block'}"
 page+="else{mic.style.display='block';send.style.display='none'}});"
 page+="let rec=null,chunks=[],stream=null,startX=0,startY=0,locked=false;"
 page+="let cancelled=false,recording=false,timer=null,sec=0;"
 page+="let bar=document.getElementById('recBar');"
 page+="let timeEl=document.getElementById('recTime');"
 page+="function showBar(){bar.style.display='flex';sec=0;timeEl.innerText='0:00';"
 page+="timer=setInterval(function(){sec++;"
 page+="timeEl.innerText=Math.floor(sec/60)+':'+String(sec%60).padStart(2,'0')},1000)}"
 page+="function hideBar(){bar.style.display='none';clearInterval(timer);"
 page+="document.getElementById('stopBtn').style.display='none';"
 page+="document.getElementById('lockInfo').innerText='◀ slide to trash  ▲ slide to lock 🔒'}"
 page+="async function startRec(e){if(recording)return;"
 page+="startX=e.clientX;startY=e.clientY;locked=false;cancelled=false;"
 page+="try{stream=await navigator.mediaDevices.getUserMedia({audio:true})}"
 page+="catch(err){alert('Allow mic');return}"
 page+="rec=new MediaRecorder(stream);chunks=[];"
 page+="rec.ondataavailable=ev=>chunks.push(ev.data);"
 page+="rec.onstop=function(){stream.getTracks().forEach(t=>t.stop());"
 page+="recording=false;hideBar();mic.innerText='🎤';"
 page+="if(cancelled||!chunks.length)return;"
 page+="let blob=new Blob(chunks,{type:'audio/webm'});let r=new FileReader();"
 page+="r.onload=function(){document.getElementById('audio_data').value=r.result;"
 page+="document.getElementById('msgForm').submit()};r.readAsDataURL(blob)};"
 page+="rec.start();recording=true;mic.innerText='🔴';showBar()}"
 page+="function moveRec(e){if(!recording||locked)return;"
 page+="let dx=e.clientX-startX;let dy=e.clientY-startY;"
 page+="if(dx<-70){cancelled=true;"
 page+="document.getElementById('lockInfo').innerText='🗑️ Release to trash'}"
 page+="else if(dy<-70){locked=true;"
 page+="document.getElementById('lockInfo').innerText='🔒 Locked';"
 page+="document.getElementById('stopBtn').style.display='block'}"
 page+="else{cancelled=false;"
 page+="document.getElementById('lockInfo').innerText='◀ slide to trash  ▲ slide to lock 🔒'}}"
 page+="function endRec(){if(!recording||locked)return;"
 page+="if(rec&&rec.state!='inactive')rec.stop()}"
 page+="mic.addEventListener('pointerdown',function(e){e.preventDefault();"
 page+="mic.setPointerCapture(e.pointerId);startRec(e)});"
 page+="mic.addEventListener('pointermove',moveRec);"
 page+="mic.addEventListener('pointerup',endRec);"
 page+="mic.addEventListener('pointercancel',endRec);"
 page+="document.getElementById('trashBtn').addEventListener('click',function(){"
 page+="cancelled=true;locked=false;if(rec&&rec.state!='inactive')rec.stop()});"
 page+="document.getElementById('stopBtn').addEventListener('click',function(){"
 page+="cancelled=false;locked=false;if(rec&&rec.state!='inactive')rec.stop()});"
 page+="</script>"
 page+="<div style='margin-top:14px'>"+html+"</div>"
 back="/admin" if me=="ADMIN" else "/shop"
 page+="<p style='text-align:center'><a href="+back+">Back</a> | "
 page+="<a href=/logout>Logout</a></p></div>"
 page+="<script>setTimeout(function(){location.reload()},300000)</script>"
 page+=INSTALL_JS
 page+=OFF
 return page
with app.app_context():
 init_db()
if __name__=="__main__":
 port=int(os.environ.get("PORT",5000))
 app.run(host="0.0.0.0",port=port)
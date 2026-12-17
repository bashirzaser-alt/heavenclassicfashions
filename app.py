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
DOWNLOAD_BTN=""
def nav_bar():
 s=("flex:1;text-align:center;padding:11px 0;font-weight:900;color:#07113d;"
 "text-decoration:none;border-radius:99px;background:linear-gradient(135deg,#FFE873,#FFD700);"
 "box-shadow:0 4px 0 #9a6b00,0 8px 20px rgba(255,190,0,.35)")
 h="<div style='display:flex;gap:8px;max-width:760px;margin:12px auto;padding:8px;"
 h+="background:rgba(255,255,255,.16);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.35);border-radius:99px'>"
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
radial-gradient(circle at 12% 8%,rgba(255,215,0,.55),transparent 28%),
radial-gradient(circle at 88% 18%,rgba(0,229,255,.45),transparent 30%),
radial-gradient(circle at 50% 95%,rgba(147,51,234,.5),transparent 35%),
linear-gradient(145deg,#03071f 0%,#07113d 38%,#13206b 68%,#2a0a4a 100%);
background-attachment:fixed}}
body:before{{content:'';position:fixed;inset:0;pointer-events:none;opacity:.35;
background-image:linear-gradient(rgba(255,255,255,.14) 1px,transparent 1px),
linear-gradient(90deg,rgba(255,255,255,.14) 1px,transparent 1px);
background-size:52px 52px;mask-image:linear-gradient(to bottom,black,transparent 75%)}}
.card{{position:relative;background:rgba(255,255,255,.94);backdrop-filter:blur(18px);
max-width:760px;margin:auto;padding:20px;border-radius:26px;
border:1px solid rgba(255,255,255,.7);
box-shadow:0 25px 60px rgba(0,0,0,.45),inset 0 1px 0 #fff}}
h2,h3{{text-align:center;color:#07113d;letter-spacing:.4px}}
input,select,textarea{{width:100%;padding:13px;margin:7px 0;border:1px solid #d8def5;
border-radius:14px;font-size:16px;background:#fbfcff;outline:none}}
input:focus,textarea:focus{{border-color:#FFD700;box-shadow:0 0 0 3px rgba(255,215,0,.35)}}
button{{width:100%;padding:14px;margin:8px 0;border:none;border-radius:16px;
background:linear-gradient(135deg,#16247c,#07113d);color:white;font-weight:900;
font-size:16px;cursor:pointer;box-shadow:0 10px 22px rgba(7,17,61,.3)}}
button:active,a:active{{transform:translateY(3px)}}
table{{width:100%;border-collapse:collapse}}
th,td{{padding:9px;border-bottom:1px solid #edf0ff;text-align:left}}
th{{background:linear-gradient(135deg,#16247c,#07113d);color:#FFD700}}
.wrap{{overflow-x:auto;border-radius:14px}}
.del{{color:#d32f2f;font-weight:bold;text-decoration:none}}
.topbar{{position:relative;max-width:760px;margin:0 auto 10px;color:white;
padding:13px 16px;border-radius:18px;display:flex;justify-content:space-between;
align-items:center;font-size:12px;font-weight:800;letter-spacing:.5px;
background:rgba(255,255,255,.14);backdrop-filter:blur(14px);
border:1px solid rgba(255,255,255,.35)}}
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
 else if(/android/.test(ua)){alert('Android: tap Chrome menu ⋮ top right, tap Install app / Add to Home screen')}
 else{alert('Computer: tap Install icon in Chrome address bar, or menu ⋮ then Install Heaven Classic')}}
window.addEventListener('load',function(){
 if(localStorage.getItem('hcf_install_seen'))return;
 if(window.matchMedia('(display-mode: standalone)').matches)return;
 if(navigator.standalone)return;
 setTimeout(function(){
  if(localStorage.getItem('hcf_install_seen'))return;
  let p=document.createElement('div');
  p.id='hcf-install-pop';
  p.style='position:fixed;left:14px;right:14px;bottom:16px;z-index:999;max-width:520px;margin:auto;background:rgba(7,17,61,.96);color:white;border:1px solid rgba(255,215,0,.7);border-radius:20px;padding:16px;box-shadow:0 20px 45px rgba(0,0,0,.5);backdrop-filter:blur(14px)';
  p.innerHTML="<div style='display:flex;gap:12px;align-items:center'>"
   +"<img src='/icon.svg' style='width:52px;height:52px;border-radius:14px'>"
   +"<div style='flex:1'><b style='color:#FFD700'>Heaven Classic App</b><br>"
   +"<small>Download this app to your home screen?</small></div></div>"
   +"<div style='display:flex;gap:10px;margin-top:14px'>"
   +"<button onclick='hcfCloseInstall()' style='flex:1;background:rgba(255,255,255,.15);box-shadow:none;margin:0'>Not now</button>"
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
def monthly_text(mstr,mname):
 sales=q("SELECT * FROM sales WHERE date LIKE %s ORDER BY date,id",(mstr+"%",))
 total=t1=t2=0
 text="HEAVEN CLASSIC FASHIONS INTERNATIONAL\nMonthly Report - "+mname+"\n\n"
 for s in sales:
  qty=int(val(s,'qty') or 0);price=int(val(s,'price') or 0);amt=qty*price
  total+=amt
  if str(val(s,'shop'))=="Shop 1":
   t1+=amt
  else:
   t2+=amt
  text+=str(val(s,'date'))+" - "+str(val(s,'shop'))+" - "+str(val(s,'item'))
  text+=" - "+str(qty)+" x "+str(price)+" = "+str(amt)+" UGX\n"
 text+="\nShop 1 Total: "+str(t1)+" UGX\nShop 2 Total: "+str(t2)
 text+=" UGX\nGRAND TOTAL: "+str(total)+" UGX"
 return text,total,t1,t2,len(sales)
def email_report(mstr,mname):
 text,total,t1,t2,count=monthly_text(mstr,mname)
 user=os.environ.get("EMAIL_USER","").strip()
 pwd=os.environ.get("EMAIL_PASS","").replace(" ","")
 to=os.environ.get("REPORT_TO","").strip()
 if not user or not pwd or not to:
  return "Email not set in Render"
 msg=MIMEText(text);msg["Subject"]="Heaven Classic Monthly Report - "+mname
 msg["From"]=user;msg["To"]=to
 try:
  with smtplib.SMTP_SSL("smtp.gmail.com",465,timeout=20) as server:
   server.login(user,pwd);server.send_message(msg)
  return "Email sent: "+mname
 except Exception as e:
  return "Email failed: "+str(e)
def auto_email_last_month():
 now=kampala_now();last=now.replace(day=1)-timedelta(days=1)
 mstr=last.strftime("%Y-%m");key="emailed_"+mstr
 if q("SELECT * FROM settings WHERE key=%s",(key,)):
  return
 q("INSERT INTO settings(key,value) VALUES(%s,%s) ON CONFLICT(key) DO NOTHING",(key,"tried"))
 email_report(mstr,last.strftime("%B %Y"))
@app.route("/email-report",methods=["POST"])
def email_report_route():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 now=kampala_now()
 d=now.replace(day=1)-timedelta(days=1) if request.form.get("month")=="last" else now
 result=email_report(d.strftime("%Y-%m"),d.strftime("%B %Y"))
 page=header("EMAIL REPORT")+topbar("ADMIN")+NET
 page+="<div class=card>"+BIG_LOGO+"<h2>Monthly Report Email</h2>"
 page+="<p style='text-align:center'><b>"+result+"</b></p>"
 page+="<p style='text-align:center'><a href=/admin>Back Home</a></p></div>"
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
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN' AND id NOT IN (SELECT msg_id FROM reads WHERE reader='ADMIN') ORDER BY id DESC LIMIT 1")
 else:
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=%s OR receiver='ALL') AND id NOT IN (SELECT msg_id FROM reads WHERE reader=%s) ORDER BY id DESC LIMIT 1",(me,me))
 if not msgs:
  return "<div style='text-align:center;background:rgba(255,255,255,.9);padding:10px;border-radius:14px;margin:10px 0'>No new messages</div>"
 txt=str(val(msgs[0],'message'))[:80]
 if txt.startswith("VOICE:"):
  txt="Voice message"
 return ("<a href=/messages style='display:block;text-align:center;background:#fff3cd;padding:12px;border-radius:14px;margin:10px 0;text-decoration:none;color:#000'>"
 "<b>You have a message!</b><br>"+txt+"<br><small>Tap to open Messages</small></a>")
@app.route("/shop",methods=["GET","POST"])
def shop():
 if "shop" not in session:
  return redirect("/")
 if session.get("shop")=="ADMIN":
  return redirect("/admin")
 shop_name=session.get("shop");today=kampala_now().strftime("%Y-%m-%d")
 if request.method=="POST":
  item=request.form.get("item","").strip()
  qty=clean_num(request.form.get("qty","1"),1);price=clean_num(request.form.get("price","0"),0)
  if not item or price<=0 or qty<=0:
   return redirect("/shop")
  tm=kampala_now().strftime("%H:%M")
  cid=shop_name+"-"+today+"-"+tm+"-"+item+"-"+str(qty)+"-"+str(price)+"-"+str(datetime.now().timestamp())
  q("INSERT INTO sales (shop,item,qty,price,date,time,client_id) VALUES (%s,%s,%s,%s,%s,%s,%s)",(shop_name,item,qty,price,today,tm,cid))
  return redirect("/shop")
 sales=q("SELECT * FROM sales WHERE shop=%s AND date=%s ORDER BY id DESC",(shop_name,today))
 total=0;rows=""
 for s in sales:
  qty=int(val(s,'qty') or 0);amt=qty*int(val(s,'price') or 0);total+=amt
  rows+="<tr><td>"+str(val(s,'time'))+"</td><td>"+str(val(s,'item'))+"</td><td>"+str(qty)+"</td><td>UGX "+str(amt)+"</td><td><a class=del href=/delete/"+str(val(s,'id'))+">Delete</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=5>No sales yet</td></tr>"
 page=header(shop_name)+topbar(shop_name)+NET+bell_box(shop_name)
 page+="<div class=card>"+SMALL_LOGO+"<h2>"+shop_name+"</h2><p style='text-align:center'>"+today+"</p>"
 page+="<p style='text-align:center'><b>Today: UGX "+str(total)+"</b></p>"
 page+="<form id=hcf-sale-form method=POST><input id=hcf-item name=item placeholder='Item name' required>"
 page+="<input id=hcf-qty name=qty type=number placeholder='Qty' required>"
 page+="<input id=hcf-price name=price type=number placeholder='Price UGX' required>"
 page+="<button>+ Add Sale</button></form><h3>What You Sold Today</h3>"
 page+="<div class=wrap><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"+rows+"</table></div>"
 page+="<p style='text-align:center'><a href=/messages>Messages</a> | <a href=/logout>Logout</a></p></div>"
 page+="<script>document.getElementById('hcf-sale-form').addEventListener('submit',function(e){if(!navigator.onLine){e.preventDefault();"
 page+="let item=document.getElementById('hcf-item').value.trim();let qty=parseInt(document.getElementById('hcf-qty').value||1);"
 page+="let price=parseInt(document.getElementById('hcf-price').value||0);if(!item||!price){alert('Enter item and price');return}"
 page+="let now=new Date();let sale={shop:'SHOPNAME',item:item,qty:qty,price:price,date:now.toISOString().slice(0,10),"
 page+="time:now.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}),client_id:'offline-'+Date.now()};"
 page+="let p=hcfGet();p.push(sale);hcfSet(p);alert('Saved OFFLINE');location.reload()}});</script>"
 return page.replace("SHOPNAME",shop_name)+INSTALL_JS+NOTIF+OFF
@app.route("/delete/<int:sale_id>")
def delete_sale(sale_id):
 if "shop" not in session:
  return redirect("/")
 q("DELETE FROM sales WHERE id=%s",(sale_id,))
 return redirect("/admin" if session.get("shop")=="ADMIN" else "/shop")
@app.route("/logout")
def logout():
 session.clear();return redirect("/")
def shop_list_html(title,rows_list,div_id):
 if not rows_list:
  return "<h3>"+title+"</h3><div class=wrap><table><tr><td>No sales yet</td></tr></table></div>"
 first="".join(rows_list[:5]);rest="".join(rows_list[5:])
 h="<h3>"+title+"</h3><div class=wrap><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"+first+"</table></div>"
 if rest:
  h+="<div id='"+div_id+"' style='display:none'><div class=wrap><table>"+rest+"</table></div></div>"
  h+="<button onclick=\"let e=document.getElementById('"+div_id+"');if(e.style.display=='none'){e.style.display='block';this.innerText='Show Less'}else{e.style.display='none';this.innerText='Show More'}\" style='"+SMALL_BTN+"'>Show More</button>"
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
 t1=t2=0;rows1=[];rows2=[]
 for s in sales:
  qty=int(val(s,'qty') or 0);amt=qty*int(val(s,'price') or 0)
  row="<tr><td>"+str(val(s,'time'))+"</td><td>"+str(val(s,'item'))+"</td><td>"+str(qty)+"</td><td>UGX "+str(amt)+"</td><td><a class=del href=/delete/"+str(val(s,'id'))+">Delete</a></td></tr>"
  if str(val(s,'shop'))=="Shop 1":
   t1+=amt;rows1.append(row)
  else:
   t2+=amt;rows2.append(row)
 ao=q("SELECT * FROM orders ORDER BY id DESC")
 ot=sum(int(val(o,'total') or 0) for o in ao);op=sum(int(val(o,'paid') or 0) for o in ao);ob=sum(int(val(o,'balance') or 0) for o in ao)
 ct=sum(int(val(c,'amount') or 0) for c in q("SELECT * FROM credits ORDER BY id DESC"))
 page=header("ADMIN")+topbar("ADMIN")+nav_bar()+NET+bell_box("ADMIN")
 page+="<div class=card>"+BIG_LOGO+"<p style='text-align:center'>Today: "+today+"</p>"
 page+="<div style='background:linear-gradient(135deg,#07113d,#2a0a4a);color:white;border-radius:20px;padding:16px;text-align:center;box-shadow:0 15px 30px rgba(0,0,0,.3)'>"
 page+="Shop 1: <b style='color:#FFD700'>UGX "+str(t1)+"</b><br>Shop 2: <b style='color:#FFD700'>UGX "+str(t2)+"</b><br>"
 page+="<span style='font-size:20px'>Grand: <b style='color:#FFD700'>UGX "+str(t1+t2)+"</b></span></div>"
 page+=shop_list_html("SHOP 1 List",rows1,"more1")
 page+=shop_list_html("SHOP 2 List",rows2,"more2")
 page+="<div style='background:linear-gradient(135deg,#FFF8E7,#FFEFC2);border-radius:20px;padding:16px;text-align:center;margin:16px 0'><b>ORDERS</b><br>"
 page+="Made: UGX "+str(ot)+" | Paid: UGX "+str(op)+" | <b style='color:#d32f2f'>Balance: UGX "+str(ob)+"</b>"
 page+="<a href=/orders style='"+GOLD_BTN+"'>Open Orders</a></div>"
 page+="<div style='background:linear-gradient(135deg,#e8fff2,#c9f7dc);border-radius:20px;padding:16px;text-align:center;margin:16px 0'><b>CREDITS</b><br>Total Credits: <b>UGX "+str(ct)+"</b>"
 page+="<a href=/credits style='"+GOLD_BTN+"'>Open Credits</a></div>"
 page+="<p style='text-align:center'><a href=/logout>Logout</a></p></div>"
 return page+INSTALL_JS+NOTIF+OFF
@app.route("/records")
def records():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 shop_filter=request.args.get("shop","Shop 1")
 short="S1" if shop_filter=="Shop 1" else "S2"
 now=kampala_now();mstr=now.strftime("%Y-%m");mname=now.strftime("%B %Y")
 text,mtotal,mt1,mt2,mcount=monthly_text(mstr,mname)
 wa="https://wa.me/?text="+urllib.parse.quote(text)
 one_month_ago=(now-timedelta(days=30)).strftime("%Y-%m-%d")
 sales=q("SELECT * FROM sales WHERE shop=%s AND date>=%s ORDER BY date DESC,id DESC",(shop_filter,one_month_ago))
 month_total=sum(int(val(s,'qty') or 0)*int(val(s,'price') or 0) for s in sales)
 from collections import OrderedDict
 by_date=OrderedDict()
 for s in sales:
  by_date.setdefault(str(val(s,'date')),[]).append(s)
 page=header(short+" RECORDS")+topbar("ADMIN")+NET
 page+="<div class=card>"+SMALL_LOGO+"<h2>"+short+" - "+shop_filter+" Records</h2>"
 page+="<div style='background:linear-gradient(135deg,#07113d,#2a0a4a);color:white;border-radius:20px;padding:16px;text-align:center'>"
 page+="<b style='color:#FFD700'>MONTHLY REPORT - LIVE</b><br>"+mname+"<br>S1: UGX "+str(mt1)+" | S2: UGX "+str(mt2)+"<br>"
 page+="<span style='font-size:20px'>Grand: <b style='color:#FFD700'>UGX "+str(mtotal)+"</b></span><br><small>Updates every sale, all month</small></div>"
 page+="<textarea id='report' style='height:150px'>"+text+"</textarea>"
 page+="<a href='"+wa+"' target='_blank' style='display:block;text-align:center;background:#25D366;color:white;font-weight:900;padding:15px;border-radius:16px;text-decoration:none;margin:10px 0'>Send Report To WhatsApp</a>"
 page+="<form method=POST action=/email-report><input type=hidden name=month value='current'><button>Send Report To Email</button></form>"
 page+="<button onclick=\"let t=document.getElementById('report');t.select();document.execCommand('copy');alert('Copied')\" style='background:#1ABC9C'>Copy Report</button>"
 page+="<p style='text-align:center'><b>"+short+" TOTAL THIS MONTH: UGX "+str(month_total)+"</b></p><h3>Daily Totals</h3>"
 if not by_date:
  page+="<p style='text-align:center'>No records this month</p>"
 for d,items in by_date.items():
  day_total=sum(int(val(s,'qty') or 0)*int(val(s,'price') or 0) for s in items)
  page+="<div style='display:flex;justify-content:space-between;background:linear-gradient(90deg,#FFF8E7,#FFEFC2);padding:11px 13px;border-radius:12px;margin:6px 0'><span>"+d+"</
@app.route("/messages",methods=["GET","POST"])
def messages():
 if "shop" not in session:
  return redirect("/")
 me=session.get("shop")
 if request.method=="POST":
  msg=request.form.get("message","").strip()
  now=kampala_now();d=now.strftime("%Y-%m-%d");tm=now.strftime("%H:%M")
  recv=request.form.get("receiver","ALL") if me=="ADMIN" else "ADMIN"
  sql="INSERT INTO messages (sender,receiver,message,date,time) VALUES (%s,%s,%s,%s,%s)"
  if msg!="":
   q(sql,(me,recv,msg,d,tm))
  aud=request.form.get("audio_data","")
  if aud!="":
   q(sql,(me,recv,"VOICE:"+aud,d,tm))
  return redirect("/messages")
 if me=="ADMIN":
  all_msgs=q("SELECT * FROM messages ORDER BY id DESC")
 else:
  all_msgs=q("SELECT * FROM messages WHERE sender=%s OR receiver=%s OR receiver='ALL' ORDER BY id DESC",(me,me))
 for m in all_msgs:
  if not q("SELECT * FROM reads WHERE msg_id=%s AND reader=%s",(val(m,'id'),me)):
   q("INSERT INTO reads (msg_id,reader) VALUES (%s,%s)",(val(m,'id'),me))
 def show_msg(m,hidden=False):
  txt=str(val(m,'message'));mine=(str(val(m,'sender'))==me)
  align="margin-left:auto;background:linear-gradient(135deg,#dcf8c6,#b9f2c8)" if mine else "margin-right:auto;background:white"
  style="display:none;" if hidden else ""
  cls="msg hcf-msg-item" if hidden else "msg"
  h="<div class='"+cls+"' style='"+style+align+";max-width:82%;padding:11px 13px;border-radius:18px;margin-top:10px;margin-bottom:10px;box-shadow:0 6px 16px rgba(0,0,0,.14);word-wrap:break-word'>"
  h+="<b style='color:#07113d'>"+str(val(m,'sender'))+"</b><br>"
  if txt.startswith("VOICE:"):
   h+="<audio controls src='"+txt[6:]+"' style='width:230px;max-width:100%'></audio>"
  else:
   h+="<span style='font-size:16px'>"+txt+"</span>"
  h+="<br><small style='color:#777;float:right'>"+str(val(m,'date'))+" "+str(val(m,'time'))+"</small><div style='clear:both'></div></div>"
  return h
 html=""
 if all_msgs:
  html+=show_msg(all_msgs[0])
  for m in all_msgs[1:]:
   html+=show_msg(m,hidden=True)
  if len(all_msgs)>1:
   html+="<button onclick=\"document.querySelectorAll('.hcf-msg-item').forEach(e=>e.style.display='block');this.style.display='none'\" style='"+SMALL_BTN+"'>Show More</button>"
 if html=="":
  html="<p style='text-align:center'>No messages yet</p>"
 page=header("MESSAGES")+NET
 page+="<div class=card style='background:linear-gradient(180deg,rgba(255,255,255,.96),rgba(236,240,255,.94))'>"
 page+=SMALL_LOGO+"<h2 style='margin:4px 0 12px'>Messages</h2>"
 page+="<form method=POST style='display:flex;align-items:flex-end;gap:6px;background:white;padding:8px;border-radius:28px;box-shadow:0 10px 25px rgba(0,0,0,.16);border:1px solid #e6eaff'>"
 page+="<span id=micBtn title='Voice' style='font-size:26px;cursor:pointer;padding:6px 2px;line-height:1'>🎤</span>"
 page+="<input type=hidden id=audio_data name=audio_data value=''>"
 if me=="ADMIN":
  page+="<select name=receiver style='width:62px;flex:0 0 62px;padding:8px 2px;margin:0;border-radius:99px;background:#FFF3CD;font-weight:900;font-size:12px;text-align:center'>"
  page+="<option value='ALL'>ALL</option><option value='Shop 1'>S1</option><option value='Shop 2'>S2</option></select>"
 page+="<textarea name=message rows='1' placeholder='Message' oninput=\"this.style.height='auto';this.style.height=Math.min(this.scrollHeight,120)+'px'\" "
 page+="style='flex:1;min-width:0;border:none;outline:none;background:#f0f2f5;padding:12px 14px;border-radius:22px;margin:0;resize:none;font-size:16px;max-height:120px'></textarea>"
 page+="<button title='Send' style='width:46px;height:46px;flex:0 0 46px;border-radius:50%;background:#25D366;color:white;font-size:20px;padding:0;margin:0;box-shadow:0 8px 18px rgba(37,211,102,.45)'>➤</button></form>"
 page+="<div id='hcf-prev' style='display:none;text-align:center;color:#0a7a42;font-weight:bold;margin-top:8px'>🎤 Voice ready, tap ➤</div>"
 page+="<script>let rec=null;let chunks=[];let isRec=false;"
 page+="document.getElementById('micBtn').addEventListener('click',async function(){"
 page+="if(!isRec){try{let stream=await navigator.mediaDevices.getUserMedia({audio:true});rec=new MediaRecorder(stream);chunks=[];"
 page+="rec.ondataavailable=e=>chunks.push(e.data);"
 page+="rec.onstop=async()=>{let blob=new Blob(chunks,{type:'audio/webm'});let r=new FileReader();"
 page+="r.onload=()=>{document.getElementById('audio_data').value=r.result;document.getElementById('hcf-prev').style.display='block';};r.readAsDataURL(blob);stream.getTracks().forEach(t=>t.stop())};"
 page+="rec.start();isRec=true;this.innerText='🔴';}catch(e){alert('Allow mic');}}"
 page+="else{rec.stop();isRec=false;this.innerText='🎤';}});</script>"
 page+="<div style='margin-top:14px'>"+html+"</div>"
 back="/admin" if me=="ADMIN" else "/shop"
 page+="<p style='text-align:center'><a href="+back+">Back</a> | <a href=/logout>Logout</a></p></div>"
 page+="<script>setTimeout(function(){location.reload()},300000)</script>"
 return page+INSTALL_JS+OFF
with app.app_context():
 init_db()
if __name__=="__main__":
 port=int(os.environ.get("PORT",5000))
 app.run(host="0.0.0.0",port=port)
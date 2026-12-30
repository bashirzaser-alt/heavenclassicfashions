import os,time,urllib.parse,smtplib
from datetime import datetime,timedelta,timezone
from email.mime.text import MIMEText
from flask import Flask,request,session
from flask import redirect,jsonify,Response
import psycopg2
from psycopg2.extras import RealDictCursor
app=Flask(__name__)
app.secret_key=os.environ.get("SECRET_KEY","heaven-classic-secret-2026")
PINS={"1122":"Shop 1","3344":"Shop 2","9999":"ADMIN"}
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
 rows=cur.fetchall() if cur.description else []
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
 q("CREATE TABLE IF NOT EXISTS sales(id SERIAL PRIMARY KEY,shop TEXT,item TEXT,qty INT,price INT,date TEXT,time TEXT,client_id TEXT UNIQUE)")
 q("CREATE TABLE IF NOT EXISTS messages(id SERIAL PRIMARY KEY,sender TEXT,receiver TEXT,message TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS reads(id SERIAL PRIMARY KEY,msg_id INT,reader TEXT)")
 q("CREATE TABLE IF NOT EXISTS orders(id SERIAL PRIMARY KEY,customer TEXT,item TEXT,qty INT,price INT,total INT,paid INT,balance INT,status TEXT,shop TEXT,date TEXT,time TEXT,group_id TEXT)")
 q("ALTER TABLE orders ADD COLUMN IF NOT EXISTS group_id TEXT")
 q("CREATE TABLE IF NOT EXISTS order_payments(id SERIAL PRIMARY KEY,customer TEXT,amount INT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS credits(id SERIAL PRIMARY KEY,customer TEXT,amount INT,note TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS credit_payments(id SERIAL PRIMARY KEY,credit_id INT,customer TEXT,amount INT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS customers(id SERIAL PRIMARY KEY,name TEXT UNIQUE)")
 q("CREATE TABLE IF NOT EXISTS expenses(id SERIAL PRIMARY KEY,reason TEXT,amount INT,shop TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
def save_customer(name):
 name=str(name).strip()
 if name:
  q("INSERT INTO customers(name) VALUES(%s) ON CONFLICT(name) DO NOTHING",(name,))
BIG_LOGO="""
<div style='text-align:center;padding:16px 10px 8px'>
<div style='width:104px;height:104px;margin:auto;border-radius:50%;
background:radial-gradient(circle at 30% 25%,#FFF3A0,#FFD700 42%,#B8860B 78%,#7a5600);
display:flex;align-items:center;justify-content:center;font-size:32px;
font-weight:900;color:#07113d;border:2px solid #fff;
box-shadow:0 0 0 4px rgba(255,215,0,.35),0 0 35px rgba(255,215,0,.75)'>HCFI</div>
<div style='font-size:25px;font-weight:900;color:#07113d;margin-top:12px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:4px;color:#800020;font-weight:900;font-size:13px'>FASHIONS INTERNATIONAL</div>
<div style='width:120px;height:3px;margin:10px auto;border-radius:99px;
background:linear-gradient(90deg,transparent,#FFD700,#d32f2f,#5CFF9D,transparent)'></div></div>"""
SMALL_LOGO="""
<div style='text-align:center;padding:8px'>
<div style='width:64px;height:64px;margin:auto;border-radius:50%;
background:radial-gradient(circle at 30% 25%,#FFF3A0,#FFD700 45%,#B8860B);
display:flex;align-items:center;justify-content:center;font-size:20px;
font-weight:900;color:#07113d;border:2px solid #fff;
box-shadow:0 0 25px rgba(255,215,0,.8)'>HCFI</div>
<div style='font-weight:900;color:#07113d;margin-top:6px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:3px;color:#800020;font-weight:900;font-size:10px'>FASHIONS INTERNATIONAL</div></div>"""
def big_btn(bg,color,shadow):
 return ("display:block;text-align:center;background:"+bg+";color:"+color+
 ";font-weight:900;font-size:18px;padding:18px;border-radius:18px;"
 "text-decoration:none;margin:14px 0;box-shadow:0 6px 0 "+shadow)
GOLD_BTN=big_btn("linear-gradient(135deg,#FFE873,#FFD700,#E6A817)","#07113d","#9a6b00")
BLUE_BTN=big_btn("linear-gradient(135deg,#00c6ff,#16247c,#07113d)","white","#03071f")
RED_BTN=big_btn("linear-gradient(135deg,#ff6b6b,#d32f2f,#7a0000)","white","#4a0000")
MAROON_BTN=big_btn("linear-gradient(135deg,#c2185b,#800020,#2a0a4a)","#FFD700","#2a0010")
GREEN_BTN=big_btn("linear-gradient(135deg,#b9f2c8,#5CFF9D,#1ABC9C)","#063d2a","#0b6b4f")
SMALL_BTN=("display:block;margin:8px auto;background:linear-gradient(135deg,#FFE873,#FFD700);"
"color:#07113d;font-weight:900;padding:10px 22px;border:1px solid #B8860B;"
"border-radius:99px;font-size:14px;width:auto;box-shadow:0 4px 0 #9a6b00")
CLOCK="""
<div style='text-align:center;margin:12px 0;color:#FFD700;border-radius:18px;padding:12px;
background:linear-gradient(135deg,#07113d,#800020,#2a0a4a);
box-shadow:0 12px 25px rgba(0,0,0,.35)'>
<div style='font-size:11px;letter-spacing:3px;color:white;font-weight:900'>KAMPALA TIME</div>
<div id='hcf-clock' style='font-size:34px;font-weight:900'>--:--:--</div>
<div id='hcf-date' style='color:#b9f2c8;font-size:13px;font-weight:800'></div></div>
<script>
function hcfClock(){let n=new Date();let p=x=>String(x).padStart(2,'0');
let e=document.getElementById('hcf-clock');
if(e)e.innerText=p(n.getHours())+':'+p(n.getMinutes())+':'+p(n.getSeconds());
let d=document.getElementById('hcf-date');
if(d)d.innerText=n.toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',year:'numeric'})}
hcfClock();setInterval(hcfClock,1000);
</script>"""
def nav_bar():
 cols=[("#FFE873,#FFD700","#07113d"),("#00c6ff,#16247c","white"),
 ("#ff6b6b,#800020","#FFD700"),("#b9f2c8,#1ABC9C","#063d2a")]
 links=[("/admin","H"),("/records?shop=Shop%201","S1"),
 ("/records?shop=Shop%202","S2"),("/messages","M")]
 h="<div style='display:flex;gap:8px;max-width:760px;margin:12px auto;padding:8px;"
 h+="background:rgba(255,255,255,.18);border-radius:99px'>"
 for i,(url,txt) in enumerate(links):
  bg,col=cols[i]
  h+="<a href='"+url+"' style='flex:1;text-align:center;padding:13px 0;"
  h+="font-weight:900;font-size:17px;color:"+col+";text-decoration:none;"
  h+="border-radius:99px;background:linear-gradient(135deg,"+bg+")'>"+txt+"</a>"
 return h+"</div>"
def header(title):
 h="<!DOCTYPE html><html><head><meta charset='utf-8'>"
 h+="<meta name='viewport' content='width=device-width,initial-scale=1'>"
 h+="<title>"+title+" - Heaven Classic</title>"
 h+="<link rel='manifest' href='/manifest.json'><link rel='icon' href='/icon.svg'>"
 h+="<meta name='theme-color' content='#07113d'><style>*{box-sizing:border-box}"
 h+="body{font-family:Arial,sans-serif;margin:0;padding:14px;color:#101633;min-height:100vh;"
 h+="background:linear-gradient(160deg,rgba(3,7,31,.85),rgba(7,17,61,.72) 35%,"
 h+="rgba(128,0,32,.65) 70%,rgba(42,10,74,.82)),"
 h+="url('https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=1600&q=80&auto=format&fit=crop');"
 h+="background-size:cover;background-position:center;background-attachment:fixed}"
 h+="body:before{content:'';position:fixed;inset:0;pointer-events:none;background:"
 h+="radial-gradient(circle at 12% 8%,rgba(255,215,0,.55),transparent 30%),"
 h+="radial-gradient(circle at 90% 15%,rgba(0,229,255,.4),transparent 32%),"
 h+="radial-gradient(circle at 15% 90%,rgba(92,255,157,.35),transparent 35%),"
 h+="radial-gradient(circle at 85% 95%,rgba(255,107,107,.4),transparent 35%)}"
 h+=".card{position:relative;background:rgba(255,255,255,.85);"
 h+="backdrop-filter:blur(22px) saturate(170%);max-width:760px;margin:auto;"
 h+="padding:20px;border-radius:28px;border:2px solid rgba(255,215,0,.65);"
 h+="box-shadow:0 28px 65px rgba(0,0,0,.55)}"
 h+="h2{color:#07113d}h3{color:#800020}h2,h3{text-align:center}"
 h+="input,select,textarea{width:100%;padding:14px;margin:7px 0;"
 h+="border:2px solid rgba(255,215,0,.7);border-radius:15px;font-size:16px;"
 h+="background:rgba(255,255,255,.92);outline:none}"
 h+="input:focus,textarea:focus{border-color:#00c6ff;box-shadow:0 0 0 3px rgba(0,198,255,.35)}"
 h+="button{width:100%;padding:16px;margin:9px 0;border:none;border-radius:17px;"
 h+="font-weight:900;font-size:17px;cursor:pointer;color:#07113d;"
 h+="background:linear-gradient(135deg,#FFE873,#FFD700,#E6A817);"
 h+="box-shadow:0 6px 0 #9a6b00,0 13px 26px rgba(255,190,0,.4)}"
 h+="form:nth-of-type(2n) button{color:white;background:linear-gradient(135deg,#00c6ff,#16247c,#07113d);box-shadow:0 6px 0 #03071f}"
 h+="form:nth-of-type(3n) button{color:#FFD700;background:linear-gradient(135deg,#c2185b,#800020,#2a0a4a);box-shadow:0 6px 0 #2a0010}"
 h+="form:nth-of-type(4n) button{color:#063d2a;background:linear-gradient(135deg,#b9f2c8,#5CFF9D,#1ABC9C);box-shadow:0 6px 0 #0b6b4f}"
 h+="button:active,a:active{transform:translateY(4px)}"
 h+="table{width:100%;border-collapse:collapse}"
 h+="th,td{padding:10px;border-bottom:1px solid rgba(7,17,61,.12);text-align:left}"
 h+="th{background:linear-gradient(135deg,#16247c,#800020);color:#FFD700}"
 h+="tr:nth-child(even) td{background:rgba(255,243,205,.55)}"
 h+=".wrap{overflow-x:auto;border-radius:15px;background:rgba(255,255,255,.6);border:1px solid rgba(255,215,0,.6)}"
 h+=".del{color:#d32f2f;font-weight:900;text-decoration:none}"
 h+="a{color:#16247c;font-weight:800}"
 h+=".topbar{position:relative;max-width:760px;margin:0 auto 10px;color:white;"
 h+="padding:14px 16px;border-radius:18px;display:flex;justify-content:space-between;"
 h+="font-size:12px;font-weight:900;border:1px solid rgba(255,215,0,.7);"
 h+="background:linear-gradient(90deg,rgba(7,17,61,.88),rgba(128,0,32,.85))}"
 h+=".topbar b{color:#FFD700}</style></head><body>"
 return h
def topbar(me):
 return "<div class=topbar><span><b>HCFI</b> HEAVEN CLASSIC</span><span>"+str(me)+"</span></div>"
NET="""
<div id='net' style='text-align:center;font-weight:900;margin:8px;text-shadow:0 2px 8px #000'></div>
<script>
function net(){let e=document.getElementById('net');
e.innerText=navigator.onLine?'● Online':'● OFFLINE - sales save on phone';
e.style.color=navigator.onLine?'#5CFF9D':'#FF6B6B'}
window.addEventListener('online',net);window.addEventListener('offline',net);net();
</script>"""
OFF="""
<script>
function hcfGet(){try{return JSON.parse(localStorage.getItem('hcf_pending')||'[]')}catch(e){return[]}}
function hcfSet(p){localStorage.setItem('hcf_pending',JSON.stringify(p))}
async function hcfSync(){let p=hcfGet();if(!p.length||!navigator.onLine)return;
try{let r=await fetch('/sync',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify(p)});if(r.ok){hcfSet([]);location.reload()}}catch(e){}}
window.addEventListener('online',hcfSync);setTimeout(hcfSync,1500);
</script></body></html>"""
INSTALL_JS="""
<script>
if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}
</script>"""
@app.route("/icon.svg")
def icon():
 svg="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 512 512'>"
 svg+="<defs><radialGradient id='g' cx='35%' cy='30%'>"
 svg+="<stop offset='0%' stop-color='#FFF3A0'/><stop offset='45%' stop-color='#FFD700'/>"
 svg+="<stop offset='100%' stop-color='#B8860B'/></radialGradient>"
 svg+="<linearGradient id='b' x1='0' y1='0' x2='1' y2='1'>"
 svg+="<stop offset='0' stop-color='#07113d'/><stop offset='1' stop-color='#800020'/>"
 svg+="</linearGradient></defs>"
 svg+="<rect width='512' height='512' rx='110' fill='url(#b)'/>"
 svg+="<circle cx='256' cy='225' r='150' fill='url(#g)' stroke='white' stroke-width='10'/>"
 svg+="<text x='256' y='255' text-anchor='middle' font-family='Arial' font-size='82' font-weight='900' fill='#07113d'>HCFI</text>"
 svg+="<text x='256' y='435' text-anchor='middle' font-family='Arial' font-size='34' font-weight='900' fill='#FFD700'>HEAVEN CLASSIC</text></svg>"
 return Response(svg,mimetype="image/svg+xml")
@app.route("/manifest.json")
def manifest():
 return jsonify({"name":"Heaven Classic Fashions International",
 "short_name":"Heaven Classic","start_url":"/","scope":"/",
 "display":"standalone","background_color":"#07113d","theme_color":"#07113d",
 "icons":[{"src":"/icon.svg","sizes":"any","type":"image/svg+xml","purpose":"any maskable"}]})
@app.route("/sw.js")
def sw():
 code="self.addEventListener('install',e=>{self.skipWaiting()});"
 code+="self.addEventListener('activate',e=>{e.waitUntil(clients.claim())});"
 code+="self.addEventListener('fetch',e=>{e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))})"
 return Response(code,mimetype="application/javascript")
@app.route("/sync",methods=["POST"])
def sync():
 for s in (request.get_json(silent=True) or []):
  try:
   q("INSERT INTO sales(shop,item,qty,price,date,time,client_id) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(client_id) DO NOTHING",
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
  page=header("LOGIN")+"<div class=card>"+BIG_LOGO+CLOCK
  page+="<p style='text-align:center;color:#d32f2f;font-weight:900'>Wrong PIN</p>"
  page+="<form method=POST><input name=pin type=password inputmode=numeric placeholder='Enter PIN' required>"
  page+="<button>Enter</button></form></div>"
  return page+INSTALL_JS+OFF
 if session.get("shop")=="ADMIN":
  return redirect("/admin")
 if session.get("shop"):
  return redirect("/shop")
 page=header("LOGIN")+NET+"<div class=card>"+BIG_LOGO+CLOCK
 page+="<form method=POST><input name=pin type=password inputmode=numeric placeholder='Enter PIN' required>"
 page+="<button>Enter</button></form></div>"
 return page+INSTALL_JS+OFF
def monthly_text(mstr,mname):
 sales=q("SELECT * FROM sales WHERE date LIKE %s ORDER BY date,id",(mstr+"%",))
 total=t1=t2=0
 text="HEAVEN CLASSIC FASHIONS INTERNATIONAL\nMonthly Report - "+mname+"\n\n"
 for s in sales:
  amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
  total+=amt
  if str(val(s,'shop'))=="Shop 1":
   t1+=amt
  else:
   t2+=amt
  text+=str(val(s,'date'))+" - "+str(val(s,'shop'))+" - "+str(val(s,'item'))
  text+=" - "+str(val(s,'qty'))+" x "+fmt(val(s,'price'))+" = "+fmt(amt)+" UGX\n"
 text+="\nShop 1: "+fmt(t1)+"\nShop 2: "+fmt(t2)+"\nGRAND TOTAL: "+fmt(total)+" UGX"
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
 msg["From"]=user;msg["To"]=to
 try:
  server=smtplib.SMTP_SSL("smtp.gmail.com",465,timeout=20)
  server.login(user,pwd);server.send_message(msg);server.quit()
  return "Email sent: "+mname
 except Exception as e:
  return "Email failed: "+str(e)
@app.route("/email-report",methods=["POST"])
def email_report_route():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 now=kampala_now()
 d=now.replace(day=1)-timedelta(days=1) if request.form.get("month")=="last" else now
 result=email_report(d.strftime("%Y-%m"),d.strftime("%B %Y"))
 page=header("EMAIL")+topbar("ADMIN")+NET+"<div class=card>"+BIG_LOGO
 page+="<h2>Monthly Report Email</h2><p style='text-align:center'><b>"+result+"</b></p>"
 page+="<a href=/admin style='"+GOLD_BTN+"'>Back Home</a></div>"
 return page+INSTALL_JS+OFF
def bell_box(me):
 if me=="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN' AND id NOT IN (SELECT msg_id FROM reads WHERE reader='ADMIN') ORDER BY id DESC LIMIT 1")
 else:
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=%s OR receiver='ALL') AND id NOT IN (SELECT msg_id FROM reads WHERE reader=%s) ORDER BY id DESC LIMIT 1",(me,me))
 if not msgs:
  return "<div style='text-align:center;background:linear-gradient(135deg,#b9f2c8,#e8fff2);padding:12px;border-radius:15px;margin:10px 0;font-weight:800'>No new messages</div>"
 txt=str(val(msgs[0],'message'))[:80]
 if txt.startswith("VOICE:"):
  txt="Voice message 🎤"
 return ("<a href=/messages style='display:block;text-align:center;"
 "background:linear-gradient(135deg,#FFE873,#fff3cd);padding:14px;border-radius:15px;"
 "margin:10px 0;text-decoration:none;color:#800020'><b>You have a message!</b><br>"
 +txt+"<br><small>Tap to open Messages</small></a>")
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
  if item and price>0 and qty>0:
   tm=kampala_now().strftime("%H:%M")
   cid=shop_name+"-"+str(datetime.now().timestamp())
   q("INSERT INTO sales(shop,item,qty,price,date,time,client_id) VALUES(%s,%s,%s,%s,%s,%s,%s)",
    (shop_name,item,qty,price,today,tm,cid))
  return redirect("/shop")
 sales=q("SELECT * FROM sales WHERE shop=%s AND date=%s ORDER BY id DESC",(shop_name,today))
 total=0;rows=""
 for s in sales:
  amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0);total+=amt
  rows+="<tr><td>"+str(val(s,'time'))+"</td><td>"+str(val(s,'item'))+"</td>"
  rows+="<td>"+str(val(s,'qty'))+"</td><td>UGX "+fmt(amt)+"</td>"
  rows+="<td><a class=del href=/delete/"+str(val(s,'id'))+">Delete</a></td></tr>"
 if not rows:
  rows="<tr><td colspan=5>No sales yet</td></tr>"
 page=header(shop_name)+topbar(shop_name)+NET+bell_box(shop_name)
 page+="<div class=card>"+SMALL_LOGO+CLOCK+"<h2>"+shop_name+"</h2>"
 page+="<p style='text-align:center'>"+today+"</p>"
 page+="<div style='background:linear-gradient(135deg,#07113d,#800020);color:white;"
 page+="border-radius:18px;padding:16px;text-align:center;font-size:20px'>Today: "
 page+="<b style='color:#FFD700'>UGX "+fmt(total)+"</b></div>"
 page+="<form id=hcf-sale-form method=POST>"
 page+="<input id=hcf-item name=item placeholder='Item name' required>"
 page+="<input id=hcf-qty name=qty type=number placeholder='Qty' required>"
 page+="<input id=hcf-price name=price type=number placeholder='Price UGX' required>"
 page+="<button>+ Add Sale</button></form><h3>What You Sold Today</h3>"
 page+="<div class=wrap><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"
 page+=rows+"</table></div>"
 page+="<a href=/messages style='"+GREEN_BTN+"'>Messages</a>"
 page+="<a href=/logout style='"+RED_BTN+"'>Logout</a></div>"
 page+="<script>document.getElementById('hcf-sale-form').addEventListener('submit',function(e){"
 page+="if(!navigator.onLine){e.preventDefault();"
 page+="let item=document.getElementById('hcf-item').value.trim();"
 page+="let qty=parseInt(document.getElementById('hcf-qty').value||1);"
 page+="let price=parseInt(document.getElementById('hcf-price').value||0);"
 page+="if(!item||!price){alert('Enter item and price');return}"
 page+="let now=new Date();let p=hcfGet();"
 page+="p.push({shop:'"+shop_name+"',item:item,qty:qty,price:price,"
 page+="date:now.toISOString().slice(0,10),"
 page+="time:now.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}),"
 page+="client_id:'offline-'+Date.now()});hcfSet(p);"
 page+="alert('Saved OFFLINE');location.reload()}});</script>"
 return page+INSTALL_JS+OFF
@app.route("/delete/<int:sale_id>")
def delete_sale(sale_id):
 if "shop" not in session:
  return redirect("/")
 q("DELETE FROM sales WHERE id=%s",(sale_id,))
 return redirect("/admin" if session.get("shop")=="ADMIN" else "/shop")
@app.route("/logout")
def logout():
 session.clear()
 return redirect("/")
def shop_list_html(title,rows_list,div_id):
 if not rows_list:
  return "<h3>"+title+"</h3><div class=wrap><table><tr><td>No sales yet</td></tr></table></div>"
 h="<h3>"+title+"</h3><div class=wrap><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"
 h+="".join(rows_list[:5])+"</table></div>"
 if len(rows_list)>5:
  h+="<div id='"+div_id+"' style='display:none'><div class=wrap><table>"
  h+="".join(rows_list[5:])+"</table></div></div>"
  h+="<button onclick=\"let e=document.getElementById('"+div_id+"');"
  h+="e.style.display=e.style.display=='none'?'block':'none'\" style='"+SMALL_BTN+"'>Show More / Less</button>"
 return h
@app.route("/admin")
def admin():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 today=kampala_now().strftime("%Y-%m-%d")
 sales=q("SELECT * FROM sales WHERE date=%s ORDER BY id DESC",(today,))
 t1=t2=0;rows1=[];rows2=[]
 for s in sales:
  amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
  row="<tr><td>"+str(val(s,'time'))+"</td><td>"+str(val(s,'item'))+"</td>"
  row+="<td>"+str(val(s,'qty'))+"</td><td>UGX "+fmt(amt)+"</td>"
  row+="<td><a class=del href=/delete/"+str(val(s,'id'))+">Delete</a></td></tr>"
  if str(val(s,'shop'))=="Shop 1":
   t1+=amt;rows1.append(row)
  else:
   t2+=amt;rows2.append(row)
 exp=q("SELECT * FROM expenses WHERE date=%s",(today,))
 et=sum(int(val(e,'amount') or 0) for e in exp)
 page=header("ADMIN")+topbar("ADMIN")+nav_bar()+NET+bell_box("ADMIN")
 page+="<div class=card>"+BIG_LOGO+CLOCK
 page+="<p style='text-align:center'>Today: "+today+"</p>"
 page+="<div style='background:linear-gradient(135deg,#07113d,#800020,#2a0a4a);"
 page+="color:white;border-radius:20px;padding:18px;text-align:center'>"
 page+="Shop 1: <b style='color:#FFD700'>UGX "+fmt(t1)+"</b><br>"
 page+="Shop 2: <b style='color:#5CFF9D'>UGX "+fmt(t2)+"</b><br>"
 page+="<span style='font-size:22px'>Grand: <b style='color:#FFD700'>UGX "+fmt(t1+t2)+"</b></span><br>"
 page+="Expenses Today: <b style='color:#ff6b6b'>UGX "+fmt(et)+"</b><br>"
 page+="Remaining: <b style='color:#5CFF9D'>UGX "+fmt(t1+t2-et)+"</b></div>"
 page+=shop_list_html("SHOP 1 List",rows1,"more1")
 page+=shop_list_html("SHOP 2 List",rows2,"more2")
 page+="<a href=/orders style='"+GOLD_BTN+"'>Open Orders</a>"
 page+="<a href=/credits style='"+GREEN_BTN+"'>Open Credits</a>"
 page+="<a href=/expenses style='"+MAROON_BTN+"'>Open Expenses</a>"
 page+="<a href=/messages style='"+BLUE_BTN+"'>Messages</a>"
 page+="<a href=/logout style='"+RED_BTN+"'>Logout</a></div>"
 return page+INSTALL_JS+OFF
@app.route("/records")
def records():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 shop_filter=request.args.get("shop","Shop 1")
 short="S1" if shop_filter=="Shop 1" else "S2"
 now=kampala_now();mstr=now.strftime("%Y-%m");mname=now.strftime("%B %Y")
 text,mtotal,mt1,mt2,mcount=monthly_text(mstr,mname)
 wa="https://wa.me/?text="+urllib.parse.quote(text)
 ago=(now-timedelta(days=30)).strftime("%Y-%m-%d")
 sales=q("SELECT * FROM sales WHERE shop=%s AND date>=%s ORDER BY date DESC,id DESC",(shop_filter,ago))
 month_total=sum(int(val(s,'qty') or 0)*int(val(s,'price') or 0) for s in sales)
 from collections import OrderedDict
 by_date=OrderedDict()
 for s in sales:
  by_date.setdefault(str(val(s,'date')),[]).append(s)
 page=header(short)+topbar("ADMIN")+nav_bar()+NET
 page+="<div class=card>"+SMALL_LOGO+"<h2>"+short+" - "+shop_filter+" Records</h2>"
 page+="<div style='background:linear-gradient(135deg,#07113d,#800020);color:white;"
 page+="border-radius:20px;padding:16px;text-align:center'>"
 page+="<b style='color:#FFD700'>MONTHLY REPORT - "+mname+"</b><br>"
 page+="S1: UGX "+fmt(mt1)+" | S2: UGX "+fmt(mt2)+"<br>"
 page+="<span style='font-size:20px'>Grand: <b style='color:#FFD700'>UGX "+fmt(mtotal)+"</b></span></div>"
 page+="<textarea id='report' style='height:150px'>"+text+"</textarea>"
 page+="<a href='"+wa+"' target='_blank' style='"+GREEN_BTN+"'>Send Report To WhatsApp</a>"
 page+="<form method=POST action=/email-report><input type=hidden name=month value='current'>"
 page+="<button>Send Report To Email</button></form>"
 page+="<p style='text-align:center'><b>"+short+" TOTAL: UGX "+fmt(month_total)+"</b></p>"
 for d,items in by_date.items():
  day_total=sum(int(val(s,'qty') or 0)*int(val(s,'price') or 0) for s in items)
  page+="<h3 style='background:linear-gradient(135deg,#16247c,#800020);color:#FFD700;"
  page+="padding:11px;border-radius:12px'>"+d+" - UGX "+fmt(day_total)+"</h3>"
  page+="<div class=wrap><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th></tr>"
  for s in items:
   amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
   page+="<tr><td>"+str(val(s,'time'))+"</td><td>"+str(val(s,'item'))+"</td>"
   page+="<td>"+str(val(s,'qty'))+"</td><td>UGX "+fmt(amt)+"</td></tr>"
  page+="</table></div>"
 page+="<a href=/admin style='"+GOLD_BTN+"'>Back Home</a></div>"
 return page+INSTALL_JS+OFF
@app.route("/expenses",methods=["GET","POST"])
def expenses():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 if request.method=="POST":
  reason=request.form.get("reason","").strip()
  amount=clean_num(request.form.get("amount","0"),0)
  shop_name=request.form.get("shop","Shop 1")
  if reason and amount>0:
   now=kampala_now()
   q("INSERT INTO expenses(reason,amount,shop,date,time) VALUES(%s,%s,%s,%s,%s)",
    (reason,amount,shop_name,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/expenses")
 rows=q("SELECT * FROM expenses ORDER BY id DESC LIMIT 100")
 today=kampala_now().strftime("%Y-%m-%d")
 tt=sum(int(val(e,'amount') or 0) for e in rows if str(val(e,'date'))==today)
 page=header("EXPENSES")+topbar("ADMIN")+NET
 page+="<div class=card>"+SMALL_LOGO+CLOCK+"<h2>EXPENSES</h2>"
 page+="<div style='background:linear-gradient(135deg,#800020,#d32f2f);color:white;"
 page+="border-radius:18px;padding:16px;text-align:center'>Today Expenses: "
 page+="<b style='color:#FFD700'>UGX "+fmt(tt)+"</b></div>"
 page+="<form method=POST><input name=reason placeholder='Reason e.g. Transport, Rent, Boda' required>"
 page+="<input name=amount type=number placeholder='Amount UGX' required>"
 page+="<select name=shop><option>Shop 1</option><option>Shop 2</option><option>ADMIN</option></select>"
 page+="<button>+ Add Expense</button></form><h3>All Expenses</h3>"
 for e in rows:
  page+="<div style='display:flex;justify-content:space-between;background:#fff3cd;"
  page+="padding:11px;border-radius:12px;margin:6px 0'><span>"+str(val(e,'date'))+" "
  page+=str(val(e,'shop'))+" - "+str(val(e,'reason'))+"</span>"
  page+="<b>UGX "+fmt(val(e,'amount'))+"</b>"
  page+="<a class=del href=/expense-delete/"+str(val(e,'id'))+">Delete</a></div>"
 page+="<a href=/admin style='"+GOLD_BTN+"'>Back Home</a></div>"
 return page+INSTALL_JS+OFF
@app.route("/expense-delete/<int:eid>")
def expense_delete(eid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM expenses WHERE id=%s",(eid,))
 return redirect("/expenses")
def order_form(customer):
 p="<form method=POST action=/orders>"
 p+="<input type=hidden name=customer value='"+customer+"'>"
 p+="<div id='types'><div style='border:2px solid #FFD700;padding:12px;"
 p+="border-radius:16px;margin:8px 0;background:#fff8e7'><b>Type 1</b>"
 p+="<input name=item placeholder='Type name' required>"
 p+="<input name=qty type=number placeholder='Pieces' required>"
 p+="<input name=price type=number placeholder='Price per piece' required></div></div>"
 p+="<button type=button onclick='addType()'>+ Add Another Type</button>"
 p+="<input name=paid type=number placeholder='Paid now (0 if none)' value='0'>"
 p+="<button>+ Save Order</button></form>"
 p+="<script>let tc=1;function addType(){tc++;"
 p+="let d=document.createElement('div');"
 p+="d.style='border:2px solid #00c6ff;padding:12px;border-radius:16px;margin:8px 0';"
 p+="d.innerHTML='<b>Type '+tc+'</b><input name=item placeholder=\"Type name\">"
 p+="<input name=qty type=number placeholder=\"Pieces\">"
 p+="<input name=price type=number placeholder=\"Price per piece\">';"
 p+="document.getElementById('types').appendChild(d)}</script>"
 return p
def customer_totals(name,co=None):
 if co is None:
  co=q("SELECT * FROM orders WHERE customer=%s",(name,))
 pays=q("SELECT * FROM order_payments WHERE customer=%s ORDER BY id DESC",(name,))
 total=sum(int(val(o,'total') or 0) for o in co)
 old=sum(int(val(o,'paid') or 0) for o in co)
 paid=old+sum(int(val(p,'amount') or 0) for p in pays)
 return total,paid,total-paid,pays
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
  qtys=request.form.getlist("qty");prices=request.form.getlist("price")
  gid="ord-"+str(int(time.time()*1000));now=kampala_now()
  for i in range(len(items)):
   item=items[i].strip()
   if not item:
    continue
   qty=clean_num(qtys[i] if i<len(qtys) else "1",1)
   price=clean_num(prices[i] if i<len(prices) else "0",0)
   if qty<=0 or price<=0:
    continue
   total=qty*price
   q("INSERT INTO orders (customer,item,qty,price,total,paid,balance,status,shop,date,time,group_id) "
     "VALUES (%s,%s,%s,%s,%s,0,%s,'OPEN','ADMIN',%s,%s,%s)",
     (customer,item,qty,price,total,total,now.strftime("%Y-%m-%d"),now.strftime("%H:%M"),gid))
  paid_now=clean_num(request.form.get("paid","0"),0)
  if paid_now>0:
   q("INSERT INTO order_payments (customer,amount,date,time) VALUES (%s,%s,%s,%s)",
     (customer,paid_now,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/customer/"+u(customer))
 names=[str(val(r,'name')) for r in q("SELECT * FROM customers ORDER BY name")]
 for o in q("SELECT * FROM orders ORDER BY id DESC"):
  n=str(val(o,'customer'))
  if n and n not in names:
   names.append(n);save_customer(n)
 search=request.args.get("q","").strip().lower()
 rows="";to=tp=tb=0
 for n in sorted(names):
  total,paid,bal,pays=customer_totals(n);to+=total;tp+=paid;tb+=bal
  if search and search not in n.lower():
   continue
  rows+="<tr><td><a href='/customer/"+u(n)+"'>"+n+"</a></td>"
  rows+="<td>UGX "+fmt(total)+"</td><td>UGX "+fmt(paid)+"</td>"
  rows+="<td><b style='color:#d32f2f'>UGX "+fmt(bal)+"</b></td>"
  rows+="<td><a class=del href='/customer-delete/"+u(n)+"' onclick=\"return confirm('Delete?')\">Delete</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=5>No customers</td></tr>"
 page=header("ORDERS")+topbar("ADMIN")+nav_bar()+NET+bell_box("ADMIN")
 page+="<div class=card>"+SMALL_LOGO+CLOCK+"<h2>ORDERS - ADMIN ONLY</h2>"
 page+="<div style='background:linear-gradient(135deg,#07113d,#800020);color:white;"
 page+="border-radius:20px;padding:16px;text-align:center'>"
 page+="All Orders: <b style='color:#FFD700'>UGX "+fmt(to)+"</b><br>"
 page+="All Paid: <b style='color:#5CFF9D'>UGX "+fmt(tp)+"</b><br>"
 page+="<span style='font-size:20px'>Final Balance: <b style='color:#ff6b6b'>UGX "+fmt(tb)+"</b></span></div>"
 page+="<a href=/credits style='"+GREEN_BTN+"'>Open Credits</a>"
 page+="<form method=GET><input name=q placeholder='Search customer'><button>Search</button></form>"
 page+="<h3>Add New Customer</h3><form method=POST>"
 page+="<input name=new_customer placeholder='New customer name' required>"
 page+="<button>+ Add Customer</button></form><h3>Saved Customers</h3>"
 page+="<div class=wrap><table><tr><th>Customer</th><th>Total</th><th>Paid</th><th>Balance</th><th></th></tr>"
 page+=rows+"</table></div><a href=/admin style='"+BLUE_BTN+"'>Back Home</a></div>"
 return page+INSTALL_JS+OFF
@app.route("/customer/<name>")
def customer_view(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 save_customer(name)
 co=q("SELECT * FROM orders WHERE customer=%s ORDER BY id ASC",(name,))
 total,paid,balance,pays=customer_totals(name,co)
 from collections import OrderedDict
 groups=OrderedDict()
 for o in co:
  groups.setdefault(str(val(o,'group_id') or ("old-"+str(val(o,'id')))),[]).append(o)
 page=header(name)+topbar("ADMIN")+NET
 page+="<div class=card>"+SMALL_LOGO+"<h2>"+name+"</h2>"
 page+="<div style='background:linear-gradient(135deg,#07113d,#800020,#2a0a4a);"
 page+="color:white;border-radius:20px;padding:16px;text-align:center'>"
 page+="ALL ORDERS: <b style='color:#FFD700'>UGX "+fmt(total)+"</b><br>"
 page+="ALL PAYMENTS: <b style='color:#5CFF9D'>UGX "+fmt(paid)+"</b><br>"
 page+="<span style='font-size:21px'>FINAL BALANCE: <b style='color:#FFD700'>UGX "+fmt(balance)+"</b></span></div>"+CLOCK
 page+="<h3>Add Payment</h3><form method=POST action='/customer-pay/"+u(name)+"'>"
 page+="<input name=amount type=number placeholder='How much did she pay?' required>"
 page+="<button>+ Add Payment To Final Total</button></form><h3>Payment Dates</h3>"
 if not pays:
  page+="<p style='text-align:center'>No new payments yet</p>"
 for p in pays:
  page+="<div style='display:flex;justify-content:space-between;background:linear-gradient(90deg,#e8fff2,#fff3cd);"
  page+="padding:11px;border-radius:12px;margin:6px 0'><span>"+str(val(p,'date'))+" "+str(val(p,'time'))+"</span>"
  page+="<b style='color:#0b6b4f'>UGX "+fmt(val(p,'amount'))+"</b>"
  page+="<a class=del href='/order-payment-delete/"+str(val(p,'id'))+"?customer="+u(name)+"'>Delete</a></div>"
 ct="HEAVEN CLASSIC - "+name+"\n";num=0
 for gid,items in groups.items():
  num+=1;gt=sum(int(val(o,'total') or 0) for o in items);d=str(val(items[0],'date'))
  page+="<div style='border:2px solid #800020;border-radius:18px;padding:13px;margin:12px 0;background:rgba(255,255,255,.65)'>"
  page+="<b style='color:#07113d'>ORDER "+str(num)+" - "+d+"</b> "
  page+="<a class=del href='/order-group-delete/"+gid+"?customer="+u(name)+"'>Delete</a>"
  page+="<div class=wrap><table><tr><th>Type</th><th>Pieces</th><th>Price</th><th>Total</th></tr>"
  ct+="\nORDER "+str(num)+" - "+d+"\n"
  for o in items:
   page+="<tr><td>"+str(val(o,'item'))+"</td><td>"+str(val(o,'qty'))+"</td>"
   page+="<td>"+fmt(val(o,'price'))+"</td><td>UGX "+fmt(val(o,'total'))+"</td></tr>"
   ct+=str(val(o,'item'))+" - "+str(val(o,'qty'))+" x "+fmt(val(o,'price'))+" = "+fmt(val(o,'total'))+"\n"
  page+="</table></div><p><b>Order Total: UGX "+fmt(gt)+"</b></p></div>"
  ct+="Order Total: "+fmt(gt)+"\n"
 ct+="\nALL ORDERS: "+fmt(total)+"\nALL PAID: "+fmt(paid)+"\nFINAL BALANCE: "+fmt(balance)+"\nPayments:\n"
 for p in reversed(pays):
  ct+=str(val(p,'date'))+" - "+fmt(val(p,'amount'))+"\n"
 ct+="Thank you, Heaven Classic Fashions International"
 page+="<h3>Copy To WhatsApp</h3><textarea id='hcf-copy' style='height:160px'>"+ct+"</textarea>"
 page+="<button onclick=\"let t=document.getElementById('hcf-copy');t.select();document.execCommand('copy');alert('Copied')\">Copy All</button>"
 page+="<h3>Add New Order For "+name+"</h3>"+order_form(name)
 page+="<a href=/orders style='"+MAROON_BTN+"'>Back To Customers</a>"
 page+="<a href=/admin style='"+GOLD_BTN+"'>Home</a></div>"
 return page+INSTALL_JS+OFF
@app.route("/customer-pay/<name>",methods=["POST"])
def customer_pay(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 amount=clean_num(request.form.get("amount","0"),0)
 if amount>0:
  now=kampala_now()
  q("INSERT INTO order_payments (customer,amount,date,time) VALUES (%s,%s,%s,%s)",
    (name,amount,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
 return redirect("/customer/"+u(name))
@app.route("/order-payment-delete/<int:pid>")
def order_payment_delete(pid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM order_payments WHERE id=%s",(pid,))
 return redirect("/customer/"+u(request.args.get("customer","")))
@app.route("/customer-delete/<name>")
def customer_delete(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM orders WHERE customer=%s",(name,))
 q("DELETE FROM order_payments WHERE customer=%s",(name,))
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
   q("INSERT INTO credits (customer,amount,note,date,time) VALUES (%s,%s,%s,%s,%s)",
     (customer,amount,note,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/credits")
 cr=q("SELECT * FROM credits ORDER BY id DESC")
 pays=q("SELECT * FROM credit_payments ORDER BY id DESC")
 total=sum(int(val(c,'amount') or 0) for c in cr)
 page=header("CREDITS")+topbar("ADMIN")+nav_bar()+NET+bell_box("ADMIN")
 page+="<div class=card>"+SMALL_LOGO+CLOCK+"<h2>CREDITS</h2>"
 page+="<div style='background:linear-gradient(135deg,#b9f2c8,#5CFF9D);border-radius:18px;padding:15px;text-align:center'>"
 page+="<b style='color:#d32f2f;font-size:20px'>TOTAL CREDITS: UGX "+fmt(total)+"</b></div>"
 page+="<a href=/orders style='"+MAROON_BTN+"'>Open Orders</a>"
 page+="<h3>Add Credit</h3><form method=POST>"
 page+="<input name=customer placeholder='Customer name' required>"
 page+="<input name=amount type=number placeholder='Amount UGX' required>"
 page+="<input name=note placeholder='Reason / Note'><button>+ Add Credit</button></form><h3>All Credits</h3>"
 for c in cr:
  cid=val(c,'id');my=[p for p in pays if val(p,'credit_id')==cid]
  paid_total=sum(int(val(p,'amount') or 0) for p in my)
  page+="<div style='border:2px solid #1ABC9C;border-radius:18px;padding:13px;margin:12px 0;background:rgba(255,255,255,.65)'>"
  page+="<b>"+str(val(c,'customer'))+"</b> <a class=del href=/credit-delete/"+str(cid)+">Delete</a><br>"
  page+="<small>"+str(val(c,'date'))+" "+str(val(c,'time'))+"</small><br>"
  page+="<b style='color:#d32f2f'>Balance: UGX "+fmt(val(c,'amount'))+"</b><br>"
  page+="Paid so far: UGX "+fmt(paid_total)+"<br>"+str(val(c,'note'))
  page+="<form method=POST action=/credit-reduce/"+str(cid)+">"
  page+="<input name=amount type=number placeholder='Amount paid now'><button>Subtract</button></form>"
  for p in my:
   page+="<div style='display:flex;justify-content:space-between;background:#e8fff2;padding:8px;border-radius:10px;margin:5px 0'>"
   page+="<span>"+str(val(p,'date'))+" "+str(val(p,'time'))+"</span><b>UGX "+fmt(val(p,'amount'))+"</b></div>"
  page+="</div>"
 page+="<a href=/admin style='"+BLUE_BTN+"'>Back Home</a></div>"
 return page+INSTALL_JS+OFF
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
  bal=int(val(rows[0],'amount') or 0);pay=min(amount,bal);now=kampala_now()
  q("INSERT INTO credit_payments (credit_id,customer,amount,date,time) VALUES (%s,%s,%s,%s,%s)",
    (cid,val(rows[0],'customer'),pay,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  q("UPDATE credits SET amount=%s WHERE id=%s",(bal-pay,cid))
 return redirect("/credits")
@app.route("/message-delete/<int:mid>")
def message_delete(mid):
 if "shop" not in session:
  return redirect("/")
 me=session.get("shop");rows=q("SELECT * FROM messages WHERE id=%s",(mid,))
 if rows and (me=="ADMIN" or str(val(rows[0],'sender'))==me):
  q("DELETE FROM messages WHERE id=%s",(mid,))
  q("DELETE FROM reads WHERE msg_id=%s",(mid,))
 return redirect("/messages")
@app.route("/message-edit/<int:mid>",methods=["POST"])
def message_edit(mid):
 if "shop" not in session:
  return redirect("/")
 me=session.get("shop");new=request.form.get("message","").strip()
 rows=q("SELECT * FROM messages WHERE id=%s",(mid,))
 if rows and new and str(val(rows[0],'sender'))==me:
  if not str(val(rows[0],'message')).startswith("VOICE:"):
   q("UPDATE messages SET message=%s WHERE id=%s",(new,mid))
 return redirect("/messages")
@app.route("/messages",methods=["GET","POST"])
def messages():
 if "shop" not in session:
  return redirect("/")
 me=session.get("shop")
 if request.method=="POST":
  msg=request.form.get("message","").strip();now=kampala_now()
  d=now.strftime("%Y-%m-%d");tm=now.strftime("%H:%M")
  recv=request.form.get("receiver","ALL") if me=="ADMIN" else "ADMIN"
  sql="INSERT INTO messages (sender,receiver,message,date,time) VALUES (%s,%s,%s,%s,%s)"
  if msg:
   q(sql,(me,recv,msg,d,tm))
  aud=request.form.get("audio_data","")
  if aud:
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
  txt=str(val(m,'message'));sender=str(val(m,'sender'));mine=(sender==me)
  align="margin-left:auto;background:linear-gradient(135deg,#dcf8c6,#b9f2c8)" if mine else "margin-right:auto;background:rgba(255,255,255,.92)"
  style="display:none;" if hidden else ""
  cls="msg hcf-msg-item" if hidden else "msg"
  h="<div class='"+cls+"' style='"+style+align+";position:relative;max-width:82%;padding:11px 13px;"
  h+="border-radius:18px;margin-top:10px;margin-bottom:10px;box-shadow:0 6px 16px rgba(0,0,0,.14);word-wrap:break-word'>"
  if mine or me=="ADMIN":
   h+="<a href=/message-delete/"+str(val(m,'id'))+" onclick=\"return confirm('Delete?')\" "
   h+="style='position:absolute;top:-4px;right:-4px;width:13px;height:13px;border-radius:50%;"
   h+="background:red;border:2px solid white;display:block'></a>"
  h+="<b style='color:#07113d'>"+sender+"</b><br>"
  if txt.startswith("VOICE:"):
   h+="<audio controls src='"+txt[6:]+"' style='width:230px;max-width:100%'></audio>"
  else:
   h+="<span style='font-size:16px'>"+txt+"</span>"
   if mine:
    h+=" <span onclick=\"editMsg("+str(val(m,'id'))+",'"+txt.replace("'","")+"')\" "
    h+="style='font-size:10px;color:#777;cursor:pointer;text-decoration:underline'>edit</span>"
  h+="<br><small style='color:#777;float:right'>"+str(val(m,'date'))+" "+str(val(m,'time'))
  h+="</small><div style='clear:both'></div></div>"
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
 page=header("MESSAGES")+NET+"<div class=card>"+SMALL_LOGO+CLOCK
 page+="<h2 style='margin:4px 0 12px'>Messages</h2>"
 page+="<div id='recBar' style='display:none;align-items:center;gap:10px;background:#fff;"
 page+="padding:10px 14px;border-radius:28px;box-shadow:0 10px 25px rgba(0,0,0,.16);margin-bottom:8px'>"
 page+="<span id='trashBtn' style='font-size:24px;cursor:pointer'>🗑️</span>"
 page+="<span style='color:red;font-weight:900'>●</span>"
 page+="<span id='recTime' style='flex:1;font-weight:bold'>0:00</span>"
 page+="<span id='lockInfo' style='font-size:12px;color:#777'>◀ slide to trash &nbsp; ▲ slide to lock 🔒</span>"
 page+="<span id='stopBtn' style='display:none;background:#25D366;color:white;width:42px;height:42px;"
 page+="border-radius:50%;text-align:center;line-height:42px;cursor:pointer'>➤</span></div>"
 page+="<form id='msgForm' method=POST style='display:flex;align-items:flex-end;gap:6px;"
 page+="background:rgba(255,255,255,.92);padding:8px;border-radius:28px;box-shadow:0 10px 25px rgba(0,0,0,.16)'>"
 page+="<input type=hidden id=audio_data name=audio_data value=''>"
 if me=="ADMIN":
  page+="<select name=receiver style='width:62px;flex:0 0 62px;padding:8px 2px;margin:0;"
  page+="border-radius:99px;background:#FFF3CD;font-weight:900;font-size:12px;text-align:center'>"
  page+="<option value='ALL'>ALL</option><option value='Shop 1'>S1</option><option value='Shop 2'>S2</option></select>"
 page+="<textarea id='msgText' name=message rows='1' placeholder='Message' "
 page+="oninput=\"this.style.height='auto';this.style.height=Math.min(this.scrollHeight,120)+'px'\" "
 page+="style='flex:1;min-width:0;border:none;outline:none;background:#f0f2f5;padding:12px 14px;"
 page+="border-radius:22px;margin:0;resize:none;font-size:16px;max-height:120px'></textarea>"
 page+="<span id='micBtn' style='width:46px;height:46px;flex:0 0 46px;border-radius:50%;"
 page+="background:#25D366;color:white;font-size:22px;text-align:center;line-height:46px;"
 page+="cursor:pointer;touch-action:none;user-select:none;-webkit-user-select:none;"
 page+="box-shadow:0 8px 18px rgba(37,211,102,.45)'>🎤</span>"
 page+="<button id='sendBtn' style='display:none;width:46px;height:46px;flex:0 0 46px;"
 page+="border-radius:50%;background:#25D366;color:white;font-size:20px;padding:0;margin:0'>➤</button></form>"
 page+="<p style='text-align:center;font-size:11px;color:#555'>Hold 🎤 to record, slide ◀ trash, slide ▲ lock, release to send</p>"
 page+="<script>function editMsg(id,old){let n=prompt('Edit message',old);if(!n||n==old)return;"
 page+="let f=document.createElement('form');f.method='POST';f.action='/message-edit/'+id;"
 page+="let i=document.createElement('input');i.name='message';i.value=n;f.appendChild(i);"
 page+="document.body.appendChild(f);f.submit()}"
 page+="let txt=document.getElementById('msgText'),mic=document.getElementById('micBtn'),send=document.getElementById('sendBtn');"
 page+="txt.addEventListener('input',function(){if(this.value.trim()){mic.style.display='none';send.style.display='block'}"
 page+="else{mic.style.display='block';send.style.display='none'}});"
 page+="let rec=null,chunks=[],stream=null,startX=0,startY=0,locked=false,cancelled=false,recording=false,timer=null,sec=0;"
 page+="let bar=document.getElementById('recBar'),timeEl=document.getElementById('recTime');"
 page+="function showBar(){bar.style.display='flex';sec=0;timeEl.innerText='0:00';"
 page+="timer=setInterval(function(){sec++;timeEl.innerText=Math.floor(sec/60)+':'+String(sec%60).padStart(2,'0')},1000)}"
 page+="function hideBar(){bar.style.display='none';clearInterval(timer);document.getElementById('stopBtn').style.display='none'}"
 page+="async function startRec(e){if(recording)return;startX=e.clientX;startY=e.clientY;locked=false;cancelled=false;"
 page+="try{stream=await navigator.mediaDevices.getUserMedia({audio:true})}catch(err){alert('Allow mic');return}"
 page+="rec=new MediaRecorder(stream);chunks=[];rec.ondataavailable=ev=>chunks.push(ev.data);"
 page+="rec.onstop=function(){stream.getTracks().forEach(t=>t.stop());recording=false;hideBar();mic.innerText='🎤';"
 page+="if(cancelled||!chunks.length)return;let r=new FileReader();"
 page+="r.onload=function(){document.getElementById('audio_data').value=r.result;document.getElementById('msgForm').submit()};"
 page+="r.readAsDataURL(new Blob(chunks,{type:'audio/webm'}))};"
 page+="rec.start();recording=true;mic.innerText='🔴';showBar()}"
 page+="function moveRec(e){if(!recording||locked)return;let dx=e.clientX-startX,dy=e.clientY-startY;"
 page+="if(dx<-70){cancelled=true;document.getElementById('lockInfo').innerText='🗑️ Release to trash'}"
 page+="else if(dy<-70){locked=true;document.getElementById('lockInfo').innerText='🔒 Locked';"
 page+="document.getElementById('stopBtn').style.display='block'}else{cancelled=false}}"
 page+="function endRec(){if(!recording||locked)return;if(rec&&rec.state!='inactive')rec.stop()}"
 page+="mic.addEventListener('pointerdown',function(e){e.preventDefault();mic.setPointerCapture(e.pointerId);startRec(e)});"
 page+="mic.addEventListener('pointermove',moveRec);mic.addEventListener('pointerup',endRec);"
 page+="mic.addEventListener('pointercancel',endRec);"
 page+="document.getElementById('trashBtn').addEventListener('click',function(){cancelled=true;locked=false;if(rec&&rec.state!='inactive')rec.stop()});"
 page+="document.getElementById('stopBtn').addEventListener('click',function(){cancelled=false;locked=false;if(rec&&rec.state!='inactive')rec.stop()});</script>"
 page+="<div style='margin-top:14px'>"+html+"</div>"
 back="/admin" if me=="ADMIN" else "/shop"
 page+="<a href="+back+" style='"+BLUE_BTN+"'>Back</a><a href=/logout style='"+RED_BTN+"'>Logout</a></div>"
 page+="<script>setTimeout(function(){location.reload()},300000)</script>"
 return page+INSTALL_JS+OFF
try:
 with app.app_context():
  init_db()
except Exception as e:
 print("DB not ready:",e)
if __name__=="__main__":
 port=int(os.environ.get("PORT",5000))
 app.run(host="0.0.0.0",port=port)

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
 q("CREATE TABLE IF NOT EXISTS order_payments("
   "id SERIAL PRIMARY KEY,customer TEXT,"
   "amount INT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS credits("
   "id SERIAL PRIMARY KEY,customer TEXT,"
   "amount INT,note TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS credit_payments("
   "id SERIAL PRIMARY KEY,credit_id INT,"
   "customer TEXT,amount INT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS customers("
   "id SERIAL PRIMARY KEY,name TEXT UNIQUE)")
 q("CREATE TABLE IF NOT EXISTS expenses("
   "id SERIAL PRIMARY KEY,reason TEXT,amount INT,"
   "shop TEXT,date TEXT,time TEXT)")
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
font-size:32px;font-weight:900;color:#07113d;
box-shadow:0 0 35px rgba(255,215,0,.75);
border:2px solid #fff'>HCFI</div>
<div style='font-size:25px;font-weight:900;
color:#07113d;margin-top:12px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:4px;color:#B8860B;
font-weight:800;font-size:13px'>
FASHIONS INTERNATIONAL</div></div>"""
SMALL_LOGO="""
<div style='text-align:center;padding:8px'>
<div style='width:64px;height:64px;margin:auto;
border-radius:50%;
background:radial-gradient(circle at 30% 25%,
#FFF3A0,#FFD700 45%,#B8860B);
display:flex;align-items:center;justify-content:center;
font-size:20px;font-weight:900;color:#07113d;
border:2px solid #fff'>HCFI</div>
<div style='font-weight:900;color:#07113d;
margin-top:6px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:3px;color:#B8860B;
font-weight:800;font-size:10px'>
FASHIONS INTERNATIONAL</div></div>"""
GOLD_BTN=(
"display:block;text-align:center;"
"background:linear-gradient(135deg,#FFE873,#FFD700,#E6A817);"
"color:#07113d;font-weight:900;padding:15px;"
"border-radius:16px;text-decoration:none;margin:12px 0")
SMALL_BTN=(
"display:block;margin:8px auto;"
"background:rgba(255,243,205,.9);color:#07113d;"
"font-weight:800;padding:7px 18px;"
"border:1px solid #FFD700;border-radius:99px;"
"font-size:13px;width:auto")
CLOCK="""
<div style='text-align:center;margin:12px 0;
background:linear-gradient(135deg,#07113d,#2a0a4a);
color:#FFD700;border-radius:18px;padding:12px'>
<div style='font-size:11px;letter-spacing:3px;
color:white;font-weight:800'>KAMPALA TIME</div>
<div id='hcf-clock' style='font-size:34px;
font-weight:900'>--:--:--</div>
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
hcfClock();setInterval(hcfClock,1000);
</script>"""
def nav_bar():
 s=("flex:1;text-align:center;padding:11px 0;"
 "font-weight:900;color:#07113d;text-decoration:none;"
 "border-radius:99px;"
 "background:linear-gradient(135deg,#FFE873,#FFD700)")
 h="<div style='display:flex;gap:8px;"
 h+="max-width:760px;margin:12px auto;padding:8px;"
 h+="background:rgba(255,255,255,.18);border-radius:99px'>"
 h+="<a href=/admin style='"+s+"'>H</a>"
 h+="<a href='/records?shop=Shop%201' style='"+s+"'>S1</a>"
 h+="<a href='/records?shop=Shop%202' style='"+s+"'>S2</a>"
 h+="<a href=/messages style='"+s+"'>M</a></div>"
 return h
def header(title):
 h="<!DOCTYPE html><html><head>"
 h+="<meta charset='utf-8'>"
 h+="<meta name='viewport' "
 h+="content='width=device-width,initial-scale=1'>"
 h+="<title>"+title+" - Heaven Classic</title>"
 h+="<link rel='manifest' href='/manifest.json'>"
 h+="<link rel='icon' href='/icon.svg'>"
 h+="<meta name='theme-color' content='#07113d'>"
 h+="<style>*{box-sizing:border-box}"
 h+="body{font-family:Arial,sans-serif;margin:0;"
 h+="padding:14px;color:#101633;min-height:100vh;"
 h+="background:linear-gradient(160deg,"
 h+="rgba(3,7,31,.82),rgba(42,10,74,.78)),"
 h+="url('https://images.unsplash.com/"
 h+="photo-1441986300917-64674bd600d8"
 h+="?w=1600&q=80&auto=format&fit=crop');"
 h+="background-size:cover;background-attachment:fixed}"
 h+=".card{position:relative;"
 h+="background:rgba(255,255,255,.85);"
 h+="backdrop-filter:blur(22px);"
 h+="max-width:760px;margin:auto;padding:20px;"
 h+="border-radius:28px;"
 h+="box-shadow:0 28px 65px rgba(0,0,0,.5)}"
 h+="h2,h3{text-align:center;color:#07113d}"
 h+="input,select,textarea{width:100%;padding:13px;"
 h+="margin:7px 0;border:1px solid #ddd;"
 h+="border-radius:14px;font-size:16px;"
 h+="background:rgba(255,255,255,.85)}"
 h+="button{width:100%;padding:14px;margin:8px 0;"
 h+="border:none;border-radius:16px;"
 h+="background:linear-gradient(135deg,#16247c,#07113d);"
 h+="color:white;font-weight:900;font-size:16px}"
 h+="table{width:100%;border-collapse:collapse}"
 h+="th,td{padding:9px;text-align:left;"
 h+="border-bottom:1px solid rgba(7,17,61,.1)}"
 h+="th{background:#07113d;color:#FFD700}"
 h+=".wrap{overflow-x:auto;border-radius:14px;"
 h+="background:rgba(255,255,255,.55)}"
 h+=".del{color:#d32f2f;font-weight:bold;"
 h+="text-decoration:none}"
 h+=".topbar{position:relative;max-width:760px;"
 h+="margin:0 auto 10px;color:white;padding:13px 16px;"
 h+="border-radius:18px;display:flex;"
 h+="justify-content:space-between;font-size:12px;"
 h+="font-weight:800;background:rgba(255,255,255,.16)}"
 h+=".topbar b{color:#FFD700}"
 h+="</style></head><body>"
 return h
def topbar(me):
 return ("<div class=topbar><span><b>HCFI</b> "
 "HEAVEN CLASSIC</span><span>"+str(me)+"</span></div>")
NET="""
<div id='net' style='text-align:center;
font-weight:900;margin:8px'></div>
<script>
function net(){
let e=document.getElementById('net');
e.innerText=navigator.onLine?
'● Online':'● OFFLINE - sales save on phone';
e.style.color=navigator.onLine?'#5CFF9D':'#FF6B6B'}
window.addEventListener('online',net);
window.addEventListener('offline',net);net();
</script>"""
OFF="""
<script>
function hcfGet(){
try{return JSON.parse(
localStorage.getItem('hcf_pending')||'[]')}
catch(e){return[]}}
function hcfSet(p){
localStorage.setItem('hcf_pending',JSON.stringify(p))}
async function hcfSync(){
let p=hcfGet();
if(!p.length||!navigator.onLine)return;
try{
let r=await fetch('/sync',{method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify(p)});
if(r.ok){hcfSet([]);location.reload()}
}catch(e){}}
window.addEventListener('online',hcfSync);
setTimeout(hcfSync,1500);
</script></body></html>"""
INSTALL_JS="""
<script>
if('serviceWorker' in navigator){
navigator.serviceWorker.register('/sw.js')}
</script>"""
@app.route("/icon.svg")
def icon():
 svg="<svg xmlns='http://www.w3.org/2000/svg' "
 svg+="viewBox='0 0 512 512'>"
 svg+="<rect width='512' height='512' rx='110' "
 svg+="fill='#07113d'/>"
 svg+="<circle cx='256' cy='225' r='150' "
 svg+="fill='#FFD700' stroke='white' stroke-width='10'/>"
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
 "short_name":"Heaven Classic","start_url":"/",
 "scope":"/","display":"standalone",
 "background_color":"#07113d","theme_color":"#07113d",
 "icons":[{"src":"/icon.svg","sizes":"any",
 "type":"image/svg+xml","purpose":"any maskable"}]})
@app.route("/sw.js")
def sw():
 code="self.addEventListener('install',"
 code+="e=>{self.skipWaiting()});"
 code+="self.addEventListener('fetch',e=>{"
 code+="e.respondWith(fetch(e.request))})"
 return Response(code,mimetype="application/javascript")
@app.route("/sync",methods=["POST"])
def sync():
 data=request.get_json(silent=True) or []
 for s in data:
  try:
   q("INSERT INTO sales"
     "(shop,item,qty,price,date,time,client_id) "
     "VALUES(%s,%s,%s,%s,%s,%s,%s) "
     "ON CONFLICT(client_id) DO NOTHING",
     (s.get("shop"),s.get("item"),
      clean_num(s.get("qty"),1),
      clean_num(s.get("price"),0),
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
  page=header("LOGIN")+"<div class=card>"+BIG_LOGO
  page+="<p style='text-align:center;color:red'>Wrong PIN</p>"
  page+="<form method=POST><input name=pin type=password "
  page+="inputmode=numeric placeholder='Enter PIN' required>"
  page+="<button>Enter</button></form></div>"+OFF
  return page
 if session.get("shop")=="ADMIN":
  return redirect("/admin")
 if session.get("shop"):
  return redirect("/shop")
 page=header("LOGIN")+NET+"<div class=card>"+BIG_LOGO+CLOCK
 page+="<form method=POST><input name=pin type=password "
 page+="inputmode=numeric placeholder='Enter PIN' required>"
 page+="<button>Enter</button></form></div>"
 page+=INSTALL_JS+OFF
 return page
def monthly_text(mstr,mname):
 sales=q("SELECT * FROM sales WHERE date LIKE %s "
         "ORDER BY date,id",(mstr+"%",))
 total=t1=t2=0
 text="HEAVEN CLASSIC FASHIONS INTERNATIONAL\n"
 text+="Monthly Report - "+mname+"\n\n"
 for s in sales:
  amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
  total+=amt
  if str(val(s,'shop'))=="Shop 1":
   t1+=amt
  else:
   t2+=amt
  text+=str(val(s,'date'))+" - "+str(val(s,'shop'))
  text+=" - "+str(val(s,'item'))+" - "
  text+=str(val(s,'qty'))+" x "+fmt(val(s,'price'))
  text+=" = "+fmt(amt)+" UGX\n"
 ex=q("SELECT * FROM expenses WHERE date LIKE %s",(mstr+"%",))
 et=sum(int(val(e,'amount') or 0) for e in ex)
 text+="\nShop 1: "+fmt(t1)+" UGX\nShop 2: "+fmt(t2)
 text+=" UGX\nSALES TOTAL: "+fmt(total)+" UGX\n"
 text+="EXPENSES: "+fmt(et)+" UGX\n"
 text+="PROFIT: "+fmt(total-et)+" UGX"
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
@app.route("/email-report",methods=["POST"])
def email_report_route():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 now=kampala_now()
 d=now.replace(day=1)-timedelta(days=1) \
   if request.form.get("month")=="last" else now
 result=email_report(d.strftime("%Y-%m"),d.strftime("%B %Y"))
 page=header("EMAIL")+topbar("ADMIN")+NET
 page+="<div class=card>"+BIG_LOGO+"<h2>Email Report</h2>"
 page+="<p style='text-align:center'><b>"+result+"</b></p>"
 page+="<p style='text-align:center'>"
 page+="<a href=/admin>Back Home</a></p></div>"+OFF
 return page
def bell_box(me):
 if me=="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN' "
   "AND id NOT IN (SELECT msg_id FROM reads "
   "WHERE reader='ADMIN') ORDER BY id DESC LIMIT 1")
 else:
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' "
   "AND (receiver=%s OR receiver='ALL') "
   "AND id NOT IN (SELECT msg_id FROM reads "
   "WHERE reader=%s) ORDER BY id DESC LIMIT 1",(me,me))
 if not msgs:
  return ("<div style='text-align:center;"
   "background:rgba(255,255,255,.9);padding:10px;"
   "border-radius:14px;margin:10px 0'>"
   "No new messages</div>")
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
  if item and price>0 and qty>0:
   tm=kampala_now().strftime("%H:%M")
   cid=shop_name+"-"+str(datetime.now().timestamp())
   q("INSERT INTO sales "
     "(shop,item,qty,price,date,time,client_id) "
     "VALUES (%s,%s,%s,%s,%s,%s,%s)",
     (shop_name,item,qty,price,today,tm,cid))
  return redirect("/shop")
 sales=q("SELECT * FROM sales WHERE shop=%s "
         "AND date=%s ORDER BY id DESC",(shop_name,today))
 total=0
 rows=""
 for s in sales:
  amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
  total+=amt
  rows+="<tr><td>"+str(val(s,'time'))+"</td><td>"
  rows+=str(val(s,'item'))+"</td><td>"+str(val(s,'qty'))
  rows+="</td><td>UGX "+fmt(amt)+"</td>"
  rows+="<td><a class=del href=/delete/"
  rows+=str(val(s,'id'))+">Delete</a></td></tr>"
 if not rows:
  rows="<tr><td colspan=5>No sales yet</td></tr>"
 page=header(shop_name)+topbar(shop_name)+NET
 page+=bell_box(shop_name)
 page+="<div class=card>"+SMALL_LOGO+CLOCK
 page+="<h2>"+shop_name+"</h2>"
 page+="<p style='text-align:center'>"+today+"<br>"
 page+="<b>Today: UGX "+fmt(total)+"</b></p>"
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
 page+="<th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"
 page+=rows+"</table></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/messages>Messages</a> | "
 page+="<a href=/logout>Logout</a></p></div>"
 page+="<script>document.getElementById('hcf-sale-form')"
 page+=".addEventListener('submit',function(e){"
 page+="if(!navigator.onLine){e.preventDefault();"
 page+="let now=new Date();"
 page+="let sale={shop:'"+shop_name+"',"
 page+="item:document.getElementById('hcf-item').value,"
 page+="qty:document.getElementById('hcf-qty').value,"
 page+="price:document.getElementById('hcf-price').value,"
 page+="date:now.toISOString().slice(0,10),"
 page+="time:now.toLocaleTimeString('en-GB',"
 page+="{hour:'2-digit',minute:'2-digit'}),"
 page+="client_id:'offline-'+Date.now()};"
 page+="let p=hcfGet();p.push(sale);hcfSet(p);"
 page+="alert('Saved OFFLINE');location.reload()}});"
 page+="</script>"+INSTALL_JS+OFF
 return page
@app.route("/delete/<int:sale_id>")
def delete_sale(sale_id):
 if "shop" not in session:
  return redirect("/")
 q("DELETE FROM sales WHERE id=%s",(sale_id,))
 return redirect("/admin" if session.get("shop")=="ADMIN"
                 else "/shop")
@app.route("/logout")
def logout():
 session.clear()
 return redirect("/")
def shop_list_html(title,rows_list,div_id):
 if not rows_list:
  return "<h3>"+title+"</h3><p>No sales yet</p>"
 h="<h3>"+title+"</h3><div class=wrap><table>"
 h+="<tr><th>Time</th><th>Item</th><th>Qty</th>"
 h+="<th>Total</th><th></th></tr>"
 h+="".join(rows_list[:5])+"</table></div>"
 if len(rows_list)>5:
  h+="<div id='"+div_id+"' style='display:none'>"
  h+="<div class=wrap><table>"
  h+="".join(rows_list[5:])+"</table></div></div>"
  h+="<button onclick=\"let e=document.getElementById('"
  h+=div_id+"');e.style.display=e.style.display=='none'"
  h+="?'block':'none'\" style='"+SMALL_BTN+"'>Show More</button>"
 return h
@app.route("/admin")
def admin():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 today=kampala_now().strftime("%Y-%m-%d")
 sales=q("SELECT * FROM sales WHERE date=%s "
         "ORDER BY id DESC",(today,))
 t1=t2=0
 rows1=[]
 rows2=[]
 for s in sales:
  amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
  row="<tr><td>"+str(val(s,'time'))+"</td><td>"
  row+=str(val(s,'item'))+"</td><td>"+str(val(s,'qty'))
  row+="</td><td>UGX "+fmt(amt)+"</td>"
  row+="<td><a class=del href=/delete/"
  row+=str(val(s,'id'))+">Delete</a></td></tr>"
  if str(val(s,'shop'))=="Shop 1":
   t1+=amt
   rows1.append(row)
  else:
   t2+=amt
   rows2.append(row)
 ao=q("SELECT * FROM orders")
 opays=q("SELECT * FROM order_payments")
 ot=sum(int(val(o,'total') or 0) for o in ao)
 op=sum(int(val(o,'paid') or 0) for o in ao)
 op+=sum(int(val(p,'amount') or 0) for p in opays)
 ob=ot-op
 ct=sum(int(val(c,'amount') or 0)
        for c in q("SELECT * FROM credits"))
 ex=q("SELECT * FROM expenses WHERE date=%s",(today,))
 et=sum(int(val(e,'amount') or 0) for e in ex)
 page=header("ADMIN")+topbar("ADMIN")+nav_bar()+NET
 page+=bell_box("ADMIN")
 page+="<div class=card>"+BIG_LOGO+CLOCK
 page+="<p style='text-align:center'>Today: "+today+"</p>"
 page+="<div style='background:#07113d;color:white;"
 page+="border-radius:20px;padding:16px;text-align:center'>"
 page+="Shop 1: <b style='color:#FFD700'>UGX "+fmt(t1)
 page+="</b><br>Shop 2: <b style='color:#FFD700'>UGX "
 page+=fmt(t2)+"</b><br><span style='font-size:20px'>"
 page+="Sales: <b style='color:#FFD700'>UGX "
 page+=fmt(t1+t2)+"</b></span><br>"
 page+="Expenses Today: UGX "+fmt(et)+"<br>"
 page+="<b>Profit Today: UGX "+fmt(t1+t2-et)+"</b></div>"
 page+=shop_list_html("SHOP 1 List",rows1,"more1")
 page+=shop_list_html("SHOP 2 List",rows2,"more2")
 page+="<a href=/orders style='"+GOLD_BTN+"'>"
 page+="Orders - Balance UGX "+fmt(ob)+"</a>"
 page+="<a href=/credits style='"+GOLD_BTN+"'>"
 page+="Credits - UGX "+fmt(ct)+"</a>"
 page+="<a href=/expenses style='"+GOLD_BTN+"'>"
 page+="Expenses</a>"
 page+="<p style='text-align:center'>"
 page+="<a href=/logout>Logout</a></p></div>"
 page+=INSTALL_JS+OFF
 return page
@app.route("/expenses",methods=["GET","POST"])
def expenses():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 if request.method=="POST":
  reason=request.form.get("reason","").strip()
  amount=clean_num(request.form.get("amount","0"),0)
  shop_name=request.form.get("shop","ADMIN")
  if reason and amount>0:
   now=kampala_now()
   q("INSERT INTO expenses(reason,amount,shop,date,time) "
     "VALUES(%s,%s,%s,%s,%s)",
     (reason,amount,shop_name,
      now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/expenses")
 mstr=kampala_now().strftime("%Y-%m")
 ex=q("SELECT * FROM expenses WHERE date LIKE %s "
      "ORDER BY id DESC",(mstr+"%",))
 total=sum(int(val(e,'amount') or 0) for e in ex)
 page=header("EXPENSES")+topbar("ADMIN")+NET
 page+="<div class=card>"+SMALL_LOGO+CLOCK
 page+="<h2>EXPENSES - ADMIN ONLY</h2>"
 page+="<p style='text-align:center'>"
 page+="<b style='color:#d32f2f;font-size:20px'>"
 page+="THIS MONTH: UGX "+fmt(total)+"</b></p>"
 page+="<form method=POST>"
 page+="<input name=reason placeholder='Reason e.g. Transport' required>"
 page+="<input name=amount type=number "
 page+="placeholder='Amount UGX' required>"
 page+="<select name=shop><option>ADMIN</option>"
 page+="<option>Shop 1</option><option>Shop 2</option></select>"
 page+="<button>+ Add Expense</button></form>"
 for e in ex:
  page+="<div style='display:flex;justify-content:space-between;"
  page+="background:#fff3cd;padding:10px;border-radius:12px;"
  page+="margin:6px 0'><span>"+str(val(e,'date'))+" "
  page+=str(val(e,'time'))+" - "+str(val(e,'reason'))
  page+=" ("+str(val(e,'shop'))+")</span>"
  page+="<span><b>UGX "+fmt(val(e,'amount'))+"</b> "
  page+="<a class=del href=/expense-delete/"
  page+=str(val(e,'id'))+">Delete</a></span></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/admin>Back Home</a></p></div>"
 page+=INSTALL_JS+OFF
 return page
@app.route("/expense-delete/<int:eid>")
def expense_delete(eid):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 q("DELETE FROM expenses WHERE id=%s",(eid,))
 return redirect("/expenses")
@app.route("/records")
def records():
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 shop_filter=request.args.get("shop","Shop 1")
 short="S1" if shop_filter=="Shop 1" else "S2"
 now=kampala_now()
 text,mtotal,mt1,mt2,mcount=monthly_text(
  now.strftime("%Y-%m"),now.strftime("%B %Y"))
 wa="https://wa.me/?text="+urllib.parse.quote(text)
 ago=(now-timedelta(days=30)).strftime("%Y-%m-%d")
 sales=q("SELECT * FROM sales WHERE shop=%s "
         "AND date>=%s ORDER BY date DESC,id DESC",
         (shop_filter,ago))
 from collections import OrderedDict
 by_date=OrderedDict()
 for s in sales:
  by_date.setdefault(str(val(s,'date')),[]).append(s)
 page=header(short)+topbar("ADMIN")+NET
 page+="<div class=card>"+SMALL_LOGO
 page+="<h2>"+short+" Records</h2>"
 page+="<textarea style='height:150px'>"+text+"</textarea>"
 page+="<a href='"+wa+"' target='_blank' "
 page+="style='display:block;text-align:center;"
 page+="background:#25D366;color:white;font-weight:900;"
 page+="padding:15px;border-radius:16px;"
 page+="text-decoration:none'>Send Report To WhatsApp</a>"
 page+="<form method=POST action=/email-report>"
 page+="<input type=hidden name=month value='current'>"
 page+="<button>Send Report To Email</button></form>"
 for d,items in by_date.items():
  day_total=sum(int(val(s,'qty') or 0)*
                int(val(s,'price') or 0) for s in items)
  page+="<h3 style='background:#07113d;color:#FFD700;"
  page+="padding:11px;border-radius:12px'>"+d
  page+=" - UGX "+fmt(day_total)+"</h3>"
  page+="<div class=wrap><table><tr><th>Time</th>"
  page+="<th>Item</th><th>Qty</th><th>Total</th></tr>"
  for s in items:
   amt=int(val(s,'qty') or 0)*int(val(s,'price') or 0)
   page+="<tr><td>"+str(val(s,'time'))+"</td><td>"
   page+=str(val(s,'item'))+"</td><td>"+str(val(s,'qty'))
   page+="</td><td>UGX "+fmt(amt)+"</td></tr>"
  page+="</table></div>"
 page+="<p style='text-align:center'>"
 page+="<a href=/admin>Back Home</a></p></div>"
 page+=INSTALL_JS+OFF
 return page
def order_form(customer):
 p="<form method=POST action=/orders>"
 p+="<input type=hidden name=customer value='"+customer+"'>"
 p+="<div id='types'><div style='border:1px solid #e3e8ff;"
 p+="padding:12px;border-radius:16px;margin:8px 0'>"
 p+="<b>Type 1</b>"
 p+="<input name=item placeholder='Type name' required>"
 p+="<input name=qty type=number placeholder='Pieces' required>"
 p+="<input name=price type=number placeholder='Price per piece' required>"
 p+="</div></div>"
 p+="<button type=button onclick='addType()'>+ Add Another Type</button>"
 p+="<input name=paid type=number placeholder='Paid now (0 if none)' value='0'>"
 p+="<button>+ Save Order</button></form>"
 p+="<script>let tc=1;function addType(){tc++;"
 p+="let d=document.createElement('div');"
 p+="d.innerHTML='<b>Type '+tc+'</b>"
 p+="<input name=item placeholder=\"Type name\">"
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
  qtys=request.form.getlist("qty")
  prices=request.form.getlist("price")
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
   sql="INSERT INTO orders (customer,item,qty,price,total,paid,"
   sql+="balance,status,shop,date,time,group_id) "
   sql+="VALUES (%s,%s,%s,%s,%s,0,%s,'OPEN','ADMIN',%s,%s,%s)"
   q(sql,(customer,item,qty,price,total,total,
    now.strftime("%Y-%m-%d"),now.strftime("%H:%M"),gid))
  paid_now=clean_num(request.form.get("paid","0"),0)
  if paid_now>0:
   q("INSERT INTO order_payments (customer,amount,date,time) "
     "VALUES (%s,%s,%s,%s)",(customer,paid_now,
     now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/customer/"+u(customer))
 names=[str(val(r,'name')) for r in q("SELECT * FROM customers ORDER BY name")]
 ao=q("SELECT * FROM orders ORDER BY id DESC")
 for o in ao:
  n=str(val(o,'customer'))
  if n and n not in names:
   names.append(n);save_customer(n)
 search=request.args.get("q","").strip().lower()
 rows="";to=tp=tb=0
 for n in sorted(names):
  total,paid,bal,pays=customer_totals(n)
  to+=total;tp+=paid;tb+=bal
  if search and search not in n.lower():
   continue
  rows+="<tr><td><a href='/customer/"+u(n)+"'>"+n+"</a></td>"
  rows+="<td>UGX "+fmt(total)+"</td><td>UGX "+fmt(paid)+"</td>"
  rows+="<td><b>UGX "+fmt(bal)+"</b></td>"
  rows+="<td><a class=del href='/customer-delete/"+u(n)+"' "
  rows+="onclick=\"return confirm('Delete customer and orders?')\">Delete</a></td></tr>"
 if rows=="":
  rows="<tr><td colspan=5>No customers</td></tr>"
 page=header("ORDERS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card>"+SMALL_LOGO+CLOCK+"<h2>ORDERS - ADMIN ONLY</h2>"
 page+="<p style='text-align:center'><b>All Orders: UGX "+fmt(to)+"</b><br>"
 page+="<b>All Paid: UGX "+fmt(tp)+"</b><br>"
 page+="<b style='color:#d32f2f'>Final Balance: UGX "+fmt(tb)+"</b></p>"
 page+="<form method=GET><input name=q placeholder='Search customer'>"
 page+="<button>Search</button></form>"
 page+="<h3>Add New Customer</h3><form method=POST>"
 page+="<input name=new_customer placeholder='New customer name' required>"
 page+="<button>+ Add Customer</button></form><h3>Saved Customers</h3>"
 page+="<div class=wrap><table><tr><th>Customer</th><th>Total</th>"
 page+="<th>Paid</th><th>Balance</th><th></th></tr>"+rows+"</table></div>"
 page+="<p style='text-align:center'><a href=/admin>Back Home</a></p></div>"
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
  gid=str(val(o,'group_id') or ("old-"+str(val(o,'id'))))
  groups.setdefault(gid,[]).append(o)
 page=header(name)+topbar("ADMIN")+NET
 page+="<div class=card>"+SMALL_LOGO+"<h2>"+name+"</h2>"
 page+="<div style='background:#07113d;color:white;border-radius:18px;"
 page+="padding:16px;text-align:center'>"
 page+="ALL ORDERS TOTAL: <b style='color:#FFD700'>UGX "+fmt(total)+"</b><br>"
 page+="ALL PAYMENTS: <b style='color:#5CFF9D'>UGX "+fmt(paid)+"</b><br>"
 page+="<span style='font-size:21px'>FINAL BALANCE: "
 page+="<b style='color:#FFD700'>UGX "+fmt(balance)+"</b></span></div>"+CLOCK
 page+="<h3>Add Payment</h3>"
 page+="<form method=POST action='/customer-pay/"+u(name)+"'>"
 page+="<input name=amount type=number placeholder='How much did she pay?' required>"
 page+="<button style='background:#1ABC9C'>+ Add Payment To Final Total</button></form>"
 page+="<h3>Payment Dates</h3>"
 if not pays:
  page+="<p style='text-align:center'>No new payments recorded yet</p>"
 for p in pays:
  page+="<div style='display:flex;justify-content:space-between;"
  page+="background:#e8fff2;padding:10px;border-radius:10px;margin:5px 0'>"
  page+="<span>"+str(val(p,'date'))+" "+str(val(p,'time'))+"</span>"
  page+="<b>UGX "+fmt(val(p,'amount'))+"</b>"
  page+="<a class=del href='/order-payment-delete/"+str(val(p,'id'))
  page+="?customer="+u(name)+"'>Delete</a></div>"
 ct="HEAVEN CLASSIC - "+name+"\n"
 num=0
 for gid,items in groups.items():
  num+=1
  gt=sum(int(val(o,'total') or 0) for o in items)
  d=str(val(items[0],'date'))
  page+="<div style='border:2px solid #16247c;border-radius:18px;"
  page+="padding:13px;margin:12px 0'><b>ORDER "+str(num)+" - "+d+"</b> "
  page+="<a class=del href='/order-group-delete/"+gid+"?customer="+u(name)+"'>Delete</a>"
  page+="<div class=wrap><table><tr><th>Type</th><th>Pieces</th>"
  page+="<th>Price</th><th>Total</th></tr>"
  ct+="\nORDER "+str(num)+" - "+d+"\n"
  for o in items:
   page+="<tr><td>"+str(val(o,'item'))+"</td><td>"+str(val(o,'qty'))+"</td>"
   page+="<td>"+fmt(val(o,'price'))+"</td><td>UGX "+fmt(val(o,'total'))+"</td></tr>"
   ct+=str(val(o,'item'))+" - "+str(val(o,'qty'))+" x "
   ct+=fmt(val(o,'price'))+" = "+fmt(val(o,'total'))+"\n"
  page+="</table></div><p><b>Order Total: UGX "+fmt(gt)+"</b></p></div>"
  ct+="Order Total: "+fmt(gt)+"\n"
 if not groups:
  page+="<p style='text-align:center'>No orders yet</p>"
 ct+="\nALL ORDERS: "+fmt(total)+"\nALL PAID: "+fmt(paid)
 ct+="\nFINAL BALANCE: "+fmt(balance)+"\nPayments:\n"
 for p in reversed(pays):
  ct+=str(val(p,'date'))+" - "+fmt(val(p,'amount'))+"\n"
 ct+="Thank you, Heaven Classic Fashions International"
 page+="<h3>Copy To WhatsApp</h3><textarea id='hcf-copy' style='height:160px'>"+ct+"</textarea>"
 page+="<button onclick=\"let t=document.getElementById('hcf-copy');t.select();"
 page+="document.execCommand('copy');alert('Copied')\" style='background:#1ABC9C'>Copy All</button>"
 page+="<h3>Add New Order For "+name+"</h3>"+order_form(name)
 page+="<p style='text-align:center'><a href=/orders>Back To Customers</a> | "
 page+="<a href=/admin>Home</a></p></div>"
 return page+INSTALL_JS+OFF
@app.route("/customer-pay/<name>",methods=["POST"])
def customer_pay(name):
 if session.get("shop")!="ADMIN":
  return redirect("/shop")
 amount=clean_num(request.form.get("amount","0"),0)
 if amount>0:
  now=kampala_now()
  q("INSERT INTO order_payments (customer,amount,date,time) "
    "VALUES (%s,%s,%s,%s)",(name,amount,
    now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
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
   q("INSERT INTO credits (customer,amount,note,date,time) "
     "VALUES (%s,%s,%s,%s,%s)",(customer,amount,note,
     now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/credits")
 cr=q("SELECT * FROM credits ORDER BY id DESC")
 pays=q("SELECT * FROM credit_payments ORDER BY id DESC")
 total=sum(int(val(c,'amount') or 0) for c in cr)
 page=header("CREDITS")+topbar("ADMIN")+NET+bell_box("ADMIN")
 page+="<div class=card>"+SMALL_LOGO+CLOCK+"<h2>CREDITS</h2>"
 page+="<p style='text-align:center'><b style='color:#d32f2f'>"
 page+="TOTAL CREDITS: UGX "+fmt(total)+"</b></p>"
 page+="<h3>Add Credit</h3><form method=POST>"
 page+="<input name=customer placeholder='Customer name' required>"
 page+="<input name=amount type=number placeholder='Amount UGX' required>"
 page+="<input name=note placeholder='Reason / Note'>"
 page+="<button>+ Add Credit</button></form><h3>All Credits</h3>"
 for c in cr:
  cid=val(c,'id')
  my=[p for p in pays if val(p,'credit_id')==cid]
  paid_total=sum(int(val(p,'amount') or 0) for p in my)
  page+="<div style='border:2px solid #1ABC9C;border-radius:18px;"
  page+="padding:13px;margin:12px 0'><b>"+str(val(c,'customer'))+"</b> "
  page+="<a class=del href=/credit-delete/"+str(cid)+">Delete</a><br>"
  page+="<small>"+str(val(c,'date'))+" "+str(val(c,'time'))+"</small><br>"
  page+="<b>Balance: UGX "+fmt(val(c,'amount'))+"</b><br>"
  page+="Paid so far: UGX "+fmt(paid_total)+"<br>"+str(val(c,'note'))
  page+="<form method=POST action=/credit-reduce/"+str(cid)+">"
  page+="<input name=amount type=number placeholder='Amount paid now'>"
  page+="<button style='background:#1ABC9C'>Subtract</button></form>"
  for p in my:
   page+="<div style='display:flex;justify-content:space-between;"
   page+="background:#e8fff2;padding:8px;border-radius:10px;margin:5px 0'>"
   page+="<span>"+str(val(p,'date'))+" "+str(val(p,'time'))+"</span>"
   page+="<b>UGX "+fmt(val(p,'amount'))+"</b></div>"
  page+="</div>"
 page+="<p style='text-align:center'><a href=/admin>Back Home</a></p></div>"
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
  bal=int(val(rows[0],'amount') or 0)
  pay=min(amount,bal)
  now=kampala_now()
  q("INSERT INTO credit_payments (credit_id,customer,amount,date,time) "
    "VALUES (%s,%s,%s,%s,%s)",(cid,val(rows[0],'customer'),pay,
    now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  q("UPDATE credits SET amount=%s WHERE id=%s",(bal-pay,cid))
 return redirect("/credits")
@app.route("/message-delete/<int:mid>")
def message_delete(mid):
 if "shop" not in session:
  return redirect("/")
 me=session.get("shop")
 rows=q("SELECT * FROM messages WHERE id=%s",(mid,))
 if rows and (me=="ADMIN" or str(val(rows[0],'sender'))==me):
  q("DELETE FROM messages WHERE id=%s",(mid,))
  q("DELETE FROM reads WHERE msg_id=%s",(mid,))
 return redirect("/messages")
@app.route("/messages",methods=["GET","POST"])
def messages():
 if "shop" not in session:
  return redirect("/")
 me=session.get("shop")
 if request.method=="POST":
  now=kampala_now()
  recv=request.form.get("receiver","ALL") if me=="ADMIN" else "ADMIN"
  msg=request.form.get("message","").strip()
  aud=request.form.get("audio_data","")
  sql="INSERT INTO messages (sender,receiver,message,date,time) VALUES (%s,%s,%s,%s,%s)"
  if msg:
   q(sql,(me,recv,msg,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  if aud:
   q(sql,(me,recv,"VOICE:"+aud,now.strftime("%Y-%m-%d"),now.strftime("%H:%M")))
  return redirect("/messages")
 if me=="ADMIN":
  all_msgs=q("SELECT * FROM messages ORDER BY id DESC LIMIT 100")
 else:
  all_msgs=q("SELECT * FROM messages WHERE sender=%s OR receiver=%s "
             "OR receiver='ALL' ORDER BY id DESC LIMIT 100",(me,me))
 for m in all_msgs:
  if not q("SELECT * FROM reads WHERE msg_id=%s AND reader=%s",(val(m,'id'),me)):
   q("INSERT INTO reads (msg_id,reader) VALUES (%s,%s)",(val(m,'id'),me))
 page=header("MESSAGES")+NET+"<div class=card>"+SMALL_LOGO+CLOCK
 page+="<h2>Messages</h2>"
 page+="<form id='msgForm' method=POST>"
 page+="<input type=hidden id=audio_data name=audio_data>"
 if me=="ADMIN":
  page+="<select name=receiver><option value='ALL'>ALL</option>"
  page+="<option value='Shop 1'>Shop 1</option>"
  page+="<option value='Shop 2'>Shop 2</option></select>"
 page+="<textarea name=message placeholder='Message'></textarea>"
 page+="<button>Send Message</button>"
 page+="<button type=button id='micBtn' style='background:#25D366'>"
 page+="Hold To Record Voice</button></form>"
 for m in all_msgs:
  txt=str(val(m,'message'))
  page+="<div style='background:white;padding:11px;border-radius:16px;margin:10px 0'>"
  page+="<b>"+str(val(m,'sender'))+"</b> "
  page+="<a class=del href=/message-delete/"+str(val(m,'id'))+">Delete</a><br>"
  if txt.startswith("VOICE:"):
   page+="<audio controls src='"+txt[6:]+"' style='width:100%'></audio>"
  else:
   page+=txt
  page+="<br><small>"+str(val(m,'date'))+" "+str(val(m,'time'))+"</small></div>"
 page+="<script>let rec,chunks=[],stream;"
 page+="let mic=document.getElementById('micBtn');"
 page+="mic.addEventListener('pointerdown',async function(){"
 page+="stream=await navigator.mediaDevices.getUserMedia({audio:true});"
 page+="rec=new MediaRecorder(stream);chunks=[];"
 page+="rec.ondataavailable=e=>chunks.push(e.data);"
 page+="rec.onstop=function(){stream.getTracks().forEach(t=>t.stop());"
 page+="let r=new FileReader();r.onload=function(){"
 page+="document.getElementById('audio_data').value=r.result;"
 page+="document.getElementById('msgForm').submit()};"
 page+="r.readAsDataURL(new Blob(chunks,{type:'audio/webm'}))};"
 page+="rec.start();mic.innerText='Recording... release to send'});"
 page+="mic.addEventListener('pointerup',function(){"
 page+="if(rec&&rec.state!='inactive')rec.stop()});</script>"
 back="/admin" if me=="ADMIN" else "/shop"
 page+="<p style='text-align:center'><a href="+back+">Back</a> | "
 page+="<a href=/logout>Logout</a></p></div>"
 return page+INSTALL_JS+OFF
try:
 with app.app_context():
  init_db()
except Exception as e:
 print("DB not ready:",e)
if __name__=="__main__":
 port=int(os.environ.get("PORT",5000))
 app.run(host="0.0.0.0",port=port)


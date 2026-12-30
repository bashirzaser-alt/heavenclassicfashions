import os,time,urllib.parse,smtplib,csv,io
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
 conn=get_conn();cur=conn.cursor(cursor_factory=RealDictCursor)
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
def get_setting(key,default=""):
 try:
  r=q("SELECT * FROM settings WHERE key=%s",(key,))
  return str(val(r[0],'value')) if r else default
 except:
  return default
def set_setting(key,value):
 q("INSERT INTO settings(key,value) VALUES(%s,%s) "
   "ON CONFLICT(key) DO UPDATE SET value=%s",(key,value,value))
def all_pins():
 pins=dict(PINS)
 try:
  for shop,key in [("Shop 1","pin_shop1"),("Shop 2","pin_shop2"),("ADMIN","pin_admin")]:
   p=get_setting(key,"")
   if p:
    pins={k:v for k,v in pins.items() if v!=shop};pins[p]=shop
 except:
  pass
 return pins
def init_db():
 q("CREATE TABLE IF NOT EXISTS sales(id SERIAL PRIMARY KEY,shop TEXT,item TEXT,qty INT,price INT,date TEXT,time TEXT,client_id TEXT UNIQUE)")
 q("CREATE TABLE IF NOT EXISTS messages(id SERIAL PRIMARY KEY,sender TEXT,receiver TEXT,message TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS reads(id SERIAL PRIMARY KEY,msg_id INT,reader TEXT)")
 q("CREATE TABLE IF NOT EXISTS orders(id SERIAL PRIMARY KEY,customer TEXT,item TEXT,qty INT,price INT,total INT,paid INT,balance INT,status TEXT,shop TEXT,date TEXT,time TEXT,group_id TEXT)")
 q("ALTER TABLE orders ADD COLUMN IF NOT EXISTS group_id TEXT")
 q("ALTER TABLE orders ADD COLUMN IF NOT EXISTS photo TEXT")
 q("CREATE TABLE IF NOT EXISTS order_payments(id SERIAL PRIMARY KEY,customer TEXT,amount INT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS credits(id SERIAL PRIMARY KEY,customer TEXT,amount INT,note TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS credit_payments(id SERIAL PRIMARY KEY,credit_id INT,customer TEXT,amount INT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS customers(id SERIAL PRIMARY KEY,name TEXT UNIQUE)")
 q("ALTER TABLE customers ADD COLUMN IF NOT EXISTS phone TEXT")
 q("CREATE TABLE IF NOT EXISTS expenses(id SERIAL PRIMARY KEY,reason TEXT,amount INT,shop TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS stock(id SERIAL PRIMARY KEY,item TEXT,shop TEXT,qty INT,buy_price INT,sell_price INT,photo TEXT,UNIQUE(item,shop))")
 q("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
def save_customer(name,phone=""):
 name=str(name).strip();phone=str(phone).strip()
 if name:
  q("INSERT INTO customers(name,phone) VALUES(%s,%s) "
    "ON CONFLICT(name) DO UPDATE SET phone=CASE WHEN %s<>'' THEN %s ELSE customers.phone END",
    (name,phone,phone,phone))
def customer_phone(name):
 r=q("SELECT * FROM customers WHERE name=%s",(name,))
 return str(val(r[0],'phone') or "") if r else ""
def wa_number(phone):
 p="".join(c for c in str(phone) if c.isdigit())
 if p.startswith("0"):
  p="256"+p[1:]
 return p
def reduce_stock(shop,item,qty):
 if shop!="Shop 2":
  return
 try:
  q("UPDATE stock SET qty=GREATEST(qty-%s,0) WHERE shop='Shop 2' AND LOWER(item)=LOWER(%s)",(qty,item))
 except:
  pass
BIG_LOGO="""
<div style='text-align:center;padding:16px 10px 8px'>
<div style='width:104px;height:104px;margin:auto;border-radius:50%;
background:radial-gradient(circle at 30% 25%,#FFF3A0,#FFD700 42%,#B8860B 78%,#7a5600);
display:flex;align-items:center;justify-content:center;font-size:32px;font-weight:900;
color:#07113d;border:2px solid #fff;box-shadow:0 0 35px rgba(255,215,0,.75)'>HCFI</div>
<div style='font-size:25px;font-weight:900;color:#07113d;margin-top:12px'>HEAVEN CLASSIC</div>
<div style='letter-spacing:4px;color:#800020;font-weight:900;font-size:13px'>FASHIONS INTERNATIONAL</div>
<div style='width:140px;height:4px;margin:10px auto;border-radius:99px;
background:linear-gradient(90deg,transparent,#FFD700,#d32f2f,#5CFF9D,transparent)'></div></div>"""
SMALL_LOGO="""
<div style='text-align:center;padding:8px'>
<div style='width:64px;height:64px;margin:auto;border-radius:50%;
background:radial-gradient(circle at 30% 25%,#FFF3A0,#FFD700 45%,#B8860B);
display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:900;
color:#07113d;border:2px solid #fff;box-shadow:0 0 25px rgba(255,215,0,.8)'>HCFI</div>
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
WA_BTN=big_btn("linear-gradient(135deg,#5CFF9D,#25D366,#128C4A)","white","#075E33")
SMALL_BTN=("display:block;margin:8px auto;background:linear-gradient(135deg,#FFE873,#FFD700);"
"color:#07113d;font-weight:900;padding:10px 22px;border:1px solid #B8860B;"
"border-radius:99px;font-size:14px;width:auto;box-shadow:0 4px 0 #9a6b00")
CLOCK="""
<div style='text-align:center;margin:12px 0;color:#FFD700;border-radius:18px;padding:12px;
background:linear-gradient(135deg,#07113d,#800020,#2a0a4a);box-shadow:0 12px 25px rgba(0,0,0,.35)'>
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
PHOTO_JS="""
<script>
function photoToText(input,hiddenId){let f=input.files[0];if(!f)return;
let img=new Image();let r=new FileReader();
r.onload=function(){img.onload=function(){
let c=document.createElement('canvas');let s=Math.min(1,700/img.width);
c.width=img.width*s;c.height=img.height*s;
c.getContext('2d').drawImage(img,0,0,c.width,c.height);
document.getElementById(hiddenId).value=c.toDataURL('image/jpeg',0.72)};
img.src=r.result};r.readAsDataURL(f)}
</script>"""
def nav_bar():
 cols=[("#FFE873,#FFD700","#07113d"),("#00c6ff,#16247c","white"),
 ("#ff6b6b,#800020","#FFD700"),("#b9f2c8,#1ABC9C","#063d2a")]
 links=[("/admin","H"),("/records?shop=Shop%201","S1"),
 ("/records?shop=Shop%202","S2"),("/messages","M")]
 h="<div style='display:flex;gap:8px;max-width:760px;margin:12px auto;padding:8px;background:rgba(255,255,255,.18);border-radius:99px'>"
 for i,(url,txt) in enumerate(links):
  bg,col=cols[i]
  h+="<a href='"+url+"' style='flex:1;text-align:center;padding:13px 0;font-weight:900;"
  h+="font-size:17px;color:"+col+";text-decoration:none;border-radius:99px;"
  h+="background:linear-gradient(135deg,"+bg+")'>"+txt+"</a>"
 return h+"</div>"
def header(title):
 h="<!DOCTYPE html><html><head><meta charset='utf-8'>"
 h+="<meta name='viewport' content='width=device-width,initial-scale=1'>"
 h+="<title>"+title+" - Heaven Classic</title>"
 h+="<link rel='manifest' href='/manifest.json'><link rel='icon' href='/icon.svg'>"
 h+="<meta name='theme-color' content='#07113d'><style>*{box-sizing:border-box}"
 h+="body{font-family:Arial,sans-serif;margin:0;padding:14px;color:#101633;min-height:100vh;"
 h+="background:linear-gradient(160deg,rgba(3,7,31,.85),rgba(7,17,61,.72) 35%,rgba(128,0,32,.65) 70%,rgba(42,10,74,.82)),"
 h+="url('https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=1600&q=80&auto=format&fit=crop');"
 h+="background-size:cover;background-position:center;background-attachment:fixed}"
 h+="body:before{content:'';position:fixed;inset:0;pointer-events:none;background:"
 h+="radial-gradient(circle at 12% 8%,rgba(255,215,0,.55),transparent 30%),"
 h+="radial-gradient(circle at 90% 15%,rgba(0,229,255,.4),transparent 32%),"
 h+="radial-gradient(circle at 15% 90%,rgba(92,255,157,.35),transparent 35%),"
 h+="radial-gradient(circle at 85% 95%,rgba(255,107,107,.4),transparent 35%)}"
 h+=".card{position:relative;background:rgba(255,255,255,.86);backdrop-filter:blur(22px) saturate(170%);"
 h+="max-width:760px;margin:auto;padding:20px;border-radius:28px;border:2px solid rgba(255,215,0,.65);"
 h+="box-shadow:0 28px 65px rgba(0,0,0,.55)}"
 h+="h2{color:#07113d}h3{color:#800020}h2,h3{text-align:center}"
 h+="input,select,textarea{width:100%;padding:14px;margin:7px 0;border:2px solid rgba(255,215,0,.7);"
 h+="border-radius:15px;font-size:16px;background:rgba(255,255,255,.92);outline:none}"
 h+="button{width:100%;padding:16px;margin:9px 0;border:none;border-radius:17px;font-weight:900;"
 h+="font-size:17px;cursor:pointer;color:#07113d;background:linear-gradient(135deg,#FFE873,#FFD700,#E6A817);"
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
 h+=".del{color:#d32f2f;font-weight:900;text-decoration:none}.edit{color:#128C4A;font-weight:900;text-decoration:none}"
 h+="a{color:#16247c;font-weight:800}"
 h+=".topbar{position:relative;max-width:760px;margin:0 auto 10px;color:white;padding:14px 16px;"
 h+="border-radius:18px;display:flex;justify-content:space-between;font-size:12px;font-weight:900;"
 h+="border:1px solid rgba(255,215,0,.7);background:linear-gradient(90deg,rgba(7,17,61,.88),rgba(128,0,32,.85))}"
 h+=".topbar b{color:#FFD700}.low{background:#ffe1e1!important;color:#d32f2f;font-weight:900}"
 h+="</style></head><body>"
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
@app.route("/",methods=["GET","POST"])
def index():
 if request.method=="POST":
  pin=request.form.get("pin","").strip()
  pins=all_pins()
  if pin in pins:
   session["shop"]=pins[pin]
   return redirect("/admin" if pins[pin]=="ADMIN" else "/shop")
  return header("Login")+topbar("LOGIN")+"<div class=card>"+BIG_LOGO+CLOCK
  # wrong pin below
 page=header("Login")+topbar("LOGIN")+"<div class=card>"+BIG_LOGO+CLOCK+NET
 page+="<form method=post><input name=pin type=password inputmode=numeric placeholder='Enter PIN' required>"
 page+="<button>Enter Heaven Classic</button></form></div>"+INSTALL_JS+OFF
 return page

@app.route("/logout")
def logout():
 session.clear()
 return redirect("/")

@app.route("/shop",methods=["GET","POST"])
def shop():
 if "shop" not in session:
  return redirect("/")
 shop_name=session["shop"]
 if shop_name=="ADMIN":
  return redirect("/admin")
 now=kampala_now();today=now.strftime("%Y-%m-%d")
 if request.method=="POST":
  item=request.form.get("item","").strip()
  qty=clean_num(request.form.get("qty"),1)
  price=clean_num(request.form.get("price"))
  if item and price>0:
   q("INSERT INTO sales(shop,item,qty,price,date,time,client_id) VALUES(%s,%s,%s,%s,%s,%s,%s)",
     (shop_name,item,qty,price,today,now.strftime("%H:%M:%S"),str(time.time())))
   reduce_stock(shop_name,item,qty)
  return redirect("/shop")
 rows=q("SELECT * FROM sales WHERE shop=%s AND date=%s ORDER BY id DESC",(shop_name,today))
 total=sum((val(r,'qty') or 0)*(val(r,'price') or 0) for r in rows)
 target=clean_num(get_setting("target_"+shop_name,"500000"),500000)
 pct=min(100,int(total*100/target)) if target else 0
 page=header(shop_name)+topbar(shop_name)+nav_bar()+"<div class=card>"+SMALL_LOGO+CLOCK+NET
 page+="<h2>"+shop_name+"</h2><h3>Today: UGX "+fmt(total)+"</h3>"
 page+="<p style='text-align:center'><b>Daily Target: "+fmt(target)+" ("+str(pct)+"%)</b></p>"
 page+="<div style='height:22px;background:#ddd;border-radius:99px;overflow:hidden'>"
 page+="<div style='height:22px;width:"+str(pct)+"%;background:linear-gradient(90deg,#FFD700,#5CFF9D)'></div></div>"
 page+="<form method=post id=saleForm><input name=item placeholder='Item name' required>"
 page+="<input name=qty type=number value=1 min=1><input name=price placeholder='Price' required>"
 page+="<button>Save Sale</button></form>"
 page+="<a href=/orders style='"+GOLD_BTN+"'>Orders</a>"
 page+="<a href=/credits style='"+MAROON_BTN+"'>Credit</a>"
 page+="<a href=/expenses style='"+RED_BTN+"'>Expenses</a>"
 if shop_name=="Shop 2":
  page+="<a href=/stock style='"+BLUE_BTN+"'>Stock - Shop 2</a>"
 page+="<a href=/messages style='"+GREEN_BTN+"'>Messages</a>"
 page+="<a href=/followup style='"+RED_BTN+"'>Follow Up Today</a>"
 page+="<h3>Today Sales</h3><div class=wrap><table><tr><th>Item</th><th>Qty</th><th>Price</th><th></th></tr>"
 for r in rows:
  page+="<tr><td>"+str(val(r,'item'))+"</td><td>"+str(val(r,'qty'))+"</td><td>"+fmt(val(r,'price'))+"</td>"
  page+="<td><a class=edit href=/edit-sale/"+str(val(r,'id'))+">Edit</a> "
  page+="<a href=/receipt/"+str(val(r,'id'))+">Receipt</a> "
  page+="<a class=del href=/delete-sale/"+str(val(r,'id'))+">Delete</a></td></tr>"
 page+="</table></div><a href=/logout style='"+BLUE_BTN+"'>Logout</a></div>"+OFF
 return page

@app.route("/sync",methods=["POST"])
def sync():
 if "shop" not in session:
  return jsonify(ok=False),401
 shop_name=session["shop"];now=kampala_now()
 for s in request.get_json(force=True) or []:
  try:
   q("INSERT INTO sales(shop,item,qty,price,date,time,client_id) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(client_id) DO NOTHING",
     (shop_name,s.get("item",""),clean_num(s.get("qty"),1),clean_num(s.get("price")),
      s.get("date",now.strftime("%Y-%m-%d")),s.get("time",now.strftime("%H:%M:%S")),s.get("client_id",str(time.time()))))
   reduce_stock(shop_name,s.get("item",""),clean_num(s.get("qty"),1))
  except:
   pass
 return jsonify(ok=True)

@app.route("/edit-sale/<int:sid>",methods=["GET","POST"])
def edit_sale(sid):
 if "shop" not in session:
  return redirect("/")
 if request.method=="POST":
  q("UPDATE sales SET item=%s,qty=%s,price=%s WHERE id=%s",
    (request.form.get("item",""),clean_num(request.form.get("qty"),1),clean_num(request.form.get("price")),sid))
  return redirect("/admin" if session["shop"]=="ADMIN" else "/shop")
 r=q("SELECT * FROM sales WHERE id=%s",(sid,))
 if not r:
  return redirect("/shop")
 r=r[0]
 page=header("Edit Sale")+topbar(session["shop"])+"<div class=card>"+SMALL_LOGO+"<h2>Edit Sale</h2>"
 page+="<form method=post><input name=item value=\""+str(val(r,'item'))+"\">"
 page+="<input name=qty type=number value="+str(val(r,'qty'))+">"
 page+="<input name=price value="+str(val(r,'price'))+"><button>Save Edit</button></form></div>"+OFF
 return page

@app.route("/delete-sale/<int:sid>")
def delete_sale(sid):
 if "shop" not in session:
  return redirect("/")
 q("DELETE FROM sales WHERE id=%s",(sid,))
 return redirect("/admin" if session["shop"]=="ADMIN" else "/shop")

@app.route("/receipt/<int:sid>")
def receipt(sid):
 if "shop" not in session:
  return redirect("/")
 r=q("SELECT * FROM sales WHERE id=%s",(sid,))
 if not r:
  return redirect("/shop")
 r=r[0];total=(val(r,'qty') or 0)*(val(r,'price') or 0)
 text="HEAVEN CLASSIC FASHIONS\n"+str(val(r,'shop'))+"\nItem: "+str(val(r,'item'))
 text+="\nQty: "+str(val(r,'qty'))+"\nPrice: UGX "+fmt(val(r,'price'))
 text+="\nTOTAL: UGX "+fmt(total)+"\n"+str(val(r,'date'))+" "+str(val(r,'time'))+"\nThank you!"
 page=header("Receipt")+topbar(session["shop"])+"<div class=card>"+BIG_LOGO
 page+="<pre style='text-align:center;font-size:18px;white-space:pre-wrap'>"+text+"</pre>"
 page+="<a style='"+WA_BTN+"' href='https://wa.me/?text="+urllib.parse.quote(text)+"'>Send Receipt WhatsApp</a>"
 page+="<a href=/shop style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page

@app.route("/stock",methods=["GET","POST"])
def stock():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"]
 if me=="Shop 1":
  return redirect("/shop")
 if request.method=="POST":
  item=request.form.get("item","").strip()
  if item:
   q("INSERT INTO stock(item,shop,qty,buy_price,sell_price,photo) VALUES(%s,'Shop 2',%s,%s,%s,%s) "
     "ON CONFLICT(item,shop) DO UPDATE SET qty=%s,buy_price=%s,sell_price=%s,photo=CASE WHEN %s<>'' THEN %s ELSE stock.photo END",
     (item,clean_num(request.form.get("qty")),clean_num(request.form.get("buy_price")),
      clean_num(request.form.get("sell_price")),request.form.get("photo",""),
      clean_num(request.form.get("qty")),clean_num(request.form.get("buy_price")),
      clean_num(request.form.get("sell_price")),request.form.get("photo",""),request.form.get("photo","")))
  return redirect("/stock")
 rows=q("SELECT * FROM stock WHERE shop='Shop 2' ORDER BY item")
 page=header("Stock")+topbar(me)+"<div class=card>"+SMALL_LOGO+"<h2>Stock - Shop 2 Only</h2>"+PHOTO_JS
 page+="<form method=post><input name=item placeholder='Item name' required>"
 page+="<input name=qty type=number placeholder='How many remaining'>"
 if me=="ADMIN":
  page+="<input name=buy_price placeholder='Buying price - Admin only'>"
 else:
  page+="<input type=hidden name=buy_price value=0>"
 page+="<input name=sell_price placeholder='Selling price'>"
 page+="<label>Item Photo</label><input type=file accept='image/*' onchange=\"photoToText(this,'stockPhoto')\">"
 page+="<input type=hidden name=photo id=stockPhoto><button>Save Stock</button></form>"
 page+="<div class=wrap><table><tr><th>Photo</th><th>Item</th><th>Remaining</th><th>Sell</th>"
 if me=="ADMIN":
  page+="<th>Buy</th><th>Profit Each</th>"
 page+="<th></th></tr>"
 for r in rows:
  low=(val(r,'qty') or 0)<=3
  page+="<tr class='"+("low" if low else "")+"'><td>"
  if val(r,'photo'):
   page+="<img src='"+str(val(r,'photo'))+"' style='width:55px;height:55px;object-fit:cover;border-radius:10px'>"
  page+="</td><td>"+str(val(r,'item'))+(" <b>Low stock</b>" if low else "")+"</td>"
  page+="<td>"+str(val(r,'qty'))+"</td><td>"+fmt(val(r,'sell_price'))+"</td>"
  if me=="ADMIN":
   page+="<td>"+fmt(val(r,'buy_price'))+"</td><td>"+fmt((val(r,'sell_price') or 0)-(val(r,'buy_price') or 0))+"</td>"
  page+="<td><a class=del href=/delete-stock/"+str(val(r,'id'))+">Delete</a></td></tr>"
 page+="</table></div><a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page

@app.route("/delete-stock/<int:sid>")
def delete_stock(sid):
 if session.get("shop")=="Shop 1":
  return redirect("/shop")
 q("DELETE FROM stock WHERE id=%s",(sid,))
 return redirect("/stock")

@app.route("/expenses",methods=["GET","POST"])
def expenses():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"];now=kampala_now();today=now.strftime("%Y-%m-%d")
 if request.method=="POST":
  q("INSERT INTO expenses(reason,amount,shop,date,time) VALUES(%s,%s,%s,%s,%s)",
    (request.form.get("reason",""),clean_num(request.form.get("amount")),me,today,now.strftime("%H:%M:%S")))
  return redirect("/expenses")
 rows=q("SELECT * FROM expenses WHERE date=%s ORDER BY id DESC",(today,)) if me=="ADMIN" else q("SELECT * FROM expenses WHERE shop=%s AND date=%s ORDER BY id DESC",(me,today))
 total=sum(val(r,'amount') or 0 for r in rows)
 page=header("Expenses")+topbar(me)+"<div class=card>"+SMALL_LOGO+"<h2>Expenses Today: "+fmt(total)+"</h2>"
 page+="<form method=post><input name=reason placeholder='Reason' required><input name=amount placeholder='Amount' required><button>Save Expense</button></form>"
 page+="<div class=wrap><table><tr><th>Shop</th><th>Reason</th><th>Amount</th><th></th></tr>"
 for r in rows:
  page+="<tr><td>"+str(val(r,'shop'))+"</td><td>"+str(val(r,'reason'))+"</td><td>"+fmt(val(r,'amount'))+"</td>"
  page+="<td><a class=del href=/delete-expense/"+str(val(r,'id'))+">Delete</a></td></tr>"
 page+="</table></div><a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page

@app.route("/delete-expense/<int:eid>")
def delete_expense(eid):
 q("DELETE FROM expenses WHERE id=%s",(eid,))
 return redirect("/expenses")

@app.route("/records")
def records():
 if "shop" not in session:
  return redirect("/")
 shop_name=request.args.get("shop","Shop 1")
 date=request.args.get("date",kampala_now().strftime("%Y-%m-%d"))
 rows=q("SELECT * FROM sales WHERE shop=%s AND date=%s ORDER BY id DESC",(shop_name,date))
 total=sum((val(r,'qty') or 0)*(val(r,'price') or 0) for r in rows)
 page=header("Records")+topbar(session["shop"])+nav_bar()+"<div class=card>"+SMALL_LOGO
 page+="<h2>"+shop_name+" - "+date+"</h2><h3>Total: UGX "+fmt(total)+"</h3>"
 page+="<form><input type=hidden name=shop value='"+shop_name+"'><input type=date name=date value="+date+"><button>Check Date</button></form>"
 page+="<div class=wrap><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Price</th><th></th></tr>"
 for r in rows:
  page+="<tr><td>"+str(val(r,'time'))+"</td><td>"+str(val(r,'item'))+"</td><td>"+str(val(r,'qty'))+"</td><td>"+fmt(val(r,'price'))+"</td>"
  page+="<td><a class=edit href=/edit-sale/"+str(val(r,'id'))+">Edit</a> <a class=del href=/delete-sale/"+str(val(r,'id'))+">Delete</a></td></tr>"
 page+="</table></div></div>"+OFF
 return page

@app.route("/admin")
def admin():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 today=kampala_now().strftime("%Y-%m-%d")
 page=header("Admin")+topbar("ADMIN")+nav_bar()+"<div class=card>"+SMALL_LOGO+CLOCK+NET+"<h2>Admin Dashboard</h2>"
 grand=0
 for shop_name in ["Shop 1","Shop 2"]:
  rows=q("SELECT * FROM sales WHERE shop=%s AND date=%s",(shop_name,today))
  total=sum((val(r,'qty') or 0)*(val(r,'price') or 0) for r in rows);grand+=total
  target=clean_num(get_setting("target_"+shop_name,"500000"),500000)
  pct=min(100,int(total*100/target)) if target else 0
  page+="<h3>"+shop_name+" Today: UGX "+fmt(total)+" / Target "+fmt(target)+" ("+str(pct)+"%)</h3>"
  page+="<div style='height:20px;background:#ddd;border-radius:99px;overflow:hidden;margin-bottom:12px'>"
  page+="<div style='height:20px;width:"+str(pct)+"%;background:linear-gradient(90deg,#FFD700,#5CFF9D)'></div></div>"
 exp=q("SELECT * FROM expenses WHERE date=%s",(today,))
 exp_total=sum(val(r,'amount') or 0 for r in exp)
 low=q("SELECT * FROM stock WHERE shop='Shop 2' AND qty<=3 ORDER BY qty")
 page+="<h3>Both Shops: UGX "+fmt(grand)+"</h3><h3>Expenses: UGX "+fmt(exp_total)+"</h3>"
 page+="<h3>After Expenses: UGX "+fmt(grand-exp_total)+"</h3>"
 if low:
  page+="<p class=low style='padding:12px;border-radius:12px;text-align:center'>Low stock Shop 2: "
  page+=", ".join(str(val(r,'item'))+" ("+str(val(r,'qty'))+")" for r in low)+"</p>"
 page+="<a href=/stock style='"+BLUE_BTN+"'>Stock Shop 2 + Profit</a>"
 page+="<a href=/orders style='"+GOLD_BTN+"'>Orders</a>"
 page+="<a href=/credits style='"+MAROON_BTN+"'>Credit</a>"
 page+="<a href=/expenses style='"+RED_BTN+"'>Expenses</a>"
 page+="<a href=/followup style='"+RED_BTN+"'>Follow Up Today</a>"
 page+="<a href=/backup style='"+GREEN_BTN+"'>Backup Download Excel</a>"
 page+="<a href=/settings style='"+MAROON_BTN+"'>Change PIN + Target</a>"
 page+="<a href=/messages style='"+GREEN_BTN+"'>Messages</a>"
 page+="<a href=/logout style='"+BLUE_BTN+"'>Logout</a></div>"+OFF
 return page

@app.route("/backup")
def backup():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 out=io.StringIO();w=csv.writer(out)
 for table in ["sales","orders","order_payments","credits","credit_payments","expenses","stock","customers"]:
  w.writerow([table.upper()])
  rows=q("SELECT * FROM "+table+" ORDER BY id")
  if rows:
   w.writerow(list(rows[0].keys()))
   for r in rows:
    w.writerow([str(v)[:100] if v else "" for v in r.values()])
  w.writerow([])
 return Response(out.getvalue(),mimetype="text/csv",
  headers={"Content-Disposition":"attachment; filename=heaven-classic-backup.csv"})

@app.route("/settings",methods=["GET","POST"])
def settings():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 if request.method=="POST":
  for field,key in [("pin_shop1","pin_shop1"),("pin_shop2","pin_shop2"),("pin_admin","pin_admin"),
                    ("target1","target_Shop 1"),("target2","target_Shop 2")]:
   v=request.form.get(field,"").strip()
   if v:
    set_setting(key,v)
  return redirect("/settings")
 page=header("Settings")+topbar("ADMIN")+"<div class=card>"+SMALL_LOGO+"<h2>Change PIN + Target</h2>"
 page+="<form method=post><input name=pin_shop1 placeholder='New Shop 1 PIN'>"
 page+="<input name=pin_shop2 placeholder='New Shop 2 PIN'><input name=pin_admin placeholder='New Admin PIN'>"
 page+="<input name=target1 placeholder='Shop 1 Daily Target e.g. 500000'>"
 page+="<input name=target2 placeholder='Shop 2 Daily Target e.g. 500000'>"
 page+="<button>Save Settings</button></form><a href=/admin style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page

@app.route("/followup")
def followup():
 if "shop" not in session:
  return redirect("/")
 orders=q("SELECT customer,SUM(balance) AS bal,MIN(date) AS first_date FROM orders WHERE balance>0 GROUP BY customer ORDER BY first_date")
 credits=q("SELECT * FROM credits ORDER BY date")
 page=header("Follow Up")+topbar(session["shop"])+"<div class=card>"+SMALL_LOGO+"<h2 style='color:#d32f2f'>Follow Up Today</h2>"
 page+="<h3>Order Balances</h3>"
 for r in orders:
  name=str(val(r,'customer'));phone=customer_phone(name)
  page+="<p class=low style='padding:12px;border-radius:12px'><b>"+name+"</b> - UGX "+fmt(val(r,'bal'))+" since "+str(val(r,'first_date'))+"</p>"
  if phone:
   msg="Hello "+name+", Heaven Classic reminder: your balance is UGX "+fmt(val(r,'bal'))+". Thank you."
   page+="<a style='"+WA_BTN+"' href='https://wa.me/"+wa_number(phone)+"?text="+urllib.parse.quote(msg)+"'>WhatsApp Customer</a>"
 page+="<h3>Credits</h3>"
 for r in credits:
  paid=q("SELECT COALESCE(SUM(amount),0) AS s FROM credit_payments WHERE credit_id=%s",(val(r,'id'),))
  bal=(val(r,'amount') or 0)-(val(paid[0],'s') or 0)
  if bal>0:
   name=str(val(r,'customer'));phone=customer_phone(name)
   page+="<p class=low style='padding:12px;border-radius:12px'><b>"+name+"</b> - UGX "+fmt(bal)+" since "+str(val(r,'date'))+"</p>"
   if phone:
    msg="Hello "+name+", Heaven Classic reminder: your credit balance is UGX "+fmt(bal)+". Thank you."
    page+="<a style='"+WA_BTN+"' href='https://wa.me/"+wa_number(phone)+"?text="+urllib.parse.quote(msg)+"'>WhatsApp Customer</a>"
 page+="<a href='"+("/admin" if session["shop"]=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page
@app.route("/orders",methods=["GET","POST"])
def orders():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"];now=kampala_now();today=now.strftime("%Y-%m-%d")
 if request.method=="POST":
  customer=request.form.get("customer","").strip()
  phone=request.form.get("phone","").strip()
  item=request.form.get("item","").strip()
  qty=clean_num(request.form.get("qty"),1)
  price=clean_num(request.form.get("price"))
  paid=clean_num(request.form.get("paid"))
  total=qty*price;balance=max(total-paid,0)
  status="PAID" if balance==0 else "BALANCE"
  if customer and item:
   save_customer(customer,phone)
   q("INSERT INTO orders(customer,item,qty,price,total,paid,balance,status,shop,date,time,group_id,photo) "
     "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
     (customer,item,qty,price,total,paid,balance,status,me,today,
      now.strftime("%H:%M:%S"),str(time.time()),request.form.get("photo","")))
   if paid>0:
    q("INSERT INTO order_payments(customer,amount,date,time) VALUES(%s,%s,%s,%s)",
      (customer,paid,today,now.strftime("%H:%M:%S")))
  return redirect("/orders")
 rows=q("SELECT * FROM orders ORDER BY id DESC LIMIT 100")
 custs=q("SELECT * FROM customers ORDER BY name")
 page=header("Orders")+topbar(me)+"<div class=card>"+SMALL_LOGO+"<h2>Customer Orders</h2>"+PHOTO_JS
 page+="<form method=post><input name=customer list=custlist placeholder='Customer name' required>"
 page+="<datalist id=custlist>"
 for c in custs:
  page+="<option value=\""+str(val(c,'name'))+"\">"
 page+="</datalist><input name=phone placeholder='Customer phone e.g. 0700000000'>"
 page+="<input name=item placeholder='Item ordered' required>"
 page+="<input name=qty type=number value=1 min=1><input name=price placeholder='Price each' required>"
 page+="<input name=paid placeholder='Paid now (0 if none)'>"
 page+="<label>Photo of Item</label><input type=file accept='image/*' onchange=\"photoToText(this,'orderPhoto')\">"
 page+="<input type=hidden name=photo id=orderPhoto><button>Save Order</button></form>"
 for r in rows:
  name=str(val(r,'customer'));phone=customer_phone(name)
  page+="<div style='background:rgba(255,255,255,.75);padding:14px;border-radius:16px;margin:12px 0'>"
  if val(r,'photo'):
   page+="<img src='"+str(val(r,'photo'))+"' style='width:100%;max-height:220px;object-fit:cover;border-radius:14px'>"
  page+="<p><b>"+name+"</b> - "+str(val(r,'item'))+" x"+str(val(r,'qty'))+"</p>"
  page+="<p>Total: UGX "+fmt(val(r,'total'))+" | Paid: "+fmt(val(r,'paid'))+" | <b>Balance: "+fmt(val(r,'balance'))+"</b></p>"
  page+="<p>"+str(val(r,'shop'))+" | "+str(val(r,'date'))+" "+str(val(r,'time'))+" | "+str(val(r,'status'))+"</p>"
  if phone:
   msg="Hello "+name+", Heaven Classic order: "+str(val(r,'item'))+" Total UGX "+fmt(val(r,'total'))+", Paid UGX "+fmt(val(r,'paid'))+", Balance UGX "+fmt(val(r,'balance'))+". Thank you!"
   page+="<a style='"+WA_BTN+"' href='https://wa.me/"+wa_number(phone)+"?text="+urllib.parse.quote(msg)+"'>WhatsApp Customer / Receipt</a>"
  if (val(r,'balance') or 0)>0:
   page+="<form method=post action=/pay-order/"+str(val(r,'id'))+">"
   page+="<input name=amount placeholder='Payment amount'><button>Record Payment</button></form>"
  page+="<a class=del href=/delete-order/"+str(val(r,'id'))+">Delete Order</a></div>"
 page+="<a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page

@app.route("/pay-order/<int:oid>",methods=["POST"])
def pay_order(oid):
 if "shop" not in session:
  return redirect("/")
 amount=clean_num(request.form.get("amount"))
 r=q("SELECT * FROM orders WHERE id=%s",(oid,))
 if r and amount>0:
  r=r[0];now=kampala_now()
  paid=(val(r,'paid') or 0)+amount
  balance=max((val(r,'total') or 0)-paid,0)
  q("UPDATE orders SET paid=%s,balance=%s,status=%s WHERE id=%s",
    (paid,balance,"PAID" if balance==0 else "BALANCE",oid))
  q("INSERT INTO order_payments(customer,amount,date,time) VALUES(%s,%s,%s,%s)",
    (val(r,'customer'),amount,now.strftime("%Y-%m-%d"),now.strftime("%H:%M:%S")))
 return redirect("/orders")

@app.route("/delete-order/<int:oid>")
def delete_order(oid):
 q("DELETE FROM orders WHERE id=%s",(oid,))
 return redirect("/orders")

@app.route("/credits",methods=["GET","POST"])
def credits():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"];now=kampala_now();today=now.strftime("%Y-%m-%d")
 if request.method=="POST":
  customer=request.form.get("customer","").strip()
  if customer:
   save_customer(customer,request.form.get("phone","").strip())
   q("INSERT INTO credits(customer,amount,note,date,time) VALUES(%s,%s,%s,%s,%s)",
     (customer,clean_num(request.form.get("amount")),request.form.get("note",""),today,now.strftime("%H:%M:%S")))
  return redirect("/credits")
 rows=q("SELECT * FROM credits ORDER BY id DESC LIMIT 100")
 custs=q("SELECT * FROM customers ORDER BY name")
 page=header("Credit")+topbar(me)+"<div class=card>"+SMALL_LOGO+"<h2>Credit Book</h2>"
 page+="<form method=post><input name=customer list=custlist placeholder='Customer name' required><datalist id=custlist>"
 for c in custs:
  page+="<option value=\""+str(val(c,'name'))+"\">"
 page+="</datalist><input name=phone placeholder='Customer phone'>"
 page+="<input name=amount placeholder='Credit amount' required><input name=note placeholder='Note / item'>"
 page+="<button>Save Credit</button></form>"
 for r in rows:
  paid_rows=q("SELECT COALESCE(SUM(amount),0) AS s FROM credit_payments WHERE credit_id=%s",(val(r,'id'),))
  paid=val(paid_rows[0],'s') or 0
  bal=max((val(r,'amount') or 0)-paid,0)
  name=str(val(r,'customer'));phone=customer_phone(name)
  page+="<div style='background:rgba(255,255,255,.75);padding:14px;border-radius:16px;margin:12px 0'>"
  page+="<p><b>"+name+"</b> - "+str(val(r,'note') or "")+"</p>"
  page+="<p>Credit: UGX "+fmt(val(r,'amount'))+" | Paid: "+fmt(paid)+" | <b>Balance: "+fmt(bal)+"</b></p>"
  page+="<p>"+str(val(r,'date'))+" "+str(val(r,'time'))+"</p>"
  if phone and bal>0:
   msg="Hello "+name+", Heaven Classic reminder: your credit balance is UGX "+fmt(bal)+". Thank you."
   page+="<a style='"+WA_BTN+"' href='https://wa.me/"+wa_number(phone)+"?text="+urllib.parse.quote(msg)+"'>WhatsApp Customer</a>"
  if bal>0:
   page+="<form method=post action=/pay-credit/"+str(val(r,'id'))+">"
   page+="<input name=amount placeholder='Payment amount'><button>Record Payment</button></form>"
  page+="<a class=del href=/delete-credit/"+str(val(r,'id'))+">Delete Credit</a></div>"
 page+="<a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page

@app.route("/pay-credit/<int:cid>",methods=["POST"])
def pay_credit(cid):
 amount=clean_num(request.form.get("amount"))
 r=q("SELECT * FROM credits WHERE id=%s",(cid,))
 if r and amount>0:
  now=kampala_now()
  q("INSERT INTO credit_payments(credit_id,customer,amount,date,time) VALUES(%s,%s,%s,%s,%s)",
    (cid,val(r[0],'customer'),amount,now.strftime("%Y-%m-%d"),now.strftime("%H:%M:%S")))
 return redirect("/credits")

@app.route("/delete-credit/<int:cid>")
def delete_credit(cid):
 q("DELETE FROM credit_payments WHERE credit_id=%s",(cid,))
 q("DELETE FROM credits WHERE id=%s",(cid,))
 return redirect("/credits")

@app.route("/messages",methods=["GET","POST"])
def messages():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"];now=kampala_now()
 if request.method=="POST":
  receiver=request.form.get("receiver","ADMIN")
  msg=request.form.get("message","").strip()
  if msg:
   q("INSERT INTO messages(sender,receiver,message,date,time) VALUES(%s,%s,%s,%s,%s)",
     (me,receiver,msg,now.strftime("%Y-%m-%d"),now.strftime("%H:%M:%S")))
  return redirect("/messages")
 rows=q("SELECT * FROM messages WHERE sender=%s OR receiver=%s OR receiver='ALL' ORDER BY id DESC LIMIT 100",(me,me))
 page=header("Messages")+topbar(me)+nav_bar()+"<div class=card>"+SMALL_LOGO+"<h2>Messages</h2>"
 page+="<form method=post><select name=receiver>"
 for who in ["ADMIN","Shop 1","Shop 2","ALL"]:
  if who!=me:
   page+="<option>"+who+"</option>"
 page+="</select><textarea name=message id=msgText placeholder='Write message...' rows=3></textarea>"
 page+="<button type=button onclick='startVoice()'>🎤 Speak</button>"
 page+="<button>Send Message</button></form>"
 page+="""
<script>
function startVoice(){
 let R=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!R){alert('Voice not supported on this phone/browser');return}
 let rec=new R();rec.lang='en-US';rec.start();
 rec.onresult=function(e){
  document.getElementById('msgText').value+=e.results[0][0].transcript+' ';
 };
}
</script>"""
 for r in rows:
  mine=str(val(r,'sender'))==me
  bg="linear-gradient(135deg,#FFE873,#FFD700)" if mine else "rgba(255,255,255,.85)"
  align="right" if mine else "left"
  page+="<div style='text-align:"+align+";margin:10px 0'>"
  page+="<div style='display:inline-block;max-width:85%;text-align:left;background:"+bg+";padding:12px 14px;border-radius:16px'>"
  page+="<b>"+str(val(r,'sender'))+" → "+str(val(r,'receiver'))+"</b><br>"+str(val(r,'message'))
  page+="<br><small>"+str(val(r,'date'))+" "+str(val(r,'time'))+"</small></div></div>"
 page+="<a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page

@app.route("/manifest.json")
def manifest():
 return jsonify(name="Heaven Classic",short_name="HCFI",start_url="/",
  display="standalone",background_color="#07113d",theme_color="#07113d",
  icons=[{"src":"/icon.svg","sizes":"any","type":"image/svg+xml"}])

@app.route("/icon.svg")
def icon():
 svg="""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 200'>
<rect width='200' height='200' rx='40' fill='#07113d'/>
<circle cx='100' cy='100' r='72' fill='#FFD700'/>
<text x='100' y='112' font-size='34' font-weight='900' text-anchor='middle' fill='#07113d' font-family='Arial'>HCFI</text>
</svg>"""
 return Response(svg,mimetype="image/svg+xml")

@app.route("/sw.js")
def sw():
 js="""
self.addEventListener('install',e=>{self.skipWaiting()});
self.addEventListener('fetch',e=>{
 e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)));
});
"""
 return Response(js,mimetype="application/javascript")

try:
 init_db()
except Exception as e:
 print("DB init error:",e)

if __name__=="__main__":
 app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
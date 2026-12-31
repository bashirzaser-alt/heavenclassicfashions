import os,time,urllib.parse,csv,io
from datetime import datetime,timedelta,timezone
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
 cur.execute(sql,params);rows=cur.fetchall() if cur.description else []
 conn.commit();cur.close();conn.close();return rows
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
 q("INSERT INTO settings(key,value) VALUES(%s,%s) ON CONFLICT(key) DO UPDATE SET value=%s",(key,value,value))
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
 q("CREATE TABLE IF NOT EXISTS orders(id SERIAL PRIMARY KEY,customer TEXT,item TEXT,qty INT,price INT,total INT,paid INT,balance INT,status TEXT,shop TEXT,date TEXT,time TEXT,group_id TEXT,photo TEXT)")
 q("ALTER TABLE orders ADD COLUMN IF NOT EXISTS photo TEXT")
 q("CREATE TABLE IF NOT EXISTS order_payments(id SERIAL PRIMARY KEY,customer TEXT,amount INT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS credits(id SERIAL PRIMARY KEY,customer TEXT,amount INT,note TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS credit_payments(id SERIAL PRIMARY KEY,credit_id INT,customer TEXT,amount INT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS customers(id SERIAL PRIMARY KEY,name TEXT UNIQUE,phone TEXT)")
 q("ALTER TABLE customers ADD COLUMN IF NOT EXISTS phone TEXT")
 q("CREATE TABLE IF NOT EXISTS expenses(id SERIAL PRIMARY KEY,reason TEXT,amount INT,shop TEXT,date TEXT,time TEXT)")
 q("CREATE TABLE IF NOT EXISTS stock(id SERIAL PRIMARY KEY,item TEXT,shop TEXT,qty INT,buy_price INT,sell_price INT,photo TEXT,UNIQUE(item,shop))")
 q("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
def save_customer(name,phone=""):
 name=str(name).strip();phone=str(phone).strip()
 if name:
  q("INSERT INTO customers(name,phone) VALUES(%s,%s) ON CONFLICT(name) DO UPDATE SET phone=CASE WHEN %s<>'' THEN %s ELSE customers.phone END",(name,phone,phone,phone))
def customer_phone(name):
 r=q("SELECT * FROM customers WHERE name=%s",(name,))
 return str(val(r[0],'phone') or "") if r else ""
def wa_number(phone):
 p="".join(c for c in str(phone) if c.isdigit())
 return "256"+p[1:] if p.startswith("0") else p
def reduce_stock(shop,item,qty):
 if shop!="Shop 2":
  return
 try:
  q("UPDATE stock SET qty=GREATEST(qty-%s,0) WHERE shop='Shop 2' AND LOWER(item)=LOWER(%s)",(qty,item))
 except:
  pass
BIG_LOGO="""
<div style='text-align:center;padding:10px 10px 4px'>
<div style='position:relative;width:118px;height:118px;margin:auto;animation:floaty 4s ease-in-out infinite'>
<div style='position:absolute;inset:0;border-radius:50%;background:conic-gradient(from 210deg,#7a5600,#FFD700,#fff6b0,#B8860B,#00e5ff,#800020,#FFD700,#7a5600);box-shadow:0 0 45px rgba(255,215,0,.9),0 0 90px rgba(0,229,255,.45)'></div>
<div style='position:absolute;inset:5px;border-radius:50%;background:radial-gradient(circle at 30% 22%,rgba(255,255,255,.95),rgba(255,243,160,.9) 30%,rgba(255,215,0,.92) 55%,rgba(184,134,11,.95));border:1px solid rgba(255,255,255,.95);display:flex;flex-direction:column;align-items:center;justify-content:center;color:#07113d'>
<div style='font-size:22px;line-height:1'>♛</div><div style='font-family:Orbitron;font-size:34px;font-weight:900;line-height:1'>HC</div>
<div style='font-size:8px;letter-spacing:4px;font-weight:900;color:#800020'>HEAVEN</div></div></div>
<div class='brand'>HEAVEN CLASSIC</div><div class='subbrand'>FASHIONS INTERNATIONAL</div><div class='neonline'></div></div>"""
SMALL_LOGO="""
<div style='text-align:center;padding:4px'>
<div style='position:relative;width:72px;height:72px;margin:auto'>
<div style='position:absolute;inset:0;border-radius:50%;background:conic-gradient(from 210deg,#7a5600,#FFD700,#fff6b0,#B8860B,#00e5ff,#800020,#FFD700,#7a5600);box-shadow:0 0 32px rgba(255,215,0,.9)'></div>
<div style='position:absolute;inset:4px;border-radius:50%;background:radial-gradient(circle at 30% 22%,#fff,#FFF3A0 32%,#FFD700 58%,#B8860B);display:flex;flex-direction:column;align-items:center;justify-content:center;color:#07113d'>
<div style='font-size:14px;line-height:1'>♛</div><div style='font-family:Orbitron;font-size:21px;font-weight:900;line-height:1'>HC</div></div></div>
<div class='brand' style='font-size:18px;margin-top:7px'>HEAVEN CLASSIC</div>
<div class='subbrand' style='font-size:8px'>FASHIONS INTERNATIONAL</div></div>"""
def big_btn(bg,color,shadow):
 return ("display:block;text-align:center;background:"+bg+";color:"+color+";font-weight:900;font-size:17px;padding:17px;border-radius:20px;text-decoration:none;margin:13px 0;border:1px solid rgba(255,255,255,.85);backdrop-filter:blur(16px);cursor:pointer;box-shadow:0 14px 30px rgba(0,0,0,.32),0 0 22px "+shadow+",inset 0 1px 0 rgba(255,255,255,.9)")
GOLD_BTN=big_btn("linear-gradient(135deg,rgba(255,243,160,.92),rgba(255,215,0,.85),rgba(230,168,23,.85))","#07113d","rgba(255,215,0,.6)")
BLUE_BTN=big_btn("linear-gradient(135deg,rgba(0,229,255,.78),rgba(22,36,124,.85),rgba(7,17,61,.88))","white","rgba(0,229,255,.55)")
WA_BTN=big_btn("linear-gradient(135deg,rgba(92,255,157,.92),rgba(37,211,102,.88),rgba(18,140,74,.88))","white","rgba(37,211,102,.6)")
GLASS=("background:linear-gradient(145deg,rgba(255,255,255,.22),rgba(255,255,255,.06));backdrop-filter:blur(26px) saturate(190%);-webkit-backdrop-filter:blur(26px) saturate(190%);border:1px solid rgba(255,255,255,.82);box-shadow:0 22px 50px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.95);")
CLOCK="""
<div class='clockbox'><div style='font-size:10px;letter-spacing:4px;color:#8be9ff;font-weight:900'>KAMPALA TIME</div>
<div id='hcf-clock'>--:--:--</div><div id='hcf-date'></div></div>
<script>
function hcfClock(){let n=new Date();let p=x=>String(x).padStart(2,'0');
let e=document.getElementById('hcf-clock');if(e)e.innerText=p(n.getHours())+':'+p(n.getMinutes())+':'+p(n.getSeconds());
let d=document.getElementById('hcf-date');if(d)d.innerText=n.toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',year:'numeric'})}
hcfClock();setInterval(hcfClock,1000);
</script>"""
PHOTO_JS="""
<script>
function photoToText(input,hiddenId){let f=input.files[0];if(!f)return;let img=new Image();let r=new FileReader();
r.onload=function(){img.onload=function(){let c=document.createElement('canvas');let s=Math.min(1,700/img.width);
c.width=img.width*s;c.height=img.height*s;c.getContext('2d').drawImage(img,0,0,c.width,c.height);
document.getElementById(hiddenId).value=c.toDataURL('image/jpeg',0.72)};img.src=r.result};r.readAsDataURL(f)}
</script>"""
def photo_btn(file_id,hidden_id):
 return ("<label for="+file_id+" style='"+GOLD_BTN+"'>📸 Add Photo</label><input id="+file_id+" type=file accept='image/*' style='display:none' onchange=\"photoToText(this,'"+hidden_id+"');this.previousElementSibling.innerText='✅ Photo Added'\"><input type=hidden name=photo id="+hidden_id+">")
CONTACT_JS="""
<script>
async function pickContact(){
 if(!navigator.contacts||!navigator.contacts.select){alert('Open this app in Chrome on Android to pick from contacts');return}
 try{let c=await navigator.contacts.select(['name','tel'],{multiple:false});
 if(c.length){document.querySelector('[name=customer]').value=(c[0].name&&c[0].name[0])||'';
 document.getElementById('custPhone').value=(c[0].tel&&c[0].tel[0])||''}}catch(e){}}
</script>"""
def pick_btn():
 return "<button type=button onclick='pickContact()' style='color:#063d2a;background:linear-gradient(135deg,rgba(185,242,200,.94),rgba(92,255,157,.88))'>📇 Pick from Phone Contacts</button>"+CONTACT_JS
COPY_JS="""
<script>
async function copyReceipt(id,btn){
 let x=document.getElementById(id);let t=x.value;
 try{await navigator.clipboard.writeText(t)}
 catch(e){x.style.position='static';x.style.left='0';x.select();document.execCommand('copy');x.style.position='absolute';x.style.left='-9999px'}
 let old=btn.innerText;btn.innerText='✅ Copied! Paste in WhatsApp';
 setTimeout(()=>btn.innerText=old,2500);
}
</script>"""
def copy_btn(text,rid,label="📋 Copy Full Order for WhatsApp"):
 safe=str(text).replace("&","&amp;").replace("<","&lt;")
 return ("<textarea id="+rid+" style='position:absolute;left:-9999px;height:1px'>"+safe+"</textarea>"
 "<button type=button onclick=\"copyReceipt('"+rid+"',this)\" "
 "style='color:white;background:linear-gradient(135deg,rgba(92,255,157,.92),rgba(37,211,102,.88),rgba(18,140,74,.88))'>"+label+"</button>")
def nav_bar():
 h="<div class='dock'>"
 for url,txt in [("/admin","⌂"),("/records?shop=Shop%201","S1"),("/records?shop=Shop%202","S2"),("/messages","💬")]:
  h+="<a href='"+url+"'>"+txt+"</a>"
 return h+"</div>"
def header(title):
 h="<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
 h+="<title>"+title+" - Heaven Classic</title><link rel='manifest' href='/manifest.json'><link rel='icon' href='/icon.svg'><meta name='theme-color' content='#050816'>"
 h+="<link href='https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800;900&family=Inter:wght@500;700;800;900&display=swap' rel='stylesheet'>"
 h+="<style>*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}"
 h+="body{font-family:Inter,Arial,sans-serif;margin:0;padding:36px 14px 14px;color:#07113d;min-height:100vh;overflow-x:hidden;"
 h+="background:linear-gradient(160deg,rgba(3,5,25,.45),rgba(7,17,61,.30) 35%,rgba(128,0,32,.28) 68%,rgba(20,0,50,.45)),url('https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=1600&q=80&auto=format&fit=crop');background-size:cover;background-position:center;background-attachment:fixed}"
 h+="body:before{content:'';position:fixed;inset:-40%;pointer-events:none;z-index:0;background:radial-gradient(circle at 20% 20%,rgba(255,215,0,.5),transparent 28%),radial-gradient(circle at 82% 18%,rgba(0,229,255,.45),transparent 30%),radial-gradient(circle at 18% 85%,rgba(92,255,157,.38),transparent 32%),radial-gradient(circle at 85% 88%,rgba(255,0,128,.4),transparent 32%);animation:drift 14s ease-in-out infinite alternate}"
 h+="body:after{content:'♛ HC';position:fixed;left:50%;top:46%;transform:translate(-50%,-50%);font-family:Orbitron;font-size:44vw;font-weight:900;letter-spacing:-2vw;color:rgba(255,215,0,.20);text-shadow:0 0 80px rgba(255,215,0,.75),0 0 140px rgba(0,229,255,.55);filter:blur(3px);pointer-events:none;z-index:0;white-space:nowrap}"
 h+="@keyframes drift{from{transform:translate(-2%,-1%) scale(1)}to{transform:translate(2%,2%) scale(1.08)}}@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}@keyframes shine{from{background-position:0% 50%}to{background-position:200% 50%}}"
 h+=".card{position:relative;z-index:1;max-width:760px;margin:auto;padding:20px;border-radius:32px;"+GLASS+"}"
 h+=".brand{font-family:Orbitron;font-size:25px;font-weight:900;letter-spacing:2px;margin-top:12px;color:#07113d;text-shadow:0 2px 0 rgba(255,255,255,.7),0 0 24px rgba(255,215,0,.8)}"
 h+=".subbrand{letter-spacing:5px;color:#800020;font-weight:900;font-size:12px;margin-top:3px}"
 h+=".neonline{width:170px;height:4px;margin:12px auto;border-radius:99px;background:linear-gradient(90deg,transparent,#00e5ff,#FFD700,#ff0080,#5CFF9D,transparent);background-size:200% 100%;animation:shine 3s linear infinite;box-shadow:0 0 18px #FFD700}"
 h+=".clockbox{text-align:center;margin:14px 0;color:#FFD700;border-radius:22px;padding:13px;background:linear-gradient(135deg,rgba(5,8,35,.62),rgba(128,0,32,.48),rgba(42,10,74,.58));backdrop-filter:blur(20px);border:1px solid rgba(0,229,255,.75);box-shadow:0 0 30px rgba(0,229,255,.32)}"
 h+="#hcf-clock{font-family:Orbitron;font-size:36px;font-weight:900;letter-spacing:3px;text-shadow:0 0 20px rgba(255,215,0,.9)}#hcf-date{color:#b9f2c8;font-size:13px;font-weight:800}"
 h+="h2{font-family:Orbitron;color:#07113d;letter-spacing:1px}h3{color:#800020}h2,h3{text-align:center}"
 h+="input,select,textarea{width:100%;padding:15px;margin:7px 0;border:1px solid rgba(255,255,255,.9);border-radius:17px;font-size:16px;font-weight:700;color:#07113d;background:rgba(255,255,255,.30);backdrop-filter:blur(16px);outline:none;box-shadow:inset 0 1px 0 #fff,0 8px 20px rgba(0,0,0,.12)}"
 h+="input:focus,select:focus,textarea:focus{border-color:#00e5ff;background:rgba(255,255,255,.62);box-shadow:0 0 0 3px rgba(0,229,255,.35),0 0 28px rgba(0,229,255,.55)}"
 h+="button{width:100%;padding:16px;margin:9px 0;border:1px solid rgba(255,255,255,.85);border-radius:19px;font-weight:900;font-size:17px;cursor:pointer;color:#07113d;background:linear-gradient(135deg,rgba(255,243,160,.94),rgba(255,215,0,.88),rgba(230,168,23,.88));box-shadow:0 12px 28px rgba(0,0,0,.28),0 0 24px rgba(255,215,0,.55),inset 0 1px 0 #fff}"
 h+="form:nth-of-type(2n) button{color:white;background:linear-gradient(135deg,rgba(0,229,255,.82),rgba(22,36,124,.88))}form:nth-of-type(3n) button{color:#FFD700;background:linear-gradient(135deg,rgba(255,0,128,.76),rgba(128,0,32,.88))}form:nth-of-type(4n) button{color:#063d2a;background:linear-gradient(135deg,rgba(185,242,200,.94),rgba(92,255,157,.88))}"
 h+="button:active,a:active{transform:scale(.97)}table{width:100%;border-collapse:collapse}th,td{padding:11px;border-bottom:1px solid rgba(255,255,255,.55);text-align:left}"
 h+="th{background:linear-gradient(135deg,rgba(7,17,61,.82),rgba(128,0,32,.78));color:#FFD700;font-family:Orbitron;font-size:12px}tr:nth-child(even) td{background:rgba(255,255,255,.20)}"
 h+=".wrap{overflow-x:auto;border-radius:20px;background:rgba(255,255,255,.14);backdrop-filter:blur(18px);border:1px solid rgba(255,255,255,.75)}"
 h+=".del{color:#d32f2f;font-weight:900;text-decoration:none}.edit{color:#128C4A;font-weight:900;text-decoration:none}a{color:#16247c;font-weight:800}"
 h+=".topbar{position:relative;z-index:2;max-width:760px;margin:0 auto 10px;color:white;padding:13px 16px;border-radius:20px;display:flex;justify-content:space-between;font-family:Orbitron;font-size:11px;border:1px solid rgba(0,229,255,.7);background:linear-gradient(90deg,rgba(5,8,35,.62),rgba(128,0,32,.52));backdrop-filter:blur(20px)}.topbar b{color:#FFD700}"
 h+=".dock{position:relative;z-index:2;display:flex;gap:8px;max-width:760px;margin:12px auto;padding:8px;border-radius:99px;"+GLASS+"}"
 h+=".dock a{flex:1;text-align:center;padding:13px 0;font-family:Orbitron;font-weight:900;font-size:16px;color:#07113d;text-decoration:none;border-radius:99px;background:linear-gradient(145deg,rgba(255,255,255,.55),rgba(255,215,0,.45));border:1px solid rgba(255,255,255,.9)}"
 h+=".low{background:rgba(255,225,225,.78)!important;color:#d32f2f;font-weight:900}"
 h+=".tile{display:block;text-decoration:none;text-align:center;font-weight:900;padding:18px 8px;border-radius:24px;border:1px solid rgba(255,255,255,.85);backdrop-filter:blur(16px);box-shadow:0 15px 30px rgba(0,0,0,.28)}"
 h+="</style></head><body>"
 return h
def topbar(me):
 return "<div class=topbar><span><b>♛ HC</b> HEAVEN CLASSIC</span><span>"+str(me)+"</span></div>"
NET="""
<div id='net' style='position:relative;z-index:2;text-align:center;font-weight:900;margin:8px;text-shadow:0 2px 10px #000'></div>
<script>
function net(){let e=document.getElementById('net');e.innerText=navigator.onLine?'● Online':'● Offline - saving on phone';e.style.color=navigator.onLine?'#5CFF9D':'#FF6B6B'}
window.addEventListener('online',net);window.addEventListener('offline',net);net();
</script>"""
OFF="""
<script>
function hcfGet(){try{return JSON.parse(localStorage.getItem('hcf_pending')||'[]')}catch(e){return[]}}
function hcfSet(p){localStorage.setItem('hcf_pending',JSON.stringify(p))}
async function hcfSync(){let p=hcfGet();if(!p.length||!navigator.onLine)return;
try{let r=await fetch('/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(p)});
if(r.ok){hcfSet([]);location.reload()}}catch(e){}}
window.addEventListener('online',hcfSync);setTimeout(hcfSync,1500);
</script></body></html>"""
INSTALL_JS="<script>if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}</script>"
@app.route("/",methods=["GET","POST"])
def index():
 if request.method=="POST":
  pin=request.form.get("pin","").strip();pins=all_pins()
  if pin in pins:
   session["shop"]=pins[pin];return redirect("/admin" if pins[pin]=="ADMIN" else "/shop")
 page=header("Login")+topbar("LOGIN")+"<div class=card>"+BIG_LOGO+CLOCK+NET
 page+="<form method=post><input name=pin type=password inputmode=numeric placeholder='Enter PIN' required style='text-align:center;font-size:24px;letter-spacing:8px'><button>Enter</button></form></div>"+INSTALL_JS+OFF
 return page
@app.route("/logout")
def logout():
 session.clear();return redirect("/")
def tiles(items):
 h="<div style='display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:16px'>"
 for url,icon,label,bg,col in items:
  h+="<a class=tile href='"+url+"' style='color:"+col+";background:linear-gradient(145deg,"+bg+")'><div style='font-size:28px'>"+icon+"</div>"+label+"</a>"
 return h+"</div>"
@app.route("/shop",methods=["GET","POST"])
def shop():
 if "shop" not in session:
  return redirect("/")
 shop_name=session["shop"]
 if shop_name=="ADMIN":
  return redirect("/admin")
 now=kampala_now();today=now.strftime("%Y-%m-%d")
 if request.method=="POST":
  item=request.form.get("item","").strip();qty=clean_num(request.form.get("qty"),1);price=clean_num(request.form.get("price"))
  if item and price>0:
   q("INSERT INTO sales(shop,item,qty,price,date,time,client_id) VALUES(%s,%s,%s,%s,%s,%s,%s)",(shop_name,item,qty,price,today,now.strftime("%H:%M:%S"),str(time.time())));reduce_stock(shop_name,item,qty)
  return redirect("/shop")
 rows=q("SELECT * FROM sales WHERE shop=%s AND date=%s ORDER BY id DESC",(shop_name,today))
 total=sum((val(r,'qty') or 0)*(val(r,'price') or 0) for r in rows)
 target=clean_num(get_setting("target_"+shop_name,"500000"),500000);pct=min(100,int(total*100/target)) if target else 0
 page=header(shop_name)+topbar(shop_name)+nav_bar()+"<div class=card>"+SMALL_LOGO+CLOCK+NET+"<h2>"+shop_name.upper()+"</h2>"
 page+="<div style='text-align:center;border-radius:24px;padding:16px;color:white;background:linear-gradient(135deg,rgba(5,8,35,.58),rgba(128,0,32,.45));border:1px solid rgba(255,215,0,.9);backdrop-filter:blur(18px)'>"
 page+="<div style='font-size:11px;letter-spacing:3px;color:#8be9ff;font-weight:900'>TODAY SALES</div><div style='font-family:Orbitron;font-size:32px;font-weight:900;color:#FFD700'>UGX "+fmt(total)+"</div>"
 page+="<div style='font-weight:800'>Target "+fmt(target)+" • "+str(pct)+"%</div><div style='height:12px;background:rgba(255,255,255,.25);border-radius:99px;margin-top:10px;overflow:hidden'><div style='height:12px;width:"+str(pct)+"%;background:linear-gradient(90deg,#00e5ff,#FFD700,#5CFF9D)'></div></div></div>"
 page+="<h3>New Sale</h3><form method=post><input name=item placeholder='Item name' required><div style='display:grid;grid-template-columns:1fr 2fr;gap:10px'><input name=qty type=number value=1 min=1><input name=price placeholder='Price UGX' required></div><button>Save Sale</button></form>"
 items=[("/orders","🛍️","Orders","rgba(255,232,115,.9),rgba(255,215,0,.82)","#07113d"),("/credits","📒","Credit","rgba(255,0,128,.72),rgba(128,0,32,.85)","#FFD700"),("/expenses","💸","Expenses","rgba(255,107,107,.85),rgba(211,47,47,.85)","white"),("/followup","🔴","Follow Up","rgba(255,107,107,.8),rgba(122,0,0,.88)","white"),("/messages","💬","Messages","rgba(92,255,157,.88),rgba(26,188,156,.85)","#063d2a")]
 if shop_name=="Shop 2":
  items.insert(2,("/stock","📦","Shop 2 Stock","rgba(0,229,255,.78),rgba(22,36,124,.88)","white"))
 page+=tiles(items)+"<h3>Today Sales</h3><div class=wrap><table><tr><th>Item</th><th>Qty</th><th>Price</th><th></th></tr>"
 for r in rows:
  page+="<tr><td><b>"+str(val(r,'item'))+"</b></td><td>"+str(val(r,'qty'))+"</td><td>"+fmt(val(r,'price'))+"</td><td><a class=edit href=/edit-sale/"+str(val(r,'id'))+">Edit</a> <a href=/receipt/"+str(val(r,'id'))+">Receipt</a> <a class=del href=/delete-sale/"+str(val(r,'id'))+">Delete</a></td></tr>"
 page+="</table></div><a href=/logout style='"+BLUE_BTN+"'>Logout</a></div>"+OFF
 return page
@app.route("/sync",methods=["POST"])
def sync():
 if "shop" not in session:
  return jsonify(ok=False),401
 now=kampala_now()
 for s in request.get_json(force=True) or []:
  try:
   q("INSERT INTO sales(shop,item,qty,price,date,time,client_id) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(client_id) DO NOTHING",(session["shop"],s.get("item",""),clean_num(s.get("qty"),1),clean_num(s.get("price")),s.get("date",now.strftime("%Y-%m-%d")),s.get("time",now.strftime("%H:%M:%S")),s.get("client_id",str(time.time()))));reduce_stock(session["shop"],s.get("item",""),clean_num(s.get("qty"),1))
  except:
   pass
 return jsonify(ok=True)
@app.route("/edit-sale/<int:sid>",methods=["GET","POST"])
def edit_sale(sid):
 if "shop" not in session:
  return redirect("/")
 if request.method=="POST":
  q("UPDATE sales SET item=%s,qty=%s,price=%s WHERE id=%s",(request.form.get("item",""),clean_num(request.form.get("qty"),1),clean_num(request.form.get("price")),sid));return redirect("/admin" if session["shop"]=="ADMIN" else "/shop")
 r=q("SELECT * FROM sales WHERE id=%s",(sid,))
 if not r:
  return redirect("/shop")
 r=r[0];page=header("Edit Sale")+topbar(session["shop"])+"<div class=card>"+SMALL_LOGO+"<h2>EDIT SALE</h2>"
 page+="<form method=post><input name=item value=\""+str(val(r,'item'))+"\"><input name=qty type=number value="+str(val(r,'qty'))+"><input name=price value="+str(val(r,'price'))+"><button>Save Edit</button></form></div>"+OFF
 return page
@app.route("/delete-sale/<int:sid>")
def delete_sale(sid):
 if "shop" in session:
  q("DELETE FROM sales WHERE id=%s",(sid,))
 return redirect("/admin" if session.get("shop")=="ADMIN" else "/shop")
@app.route("/receipt/<int:sid>")
def receipt(sid):
 if "shop" not in session:
  return redirect("/")
 r=q("SELECT * FROM sales WHERE id=%s",(sid,))
 if not r:
  return redirect("/shop")
 r=r[0];total=(val(r,'qty') or 0)*(val(r,'price') or 0)
 text="♛ HEAVEN CLASSIC FASHIONS ♛\n"+str(val(r,'shop'))+"\nItem: "+str(val(r,'item'))+"\nQty: "+str(val(r,'qty'))+"\nPrice: UGX "+fmt(val(r,'price'))+"\nTOTAL: UGX "+fmt(total)+"\n"+str(val(r,'date'))+" "+str(val(r,'time'))+"\nThank you!"
 page=header("Receipt")+topbar(session["shop"])+"<div class=card>"+BIG_LOGO+COPY_JS
 page+="<pre style='text-align:center;font-size:18px;font-weight:800;white-space:pre-wrap;background:rgba(255,255,255,.28);backdrop-filter:blur(16px);padding:18px;border-radius:22px;border:1px solid white'>"+text+"</pre>"
 page+=copy_btn(text,"receipt1","📋 Copy Receipt for WhatsApp")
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
   q("INSERT INTO stock(item,shop,qty,buy_price,sell_price,photo) VALUES(%s,'Shop 2',%s,%s,%s,%s) ON CONFLICT(item,shop) DO UPDATE SET qty=%s,buy_price=%s,sell_price=%s,photo=CASE WHEN %s<>'' THEN %s ELSE stock.photo END",(item,clean_num(request.form.get("qty")),clean_num(request.form.get("buy_price")),clean_num(request.form.get("sell_price")),request.form.get("photo",""),clean_num(request.form.get("qty")),clean_num(request.form.get("buy_price")),clean_num(request.form.get("sell_price")),request.form.get("photo",""),request.form.get("photo","")))
  return redirect("/stock")
 rows=q("SELECT * FROM stock WHERE shop='Shop 2' ORDER BY item")
 page=header("Stock")+topbar(me)+"<div class=card>"+SMALL_LOGO+"<h2>SHOP 2 STOCK</h2>"+PHOTO_JS+"<div class=wrap><table><tr><th>Photo</th><th>Item</th><th>Left</th><th>Sell</th>"
 if me=="ADMIN":
  page+="<th>Buy</th><th>Profit</th>"
 page+="<th></th></tr>"
 for r in rows:
  low=(val(r,'qty') or 0)<=3;page+="<tr class='"+("low" if low else "")+"'><td>"
  if val(r,'photo'):
   page+="<img src='"+str(val(r,'photo'))+"' style='width:55px;height:55px;object-fit:cover;border-radius:14px;border:2px solid white'>"
  page+="</td><td><b>"+str(val(r,'item'))+"</b>"+(" ⚠ Low stock" if low else "")+"</td><td>"+str(val(r,'qty'))+"</td><td>"+fmt(val(r,'sell_price'))+"</td>"
  if me=="ADMIN":
   page+="<td>"+fmt(val(r,'buy_price'))+"</td><td>"+fmt((val(r,'sell_price') or 0)-(val(r,'buy_price') or 0))+"</td>"
  page+="<td><a class=del href=/delete-stock/"+str(val(r,'id'))+">Delete</a></td></tr>"
 page+="</table></div><h3 style='margin-top:26px'>Add Stock</h3><form method=post><input name=item placeholder='Item name' required><input name=qty type=number placeholder='How many remaining'>"
 page+=("<input name=buy_price placeholder='Buying price - Admin only'>" if me=="ADMIN" else "<input type=hidden name=buy_price value=0>")
 page+="<input name=sell_price placeholder='Selling price'>"+photo_btn("stockFile","stockPhoto")+"<button>Save Stock</button></form>"
 page+="<a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page
@app.route("/delete-stock/<int:sid>")
def delete_stock(sid):
 if session.get("shop")!="Shop 1":
  q("DELETE FROM stock WHERE id=%s",(sid,))
 return redirect("/stock")
@app.route("/expenses",methods=["GET","POST"])
def expenses():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"];now=kampala_now();today=now.strftime("%Y-%m-%d")
 if request.method=="POST":
  q("INSERT INTO expenses(reason,amount,shop,date,time) VALUES(%s,%s,%s,%s,%s)",(request.form.get("reason",""),clean_num(request.form.get("amount")),me,today,now.strftime("%H:%M:%S")));return redirect("/expenses")
 rows=q("SELECT * FROM expenses WHERE date=%s ORDER BY id DESC",(today,)) if me=="ADMIN" else q("SELECT * FROM expenses WHERE shop=%s AND date=%s ORDER BY id DESC",(me,today))
 total=sum(val(r,'amount') or 0 for r in rows)
 page=header("Expenses")+topbar(me)+"<div class=card>"+SMALL_LOGO+"<h2>EXPENSES</h2><h3>Today: UGX "+fmt(total)+"</h3><div class=wrap><table><tr><th>Shop</th><th>Reason</th><th>Amount</th><th></th></tr>"
 for r in rows:
  page+="<tr><td>"+str(val(r,'shop'))+"</td><td>"+str(val(r,'reason'))+"</td><td>"+fmt(val(r,'amount'))+"</td><td><a class=del href=/delete-expense/"+str(val(r,'id'))+">Delete</a></td></tr>"
 page+="</table></div><h3 style='margin-top:26px'>Add Expense</h3><form method=post><input name=reason placeholder='Reason' required><input name=amount placeholder='Amount' required><button>Save Expense</button></form>"
 page+="<a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page
@app.route("/delete-expense/<int:eid>")
def delete_expense(eid):
 q("DELETE FROM expenses WHERE id=%s",(eid,));return redirect("/expenses")
@app.route("/records")
def records():
 if "shop" not in session:
  return redirect("/")
 shop_name=request.args.get("shop","Shop 1");date=request.args.get("date",kampala_now().strftime("%Y-%m-%d"))
 rows=q("SELECT * FROM sales WHERE shop=%s AND date=%s ORDER BY id DESC",(shop_name,date));total=sum((val(r,'qty') or 0)*(val(r,'price') or 0) for r in rows)
 page=header("Records")+topbar(session["shop"])+nav_bar()+"<div class=card>"+SMALL_LOGO+"<h2>"+shop_name.upper()+"</h2><h3>"+date+" • UGX "+fmt(total)+"</h3>"
 page+="<form><input type=hidden name=shop value='"+shop_name+"'><input type=date name=date value="+date+"><button>Check Date</button></form><div class=wrap><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Price</th><th></th></tr>"
 for r in rows:
  page+="<tr><td>"+str(val(r,'time'))+"</td><td><b>"+str(val(r,'item'))+"</b></td><td>"+str(val(r,'qty'))+"</td><td>"+fmt(val(r,'price'))+"</td><td><a class=edit href=/edit-sale/"+str(val(r,'id'))+">Edit</a> <a class=del href=/delete-sale/"+str(val(r,'id'))+">Delete</a></td></tr>"
 return page+"</table></div></div>"+OFF
@app.route("/admin")
def admin():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 today=kampala_now().strftime("%Y-%m-%d");totals={};grand=0
 for shop_name in ["Shop 1","Shop 2"]:
  rows=q("SELECT * FROM sales WHERE shop=%s AND date=%s",(shop_name,today));totals[shop_name]=sum((val(r,'qty') or 0)*(val(r,'price') or 0) for r in rows);grand+=totals[shop_name]
 exp_total=sum(val(r,'amount') or 0 for r in q("SELECT * FROM expenses WHERE date=%s",(today,)));low=q("SELECT * FROM stock WHERE shop='Shop 2' AND qty<=3 ORDER BY qty")
 page=header("Admin")+topbar("ADMIN")+nav_bar()+"<div class=card>"+SMALL_LOGO+CLOCK+NET
 page+="<div style='text-align:center;border-radius:24px;padding:18px;color:white;background:linear-gradient(135deg,rgba(5,8,35,.58),rgba(128,0,32,.45));border:1px solid rgba(255,215,0,.9);backdrop-filter:blur(18px)'><div style='font-size:11px;letter-spacing:3px;color:#8be9ff;font-weight:900'>BOTH SHOPS TODAY</div>"
 page+="<div style='font-family:Orbitron;font-size:34px;font-weight:900;color:#FFD700'>UGX "+fmt(grand)+"</div><div style='color:#b9f2c8;font-weight:900'>After Expenses: UGX "+fmt(grand-exp_total)+"</div></div>"
 page+="<div style='display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px'>"
 for shop_name in ["Shop 1","Shop 2"]:
  page+="<a href='/records?shop="+u(shop_name)+"' style='text-decoration:none;color:#07113d;border-radius:24px;padding:16px;text-align:center;"+GLASS+"'><div style='color:#800020;font-family:Orbitron;font-weight:900'>"+shop_name.upper()+"</div><div style='font-size:24px;font-weight:900;margin:6px 0'>"+fmt(totals[shop_name])+"</div><div style='font-size:12px;font-weight:800'>Tap to see records</div></a>"
 page+="</div><div style='display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px'>"
 page+="<div style='border-radius:24px;padding:15px;text-align:center;"+GLASS+"'><div style='color:#d32f2f;font-weight:900;font-size:12px'>EXPENSES</div><div style='font-size:22px;font-weight:900'>"+fmt(exp_total)+"</div></div>"
 page+="<a href=/stock style='text-decoration:none;color:#07113d;border-radius:24px;padding:15px;text-align:center;"+GLASS+"'><div style='color:#128C4A;font-weight:900;font-size:12px'>SHOP 2 STOCK</div><div style='font-size:22px;font-weight:900'>"+str(len(low))+" low</div></a></div>"
 if low:
  page+="<p style='background:rgba(211,47,47,.88);color:white;padding:12px;border-radius:16px;font-weight:900;text-align:center'>⚠ Low stock Shop 2: "+", ".join(str(val(r,'item'))+" ("+str(val(r,'qty'))+")" for r in low)+"</p>"
 page+=tiles([("/stock","📦","Shop 2 Stock","rgba(0,229,255,.78),rgba(22,36,124,.88)","white"),("/orders","🛍️","Orders","rgba(255,232,115,.9),rgba(255,215,0,.82)","#07113d"),("/credits","📒","Credit","rgba(255,0,128,.72),rgba(128,0,32,.85)","#FFD700"),("/expenses","💸","Expenses","rgba(255,107,107,.85),rgba(211,47,47,.85)","white"),("/followup","🔴","Follow Up","rgba(255,107,107,.8),rgba(122,0,0,.88)","white"),("/messages","💬","Messages","rgba(92,255,157,.88),rgba(26,188,156,.85)","#063d2a"),("/backup","⬇️","Backup","rgba(185,242,200,.92),rgba(37,211,102,.85)","#063d2a"),("/settings","🔐","Change PIN","rgba(42,10,74,.82),rgba(128,0,32,.85)","#FFD700")])
 page+="<a href=/logout style='"+BLUE_BTN+"'>Logout</a></div>"+OFF
 return page
@app.route("/backup")
def backup():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 out=io.StringIO();w=csv.writer(out)
 for table in ["sales","orders","order_payments","credits","credit_payments","expenses","stock","customers"]:
  w.writerow([table.upper()]);rows=q("SELECT * FROM "+table+" ORDER BY id")
  if rows:
   w.writerow(list(rows[0].keys()))
   for r in rows:
    w.writerow([str(v)[:100] if v else "" for v in r.values()])
  w.writerow([])
 return Response(out.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=heaven-classic-backup.csv"})
@app.route("/settings",methods=["GET","POST"])
def settings():
 if session.get("shop")!="ADMIN":
  return redirect("/")
 if request.method=="POST":
  for field,key in [("pin_shop1","pin_shop1"),("pin_shop2","pin_shop2"),("pin_admin","pin_admin"),("target1","target_Shop 1"),("target2","target_Shop 2")]:
   v=request.form.get(field,"").strip()
   if v:
    set_setting(key,v)
  return redirect("/settings")
 page=header("Settings")+topbar("ADMIN")+"<div class=card>"+SMALL_LOGO+"<h2>SETTINGS</h2>"
 page+="<form method=post><input name=pin_shop1 placeholder='New Shop 1 PIN'><input name=pin_shop2 placeholder='New Shop 2 PIN'><input name=pin_admin placeholder='New Admin PIN'><input name=target1 placeholder='Shop 1 target'><input name=target2 placeholder='Shop 2 target'><button>Save Settings</button></form>"
 page+="<a href=/admin style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page
@app.route("/followup")
def followup():
 if "shop" not in session:
  return redirect("/")
 page=header("Follow Up")+topbar(session["shop"])+"<div class=card>"+SMALL_LOGO+COPY_JS+"<h2 style='color:#d32f2f'>FOLLOW UP TODAY</h2>";n=0
 for r in q("SELECT customer,SUM(balance) AS bal,MIN(date) AS first_date FROM orders WHERE balance>0 GROUP BY customer ORDER BY first_date"):
  n+=1;name=str(val(r,'customer'))
  page+="<p class=low style='padding:13px;border-radius:16px'><b>"+name+"</b> • UGX "+fmt(val(r,'bal'))+" since "+str(val(r,'first_date'))+"</p>"
  msg="♛ HEAVEN CLASSIC ♛\nHello "+name+", reminder: your order balance is UGX "+fmt(val(r,'bal'))+" since "+str(val(r,'first_date'))+". Thank you."
  page+=copy_btn(msg,"fu"+str(n),"📋 Copy Reminder for WhatsApp")
 for r in q("SELECT * FROM credits ORDER BY date"):
  paid=q("SELECT COALESCE(SUM(amount),0) AS s FROM credit_payments WHERE credit_id=%s",(val(r,'id'),));bal=(val(r,'amount') or 0)-(val(paid[0],'s') or 0)
  if bal>0:
   n+=1;name=str(val(r,'customer'))
   page+="<p class=low style='padding:13px;border-radius:16px'><b>"+name+"</b> • Credit UGX "+fmt(bal)+" since "+str(val(r,'date'))+"</p>"
   msg="♛ HEAVEN CLASSIC ♛\nHello "+name+", reminder: your credit balance is UGX "+fmt(bal)+" since "+str(val(r,'date'))+". Thank you."
   page+=copy_btn(msg,"fu"+str(n),"📋 Copy Reminder for WhatsApp")
 page+="<a href='"+("/admin" if session["shop"]=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page
def glass_box():
 return ("background:linear-gradient(145deg,rgba(255,255,255,.30),rgba(255,255,255,.10));backdrop-filter:blur(20px) saturate(180%);border:1px solid rgba(255,255,255,.85);box-shadow:0 16px 35px rgba(0,0,0,.22),inset 0 1px 0 white;border-radius:24px;padding:15px;margin:13px 0")
@app.route("/orders",methods=["GET","POST"])
def orders():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"];now=kampala_now();today=now.strftime("%Y-%m-%d")
 if request.method=="POST":
  customer=request.form.get("customer","").strip()
  items=request.form.getlist("item");qtys=request.form.getlist("qty");prices=request.form.getlist("price")
  paid=clean_num(request.form.get("paid"));gid=str(time.time());first=True
  if customer:
   save_customer(customer,request.form.get("phone","").strip())
   for i in range(len(items)):
    item=items[i].strip()
    if not item:
     continue
    qty=clean_num(qtys[i],1);price=clean_num(prices[i]);total=qty*price
    pay=paid if first else 0;balance=max(total-pay,0);first=False
    q("INSERT INTO orders(customer,item,qty,price,total,paid,balance,status,shop,date,time,group_id,photo) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",(customer,item,qty,price,total,pay,balance,"PAID" if balance==0 else "BALANCE",me,today,now.strftime("%H:%M:%S"),gid,request.form.get("photo","")))
   if paid>0:
    q("INSERT INTO order_payments(customer,amount,date,time) VALUES(%s,%s,%s,%s)",(customer,paid,today,now.strftime("%H:%M:%S")))
  return redirect("/orders")
 custs=q("SELECT * FROM customers ORDER BY name")
 page=header("Orders")+topbar(me)+"<div class=card>"+SMALL_LOGO+"<h2>ORDERS</h2>"+PHOTO_JS+COPY_JS
 rows=q("SELECT * FROM orders ORDER BY id DESC LIMIT 300")
 groups={};order=[]
 for r in rows:
  gid=str(val(r,'group_id') or ("single"+str(val(r,'id'))))
  if gid not in groups:
   groups[gid]=[];order.append(gid)
  groups[gid].append(r)
 for gid in order:
  items=list(reversed(groups[gid]));first=items[0];name=str(val(first,'customer'))
  total=sum(val(r,'total') or 0 for r in items);paid=sum(val(r,'paid') or 0 for r in items);balance=max(total-paid,0)
  page+="<div style='"+glass_box()+"'>"
  for r in items:
   if val(r,'photo'):
    page+="<img src='"+str(val(r,'photo'))+"' style='width:100%;max-height:230px;object-fit:cover;border-radius:18px;border:2px solid white'>";break
  page+="<p><b style='font-size:19px'>"+name+"</b></p>";lines=""
  for r in items:
   lines+="\n• "+str(val(r,'item'))+" x"+str(val(r,'qty'))+" @ "+fmt(val(r,'price'))+" = "+fmt(val(r,'total'))
   page+="<p style='margin:5px 0'>• <b>"+str(val(r,'item'))+"</b> x"+str(val(r,'qty'))+" @ "+fmt(val(r,'price'))+" = <b>"+fmt(val(r,'total'))+"</b></p>"
  page+="<hr style='border:1px solid rgba(255,255,255,.8)'>"
  page+="<p>Total <b>"+fmt(total)+"</b> • Paid "+fmt(paid)+" • <b style='color:#d32f2f'>Balance "+fmt(balance)+"</b></p>"
  page+="<p><small>"+str(val(first,'shop'))+" • "+str(val(first,'date'))+" "+str(val(first,'time'))+"</small></p>"
  receipt="♛ HEAVEN CLASSIC FASHIONS ♛\nHello "+name+", your order:"+lines
  receipt+="\n----------------\nTOTAL: UGX "+fmt(total)+"\nPAID: UGX "+fmt(paid)+"\nBALANCE: UGX "+fmt(balance)
  receipt+="\nDate: "+str(val(first,'date'))+" "+str(val(first,'time'))+"\nThank you!"
  rid="r"+gid.replace(".","").replace("-","")
  page+=copy_btn(receipt,rid,"📋 Copy Full Order for WhatsApp")
  if balance>0:
   page+="<form method=post action=/pay-order-group/"+gid+"><input name=amount placeholder='Payment amount'><button>Record Payment</button></form>"
  page+="<a class=del href=/delete-order-group/"+gid+">Delete Full Order</a></div>"
 page+="<h3 style='margin-top:26px'>Add New Order</h3>"
 page+="<form method=post><input name=customer list=custlist placeholder='Customer name' required><datalist id=custlist>"
 for c in custs:
  page+="<option value=\""+str(val(c,'name'))+"\">"
 page+="</datalist><input name=phone id=custPhone placeholder='Customer phone e.g. 0700000000'>"+pick_btn()
 page+="<div id=itemRows><div><input name=item placeholder='Item ordered' required>"
 page+="<div style='display:grid;grid-template-columns:1fr 2fr;gap:10px'><input name=qty type=number value=1 min=1><input name=price placeholder='Price each' required></div></div></div>"
 page+="<button type=button onclick='addItemRow()' style='color:white;background:linear-gradient(135deg,rgba(0,229,255,.82),rgba(22,36,124,.88))'>➕ Add Another Item</button>"
 page+="<input name=paid placeholder='Paid now'>"
 page+="<script>function addItemRow(){let d=document.createElement('div');d.innerHTML=\"<input name=item placeholder='Next item' required><div style='display:grid;grid-template-columns:1fr 2fr;gap:10px'><input name=qty type=number value=1 min=1><input name=price placeholder='Price each' required></div>\";document.getElementById('itemRows').appendChild(d)}</script>"
 page+=photo_btn("orderFile","orderPhoto")+"<button>Save Order</button></form>"
 page+="<a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page
@app.route("/pay-order-group/<gid>",methods=["POST"])
def pay_order_group(gid):
 amount=clean_num(request.form.get("amount"));rows=q("SELECT * FROM orders WHERE group_id=%s ORDER BY id",(gid,))
 if not rows:
  rows=q("SELECT * FROM orders WHERE id=%s",(gid.replace("single",""),))
 if rows and amount>0:
  now=kampala_now();left=amount
  for r in rows:
   if left<=0:
    break
   pay=min(val(r,'balance') or 0,left);left-=pay
   if pay>0:
    new_paid=(val(r,'paid') or 0)+pay;new_bal=max((val(r,'total') or 0)-new_paid,0)
    q("UPDATE orders SET paid=%s,balance=%s,status=%s WHERE id=%s",(new_paid,new_bal,"PAID" if new_bal==0 else "BALANCE",val(r,'id')))
  q("INSERT INTO order_payments(customer,amount,date,time) VALUES(%s,%s,%s,%s)",(val(rows[0],'customer'),amount,now.strftime("%Y-%m-%d"),now.strftime("%H:%M:%S")))
 return redirect("/orders")
@app.route("/delete-order-group/<gid>")
def delete_order_group(gid):
 if gid.startswith("single"):
  q("DELETE FROM orders WHERE id=%s",(gid.replace("single",""),))
 else:
  q("DELETE FROM orders WHERE group_id=%s",(gid,))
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
   q("INSERT INTO credits(customer,amount,note,date,time) VALUES(%s,%s,%s,%s,%s)",(customer,clean_num(request.form.get("amount")),request.form.get("note",""),today,now.strftime("%H:%M:%S")))
  return redirect("/credits")
 custs=q("SELECT * FROM customers ORDER BY name")
 page=header("Credit")+topbar(me)+"<div class=card>"+SMALL_LOGO+COPY_JS+"<h2>CREDIT BOOK</h2>"
 for r in q("SELECT * FROM credits ORDER BY id DESC LIMIT 100"):
  paid=val(q("SELECT COALESCE(SUM(amount),0) AS s FROM credit_payments WHERE credit_id=%s",(val(r,'id'),))[0],'s') or 0
  bal=max((val(r,'amount') or 0)-paid,0);name=str(val(r,'customer'))
  page+="<div style='"+glass_box()+"'><p><b style='font-size:18px'>"+name+"</b> • "+str(val(r,'note') or "")+"</p>"
  page+="<p>Credit <b>"+fmt(val(r,'amount'))+"</b> • Paid "+fmt(paid)+" • <b style='color:#d32f2f'>Balance "+fmt(bal)+"</b></p>"
  page+="<p><small>"+str(val(r,'date'))+" "+str(val(r,'time'))+"</small></p>"
  receipt="♛ HEAVEN CLASSIC FASHIONS ♛\nHello "+name+", your credit:\n• "+str(val(r,'note') or "Credit")+" = UGX "+fmt(val(r,'amount'))
  receipt+="\nPAID: UGX "+fmt(paid)+"\nBALANCE: UGX "+fmt(bal)+"\nDate: "+str(val(r,'date'))+" "+str(val(r,'time'))+"\nThank you!"
  page+=copy_btn(receipt,"cr"+str(val(r,'id')),"📋 Copy Credit for WhatsApp")
  if bal>0:
   page+="<form method=post action=/pay-credit/"+str(val(r,'id'))+"><input name=amount placeholder='Payment amount'><button>Record Payment</button></form>"
  page+="<a class=del href=/delete-credit/"+str(val(r,'id'))+">Delete Credit</a></div>"
 page+="<h3 style='margin-top:26px'>Add Credit</h3>"
 page+="<form method=post><input name=customer list=custlist placeholder='Customer name' required><datalist id=custlist>"
 for c in custs:
  page+="<option value=\""+str(val(c,'name'))+"\">"
 page+="</datalist><input name=phone id=custPhone placeholder='Customer phone'>"+pick_btn()
 page+="<input name=amount placeholder='Credit amount' required><input name=note placeholder='Note / item'><button>Save Credit</button></form>"
 page+="<a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page
@app.route("/pay-credit/<int:cid>",methods=["POST"])
def pay_credit(cid):
 amount=clean_num(request.form.get("amount"));r=q("SELECT * FROM credits WHERE id=%s",(cid,))
 if r and amount>0:
  now=kampala_now();q("INSERT INTO credit_payments(credit_id,customer,amount,date,time) VALUES(%s,%s,%s,%s,%s)",(cid,val(r[0],'customer'),amount,now.strftime("%Y-%m-%d"),now.strftime("%H:%M:%S")))
 return redirect("/credits")
@app.route("/delete-credit/<int:cid>")
def delete_credit(cid):
 q("DELETE FROM credit_payments WHERE credit_id=%s",(cid,));q("DELETE FROM credits WHERE id=%s",(cid,));return redirect("/credits")
@app.route("/messages",methods=["GET","POST"])
def messages():
 if "shop" not in session:
  return redirect("/")
 me=session["shop"];now=kampala_now()
 if request.method=="POST":
  msg=request.form.get("message","").strip()
  if msg:
   q("INSERT INTO messages(sender,receiver,message,date,time) VALUES(%s,%s,%s,%s,%s)",(me,request.form.get("receiver","ADMIN"),msg,now.strftime("%Y-%m-%d"),now.strftime("%H:%M:%S")))
  return redirect("/messages")
 rows=q("SELECT * FROM messages WHERE sender=%s OR receiver=%s OR receiver='ALL' ORDER BY id DESC LIMIT 100",(me,me))
 page=header("Messages")+topbar(me)+nav_bar()+"<div class=card>"+SMALL_LOGO+"<h2>MESSAGES</h2><div id=chatBox style='max-height:52vh;overflow-y:auto;padding:6px'>"
 for r in reversed(rows):
  mine=str(val(r,'sender'))==me
  bg="linear-gradient(145deg,rgba(255,243,160,.88),rgba(255,215,0,.78))" if mine else "linear-gradient(145deg,rgba(255,255,255,.55),rgba(180,240,255,.35))"
  rad="22px 22px 6px 22px" if mine else "22px 22px 22px 6px";align="right" if mine else "left"
  page+="<div style='text-align:"+align+";margin:11px 0'><div style='display:inline-block;max-width:86%;text-align:left;background:"+bg+";backdrop-filter:blur(18px);border:1px solid rgba(255,255,255,.9);box-shadow:0 12px 26px rgba(0,0,0,.22);padding:13px 15px;border-radius:"+rad+"'>"
  page+="<b style='color:#800020;font-size:12px'>"+str(val(r,'sender'))+" → "+str(val(r,'receiver'))+"</b>"
  page+="<div style='font-size:16px;font-weight:700;margin:4px 0'>"+str(val(r,'message'))+"</div><small>"+str(val(r,'date'))+" • "+str(val(r,'time'))+"</small></div></div>"
 page+="</div><form method=post style='margin-top:14px'><select name=receiver>"
 for who in ["ADMIN","Shop 1","Shop 2","ALL"]:
  if who!=me:
   page+="<option>"+who+"</option>"
 page+="</select><div style='display:grid;grid-template-columns:1fr 58px;gap:9px;align-items:start'>"
 page+="<textarea name=message id=msgText placeholder='Write message...' rows=2 style='border-radius:24px'></textarea>"
 page+="<button type=button onclick='startVoice()' style='border-radius:50%;height:58px;padding:0;font-size:24px'>🎤</button></div><button>Send Message</button></form>"
 page+="<script>let cb=document.getElementById('chatBox');if(cb)cb.scrollTop=cb.scrollHeight;"
 page+="function startVoice(){let R=window.SpeechRecognition||window.webkitSpeechRecognition;if(!R){alert('Voice not supported');return}let rec=new R();rec.lang='en-US';rec.start();rec.onresult=function(e){document.getElementById('msgText').value+=e.results[0][0].transcript+' '}}</script>"
 page+="<a href='"+("/admin" if me=="ADMIN" else "/shop")+"' style='"+BLUE_BTN+"'>Back</a></div>"+OFF
 return page
@app.route("/manifest.json")
def manifest():
 return jsonify(name="Heaven Classic",short_name="HCFI",start_url="/",display="standalone",background_color="#050816",theme_color="#050816",icons=[{"src":"/icon.svg","sizes":"any","type":"image/svg+xml"}])
@app.route("/icon.svg")
def icon():
 svg="""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 200'><rect width='200' height='200' rx='44' fill='#050816'/><circle cx='100' cy='100' r='76' fill='#FFD700'/><circle cx='100' cy='100' r='76' fill='none' stroke='#00e5ff' stroke-width='4'/><text x='100' y='82' font-size='30' text-anchor='middle' fill='#07113d'>♛</text><text x='100' y='126' font-size='42' font-weight='900' text-anchor='middle' fill='#07113d' font-family='Arial'>HC</text></svg>"""
 return Response(svg,mimetype="image/svg+xml")
@app.route("/sw.js")
def sw():
 return Response("self.addEventListener('install',e=>{self.skipWaiting()});self.addEventListener('fetch',e=>{e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))});",mimetype="application/javascript")
try:
 init_db()
except Exception as e:
 print("DB init error:",e)
if __name__=="__main__":
 app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
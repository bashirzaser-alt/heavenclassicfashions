import os,sqlite3
from flask import Flask,request,redirect,session,send_file,g
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
app=Flask(__name__)
app.secret_key="heaven-secret-123"
DATABASE_URL=os.environ.get("DATABASE_URL")
USE_PG=bool(DATABASE_URL)
STYLE="<meta name=viewport content=width=device-width,initial-scale=1.0><style>*{box-sizing:border-box}body{font-family:Arial;background:#0f1663;margin:0;padding:12px;min-height:100vh}.top{text-align:center;color:white;padding:18px 0 6px}.top h1{margin:0;font-size:26px;letter-spacing:1px}.top p{color:#FFD700;font-weight:bold;font-size:13px;letter-spacing:2px}.logo{width:70px;height:70px;background:#FFD700;color:#0f1663;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:36px;font-weight:900;margin:0 auto 8px;border:3px solid white}.card{background:white;padding:20px;border-radius:22px;max-width:520px;margin:14px auto;box-shadow:0 12px 30px rgba(0,0,0,0.35)}h2,h3{text-align:center;color:#0f1663}input{width:100%;padding:14px;margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}button{width:100%;padding:15px;background:#0f1663;color:white;border:none;border-radius:13px;font-size:17px;font-weight:bold;cursor:pointer}button:active{transform:scale(0.98)}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:10px;border-bottom:1px solid #eee;text-align:left}.del{color:#d32f2f;text-decoration:none;font-weight:bold}a{color:#0f1663;font-weight:bold;text-decoration:none}.nav{display:flex;gap:8px;margin-top:14px}.nav a{flex:1;text-align:center;background:#eef0ff;padding:12px;border-radius:13px;font-size:14px}.msg{border:1px solid #eee;padding:11px;border-radius:13px;margin-bottom:9px;background:#fafafa}.swipe{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:14px;padding-bottom:6px}.swipe>div{min-width:100%;scroll-snap-align:start;border-radius:16px;padding:13px}audio{width:100%}@media(min-width:760px){.card{max-width:940px;padding:26px}.top h1{font-size:34px}}</style>"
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
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id SERIAL PRIMARY KEY, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id SERIAL PRIMARY KEY, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
        cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS msg_type TEXT")
        cur.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS audio_data TEXT")
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
        try:
            cur.execute("ALTER TABLE messages ADD COLUMN msg_type TEXT")
        except:
            pass
        try:
            cur.execute("ALTER TABLE messages ADD COLUMN audio_data TEXT")
        except:
            pass
    cur.close()
def q(sql,params=()):
    init_db()
    db=get_db()
    if USE_PG:
        import psycopg2.extras
        cur=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        sql2=sql.replace("?","%s")
        cur.execute(sql2,params)
    else:
        cur=db.cursor()
        cur.execute(sql,params)
    s=sql.strip().upper()
    if s.startswith("SELECT"):
        rows=cur.fetchall()
        cur.close()
        return rows
    if not USE_PG:
        db.commit()
    cur.close()
    return []
SHOPS={"1234":"Shop 1","5678":"Shop 2","9999":"ADMIN"}
def header(t):
    return STYLE+"<div class=top><div class=logo>H</div><h1>HEAVEN CLASSIC FASHIONS</h1><p>"+t+"</p></div>"
def make_chat(msgs,cid):
    html=""
    for m in reversed(msgs):
        who=m["sender"]
        if m["sender"]=="ADMIN":
            who="YOU (Boss)"
        mt="text"
        try:
            mt=m["msg_type"]
        except:
            mt="text"
        if mt=="voice":
            au=""
            try:
                au=m["audio_data"]
            except:
                au=""
            html=html+"<div class=msg><b>"+str(who)+"</b> <small>"+str(m["date"])+" "+str(m["time"])+" - VOICE</small><br><audio controls src="+str(au)+"></audio></div>"
        else:
            html=html+"<div class=msg><b>"+str(who)+"</b> <small>"+str(m["date"])+" "+str(m["time"])+"</small><br>"+str(m["message"])+"</div>"
    if html=="":
        html="<p style=text-align:center;color:#888>No messages yet</p>"
    html=html+"<form method=POST id=form-"+cid+"><input type=hidden name=to value="+cid+">"
    html=html+"<input type=hidden name=audio_data id=audio-"+cid+">"
    html=html+"<input name=message placeholder=Type-message><button type=submit>Send Text</button></form>"
    html=html+"<button type=button id=btn-"+cid+" onclick=startRec(this) style=background:#b71c1c;margin-top:8px>Tap to Record Voice - Tap Again to Stop and Send</button>"
    html=html+"<p id=status-"+cid+" style=text-align:center;color:#666></p>"
    return html
def voice_js():
    q1=chr(39)
    js="<script>var rec=null;var chunks=[];function startRec(btn){var cid=btn.id.replace("+q1+"btn-"+q1+","+q1+q1+");"
    js=js+"var st=document.getElementById("+q1+"status-"+q1+"+cid);"
    js=js+"if(rec && rec.state=="+q1+"recording"+q1+"){rec.stop();btn.textContent="+q1+"Tap to Record Voice"+q1+";st.textContent="+q1+"Sending voice..."+q1+";return;}"
    js=js+"navigator.mediaDevices.getUserMedia({audio:true}).then(function(stream){chunks=[];rec=new MediaRecorder(stream);"
    js=js+"rec.ondataavailable=function(e){chunks.push(e.data)};"
    js=js+"rec.onstop=function(){var blob=new Blob(chunks,{type:"+q1+"audio/webm"+q1+"});var r=new FileReader();"
    js=js+"r.onloadend=function(){document.getElementById("+q1+"audio-"+q1+"+cid).value=r.result;document.getElementById("+q1+"form-"+q1+"+cid).submit();};r.readAsDataURL(blob);};"
    js=js+"rec.start();btn.textContent="+q1+"Recording... Tap to STOP and SEND"+q1+";st.textContent="+q1+"Recording... speak now"+q1+";})"
    js=js+".catch(function(e){alert("+q1+"Allow microphone: "+q1+"+e);});}</script>"
    return js
@app.route("/",methods=["GET","POST"])
def login():
    if request.method=="POST":
        code=request.form.get("code","").strip()
        if code in SHOPS:
            session["shop"]=SHOPS[code]
            if session["shop"]=="ADMIN":
                return redirect("/admin")
            return redirect("/shop")
        return header("WELCOME")+"<div class=card><h2>Login</h2><p style=color:red;text-align:center>Wrong code</p><form method=POST><input name=code placeholder=Enter-Shop-Code required><button>Login</button></form></div>"
    return header("ELEGANCE - CLASS - FASHION")+"<div class=card><h2>Welcome Back</h2><p style=text-align:center;color:#666>Enter your shop code</p><form method=POST><input name=code placeholder=Enter-Shop-Code required><button>Login</button></form></div>"
@app.route("/shop",methods=["GET","POST"])
def shop():
    if "shop" not in session:
        return redirect("/")
    if session["shop"]=="ADMIN":
        return redirect("/")
    shop_name=session["shop"]
    today=kampala_now().strftime("%Y-%m-%d")
    if request.method=="POST":
        item=request.form.get("item","").strip()
        qty=int(request.form.get("qty",1) or 1)
        price=int(request.form.get("price",0) or 0)
        now=kampala_now()
        tm=now.strftime("%H:%M")
        q("INSERT INTO sales (shop,item,qty,price,date,time) VALUES (?,?,?,?,?,?)",(shop_name,item,qty,price,today,tm))
        return redirect("/shop")
    sales=q("SELECT * FROM sales WHERE shop=? AND date=? ORDER BY id DESC",(shop_name,today))
    total=0
    rows=""
    for s in sales:
        amt=s["qty"]*s["price"]
        total=total+amt
        rows=rows+"<tr><td>"+str(s["time"])+"</td><td>"+str(s["item"])+"</td><td>"+str(s["qty"])+"</td><td>UGX "+str(amt)+"</td><td><a class=del href=/delete/"+str(s["id"])+">Delete</a></td></tr>"
    if rows=="":
        rows="<tr><td colspan=5>No sales yet today</td></tr>"
    page=header(shop_name.upper()+" - TODAY")
    page=page+"<div class=card><h2>"+shop_name+"</h2>"
    page=page+"<div style=text-align:center;background:#e8eaf6;padding:14px;border-radius:14px>"
    page=page+"<small>"+today+"</small><br><b style=font-size:24px>Today Total: UGX "+str(total)+"</b></div>"
    page=page+"<form method=POST style=margin-top:12px><input name=item placeholder=Item-name required>"
    page=page+"<input name=qty type=number placeholder=Qty value=1 required>"
    page=page+"<input name=price type=number placeholder=Price-UGX required><button>+ Add Sale</button></form>"
    page=page+"<h3>Today Sales</h3><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"+rows+"</table>"
    page=page+"<div class=nav><a href=/messages>Messages to Boss</a><a href=/logout>Logout</a></div></div>"
    return page
@app.route("/admin")
def admin():
    if "shop" not in session:
        return redirect("/")
    if session["shop"]!="ADMIN":
        return redirect("/")
    today=kampala_now().strftime("%Y-%m-%d")
    sales=q("SELECT * FROM sales WHERE date=? ORDER BY id DESC",(today,))
    s1=[]
    s2=[]
    for s in sales:
        if s["shop"]=="Shop 1":
            s1.append(s)
        else:
            s2.append(s)
    t1=0
    t2=0
    for s in s1:
        t1=t1+s["qty"]*s["price"]
    for s in s2:
        t2=t2+s["qty"]*s["price"]
    gt=t1+t2
    def best(ss):
        if len(ss)==0:
            return "No sales yet"
        c={}
        for s in ss:
            if s["item"] in c:
                c[s["item"]]=c[s["item"]]+s["qty"]
            else:
                c[s["item"]]=s["qty"]
        b=max(c,key=c.get)
        return str(b)+" - "+str(c[b])+" sold"
    b1=best(s1)
    b2=best(s2)
    winner="Tie today"
    if t1>t2:
        winner="Shop 1 is winning today"
    if t2>t1:
        winner="Shop 2 is winning today"
    def rows_for(ss):
        r=""
        for s in ss:
            amt=s["qty"]*s["price"]
            r=r+"<tr><td>"+str(s["time"])+"</td><td>"+str(s["item"])+"</td><td>"+str(s["qty"])+"</td><td>UGX "+str(amt)+"</td><td><a class=del href=/delete/"+str(s["id"])+">Delete</a></td></tr>"
        if r=="":
            r="<tr><td colspan=5>No sales yet</td></tr>"
        return r
    r1=rows_for(s1)
    r2=rows_for(s2)
    page=header("BOSS DASHBOARD - "+today)
    page=page+"<div class=card><h2>Admin - Boss Only</h2>"
    page=page+"<div style=display:flex;gap:10px;text-align:center>"
    page=page+"<div style=flex:1;background:#0f1663;color:white;padding:15px;border-radius:15px><small>SHOP 1 TOTAL</small><br><b>UGX "+str(t1)+"</b></div>"
    page=page+"<div style=flex:1;background:#b71c1c;color:white;padding:15px;border-radius:15px><small>SHOP 2 TOTAL</small><br><b>UGX "+str(t2)+"</b></div></div>"
    page=page+"<div style=text-align:center;background:#FFF8E1;padding:13px;border-radius:13px;margin-top:11px><small>GRAND TOTAL TODAY</small><br><b style=font-size:26px>UGX "+str(gt)+"</b><br><b>"+winner+"</b></div>"
    page=page+"<p style=text-align:center;font-size:14px>Best Seller Shop 1: <b>"+b1+"</b><br>Best Seller Shop 2: <b>"+b2+"</b></p>"
    page=page+"<p style=text-align:center;color:#888;font-size:13px>Swipe sideways to see Shop 1 / Shop 2</p>"
    page=page+"<div class=swipe><div style=background:#eef2ff><h3>SHOP 1 - Sales List</h3><p style=text-align:center>Total: UGX "+str(t1)+"</p><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"+r1+"</table></div>"
    page=page+"<div style=background:#ffeeee><h3>SHOP 2 - Sales List</h3><p style=text-align:center>Total: UGX "+str(t2)+"</p><table><tr><th>Time</th><th>Item</th><th>Qty</th><th>Total</th><th></th></tr>"+r2+"</table></div></div>"
    page=page+"<div class=nav><a href=/messages>Messages</a><a href=/records>Records 30 Days</a><a href=/logout>Logout</a></div></div>"
    return page
@app.route("/messages",methods=["GET","POST"])
def messages():
    if "shop" not in session:
        return redirect("/")
    me=session["shop"]
    if request.method=="POST":
        to_shop=request.form.get("to")
        msg=request.form.get("message","").strip()
        audio_data=request.form.get("audio_data","")
        if me!="ADMIN":
            to_shop="ADMIN"
        now=kampala_now()
        d=now.strftime("%Y-%m-%d")
        tm=now.strftime("%H:%M")
        if audio_data!="":
            q("INSERT INTO messages (sender,receiver,message,date,time,msg_type,audio_data) VALUES (?,?,?,?,?,?,?)",(me,to_shop,"Voice message",d,tm,"voice",audio_data))
        elif msg!="":
            q("INSERT INTO messages (sender,receiver,message,date,time,msg_type,audio_data) VALUES (?,?,?,?,?,?,?)",(me,to_shop,msg,d,tm,"text",""))
        return redirect("/messages")
    if me=="ADMIN":
        all_msgs=q("SELECT * FROM messages ORDER BY id DESC")
    else:
        all_msgs=q("SELECT * FROM messages WHERE sender=? OR receiver=? ORDER BY id DESC",(me,me))
    chat1=[]
    chat2=[]
    for m in all_msgs:
        if m["sender"] in ("ADMIN","Shop 1") and m["receiver"] in ("ADMIN","Shop 1"):
            chat1.append(m)
        if m["sender"] in ("ADMIN","Shop 2") and m["receiver"] in ("ADMIN","Shop 2"):
            chat2.append(m)
    js=voice_js()
    if me=="ADMIN":
        page=header("MESSAGES - BOSS")
        page=page+"<div class=card><h2>Messages - Boss</h2><p style=text-align:center;color:#888>Swipe - Text + Voice</p>"
        page=page+"<div class=swipe><div style=background:#eef2ff><h3>Chat: Boss - Shop 1</h3>"+make_chat(chat1,"Shop 1")+"</div>"
        page=page+"<div style=background:#ffeeee><h3>Chat: Boss - Shop 2</h3>"+make_chat(chat2,"Shop 2")+"</div></div>"
        page=page+"<div class=nav><a href=/admin>Back to Admin</a><a href=/logout>Logout</a></div></div>"+js
        return page
    my=chat1
    to="Shop 1"
    if me=="Shop 2":
        my=chat2
        to="Shop 2"
    page=header("MESSAGES - "+me.upper())
    page=page+"<div class=card><h2>Chat with Boss - "+me+"</h2><p style=text-align:center;color:#888>Text + Voice</p>"+make_chat(my,to)
    page=page+"<div class=nav><a href=/shop>Back to Shop</a><a href=/logout>Logout</a></div></div>"+js
    return page
@app.route("/records")
def records():
    if "shop" not in session:
        return redirect("/")
    if session["shop"]!="ADMIN":
        return redirect("/shop")
    start=(kampala_now()-timedelta(days=30)).strftime("%Y-%m-%d")
    sales=q("SELECT * FROM sales WHERE date>=? ORDER BY id DESC",(start,))
    from collections import defaultdict
    daily=defaultdict(lambda:{"Shop 1":0,"Shop 2":0})
    for s in sales:
        daily[s["date"]][s["shop"]]=daily[s["date"]][s["shop"]]+s["qty"]*s["price"]
    rows=""
    for d in sorted(daily.keys(),reverse=True):
        s1=daily[d]["Shop 1"]
        s2=daily[d]["Shop 2"]
        rows=rows+"<tr><td>"+str(d)+"</td><td>UGX "+str(s1)+"</td><td>UGX "+str(s2)+"</td><td><b>UGX "+str(s1+s2)+"</b></td></tr>"
    if rows=="":
        rows="<tr><td colspan=4>No records</td></tr>"
    page=header("RECORDS - LAST 30 DAYS")
    page=page+"<div class=card><h2>Records - Last 30 Days</h2><table><tr><th>Date</th><th>Shop 1 Total</th><th>Shop 2 Total</th><th>Grand Total</th></tr>"+rows+"</table>"
    page=page+"<div class=nav><a href=/admin>Back to Admin</a><a href=/logout>Logout</a></div></div>"
    return page
@app.route("/delete/<int:sid>")
def delete(sid):
    if "shop" not in session:
        return redirect("/")
    if session["shop"]=="ADMIN":
        q("DELETE FROM sales WHERE id=?",(sid,))
        return redirect("/admin")
    q("DELETE FROM sales WHERE id=? AND shop=?",(sid,session["shop"]))
    return redirect("/shop")
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")
@app.route("/manifest.json")
def manifest():
    return {"name":"Heaven Classic Fashions","short_name":"Heaven","start_url":"/","display":"standalone","background_color":"#0f1663","theme_color":"#0f1663","icons":[{"src":"/icon.png","sizes":"512x512","type":"image/png"}]}
@app.route("/icon.png")
def icon():
    from PIL import Image,ImageDraw,ImageFont
    import io
    img=Image.new("RGB",(512,512),"#0f1663")
    d=ImageDraw.Draw(img)
    d.ellipse([30,30,482,482],outline="#FFD700",width=12)
    try:
        font=ImageFont.truetype("DejaVuSans-Bold.ttf",200)
    except:
        font=ImageFont.load_default()
    d.text((256,256),"H",fill="white",font=font,anchor="mm")
    buf=io.BytesIO()
    img.save(buf,format="PNG")
    buf.seek(0)
    return send_file(buf,mimetype="image/png")
if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",10000)))
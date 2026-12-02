import os,sqlite3
from flask import Flask,request,redirect,session,send_file,g
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
app=Flask(__name__)
app.secret_key="heaven-secret-123"
DATABASE_URL=os.environ.get("DATABASE_URL")
USE_PG=bool(DATABASE_URL)
STYLE="<meta name=viewport content=width=device-width,initial-scale=1.0><style>*{box-sizing:border-box}body{font-family:Arial;background:#0f1663;margin:0;padding:12px;min-height:100vh}.top{text-align:center;color:white;padding:18px 0 6px}.top h1{margin:0;font-size:26px;letter-spacing:1px}.top p{color:#FFD700;font-weight:bold;font-size:13px;letter-spacing:2px}.logo{width:70px;height:70px;background:#FFD700;color:#0f1663;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:36px;font-weight:900;margin:0 auto 8px;border:3px solid white}.card{background:white;padding:20px;border-radius:22px;max-width:520px;margin:14px auto;box-shadow:0 12px 30px rgba(0,0,0,0.35)}h2,h3{text-align:center;color:#0f1663}input{width:100%;padding:14px;margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}button{width:100%;padding:15px;background:#0f1663;color:white;border:none;border-radius:13px;font-size:17px;font-weight:bold;cursor:pointer}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:10px;border-bottom:1px solid #eee;text-align:left;vertical-align:top}.del{color:#d32f2f;text-decoration:none;font-weight:bold}a{color:#0f1663;font-weight:bold;text-decoration:none}.nav{display:flex;gap:8px;margin-top:14px}.nav a{flex:1;text-align:center;background:#eef0ff;padding:12px;border-radius:13px;font-size:14px}.msg{border:1px solid #eee;padding:11px;border-radius:13px;margin-bottom:9px;background:#fafafa}.swipe{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:14px;padding-bottom:6px}.swipe>div{min-width:100%;scroll-snap-align:start;border-radius:16px;padding:13px}audio{width:100%}.itemline{font-size:13px;line-height:1.6}@media(min-width:760px){.card{max-width:980px;padding:26px}.top h1{font-size:34px}}</style>"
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
    js=js+"rec.onstop=function
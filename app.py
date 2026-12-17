import os,sqlite3,base64
from flask import Flask,request,redirect,session,g,jsonify
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
app=Flask(__name__)
app.secret_key="heaven-123"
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
 if db is not None: db.close()
def init_db():
 db=get_db();cur=db.cursor()
 if USE_PG:
  cur.execute("CREATE TABLE IF NOT EXISTS sales (id SERIAL PRIMARY KEY, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT, client_id TEXT UNIQUE)")
  cur.execute("CREATE TABLE IF NOT EXISTS messages (id SERIAL PRIMARY KEY, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS photos (id SERIAL PRIMARY KEY, shop TEXT, caption TEXT, image TEXT, date TEXT, time TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS orders (id SERIAL PRIMARY KEY, customer TEXT, item TEXT, qty INTEGER, price INTEGER, total INTEGER, paid INTEGER, balance INTEGER, status TEXT, shop TEXT, date TEXT, time TEXT)")
 else:
  cur.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT, client_id TEXT UNIQUE)")
  cur.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS photos (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, caption TEXT, image TEXT, date TEXT, time TEXT)")
  cur.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT, item TEXT, qty INTEGER, price INTEGER, total INTEGER, paid INTEGER, balance INTEGER, status TEXT, shop TEXT, date TEXT, time TEXT)")
 if not USE_PG: db.commit()
 cur.close()
def q(sql,params=()):
 db=get_db()
 if USE_PG:
  import psycopg2.extras
  cur=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
  cur.execute(sql.replace("?","%s"),params)
 else:
  cur=db.cursor();cur.execute(sql,params)
 if sql.strip().upper().startswith("SELECT"):
  rows=cur.fetchall();cur.close();return rows
 if not USE_PG: db.commit()
 cur.close();return []
SHOPS={"1234":"Shop 1","5678":"Shop 2","9999":"ADMIN"}
LOGO="<div style='text-align:center;padding:16px 10px 8px'>"
LOGO+="<div style='width:105px;height:105px;margin:0 auto;background:linear-gradient(145deg,#FFF8C5,#FFD700 40%,#FF8F00);border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;border:3px solid #fff'>"
LOGO+="<div style='font-size:20px'>👑</div>"
LOGO+="<div style='font-family:Georgia,serif;font-size:26px;font-weight:900;color:#0f1663'>HCF</div>"
LOGO+="<div style='font-size:15px'>👗</div></div>"
LOGO+="<h1 style='font-family:Georgia,serif;font-size:28px;letter-spacing:4px;color:#FFD700;margin:10px 0 0'>HEAVEN CLASS<br><span style='font-size:19px;letter-spacing:8px'>FASHIONS</span></h1></div>"
def header(t):
 s="<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
 s+="<title>"+t+"</title><style>"
 s+="body{background:#0f1663;font-family:Arial;margin:0;padding:0}"
 s+=".card{background:white;padding:22px;color:#222}"
 s+="h2,h3{text-align:center;color:#0f1663}"
 s+="input,select{width:100%;padding:14px;margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}"
 s+="button{width:100%;padding:15px;background:#0f1663;color:white;border:none;border-radius:13px;font-size:17px;font-weight:bold}"
 s+="table{width:100%;border-collapse:collapse;font-size:15px}"
 s+="th,td{padding:10px;border-bottom:1px solid #eee;text-align:left}"
 s+="a{color:#0f1663;font-weight:bold;text-decoration:none}"
 s+=".del{color:#d32f2f;background:#ffebeb;border:1px solid #ffcaca;padding:7px 14px;border-radius:9px;display:inline-block;font-size:14px;font-weight:bold}"
 s+="*{box-sizing:border-box}</style></head><body>"+LOGO
 return s
def bell_box(me):
 if me=="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender!='ADMIN' ORDER BY id DESC LIMIT 1")
 else:
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL') ORDER BY id DESC LIMIT 1",(me,))
 if not msgs:
  return "<div style='text-align:center;background:#fff;padding:10px;border-radius:12px;margin:10px 0'>🔔 No new messages</div>"
 m=msgs[0];
def msg_preview(me):
 if me!="ADMIN":
  msgs=q("SELECT * FROM messages WHERE sender='ADMIN' AND (receiver=? OR receiver='ALL') ORDER BY id DESC LIMIT 5",(me,))
  if not msgs: return "<div style='background:#fff3cd;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>💬 Messages</b><br><small>No new</small><br><a href=/messages>Open Messages</a></div>"
  last=msgs[0];return f"<div style='background:#fff3cd;padding:12px;border-radius:12px;margin-bottom:12px'><b>💬 {len(msgs)} new</b><br><div style='background:white;padding:10px;border-radius:10px'>{last['sender']}<br>{str(last['message'])[:80]}</div><a href=/messages>Open - Show More</a></div>"
 html=""
 for shopname in ["Shop 1","Shop 2"]:
  msgs=q("SELECT * FROM messages WHERE sender=? ORDER BY id DESC LIMIT 5",(shopname,))
  if not msgs: html+=f"<div style='background:#eef1ff;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>{shopname} 💬 No messages</b></div>"
  else:
   last=msgs[0];html+=f"<div style='background:#eef1ff;padding:12px;border-radius:12px;margin-bottom:12px'><b>{shopname} 💬 {len(msgs)} new</b><br><div style='background:white;padding:10px;border-radius:10px'>{last['sender']}<br>{str(last['message'])[:80]}</div><a href=/messages>Open</a></div>"
 return html
def photo_preview(me):
 if me!="ADMIN":
  pics=q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC LIMIT 5",(me,))
  if pics: return f"<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>📷 {len(pics)} photo(s) available</b><br><a href=/messages>View in Messages</a></div>"
  return ""
 html=""
 for shopname in ["Shop 1","Shop 2"]:
  pics=q("SELECT * FROM photos WHERE shop=? ORDER BY id DESC LIMIT 5",(shopname,))
  if not pics: html+=f"<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>📷 {shopname} - No photos</b></div>"
  else: html+=f"<div style='background:#e8f5e9;padding:12px;border-radius:12px;margin-bottom:12px;text-align:center'><b>📷 {shopname} - {len(pics)} photo(s) available</b><br><a href=/messages>View</a></div>"
 return html
def whatsapp_box(me):
 if me=="ADMIN": return msg_preview(me)+photo_preview(me)
 html=msg_preview(me)+photo_preview(me)
 html+="<form method=POST action=/send-whatsapp enctype=multipart/form-data style='background:white;padding:8px;border-radius:30px;border:1px solid #ddd;display:flex;gap:6px;align-items:center'><input id='h
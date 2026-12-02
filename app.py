import os, sqlite3
from flask import Flask, request, redirect, session, send_file, g
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
app = Flask(__name__)
app.secret_key = 'heaven-secret-123'
DATABASE_URL = os.environ.get('DATABASE_URL')
USE_PG = bool(DATABASE_URL)
def kampala_now():
    return datetime.now(ZoneInfo('Africa/Kampala'))
def get_db():
    if 'db' not in g:
        if USE_PG:
            import psycopg2
            g.db = psycopg2.connect(DATABASE_URL, sslmode='require')
            g.db.autocommit = True
        else:
            g.db = sqlite3.connect('sales.db')
            g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()
def init_db():
    db = get_db()
    cur = db.cursor()
    if USE_PG:
        cur.execute('CREATE TABLE IF NOT EXISTS sales (id SERIAL PRIMARY KEY, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)')
        cur.execute('CREATE TABLE IF NOT EXISTS messages (id SERIAL PRIMARY KEY, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)')
        cur.execute('ALTER TABLE messages ADD COLUMN IF NOT EXISTS msg_type TEXT DEFAULT text')
        cur.execute('ALTER TABLE messages ADD COLUMN IF NOT EXISTS audio_data TEXT DEFAULT ' + chr(39) + chr(39))
    else:
        cur.execute('CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, shop TEXT, item TEXT, qty INTEGER, price INTEGER, date TEXT, time TEXT)')
        cur.execute('CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, receiver TEXT, message TEXT, date TEXT, time TEXT)')
        try:
            cur.execute('ALTER TABLE messages ADD COLUMN msg_type TEXT DEFAULT text')
        except:
            pass
        try:
            cur.execute('ALTER TABLE messages ADD COLUMN audio_data TEXT DEFAULT ' + chr(39) + chr(39))
        except:
            pass
    cur.close()
def q(sql, params=()):
    init_db()
    db = get_db()
    if USE_PG:
        import psycopg2.extras
        cur = db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(sql.replace('?', '%s'), params)
        if sql.strip().upper().startswith('SELECT'):
            rows = cur.fetchall()
            cur.close()
            return rows
        cur.close()
        return []
    else:
        cur = db.cursor()
        cur.execute(sql, params)
        if sql.strip().upper().startswith('SELECT'):
            rows = cur.fetchall()
            cur.close()
            return rows
        db.commit()
        cur.close()
        return []
SHOPS = {'1234': 'Shop 1', '5678': 'Shop 2', '9999': 'ADMIN'}
STYLE = '<meta name=viewport content=width=device-width, initial-scale=1.0><style>*{box-sizing:border-box}body{font-family:Arial;background:#1a237e;margin:0;padding:12px;min-height:100vh}.top{text-align:center;color:white}.top h1{margin:0;font-size:24px}.top p{color:#FFD700;font-weight:bold;font-size:13px}.card{background:white;padding:16px;border-radius:18px;max-width:520px;margin:12px auto;box-shadow:0 8px 25px rgba(0,0,0,0.25)}h2,h3{text-align:center;color:#1a237e}input{width:100%;padding:13px;margin:6px 0;border:2px solid #e0e0e0;border-radius:12px;font-size:16px}button{width:100%;padding:14px;background:#1a237e;color:white;border:none;border-radius:12
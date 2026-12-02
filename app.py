import os
import sqlite3
from flask import Flask
from flask import request
from flask import redirect
from flask import session
from flask import send_file
from flask import g
from datetime import datetime
from datetime import timedelta
from zoneinfo import ZoneInfo
app = Flask(__name__)
app.secret_key = "heaven-123"
DATABASE_URL = os.environ.get("DATABASE_URL")
USE_PG = bool(DATABASE_URL)
A1 = "<meta name=viewport "
A2 = "content=width=device-width,"
A3 = "initial-scale=1.0>"
A4 = "<style>body{font-family:Arial;"
A5 = "background:#0f1663;"
A6 = "margin:0;padding:12px}"
A7 = ".top{text-align:center;"
A8 = "color:white}"
A9 = ".top h1{margin:0;"
A10 = "font-size:26px}"
A11 = ".top p{color:#FFD700;"
A12 = "font-weight:bold}"
A13 = ".logo{width:70px;"
A14 = "height:70px;"
A15 = "background:#FFD700;"
A16 = "color:#0f1663;"
A17 = "border-radius:50%;"
A18 = "display:flex;"
A19 = "align-items:center;"
A20 = "justify-content:center;"
A21 = "font-size:36px;"
A22 = "font-weight:900;"
A23 = "margin:0 auto 8px;"
A24 = "border:3px solid white}"
A25 = ".card{background:white;"
A26 = "padding:20px;"
A27 = "border-radius:22px;"
A28 = "max-width:520px;"
A29 = "margin:14px auto}"
A30 = "h2,h3{text-align:center;"
A31 = "color:#0f1663}"
A32 = "input{width:100%;"
A33 = "padding:14px;"
A34 = "margin:7px 0;"
A35 = "border:2px solid #e0e0e0;"
A36 = "border-radius:13px;"
A37 = "font-size:16px}"
A38 = "button{width:100%;"
A39 = "padding:15px;"
A40 = "background:#0f1663;"
A41 = "color:white;border:none;"
A42 = "border-radius:13px;"
A43 = "font-size:17px;"
A44 = "font-weight:bold}"
A45 = "table{width:100%;}"
A46 = "th,td{padding:10px;"
A47 = "border-bottom:1px solid #eee;"
A48 = "text-align:left}"
A49 = ".del{color:red;"
A50 = "text-decoration:none}"
A51 = "a{color:#0f1663;"
A52 = "font-weight:bold}"
A53 = ".nav{display:flex;gap:8px;"
A54 = "margin-top:14px}"
A55 = ".nav a{flex:1;"
A56 = "text-align:center;"
A57 = "background:#eef0ff;"
A58 = "padding:12px;"
A59 = "border-radius:13px;"
A60 =
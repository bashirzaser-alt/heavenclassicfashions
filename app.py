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
app.secret_key = "heaven-secret-123"
DATABASE_URL = os.environ.get("DATABASE_URL")
USE_PG = bool(DATABASE_URL)
STYLE1 = "<meta name=viewport content=width=device-width,initial-scale=1.0>"
STYLE2 = "<style>body{font-family:Arial;background:#0f1663;margin:0;padding:12px}"
STYLE3 = ".top{text-align:center;color:white}.top h1{margin:0;font-size:26px}"
STYLE4 = ".top p{color:#FFD700;font-weight:bold}.logo{width:70px;height:70px}"
STYLE5 = "background:#FFD700;color:#0f1663;border-radius:50%;display:flex;"
STYLE6 = "align-items:center;justify-content:center;font-size:36px;font-weight:900;"
STYLE7 = "margin:0 auto 8px;border:3px solid white}.card{background:white;"
STYLE8 = "padding:20px;border-radius:22px;max-width:520px;margin:14px auto}"
STYLE9 = "h2,h3{text-align:center;color:#0f1663}input{width:100%;padding:14px;"
STYLE10 = "margin:7px 0;border:2px solid #e0e0e0;border-radius:13px;font-size:16px}"
STYLE11 = "button{width:100%;padding:15px;background:#0f1663;color:white;border:none;"
STYLE12 = "border-radius:13px;font-size:17px;font-weight:bold}table{width:100%;}"
STYLE13 = "th,td{padding:10px;border
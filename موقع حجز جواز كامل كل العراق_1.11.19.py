# -*- coding: utf-8 -*-
import json
import os
import secrets
import re
import io
import shutil
import subprocess
try:
    import cv2
    import numpy as np
    import pytesseract
except Exception:
    cv2 = None
    np = None
    pytesseract = None
from datetime import datetime, timedelta
from flask import Flask, request, render_template_string, redirect, url_for, session, flash, jsonify, send_file, make_response, send_from_directory
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

app = Flask(__name__)

@app.before_request
def _no_login_mode():
    pass

app.secret_key = "super_secret_key_ayniq_v6_2026"

app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=30)
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

BASE_URL = "https://api.ayniq.app"
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

DB_PATH = os.path.join(BASE_DIR, "users_db.json")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
LOGS_PATH = os.path.join(BASE_DIR, "activity_logs.json")
BOOKING_RECORDS_PATH = os.path.join(BASE_DIR, "booking_records.json")
PROXIES_DB_PATH = os.path.join(BASE_DIR, "proxies_db.json")
PERSISTENT_SESSIONS_PATH = os.path.join(BASE_DIR, "persistent_sessions.json")
MESSAGES_PATH = os.path.join(BASE_DIR, "messages.json")
ANNOUNCEMENTS_PATH = os.path.join(BASE_DIR, "announcements.json")
PRIVATE_MESSAGES_PATH = os.path.join(BASE_DIR, "private_messages.json")
VIP_OFFICES_PATH = os.path.join(BASE_DIR, "vip_offices.json")
IMAGE_DATA_PATH = os.path.join(BASE_DIR, "image_data_records.json")
IMAGE_UPLOAD_DIR = os.path.join(BASE_DIR, "image_data_uploads")
os.makedirs(IMAGE_UPLOAD_DIR, exist_ok=True)

OFFICES = {
    # كركوك
    "kirkuk": {"name": "جوازات كركوك", "uuid": "9becb301-c147-4f8f-a238-415a7a0a0052", "province": "kirkuk", "vip": "false"},
    "hawija": {"name": "جوازات الحويجة", "uuid": "c7a9b7ce-0b15-4908-aa87-d290d61c890c", "province": "kirkuk", "vip": "false"},

    # نينوى
    "ninawa_aysar": {"name": "جوازات الموصل الأيسر", "uuid": "0269ca9c-2e8a-49e4-bd3e-ca15ad2a7a8c", "province": "ninawa", "vip": "false"},
    "ninawa_ayman": {"name": "جوازات الموصل الأيمن", "uuid": "808a4e00-19ef-43c4-a2f5-5683a1c65d5a", "province": "ninawa", "vip": "false"},

    # دهوك
    "duhok": {"name": "جوازات دهوك", "uuid": "14870d3e-ffb1-4b6f-9416-c42ee3087f10", "province": "duhok", "vip": "false"},
    "zakho": {"name": "جوازات زاخو", "uuid": "4d1976ca-d9bb-4431-9521-bece073a5513", "province": "duhok", "vip": "false"},
    "akra": {"name": "جوازات عقرة", "uuid": "a03c017c-32ea-48e3-a8e6-c786d39753d4", "province": "duhok", "vip": "false"},

    # أربيل
    "erbil_second": {"name": "جوازات أربيل الثاني", "uuid": "b170e523-7362-4ab6-a19b-2d8142f8f9e2", "province": "erbil", "vip": "false"},
    "erbil_central": {"name": "جوازات أربيل مركزي", "uuid": "113c33ab-3214-4232-a1ba-a6f6af6db31d", "province": "erbil", "vip": "false"},
    "soran": {"name": "جوازات سوران", "uuid": "5f0613f5-647d-4855-a949-6e8424b780c7", "province": "erbil", "vip": "false"},
    "koya": {"name": "جوازات كويه", "uuid": "68f39908-b0b8-42af-8118-029dd1075f56", "province": "erbil", "vip": "false"},

    # السليمانية
    "sulaymaniyah_first": {"name": "جوازات السليمانية الأول", "uuid": "7500d4dd-a05c-4d39-9c35-b6e8703ba7e6", "province": "sulaymaniyah", "vip": "false"},
    "jamjamal": {"name": "جوازات جمجمال", "uuid": "ef3b8bd3-3a3f-4db7-a548-2f03c9ad68a2", "province": "sulaymaniyah", "vip": "false"},
    "halabja": {"name": "جوازات حلبجة", "uuid": "b0223270-f9fb-4e15-b98f-838543cf8148", "province": "sulaymaniyah", "vip": "false"},
    "rania": {"name": "جوازات رانية", "uuid": "1e33b2dc-ef82-4062-a48b-3d2d35725374", "province": "sulaymaniyah", "vip": "false"},
    "kalar": {"name": "جوازات كلار", "uuid": "67d858ba-eb8a-4be0-b827-e9135a37273d", "province": "sulaymaniyah", "vip": "false"},

    # صلاح الدين
    "balad": {"name": "جوازات بلد", "uuid": "71ef5ea9-f237-41fb-a617-b31607ccec8f", "province": "salahaddin", "vip": "false"},
    "tikrit": {"name": "جوازات تكريت", "uuid": "85f7a8be-ac2e-452c-baec-2e604661942a", "province": "salahaddin", "vip": "false"},
    "samarra": {"name": "جوازات سامراء", "uuid": "fc20e9d4-6ce7-4b16-afd3-b248e0040cde", "province": "salahaddin", "vip": "false"},

    # ديالى
    "diyala": {"name": "جوازات ديالى", "uuid": "c486b816-0856-4912-929d-2a7eb085491a", "province": "diyala", "vip": "false"},

    # الديوانية
    "diwaniyah": {"name": "جوازات الديوانية", "uuid": "39218002-9fc4-4d5b-a276-44e3b2e8b3c9", "province": "diwaniyah", "vip": "false"},

    # المثنى
    "samawah": {"name": "جوازات السماوة", "uuid": "549ebb49-2767-4c14-bccf-1d205220e4e5", "province": "muthanna", "vip": "false"},

    # ذي قار
    "suq_alshuyukh": {"name": "جوازات سوق الشيوخ", "uuid": "875d8cf1-cb04-4fe7-90d2-bd7dbf65d58a", "province": "thiqar", "vip": "false"},
    "rifai": {"name": "جوازات الرفاعي", "uuid": "c6347c00-c6b8-452b-864b-6385fdf5ddf2", "province": "thiqar", "vip": "false"},
    "shatrah": {"name": "جوازات الشطرة", "uuid": "bf036813-12e2-47e1-bdc8-9d18f093ab18", "province": "thiqar", "vip": "false"},
    "nasiriyah": {"name": "جوازات الناصرية", "uuid": "c5c7063f-b274-449d-b23a-d033b0eea6ab", "province": "thiqar", "vip": "false"},

    # ميسان
    "amarah": {"name": "جوازات ميسان العمارة", "uuid": "bf9c9d5b-b49f-4e2c-867e-7fa074965ab7", "province": "maysan", "vip": "false"},

    # واسط
    "suwayrah": {"name": "جوازات الصويرة", "uuid": "d1451fb5-0712-4e6b-9a5c-6c51672fc381", "province": "wasit", "vip": "false"},
    "kut": {"name": "جوازات الكوت", "uuid": "0667570a-a3cb-4c4e-aa66-40d7e68b436d", "province": "wasit", "vip": "false"},

    # بابل
    "hillah": {"name": "جوازات الحلة", "uuid": "cbc96252-d876-48f5-a804-6c21b21c786b", "province": "babylon", "vip": "false"},
    "qasim": {"name": "جوازات القاسم", "uuid": "f81cd3c8-3d79-4d20-bd4b-5d9e194c987a", "province": "babylon", "vip": "false"},

    # الأنبار
    "ramadi": {"name": "جوازات الرمادي", "uuid": "e8e59eb7-dbef-4fd5-a0f4-0ba02f1d89cd", "province": "anbar", "vip": "false"},
    "fallujah": {"name": "جوازات الفلوجة", "uuid": "ecde3da2-e982-4da3-9a8b-4dea76d62d55", "province": "anbar", "vip": "false"},
    "anah": {"name": "جوازات عنه", "uuid": "fcf9b97e-a171-4a08-a1c0-58797016902e", "province": "anbar", "vip": "false"},

    # البصرة
    "jubailah": {"name": "جوازات الجبيلة", "uuid": "c6642f30-13b2-4442-b210-2ee3f408fa4f", "province": "basra", "vip": "false"},
    "zubayr": {"name": "جوازات الزبير", "uuid": "1e779973-eb94-4c0d-b49d-c2d5aed95387", "province": "basra", "vip": "false"},
    "tuwaisah": {"name": "جوازات الطويسة", "uuid": "4ed15748-2b7d-458d-bead-6c53043ecac1", "province": "basra", "vip": "false"},
    "qurnah": {"name": "جوازات القرنة", "uuid": "a122584f-6ac4-4c21-bf54-276763e7127a", "province": "basra", "vip": "false"},

    # النجف الأشرف
    "kufah": {"name": "جوازات الكوفة", "uuid": "ff795933-42e2-4ab7-9a67-e654a352b5a8", "province": "najaf", "vip": "false"},
    "mishkhab": {"name": "جوازات المشخاب", "uuid": "aa19393e-547d-4552-ba18-b830606cacdd", "province": "najaf", "vip": "false"},
    "najaf_central": {"name": "جوازات النجف المركز", "uuid": "c6970be6-3262-4021-8923-0485f9a08d49", "province": "najaf", "vip": "false"},

    # كربلاء المقدسة
    "karbala": {"name": "جوازات كربلاء المقدسة", "uuid": "10f68fd2-7092-4d31-9da0-534278281c49", "province": "karbala", "vip": "false"},
    "hindiyah": {"name": "جوازات الهندية", "uuid": "0028852d-607d-4577-89ad-adcb0fe5fc2c", "province": "karbala", "vip": "false"},

    # بغداد
    "adhamiyah": {"name": "جوازات الأعظمية", "uuid": "db1be20f-4798-4b11-9490-00e5f0ddc57b", "province": "baghdad", "vip": "false"},
    "rusafa_zayuna": {"name": "جوازات الرصافة - زيونة", "uuid": "45e44e1d-ce81-4502-867b-afaea258a027", "province": "baghdad", "vip": "false"},
    "sulaikh": {"name": "جوازات الصليخ", "uuid": "ce823f16-d063-447b-8ebc-c1320b8183d2", "province": "baghdad", "vip": "false"},
    "kadhimiya": {"name": "جوازات الكاظمية", "uuid": "eed54427-a005-471a-9a5b-307924ccebfc", "province": "baghdad", "vip": "false"},
    "karrada": {"name": "جوازات الكرادة", "uuid": "d67090fd-3b14-4cf8-aa40-0211e5c610d2", "province": "baghdad", "vip": "false"},
    "karkh_alawi": {"name": "جوازات الكرخ - العلاوي", "uuid": "04105da6-9e31-497a-b310-e150822fcf58", "province": "baghdad", "vip": "false"},
    "mahmudiyah": {"name": "جوازات المحمودية", "uuid": "e1c6e360-1317-48de-9828-5d39aa15a955", "province": "baghdad", "vip": "false"},
    "mansour": {"name": "جوازات المنصور", "uuid": "d27f8399-0f02-4b0a-9221-c5cfb0910313", "province": "baghdad", "vip": "false"},
    "sadr_city_first": {"name": "جوازات مدينة الصدر الأول (صباحي)", "uuid": "ac50b4f9-4bb9-416b-85a1-c9c5507808f0", "province": "baghdad", "vip": "false"},
    "sadr_city_second": {"name": "جوازات مدينة الصدر الثاني (مسائي)", "uuid": "1afcb050-d831-46f8-8d86-5c9b38a25686", "province": "baghdad", "vip": "false"},
}





PROVINCES_MAP = {
    
    "kirkuk": "كركوك",
    "ninawa": "نينوى",
    "duhok": "دهوك",
    "erbil": "أربيل",
    "sulaymaniyah": "السليمانية",
    "salahaddin": "صلاح الدين",
    "diyala": "ديالى",
    "diwaniyah": "الديوانية",
    "muthanna": "المثنى",
    "thiqar": "ذي قار",
    "maysan": "ميسان",
    "wasit": "واسط",
    "babylon": "بابل",
    "anbar": "الأنبار",
    "basra": "البصرة",
    "najaf": "النجف",
    "karbala": "كربلاء",
    "baghdad": "بغداد"
}

# ========== دوال المساعدة ==========
def load_json(path, default_data=None):
    if default_data is None: default_data = {} if not isinstance(default_data, list) else []
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            try: return json.load(f)
            except: return default_data
    return default_data

def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def load_image_records():
    data = load_json(IMAGE_DATA_PATH, [])
    return data if isinstance(data, list) else []

def save_image_records(data):
    save_json(IMAGE_DATA_PATH, data)

def get_user_session_path():
    username = session.get('username', 'unknown')
    return os.path.join(BASE_DIR, f"sessions_{username}.json")

def log_activity(username, action, details=""):
    logs = load_json(LOGS_PATH, [])
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logs.insert(0, {"time": now, "user": username, "action": action, "details": details})
    save_json(LOGS_PATH, logs[:500])

def load_persistent_sessions():
    return load_json(PERSISTENT_SESSIONS_PATH, {})

def save_persistent_session(session_id, username, role):
    sessions = load_persistent_sessions()
    sessions[session_id] = {"username": username, "role": role, "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "last_activity": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    save_json(PERSISTENT_SESSIONS_PATH, sessions)

def update_persistent_session_activity(session_id):
    sessions = load_persistent_sessions()
    if session_id in sessions:
        sessions[session_id]["last_activity"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_json(PERSISTENT_SESSIONS_PATH, sessions)

def remove_persistent_session(session_id):
    sessions = load_persistent_sessions()
    if session_id in sessions:
        del sessions[session_id]
        save_json(PERSISTENT_SESSIONS_PATH, sessions)

def cleanup_old_sessions():
    sessions = load_persistent_sessions()
    cutoff = datetime.now() - timedelta(days=30)
    to_remove = [sid for sid, data in sessions.items() if datetime.strptime(data.get("last_activity", "2000-01-01 00:00:00"), "%Y-%m-%d %H:%M:%S") < cutoff]
    for sid in to_remove: del sessions[sid]
    if to_remove: save_json(PERSISTENT_SESSIONS_PATH, sessions)

def get_proxy_dict(proxy_url):
    if not proxy_url or proxy_url.strip() == "": return None
    return {"http": proxy_url.strip(), "https": proxy_url.strip()}

def get_proxy_for_user(username):
    proxies_db = load_json(PROXIES_DB_PATH, {})
    user_proxy = proxies_db.get(username, {})
    if user_proxy.get("enabled") and user_proxy.get("proxy_url"):
        return get_proxy_dict(user_proxy["proxy_url"])
    return None

def create_session_for_user(username):
    session_req = requests.Session()
    retries = Retry(total=1, backoff_factor=0.3, status_forcelist=[500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retries)
    session_req.mount('http://', adapter)
    session_req.mount('https://', adapter)
    proxy = get_proxy_for_user(username)
    if proxy: session_req.proxies.update(proxy)
    return session_req

def get_headers(token=None):
    config = load_json(CONFIG_PATH, {"firebase_token": ""})
    h = {
        "User-Agent": "com.moi.ayniq 1.11.19",
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "timezone": "Asia/Baghdad",
        "accept-language": "ar-IQ",
        "device-id": "TP1A.220624.014",
        "host": "api.ayniq.app",
        "x-firebase-messaging-token": "e6roXU6aSduc0W0CcTDcsK:APA91bHsBElbzqMG3LJe-zF-yKkAqu0p2ilXaTMFYxsIvIfVf3zicDx8t930Hn98PTfTNtxZ6Zr1eqtM-2jW1dUKFkzN8yjj-wvxnT76JQufl0NyVrwuX4c",
        "x-firebase-installations-id": "e6roXU6aSduc0W0CcTDcsK",
        "x-firebase-appcheck": config.get("firebase_token", "")
    }
    if token: h["Authorization"] = f"Bearer {token}"
    return h

def init_system():
    db = load_json(DB_PATH, {})
    if "admin" not in db:
        db["admin"] = {"password": "admin", "role": "admin", "banned": False, "stats": 0, "device_fingerprint": None, "device_token": None, "last_login": None}
        save_json(DB_PATH, db)
    for u in db:
        if "device_fingerprint" not in db[u]: db[u]["device_fingerprint"] = None
        if "device_token" not in db[u]: db[u]["device_token"] = None
        if "last_login" not in db[u]: db[u]["last_login"] = None
        if "vip_offices_whitelist" not in db[u]: db[u]["vip_offices_whitelist"] = []
        # إزالة vip_enabled القديم تماماً
        db[u].pop("vip_enabled", None)
    save_json(DB_PATH, db)
    config = load_json(CONFIG_PATH, {})
    if "firebase_token" not in config:
        config["firebase_token"] = "eyJraWQiOiJrMnhhbUEiLCJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJzdWIiOiIxOjY5NDAyODM2NTk0NzphbmRyb2lkOjllMGRlYTdmMWNlYzZkMjFiMzcyZGUiLCJhdWQiOlsicHJvamVjdHMvNjk0MDI4MzY1OTQ3IiwicHJvamVjdHMvYXluaXEtYzExZmMiXSwicHJvdmlkZXIiOiJwbGF5X2ludGVncml0eSIsImlzcyI6Imh0dHBzOi8vZmlyZWJhc2VhcHBjaGVjay5nb29nbGVhcGlzLmNvbS82OTQwMjgzNjU5NDciLCJleHAiOjE3ODQ3OTQ5MjUsImlhdCI6MTc4NDc5MTMyNSwianRpIjoiTnhGS1Itb3B6dDVWZXZaOGVJaGZHRDdCNVFSOFJObGVyaHQxNUhCek1sYyJ9.4PsSHun88RpL66T7dbc9fy7_EIMAcYPjFiEhwDWohPMk1tK02L7BCYNoF6YlvUD9ZwzoaVWsNY4YARLUSKcjT6ah8eeESW9nxv87DBODHaxUaaqtZCz_X_QvDVSHJyws9Qkrcp91sgEmsuWPRUq_Yo5gPGrVV4H2PNsve2aU5eB6CoraZXG1PVpEvT4g56LwKpwv60_thdaJFeqJABf7jiDYb3iMq46bbrS46ZA7IBja8UerjSuWGd9ApKawxcYG8FrRiUH89JqY-gyG9T-KFAfK_GQhFDo-EXhT7MuPksV2fmA0ikw7qBg-T7VPy6EnZHYA1XZF74Mur-AKJ6YGPvgo3TvFV5Ck-BX1wy8jccjlJoq6YrVrbLVxXGZ6VI4xBT2XWr8lVyvDHHSd35gpfwaCG3m1yMeMbxrftwiW3C99y4hOvgkIi1dMeNsgq-DwFuBr6vyP-Xav0lsPGItVAPty9bE00fwk89nstr1aop5EBxXwMc5f1cLpMH5a2qkr"
        save_json(CONFIG_PATH, config)
    if not os.path.exists(IMAGE_DATA_PATH): save_json(IMAGE_DATA_PATH, [])
    for p in [PROXIES_DB_PATH, LOGS_PATH, BOOKING_RECORDS_PATH, PERSISTENT_SESSIONS_PATH, MESSAGES_PATH, ANNOUNCEMENTS_PATH, PRIVATE_MESSAGES_PATH, VIP_OFFICES_PATH]:
        if not os.path.exists(p):
            if 'MESSAGES' in p: save_json(p, [])
            elif 'ANNOUNCEMENTS' in p: save_json(p, {"active": None})
            elif 'PRIVATE_MESSAGES' in p: save_json(p, [])
            elif 'VIP_OFFICES' in p: save_json(p, [])
            else: save_json(p, {} if 'DB' in p or 'SESSIONS' in p else [])

def get_proxy_status(username):
    proxies_db = load_json(PROXIES_DB_PATH, {})
    user_proxy = proxies_db.get(username, {})
    return user_proxy.get("enabled") and bool(user_proxy.get("proxy_url"))

def get_private_message_for_user(username):
    pms = load_json(PRIVATE_MESSAGES_PATH, [])
    for msg in reversed(pms):
        if msg.get("to_user") == username and not msg.get("dismissed"):
            return msg
    return None

def dismiss_private_message(msg_id):
    pms = load_json(PRIVATE_MESSAGES_PATH, [])
    for msg in pms:
        if msg.get("id") == msg_id:
            msg["dismissed"] = True
            save_json(PRIVATE_MESSAGES_PATH, pms)
            return True
    return False

init_system()
app.jinja_env.globals['get_proxy_status'] = get_proxy_status

@app.before_request
def check_single_device():
    if request.endpoint in ('login', 'static'):
        return
    if 'username' not in session:
        persistent_id = request.cookies.get('persistent_session')
        if persistent_id:
            p_sessions = load_persistent_sessions()
            if persistent_id in p_sessions:
                u = p_sessions[persistent_id].get("username")
                db = load_json(DB_PATH, {})
                if u in db and not db[u].get("banned"):
                    session['username'] = u
                    session['role'] = db[u].get('role', 'user')
                    session.permanent = True
                    update_persistent_session_activity(persistent_id)
                else:
                    remove_persistent_session(persistent_id)
    if 'username' not in session:
        return redirect(url_for('login'))
    db = load_json(DB_PATH, {})
    u = session.get('username')
    if u in db and db[u].get("banned"):
        session.clear()
        flash("❌ حسابك محظور!", "error")
        return redirect(url_for('login'))
    if u in db and db[u].get("role") != "admin":
        saved_token = db[u].get("device_token")
        cookie_token = request.cookies.get('device_token')
        if saved_token and cookie_token != saved_token:
            session.clear()
            flash("🚫 تم اكتشاف جهاز مختلف! يسمح بالدخول من جهاز واحد فقط. راجع الأدمن لإعادة تعيين الجهاز.", "error")
            return redirect(url_for('login'))
    if not hasattr(app, '_last_cleanup') or (datetime.now() - app._last_cleanup).total_seconds() > 3600:
        cleanup_old_sessions()
        app._last_cleanup = datetime.now()

@app.after_request
def set_device_token_cookie(response):
    return response

# ========== القالب العام ==========
BASE_LAYOUT = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>AYNIQ PRO v6 - البطاقة الوطنية الموحدة</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.rtl.min.css">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.2/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700&display=swap');
        :root { --primary-gradient: linear-gradient(135deg, #1FAE8A 0%, #21786B 100%); --sidebar-width: 280px; }
        * { font-family: 'Cairo', sans-serif; }
        body { background: #ffffff; color: #333333; min-height: 100vh; position: relative; }
        .designer-info { position: fixed; top: 15px; left: 25px; text-align: left; z-index: 2000; background: rgba(255,255,255,0.95); padding: 8px 18px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); direction: ltr; }
        .designer-info strong { color: #1FAE8A; font-size: 15px; }
        .designer-info span { color: #555; font-size: 13px; display: inline-block; font-weight: bold; }
        .sidebar { position: fixed; top: 0; right: 0; width: var(--sidebar-width); height: 100vh; background: #ffffff; border-left: 1px solid #eeeeee; padding: 15px; z-index: 1000; transition: transform 0.3s ease; overflow-y: auto; }
        .main-content { margin-right: var(--sidebar-width); min-height: 100vh; background: #f8f9fa; padding: 20px; transition: margin 0.3s ease; }
        .sidebar-header { text-align: center; padding: 15px 0; border-bottom: 2px solid #eeeeee; margin-bottom: 15px; }
        .sidebar-header h4 { color: #1FAE8A; font-weight: 700; margin: 0; font-size: 17px; }
        .sidebar-header small { color: #777; font-size: 12px; }
        .nav-item-custom { display: flex; align-items: center; padding: 10px 12px; margin: 4px 0; border-radius: 10px; color: #555; text-decoration: none; transition: all 0.3s ease; font-weight: 600; font-size: 13px; }
        .nav-item-custom:hover, .nav-item-custom.active { background: #e6f6f3; color: #1FAE8A; transform: translateX(-3px); }
        .nav-item-custom i { margin-left: 8px; width: 22px; text-align: center; }
        .nav-item-custom.highlight { background: #1FAE8A; color: #fff !important; margin: 8px 0; box-shadow: 0 4px 12px rgba(31,174,138,0.3); }
        .nav-item-custom.highlight:hover { background: #21786B; color: #fff !important; }
        .card-dashboard { border: 1px solid #eeeeee; border-radius: 20px; background: #ffffff; box-shadow: 0 4px 15px rgba(0,0,0,0.05); }
        .stat-card { background: var(--primary-gradient); color: #fff; border-radius: 20px; padding: 20px; position: relative; overflow: hidden; }
        .stat-card i { position: absolute; left: 20px; bottom: -20px; font-size: 80px; opacity: 0.2; }
        .btn-gradient { background: var(--primary-gradient); border: none; color: #fff; padding: 10px 25px; border-radius: 12px; font-weight: 600; transition: all 0.3s ease; cursor: pointer; }
        .btn-gradient:hover { transform: scale(1.03); color: #fff; }
        .form-control, .form-select { border: 1px solid #ddd; border-radius: 8px; background-color: #fbfbfb; color: #333; }
        .btn-action { display: inline-flex; align-items: center; gap: 5px; padding: 8px 14px; border-radius: 10px; font-size: 13px; font-weight: 600; text-decoration: none; transition: all 0.3s ease; border: none; cursor: pointer; white-space: nowrap; }
        .btn-action-delete { background: #fef2f2; color: #ef4444; border: 1px solid #fecaca; }
        .btn-action-delete:hover { background: #ef4444; color: #fff; }
        .mobile-menu-btn { display: none; position: fixed; top: 15px; right: 15px; z-index: 2001; background: #fff; border: 1px solid #ddd; border-radius: 10px; padding: 10px 14px; font-size: 20px; cursor: pointer; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        .sidebar-overlay { display: none; position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.4); z-index: 999; }
        .sidebar-overlay.show { display: block; }
        
        .announcement-fixed {
            position: fixed; bottom: 30px; left: 50%; transform: translateX(-50%); z-index: 9999;
            background: linear-gradient(135deg, #ffc107, #ff9800); color: #000; border-radius: 50px;
            padding: 14px 30px; box-shadow: 0 8px 30px rgba(255,152,0,0.5); display: flex; align-items: center;
            gap: 15px; font-weight: 700; font-size: 15px; max-width: 90vw; white-space: nowrap; overflow: hidden;
            text-overflow: ellipsis; animation: bounce 2s infinite;
        }
        .announcement-fixed .msg { flex: 1; overflow: hidden; text-overflow: ellipsis; }
        .announcement-fixed .dismiss { cursor: pointer; background: rgba(0,0,0,0.2); border-radius: 50%; width: 28px; height: 28px; display: flex; align-items: center; justify-content: center; font-size: 16px; color: #000; flex-shrink: 0; }
        .announcement-fixed .dismiss:hover { background: rgba(0,0,0,0.4); color: #fff; }
        @keyframes bounce { 0%, 100% { transform: translateX(-50%) translateY(0); } 50% { transform: translateX(-50%) translateY(-10px); } }
        @media (max-width: 768px) {
            .mobile-menu-btn { display: block !important; }
            .sidebar { transform: translateX(100%); z-index: 1000; }
            .sidebar.show { transform: translateX(0); box-shadow: -5px 0 25px rgba(0,0,0,0.2); }
            .main-content { margin-right: 0 !important; padding-top: 60px !important; }
            .designer-info { top: 10px; left: 10px; padding: 5px 12px; font-size: 11px; }
            .designer-info strong { font-size: 13px; }
            .designer-info span { font-size: 11px; }
            .announcement-fixed { bottom: 15px; padding: 10px 20px; font-size: 13px; border-radius: 30px; }
        }
    </style>
</head>
<body>
    <div class="designer-info"><strong>المطور للتواصل تلي @VIP_12ii</strong></div>
    <button class="mobile-menu-btn" onclick="toggleSidebar()"><i class="fa-solid fa-bars"></i></button>
    <div class="sidebar-overlay" id="sidebarOverlay" onclick="toggleSidebar()"></div>
    <div class="sidebar" id="sidebar">
        <div class="sidebar-header"><h4><i class="fa-solid fa-passport"></i> الموحدة PRO</h4><small>نظام حجز البطاقة الوطنية</small></div>
        {% if session.get('username') %}
        <div class="mb-4 px-3 py-2" style="background: #f8f9fa; border: 1px solid #eee; border-radius: 12px;">
            <small style="color:#333; font-weight: bold;"><i class="fa-solid fa-user-circle"></i> {{ session['username'] }}</small>
            {% set proxy_status = get_proxy_status(session['username']) %}
            <br><small class="{{ 'text-success' if proxy_status else 'text-warning' }}" style="font-weight: 600;"><i class="fa-solid fa-shield-halved"></i> {{ '\U0001F7E2 بروكسي مفعل' if proxy_status else '\U0001F7E1 بدون بروكسي' }}</small>
        </div>
        {% endif %}
        <a href="{{ url_for('dashboard') }}" class="nav-item-custom {{ 'active' if request.endpoint == 'dashboard' }}"><i class="fa-solid fa-table-cells"></i> لوحة التحكم</a>
        <a href="{{ url_for('booking_new') }}" class="nav-item-custom highlight {{ 'active' if request.endpoint == 'booking_new' }}"><i class="fa-solid fa-calendar-plus"></i> \U0001F7E2 واجهة الحجز</a>
        <a href="{{ url_for('query_page') }}" class="nav-item-custom {{ 'active' if request.endpoint == 'query_page' }}"><i class="fa-solid fa-search"></i> \U0001F50D الاستعلام</a>
        <a href="{{ url_for('manage_data') }}" class="nav-item-custom {{ 'active' if request.endpoint == 'manage_data' }}"><i class="fa-solid fa-user-pen"></i> إدارة بيانات المواطن</a>
        <a href="{{ url_for('image_data_entry') }}" class="nav-item-custom highlight {{ 'active' if request.endpoint == 'image_data_entry' }}"><i class="fa-solid fa-id-card"></i> 📷 إدخال بيانات من صورة الموحدة / إدخال جماعي</a>
        {% if session.get('role') == 'admin' %}
        <a href="{{ url_for('admin_panel') }}" class="nav-item-custom {{ 'active' if request.endpoint == 'admin_panel' }}"><i class="fa-solid fa-sliders"></i> لوحة الإدارة</a>
        <a href="{{ url_for('admin_messages') }}" class="nav-item-custom {{ 'active' if request.endpoint == 'admin_messages' }}"><i class="fa-solid fa-envelope"></i> رسائل المستخدمين</a>
        <a href="{{ url_for('admin_announcement') }}" class="nav-item-custom {{ 'active' if request.endpoint == 'admin_announcement' }}"><i class="fa-solid fa-bullhorn"></i> الإشعارات العامة</a>
        {% endif %}
        <a href="{{ url_for('support_page') }}" class="nav-item-custom {{ 'active' if request.endpoint == 'support_page' }}"><i class="fa-solid fa-headset"></i> تواصل مع المطور</a>
        <a href="{{ url_for('upload_sessions') }}" class="nav-item-custom {{ 'active' if request.endpoint == 'upload_sessions' }}"><i class="fa-solid fa-upload"></i> \U0001F4C2 رفع جلسات</a>
        <a href="{{ url_for('proxy_settings') }}" class="nav-item-custom {{ 'active' if request.endpoint == 'proxy_settings' }}"><i class="fa-solid fa-shield-halved"></i> إعدادات البروكسي</a>
        <a href="{{ url_for('download_sessions') }}" class="nav-item-custom"><i class="fa-solid fa-download"></i> \U0001F4BE تحميل الجلسات</a>
    </div>
    <div class="main-content">
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category=='error' else 'success' }} alert-dismissible fade show" role="alert" style="border-radius: 10px;">{{ message }}<button type="button" class="btn-close" data-bs-dismiss="alert"></button></div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        {{ content | safe }}
    </div>
    
    {% if private_message %}
    <div class="announcement-fixed" id="privateMsgBar"><span class="msg"><i class="fa-solid fa-envelope"></i> رسالة خاصة: {{ private_message.message }}</span><span class="dismiss" onclick="dismissPrivateMsg('{{ private_message.id }}')">\u2715</span></div>
    {% elif announcement and announcement.strip() %}
    <div class="announcement-fixed" id="announcementBar"><span class="msg"><i class="fa-solid fa-bullhorn"></i> {{ announcement }}</span><span class="dismiss" onclick="dismissAnnouncement()">\u2715</span></div>
    {% endif %}
    
    <script>
        function toggleSidebar(){document.getElementById('sidebar').classList.toggle('show');document.getElementById('sidebarOverlay').classList.toggle('show');}
        function dismissAnnouncement() { document.getElementById('announcementBar').style.display = 'none'; }
        function dismissPrivateMsg(msgId) { fetch('/dismiss-private-message/' + msgId, {method:'POST'}).then(function(){ document.getElementById('privateMsgBar').style.display = 'none'; }); }
    </script>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
    {{ scripts | safe }}
</body>
</html>
"""

def render_page(template_str, context=None, scripts_str=""):
    if context is None: context = {}
    ann_data = load_json(ANNOUNCEMENTS_PATH, {"active": None})
    if isinstance(ann_data, list): ann_data = {"active": None}
    announcement_text = ann_data.get("active") if isinstance(ann_data, dict) else None
    context['announcement'] = announcement_text
    private_msg = None
    if 'username' in session: private_msg = get_private_message_for_user(session['username'])
    context['private_message'] = private_msg
    rendered_content = render_template_string(template_str, **context)
    rendered_scripts = render_template_string(scripts_str, **context) if scripts_str else ""
    return render_template_string(BASE_LAYOUT, content=rendered_content, scripts=rendered_scripts, 
                                  announcement=announcement_text, private_message=private_msg)

# ========== صفحات التطبيق ==========

def normalize_person_date(value):
    value = (value or "").strip()
    m = re.fullmatch(r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', value)
    if not m:
        return "2005-05-05"
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"


def parse_family_text(raw):
    if not isinstance(raw, str):
        return []

    clean = raw
    for ch in ("\u200b", "\u200c", "\u200d", "\ufeff", "\u2060"):
        clean = clean.replace(ch, "")
    clean = clean.replace("\r\n", "\n").replace("\r", "\n").strip()
    clean = re.sub(r'^[ \t]+', '', clean, flags=re.MULTILINE)

    blocks = [
        b.strip() for b in
        re.split(r'(?=^الاسم\s*[:：]?\s+)', clean, flags=re.MULTILINE)
        if b.strip()
    ]

    people = []
    for block in blocks:
        name = mother = national_id = dob = ""
        for line in [x.strip() for x in block.split("\n") if x.strip()]:
            m = re.match(r'^الاسم\s*[:：]?\s*(.+)$', line)
            if m:
                name = m.group(1).strip(); continue
            m = re.match(r'^(?:الام|الأم)\s*[:：]?\s*(.+)$', line)
            if m:
                mother = m.group(1).strip(); continue
            m = re.match(r'^(?:الرقم الوطني|الوطني)\s*[:：]?\s*([0-9٠-٩۰-۹]+)$', line)
            if m:
                national_id = m.group(1).strip(); continue
            m = re.match(r'^(?:تاريخ الميلاد|الميلاد)\s*[:：]?\s*(.+)$', line)
            if m:
                dob = m.group(1).strip(); continue
            if re.fullmatch(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}', line):
                dob = line

        parts = name.split()
        people.append({
            "name": parts[0] if parts else "",
            "name_2": parts[1] if len(parts) > 1 else "",
            "name_3": parts[2] if len(parts) > 2 else "",
            "surname": " ".join(parts[3:]) if len(parts) > 3 else "-",
            "mother_name": mother,
            "national_id": national_id,
            "dob": normalize_person_date(dob),
            "gender": 0
        })
    return people


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        db = load_json(DB_PATH, {})
        if username in db and db[username]["password"] == password:
            if db[username].get("banned"):
                flash("\u274C حسابك محظور!", "error")
                return redirect(url_for('login'))
            if db[username].get("role") != "admin":
                saved_token = db[username].get("device_token")
                if saved_token:
                    cookie_token = request.cookies.get('device_token')
                    if cookie_token != saved_token:
                        flash("\U0001F6AB تم اكتشاف جهاز مختلف! يسمح بالدخول من جهاز واحد فقط. راجع الأدمن لإعادة تعيين الجهاز.", "error")
                        return redirect(url_for('login'))
            session['username'] = username
            session['role'] = db[username]['role']
            session.permanent = True
            if not db[username].get("device_token"):
                new_token = secrets.token_hex(32)
                db[username]["device_token"] = new_token
            else: new_token = None
            db[username]["last_login"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            save_json(DB_PATH, db)
            persistent_id = secrets.token_hex(32)
            save_persistent_session(persistent_id, username, db[username]['role'])
            log_activity(username, "تسجيل دخول")
            resp = make_response(redirect(url_for('dashboard')))
            resp.set_cookie('persistent_session', persistent_id, max_age=timedelta(days=30), httponly=True, samesite='Lax')
            if new_token: resp.set_cookie('device_token', new_token, max_age=timedelta(days=365), httponly=True, samesite='Lax')
            elif db[username].get("device_token"): resp.set_cookie('device_token', db[username]["device_token"], max_age=timedelta(days=365), httponly=True, samesite='Lax')
            return resp
        else: flash("خطأ في اسم المستخدم أو كلمة المرور!", "error")
    return render_template_string("""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>تسجيل الدخول - AYNIQ PRO</title><link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap" rel="stylesheet"><link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.2/css/all.min.css"><style>*{margin:0;padding:0;box-sizing:border-box}body{font-family:'Cairo',sans-serif;background:linear-gradient(135deg,#f0fdf4 0%,#ecfeff 100%);min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px;direction:rtl}.login-container{width:100%;max-width:420px;background:#ffffff;border-radius:24px;box-shadow:0 20px 60px rgba(0,0,0,0.08);overflow:hidden}.login-header{background:linear-gradient(135deg,#1FAE8A 0%,#21786B 100%);padding:40px 30px 30px;text-align:center;color:#ffffff;position:relative}.login-body{padding:50px 30px 30px}.input-group{margin-bottom:22px}.input-group label{display:block;font-weight:600;color:#374151;margin-bottom:8px;font-size:14px}.input-wrapper{position:relative;display:flex;align-items:center}.input-wrapper i{position:absolute;right:14px;color:#9ca3af;font-size:16px;z-index:1}.input-wrapper input{width:100%;padding:14px 42px 14px 16px;border:2px solid #e5e7eb;border-radius:12px;font-family:'Cairo',sans-serif;font-size:15px;background:#f9fafb;color:#1f2937}.input-wrapper input:focus{outline:none;border-color:#1FAE8A;background:#ffffff;box-shadow:0 0 0 4px rgba(31,174,138,0.1)}.btn-login{width:100%;padding:15px;background:linear-gradient(135deg,#1FAE8A 0%,#21786B 100%);color:#ffffff;border:none;border-radius:12px;font-family:'Cairo',sans-serif;font-size:16px;font-weight:700;cursor:pointer}.session-info{text-align:center;margin-top:20px;padding:12px;background:#f0fdf4;border-radius:10px;border:1px solid #bbf7d0}.session-info span{color:#065f46;font-size:13px;font-weight:600}.alert{padding:12px 16px;border-radius:10px;margin-bottom:20px;font-size:14px;font-weight:600}.alert-error{background:#fef2f2;color:#dc2626;border:1px solid #fecaca}</style></head><body><div class="login-container"><div class="login-header"><h2>AYNIQ PRO v6</h2><p>نظام حجز البطاقة الوطنية الموحدة</p></div><div class="login-body">{% with messages=get_flashed_messages(with_categories=true) %}{% if messages %}{% for category,message in messages %}<div class="alert alert-{{ 'error' if category=='error' else 'success' }}">{{ message }}</div>{% endfor %}{% endif %}{% endwith %}<form method="POST" autocomplete="off"><div class="input-group"><label>اسم المستخدم</label><div class="input-wrapper"><input type="text" name="username" placeholder="أدخل اسم المستخدم" required><i class="fa-solid fa-user"></i></div></div><div class="input-group"><label>كلمة المرور</label><div class="input-wrapper"><input type="password" name="password" placeholder="أدخل كلمة المرور" required><i class="fa-solid fa-lock"></i></div></div><button type="submit" class="btn-login"><i class="fa-solid fa-arrow-right-to-bracket" style="margin-left:8px;"></i>دخول النظام</button></form><div class="session-info"><i class="fa-solid fa-clock"></i><span>الجلسة تدوم 30 يوماً</span></div></div></div></body></html>""")

@app.route('/logout')
def logout():
    if 'username' in session: log_activity(session['username'], "تسجيل خروج")
    persistent_id = request.cookies.get('persistent_session')
    if persistent_id: remove_persistent_session(persistent_id)
    session.clear()
    resp = make_response(redirect(url_for('login')))
    resp.delete_cookie('persistent_session')
    return resp

@app.route('/dismiss-private-message/<msg_id>', methods=['POST'])
def dismiss_private_msg(msg_id):
    if 'username' not in session: return jsonify({"success": False}), 403
    dismiss_private_message(msg_id)
    return jsonify({"success": True})

@app.route('/download-sessions')
def download_sessions():
    if 'username' not in session: return redirect(url_for('login'))
    user_file = get_user_session_path()
    if not os.path.exists(user_file): save_json(user_file, {})
    return send_file(user_file, as_attachment=True)

@app.route('/')
def dashboard():
    if 'username' not in session: return redirect(url_for('login'))
    sessions = load_json(get_user_session_path(), {})
    session_count = len(sessions)
    records = load_json(BOOKING_RECORDS_PATH, [])
    user_bookings = [r for r in records if r.get('username') == session['username']]
    booking_count = len(user_bookings)
    template = """
    <div class="row mb-4">
        <div class="col-md-4 mb-3"><div class="stat-card"><i class="fa-solid fa-mobile-screen"></i><h4>{{ session_count }}</h4><p>الجلسات النشطة</p></div></div>
        <div class="col-md-4 mb-3"><div class="stat-card" style="background:linear-gradient(135deg,#10b981 0%,#059669 100%);"><i class="fa-solid fa-calendar-check"></i><h4>{{ booking_count }}</h4><p>حجوزات ناجحة</p></div></div>
        <div class="col-md-4 mb-3"><div class="stat-card" style="background:linear-gradient(135deg,#3b82f6 0%,#2563eb 100%);"><i class="fa-solid fa-shield-halved"></i><p>نظام الموحدة الذكي v6</p><small>API متزامن ومحمي</small></div></div>
    </div>
    <div class="alert alert-info border-start border-4 border-info" style="background-color:#f0f9ff;color:#0369a1;"><strong>\u26A0\uFE0F تعليمات:</strong> استخدم <strong>واجهة الحجز</strong> من القائمة الجانبية للحجز. استخدم <strong>إدارة بيانات المواطن</strong> لتجهيز الجلسة أولاً.</div>
    <div class="row">
        <div class="col-md-4 mb-4">
            <div class="card-dashboard p-4"><h4 class="mb-3" style="color:#1FAE8A;"><i class="fa-solid fa-phone-plus"></i> إضافة حساب جديد</h4><form action="{{ url_for('send_otp') }}" method="POST"><div class="mb-3"><label class="form-label" style="font-weight:600;">رقم الموبايل</label><input type="text" name="phone" class="form-control" placeholder="07xxxxxxxx" required></div><button type="submit" class="btn btn-gradient w-100">إرسال رمز OTP</button></form></div>
        </div>
        <div class="col-md-8">
            <div class="card-dashboard p-4"><h4 class="mb-3" style="color:#333;"><i class="fa-solid fa-users text-primary" style="color:#3b82f6!important;"></i> الحسابات المسجلة</h4>
                <div class="table-responsive"><table class="table table-hover align-middle"><thead class="table-light"><tr><th>رقم الهاتف</th><th>اسم المواطن</th><th style="width:100px;">الإجراءات</th></tr></thead>
                <tbody>{% for phone,u in target_sessions.items() %}<tr><td><strong dir="ltr" style="color:#1FAE8A;font-size:15px;">{{ phone }}</strong></td><td style="font-weight:600;">{{ u.payload.citizen_name if (u.payload and u.payload.citizen_name) else '\u26A0\uFE0F لا توجد بيانات' }}</td><td style="white-space: nowrap;"><a href="{{ url_for('delete_account',phone=phone) }}" class="btn-action btn-action-delete" onclick="return confirm('هل أنت متأكد؟')"><i class="fa-solid fa-trash-can"></i></a></td></tr>{% else %}<tr><td colspan="3" class="text-center text-muted py-4">لا توجد حسابات مضافة بعد.</td></tr>{% endfor %}</tbody></table></div>
            </div>
        </div>
    </div>
    """
    return render_page(template, {'target_sessions': sessions, 'session_count': session_count, 'booking_count': booking_count})

@app.route('/booking-new')
def booking_new():
    if 'username' not in session: return redirect(url_for('login'))
    sessions = load_json(get_user_session_path(), {})
    sessions_json = json.dumps(sessions, ensure_ascii=False)
    db = load_json(DB_PATH, {})
    user_whitelist = db.get(session['username'], {}).get('vip_offices_whitelist', [])
    vip_offices_list = load_json(VIP_OFFICES_PATH, [])
    offices_with_vip = {}
    for key, val in OFFICES.items():
        offices_with_vip[key] = {**val, "vip": key in vip_offices_list}
    template = """
    <!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>واجهة الحجز - الموحدة PRO</title>
    <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.2/css/all.min.css">
    <style>
        * { margin:0; padding:0; box-sizing:border-box; }
        body { font-family:'Cairo',sans-serif; background:#f8fafc; min-height:100vh; direction:rtl; padding:20px; }
        .booking-wrapper { max-width:850px; margin:0 auto; }
        .booking-header { background:linear-gradient(135deg,#1FAE8A 0%,#21786B 100%); border-radius:20px; padding:25px; text-align:center; color:#fff; margin-bottom:25px; }
        .step-card { background:#fff; border-radius:16px; padding:20px; margin-bottom:12px; border:1px solid #e2e8f0; box-shadow:0 4px 10px rgba(0,0,0,0.03); }
        .step-title { display:flex; align-items:center; gap:10px; margin-bottom:12px; font-size:15px; font-weight:700; color:#334155; }
        .step-number { background:#1FAE8A; color:#fff; width:28px; height:28px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:700; flex-shrink:0; }
        .form-group { margin-bottom:14px; }
        .form-group label { display:block; font-weight:600; color:#475569; margin-bottom:5px; font-size:13px; }
        .form-group select, .form-group input { width:100%; padding:11px; border:2px solid #e2e8f0; border-radius:10px; font-family:'Cairo',sans-serif; font-size:14px; background:#f8fafc; color:#1e293b; }
        .form-group select:focus, .form-group input:focus { outline:none; border-color:#1FAE8A; box-shadow:0 0 0 4px rgba(31,174,138,0.1); background:#fff; }
        .form-group select:disabled { background:#f1f5f9; color:#94a3b8; }
        .btn-book { width:100%; padding:15px; background:linear-gradient(135deg,#1FAE8A 0%,#21786B 100%); color:#fff; border:none; border-radius:12px; font-size:16px; font-weight:700; cursor:pointer; margin-top:10px; }
        .btn-book:hover:not(:disabled) { transform:translateY(-2px); box-shadow:0 10px 25px rgba(31,174,138,0.3); }
        .btn-book:disabled { background:#cbd5e1; cursor:not-allowed; }
        .btn-back { display:inline-flex; align-items:center; gap:6px; background:#f1f5f9; color:#475569; padding:8px 18px; border-radius:10px; text-decoration:none; font-weight:600; font-size:13px; margin-bottom:20px; border:1px solid #cbd5e1; }
        .result-box { padding:14px; border-radius:12px; font-size:14px; font-weight:600; text-align:center; margin-top:15px; display:none; }
        .result-success { background:#ecfdf5; color:#065f46; border:1px solid #a7f3d0; }
        .result-error { background:#fef2f2; color:#991b1b; border:1px solid #fecaca; }
        .result-info { background:#eff6ff; color:#1e40af; border:1px solid #bfdbfe; }
        .continuous-toggle-btn { background:linear-gradient(135deg,#f97316 0%,#ea580c 100%); color:#fff; border:none; padding:14px 20px; border-radius:12px; font-weight:700; font-size:15px; cursor:pointer; width:100%; margin:15px 0 10px; display:flex; align-items:center; justify-content:center; gap:8px; transition:0.2s; }
        .continuous-toggle-btn:hover { transform:translateY(-1px); box-shadow:0 8px 20px rgba(249,115,22,0.3); }
        .continuous-toggle-btn i { font-size:18px; }
        .continuous-panel { background:#fff; border-radius:16px; padding:20px; margin-bottom:15px; border:1px solid #e2e8f0; display:none; }
        .continuous-panel h5 { margin-bottom:15px; color:#334155; }
        .time-select { height:180px; border:1px solid #ddd; border-radius:8px; padding:8px; }
        .btn-start-continuous { background:#10b981; color:#fff; border:none; padding:14px; border-radius:12px; font-weight:700; font-size:15px; cursor:pointer; width:100%; margin-top:15px; }
        .btn-start-continuous:hover { background:#059669; }
        .btn-stop-continuous { background:#ef4444; color:#fff; border:none; padding:14px; border-radius:12px; font-weight:700; font-size:15px; cursor:pointer; width:100%; margin-top:10px; display:none; }
        .btn-stop-continuous:hover { background:#dc2626; }
        @media(max-width:768px){ body{padding:10px;} .step-card{padding:15px;} }
    </style>
    </head>
    <body>
    <div class="booking-wrapper">
        <a href="/" class="btn-back"><i class="fa-solid fa-arrow-right"></i> العودة للوحة التحكم</a>
        <div class="booking-header"><h2><i class="fa-solid fa-calendar-check" style="margin-left:8px;"></i>واجهة الحجز</h2><p>اختر الجلسة ← المحافظة ← الدائرة ← التاريخ ← الوقت</p></div>
        <div class="step-card"><div class="step-title"><span class="step-number">1</span>اختر رقم الجلسة</div><div class="form-group"><select id="phone_select" onchange="onPhoneSelect()"><option value="">-- اختر رقم الجلسة --</option>{% for phone,data in sessions.items() %}<option value="{{ phone }}">{{ phone }} {{ ('- '+data.payload.citizen_name) if (data.payload and data.payload.citizen_name) else '' }}</option>{% endfor %}</select></div></div>
        <div class="step-card" id="step2" style="opacity:0.5;"><div class="step-title"><span class="step-number">2</span>اختر المحافظة</div><div class="form-group"><select id="province_select" disabled onchange="filterOffices()"><option value="">-- اختر المحافظة --</option>{% for pid,pname in PROVINCES_MAP.items() %}<option value="{{ pid }}">{{ pname }}</option>{% endfor %}</select></div></div>
        <div class="step-card" id="step3" style="opacity:0.5;"><div class="step-title"><span class="step-number">3</span>اختر الدائرة</div><div class="form-group"><select id="office_select" disabled onchange="updateContinuousSlots();fetchDays();checkVipOffice();"><option>اختر المحافظة أولاً...</option></select></div></div>
        <div class="step-card" id="step4" style="opacity:0.5;"><div class="step-title"><span class="step-number">4</span>اختر التاريخ</div><div class="form-group"><select id="day_select" disabled onchange="fetchSlots()"><option>اختر الدائرة أولاً...</option></select></div></div>
        <div class="step-card" id="step5" style="opacity:0.5;"><div class="step-title"><span class="step-number">5</span>اختر الوقت</div><div class="form-group"><select id="slot_select" disabled><option>اختر التاريخ أولاً...</option></select></div></div>
        <button id="btn_execute" class="btn-book" disabled onclick="submitBooking()"><i class="fa-solid fa-paper-plane" style="margin-left:8px;"></i>تأكيد الحجز وتنفيذه</button>
        <button id="btn_continuous_toggle" class="continuous-toggle-btn" disabled onclick="toggleContinuousPanel()"><i class="fa-solid fa-bolt"></i> إعدادات الحجز المستمر</button>
        <div id="continuousPanel" class="continuous-panel">
            <h5><i class="fa-solid fa-cog"></i> إعدادات الحجز المستمر</h5>
            <div class="row">
                <div class="col-md-6 mb-3"><label class="fw-bold mb-1">التاريخ المستهدف</label><input type="date" id="cont_target_date" class="form-control"></div>
                <div class="col-md-6 mb-3"><label class="fw-bold mb-1">الفاصل (ثواني)</label><input type="number" id="cont_interval" class="form-control" value="4" min="1"></div>
                <div class="col-md-12 mb-3"><label class="fw-bold mb-1">عدد المحاولات (0 = غير محدود)</label><input type="number" id="cont_max_attempts" class="form-control" value="0" min="0"></div>
            </div>
            <label class="fw-bold mb-1">اختر الأوقات (تلقائية حسب الدائرة)</label>
            <select id="cont_slots_manual" class="form-select time-select" multiple></select>
            <small class="text-muted d-block mb-3">اضغط Ctrl أو Shift للاختيار المتعدد</small>
            <button class="btn-start-continuous" id="btn_start_continuous" onclick="startContinuous()"><i class="fa-solid fa-play"></i> ابدأ الحجز المستمر</button>
            <button class="btn-stop-continuous" id="btn_stop_continuous" onclick="stopContinuous()"><i class="fa-solid fa-stop"></i> إيقاف</button>
        </div>
        <div id="result_box" class="result-box"></div>
    </div>
    <script>
        var currentPhone = "";
        var sessionsData = {{ sessions_json|safe }};
        var officesData = {{ offices_json|safe }};
        var userWhitelist = {{ user_whitelist|tojson }};
        var continuousSlotsMap = {
            "ninawa_aysar": ["3:00 PM","3:30 PM","4:00 PM","4:30 PM","5:00 PM","5:30 PM","6:00 PM","6:30 PM","7:00 PM","7:30 PM","8:00 PM","8:30 PM","9:00 PM"],
            "default": ["8:00 AM","8:30 AM","9:00 AM","9:30 AM","10:00 AM","10:30 AM","11:00 AM","11:30 AM","12:00 PM","12:30 PM","1:00 PM","1:30 PM"]
        };
        var pendingContinuousSlots = null;
        var continuousInterval = null;
        var continuousAttempts = 0;
        var maxAttempts = 0;
        var targetOfficeId = null;
        var targetDay = null;

        function getContinuousSlots(officeId) { return continuousSlotsMap[officeId] || continuousSlotsMap["default"]; }

        function updateContinuousSlots() {
            var officeId = document.getElementById('office_select').value;
            var slotSelect = document.getElementById('cont_slots_manual');
            if (!officeId) { slotSelect.innerHTML = ''; return; }
            var slots = getContinuousSlots(officeId);
            slotSelect.innerHTML = '';
            slots.forEach(function(slot) {
                var option = document.createElement('option');
                option.value = slot;
                option.text = slot.replace('AM', 'ص').replace('PM', 'م');
                slotSelect.appendChild(option);
            });
            if (pendingContinuousSlots && pendingContinuousSlots.length > 0) {
                for (var i = 0; i < slotSelect.options.length; i++) {
                    if (pendingContinuousSlots.indexOf(slotSelect.options[i].value) !== -1) slotSelect.options[i].selected = true;
                }
                pendingContinuousSlots = null;
            }
            if (currentPhone) saveSettings(currentPhone);
        }

        function checkVipOffice() {
            var officeId = document.getElementById('office_select').value;
            if (!officeId) return;
            var isVip = officesData[officeId] && officesData[officeId].vip;
            var allowed = userWhitelist.includes(officeId);
            if (isVip && !allowed) {
                document.getElementById('btn_execute').disabled = true;
                document.getElementById('btn_continuous_toggle').disabled = true;
                showResult('error', '\u26D4 هذه الدائرة VIP مقفولة. راسل المطور لفتحها.');
            } else {
                document.getElementById('btn_execute').disabled = false;
                document.getElementById('btn_continuous_toggle').disabled = false;
            }
        }

        function convertTo24Hour(time12h) {
            var parts = time12h.split(' ');
            var timePart = parts[0], ampm = parts[1];
            var hour = parseInt(timePart.split(':')[0]), minute = timePart.split(':')[1];
            if (ampm === 'PM' && hour < 12) hour += 12;
            if (ampm === 'AM' && hour === 12) hour = 0;
            return hour.toString().padStart(2, '0') + ':' + minute + ':00';
        }

        function saveSettings(phone) {
            if (!phone) return;
            var settings = {
                targetDate: document.getElementById('cont_target_date').value,
                interval: document.getElementById('cont_interval').value,
                maxAttempts: document.getElementById('cont_max_attempts').value,
                selectedSlots: Array.from(document.getElementById('cont_slots_manual').selectedOptions).map(o => o.value),
                officeId: document.getElementById('office_select').value
            };
            localStorage.setItem('contSettings_' + phone, JSON.stringify(settings));
        }

        function loadSettings(phone) {
            var data = localStorage.getItem('contSettings_' + phone);
            if (data) {
                var settings = JSON.parse(data);
                document.getElementById('cont_target_date').value = settings.targetDate || '';
                document.getElementById('cont_interval').value = settings.interval || 4;
                document.getElementById('cont_max_attempts').value = settings.maxAttempts || 0;
                pendingContinuousSlots = settings.selectedSlots || [];
                document.getElementById('continuousPanel').style.display = 'block';
            } else {
                document.getElementById('cont_target_date').value = '';
                document.getElementById('cont_interval').value = 4;
                document.getElementById('cont_max_attempts').value = 0;
                pendingContinuousSlots = [];
                document.getElementById('continuousPanel').style.display = 'none';
            }
        }

        document.getElementById('continuousPanel').addEventListener('change', function(e) { if (currentPhone) saveSettings(currentPhone); });
        document.getElementById('continuousPanel').addEventListener('input', function(e) { if (currentPhone) saveSettings(currentPhone); });

        function toggleContinuousPanel() {
            var panel = document.getElementById('continuousPanel');
            if (panel.style.display === 'block') { panel.style.display = 'none'; }
            else {
                panel.style.display = 'block';
                if (!document.getElementById('cont_target_date').value) document.getElementById('cont_target_date').value = document.getElementById('day_select').value || '';
                if (currentPhone) saveSettings(currentPhone);
            }
        }

        function onPhoneSelect(){
            currentPhone = document.getElementById('phone_select').value;
            if(!currentPhone){ document.getElementById('step2').style.opacity='0.5'; document.getElementById('province_select').disabled=true; resetSteps(); return; }
            document.getElementById('step2').style.opacity='1'; document.getElementById('province_select').disabled=false;
            resetSteps(); loadSettings(currentPhone);
            document.getElementById('btn_continuous_toggle').disabled = false;
        }

        function resetSteps(){
            for(var i=3;i<=5;i++) document.getElementById('step'+i).style.opacity='0.5';
            document.getElementById('office_select').disabled = true; document.getElementById('office_select').innerHTML='<option value="">اختر المحافظة أولاً...</option>';
            document.getElementById('day_select').disabled = true; document.getElementById('day_select').innerHTML='<option>اختر الدائرة أولاً...</option>';
            document.getElementById('slot_select').disabled = true; document.getElementById('slot_select').innerHTML='<option>اختر التاريخ أولاً...</option>';
            document.getElementById('btn_execute').disabled = true; document.getElementById('btn_continuous_toggle').disabled = true; hideResult();
        }

        function filterOffices(){
            var province = document.getElementById('province_select').value;
            var officeSelect = document.getElementById('office_select');
            if(!province){ officeSelect.innerHTML='<option value="">اختر المحافظة أولاً...</option>'; officeSelect.disabled=true; return; }
            officeSelect.innerHTML='<option value="">-- اختر الدائرة --</option>';
            for(var key in officesData){ if(officesData[key].province === province) officeSelect.innerHTML+='<option value="'+key+'">'+officesData[key].name+'</option>'; }
            officeSelect.disabled=false; document.getElementById('step3').style.opacity='1'; document.getElementById('step4').style.opacity='0.5';
            document.getElementById('day_select').disabled=true; document.getElementById('slot_select').disabled=true;
            document.getElementById('btn_execute').disabled=true; document.getElementById('btn_continuous_toggle').disabled = false;
            updateContinuousSlots(); checkVipOffice();
        }

        function fetchDays(){
            var officeId = document.getElementById('office_select').value; if(!officeId||!currentPhone) return;
            var daySelect = document.getElementById('day_select'); daySelect.disabled=true; daySelect.innerHTML='<option>\u23F3 جاري التحميل...</option>';
            fetch('/api-get-days/'+currentPhone+'/'+officeId).then(r=>r.json()).then(data=>{
                if(data.success && data.days.length>0){
                    daySelect.innerHTML='<option value="">-- اختر اليوم --</option>';
                    data.days.forEach(d=>{ daySelect.innerHTML+='<option value="'+d+'">\U0001F4C5 '+d+'</option>'; });
                    daySelect.disabled=false; document.getElementById('step4').style.opacity='1';
                } else { daySelect.innerHTML='<option>\u274C لا توجد أيام متاحة</option>'; }
            }).catch(err=>{ daySelect.innerHTML='<option>\u274C خطأ في الاتصال</option>'; });
        }

        function fetchSlots(){
            var officeId = document.getElementById('office_select').value; var day = document.getElementById('day_select').value; if(!day||!currentPhone) return;
            var slotSelect = document.getElementById('slot_select'); slotSelect.disabled=true; slotSelect.innerHTML='<option>\u23F3 جاري التحميل...</option>';
            fetch('/api-get-slots/'+currentPhone+'/'+officeId+'?day='+day).then(r=>r.json()).then(data=>{
                if(data.success && Object.keys(data.slots).length>0){
                    slotSelect.innerHTML='<option value="">-- حدد الساعة --</option>';
                    for(const[key,value] of Object.entries(data.slots)){ slotSelect.innerHTML+='<option value="'+key+'">\U0001F550 '+value.time+' | المقاعد: '+value.cap+'</option>'; }
                    slotSelect.disabled=false; document.getElementById('btn_execute').disabled=false; document.getElementById('btn_continuous_toggle').disabled=false; document.getElementById('step5').style.opacity='1';
                } else { slotSelect.innerHTML='<option>\u274C الأوقات ممتلئة</option>'; }
            }).catch(err=>{ slotSelect.innerHTML='<option>\u274C خطأ في الاتصال</option>'; });
        }

        function submitBooking(){
            var officeId = document.getElementById('office_select').value; var slotIdx = document.getElementById('slot_select').value; var day = document.getElementById('day_select').value;
            if(!slotIdx||!currentPhone){ showResult('error','اختر وقتاً'); return; }
            var btn = document.getElementById('btn_execute'); btn.disabled=true; btn.innerHTML='<i class="fa-solid fa-spinner fa-spin"></i> جاري...';
            fetch('/api-submit-booking',{ method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({phone:currentPhone, office_id:officeId, slot_idx:slotIdx, day:day}) })
            .then(r=>r.json()).then(data=>{ showResult(data.success?'success':'error', data.msg); btn.disabled=false; btn.innerHTML='<i class="fa-solid fa-paper-plane"></i> تأكيد الحجز'; })
            .catch(err=>{ showResult('error','خطأ في الاتصال'); btn.disabled=false; });
        }

        function showResult(type,message){ var box = document.getElementById('result_box'); box.style.display='block'; box.className='result-box result-'+type; box.innerHTML=message; if(type==='success') setTimeout(()=>{ box.style.display='none'; },15000); }
        function hideResult(){ document.getElementById('result_box').style.display='none'; }

        function startContinuous(){
            var officeId = document.getElementById('office_select').value;
            var isVip = officesData[officeId] && officesData[officeId].vip;
            var allowed = userWhitelist.includes(officeId);
            if (isVip && !allowed) { showResult('error', '\u26D4 هذه الدائرة VIP مقفولة. راسل المطور لفتحها.'); return; }
            var day = document.getElementById('cont_target_date').value;
            var intervalSec = parseInt(document.getElementById('cont_interval').value) || 4;
            maxAttempts = parseInt(document.getElementById('cont_max_attempts').value) || 0;
            var selectedOptions = Array.from(document.getElementById('cont_slots_manual').selectedOptions);
            if(!currentPhone || !officeId || !day || selectedOptions.length === 0){ showResult('error','الرجاء تعبئة جميع الخيارات واختيار وقت واحد على الأقل'); return; }
            var slots = selectedOptions.map(opt => opt.value);
            targetOfficeId = officeId; targetDay = day; continuousAttempts = 0;
            document.getElementById('btn_start_continuous').style.display = 'none'; document.getElementById('btn_stop_continuous').style.display = 'block';
            saveSettings(currentPhone); showResult('info', '\U0001F504 بدأ الحجز المستمر...');
            continuousInterval = setInterval(function(){ continuousAttempt(slots); }, intervalSec * 1000);
        }

        function continuousAttempt(slots) {
            if(maxAttempts > 0 && continuousAttempts >= maxAttempts){ stopContinuous(); showResult('error', '\u23F9\uFE0F انتهى عدد المحاولات المحدد'); return; }
            continuousAttempts++;
            var randomSlot = slots[Math.floor(Math.random() * slots.length)];
            var time24 = convertTo24Hour(randomSlot);
            var fullTime = targetDay + ' ' + time24;
            fetch('/api-submit-booking',{ method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ phone: currentPhone, office_id: targetOfficeId, day: targetDay, full_time: fullTime }) })
            .then(r=>r.json()).then(data=>{
                if(data.success){ showResult('success', '\U0001F3AF تم الحجز بنجاح! بعد ' + continuousAttempts + ' محاولة'); stopContinuous(); }
                else {
                    if (data.msg && (data.msg.includes('VIP') || data.msg.includes('\u26D4'))) { showResult('error', '\u26D4 ' + data.msg + ' - تم إيقاف المحاولات.'); stopContinuous(); return; }
                    showResult('info', '\U0001F504 محاولة ' + continuousAttempts + ': ' + data.msg);
                }
            }).catch(err=>{ showResult('error', 'خطأ في المحاولة ' + continuousAttempts); });
        }

        function stopContinuous(){ if(continuousInterval) clearInterval(continuousInterval); continuousInterval = null; document.getElementById('btn_start_continuous').style.display = 'block'; document.getElementById('btn_stop_continuous').style.display = 'none'; }
    </script>
    </body></html>
    """
    return render_template_string(template, sessions=sessions, sessions_json=sessions_json, offices_json=json.dumps(offices_with_vip, ensure_ascii=False), PROVINCES_MAP=PROVINCES_MAP, user_whitelist=user_whitelist)

@app.route('/query')
def query_page():
    if 'username' not in session: return redirect(url_for('login'))
    sessions = load_json(get_user_session_path(), {})
    template = """
<div id="query-page" style="max-width: 800px; margin: 0 auto;">
    <div class="card-dashboard p-4 mb-4">
        <h4 class="mb-3"><i class="fa-solid fa-search"></i> استعلام عن الحجوزات</h4>
        <div class="row g-3 align-items-end">
            <div class="col-md-6">
                <label class="form-label fw-bold">رقم الجلسة</label>
                <select id="query_phone" class="form-select">
                    <option value="">-- اختر --</option>
                    {% for phone, data in sessions.items() %}
                    <option value="{{ phone }}">{{ phone }} {{ ('- '+data.payload.citizen_name) if (data.payload and data.payload.citizen_name) else '' }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="col-md-3">
                <button class="btn btn-gradient w-100" onclick="loadLatestBooking()"><i class="fa-solid fa-clock-rotate-left"></i> آخر حجز</button>
            </div>
            <div class="col-md-3">
                <div class="form-check">
                    <input class="form-check-input" type="checkbox" id="show_all" onchange="loadLatestBooking()">
                    <label class="form-check-label fw-bold" for="show_all">عرض الكل</label>
                </div>
            </div>
        </div>
        <div id="status" class="text-muted mt-3">اختر رقماً ثم اضغط "آخر حجز" أو فعّل "عرض الكل"</div>
    </div>
    <div id="listView" style="display:none;"><div class="row g-3" id="bookingsContainer"></div></div>
    <div id="cards-container" style="display: flex; flex-wrap: wrap; justify-content: center; gap: 30px; padding: 20px 0;"></div>
</div>
<style>
    .designer-info, .mobile-menu-btn { display: none !important; }
    .booking-card-custom { width: 390px !important; height: 844px !important; position: relative !important; background-color: #F4F4F4 !important; border-radius: 24px !important; box-shadow: 0 10px 30px rgba(0,0,0,0.5) !important; overflow: hidden !important; margin: 0 !important; padding: 0 !important; box-sizing: border-box !important; color: #2F2F2F !important; display: block !important; border: none !important; flex: none !important; }
    .booking-card-custom * { box-sizing: border-box !important; margin: 0; padding: 0; }
    .close-btn { position: absolute !important; top: 20px !important; right: 20px !important; font-size: 22px !important; color: #555 !important; cursor: pointer !important; z-index: 10 !important; font-weight: bold !important; background: none !important; border: none !important; }
    .booking-card-custom article { width: 350px !important; background-color: #FFFFFF !important; border-radius: 14px !important; padding: 16px !important; box-shadow: 0 2px 10px rgba(0,0,0,0.05) !important; position: absolute !important; top: 70px !important; left: 20px !important; z-index: 1 !important; }
    .booking-card-custom header { display: flex !important; gap: 12px !important; align-items: center !important; direction: rtl !important; }
    .booking-card-custom .card-header { display: flex !important; align-items: center !important; justify-content: center !important; background-color: #E6F6F3 !important; width: 42px !important; height: 42px !important; border-radius: 10px !important; flex-shrink: 0 !important; }
    .booking-card-custom .header-info { display: flex !important; flex-direction: column !important; text-align: right !important; }
    .booking-card-custom h1 { font-size: 15px !important; font-weight: 700 !important; color: #1a1a1a !important; line-height: 1.2 !important; }
    .booking-card-custom header p { font-size: 12px !important; color: #8A8A8A !important; margin-top: 4px !important; font-weight: 600 !important; }
    .booking-card-custom hr { border: none !important; border-top: 1px solid #EEEEEE !important; margin: 15px 0 !important; }
    .form-row { display: flex !important; align-items: center !important; justify-content: space-between !important; width: 100% !important; margin-bottom: 15px !important; direction: rtl !important; }
    .row-right { display: flex !important; align-items: center !important; gap: 10px !important; }
    .form-row strong { font-size: 13.5px !important; font-weight: 600 !important; color: #555 !important; }
    .form-row p { font-size: 14px !important; font-weight: 700 !important; color: #222 !important; text-align: left !important; }
    .box-section { border: 1px solid #EBEBEB !important; background-color: #F8F9FA !important; border-radius: 10px !important; padding: 12px !important; margin-bottom: 12px !important; text-align: right !important; }
    .box-section strong { display: block !important; font-size: 13px !important; font-weight: 700 !important; color: #21786B !important; margin-bottom: 4px !important; }
    .box-section p { font-size: 13.5px !important; color: #333 !important; font-weight: 700 !important; }
    .icon { width: 18px !important; height: 18px !important; display: inline-flex !important; align-items: center !important; justify-content: center !important; flex-shrink: 0 !important; }
    .icon svg { width: 100% !important; height: 100% !important; display: block !important; }
    .booking-card-custom footer { margin-top: 15px !important; text-align: right !important; display: block !important; }
    .update-line { font-size: 11px !important; color: #8A8A8A !important; font-weight: 500 !important; white-space: nowrap !important; display: block !important; margin-bottom: 8px !important; }
    .qr-btn { background: none !important; border: none !important; color: #21786B !important; font-size: 14px !important; font-weight: 700 !important; display: inline-flex !important; align-items: center !important; gap: 6px !important; cursor: pointer !important; padding: 0 !important; margin: 0 !important; }
    .qr-overlay { position: absolute !important; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.4) !important; display: none; flex-direction: column !important; justify-content: flex-end !important; z-index: 99 !important; }
    .qr-sheet { background: #FFFFFF !important; border-radius: 24px 24px 0 0 !important; padding: 15px 25px 35px 25px !important; box-shadow: 0 -5px 20px rgba(0,0,0,0.15) !important; width: 100% !important; display: flex !important; flex-direction: column !important; align-items: center !important; }
    .qr-header { width: 100% !important; font-size: 14px !important; color: #777 !important; text-align: right !important; margin-bottom: 15px !important; font-weight: 700 !important; }
    .qr-content { display: flex !important; justify-content: center !important; align-items: center !important; width: 250px !important; height: 320px !important; }
    .qr-content canvas, .qr-content img { width: 100% !important; height: 100% !important; }
    .booking-list-card { background: #fff; border-radius: 12px; padding: 15px; display: flex; align-items: center; gap: 15px; cursor: pointer; transition: 0.2s; border: 1px solid #eee; }
    .booking-list-card:hover { background: #f8f9fa; transform: translateY(-2px); box-shadow: 0 4px 15px rgba(0,0,0,0.05); }
    .booking-list-card .card-icon { width: 45px; height: 45px; background: #e6f6f3; border-radius: 10px; display: flex; align-items: center; justify-content: center; }
    .booking-list-card .card-info { flex: 1; }
    .booking-list-card .card-info h6 { font-size: 14px; font-weight: 700; margin: 0; color: #333; }
    .booking-list-card .card-info p { font-size: 12px; color: #666; margin: 4px 0 0; }
</style>
"""
    scripts = """
<script src="https://cdn.jsdelivr.net/npm/qrcode_js@1.0.0/qrcode.min.js"></script>
<script>
    var allBookings = [];
    var currentPhone = "";
    function getBaghdadTime(dateStr) {
        if (!dateStr) return null;
        const days = ["الأحد","الاثنين","الثلاثاء","الأربعاء","الخميس","الجمعة","السبت"];
        let d = new Date(String(dateStr).replace(' ','T'));
        if (isNaN(d.getTime())) return null;
        d.setHours(d.getHours() - 3);
        return { day: days[d.getDay()], displayDate: `${String(d.getDate()).padStart(2,'0')}-${String(d.getMonth()+1).padStart(2,'0')}-${d.getFullYear()}`, time: `${String(d.getHours()%12||12).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`, period: d.getHours()>=12?'م':'ص' };
    }
    function renderCard(b, phone, index) {
        const b_time = getBaghdadTime(b.booking_date);
        const u_time = getBaghdadTime(b.updated_at);
        if (!b_time) return null;
        const fullName = [b.citizen_name, b.citizen_name_2, b.citizen_name_3, b.citizen_surname].filter(Boolean).join(' ').trim();
        const phoneClean = phone.replace(/\\+/g, '');
        const card = document.createElement('div');
        card.className = 'booking-card-custom';
        card.innerHTML = `
            <div class="close-btn" onclick="this.closest('.booking-card-custom').remove()">\u2715</div>
            <article>
                <header><div class="card-header"><span class="icon"><svg width="18" height="18" viewBox="0 0 16 16" fill="none"><path fill-rule="evenodd" clip-rule="evenodd" d="M1.22834 6.23828L0.0389788 12.7724C-0.0330805 13.1718 0.0708366 13.5838 0.322665 13.8959C0.575251 14.2087 0.949201 14.3897 1.34439 14.3889H3.22248C3.01768 14.1346 2.86825 13.8288 2.79544 13.4894L1.22834 6.23828Z" fill="#21786B"/><path fill-rule="evenodd" clip-rule="evenodd" d="M9.35679 2.32757L9.82935 4.47309C9.89837 4.78829 10.2033 4.98568 10.5097 4.91468C10.8154 4.84368 11.0081 4.53005 10.9391 4.21485L10.4673 2.06932C10.3975 1.75413 10.0926 1.55674 9.78687 1.62774C9.48043 1.69873 9.28776 2.01237 9.35679 2.32757ZM4.42612 2.32757L4.89868 4.47309C4.96771 4.78829 5.27263 4.98568 5.57907 4.91468C5.88476 4.84368 6.07742 4.53005 6.00839 4.21485L5.5366 2.06932C5.46681 1.75413 5.16189 1.55674 4.8562 1.62774C4.54976 1.69873 4.3571 2.01237 4.42612 2.32757ZM14.793 7.36669H2.24933L3.53578 13.3195C3.6708 13.9445 4.20934 14.3892 4.83133 14.3884H14.6549C15.0577 14.3884 15.4385 14.2012 15.6903 13.8782C15.9429 13.5544 16.0384 13.1315 15.9512 12.7274L14.793 7.36669ZM5.08847 2.68555H2.89332C2.49054 2.68633 2.10977 2.87357 1.85794 3.19657C1.60535 3.52035 1.50978 3.94321 1.59701 4.34735L1.99675 6.1964H14.5404L14.0124 3.75519C13.8774 3.13026 13.3389 2.68555 12.7169 2.68555H11.3804L11.6785 4.0423C11.84 4.77724 11.391 5.50906 10.6765 5.67524L10.0188 2.68555H6.45001L6.74811 4.0423C6.90967 4.77724 6.46063 5.50906 5.7461 5.67524L5.08847 2.68555Z" fill="#21786B"/></svg></span></div><div class="header-info"><h1>حجز الجواز العراقي الالكتروني</h1><p>${b_time.day} ${b_time.displayDate} | ${b_time.time} ${b_time.period}</p></div></header>
                <hr>
                <div class="form-row"><div class="row-right"><span class="icon"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M15.9755 8.00047C15.9755 3.6062 12.3947 0.0253906 8.00047 0.0253906C3.6062 0.0253906 0.0253906 3.6062 0.0253906 8.00047C0.0253906 10.3132 1.02228 12.3947 2.60134 13.8542C2.60134 13.8622 2.60134 13.8622 2.59337 13.8701C2.67312 13.9499 2.76882 14.0137 2.84857 14.0855C2.89642 14.1253 2.93629 14.1652 2.98414 14.1971C3.1277 14.3167 3.2872 14.4284 3.43872 14.54C3.49455 14.5799 3.5424 14.6118 3.59823 14.6517C3.74975 14.7554 3.90925 14.8511 4.07673 14.9388C4.13256 14.9707 4.19636 15.0106 4.25218 15.0425C4.41168 15.1302 4.57916 15.2099 4.75461 15.2817C4.81841 15.3136 4.88221 15.3455 4.94601 15.3694C5.12147 15.4412 5.29692 15.505 5.47237 15.5608C5.53617 15.5848 5.59997 15.6087 5.66377 15.6246C5.85517 15.6805 6.04657 15.7283 6.23798 15.7762C6.2938 15.7921 6.34963 15.8081 6.41343 15.816C6.63673 15.8639 6.86003 15.8958 7.09131 15.9197C7.12321 15.9197 7.15511 15.9277 7.18701 15.9357C7.45816 15.9596 7.72932 15.9755 8.00047 15.9755C8.27162 15.9755 8.54277 15.9596 8.80595 15.9357C8.83785 15.9357 8.86975 15.9277 8.90165 15.9197C9.13293 15.8958 9.35623 15.8639 9.57953 15.816C9.63536 15.8081 9.69118 15.7841 9.75499 15.7762C9.94639 15.7283 10.1458 15.6884 10.3292 15.6246C10.393 15.6007 10.4568 15.5768 10.5206 15.5608C10.696 15.497 10.8795 15.4412 11.0469 15.3694C11.1107 15.3455 11.1745 15.3136 11.2383 15.2817C11.4058 15.2099 11.5733 15.1302 11.7408 15.0425C11.8046 15.0106 11.8604 14.9707 11.9162 14.9388C12.0757 14.8431 12.2352 14.7554 12.3947 14.6517C12.4506 14.6198 12.4984 14.5799 12.5542 14.54C12.7137 14.4284 12.8653 14.3167 13.0088 14.1971C13.0567 14.1572 13.0965 14.1174 13.1444 14.0855C13.2321 14.0137 13.3198 13.9419 13.3996 13.8701C13.3996 13.8622 13.3996 13.8622 13.3916 13.8542C14.9787 12.3947 15.9755 10.3132 15.9755 8.00047ZM11.9402 11.9641C9.77891 10.5126 6.23798 10.5126 4.06078 11.9641C3.70988 12.1954 3.42277 12.4665 3.18352 12.7616C1.97131 11.5334 1.22165 9.85069 1.22165 8.00047C1.22165 4.26016 4.26016 1.22165 8.00047 1.22165C11.7408 1.22165 14.7793 4.26016 14.7793 8.00047C14.7793 9.85069 14.0296 11.5334 12.8174 12.7616C12.5861 12.4665 12.2911 12.1954 11.9402 11.9641Z" fill="#707070"/><path d="M8.00042 3.95703C6.34958 3.95703 5.00977 5.29684 5.00977 6.94769C5.00977 8.56663 6.2778 9.88252 7.96054 9.93037H8.03232H8.08815H8.1041C9.71506 9.87455 10.9831 8.56663 10.9911 6.94769C10.9911 5.29684 9.65126 3.95703 8.00042 3.95703Z" fill="#707070"/></svg></span><strong>الاسم</strong></div><p>${fullName}</p></div>
                <div class="form-row"><div class="row-right"><span class="icon"><svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M0.549153 10.6158L2.31781 9.32992C2.85252 8.939 3.58774 8.99558 4.05548 9.46366L5.0015 10.4101C5.15575 10.5644 5.37683 10.621 5.5722 10.5541C8.06066 9.68484 9.6955 8.05949 10.5646 5.57501C10.6366 5.37955 10.58 5.15323 10.4206 4.99891L9.47977 4.05761C9.0119 3.58439 8.95534 2.85399 9.34609 2.31383L10.6314 0.549465C10.8628 0.230555 11.2227 0.0350942 11.6135 0.00423197C11.9991 -0.0266303 12.3847 0.11225 12.6623 0.39001C13.8294 1.55763 14.2767 3.23441 13.8294 4.76203C12.4721 9.41702 9.42328 12.4672 4.77034 13.8251C4.37959 13.9434 3.97856 14 3.57753 14C2.41557 14 1.26402 13.5268 0.389838 12.6523C0.112201 12.3746 -0.026618 11.9888 0.0042305 11.5979C0.035079 11.207 0.230454 10.852 0.549223 10.6154L0.549153 10.6158Z" fill="#707070"/></svg></span><strong>رقم الهاتف</strong></div><p dir="ltr">${b.citizen_phone || ''}</p></div>
                <div class="form-row"><div class="row-right"><span class="icon"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M5.12012 5.77539C5.35795 5.7754 5.59197 5.7925 5.82129 5.82422C5.8592 6.10033 5.9178 6.36969 5.99805 6.62988C5.71449 6.57146 5.42082 6.54103 5.12012 6.54102C2.72632 6.54102 0.78125 8.48609 0.78125 10.8799C0.781364 12.0638 1.26139 13.1408 2.03711 13.9268C2.19024 13.7379 2.37406 13.564 2.59863 13.416C3.99205 12.4872 6.25843 12.4871 7.6416 13.416C7.86613 13.564 8.05518 13.7379 8.20312 13.9268C8.97879 13.1408 9.45789 12.0638 9.45801 10.8799C9.45801 10.5786 9.4268 10.2841 9.36816 10C9.62844 10.0804 9.8976 10.1397 10.1738 10.1777C10.2056 10.4073 10.2236 10.6418 10.2236 10.8799C10.2235 12.3598 9.58596 13.692 8.57031 14.626C8.57523 14.6309 8.57519 14.631 8.5752 14.6357C8.52427 14.6816 8.46815 14.7276 8.41211 14.7734C8.38152 14.7939 8.35585 14.8202 8.3252 14.8457C8.23344 14.9222 8.13622 14.9931 8.03418 15.0645C7.99864 15.0899 7.96817 15.1154 7.93262 15.1357C7.83054 15.2021 7.72806 15.2591 7.62598 15.3203C7.59031 15.3407 7.55445 15.3663 7.51367 15.3867C7.40664 15.4428 7.29935 15.4932 7.19238 15.5391C7.15155 15.5595 7.11017 15.5804 7.06934 15.5957C6.96223 15.6416 6.84462 15.677 6.73242 15.7178C6.69171 15.728 6.65106 15.7435 6.61035 15.7588C6.49311 15.7996 6.36553 15.8249 6.24316 15.8555C6.20243 15.8605 6.1665 15.8767 6.13086 15.8818C5.98794 15.9125 5.84431 15.932 5.69629 15.9473C5.67606 15.9523 5.65597 15.958 5.63574 15.958C5.46738 15.9733 5.29359 15.9834 5.12012 15.9834C4.94668 15.9834 4.77304 15.9733 4.59961 15.958C4.5792 15.9529 4.55849 15.9473 4.53809 15.9473C4.3902 15.932 4.24728 15.9124 4.10449 15.8818C4.06371 15.8768 4.02787 15.8656 3.99219 15.8555C3.86969 15.8248 3.74652 15.7946 3.62402 15.7588C3.58333 15.7486 3.54265 15.7331 3.50195 15.7178C3.38969 15.6821 3.2773 15.6416 3.16504 15.5957C3.12426 15.5804 3.08374 15.5594 3.04297 15.5391C2.93068 15.4931 2.82279 15.4428 2.7207 15.3867C2.685 15.3663 2.64411 15.3407 2.6084 15.3203C2.50126 15.2642 2.39967 15.2021 2.30273 15.1357C2.26703 15.1102 2.2359 15.09 2.2002 15.0645C2.10331 14.9931 2.00096 14.9222 1.90918 14.8457C1.87856 14.8253 1.85289 14.7989 1.82227 14.7734C1.77132 14.7277 1.71007 14.6867 1.65918 14.6357C1.6642 14.6308 1.66406 14.6309 1.66406 14.626C0.653647 13.692 0.0157461 12.3598 0.015625 10.8799C0.015625 8.06753 2.30779 5.77539 5.12012 5.77539Z" fill="#707070"/><path d="M5.12007 8.29297C4.06353 8.29297 3.20605 9.15044 3.20605 10.207C3.20605 11.2431 4.01759 12.0853 5.09455 12.1159H5.14049H5.17622H5.18643C6.21744 12.0802 7.02898 11.2431 7.0341 10.207C7.0341 9.15044 6.17661 8.29297 5.12007 8.29297Z" fill="#707070"/><path d="M15.9845 5.11968C15.9845 2.30734 13.6927 0.015625 10.8804 0.015625C8.06808 0.015625 5.77637 2.30734 5.77637 5.11968C5.77637 6.59982 6.41438 7.93198 7.42501 8.86606C7.42501 8.87118 7.42501 8.87118 7.41989 8.87624C7.47089 8.92731 7.53214 8.96814 7.58321 9.0141C7.61381 9.03957 7.63934 9.0651 7.67 9.08552C7.76184 9.16206 7.86392 9.23355 7.96088 9.30498C7.99665 9.33051 8.02725 9.35093 8.06296 9.37646C8.15998 9.44283 8.26206 9.50408 8.3692 9.56021C8.40497 9.58062 8.44581 9.60616 8.48152 9.62658C8.5836 9.6827 8.6908 9.73371 8.80305 9.77966C8.84389 9.80008 8.88472 9.8205 8.92555 9.83579C9.03787 9.88174 9.15013 9.92257 9.26245 9.95829C9.30328 9.97365 9.34411 9.98894 9.38494 9.99912C9.50744 10.0349 9.62993 10.0655 9.75243 10.0961C9.78814 10.1063 9.82385 10.1166 9.86469 10.1216C10.0076 10.1523 10.1505 10.1727 10.2985 10.188C10.319 10.188 10.3394 10.1931 10.3598 10.1982C10.5334 10.2135 10.7069 10.2237 10.8804 10.2237C11.0539 10.2237 11.2275 10.2135 11.396 10.1982C11.4164 10.1982 11.4368 10.1931 11.4572 10.188C11.6052 10.1727 11.7481 10.1523 11.891 10.1216C11.9268 10.1166 11.9625 10.1012 12.0033 10.0961C12.1258 10.0655 12.2534 10.04 12.3708 9.99912C12.4116 9.98382 12.4525 9.96853 12.4933 9.95829C12.6056 9.91746 12.723 9.88174 12.8302 9.83579C12.871 9.8205 12.9119 9.80008 12.9527 9.77966C13.0598 9.73371 13.167 9.6827 13.2742 9.62658C13.3151 9.60616 13.3508 9.58062 13.3865 9.56021C13.4886 9.49896 13.5906 9.44283 13.6927 9.37646C13.7285 9.35605 13.7591 9.33051 13.7948 9.30498C13.8969 9.23355 13.9939 9.16206 14.0857 9.08552C14.1164 9.05998 14.1419 9.03451 14.1725 9.0141C14.2287 8.96814 14.2848 8.92219 14.3359 8.87624C14.3359 8.87118 14.3359 8.87118 14.3307 8.86606ZM13.4018 7.6564C12.0186 6.72744 9.75243 6.72744 8.35902 7.6564C8.13445 7.80443 7.9507 7.97794 7.79755 8.1668C7.02174 7.38075 6.542 6.30382 6.542 5.11968C6.542 2.72588 8.48664 0.781231 10.8804 0.781231C13.2742 0.781231 15.2189 2.72588 15.2189 5.11968C15.2189 6.30382 14.7391 7.38075 13.9632 8.1668C13.8153 7.97794 13.6264 7.80443 13.4018 7.6564Z" fill="#707070"/><path d="M10.8792 2.21289C12.1125 2.21289 13.1135 3.21349 13.1136 4.44664V4.44852C13.1077 5.65573 12.1601 6.63367 10.9567 6.6754L10.9511 6.67604H10.8492L10.8449 6.6754C9.5977 6.63988 8.64551 5.65882 8.64551 4.44664C8.64564 3.21358 9.64621 2.21289 10.8792 2.21289Z" fill="#707070"/></svg></span><strong>عدد افراد الاسرة</strong></div><p>${b.citizen_family ?? 0}</p></div>
                <div class="box-section"><strong>البلد والمدينة</strong><p>${b.country ? b.country.name : 'العراق'} - ${b.city ? b.city.name : 'نينوى'}</p></div>
                <div class="box-section"><strong>المكتب والوزارة</strong><p>${b.office ? b.office.name : 'قسم المعلومات المدنية'} - ${b.ministry ? b.ministry.name : 'وزارة الداخلية'}</p></div>
                <footer><div class="update-line">اخر تحديث للحالة: ${u_time.displayDate || ''} ${u_time.time || ''} ${u_time.period || ''}</div><button type="button" class="qr-btn"><span class="icon"><svg width="21" height="20" viewBox="0 0 21 20" fill="none"><path d="M1.80957 7.5013V5.41797C1.80957 3.34297 3.48457 1.66797 5.55957 1.66797H7.6429" stroke="#21786B" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M12.6428 1.66797H14.7262C16.8012 1.66797 18.4762 3.34297 18.4762 5.41797V7.5013" stroke="#21786B" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M18.4761 13.332V14.582C18.4761 16.657 16.8011 18.332 14.7261 18.332H13.4761" stroke="#21786B" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M7.6429 18.3333H5.55957C3.48457 18.3333 1.80957 16.6583 1.80957 14.5833V12.5" stroke="#21786B" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M8.89274 5.83203V7.4987C8.89274 8.33203 8.47607 8.7487 7.64274 8.7487H5.97607C5.14274 8.7487 4.72607 8.33203 4.72607 7.4987V5.83203C4.72607 4.9987 5.14274 4.58203 5.97607 4.58203H7.64274C8.47607 4.58203 8.89274 4.9987 8.89274 5.83203ZM15.5595 5.83203V7.4987C15.5595 8.33203 15.1428 8.7487 14.3095 8.7487H12.6428C11.8095 8.7487 11.3928 8.33203 11.3928 7.4987V5.83203C11.3928 4.9987 11.8095 4.58203 12.6428 4.58203H14.3095C15.1428 4.58203 15.5595 4.9987 15.5595 5.83203ZM8.89274 12.5V14.1667C8.89274 15 8.47607 15.4167 7.64274 15.4167H5.97607C5.14274 15.4167 4.72607 15 4.72607 14.1667V12.5C4.72607 11.6667 5.14274 11.25 5.97607 11.25H7.64274C8.47607 11.25 8.89274 11.6667 8.89274 12.5ZM15.5595 12.5V14.1667C15.5595 15 15.1428 15.4167 14.3095 15.4167H12.6428C11.8095 15.4167 11.3928 15 11.3928 14.1667V12.5C11.3928 11.6667 11.8095 11.25 12.6428 11.25H14.3095C15.1428 11.25 15.5595 11.6667 15.5595 12.5Z" stroke="#21786B" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></span>إظهار رمز QR</button></footer>
            </article>
            <div class="qr-overlay"><div class="qr-sheet"><div class="qr-header">رمز Qr</div><div class="qr-content"><div id="qr-${phoneClean}-${index}"></div></div></div></div>
        `;
        return card;
    }
    function renderListItem(b, index) {
        const b_time = getBaghdadTime(b.booking_date);
        if (!b_time) return null;
        const div = document.createElement('div');
        div.className = 'col-md-6 col-lg-4';
        div.innerHTML = `<div class="booking-list-card" onclick="openBookingDetail(${index})"><div class="card-icon"><svg width="22" height="22" viewBox="0 0 24 24" fill="#257262"><path d="M19 4h-1V2h-2v2H8V2H6v2H5c-1.11 0-1.99.9-1.99 2L3 20c0 1.1.89 2 2 2h14c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 16H5V10h14v10zM7 12h5v5H7z"/></svg></div><div class="card-info"><h6>حجز موعد اصدار البطاقة الوطنية</h6><p>${b_time.day} ${b_time.displayDate} | ${b_time.time} ${b_time.period}</p></div></div>`;
        return div;
    }
    function setupQrAndOverlay(card, b, phoneClean, index) {
        const qrDiv = document.getElementById(`qr-${phoneClean}-${index}`);
        if (qrDiv && b.uuid) new QRCode(qrDiv, { text: b.uuid, width: 250, height: 250, colorDark: "#2B2B2B", colorLight: "#FFFFFF", correctLevel: QRCode.CorrectLevel.M });
        const qrBtn = card.querySelector('.qr-btn');
        const overlay = card.querySelector('.qr-overlay');
        qrBtn.addEventListener('click', () => overlay.style.display = 'flex');
        overlay.addEventListener('click', (e) => { if (e.target === overlay) overlay.style.display = 'none'; });
    }
    async function loadLatestBooking() {
        const phone = document.getElementById('query_phone').value;
        if (!phone) { document.getElementById('status').innerHTML = 'الرجاء اختيار رقم جلسة'; return; }
        currentPhone = phone;
        const showAll = document.getElementById('show_all').checked;
        try {
            const resp = await fetch('/api/bookings/' + phone);
            const data = await resp.json();
            if (!data.success) { document.getElementById('status').innerHTML = data.error || 'فشل'; return; }
            allBookings = data.data || [];
            if (allBookings.length === 0) {
                document.getElementById('status').innerHTML = 'لا توجد حجوزات';
                document.getElementById('cards-container').innerHTML = '';
                document.getElementById('listView').style.display = 'none';
                return;
            }
            if (showAll) {
                document.getElementById('listView').style.display = 'block';
                document.getElementById('cards-container').innerHTML = '';
                const container = document.getElementById('bookingsContainer');
                container.innerHTML = '';
                allBookings.forEach((b, i) => { const item = renderListItem(b, i); if (item) container.appendChild(item); });
            } else {
                document.getElementById('listView').style.display = 'none';
                const container = document.getElementById('cards-container');
                container.innerHTML = '';
                const last = allBookings[allBookings.length-1];
                const card = renderCard(last, phone, 0);
                if (card) { container.appendChild(card); setupQrAndOverlay(card, last, phone.replace(/\\+/g,''), 0); }
            }
            document.getElementById('status').innerHTML = '';
        } catch(e) { document.getElementById('status').innerHTML = 'خطأ في الاتصال'; }
    }
    function openBookingDetail(index) {
        const b = allBookings[index];
        const container = document.getElementById('cards-container');
        container.innerHTML = '';
        const card = renderCard(b, currentPhone, index);
        if (card) { container.appendChild(card); setupQrAndOverlay(card, b, currentPhone.replace(/\\+/g,''), index); }
        document.getElementById('listView').style.display = 'none';
    }
</script>
"""
    return render_page(template, {'sessions': sessions}, scripts_str=scripts)

@app.route('/send-otp', methods=['POST'])
def send_otp():
    if 'username' not in session: return redirect(url_for('login'))
    phone = request.form.get('phone', '').strip()
    req_session = create_session_for_user(session['username'])
    try:
        req_session.post(f"{BASE_URL}/v3/api/auth/otp", data={"phone_number": phone}, headers=get_headers(), timeout=2)
        template = """<div class="row justify-content-center"><div class="col-md-5"><div class="card-dashboard p-4 mt-4"><h4 class="text-center mb-3" style="color:#1FAE8A;">\U0001F510 إدخال رمز التحقق</h4><p class="text-center text-muted">الرقم: <span dir="ltr">{{ phone }}</span></p><form action="{{ url_for('verify_otp') }}" method="POST"><input type="hidden" name="phone" value="{{ phone }}"><div class="mb-3"><input type="text" name="otp" class="form-control text-center fs-4 bg-white" required placeholder="******"></div><button type="submit" class="btn btn-gradient w-100">تأكيد</button></form></div></div></div>"""
        return render_page(template, {'phone': phone})
    except Exception as e: flash(f"خطأ: {e}", "error"); return redirect(url_for('dashboard'))

@app.route('/verify-otp', methods=['POST'])
def verify_otp():
    if 'username' not in session: return redirect(url_for('login'))
    phone = request.form.get('phone'); otp = request.form.get('otp')
    req_session = create_session_for_user(session['username'])
    try:
        resp = req_session.post(f"{BASE_URL}/v3/api/auth/login", data={"phone_number": phone, "otp": otp}, headers=get_headers(), timeout=2)
        res = resp.json()
        if "data" in res:
            sessions = load_json(get_user_session_path(), {})
            sessions[phone] = {"token": res["data"]["token"], "payload": {}}
            save_json(get_user_session_path(), sessions)
            flash(f"\u2705 تم حفظ الجلسة بنجاح للرقم {phone}", "success")
        else: flash("\u274C فشل الدخول", "error")
    except Exception as e: flash(f"خطأ: {e}", "error")
    return redirect(url_for('dashboard'))

@app.route('/manage-data', methods=['GET', 'POST'])
def manage_data():
    if 'username' not in session: return redirect(url_for('login'))
    sessions = load_json(get_user_session_path(), {})
    phone = request.args.get('phone', '').strip()
    if request.method == 'POST':
        phone = request.form.get('phone')
        if phone not in sessions: flash("رقم الجلسة غير صالح!", "error"); return redirect(url_for('manage_data'))
        payload = {
            "citizen_name": request.form.get('citizen_name'), "citizen_name_2": request.form.get('citizen_name_2'),
            "citizen_name_3": request.form.get('citizen_name_3'), "citizen_surname": request.form.get('citizen_surname'),
            "citizen_mother_name": request.form.get('citizen_mother_name'), "citizen_dob": request.form.get('citizen_dob'),
            "citizen_gender": int(request.form.get('citizen_gender') or 0), "citizen_phone_number": phone,
            "citizen_national_id": request.form.get('citizen_national_id', '').strip()
        }
        num_fam = min(int(request.form.get('num_fam') or 0), 9)
        family = []
        for i in range(num_fam):
            fam_name = request.form.get(f"fam_name_{i}", '').strip()
            if fam_name:
                family.append({"citizen_name": fam_name, "citizen_name_2": request.form.get(f"fam_name2_{i}", '').strip(),
                               "citizen_name_3": request.form.get(f"fam_name3_{i}", '').strip(), "citizen_surname": request.form.get(f"fam_surname_{i}", '').strip(),
                               "citizen_mother_name": request.form.get(f"fam_mother_{i}", '').strip(), "citizen_dob": request.form.get(f"fam_dob_{i}", '').strip(),
                               "citizen_gender": int(request.form.get(f"fam_gender_{i}") or 0),
                               "citizen_national_id": request.form.get(f"fam_national_id_{i}", '').strip(), "relationship": 6})
        sessions[phone]["payload"] = {**payload, "citizen_family": len(family), "family_members": family}
        save_json(get_user_session_path(), sessions)
        flash(f"\u2705 تم حفظ بيانات المواطن مع {len(family)} فرد", "success")
        return redirect(url_for('manage_data', phone=phone))
    payload = {}; family_members = []; current_fam_count = 0
    if phone and phone in sessions:
        payload = sessions[phone].get('payload', {})
        family_members = payload.get('family_members', [])
        current_fam_count = len(family_members)
    template = """<div class="card-dashboard p-4"><h3 class="mb-4"><i class="fa-solid fa-address-card"></i> إدارة بيانات المواطن</h3>
    <div class="mb-4"><label class="form-label fw-bold">اختر رقم الجلسة:</label><select class="form-select" onchange="if(this.value) window.location.href='?phone='+this.value"><option value="">-- اختر رقم الجلسة --</option>{% for p, data in sessions.items() %}<option value="{{ p }}" {% if p == phone %}selected{% endif %}>{{ p }} {{ ('- '+data.payload.citizen_name) if (data.payload and data.payload.citizen_name) else '' }}</option>{% endfor %}</select></div>
    {% if phone %}<form method="POST" id="citizenForm"><input type="hidden" name="phone" value="{{ phone }}"><h5>\U0001F464 بيانات المواطن الأساسي</h5><div class="row g-3 mb-4">
    <div class="col-md-3"><label class="form-label fw-bold">الاسم الأول *</label><input type="text" name="citizen_name" class="form-control" value="{{ payload.get('citizen_name','') }}" required></div>
    <div class="col-md-3"><label class="form-label fw-bold">اسم الأب *</label><input type="text" name="citizen_name_2" class="form-control" value="{{ payload.get('citizen_name_2','') }}" required></div>
    <div class="col-md-3"><label class="form-label fw-bold">اسم الجد *</label><input type="text" name="citizen_name_3" class="form-control" value="{{ payload.get('citizen_name_3','') }}" required></div>
    <div class="col-md-3"><label class="form-label fw-bold">اللقب *</label><input type="text" name="citizen_surname" class="form-control" value="{{ payload.get('citizen_surname','') }}" required></div>
    <div class="col-md-4"><label class="form-label fw-bold">اسم الأم *</label><input type="text" name="citizen_mother_name" class="form-control" value="{{ payload.get('citizen_mother_name','') }}" required></div>
    <div class="col-md-4"><label class="form-label fw-bold">تاريخ الميلاد *</label><input type="date" name="citizen_dob" class="form-control" value="{{ payload.get('citizen_dob','') }}" required></div>
    <div class="col-md-4"><label class="form-label fw-bold">الجنس</label><select name="citizen_gender" class="form-select"><option value="0" {% if payload.get('citizen_gender')==0 %}selected{% endif %}>ذكر</option><option value="1" {% if payload.get('citizen_gender')==1 %}selected{% endif %}>أنثى</option></select></div>
     <div class="col-md-4"><label class="form-label fw-bold">الرقم الوطني</label><input type="text" name="citizen_national_id" class="form-control" value="{{ payload.get('citizen_national_id','') }}"></div></div>
    <h5>\U0001F465 أفراد العائلة <small>(الحد الأقصى 9)</small></h5><div class="mb-3 col-md-4"><label class="form-label fw-bold">عدد أفراد العائلة:</label><select name="num_fam" id="num_fam" class="form-select" onchange="toggleFamilyFields()"><option value="0" {% if current_fam_count==0 %}selected{% endif %}>بدون أفراد</option>{% for n in range(1,10) %}<option value="{{ n }}" {% if current_fam_count==n %}selected{% endif %}>{{ n }} أفراد</option>{% endfor %}</select></div>
    <div id="family_members_container">{% for i in range(9) %}<div class="family-block border p-3 rounded mb-3" id="fam_block_{{ i }}" style="display:{% if i < current_fam_count %}block{% else %}none{% endif %};"><h6>\U0001F4CC الفرد التابع رقم ({{ i+1 }})</h6><div class="row g-3">
    <div class="col-md-3"><label>الاسم الأول</label><input type="text" name="fam_name_{{ i }}" class="form-control" value="{{ family_members[i].get('citizen_name','') if i < current_fam_count else '' }}"></div>
    <div class="col-md-3"><label>اسم الأب</label><input type="text" name="fam_name2_{{ i }}" class="form-control" value="{{ family_members[i].get('citizen_name_2','') if i < current_fam_count else '' }}"></div>
    <div class="col-md-3"><label>اسم الجد</label><input type="text" name="fam_name3_{{ i }}" class="form-control" value="{{ family_members[i].get('citizen_name_3','') if i < current_fam_count else '' }}"></div>
    <div class="col-md-3"><label>اللقب</label><input type="text" name="fam_surname_{{ i }}" class="form-control" value="{{ family_members[i].get('citizen_surname','') if i < current_fam_count else '' }}"></div>
    <div class="col-md-4"><label>اسم الأم</label><input type="text" name="fam_mother_{{ i }}" class="form-control" value="{{ family_members[i].get('citizen_mother_name','') if i < current_fam_count else '' }}"></div>
    <div class="col-md-4"><label>تاريخ الميلاد</label><input type="date" name="fam_dob_{{ i }}" class="form-control" value="{{ family_members[i].get('citizen_dob','') if i < current_fam_count else '' }}"></div>
    <div class="col-md-4"><label>الرقم الوطني</label><input type="text" name="fam_national_id_{{ i }}" class="form-control" value="{{ family_members[i].get('citizen_national_id','') if i < current_fam_count else '' }}"></div>
    <div class="col-md-4"><label>الجنس</label><select name="fam_gender_{{ i }}" class="form-select"><option value="0" {% if i < current_fam_count and family_members[i].get('citizen_gender')==0 %}selected{% endif %}>ذكر</option><option value="1" {% if i < current_fam_count and family_members[i].get('citizen_gender')==1 %}selected{% endif %}>أنثى</option></select></div></div></div>{% endfor %}</div>
    <div class="mt-4 d-flex gap-3"><button type="submit" class="btn btn-gradient px-5"><i class="fa-solid fa-floppy-disk"></i> حفظ البيانات</button></div></form>{% endif %}</div>"""
    scripts = """<script>function toggleFamilyFields(){var num=parseInt(document.getElementById('num_fam').value);for(var i=0;i<9;i++){var block=document.getElementById('fam_block_'+i);if(block){if(i<num){block.style.display='block';}else{block.style.display='none';block.querySelectorAll('input').forEach(inp=>inp.value='');}}}}</script>"""
    return render_page(template, {'sessions':sessions,'phone':phone,'payload':payload,'current_fam_count':current_fam_count,'family_members':family_members}, scripts_str=scripts)



@app.route('/image-data', methods=['GET'])
def image_data_entry():
    records = load_image_records()
    sessions = load_json(get_user_session_path(), {})
    if not isinstance(sessions, dict):
        sessions = {}
    if not isinstance(sessions, dict):
        sessions = {}
    template = r"""
    <div class="card-dashboard p-3 p-md-4">
      <div class="mb-4">
        <h3 class="mb-1">👥 إدخال جماعي لبيانات الأفراد</h3>
        <small class="text-muted">أول فرد = المواطن الأساسي فقط، والبقية = أفراد العائلة. ويمكنك أيضاً إضافة الأفراد يدوياً وتعديلهم قبل الحفظ.</small>
      </div>

      <div class="border rounded-4 p-3 mb-4" style="background:#f8fffd;border:2px dashed #1FAE8A !important;">
        <label class="form-label fw-bold">📝 بيانات الأفراد</label>
        <textarea id="bulkInput" class="form-control" rows="12" dir="rtl"
          placeholder="الاسم علي احمد علي
الام نوره علي
الرقم الوطني 000000000000
2005-5-5

الاسم علي احمد جبار
الام نوره نصيف
الرقم الوطني 000000000000
2005-5-5"></textarea>
        <div class="small text-muted mt-2">
          اترك سطرًا فارغًا بين كل فرد وآخر. السطر الذي يبدأ بـ «الاسم» يبدأ فردًا جديدًا.
          إذا لم تكتب اللقب يوضع «-»، وإذا لم تكتب تاريخ الميلاد يوضع 2005-05-05.
        </div>
        <button type="button" class="btn btn-gradient mt-3" onclick="parseBulk()">⚡ تقسيم وتعبئة الأفراد</button>
      </div>

      <div class="border rounded-4 p-3 mb-4" style="background:#f8fffd;">
        <label class="form-label fw-bold">📱 اختر الجلسة المحفوظة</label>
        <select id="sessionKey" class="form-select">
          <option value="">-- اختر رقم الجلسة --</option>
          {% for p, data in sessions.items() %}
            <option value="{{ p }}">{{ p }}{% if data.payload and data.payload.citizen_name %} - {{ data.payload.citizen_name }}{% endif %}</option>
          {% endfor %}
        </select>
        <div class="small text-muted mt-2">بعد الحفظ تُضاف هذه الأفراد مباشرة إلى بيانات الجلسة المختارة.</div>
      </div>

      <div class="d-flex gap-2 flex-wrap mb-3">
        <button class="btn btn-outline-success" type="button" onclick="addManualPerson()">➕ إضافة فرد يدوياً</button>
        <button class="btn btn-outline-secondary" type="button" onclick="clearPeople()">🧹 مسح القائمة</button>
      </div>
      <div id="peopleContainer"></div>
      <button class="btn btn-gradient w-100 py-3" type="button" onclick="saveAll()">💾 حفظ الأساسي + الأفراد</button>
    </div>
    """

    scripts = r"""
    <style>
      .person-card{background:#fff;box-shadow:0 4px 15px rgba(0,0,0,.05);border:2px solid #eee!important}
      .person-card label{display:block;font-weight:700;margin-bottom:6px}
      #bulkInput{font-size:16px;line-height:1.8}
    </style>
    <script>
    function esc(s){return String(s||'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[m]));}
    function newId(){return 'manual_'+Date.now()+'_'+Math.random().toString(16).slice(2)}

     function addManualPerson(){
       const box=document.getElementById('peopleContainer');
       const index=box.querySelectorAll('.person-card').length+1;
       const p={id:newId(),name:'',father:'',grandfather:'',surname:'-',mother:'',dob:'2005-05-05',gender:'ذكر',national_id:'',confirmed:false};
       box.appendChild(makeCard(p,index));
       box.lastElementChild.scrollIntoView({behavior:'smooth',block:'center'});
     }

     function clearPeople(){
       if(confirm('مسح كل الأفراد من الشاشة؟')) document.getElementById('peopleContainer').innerHTML='';
     }


    function parseBulk(){
      const raw=document.getElementById('bulkInput').value||'';
      if(!raw.trim()){alert('الصق بيانات الأفراد أولاً');return;}

      // Android/Telegram/browser copy can add invisible Unicode characters.
      const clean=raw
        .replace(/[\u200B\u200C\u200D\uFEFF\u2060]/g,'')
        .replace(/\r\n/g,'\n')
        .replace(/\r/g,'\n')
        .trim();

      // Every line beginning with "الاسم" starts a new record.
      const blocks=clean
        .split(/(?=^\s*الاسم\s*[:：]?\s+)/m)
        .map(x=>x.trim())
        .filter(Boolean);

      const people=[];
      for(const block of blocks){
        const lines=block.split('\n').map(x=>x.trim()).filter(Boolean);
        let fullName='', mother='', nationalId='', dob='';

        for(const line of lines){
          let m;
          if((m=line.match(/^الاسم\s*[:：]?\s*(.+)$/))) fullName=m[1].trim();
          else if((m=line.match(/^(?:الام|الأم)\s*[:：]?\s*(.+)$/))) mother=m[1].trim();
          else if((m=line.match(/^(?:الرقم الوطني|الوطني)\s*[:：]?\s*([0-9٠-٩۰-۹]+)$/))) nationalId=m[1].trim();
          else if((m=line.match(/^(?:تاريخ الميلاد|الميلاد)\s*[:：]?\s*(.+)$/))) dob=m[1].trim();
          else if(/^\d{4}[-\/]\d{1,2}[-\/]\d{1,2}$/.test(line)) dob=line;
        }

        const parts=fullName.split(/\s+/).filter(Boolean);
        people.push({
          id:newId(),
          name:parts[0]||'',
          father:parts[1]||'',
          grandfather:parts[2]||'',
          surname:parts.length>3?parts.slice(3).join(' '):'-',
          mother:mother,
          dob:dob?normalizeDate(dob):'2005-05-05',
          gender:'ذكر',
          national_id:String(nationalId).replace(/[٠-٩]/g,d=>String('٠١٢٣٤٥٦٧٨٩'.indexOf(d))),
          confirmed:false
        });
      }

      const box=document.getElementById('peopleContainer');
      box.innerHTML='';
      people.forEach((p,i)=>box.appendChild(makeCard(p,i+1)));

      // First person is clearly marked as the primary citizen.
      if(people.length){
        const badge=box.firstElementChild.querySelector('.status-badge');
        badge.textContent='👤 أساسي';
        badge.className='badge status-badge bg-primary';
      }

      const count=people.length;
      if(count){
        const old=document.getElementById('parseCount');
        if(old) old.remove();
        const notice=document.createElement('div');
        notice.id='parseCount';
        notice.className='alert alert-success mt-2';
        notice.textContent=`✅ تم تجهيز ${count} ${count===1?'شخص':'أشخاص'}: الأول أساسي والباقي أفراد.`;
        box.parentNode.insertBefore(notice,box);
      }
    }

    function normalizeDate(v){
      const m=String(v).match(/^(\\d{4})[-\\/](\\d{1,2})[-\\/](\\d{1,2})$/);
      return m ? `${m[1]}-${String(m[2]).padStart(2,'0')}-${String(m[3]).padStart(2,'0')}` : '2005-05-05';
    }

    function makeCard(p,index){
      const w=document.createElement('div');
      w.className='person-card rounded-4 p-3 mb-4';
      w.dataset.id=p.id;
      w.innerHTML=`
      <div class="d-flex justify-content-between align-items-center mb-3">
        <h5>👤 الفرد ${index}</h5>
        <span class="badge status-badge bg-warning text-dark">قيد المراجعة</span>
      </div>
      <div class="row g-3">
        <div class="col-12 col-md-4"><label>الاسم الأول</label><input class="form-control field-name" value="${esc(p.name)}"></div>
        <div class="col-12 col-md-4"><label>اسم الأب</label><input class="form-control field-father" value="${esc(p.father)}"></div>
        <div class="col-12 col-md-4"><label>اسم الجد</label><input class="form-control field-grandfather" value="${esc(p.grandfather)}"></div>
        <div class="col-12 col-md-4"><label>اللقب</label><input class="form-control field-surname" value="${esc(p.surname||'-')}"></div>
        <div class="col-12 col-md-4"><label>اسم الأم</label><input class="form-control field-mother" value="${esc(p.mother)}"></div>
        <div class="col-12 col-md-4"><label>تاريخ الميلاد</label><input type="date" class="form-control field-dob" value="${esc(p.dob||'2005-05-05')}"></div>
        <div class="col-12 col-md-4"><label>الجنس</label><select class="form-select field-gender"><option selected>ذكر</option><option>أنثى</option></select></div>
        <div class="col-12 col-md-8"><label>الرقم الوطني</label><input class="form-control field-national-id" inputmode="numeric" autocomplete="off" value="${esc(p.national_id)}"></div>
      </div>
      <div class="d-flex flex-wrap gap-2 mt-3">
        <button class="btn btn-outline-secondary" type="button" onclick="saveCard(this)">✏️ حفظ تعديل الفرد</button>
        <button class="btn btn-success" type="button" onclick="confirmCard(this)">✅ تأكيد الفرد</button>
        <button class="btn btn-outline-danger" type="button" onclick="this.closest('.person-card').remove()">🗑️ حذف</button>
      </div>`;
      return w;
    }

    function cardData(card){
      return {
        id:card.dataset.id,image:'',
        name:card.querySelector('.field-name')?.value.trim()||'',
        father:card.querySelector('.field-father')?.value.trim()||'',
        grandfather:card.querySelector('.field-grandfather')?.value.trim()||'',
        surname:card.querySelector('.field-surname')?.value.trim()||'-',
        mother:card.querySelector('.field-mother')?.value.trim()||'',
        dob:card.querySelector('.field-dob')?.value||'2005-05-05',
        gender:card.querySelector('.field-gender')?.value||'ذكر',
        national_id:card.querySelector('.field-national-id')?.value.trim()||'',
        confirmed:card.classList.contains('confirmed-card')
      };
    }

    async function postCards(cards){
      const sessionKey=document.getElementById('sessionKey').value.trim();
      if(!sessionKey){
        alert('اختر الجلسة المحفوظة أولاً');
        return {success:false,error:'SESSION_REQUIRED'};
      }
      const res=await fetch('{{ url_for("save_image_data") }}',{
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({records:cards,session_key:sessionKey})
      });
      return await res.json();
    }

    async function saveCard(btn){
      // عند تعديل فرد، احفظ القائمة كلها حتى لا يتحول الفرد المعدل إلى المواطن الأساسي.
      const cards=[...document.querySelectorAll('.person-card')].map(cardData);
      const d=await postCards(cards);
      alert(d.success?'✅ تم حفظ القائمة مع التعديل':'❌ فشل الحفظ');
    }

    async function confirmCard(btn){
      const c=btn.closest('.person-card');
      c.classList.add('confirmed-card');
      c.querySelector('.status-badge').className='badge status-badge bg-success';
      c.querySelector('.status-badge').textContent='✅ مؤكد';
      // احفظ القائمة كلها: الأول أساسي، والبقية أفراد.
      const cards=[...document.querySelectorAll('.person-card')].map(cardData);
      const d=await postCards(cards);
      if(!d.success) alert('❌ فشل الحفظ');
    }

    async function saveAll(){
      const cards=[...document.querySelectorAll('.person-card')].map(cardData);
      if(!cards.length){alert('ماكو أفراد للحفظ');return;}
      const d=await postCards(cards);
      alert(d.success?'✅ تم حفظ كل بيانات الأفراد':'❌ فشل الحفظ');
    }
    </script>
    """
    return render_page(template, {'records': records, 'sessions': sessions}, scripts_str=scripts)

@app.route('/image-data/save', methods=['POST'])
def save_image_data():
    """حفظ أفراد الإدخال الجماعي داخل الجلسة المحلية المختارة."""
    data = request.get_json(silent=True) or {}
    incoming = data.get('records', [])
    phone = str(data.get('session_key', '')).strip()

    if not isinstance(incoming, list):
        return jsonify({'success': False, 'error': 'بيانات الأفراد غير صالحة'}), 400

    if not phone:
        return jsonify({'success': False, 'error': 'اختر جلسة محفوظة أولاً'}), 400

    sessions_path = get_user_session_path()
    sessions = load_json(sessions_path, {})
    if not isinstance(sessions, dict) or phone not in sessions:
        return jsonify({'success': False, 'error': 'الجلسة المختارة غير موجودة'}), 404

    # نحافظ على كل بيانات الجلسة الحالية ولا نستبدلها.
    session_obj = sessions.get(phone) or {}
    payload = dict(session_obj.get('payload') or {})

    family = []
    for item in incoming:
        if not isinstance(item, dict):
            continue

        name = str(item.get('name', '')).strip()
        if not name:
            continue

        surname = str(item.get('surname', '-') or '-').strip() or '-'
        dob = str(item.get('dob', '2005-05-05') or '2005-05-05').strip()

        gender_value = str(item.get('gender', 'ذكر')).strip()
        gender = 1 if gender_value == 'أنثى' else 0

        national_id = str(item.get('national_id', '') or '').strip()
        # توحيد الأرقام العربية والفارسية إلى ASCII
        national_id = national_id.translate(
            str.maketrans(
                '٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹',
                '01234567890123456789'
            )
        )

        family.append({
            'citizen_name': name,
            'citizen_name_2': str(item.get('father', '') or '').strip(),
            'citizen_name_3': str(item.get('grandfather', '') or '').strip(),
            'citizen_surname': surname,
            'citizen_mother_name': str(item.get('mother', '') or '').strip(),
            'citizen_dob': dob,
            'citizen_gender': gender,
            'citizen_national_id': national_id,
            'relationship': 6
        })

    # أول سجل هو المواطن الأساسي فقط، والبقية أفراد العائلة.
    # لا نكرر المواطن الأساسي داخل family_members.
    if family:
        primary = family[0]
        payload.update({
            'citizen_name': primary.get('citizen_name', ''),
            'citizen_name_2': primary.get('citizen_name_2', ''),
            'citizen_name_3': primary.get('citizen_name_3', ''),
            'citizen_surname': primary.get('citizen_surname', '-') or '-',
            'citizen_mother_name': primary.get('citizen_mother_name', ''),
            'citizen_dob': primary.get('citizen_dob', '2005-05-05') or '2005-05-05',
            'citizen_gender': primary.get('citizen_gender', 0),
            'citizen_national_id': primary.get('citizen_national_id', ''),
            'citizen_phone_number': phone,
        })
        family = family[1:]

    payload['family_members'] = family
    payload['citizen_family'] = len(family)
    sessions[phone]['payload'] = payload

    try:
        save_json(sessions_path, sessions)

        # قراءة الملف مرة ثانية للتأكد أن الحفظ تم فعلاً.
        verify = load_json(sessions_path, {})
        saved = (
            isinstance(verify, dict)
            and phone in verify
            and isinstance(verify[phone].get('payload'), dict)
            and len(verify[phone]['payload'].get('family_members', [])) == len(family)
        )

        if not saved:
            return jsonify({
                'success': False,
                'error': 'تعذر التحقق من حفظ البيانات في ملف الجلسة'
            }), 500

        return jsonify({
            'success': True,
            'count': len(family),
            'session_key': phone,
            'saved_to': sessions_path
        })

    except Exception as exc:
        return jsonify({
            'success': False,
            'error': f'خطأ أثناء حفظ الجلسة: {exc}'
        }), 500

@app.route('/image-data/delete', methods=['POST'])
def delete_image_data():
    payload=request.get_json(silent=True) or {}; rid=str(payload.get('id','')); records=load_image_records()
    kept=[r for r in records if str(r.get('id'))!=rid]
    deleted=len(kept)!=len(records)
    save_image_records(kept); return jsonify({'success':deleted})

@app.route('/edit-citizen/<phone>', methods=['GET', 'POST'])
def edit_citizen(phone):
    return redirect(url_for('manage_data', phone=phone))

@app.route('/enter-data/<phone>', methods=['GET', 'POST'])
def enter_citizen_data(phone):
    return redirect(url_for('manage_data', phone=phone))

@app.route('/delete/<phone>')
def delete_account(phone):
    if 'username' not in session: return redirect(url_for('login'))
    sessions = load_json(get_user_session_path(), {})
    if phone in sessions: del sessions[phone]; save_json(get_user_session_path(), sessions); flash("\U0001F5D1\uFE0F تم حذف الحساب.","success")
    return redirect(url_for('dashboard'))

@app.route('/upload-sessions', methods=['GET', 'POST'])
def upload_sessions():
    if 'username' not in session: return redirect(url_for('login'))
    def clean_phone(raw):
        s = str(raw).strip().replace(' ', '').replace('+', '')
        if s.startswith('00964'): s = '0' + s[5:]
        elif s.startswith('964'): s = '0' + s[3:]
        return s
    if request.method == 'POST':
        files = request.files.getlist('file')
        valid_files = [f for f in files if f and f.filename and f.filename.endswith('.json')]
        if not valid_files:
            flash("❌ لم يتم اختيار ملف JSON صالح!", "error")
            return redirect(request.url)
        current_sessions = load_json(get_user_session_path(), {})
        added, skipped, bad_files = 0, 0, 0
        for file in valid_files:
            try:
                content = file.read().decode('utf-8')
                new_sessions = json.loads(content)
            except Exception:
                bad_files += 1
                continue
            if not isinstance(new_sessions, dict):
                bad_files += 1
                continue
            for raw_phone, data in new_sessions.items():
                if not isinstance(data, dict) or 'token' not in data:
                    continue
                phone = clean_phone(raw_phone)
                if phone in current_sessions:
                    skipped += 1
                else:
                    current_sessions[phone] = {"token": data['token'], "payload": data.get('payload', {})}
                    added += 1
        save_json(get_user_session_path(), current_sessions)
        log_activity(session.get('username', 'unknown'), "رفع جلسات", f"مضاف: {added}, متجاهل: {skipped}, ملفات تالفة: {bad_files}")
        msg = f"✅ تم إضافة {added} جلسة، وتجاهل {skipped}"
        if bad_files:
            msg += f" (تخطي {bad_files} ملف غير صالح)"
        flash(msg, "success")
        return redirect(url_for('dashboard'))
    template = """<div class="card-dashboard p-4"><h4 class="mb-4"><i class="fa-solid fa-upload"></i> رفع ملفات الجلسات</h4><div class="alert alert-info">اختر ملف JSON أو عدة ملفات JSON تحتوي على الجلسات ليتم دمجها في حسابك الحالي.</div><form method="POST" enctype="multipart/form-data"><div class="mb-3"><input type="file" name="file" class="form-control" accept=".json" multiple required></div><button type="submit" class="btn btn-gradient">رفع ودمج</button></form></div>"""
    return render_page(template)

@app.route('/support', methods=['GET', 'POST'])
def support_page():
    if 'username' not in session: return redirect(url_for('login'))
    if request.method == 'POST':
        msg = request.form.get('message', '').strip()
        if msg:
            messages = load_json(MESSAGES_PATH, [])
            messages.append({"id": secrets.token_hex(8),"from": session['username'],"message": msg,"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"replies": [],"status": "open"})
            save_json(MESSAGES_PATH, messages)
            flash("\u2705 تم إرسال رسالتك", "success")
        return redirect(url_for('support_page'))
    messages = load_json(MESSAGES_PATH, [])
    my_msgs = [m for m in messages if m.get('from') == session['username']]
    template = """<div class="row"><div class="col-md-8 mx-auto"><div class="card-dashboard p-4"><h4><i class="fa-solid fa-headset"></i> تواصل مع المطور</h4><form method="POST" class="mb-4"><textarea name="message" class="form-control mb-2" rows="3" placeholder="اكتب رسالتك..." required></textarea><button type="submit" class="btn btn-gradient">إرسال</button></form><h5>رسائلك السابقة:</h5>{% for m in my_msgs %}<div class="border rounded p-3 mb-2"><strong>أنت:</strong> {{ m.message }}<br><small class="text-muted">{{ m.time }}</small>{% if m.replies %}{% for r in m.replies %}<div class="bg-light p-2 rounded mt-2"><strong style="color:#1FAE8A;">المطور:</strong> {{ r.message }}<br><small class="text-muted">{{ r.time }}</small></div>{% endfor %}{% endif %}</div>{% else %}<p class="text-muted">لا توجد رسائل</p>{% endfor %}</div></div></div>"""
    return render_page(template, {'my_msgs': my_msgs})

@app.route('/admin/messages', methods=['GET', 'POST'])
def admin_messages():
    if session.get('role') != 'admin': return "غير مصرح", 403
    messages = load_json(MESSAGES_PATH, [])
    if request.method == 'POST':
        msg_id = request.form.get('msg_id'); reply_text = request.form.get('reply', '').strip(); close = request.form.get('close')
        for m in messages:
            if m['id'] == msg_id:
                if reply_text: m['replies'].append({"message": reply_text, "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
                if close: m['status'] = 'closed'
                save_json(MESSAGES_PATH, messages); flash("\u2705 تم", "success"); break
        return redirect(url_for('admin_messages'))
    template = """<div class="card-dashboard p-4"><h4><i class="fa-solid fa-envelope"></i> رسائل المستخدمين</h4>{% for m in messages|reverse %}<div class="border rounded p-3 mb-3"><strong>من:</strong> {{ m.from }} | <small>{{ m.time }}</small> | <span class="badge {{ 'bg-success' if m.status=='closed' else 'bg-warning' }}">{{ m.status }}</span><p class="mt-2">{{ m.message }}</p>{% if m.replies %}{% for r in m.replies %}<div class="bg-info bg-opacity-10 p-2 rounded mb-1"><strong style="color:#1FAE8A;">رد:</strong> {{ r.message }}<br><small>{{ r.time }}</small></div>{% endfor %}{% endif %}<form method="POST" class="mt-2"><input type="hidden" name="msg_id" value="{{ m.id }}"><input type="text" name="reply" class="form-control mb-1" placeholder="رد..."><div class="d-flex gap-2"><button type="submit" class="btn btn-sm btn-gradient">رد</button><button type="submit" name="close" value="1" class="btn btn-sm btn-outline-secondary">إغلاق</button></div></form></div>{% else %}<p class="text-muted">لا توجد</p>{% endfor %}</div>"""
    return render_page(template, {'messages': messages})

@app.route('/admin/announcement', methods=['GET', 'POST'])
def admin_announcement():
    if session.get('role') != 'admin': return "غير مصرح", 403
    ann_data = load_json(ANNOUNCEMENTS_PATH, {"active": None})
    if isinstance(ann_data, list): ann_data = {"active": None}; save_json(ANNOUNCEMENTS_PATH, ann_data)
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'send':
            text = request.form.get('announcement_text', '').strip()
            ann_data['active'] = text if text else None; save_json(ANNOUNCEMENTS_PATH, ann_data)
            flash("\u2705 تم", "success")
        elif action == 'delete': ann_data['active'] = None; save_json(ANNOUNCEMENTS_PATH, ann_data); flash("\u2705 حذف", "success")
        return redirect(url_for('admin_announcement'))
    template = """<div class="card-dashboard p-4"><h4><i class="fa-solid fa-bullhorn"></i> الإشعارات</h4><form method="POST"><input type="hidden" name="action" value="send"><textarea name="announcement_text" class="form-control mb-3" rows="3">{% if announcement_active %}{{ announcement_active }}{% endif %}</textarea><button type="submit" class="btn btn-gradient">تحديث</button></form>{% if announcement_active %}<form method="POST" class="mt-2"><input type="hidden" name="action" value="delete"><button type="submit" class="btn btn-danger">حذف</button></form>{% endif %}</div>"""
    return render_page(template, {'announcement_active': ann_data.get('active') if isinstance(ann_data, dict) else None})

@app.route('/proxy-settings', methods=['GET', 'POST'])
def proxy_settings():
    if 'username' not in session: return redirect(url_for('login'))
    proxies_db = load_json(PROXIES_DB_PATH, {})
    username = session['username']
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'save':
            proxy_url = request.form.get('proxy_url', '').strip(); enabled = request.form.get('enabled') == 'on'
            proxies_db[username] = {"proxy_url": proxy_url, "enabled": enabled, "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
            save_json(PROXIES_DB_PATH, proxies_db); flash("\u2705 تم", "success")
        elif action == 'test':
            proxy_url = request.form.get('proxy_url', '').strip()
            if not proxy_url: flash("\u274C أدخل الرابط", "error")
            else:
                try:
                    ts = requests.Session(); ts.proxies.update({"http": proxy_url, "https": proxy_url})
                    resp = ts.get("http://httpbin.org/ip", timeout=2)
                    flash(f"\u2705 يعمل! IP: {resp.json().get('origin','')}", "success")
                except Exception as e: flash(f"\u274C فشل: {str(e)}", "error")
        return redirect(url_for('proxy_settings'))
    current_proxy = proxies_db.get(username, {"proxy_url": "", "enabled": False})
    template = """<div class="row"><div class="col-md-8 mx-auto"><div class="card-dashboard p-4"><h4><i class="fa-solid fa-shield-halved"></i> إعدادات البروكسي</h4><form method="POST"><input type="hidden" name="action" value="save"><div class="mb-4"><input type="text" name="proxy_url" class="form-control" value="{{ current_proxy.proxy_url }}" placeholder="http://user:pass@host:port" dir="ltr"></div><div class="form-check form-switch mb-4"><input class="form-check-input" type="checkbox" name="enabled" {{ 'checked' if current_proxy.enabled }}><label>تفعيل</label></div><div class="d-flex gap-2"><button type="submit" class="btn btn-gradient">حفظ</button><button type="button" class="btn btn-outline-primary" onclick="testProxy()">اختبار</button></div></form></div></div></div>"""
    scripts = """<script>function testProxy(){var url=document.querySelector('input[name="proxy_url"]').value;if(!url){alert("أدخل الرابط");return;}var f=document.createElement('form');f.method='POST';f.style.display='none';f.innerHTML='<input name="action" value="test"><input name="proxy_url" value="'+url+'">';document.body.appendChild(f);f.submit();}</script>"""
    return render_page(template, {'current_proxy': current_proxy}, scripts_str=scripts)

# ========== API Routes ==========
@app.route('/api-get-days/<phone>/<office_id>')
def api_get_days(phone, office_id):
    sessions = load_json(get_user_session_path(), {})
    if phone not in sessions or office_id not in OFFICES: return jsonify({"success":False,"days":[]})
    headers = get_headers(sessions[phone]['token'])
    req_session = create_session_for_user(session['username'])
    try:
        resp = req_session.get(f"{BASE_URL}/booking/api/available_days", params={"office_uuid":OFFICES[office_id]["uuid"]}, headers=headers, timeout=2)
        items = resp.json().get("data",[])
        if isinstance(items,dict): items = items.get("days",[])
        days = [d.get("day") for d in items if isinstance(d,dict) and d.get("available")]
        return jsonify({"success":True,"days":[d for d in days if d]})
    except: return jsonify({"success":False,"days":[]})

@app.route('/api-get-slots/<phone>/<office_id>')
def api_get_slots_route(phone, office_id):
    day = request.args.get('day')
    sessions = load_json(get_user_session_path(), {})
    if phone not in sessions or office_id not in OFFICES or not day: return jsonify({"success":False,"slots":{}})
    headers = get_headers(sessions[phone]['token'])
    req_session = create_session_for_user(session['username'])
    try:
        resp = req_session.get(f"{BASE_URL}/booking/api/slots", params={"office_uuid":OFFICES[office_id]["uuid"],"date":day}, headers=headers, timeout=2)
        items = resp.json().get("data",[])
        if isinstance(items,dict): items = items.get("slots",[])
        slots = [s for s in items if isinstance(s,dict) and s.get("status")=="available" and int(s.get("available_capacity",0)or 0)>0]
        slots_dict = {}
        for idx,s in enumerate(slots,start=1): slots_dict[str(idx)] = {"time":s.get("start_time","")[11:16] if s.get("start_time") else "","cap":s.get("available_capacity",0),"full_time":s.get("start_time")}
        return jsonify({"success":True,"slots":slots_dict})
    except Exception as e: return jsonify({"success":False,"slots":{},"error":str(e)})

@app.route('/api/bookings/<phone>')
def api_bookings(phone):
    if 'username' not in session: return jsonify({"success":False,"error":"Unauthorized"})
    sessions = load_json(get_user_session_path(), {})
    if phone not in sessions: return jsonify({"success":False,"error":"Session not found"})
    token = sessions[phone].get('token')
    if not token: return jsonify({"success":False,"error":"No token"})
    headers = get_headers(token)
    req_session = create_session_for_user(session['username'])
    try:
        resp = req_session.get(f"{BASE_URL}/booking/api/booking/list", headers=headers, timeout=2)
        return jsonify({"success":True,"data":resp.json().get("data",[])})
    except Exception as e: return jsonify({"success":False,"error":str(e)})

@app.route('/api-submit-booking', methods=['POST'])
def api_submit_booking():
    if 'username' not in session: return jsonify({"success":False,"msg":"انتهت صلاحية الجلسة"})
    data = request.json or {}
    phone = data.get('phone')
    office_id = data.get('office_id')
    slot_idx = str(data.get('slot_idx') or "0")
    day = data.get('day')
    full_time = data.get('full_time')
    sessions = load_json(get_user_session_path(), {})
    if phone not in sessions or office_id not in OFFICES: return jsonify({"success":False,"msg":"بيانات خاطئة"})
    vip_list = load_json(VIP_OFFICES_PATH, [])
    office_vip = office_id in vip_list
    if office_vip:
        db = load_json(DB_PATH, {})
        user_whitelist = db.get(session['username'], {}).get('vip_offices_whitelist', [])
        if office_id not in user_whitelist:
            return jsonify({"success":False,"msg":"\u26D4 هذه الدائرة VIP مقفولة. راسل المطور لفتحها."})
    user_data = sessions[phone]
    headers = get_headers(user_data['token'])
    req_session = create_session_for_user(session['username'])
    try:
        if not full_time:
            resp_slots = req_session.get(f"{BASE_URL}/booking/api/slots", params={"office_uuid":OFFICES[office_id]["uuid"],"date":day}, headers=headers, timeout=2)
            items = resp_slots.json().get("data",[])
            if isinstance(items,dict): items = items.get("slots",[])
            valid_slots = [s for s in items if isinstance(s,dict) and s.get("status")=="available" and int(s.get("available_capacity",0)or 0)>0]
            slots_dict = {str(idx):s for idx,s in enumerate(valid_slots,start=1)}
            if slot_idx not in slots_dict: return jsonify({"success":False,"msg":"الوقت المختار غير متاح"})
            chosen_time = slots_dict[slot_idx].get('start_time')
        else: chosen_time = full_time
        payload = user_data.get('payload',{})
        booking_payload = {
            "office_uuid": OFFICES[office_id]["uuid"], "country":"العراق",
            "city": PROVINCES_MAP.get(OFFICES[office_id]["province"],"بغداد"), "office": OFFICES[office_id]["name"],
            "booking_date": chosen_time, "citizen_name": payload.get("citizen_name",""),
            "citizen_name_2": payload.get("citizen_name_2",""), "citizen_name_3": payload.get("citizen_name_3",""),
            "citizen_surname": payload.get("citizen_surname",""), "citizen_phone_number": phone,
            "citizen_national_id": payload.get("citizen_national_id",""),
             "citizen_dob": payload.get("citizen_dob",""), "citizen_gender": payload.get("citizen_gender","0"),
            "citizen_mother_name": payload.get("citizen_mother_name",""),
            "citizen_family": str(len(payload.get('family_members',[]))),
             "family_members": [{**fam, "citizen_national_id": fam.get("citizen_national_id", "")} for fam in payload.get('family_members',[])]
        }
        response = req_session.post(f"{BASE_URL}/booking/api/booking", json=booking_payload, headers=headers, timeout=2)
        res_json = response.json()
        msg = res_json.get("message","تم الرد")
        if response.status_code==200 or any(k in msg for k in ["حديث مثبت","مسبق","نجاح"]):
            db = load_json(DB_PATH,{})
            if session['username'] in db: db[session['username']]["stats"]=db[session['username']].get("stats",0)+1; save_json(DB_PATH,db)
            records = load_json(BOOKING_RECORDS_PATH,[])
            records.insert(0,{"username":session['username'],"phone":phone,"office_name":OFFICES[office_id]["name"],"booking_date":chosen_time,"timestamp":datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
            save_json(BOOKING_RECORDS_PATH,records[:1000])
            log_activity(session['username'],"\u2705 حجز ناجح",f"الرقم {phone}")
            return jsonify({"success":True,"msg":f"\u2705 {msg}"})
        else: return jsonify({"success":False,"msg":f"\u274C فشل: {msg}"})
    except Exception as e: return jsonify({"success":False,"msg":str(e)})

# ========== لوحة الإدارة ==========
@app.route('/admin', methods=['GET', 'POST'])
def admin_panel():
    if session.get('role')!='admin': return "غير مصرح",403
    db = load_json(DB_PATH,{})
    config = load_json(CONFIG_PATH,{})
    logs = load_json(LOGS_PATH,[])
    booking_records = load_json(BOOKING_RECORDS_PATH,[])
    messages = load_json(MESSAGES_PATH, [])
    open_msgs_count = len([m for m in messages if m.get('status') == 'open'])
    vip_offices_list = load_json(VIP_OFFICES_PATH, [])
    user_sessions_counts = {}
    for username in db:
        if username!='admin':
            session_file = os.path.join(BASE_DIR,f"sessions_{username}.json")
            sessions_data = load_json(session_file,{})
            user_sessions_counts[username] = len(sessions_data)
    if request.method=='POST':
        action = request.form.get('action')
        if action=='update_token': config["firebase_token"]=request.form.get('firebase_token','').strip(); save_json(CONFIG_PATH,config); flash("\u2705 تم تحديث توكن Firebase!","success")
        elif action=='add_user':
            u=request.form.get('username','').strip(); p=request.form.get('password','').strip()
            if u in db: flash("\u274C المستخدم موجود!","error")
            else: db[u]={"password":p,"role":"user","banned":False,"stats":0,"device_fingerprint":None,"device_token":None,"last_login":None,"vip_offices_whitelist":[]}; save_json(DB_PATH,db); flash(f"\u2705 تم إنشاء حساب {u}","success")
        elif action=='clear_logs': save_json(LOGS_PATH,[]); flash("\U0001F9F9 تم مسح السجل","success")
        elif action=='clear_bookings': save_json(BOOKING_RECORDS_PATH,[]); flash("\U0001F9F9 تم مسح سجل الحجوزات","success")
        elif action=='send_private':
            to_user = request.form.get('to_user','').strip(); text = request.form.get('private_text','').strip()
            if to_user and text and to_user in db:
                pms = load_json(PRIVATE_MESSAGES_PATH, []); pms.append({"id": secrets.token_hex(10),"to_user": to_user,"message": text,"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"dismissed": False})
                save_json(PRIVATE_MESSAGES_PATH, pms); flash(f"\u2705 تم إرسال رسالة خاصة إلى {to_user}","success")
            else: flash("\u274C الرجاء اختيار مستخدم صحيح وكتابة النص","error")
        elif action=='bulk_action':
            selected = request.form.getlist('selected_users'); bulk_action = request.form.get('bulk_action')
            if selected and bulk_action:
                if bulk_action == 'ban':
                    for u in selected:
                        if u in db and u != 'admin': db[u]['banned'] = True
                    flash(f"\u2705 تم حظر {len(selected)} مستخدم","success")
                elif bulk_action == 'unban':
                    for u in selected:
                        if u in db: db[u]['banned'] = False
                    flash(f"\u2705 تم فك حظر {len(selected)} مستخدم","success")
                elif bulk_action == 'delete':
                    for u in selected:
                        if u in db and u != 'admin':
                            del db[u]; session_file = os.path.join(BASE_DIR, f"sessions_{u}.json")
                            if os.path.exists(session_file): os.remove(session_file)
                    flash(f"\u2705 تم حذف {len(selected)} مستخدم نهائياً","success")
                save_json(DB_PATH, db)
            else: flash("\u274C اختر مستخدمين وإجراء","error")
        elif action=='update_vip_offices':
            selected_offices = request.form.getlist('vip_offices')
            save_json(VIP_OFFICES_PATH, selected_offices)
            flash(f"\u2705 تم تحديث قائمة المكاتب المميزة ({len(selected_offices)} مكتب)","success")
        return redirect(url_for('admin_panel'))
    provinces_offices = {}
    for key, val in OFFICES.items():
        prov = val['province']
        if prov not in provinces_offices: provinces_offices[prov] = []
        provinces_offices[prov].append((key, val['name']))
    template = """
    <div class="row">
        <div class="col-md-4 mb-4">
            <div class="card-dashboard p-4 mb-4"><h5><i class="fa-solid fa-key text-warning"></i> حماية النظام</h5><form method="POST"><input type="hidden" name="action" value="update_token"><textarea name="firebase_token" class="form-control font-monospace" rows="4">{{ config.get('firebase_token') }}</textarea><button type="submit" class="btn btn-warning w-100 fw-bold">تحديث المفتاح</button></form></div>
            <div class="card-dashboard p-4"><h5><i class="fa-solid fa-user-plus text-primary"></i> إدارة المستخدمين</h5><form method="POST"><input type="hidden" name="action" value="add_user"><input type="text" name="username" class="form-control mb-2" placeholder="اسم المستخدم" required><input type="password" name="password" class="form-control mb-3" placeholder="كلمة المرور" required><button type="submit" class="btn btn-gradient w-100 mb-3">إنشاء الحساب</button></form><a href="{{ url_for('admin_messages') }}" class="btn btn-outline-warning w-100 mb-2"><i class="fa-solid fa-envelope"></i> رسائل المستخدمين <span class="badge bg-danger">{{ open_msgs_count }}</span></a><a href="{{ url_for('admin_announcement') }}" class="btn btn-outline-info w-100"><i class="fa-solid fa-bullhorn"></i> الإشعارات العامة</a></div>
            <div class="card-dashboard p-4 mt-3"><h5><i class="fa-solid fa-star text-warning"></i> المكاتب المميزة (VIP)</h5><form method="POST"><input type="hidden" name="action" value="update_vip_offices">{% for prov, offices_list in provinces_offices.items() %}<div class="mb-3"><div class="d-flex justify-content-between align-items-center"><strong>{{ PROVINCES_MAP.get(prov, prov) }}</strong><button type="button" class="btn btn-sm btn-outline-secondary" onclick="selectAllProvince('{{ prov }}')">تحديد الكل</button></div>{% for okey, oname in offices_list %}<div class="form-check"><input class="form-check-input vip-checkbox" type="checkbox" name="vip_offices" value="{{ okey }}" {% if okey in vip_offices_list %}checked{% endif %} data-province="{{ prov }}"><label>{{ oname }}</label></div>{% endfor %}</div>{% endfor %}<div class="d-flex gap-2 mb-2"><button type="button" class="btn btn-sm btn-outline-primary" onclick="selectAllVip(true)">تحديد الكل</button><button type="button" class="btn btn-sm btn-outline-danger" onclick="selectAllVip(false)">إلغاء الكل</button></div><button type="submit" class="btn btn-gradient w-100">حفظ القائمة</button></form></div>
            <div class="card-dashboard p-4 mt-3"><h5><i class="fa-solid fa-message"></i> رسالة خاصة لمستخدم</h5><form method="POST"><input type="hidden" name="action" value="send_private"><select name="to_user" class="form-select mb-2" required><option value="">-- اختر المستخدم --</option>{% for u in db %}{% if u != 'admin' %}<option value="{{ u }}">{{ u }}</option>{% endif %}{% endfor %}</select><textarea name="private_text" class="form-control" rows="2" placeholder="نص الرسالة"></textarea><button type="submit" class="btn btn-warning w-100"><i class="fa-solid fa-paper-plane"></i> إرسال</button></form></div>
            </form></div>

    <div class="card-dashboard p-4 mt-3">
        <h5><i class="fa-solid fa-lock"></i> تغيير كلمة مرور الأدمن</h5>
        <form method="POST" action="/admin/change-password">
            <div class="mb-2">
                <input type="password" name="new_password" class="form-control" placeholder="كلمة المرور الجديدة" required>
            </div>
            <button type="submit" class="btn btn-warning w-100">تغيير</button>
        </form>
    </div>

</div>
<div class="col-md-8">
            <div class="card-dashboard p-4 mb-4">
                <div class="d-flex justify-content-between align-items-center mb-3"><h5><i class="fa-solid fa-users-gear"></i> إدارة المستخدمين المتقدمة</h5><button class="btn btn-sm btn-outline-secondary" onclick="toggleAll(this)">تحديد الكل</button></div>
                <form method="POST" id="bulkForm"><input type="hidden" name="action" value="bulk_action"><div class="mb-3 d-flex gap-2"><select name="bulk_action" class="form-select" style="width:200px;"><option value="">-- إجراء جماعي --</option><option value="ban">حظر المحددين</option><option value="unban">فك حظر المحددين</option><option value="delete">حذف المحددين نهائياً</option></select><button type="submit" class="btn btn-danger" onclick="return confirm('تأكيد الإجراء الجماعي؟')">تنفيذ</button></div>
                <div class="table-responsive" style="max-height:400px;overflow-y:auto;"><table class="table table-sm text-center align-middle"><thead class="table-light sticky-top"><tr><th><input type="checkbox" id="selectAll" onchange="toggleAllCheckboxes(this)"></th><th>المستخدم</th><th>آخر دخول</th><th>جلساته</th><th>حجوزات</th><th>مكاتب VIP</th><th>حالة</th><th>إجراءات</th></tr></thead><tbody>{% for u,data in db.items() %}{% if u!='admin' %}<tr><td><input type="checkbox" name="selected_users" value="{{ u }}" class="user-checkbox"></td><td><strong>{{ u }}</strong></td><td><small>{{ data.get('last_login','لا يوجد') }}</small></td><td><span class="badge" style="background:#0ea5e9;color:#fff;">{{ user_sessions_counts.get(u,0) }}</span></td><td><span class="badge" style="background:#10b981;color:#fff;">{{ data.get('stats',0) }}</span></td><td>{% if data.get('vip_offices_whitelist') %}<span class="badge bg-info text-dark">{{ data.vip_offices_whitelist|length }} مكتب</span>{% else %}<span class="badge bg-secondary">0</span>{% endif %}</td><td><span class="badge {{ 'bg-danger' if data.banned else 'bg-success' }} text-white">{{ 'محظور' if data.banned else 'نشط' }}</span></td><td style="white-space:nowrap;"><a href="#" class="btn btn-sm btn-outline-info py-0" onclick="showUserDetails('{{ u }}')"><i class="fa-solid fa-info-circle"></i></a><a href="{{ url_for('admin_delete_user',name=u) }}" class="btn btn-sm btn-outline-danger py-0" onclick="return confirm('حذف نهائي؟')"><i class="fa-solid fa-trash"></i></a><a href="{{ url_for('toggle_ban',name=u) }}" class="btn btn-sm {{ 'btn-outline-success' if data.banned else 'btn-danger' }} py-0">{{ 'فك' if data.banned else 'حظر' }}</a><a href="{{ url_for('admin_reset_device',name=u) }}" class="btn btn-sm btn-outline-warning py-0">\U0001F501</a><button type="button" class="btn btn-sm btn-outline-info py-0" onclick="openVipModal('{{ u }}')"><i class="fa-solid fa-building-columns"></i></button></td></tr>{% endif %}{% endfor %}</tbody></table></div></form>
            </div>
        </div>
    </div>
    <div class="modal fade" id="vipModal" tabindex="-1"><div class="modal-dialog modal-lg"><div class="modal-content"><div class="modal-header"><h5>إدارة المكاتب المميزة للمستخدم</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div><div class="modal-body" id="vipModalBody">جاري التحميل...</div></div></div></div>
    <div class="modal fade" id="userDetailsModal" tabindex="-1"><div class="modal-dialog modal-lg"><div class="modal-content"><div class="modal-header"><h5>تفاصيل المستخدم</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div><div class="modal-body" id="userDetailsContent">جاري التحميل...</div></div></div></div>
    <div class="row mt-4"><div class="col-md-12"><div class="card-dashboard p-4 mb-4"><h5><i class="fa-solid fa-list-check text-success"></i> سجل الحجوزات</h5><form method="POST" class="d-inline"><input type="hidden" name="action" value="clear_bookings"><button type="submit" class="btn btn-sm btn-outline-danger float-start">مسح</button></form><div style="height:250px;overflow-y:auto;"><table class="table table-striped" style="font-size:0.8rem;"><thead><tr><th>التوقيت</th><th>المستخدم</th><th>الجلسة</th><th>الدائرة</th></tr></thead><tbody>{% for r in booking_records[:50] %}<tr><td>{{ r.timestamp }}</td><td>{{ r.username }}</td><td dir="ltr">{{ r.phone }}</td><td>{{ r.office_name }}</td></tr>{% else %}<tr><td colspan="4" class="text-center text-muted">لا توجد حجوزات</td></tr>{% endfor %}</tbody></table></div></div>
    <div class="card-dashboard p-4"><div class="d-flex justify-content-between align-items-center mb-3"><h5><i class="fa-solid fa-eye text-danger"></i> سجل المراقبة</h5><form method="POST"><input type="hidden" name="action" value="clear_logs"><button type="submit" class="btn btn-sm btn-outline-danger">مسح</button></form></div><div style="height:300px;overflow-y:auto;"><table class="table table-striped table-hover" style="font-size:0.9rem;"><thead class="table-light sticky-top"><tr><th>الوقت</th><th>المستخدم</th><th>الحدث</th><th>التفاصيل</th></tr></thead><tbody>{% for log in logs %}<tr class="{% if 'مخالفة' in log.action %}table-danger{% elif 'ناجح' in log.action %}table-success{% endif %}"><td dir="ltr" class="text-end text-muted">{{ log.time }}</td><td><strong>{{ log.user }}</strong></td><td>{{ log.action }}</td><td>{{ log.details }}</td></tr>{% else %}<tr><td colspan="4" class="text-center text-muted">لا توجد أحداث.</td></tr>{% endfor %}</tbody></table></div></div></div></div>
    """
    scripts = """
    <script>
        function toggleAllCheckboxes(source){var cbs=document.querySelectorAll('.user-checkbox');for(var cb of cbs)cb.checked=source.checked;}
        function toggleAll(btn){var cbs=document.querySelectorAll('.user-checkbox');var allChecked=true;for(var cb of cbs)if(!cb.checked)allChecked=false;for(var cb of cbs)cb.checked=!allChecked;document.getElementById('selectAll').checked=!allChecked;}
        function showUserDetails(username){var modal=new bootstrap.Modal(document.getElementById('userDetailsModal'));document.getElementById('userDetailsContent').innerHTML='<div class="text-center"><i class="fa-solid fa-spinner fa-spin"></i> جاري التحميل...</div>';modal.show();fetch('/admin/user-details/'+username).then(r=>r.text()).then(html=>{document.getElementById('userDetailsContent').innerHTML=html;});}
        function selectAllProvince(prov){var cbs=document.querySelectorAll('.vip-checkbox[data-province="'+prov+'"]');var all=true;cbs.forEach(function(cb){if(!cb.checked)all=false;});cbs.forEach(function(cb){cb.checked=!all;});}
        function selectAllVip(check){document.querySelectorAll('.vip-checkbox').forEach(function(cb){cb.checked=check;});}
        function openVipModal(username){var modal=new bootstrap.Modal(document.getElementById('vipModal'));document.getElementById('vipModalBody').innerHTML='<div class="text-center"><i class="fa-solid fa-spinner fa-spin"></i> جاري التحميل...</div>';modal.show();fetch('/admin/user-vip-whitelist/'+username).then(r=>r.text()).then(html=>{document.getElementById('vipModalBody').innerHTML=html;});}
    </script>
    """
    return render_page(template, {'db':db,'config':config,'logs':logs,'booking_records':booking_records,'user_sessions_counts':user_sessions_counts,'open_msgs_count':open_msgs_count,'vip_offices_list':vip_offices_list,'provinces_offices':provinces_offices,'PROVINCES_MAP':PROVINCES_MAP}, scripts_str=scripts)

@app.route('/admin/user-details/<name>')
def admin_user_details(name):
    if session.get('role')!='admin': return "غير مصرح",403
    db = load_json(DB_PATH,{})
    if name not in db: return "غير موجود",404
    user_data = db[name]
    session_file = os.path.join(BASE_DIR, f"sessions_{name}.json")
    sessions_data = load_json(session_file, {})
    proxies_db = load_json(PROXIES_DB_PATH,{})
    proxy_info = proxies_db.get(name,{})
    records = load_json(BOOKING_RECORDS_PATH,[])
    user_bookings = [r for r in records if r.get('username')==name]
    booking_rows = ""
    if user_bookings:
        for b in user_bookings:
            phone = b.get('phone',''); office = b.get('office_name',''); date = b.get('booking_date',''); timestamp = b.get('timestamp','')
            citizen_name = ''
            if phone in sessions_data: payload = sessions_data[phone].get('payload',{}); citizen_name = f"{payload.get('citizen_name','')} {payload.get('citizen_surname','')}".strip()
            booking_rows += f"<tr><td>{phone}</td><td>{citizen_name or 'بدون'}</td><td>{office}</td><td>{date}</td><td>{timestamp}</td></tr>"
    else: booking_rows = '<tr><td colspan="5" class="text-center text-muted">لا توجد حجوزات</td></tr>'
    persistent_sessions = load_persistent_sessions()
    active_sessions = [sid for sid, data in persistent_sessions.items() if data.get('username')==name]
    html = f"""<div><h5><i class="fa-solid fa-user"></i> {name}</h5><table class="table table-bordered"><tr><th>الدور</th><td>{user_data.get('role')}</td></tr><tr><th>محظور</th><td><span class="badge {'bg-danger' if user_data.get('banned') else 'bg-success'}">{'نعم' if user_data.get('banned') else 'لا'}</span></td></tr><tr><th>آخر دخول</th><td>{user_data.get('last_login','غير متوفر')}</td></tr><tr><th>عدد الحجوزات</th><td>{len(user_bookings)}</td></tr><tr><th>الجهاز</th><td style="font-size:11px;">{user_data.get('device_token','غير مرتبط')}</td></tr><tr><th>الجلسات النشطة</th><td>{'نعم ('+str(len(active_sessions))+')' if active_sessions else 'لا'}</td></tr><tr><th>البروكسي</th><td>{'مفعل: '+proxy_info.get('proxy_url','') if proxy_info.get('enabled') else 'غير مفعل'}</td></tr><tr><th>عدد الجلسات</th><td>{len(sessions_data)}</td></tr></table><h6>أرقام الجلسات:</h6><ul>{''.join(f'<li>{phone} - {sessions_data[phone].get("payload",{}).get("citizen_name","بدون اسم")}</li>' for phone in sessions_data)}</ul><h6>الحجوزات:</h6><div style="max-height:300px;overflow-y:auto;"><table class="table table-striped"><thead><tr><th>الجلسة</th><th>المواطن</th><th>الدائرة</th><th>تاريخ الحجز</th><th>وقت التنفيذ</th></tr></thead><tbody>{booking_rows}</tbody></table></div></div>"""
    return html

@app.route('/admin/user-vip-whitelist/<name>')
def admin_user_vip_whitelist(name):
    if session.get('role') != 'admin': return "غير مصرح", 403
    db = load_json(DB_PATH, {})
    if name not in db: return "المستخدم غير موجود", 404
    user_whitelist = db[name].get('vip_offices_whitelist', [])
    vip_offices_list = load_json(VIP_OFFICES_PATH, [])
    provinces_offices = {}
    for okey in vip_offices_list:
        if okey in OFFICES:
            prov = OFFICES[okey]['province']
            if prov not in provinces_offices: provinces_offices[prov] = []
            provinces_offices[prov].append((okey, OFFICES[okey]['name']))
    html = """
    <form id="vipWhitelistForm" onsubmit="submitVipWhitelist(event, '""" + name + """')">
        <div class="mb-2"><strong>المستخدم: """ + name + """</strong></div>
        {% if not vip_offices_list %}<p class="text-muted">لا توجد مكاتب مميزة حالياً. قم بإضافة مكاتب VIP من القائمة أولاً.</p>{% endif %}
        {% for prov, offices in provinces_offices.items() %}
        <div class="mb-3"><div class="d-flex justify-content-between align-items-center"><strong>{{ PROVINCES_MAP.get(prov, prov) }}</strong><button type="button" class="btn btn-sm btn-outline-secondary" onclick="selectAllProvinceModal('{{ prov }}')">تحديد الكل</button></div>
        {% for okey, oname in offices %}<div class="form-check"><input class="form-check-input whitelist-checkbox" type="checkbox" name="offices" value="{{ okey }}" id="wl_{{ okey }}" {% if okey in user_whitelist %}checked{% endif %} data-province="{{ prov }}"><label for="wl_{{ okey }}">{{ oname }}</label></div>{% endfor %}</div>
        {% endfor %}
        <div class="d-flex gap-2 mb-2"><button type="button" class="btn btn-sm btn-outline-primary" onclick="selectAllWhitelist(true)">تحديد الكل</button><button type="button" class="btn btn-sm btn-outline-danger" onclick="selectAllWhitelist(false)">إلغاء الكل</button></div>
        <button type="submit" class="btn btn-gradient">حفظ الصلاحيات</button>
    </form>
    <script>
        function selectAllProvinceModal(prov){
            var cbs = document.querySelectorAll('.whitelist-checkbox[data-province="'+prov+'"]');
            var allChecked = true;
            cbs.forEach(function(cb){ if(!cb.checked) allChecked = false; });
            cbs.forEach(function(cb){ cb.checked = !allChecked; });
        }
        function selectAllWhitelist(check){
            document.querySelectorAll('.whitelist-checkbox').forEach(function(cb){ cb.checked = check; });
        }
        function submitVipWhitelist(event, username){
            event.preventDefault();
            var checkboxes = document.querySelectorAll('.whitelist-checkbox:checked');
            var selected = Array.from(checkboxes).map(cb => cb.value);
            var xhr = new XMLHttpRequest();
            xhr.open('POST', '/admin/update-user-vip-whitelist', true);
            xhr.setRequestHeader('Content-Type', 'application/json');
            xhr.onload = function() {
                if (xhr.status === 200) {
                    var data = JSON.parse(xhr.responseText);
                    if (data.success) {
                        alert('تم حفظ الصلاحيات بنجاح');
                        location.reload();
                    } else {
                        alert('فشل الحفظ: ' + (data.error || 'خطأ غير معروف'));
                    }
                } else {
                    alert('فشل الاتصال بالخادم');
                }
            };
            xhr.onerror = function() {
                alert('خطأ في الشبكة');
            };
            xhr.send(JSON.stringify({username: username, offices: selected}));
        }
    </script>
    """
    return render_template_string(html, user_whitelist=user_whitelist, vip_offices_list=vip_offices_list, provinces_offices=provinces_offices, PROVINCES_MAP=PROVINCES_MAP)

@app.route('/admin/update-user-vip-whitelist', methods=['POST'])
def update_user_vip_whitelist():
    if session.get('role') != 'admin': return jsonify({"success":False,"error":"غير مصرح"}),403
    data = request.get_json(force=True, silent=True)
    if not data:
        return jsonify({"success":False,"error":"بيانات غير صالحة"})
    username = data.get('username')
    offices = data.get('offices',[])
    if not username: return jsonify({"success":False,"error":"اسم المستخدم مطلوب"})
    db = load_json(DB_PATH,{})
    if username not in db: return jsonify({"success":False,"error":"المستخدم غير موجود"})
    db[username]['vip_offices_whitelist'] = offices
    save_json(DB_PATH, db)
    log_activity(session['username'],"تحديث صلاحيات VIP",f"المستخدم {username} - {len(offices)} مكتب")
    return jsonify({"success":True})

@app.route('/admin/delete-user/<name>')
def admin_delete_user(name):
    if session.get('role')!='admin': return "غير مصرح",403
    db = load_json(DB_PATH,{})
    if name in db and name!='admin':
        del db[name]; save_json(DB_PATH,db)
        session_file = os.path.join(BASE_DIR, f"sessions_{name}.json")
        if os.path.exists(session_file): os.remove(session_file)
        flash(f"\u2705 تم حذف المستخدم {name}","success")
    return redirect(url_for('admin_panel'))

@app.route('/admin/toggle-ban/<name>')
def toggle_ban(name):
    if session.get('role')!='admin': return "غير مسموح",403
    db = load_json(DB_PATH,{})
    if name in db and name!="admin": db[name]["banned"]=not db[name]["banned"]; save_json(DB_PATH,db); flash(f"\U0001F504 تم تغيير حالة حساب {name}","info")
    return redirect(url_for('admin_panel'))

@app.route('/admin/toggle-vip/<name>')
def toggle_vip(name):
    # تم تعطيل هذه الصلاحية نهائياً واستبدالها بالقائمة البيضاء
    flash("صلاحية VIP الشاملة لم تعد مدعومة. استخدم القائمة البيضاء بدلاً عنها.", "warning")
    return redirect(url_for('admin_panel'))
@app.route('/admin/change-password', methods=['POST'])
def admin_change_password():
    if session.get('role') != 'admin':
        flash("غير مصرح", "error")
        return redirect(url_for('admin_panel'))
    new_password = request.form.get('new_password', '').strip()
    if not new_password:
        flash("الرجاء إدخال كلمة مرور جديدة", "error")
        return redirect(url_for('admin_panel'))
    db = load_json(DB_PATH, {})
    db['admin']['password'] = new_password
    save_json(DB_PATH, db)
    log_activity(session['username'], "تغيير كلمة المرور", "تم تغيير كلمة مرور الأدمن")
    flash("✅ تم تغيير كلمة المرور بنجاح", "success")
    return redirect(url_for('admin_panel'))
@app.route('/admin/reset-device/<name>')
def admin_reset_device(name):
    if session.get('role')!='admin': return "غير مسموح",403
    db = load_json(DB_PATH,{})
    if name in db and name!="admin": db[name]["device_token"]=None; save_json(DB_PATH,db); flash(f"\U0001F501 تم إعادة تعيين ارتباط الجهاز للحساب {name}","success")
    return redirect(url_for('admin_panel'))

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=2000)

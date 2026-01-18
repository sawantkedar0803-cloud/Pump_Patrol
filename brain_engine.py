from transformers import pipeline
import pandas as pd
import time
import os
import json
import datetime
import yfinance as yf
import re
import csv
import requests
import google.generativeai as genai

print("🧠 LOADING NEURAL NETWORK (FinBERT)...")
classifier = pipeline("text-classification", model="ProsusAI/finbert")

# --- GEMINI API SETUP ---
GEMINI_API_KEY = "Enter API key"
try:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-pro')
    print("✨ GEMINI AI ACTIVE: CONNECTED")
except Exception as e:
    print(f"⚠️ GEMINI CONNECTION FAILED: {e}")

# File Paths
CSV_FILE = 'data/telegram_log.csv'
JSON_FILE = 'data/dashboard_data.json'
LOOKER_FILE = 'data/looker_feed.csv'

# --- DYNAMIC TARGET TRACKING ---
# Default Start
current_ticker = "IDEA.NS"
current_stock_name = "VODAFONE IDEA (VI)"

# Fallback/Manual Database (Still useful for speed/offline fallback)
STOCK_DB = {
    "vodafone": ("IDEA.NS", "VODAFONE IDEA (VI)"),
    "idea": ("IDEA.NS", "VODAFONE IDEA (VI)"),
    "vi": ("IDEA.NS", "VODAFONE IDEA (VI)"),
    "yes bank": ("YESBANK.NS", "YES BANK"),
    "yesbank": ("YESBANK.NS", "YES BANK"),
    "suzlon": ("SUZLON.NS", "SUZLON ENERGY"),
    "rcom": ("RCOM.NS", "RELIANCE COMM"),
    "zomato": ("ZOMATO.NS", "ZOMATO LTD"),
    "paytm": ("PAYTM.NS", "PAYTM (ONE97)"),
    "tata power": ("TATAPOWER.NS", "TATA POWER"),
    "adani": ("ADANIENT.NS", "ADANI ENTERPRISES"),
    "bhel": ("BHEL.NS", "BHEL")
}

if not os.path.exists(LOOKER_FILE):
    with open(LOOKER_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(
            ['Timestamp', 'Hype_Score', 'Risk_Status', 'Detected_Option', 'Message_Volume', 'Market_Volume'])

print(f"✅ BRAIN ENGINE ACTIVE. Initial Target: {current_ticker}")
SCAM_KEYWORDS = ["rocket", "blast", "moon", "circuit", "vodafone", "vi", "multibagger", "jackpot", "pump", "skyrocket"]

if not os.path.exists(JSON_FILE):
    with open(JSON_FILE, 'w') as f:
        json.dump({
            "hype_score": 10,
            "status": "SAFE",
            "price": "Rs 7.45",
            "options_watch": "None",
            "admin_id": "Unknown",
            "volume": "1,00,000",
            "report_time": "",
            "stock_name": current_stock_name
        }, f)

last_read_count = 0
if os.path.exists(CSV_FILE):
    try:
        df_init = pd.read_csv(CSV_FILE)
        last_read_count = len(df_init)
        print(f"ℹ️  System Initialized. Ignoring {last_read_count} historical messages.")
    except:
        pass


def detect_options(text):
    pattern_std = r"\b(\d{3,5})\s*(CE|PE|CALL|PUT)\b"
    matches_std = re.findall(pattern_std, text, re.IGNORECASE)
    pattern_idx = r"\b(NIFTY|BANKNIFTY)\s*(\d{4,5})\b"
    matches_idx = re.findall(pattern_idx, text, re.IGNORECASE)
    if matches_std: return f"{matches_std[0][0]} {matches_std[0][1].upper()}"
    if matches_idx: return f"{matches_idx[0][0].upper()} {matches_idx[0][1]}"
    return None


def ask_gemini_for_stock(text):
    """
    Uses Gemini AI to detect stock names in ANY language.
    Returns: (Ticker, Name) or (None, None)
    """
    try:
        # Prompt Engineering for strict JSON-like output
        prompt = f"""
        Analyze this message for stock market manipulation intent: "{text}"
        If a specific Indian stock/company is mentioned as a target for buying/pumping, return ONLY its Yahoo Finance Ticker symbol (NSE) and Company Name separated by a pipe symbol |. 
        If no specific stock is found, return "NULL".

        Examples:
        "Yes bank ka stock uthalo" -> YESBANK.NS|YES BANK
        "Buy Tata Power now" -> TATAPOWER.NS|TATA POWER
        "Market is going up" -> NULL
        "Monotype India Ltd is the next multibagger" -> MONOT.BO|MONOTYPE INDIA
        """
        response = model.generate_content(prompt)
        result = response.text.strip()

        if "NULL" in result or "|" not in result:
            return None, None

        parts = result.split('|')
        if len(parts) == 2:
            ticker = parts[0].strip()
            name = parts[1].strip()
            # Basic validation to ensure it looks like a ticker
            if ".NS" in ticker or ".BO" in ticker:
                return ticker, name
        return None, None
    except Exception as e:
        # print(f"Gemini Analysis Failed: {e}") # Optional logging
        return None, None


def detect_stock_switch(text):
    """
    Hybrid Detection:
    1. Checks fast local DB first (for speed).
    2. If not found, asks Gemini AI (for flexibility/multilingual).
    """
    text_lower = text.lower()

    # 1. Local DB Check
    for key, (ticker, name) in STOCK_DB.items():
        if key in text_lower:
            return ticker, name

    # 2. AI Check (Gemini)
    ai_ticker, ai_name = ask_gemini_for_stock(text)
    if ai_ticker:
        return ai_ticker, ai_name

    return None, None


def get_market_data(ticker):
    try:
        stock = yf.Ticker(ticker)
        price = stock.fast_info['last_price']
        hist = stock.history(period="5d")
        if not hist.empty:
            avg_vol = hist['Volume'].mean()
            current_vol = hist['Volume'].iloc[-1]
        else:
            avg_vol = 1000000;
            current_vol = 0
        return price, current_vol, avg_vol
    except:
        return 7.85, 0, 1000000


alert_expiry_time = 0
last_report_sent_time = ""

while True:
    try:
        current_price, market_vol, avg_vol = get_market_data(current_ticker)
        price_str = f"Rs {current_price:.2f}"
        vol_str = f"{int(market_vol):,}"

        current_hype_score = 10
        status = "SAFE"
        detected_option = "None"
        detected_admin_id = "Unknown"
        msg_volume = 0

        if os.path.exists(CSV_FILE):
            try:
                df = pd.read_csv(CSV_FILE)
                msg_volume = len(df)

                # TASK A: BACKGROUND
                if not df.empty:
                    recent_data = df.tail(20)
                    for index, row in recent_data.iterrows():
                        msg = str(row['Message Text']).lower()
                        for word in SCAM_KEYWORDS:
                            if word in msg:
                                current_hype_score = max(current_hype_score, 70)
                                if 'Sender ID' in row: detected_admin_id = str(row['Sender ID'])
                                break
                        opt = detect_options(msg)
                        if opt:
                            detected_option = opt
                            current_hype_score = max(current_hype_score, 60)
                            if 'Sender ID' in row: detected_admin_id = str(row['Sender ID'])
                        if current_hype_score < 60:
                            try:
                                result = classifier(str(row['Message Text']))[0]
                                if result['label'] == 'positive':
                                    current_hype_score = max(current_hype_score, min(int(result['score'] * 100), 60))
                            except:
                                pass

                # TASK B: NEW MESSAGE ALERTS & SWITCHING
                if len(df) > last_read_count:
                    new_messages = df.iloc[last_read_count:]
                    for index, row in new_messages.iterrows():
                        new_msg = str(row['Message Text']).lower()

                        # Robust Sender ID check
                        if 'Sender ID' in row:
                            sender = str(row['Sender ID'])
                        else:
                            sender = "Unknown"

                        trigger_cyber_cell = False

                        # 1. Check for Stock Switch (Now with Gemini AI)
                        new_ticker_found, new_name_found = detect_stock_switch(new_msg)
                        if new_ticker_found and new_ticker_found != current_ticker:
                            current_ticker = new_ticker_found
                            current_stock_name = new_name_found
                            print(f"🔄 TARGET SWITCHED (AI/DB): {current_stock_name} ({current_ticker})")

                        # 2. Check Scam Keywords
                        for word in SCAM_KEYWORDS:
                            if word in new_msg:
                                print(f"🚨 ALERT: '{word}' (ID: {sender})")
                                current_hype_score = 95
                                trigger_cyber_cell = True
                                alert_expiry_time = time.time() + 10
                                break

                        # 3. Check Options
                        new_opt = detect_options(new_msg)
                        if new_opt:
                            print(f"⚠️ OPTION ALERT: '{new_opt}' (ID: {sender})")
                            trigger_cyber_cell = True
                            current_hype_score = 90
                            alert_expiry_time = time.time() + 10

                        if trigger_cyber_cell:
                            print(f"👮 DISPATCHING REPORT TO SEBI/CYBER CELL...")
                            try:
                                res = requests.get("http://127.0.0.1:5000/api/trigger_cyber_cell")
                                if res.status_code == 200:
                                    last_report_sent_time = res.json().get('time', '')
                            except:
                                pass

                    last_read_count = len(df)

                # TASK C: HOLD STATE
                if time.time() < alert_expiry_time:
                    current_hype_score = max(current_hype_score, 95)

                # TRAP LOGIC
                if current_hype_score > 80:
                    status = "TRAP DETECTED" if market_vol < avg_vol else "CRITICAL"
                elif current_hype_score > 50:
                    status = "RISK"

            except Exception as e:
                print(f"Read Error: {e}")

        # SAVE TO JSON
        with open(JSON_FILE, 'w') as f:
            json.dump({
                "hype_score": current_hype_score,
                "status": status,
                "price": price_str,
                "volume": vol_str,
                "options_watch": detected_option,
                "admin_id": detected_admin_id,
                "report_time": last_report_sent_time,
                "stock_name": current_stock_name
            }, f)

        with open(LOOKER_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(
                [datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), current_hype_score, status, detected_option,
                 msg_volume, market_vol])

        time.sleep(2)

    except Exception as e:
        print(f"Loop Error: {e}")
        time.sleep(2)
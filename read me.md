🚀 PUMP-PATROL: AI-Powered "Pre-Crime" Market Surveillance

Pump-Patrol is a real-time surveillance system designed to detect coordinated stock market manipulation (Pump & Dump schemes) and derivatives (Options) fraud before they happen. Unlike traditional systems that react to price crashes, Pump-Patrol analyzes intent inside encrypted chat groups using AI.

🏗️ Project Architecture

The system consists of four independent modules running in parallel:

1. 👂 The Spy Engine (spy_engin.py)

Role: The "Ears" of the system.

Function: Connects to the Telegram API using Telethon. It sits inside high-risk trading groups, listening to messages in real-time.

Output: Logs raw data to data/telegram_log.csv.

2. 🧠 The Brain Engine (brain_engin.py)

Role: The "Intelligence" (AI).

Function: * Reads the live CSV stream.

Uses FinBERT (Financial BERT) to analyze sentiment.

Options Defender: Uses Regex to detect specific Strike Prices (e.g., "18500 CE") to prevent Gamma Squeezes.

Pre-Crime Logic: Scans for keywords like "Rocket", "Blast", "Skyrocket".

Output: Generates a real-time Hype Score and Risk Status, saved to data/dashboard_data.json and data/looker_feed.csv.

3. 🖥️ The War Room Server (dashboard_server.py)

Role: The "Face" (Backend).

Function: A Flask web server that acts as a bridge between the data files and the frontend.

API Endpoints:

/api/live_data: Feeds the frontend with JSON stats.

/api/generate_report: Triggers the evidence generator.

/api/looker_download: Exports data for Google Looker Studio.

4. 📄 Evidence Generator (evidence_gen.py)

Role: The "Lawyer".

Function: Automatically compiles a forensic PDF report containing timestamps, suspect messages, and risk scores. This report is "Court Ready" for regulators like SEBI.

🛠️ Tech Stack

Language: Python 3.9+

AI/ML: Hugging Face Transformers (FinBERT), PyTorch.

Web Framework: Flask.

Frontend: HTML5, TailwindCSS, Chart.js, Vis.js (Network Graph).

Data Source: Telethon (Telegram API), yfinance (Live Stock Prices).

Visualization: Google Looker Studio (via CSV feed).

🚀 How to Run

Install Dependencies:

pip install flask flask-cors pandas transformers torch telethon fpdf yfinance python-dotenv


Configure Environment:
Create a .env file with your Telegram credentials:

API_ID=your_api_id
API_HASH=your_api_hash
PHONE_NUMBER=your_phone_number

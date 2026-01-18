import os
import csv
import datetime
from telethon import TelegramClient, events
from dotenv import load_dotenv

load_dotenv()
api_id = os.getenv('API_ID')
api_hash = os.getenv('API_HASH')
phone = os.getenv('PHONE_NUMBER')
session_name = 'pump_patrol_session'

if not os.path.exists('data'):
    os.makedirs('data')

LOG_FILE = 'data/telegram_log.csv'
if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Timestamp', 'Sender ID', 'Group Name', 'Message Text'])

print("🚀 SPY ENGINE STARTING...")
client = TelegramClient(session_name, api_id, api_hash)


@client.on(events.NewMessage)
async def my_event_handler(event):
    sender = await event.get_sender()
    chat = await event.get_chat()

    sender_id = sender.id if sender else "Unknown"
    chat_title = chat.title if hasattr(chat, 'title') else "Private"
    text = event.text
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print(f"[{timestamp}] {chat_title}: {text}")

    with open(LOG_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, sender_id, chat_title, text])


client.start(phone)
print("✅ LISTENING FOR MESSAGES...")
client.run_until_disconnected()
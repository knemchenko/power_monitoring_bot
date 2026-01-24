import subprocess
import platform
import json
import os
import csv
from datetime import datetime
from telebot import TeleBot
import logging
import time
from typing import Union, Tuple
from dotenv import load_dotenv
import tinytuya

# Load environment variables
load_dotenv()

# Configure logging
try:
    import systemd.journal
    journal_handler = systemd.journal.JournalHandler()
    journal_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    logging.getLogger().addHandler(journal_handler)
    logging.getLogger().setLevel(logging.INFO)
except ImportError:
    logging.basicConfig(
        filename='bot.log',
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

# --- CONFIGURATION ---
TUYA_ID = os.getenv("TUYA_ID")
TUYA_IP = os.getenv("TUYA_IP")
TUYA_KEY = os.getenv("TUYA_KEY")
try:
    TUYA_VERSION = float(os.getenv("TUYA_VERSION", "3.3"))
except ValueError:
    TUYA_VERSION = 3.3

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_GROUP_ID = int(os.getenv("TELEGRAM_GROUP_ID"))
STATUS_FILE = "power_status.json"
LOG_DIR = "logs" 

# --- НАЛАШТУВАННЯ ЗОН ТА БУФЕРА ---
ZONE_LIMIT_LOW = 207   # Межа між "Увага (низ)" та "Норма"
ZONE_LIMIT_HIGH = 253  # Межа між "Норма" та "Увага (верх)"
HYSTERESIS_BUFFER = 5  # Буфер у Вольтах (щоб не "блимало" на кордоні)

# Створюємо папку для логів, якщо немає
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

bot = TeleBot(token=TELEGRAM_TOKEN)

# --- HELPER FUNCTIONS ---

def get_voltage_zone(voltage: int) -> str:
    """Визначає зону безпеки напруги"""
    if voltage < 190:
        return "crit_low"
    elif 190 <= voltage < ZONE_LIMIT_LOW:
        return "warn_low"
    elif ZONE_LIMIT_LOW <= voltage <= ZONE_LIMIT_HIGH:
        return "normal"
    elif ZONE_LIMIT_HIGH < voltage <= 260:
        return "warn_high"
    else: # > 260
        return "crit_high"

def send_telegram_message(message: str, silent: bool = False) -> None:
    logging.info(f"Sending msg (Silent: {silent})")
    try:
        bot.send_message(chat_id=TELEGRAM_GROUP_ID, text=message, disable_notification=silent)
    except Exception as e:
        logging.error(f"TG Error: {e}")

def format_time_difference(minutes: int) -> str:
    hours, minutes = divmod(minutes, 60)
    return f"{int(hours)} год {int(minutes)} хв"

def format_message(current_status: int, time_difference: Union[int, float], voltage: int = 0) -> str:
    time_msg = f"Попередній стан тривав {format_time_difference(time_difference)}."
    if current_status == 1:
        return f"🟢 Вуху! Світло з'явилось!\n⚡️Напруга: {voltage}В\n{time_msg}"
    else:
        return f"🔴 Сумні новини, світло зникло (((\n{time_msg}"

def load_json(file_path: str, default_data: dict) -> dict:
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r') as file: return json.load(file)
        except: return default_data
    return default_data

def save_json(file_path: str, data: dict) -> None:
    with open(file_path, 'w') as file: json.dump(data, file)

# --- CSV LOGGING ---
def log_to_csv(status: int, voltage: int):
    """Пише поточний стан у файл logs/YYYY-MM-DD.csv"""
    today_str = datetime.now().strftime("%Y-%m-%d")
    filename = os.path.join(LOG_DIR, f"{today_str}.csv")

    file_exists = os.path.exists(filename)

    with open(filename, 'a', newline='') as csvfile:
        fieldnames = ['timestamp', 'status', 'voltage']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'status': status,
            'voltage': voltage
        })

# --- TUYA CONNECTION ---
def get_tuya_metrics() -> Tuple[int, int]:
    """
    Returns (status, voltage).
    status: 1 (On), 0 (Off)
    """
    MAX_RETRIES = 3
    RETRY_DELAY = 2 
    SOCKET_TIMEOUT = 5 

    for attempt in range(MAX_RETRIES):
        try:
            d = tinytuya.OutletDevice(TUYA_ID, TUYA_IP, TUYA_KEY)
            d.set_version(TUYA_VERSION)
            d.set_socketPersistent(False)
            d.set_socketTimeout(SOCKET_TIMEOUT)

            data = d.status()

            if 'dps' in data:
                voltage = int(round(float(data['dps'].get('20', 0)) / 10.0))
                if attempt > 0:
                    logging.info(f"Tuya connected on attempt {attempt + 1}/{MAX_RETRIES}")
                return 1, voltage

            elif 'Error' in data:
                logging.warning(f"Tuya Error (Attempt {attempt + 1}): {data['Error']}")

        except Exception as e:
            logging.warning(f"Tuya connection failed (Attempt {attempt + 1}/{MAX_RETRIES}): {e}")

        if attempt < MAX_RETRIES - 1:
            time.sleep(RETRY_DELAY)

    logging.info("Tuya unreachable after all attempts. Assuming POWER OFF.")
    return 0, 0

# --- MAIN LOGIC ---
def process_status_change(current_status: int, current_voltage: int, last_status_data: dict) -> None:
    last_status = last_status_data.get('status', 0)
    last_voltage = int(last_status_data.get('voltage', 0))
    last_time = last_status_data['time']

    last_time_dt = datetime.strptime(last_time, "%Y-%m-%d %H:%M:%S")
    current_time_dt = datetime.now()
    time_difference = (current_time_dt - last_time_dt).total_seconds() / 60

    # 1. Логіка Ввімкнення/Вимкнення світла
    if current_status != last_status:
        logging.info(f'Status changed: {last_status} -> {current_status}')
        msg = format_message(current_status, time_difference, current_voltage)
        send_telegram_message(msg)
        save_json(STATUS_FILE, {'status': current_status, 'voltage': current_voltage, 'time': current_time_dt.strftime("%Y-%m-%d %H:%M:%S")})

    # 2. Логіка Зміни Зон Напруги (Тільки якщо світло є)
    elif current_status == 1:
        current_zone = get_voltage_zone(current_voltage)
        last_zone = get_voltage_zone(last_voltage)

        # Пишемо тільки якщо змінилася КОЛЬОРОВА ЗОНА
        if current_zone != last_zone:
            
            # --- ФІЛЬТР БРЯЗКОТУ (HYSTERESIS) ---
            # Якщо зміна відбувається між "Норма" і "Увага", перевіряємо глибину зміни.
            # Якщо зміна незначна (менше буфера), ми ігноруємо її і НЕ оновлюємо статус,
            # ніби ми все ще в старій зоні.
            
            # А) Вихід з НОРМИ вниз (207В)
            if last_zone == "normal" and current_zone == "warn_low":
                # Щоб спрацювало, напруга має впасти нижче (207 - 5) = 202В
                if current_voltage > (ZONE_LIMIT_LOW - HYSTERESIS_BUFFER):
                    logging.info(f"Hysteresis suppression: {current_voltage}V is close to {ZONE_LIMIT_LOW}V border")
                    return # Ігноруємо (не пишемо в чат, не оновлюємо JSON)

            # Б) Повернення в НОРМУ знизу (207В)
            elif last_zone == "warn_low" and current_zone == "normal":
                # Щоб спрацювало, напруга має піднятись вище (207 + 5) = 212В
                if current_voltage < (ZONE_LIMIT_LOW + HYSTERESIS_BUFFER):
                    logging.info(f"Hysteresis suppression: {current_voltage}V is close to {ZONE_LIMIT_LOW}V border")
                    return

            # В) Вихід з НОРМИ вверх (253В)
            elif last_zone == "normal" and current_zone == "warn_high":
                # Має піднятись вище (253 + 5) = 258В
                if current_voltage < (ZONE_LIMIT_HIGH + HYSTERESIS_BUFFER):
                    return

            # Г) Повернення в НОРМУ зверху (253В)
            elif last_zone == "warn_high" and current_zone == "normal":
                # Має впасти нижче (253 - 5) = 248В
                if current_voltage > (ZONE_LIMIT_HIGH - HYSTERESIS_BUFFER):
                    return

            # --- ФОРМУВАННЯ ПОВІДОМЛЕННЯ ---
            # Якщо ми дійшли сюди, значить зміна значна або це перехід у КРИТИЧНУ зону

            emoji = ""
            status_text = ""

            if current_zone == "crit_low":
                emoji = "🕯️"
                status_text = "Критично низька напруга!"
            elif current_zone == "warn_low":
                emoji = "📉"
                status_text = "Напруга просіла (нижня межа)"
            elif current_zone == "normal":
                emoji = "✅"
                status_text = "Напруга в нормі"
            elif current_zone == "warn_high":
                emoji = "📈"
                status_text = "Напруга завищена (верхня межа)"
            elif current_zone == "crit_high":
                emoji = "🚨"
                status_text = "КРИТИЧНО ВИСОКА напруга!"

            msg = (
                f"{emoji} {status_text}\n"
                f"⚡️ Зміна: {last_voltage}В -> {current_voltage}В"
            )
            
            send_telegram_message(msg, silent=True)
            
            # Оновлюємо збережену напругу тільки якщо ми дійсно сповістили про зміну
            save_json(STATUS_FILE, {'status': current_status, 'voltage': current_voltage, 'time': last_time})

def main() -> None:
    # 1. Отримуємо метрики
    status, voltage = get_tuya_metrics()

    # 2. ПИШЕМО ЛОГ (Пишемо завжди "сирі" дані для графіка, незалежно від фільтрів бота)
    log_to_csv(status, voltage)

    # 3. Обробляємо сповіщення
    default_state = {'status': status, 'voltage': voltage, 'time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    last_status_data = load_json(STATUS_FILE, default_state)
    process_status_change(status, voltage, last_status_data)

if __name__ == "__main__":
    main()

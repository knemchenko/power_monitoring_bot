import subprocess
import platform
import json
import os
from datetime import datetime
from telebot import TeleBot
import logging
import time
from typing import Union
from dotenv import load_dotenv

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


# Your Home Network
MONITORING_HOST = "192.168.1.200"
ROUTER_IP = '192.168.1.1'
EXTERNAL_IP = '8.8.8.8'

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_GROUP_ID =  int(os.getenv("TELEGRAM_GROUP_ID"))
STATUS_FILE = "power_status.json"
ROUTER_STATUS_FILE = "router_status.json"

bot = TeleBot(token=TELEGRAM_TOKEN)


def ping(host: str) -> bool:
    if 'Windows' in platform.system():
        command = ['ping', host]
    else:
        command = ['ping', '-c', '2', '-W', '1', host]

    try:
        logging.info(f"Ping succeeded for {host}")
        subprocess.check_output(command, stderr=subprocess.STDOUT, universal_newlines=True)
        return True
    except subprocess.CalledProcessError as e:
        logging.info(f"Ping failed for {host}. Exception: {e}")
        return False


def send_telegram_message(message: str) -> None:
    logging.info(f"Sending telegram msg to {TELEGRAM_GROUP_ID}")
    bot.send_message(chat_id=TELEGRAM_GROUP_ID, text=message)


def get_hour_declension(hours: int) -> str:
    if hours % 10 == 1 and hours % 100 != 11:
        return "годину"
    elif 2 <= hours % 10 <= 4 and (hours % 100 < 10 or hours % 100 >= 20):
        return "години"
    else:
        return "годин"


def get_minute_declension(minutes: int) -> str:
    if minutes % 10 == 1 and minutes % 100 != 11:
        return "хвилину"
    elif 2 <= minutes % 10 <= 4 and (minutes % 100 < 10 or minutes % 100 >= 20):
        return "хвилини"
    else:
        return "хвилин"


def get_day_declension(days: int) -> str:
    if days % 10 == 1 and days % 100 != 11:
        return "день"
    elif 2 <= days % 10 <= 4 and (days % 100 < 10 or days % 100 >= 20):
        return "дні"
    else:
        return "днів"


def format_time_difference(minutes: int) -> str:
    days, remainder = divmod(minutes, 1440)
    hours, minutes = divmod(remainder, 60)

    parts = []
    if days > 0:
        parts.append(f"{int(days)} {get_day_declension(days)}")
    if hours > 0:
        parts.append(f"{int(hours)} {get_hour_declension(hours)}")
    if minutes > 0:
        parts.append(f"{int(minutes)} {get_minute_declension(minutes)}")

    return " ".join(parts)


def format_message(current_status: int, time_difference: Union[int,float]) -> str:
    time_msg = f"Попередній стан тривав {format_time_difference(time_difference)}."

    if current_status == 1:
        status_msg = f"🟢 Вуху! Світло з'явилось!"
    else:
        status_msg = f"🔴 Сумні новини, світло зникло ((("

    return status_msg + '\n' + time_msg


def load_json(file_path: str, default_data: dict) -> dict:
    if os.path.exists(file_path):
        with open(file_path, 'r') as file:
            return json.load(file)
    return default_data


def save_json(file_path: str, data: dict) -> None:
    with open(file_path, 'w') as file:
        json.dump(data, file)


def monitor_router() -> bool:
    router_status_data = load_json(ROUTER_STATUS_FILE, {'is_alive': False})
    is_router_alive_prev = router_status_data.get('is_alive', False)
    is_router_works = ping(ROUTER_IP)

    if is_router_works:
        if not is_router_alive_prev:
            logging.info("Router has recovered, adding delay for client recovery...")
            time.sleep(30)
            save_json(ROUTER_STATUS_FILE, {'is_alive': True})
            return False  # Indicate that delay is required
    else:
        logging.info("Router is still unreachable.")
        save_json(ROUTER_STATUS_FILE, {'is_alive': False})
        return False  # Router unreachable

    return True  # Router is reachable


def monitor_power() -> Union[int, None]:
    is_internet_present = ping(EXTERNAL_IP)
    if not is_internet_present:
        return None  # Internet is down

    is_output_ac_present = ping(MONITORING_HOST)
    return 1 if is_output_ac_present else 0


def process_status_change(current_status: int, last_status_data: dict) -> None:
    last_status = last_status_data['status']
    last_time = last_status_data['time']

    if current_status != last_status:
        last_time_dt = datetime.strptime(last_time, "%Y-%m-%d %H:%M:%S")
        current_time_dt = datetime.now()
        time_difference = (current_time_dt - last_time_dt).total_seconds() / 60

        logging.info(f'New status: {current_status}. Time difference: {time_difference}')
        message = format_message(current_status, time_difference)
        send_telegram_message(message)

        save_json(STATUS_FILE, {'status': current_status, 'time': current_time_dt.strftime("%Y-%m-%d %H:%M:%S")})
        logging.info('File status updated')


def main() -> None:
    try:
        if not monitor_router():
            return

        current_status = monitor_power()
        if current_status is None:
            return

        last_status_data = load_json(STATUS_FILE,
                                     {'status': current_status, 'time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
        process_status_change(current_status, last_status_data)
    except Exception as e:
        logging.error(f"An error occurred: {e}")


if __name__ == "__main__":
    main()

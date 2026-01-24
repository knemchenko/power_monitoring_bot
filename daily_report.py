import matplotlib
# Вказуємо бекенд для сервера
matplotlib.use('Agg') 

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import os
from datetime import datetime, timedelta
from telebot import TeleBot
from dotenv import load_dotenv
import io
import numpy as np

# Load Env
load_dotenv()

# --- КОНФІГУРАЦІЯ ---
TELEGRAM_TOKEN = str(os.getenv("TELEGRAM_BOT_TOKEN"))
TELEGRAM_GROUP_ID = int(os.getenv("TELEGRAM_GROUP_ID"))
LOG_DIR = "logs"

bot = TeleBot(token=TELEGRAM_TOKEN)

def send_error_notification(error_text):
    try:
        # Помилки все одно краще слати зі звуком, щоб ви помітили проблему
        bot.send_message(TELEGRAM_GROUP_ID, f"⚠️ Помилка генерації звіту:\n{error_text}")
    except:
        print(f"CRITICAL: {error_text}")

def generate_daily_report():
    try:
        # 1. Налаштування дати
        # ПРОДАКШН:
        yesterday = datetime.now() - timedelta(days=1)
        # ТЕСТ (розкоментуйте для перевірки за сьогодні):
#        yesterday = datetime.now() 
        
        # Скидаємо час на початок доби (00:00:00)
        report_date = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = report_date + timedelta(days=1)
        
        date_str = report_date.strftime("%d.%m.%Y") 
        file_date_str = report_date.strftime("%Y-%m-%d")
        csv_file = os.path.join(LOG_DIR, f"{file_date_str}.csv")

        if not os.path.exists(csv_file):
            print(f"No log file found for {file_date_str}")
            return

        # 2. Читаємо CSV
        df = pd.read_csv(csv_file)
        df['timestamp'] = pd.to_datetime(df['timestamp'])

        if df.empty:
            return

        # 3. Аналіз даних
        df = df.sort_values('timestamp')
        df['delta'] = df['timestamp'].diff().dt.total_seconds().fillna(0)
        
        valid_intervals = df[(df['status'] == 1) & (df['delta'] <= 120)]
        
        total_seconds = valid_intervals['delta'].sum()
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)

        # Рахуємо кількість відключень
        outages_count = df[df['status'].diff() == -1].shape[0]

        voltage_data = df[df['status'] == 1]['voltage']
        if not voltage_data.empty:
            v_min = int(voltage_data.min())
            v_max = int(voltage_data.max())
            v_avg = int(voltage_data.mean())
        else:
            v_min = v_max = v_avg = 0

        # Текст повідомлення
        caption_text = (
            f"📅 {date_str}\n"
            f"💡 Світло було {hours}год {minutes}хв\n"
            f"🌑 Відключень: {outages_count}\n"
            f"📉 Мінімальна напруга {v_min} В\n"
            f"📈 Максимальна напруга {v_max} В\n"
            f"📊 Середня напруга {v_avg} В"
        )

        # 4. Малювання графіка (BROKEN AXIS)
        fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(12, 7), dpi=120,
                                       gridspec_kw={'height_ratios': [8, 1]})
        
        plt.subplots_adjust(hspace=0.03)

        # === Жорсткі межі по часу ===
        ax1.set_xlim([report_date, end_of_day])
        
        # --- ВЕРХНІЙ ГРАФІК (160В - 290В) ---
        ax1.plot(df['timestamp'], df['voltage'], color='#2980b9', linewidth=2, label='Напруга')
        
        # Зони
        ax1.axhspan(160, 190, color='#e74c3c', alpha=0.15, label='Критично')
        ax1.axhspan(260, 290, color='#e74c3c', alpha=0.15)
        ax1.axhspan(190, 207, color='#f1c40f', alpha=0.2, label='Увага')
        ax1.axhspan(253, 260, color='#f1c40f', alpha=0.2, label='Увага') # Виправлено дубль лейблу в легенді
        ax1.axhspan(207, 253, color='#2ecc71', alpha=0.15, label='Норма')
        ax1.axhline(y=230, color='#2c3e50', linestyle='--', linewidth=1.5, alpha=0.8, label='230В')

        # Налаштування верхнього
        ax1.set_ylim(160, 290)
        ax1.set_yticks(range(160, 300, 10))
        ax1.set_ylabel("Напруга (В)", fontsize=11, fontweight='bold')
        ax1.grid(True, which='major', linestyle='-', alpha=0.5, color='#bdc3c7')
        ax1.grid(True, which='minor', axis='y', linestyle=':', alpha=0.3)
        ax1.minorticks_on()
        
        # Заголовок
        ax1.set_title(f"Статистика за {date_str}", fontsize=16, pad=15, fontweight='bold')

        ax1.spines['bottom'].set_visible(False)
        ax1.tick_params(axis='x', which='both', bottom=False, labelbottom=False)

        # --- НИЖНІЙ ГРАФІК (0В) ---
        ax2.plot(df['timestamp'], df['voltage'], color='#2980b9', linewidth=2)
        
        zero_voltage = df[df['voltage'] == 0]
        if not zero_voltage.empty:
            ax2.scatter(zero_voltage['timestamp'], zero_voltage['voltage'], color='#c0392b', s=10, alpha=0.5, label='Відключення')

        ax2.set_ylim(-2, 10)
        ax2.set_yticks([0])
        ax2.grid(True, which='major', linestyle='-', alpha=0.5, color='#bdc3c7')
        ax2.spines['top'].set_visible(False)
        
        # Формат часу
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        plt.gcf().autofmt_xdate()
        ax2.set_xlabel("Час доби", fontsize=11)

        # --- РОЗРИВ ---
        d = .015 
        kwargs = dict(transform=ax1.transAxes, color='k', clip_on=False)
        ax1.plot((-d, +d), (-d, +d), **kwargs)
        ax1.plot((1 - d, 1 + d), (-d, +d), **kwargs)

        kwargs.update(transform=ax2.transAxes)  
        ax2.plot((-d, +d), (1 - d, 1 + d), **kwargs)
        ax2.plot((1 - d, 1 + d), (1 - d, 1 + d), **kwargs)

        # --- ЛЕГЕНДА (ПРАВИЙ ВЕРХНІЙ КУТ) ---
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        by_label = dict(zip(labels1 + labels2, lines1 + lines2))
        
        ax1.legend(by_label.values(), by_label.keys(), loc='upper right', 
                   frameon=True, facecolor='white', framealpha=0.9, fontsize=9, ncol=2)
        
        ax1.yaxis.set_label_coords(-0.05, 0.4) 

        # 5. Відправка
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=120, bbox_inches='tight')
        buf.seek(0)
        
        print(f"Sending report for {date_str}...")
        
        # --- ТИХИЙ РЕЖИМ ---
        bot.send_photo(
            chat_id=TELEGRAM_GROUP_ID, 
            photo=buf, 
            caption=caption_text,
            disable_notification=True # ПОВІДОМЛЕННЯ ПРИЙДЕ БЕЗ ЗВУКУ
        )
        
        buf.close()
        plt.close()

    except Exception as e:
        import traceback
        error_msg = f"{str(e)}\n{traceback.format_exc()}"
        print(f"ERROR: {error_msg}")
        send_error_notification(error_msg)

if __name__ == "__main__":
    generate_daily_report()

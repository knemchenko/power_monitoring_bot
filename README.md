# ⚡️ Power Monitoring Bot (Tuya Edition)


This project provides a comprehensive solution for monitoring electricity availability and voltage quality in your apartment using a **Tuya Smart Plug**.

Unlike simple "ping-based" bots, this system monitors real-time voltage, filters out minor fluctuations, and generates daily graphical reports.

![Example Notifications](example.png)

## 📖 Full Tutorial / Гайд
Детальна інструкція українською мовою про те, як це налаштувати, як отримати ключі Tuya та як працює логіка:
👉 **[Читати статтю на Medium](LINK_TO_YOUR_MEDIUM_ARTICLE)**

## 🚀 Features

- **Real-time Voltage Monitoring:** Queries the smart plug directly via local API (no cloud delay).
- **Smart Alerts:** Sends notifications only when voltage changes between defined safety zones (Critical / Warning / Normal).
- **Hysteresis Logic:** Prevents spam notifications when voltage fluctuates on the border of a zone (e.g., 206V ↔ 208V).
- **Daily Reports:** Generates a visual chart (PNG) every night showing voltage dynamics and outage periods.
- **CSV Logging:** Stores detailed logs for historical analysis.

## 🏗 Infrastructure Overview

### Hardware Requirements:

1.  **Home Server**: A device running 24/7 (Raspberry Pi, Mini PC, or Laptop).
    * *Must be powered by a UPS/Inverter to stay online during outages.*
2.  **Router**: Must be powered by a UPS/Inverter to ensure internet connectivity for the server.
3.  **Monitoring Device**: A **Tuya Smart Plug** (with metering function) connected to a regular wall outlet (Mains).
    * *When power goes out, this device goes offline. When power returns, it reports voltage.*

### Software Components:

* `bot.py`: The main service. Polls the plug, handles alerts, and logs data to CSV.
* `daily_report.py`: Runs once a day (via cron/systemd) to generate and send the graph.
* `tools/tuya_test.py`: A helper script to verify connection to your plug and print current metrics.

## 📊 Voltage Zones

The bot uses standard power quality norms to classify voltage:

- 🕯️ **< 190 V** (Critical Low)
- 📉 **190 - 207 V** (Warning / Low)
- ✅ **207 - 253 V** (Normal)
- 📈 **253 - 260 V** (Warning / High)
- 🚨 **> 260 V** (Critical High)

## 🛠 Deployment

### 1. Installation

Clone the repository and install dependencies:

```bash
git clone [https://github.com/yourusername/power_monitoring_bot.git](https://github.com/yourusername/power_monitoring_bot.git)
cd power_monitoring_bot
pip3 install -r requirements.txt
```

### 2. Configuration

Create a `.env` file based on the example:

```bash
cp .env.example .env
nano .env
```

Fill in your details:

```ini
# Telegram
TELEGRAM_BOT_TOKEN=your_token
TELEGRAM_GROUP_ID=your_group_id

# Tuya Device
TUYA_ID=your_device_id
TUYA_IP=192.168.x.x
TUYA_KEY=your_local_key
TUYA_VERSION=3.5 (usually 3.3 or 3.5)
```

> **Note:** To get your `TUYA_KEY` (Local Key), follow the instructions in the [tinytuya wizard](https://github.com/jasonacox/tinytuya#wizard). You can use `python3 tools/tuya_test.py` to verify your keys before starting the bot.

### 3. Setting up Systemd Services

This project uses two systemd units: one for the always-on bot and one for the scheduled daily report.

#### A. Main Bot Service

Create `/etc/systemd/system/power-bot.service`:

```ini
[Unit]
Description=Power Monitoring Bot (Tuya)
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/power_bot
ExecStart=/usr/bin/python3 /root/power_bot/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### B. Daily Report Service & Timer

Create `/etc/systemd/system/power-report.service`:

```ini
[Unit]
Description=Generate Daily Power Report

[Service]
Type=oneshot
User=root
WorkingDirectory=/root/power_bot
ExecStart=/usr/bin/python3 /root/power_bot/daily_report.py
```

Create `/etc/systemd/system/power-report.timer` (runs daily at 00:05):

```ini
[Unit]
Description=Run Power Report Daily

[Timer]
OnCalendar=*-*-* 00:05:00
Persistent=true

[Install]
WantedBy=timers.target
```

### 4. Start Everything

Reload daemons and enable services:

```bash
sudo systemctl daemon-reload

# Start and enable the main bot
sudo systemctl enable --now power-bot.service

# Start and enable the report timer
sudo systemctl enable --now power-report.timer
```

## 🔍 Logs & Troubleshooting

Check the status of the bot:
```bash
sudo systemctl status power-bot.service
```

View live logs:
```bash
journalctl -u power-bot.service -f
```

## 📂 Project Structure

```text
.
├── bot.py                  # Main monitoring script
├── daily_report.py         # Graph generation script
├── logs/                   # CSV logs storage
├── tools/
│   └── tuya_test.py        # Connection tester
├── requirements.txt        # Python dependencies
├── .env                    # Config (git-ignored)
└── README.md
```

## Contributing

Feel free to open issues or submit pull requests to improve the project.
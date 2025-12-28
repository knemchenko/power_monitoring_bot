# Power Monitoring Bot

This project provides a Python-based monitoring bot for tracking the availability of electricity in your apartment. The bot uses a Telegram API to send notifications whenever electricity is lost or restored.

## Infrastructure Overview

The monitoring setup requires the following components:

### Devices:

- **Primary Router**: Independently powered by an inverter (e.g., EcoFlow, Bluetti) to ensure constant internet connectivity.
- **Monitoring Device**: A second router (e.g., OpenWRT device) connected to your apartment's main power system. It will disconnect from WiFi when power is lost and reconnect when power is restored.
- **Home Server**: The Python script runs on a home server located in the same subnet as the router and monitoring device.

### Monitoring Logic:

1. **Router (ROUTER\_IP)**: Connected to the independent power source, remains online during power outages.
2. **Monitoring Host (MONITORING\_HOST)**: This device is connected to the main power system. If the device becomes unreachable, it indicates a power outage.
3. **External IP Check (EXTERNAL\_IP)**: Ensures the internet connection is active.
4. **Telegram Bot**: Notifies the configured group about changes in power status.

## Deployment

### Requirements

1. **Python 3.x**
2. **Required Python Libraries**:
   - `telebot`
   - `dotenv`
   - `systemd` (optional, for logging to `journalctl`)
3. **Environment Variables**:
   - `TELEGRAM_BOT_TOKEN`: Your Telegram bot token.
   - `TELEGRAM_GROUP_ID`: The Telegram group ID for notifications.
   - `MONITORING_HOST`: The IP address of the device to monitor (defaults to `192.168.1.200`).
   - `ROUTER_IP`: The IP address of your router (defaults to `192.168.1.1`).
   - `EXTERNAL_IP`: An external IP address to check for internet connectivity (defaults to `8.8.8.8`).

### Steps to Deploy

1. Clone or copy the bot's Python script to a directory (e.g., `/path/to/your/bot`).
2. Install the required Python libraries:
   ```bash
   pip install telebot python-dotenv
   ```
3. Configure environment variables in a `.env` file:
   ```env
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   TELEGRAM_GROUP_ID=your_group_id_here
   MONITORING_HOST=192.168.1.200
   ROUTER_IP=192.168.1.1
   EXTERNAL_IP=8.8.8.8
   ```
4. Create a systemd service file:
   ```bash
   sudo nano /etc/systemd/system/power_bot.service
   ```
   Add the following content:
   ```ini
   [Unit]
   Description=Power Bot Service
   After=network-online.target
   Wants=network-online.target

   [Service]
   ExecStart=/usr/bin/python3 /path/to/your/bot/power_bot.py
   StandardOutput=journal
   StandardError=journal
   Restart=always
   RestartSec=30
   WorkingDirectory=/path/to/your/bot/
   MemoryLimit=100M
   CPUQuota=50%

   [Install]
   WantedBy=multi-user.target
   ```
5. Reload the systemd daemon:
   ```bash
   sudo systemctl daemon-reload
   ```
6. Start the bot as a service:
   ```bash
   sudo systemctl start power_bot.service
   ```
7. Enable the service to start on boot:
   ```bash
   sudo systemctl enable power_bot.service
   ```

### Monitoring and Logs

- Check the status of the service:
  ```bash
  sudo systemctl status power_bot.service
  ```
- View logs:
  ```bash
  journalctl -u power_bot.service -f
  ```

### Docker Deployment

1. **Build the Docker image**:
   ```bash
   docker build -t power-monitoring-bot .
   ```

2. **Run the Docker container**:
   ```bash
   docker run -d --restart always \
     --env-file .env \
     --name power-monitoring-bot \
     power-monitoring-bot
   ```

## How It Works

1. The bot periodically pings the monitoring host and router.
2. If the monitoring host becomes unreachable, it assumes power is lost and sends a notification.
3. When the monitoring host becomes reachable again, it assumes power is restored and sends a notification.
4. Internet connectivity is checked using an external IP address to prevent false positives.

## Example of Telegram Channel Notifications

Here is an example of a Telegram channel where the bot sends notifications:

![Example Notifications](example.png)

## Contributing

Feel free to open issues or submit pull requests to improve the project.


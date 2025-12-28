# Use an official Python runtime as a parent image
FROM python:3.8-slim

# Set the working directory to /app
WORKDIR /app

# Copy the current directory contents into the container at /app
COPY . /app

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Define environment variables
ENV TELEGRAM_BOT_TOKEN=""
ENV TELEGRAM_GROUP_ID=""
ENV MONITORING_HOST="192.168.1.200"
ENV ROUTER_IP="192.168.1.1"
ENV EXTERNAL_IP="8.8.8.8"

# Run power_bot.py when the container launches
CMD ["python", "power_bot.py"]

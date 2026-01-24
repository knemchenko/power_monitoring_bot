
import tinytuya
import time

# Налаштування
#DEVICE_ID = 'bfae47cbc3e19378dabpjy'
CONF_DEVICE_ID = '12345678'
CONF_IP = '192.168.1.X' # IP розетки в локальній мережі
CONF_LOCAL_KEY = 'AbCD'



print(f"Target: {CONF_IP}")
print("Scanning protocols...")

# Перебір версій
versions = [3.3, 3.4, 3.1, 3.5]

for v in versions:
    print(f"\n📡 Testing Version {v}...")
    try:
        # Ініціалізація
        d = tinytuya.OutletDevice(
            dev_id=CONF_DEVICE_ID,
            address=CONF_IP,
            local_key=CONF_LOCAL_KEY
        )
        d.set_version(v)
        
        # Запит статусу
        data = d.status()
        
        # Перевірка валідності відповіді
        if 'dps' in data:
            print(f"✅ SUCCESS on Version {v}!")
            print("="*30)
            print("RAW DATA:", data)
            print("="*30)
            
            # Спроба розпарсити (калібрування може відрізнятись)
            dps = data['dps']
            volts = float(dps.get('20', 0)) / 10.0
            watts = float(dps.get('19', 0)) / 10.0
            amps = float(dps.get('18', 0))
            
            print(f"Voltage: {volts} V")
            print(f"Power:   {watts} W")
            print(f"Current: {amps} mA")
            break 
            
        elif 'Error' in data:
            print(f"❌ API Error: {data['Error']}")
            if data.get('Err') == '914':
                print("   -> (914 означає неправильний Local Key. Оновіть його в скрипті!)")
        
    except Exception as e:
        print(f"⚠️ Connection failed: {e}")

    time.sleep(1)

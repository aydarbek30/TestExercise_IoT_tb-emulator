import time
import json
import random
import paho.mqtt.client as mqtt

THINGSBOARD_HOST = 'localhost'
MQTT_PORT = 1883
ACCESS_TOKEN = 'VZghVETOldSNou3WDOoG' 

client = mqtt.Client()
client.username_pw_set(ACCESS_TOKEN)

try:
    client.connect(THINGSBOARD_HOST, MQTT_PORT, 60)
    print("Успешное подключение к ThingsBoard по MQTT!")
except Exception as e:
    print(f"Ошибка подключения: {e}")
    exit(1)

status_run = True      # Работа/Стоп установки
alarm = False          # Общая авария системы
filter_dirty = False   # Сигнал "Засорение фильтра"

t_out = 10.0           # Температура наружного воздуха (на улице)
t_set = 22.0           # Уставка (желаемая температура притока)
t_in = 12.0            # Текущая температура приточного воздуха (стартует с 12)
humidity = 45.0        # Влажность (%)
filter_dp = 60.0       # Начальный перепад давления на фильтре (Па)

# Положения заслонок и клапанов (в процентах 0-100%)
air_damper = 100.0     # Воздушная заслонка (открыта)
heating_valve = 0.0    # Клапан нагрева
cooling_valve = 0.0    # Клапан охлаждения

print("Эмулятор запущен")

try:
    while True:
        if status_run:
            fan_supply_rpm = 1450 + random.randint(-5, 5)
            fan_extract_rpm = 1400 + random.randint(-5, 5)
            

            filter_dp += random.uniform(0.1, 0.3)
            if filter_dp > 180.0:  
                filter_dirty = True
                alarm = True       
            
            error = t_set - t_in
            
            if error > 0:
                heating_valve = min(100.0, error * 15.0)
                cooling_valve = 0.0
                t_in += (heating_valve / 100.0) * 0.8 + random.uniform(-0.05, 0.05)
            else:
                heating_valve = 0.0
                cooling_valve = min(100.0, abs(error) * 15.0)
                t_in -= (cooling_valve / 100.0) * 0.5 + random.uniform(-0.05, 0.05)
                
            humidity += random.uniform(-0.2, 0.2)
            humidity = max(30.0, min(70.0, humidity))
            
        else:
            fan_supply_rpm = 0
            fan_extract_rpm = 0
            heating_valve = 0.0
            cooling_valve = 0.0
            air_damper = 0.0
            t_in += (t_out - t_in) * 0.1

        telemetry_data = {
            "temperature_in": round(t_in, 2),
            "temperature_out": round(t_out, 2),
            "setpoint": round(t_set, 1),
            "fan_supply_rpm": fan_supply_rpm,
            "fan_extract_rpm": fan_extract_rpm,
            "filter_pressure": round(filter_dp, 2),
            "air_damper": round(air_damper, 1),
            "heating_valve": round(heating_valve, 1),
            "cooling_valve": round(cooling_valve, 1),
            "humidity": round(humidity, 1),
            "status_run": status_run,
            "filter_dirty": filter_dirty,
            "alarm": alarm
        }

        client.publish("v1/devices/me/telemetry", json.dumps(telemetry_data))
        
        print(f"Отправлено: T_приток={telemetry_data['temperature_in']}°C, Фильтр={telemetry_data['filter_pressure']} Па, Авария={alarm}")
        
        time.sleep(5)

except KeyboardInterrupt:
    print("\nЭмулятор успешно остановлен.")
    client.disconnect()
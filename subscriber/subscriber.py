import json
import time
import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

INFLUX_URL = "http://influxdb:8086"
INFLUX_TOKEN = "mini-cloud-token-12345"
INFLUX_ORG = "mini-project"
INFLUX_BUCKET = "mini-cloud"

MQTT_BROKER = "mosquitto"
MQTT_PORT = 1883
MQTT_TOPIC = "vehicle/#"

influx_client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
write_api = influx_client.write_api(write_options=SYNCHRONOUS)


def handle_speed(payload: dict, vehicle_id: str):
    point = (
        Point("speed")
        .tag("vehicle_id", vehicle_id)
        .field("speed_kmh", float(payload["speed_kmh"]))
    )
    write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)


def handle_rpm(payload: dict, vehicle_id: str):
    point = (
        Point("rpm")
        .tag("vehicle_id", vehicle_id)
        .field("rpm", float(payload["rpm"]))
    )
    write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)


def handle_fuel(payload: dict, vehicle_id: str):
    point = (
        Point("fuel")
        .tag("vehicle_id", vehicle_id)
        .field("fuel_pct", float(payload["fuel_pct"]))
    )
    write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)


def handle_distance(payload: dict, vehicle_id: str):
    point = (
        Point("distance")
        .tag("vehicle_id", vehicle_id)
        .field("distance_km", float(payload["distance_km"]))
    )
    write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)


def handle_temperature(payload: dict, vehicle_id: str):
    point = (
        Point("temperature")
        .tag("vehicle_id", vehicle_id)
        .field("water_temp", float(payload["water_temp"]))
        .field("oil_temp",   float(payload["oil_temp"]))
    )
    write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)


def handle_tyres(payload: dict, vehicle_id: str):
    point = (
        Point("tyres")
        .tag("vehicle_id", vehicle_id)
        .field("front_left",  float(payload["front_left"]))
        .field("front_right", float(payload["front_right"]))
        .field("rear_left",   float(payload["rear_left"]))
        .field("rear_right",  float(payload["rear_right"]))
    )
    write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)


def handle_doors(payload: dict, vehicle_id: str):
    point = (
        Point("doors")
        .tag("vehicle_id", vehicle_id)
        .field("front_left",  int(payload["front_left"]))
        .field("front_right", int(payload["front_right"]))
        .field("rear_left",   int(payload["rear_left"]))
        .field("rear_right",  int(payload["rear_right"]))
    )
    write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)


HANDLERS = {
    "speed":       handle_speed,
    "rpm":         handle_rpm,
    "fuel":        handle_fuel,
    "distance":    handle_distance,
    "temperature": handle_temperature,
    "tyres":       handle_tyres,
    "doors":       handle_doors,
}


#Callbacks
def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(f"Subscriber connected to MQTT ({MQTT_BROKER}:{MQTT_PORT})")
        client.subscribe(MQTT_TOPIC)
        print(f"Subscribed to: {MQTT_TOPIC}\n")
    else:
        print(f"Connexion failed, code : {reason_code}")


def on_message(client, userdata, msg):
    try:
        parts = msg.topic.split("/")
        if len(parts) != 3:
            return
 
        _, vehicle_id, data_type = parts
        payload = json.loads(msg.payload.decode())
 
        handler = HANDLERS.get(data_type)
        if handler:
            handler(payload, vehicle_id)
            print(f"=>[{data_type}] {vehicle_id} → InfluxDB ✓")
        else:
            print(f"Unknown topic : {msg.topic}")
 
    except json.JSONDecodeError as e:
        print(f"JSON Error : {e}")
    except Exception as e:
        print(f"Error [{msg.topic}] : {e}")

def wait_for_influxdb(retries: int = 30, delay: int = 2):
    print("Wating for 'InfluxDB'...")
    for i in range(retries):
        try:
            influx_client.ping()
            print("InfluxDB available\n")
            return
        except Exception:
            print(f"attempt {i+1}/{retries}...")
            time.sleep(delay)
    raise RuntimeError("InfluxDB unavailable")


if __name__ == "__main__":
    wait_for_influxdb()
 
    mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message
 
    print(f"Connecting to {MQTT_BROKER}:{MQTT_PORT}...")
    mqtt_client.connect(MQTT_BROKER, MQTT_PORT)
 
    print("Subscriber listening...\n")
    mqtt_client.loop_forever()
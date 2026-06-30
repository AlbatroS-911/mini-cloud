import json
import time
import random
import math
import paho.mqtt.client as mqtt

MQTT_BROKER = "mosquitto"
MQTT_PORT = 1883
VEHICLE_ID = "vehicle_01"

state = {
    "running":          True,   
    "speed":            0.0,     
    "rpm":              0.0,     
    "fuel":             100.0,   
    "distance":         0.0,     
    "water_temp":       20.0,    
    "oil_temp":         20.0,    
    "tyre_pressure":    {        
        "front_left":   2.3,
        "front_right":  2.3,
        "rear_left":    2.2,
        "rear_right":   2.2,
    },
    "doors": {      # verrouillé = True
    "front_left":   False,
    "front_right":  False,
    "rear_left":    False,
    "rear_right":   False,
    },
    "last_fuel_drain":  time.time(),
    "last_speed_change": time.time(),
    "speed_target":     0.0,
}

def update_engine():
    if state["running"]:
        # 1% de chance de s'arrêter (voiture reste allumée longtemps)
        if random.random() < 0.01:
            state["running"] = False
            print("Engine off")
            state["speed"]        = 0.0
            state["rpm"]          = 0.0
            state["speed_target"] = 0.0
    else:
        # 15% de chance de démarrer (redémarre rapidement)
        if random.random() < 0.60:
            state["running"] = True
            print("Engine on")
            state["water_temp"] = 20.0
            state["oil_temp"]   = 20.

def update_speed(dt: float):
    #Speed changes randomly to simulate acceleration and deceleration

    now = time.time()

    if not state["running"]:
        state["speed"] = 0.0
        return

    # Changer la cible de vitesse aléatoirement
    if now - state["last_speed_change"] > random.uniform(5, 15):
        state["speed_target"]     = random.uniform(0, 160)   # km/h max 160
        state["last_speed_change"] = now

    # Accélération/décélération progressive
    diff = state["speed_target"] - state["speed"]
    state["speed"] += diff * 0.1   # approche progressive
    state["speed"]  = max(0.0, round(state["speed"], 1))

def update_rpm():
    if not state["running"]:
        state["rpm"] = 0.0
        return

    if state["speed"] < 1:
        # Moteur au ralenti
        state["rpm"] = round(random.uniform(700, 900), 0)
    else:
        # RPM proportionnel à la vitesse (approximation)
        base_rpm = state["speed"] * 40 + random.uniform(-200, 200)
        state["rpm"] = round(max(700, min(7000, base_rpm)), 0)

def update_fuel(dt: float):
    #To simulate fuel consumption, we drain fuel based on speed and time
    now = time.time()
    if not state["running"]:
        return

    if now - state["last_fuel_drain"] >= 10:   # vérification toutes les 10s
        elapsed_min = (now - state["last_fuel_drain"]) / 60

        # Consommation : base 0.5%/2min + bonus vitesse
        speed_factor = 1 + (state["speed"] / 130) * 2
        drain = 0.25 * elapsed_min * speed_factor

        state["fuel"] = max(0.0, round(state["fuel"] - drain, 2))
        state["last_fuel_drain"] = now

        if state["fuel"] <= 10:
            print("Low fuel!")

def update_distance(dt: float):
    #Distance = speed * time
    if state["running"] and state["speed"] > 0:
    # distance en km (speed en km/h, dt en secondes)
        state["distance"] += (state["speed"] / 3600) * dt
        state["distance"]  = round(state["distance"], 3)

def update_temperatures():
    if state["running"]:
        # Monte vers 90°C (eau) et 100°C (huile) + bruit
            state["water_temp"] += (90  - state["water_temp"]) * 0.005 + random.uniform(-0.1, 0.1)
            state["oil_temp"]   += (100 - state["oil_temp"])   * 0.004 + random.uniform(-0.1, 0.2)
    else:
        # Refroidissement progressif vers température ambiante (20°C)
        state["water_temp"] += (20 - state["water_temp"]) * 0.01
        state["oil_temp"]   += (20 - state["oil_temp"])   * 0.01

    state["water_temp"] = round(state["water_temp"], 1)
    state["oil_temp"]   = round(state["oil_temp"],   1)

    if state["water_temp"] > 120:
        print("Water overheating !")
    if state["oil_temp"] > 130:
        print("Oil overheating !")

def update_tyre_pressure():
    #Random value
    for tyre in state["tyre_pressure"]:
        # Petite variation aléatoire ±0.05 bar
        delta = random.uniform(-0.05, 0.05)
        state["tyre_pressure"][tyre] = round(
            max(1.5, min(3.5, state["tyre_pressure"][tyre] + delta)), 2
        )
        if state["tyre_pressure"][tyre] < 1.8:
            print(f"Low tyre pressure : {tyre}")

def update_doors():
    if state["running"] and state["speed"] > 5:
        # Toutes verrouillées si en mouvement
        for door in state["doors"]:
            state["doors"][door] = True
    else:
        # À l'arrêt : changement aléatoire rare (quelqu'un ouvre une porte)
        for door in state["doors"]:
            if random.random() < 0.005:
                state["doors"][door] = not state["doors"][door]

# Publisher MQTT
def publish_all(client, dt: float):
    update_engine()
    update_speed(dt)
    update_rpm()
    update_fuel(dt)
    update_distance(dt)
    update_temperatures()
    update_tyre_pressure()
    update_doors()
    timestamp = time.time()

    client.publish(f"vehicle/{VEHICLE_ID}/speed", json.dumps({
        "sensor_id": VEHICLE_ID,
        "speed_kmh": state["speed"],
        "timestamp": timestamp,
    }))

    client.publish(f"vehicle/{VEHICLE_ID}/rpm", json.dumps({
        "sensor_id": VEHICLE_ID,
        "rpm":       state["rpm"],
        "timestamp": timestamp,
    }))

    client.publish(f"vehicle/{VEHICLE_ID}/fuel", json.dumps({
        "sensor_id":   VEHICLE_ID,
        "fuel_pct":    state["fuel"],
        "timestamp":   timestamp,
    }))

    client.publish(f"vehicle/{VEHICLE_ID}/distance", json.dumps({
        "sensor_id":   VEHICLE_ID,
        "distance_km": state["distance"],
        "timestamp":   timestamp,
    }))

    client.publish(f"vehicle/{VEHICLE_ID}/temperature", json.dumps({
        "sensor_id":  VEHICLE_ID,
        "water_temp": state["water_temp"],
        "oil_temp":   state["oil_temp"],
        "timestamp":  timestamp,
    }))

    client.publish(f"vehicle/{VEHICLE_ID}/tyres", json.dumps({
        "sensor_id": VEHICLE_ID,
        **state["tyre_pressure"],
        "timestamp": timestamp,
    }))

    client.publish(f"vehicle/{VEHICLE_ID}/doors", json.dumps({
        "sensor_id": VEHICLE_ID,
        **state["doors"],
        "timestamp": timestamp,
    }))

    status = "RUNNING" if state["running"] else "STOPPED"
    print(
        f"{status} | "
        f"Speed {state['speed']:>6.1f} km/h | "
        f"Rpm {state['rpm']:>5.0f} RPM | "
        f"Fuel level {state['fuel']:>5.1f}% | "
        f"Distance {state['distance']:>7.3f} km | "
        f"Temp  water:{state['water_temp']:>5.1f}°C oil:{state['oil_temp']:>5.1f}°C"
    )

def on_connect(client, userdata, flags, reason_code, propertie):
    if reason_code == 0:
        print(f"Publisher connected to MQTT broker({MQTT_BROKER}:{MQTT_PORT})")
        print(f"Publishing to :vehicle/{VEHICLE_ID}/#\n")
    else:
        print(f"Failed to connect, code: {reason_code}")

if __name__ == "__main__":
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.connect(MQTT_BROKER, MQTT_PORT)
    client.loop_start()

    print("Launching vehicle sensor simulation...")
    print("─" * 70)

    INTERVAL = 2   # secondes entre chaque envoi
    while True:
        publish_all(client, INTERVAL)
        time.sleep(INTERVAL)
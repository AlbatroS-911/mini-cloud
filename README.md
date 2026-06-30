# Mini Cloud IoT

## Architecture

```
[Publisher Python]
      │ MQTT (topic: sensors/#)
      ▼
[Mosquitto Broker :1883]
      │
      ▼
[Subscriber Python] ──→ [InfluxDB :8086]
                                │
                                ▼
                         [Grafana :3000]
```

---

## Structure du projet

```
mini-cloud/
├── docker-compose.yml
├── mosquitto/
│   └── config/
│       └── mosquitto.conf
├── grafana/
│   └── provisioning/
│       ├── datasources/
│       │   └── influxdb.yml       ← connexion auto Grafana→InfluxDB
│       └── dashboards/
│           └── dashboard.json
├── subscriber/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── subscriber.py
├── publisher/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── publisher.py

```

---

## Démarrage — Docker Compose (recommandé pour commencer)

### Prérequis
- Docker Desktop installé sur un systeme d'exploitation Linux
- Ou:
- Docker Desktop installé sur Windows avec WSL2 activé
- Ouvrir un terminal **WSL2** (Ubuntu)

### Étape 1 — Décompresser / placer le projet
```bash
cd ~
cd mini-cloud
```

### Étape 1 — Creer et activer un environnement virtuel pour isoler le projet

```bash
Creer un venv: python3 -m venv venv
Activation: source venv/bin/activate
```

### Étape 3 — Lancer tous les services
```bash
docker compose up --build -d
```

### Étape 4 — Vérifier que tout tourne
```bash
docker compose ps
```
Vous aller voir 5 services avec le statut **Up** :
- `mosquitto`
- `influxdb`
- `grafana`
- `sensor`
- `subscriber`

### Étape 5 — Accéder aux interfaces

| Service   | URL                    | Login         |
|-----------|------------------------|---------------|
| InfluxDB  | http://localhost:8086  | albatros / cotillescar |
| Grafana   | http://localhost:3000  | albatros / cotillescar |

### Étape 6 — Vérifier les données dans InfluxDB
Aller sur http://localhost:8086 → **Data Explorer** → bucket `mini-cloud`
→ measurement `mini-cloud`.

### Étape 7 — Grafana : la datasource est déjà configurée automatiquement !
Aller sur http://localhost:3000 → **Connections → Data Sources**
→ Vous verrez `InfluxDB` déjà connecté (provisioning automatique).

---

##  Importer le Dashboard dans  Grafana

1. Clic **+ → New → Import dashboard**
2. Importer le fichier .json dans **mini-cloud/grafana/dashboards/vehicle_telemetry_dashboard.json**
3. Clic sur Import et vous devriez avoir une moniteur comme ceci:

![alt text](image.png)


## 🔍 Résolution de problèmes

### ❌ Grafana : "unauthorized: unauthorized access error reading buckets"
**Cause** : token incorrect OU URL utilisant `localhost` au lieu du nom de service.

**Solution** : dans `grafana/provisioning/datasources/influxdb.yml` :
```yaml
url: http://influxdb:8086   # nom du service Docker, pas localhost
secureJsonData:
  token: "mini-cloud-token-12345"   #  même token que docker-compose
```
Puis redémarrer : `docker compose restart grafana`

### ❌ InfluxDB Error 422 : field type conflict
**Cause** : un champ était integer, maintenant float (ou vice versa).

**Solution** : supprimer les anciennes données
```bash
# Connexion au container InfluxDB
docker exec -it influxdb influx delete \
  --org mini-project \
  --bucket mini-cloud \
  --start 1970-01-01T00:00:00Z \
  --stop 2030-01-01T00:00:00Z \
  --predicate '_measurement="mini-cloud"' \
  --token "mini-cloud-token-12345"
```

### ❌ Subscriber ne se connecte pas à Mosquitto
Vérifier les logs :
```bash
docker compose logs subscriber
docker compose logs mosquitto
```
S'assurer que `MQTT_BROKER = "mosquitto"` (nom de service), pas `"localhost"`.

### ❌ Voir les logs en temps réel
```bash
docker compose logs -f sensor subscriber
```

---

##  Arrêter le projet

```bash
# Docker Compose
docker compose down

# Avec suppression des volumes (repart de zéro)
docker compose down -v

```
##  Livrables du projet (checklist)

- [ ] **Code source** : sensor.py, subsciber.py, docker-compose.yml
- [ ] **Diagramme d'architecture** : voir section Architecture ci-dessus
- [ ] **Résultat** : Dashboard des données dans Grafana
- [ ] **Rapport technique** : l'architecture, les choix techniques, analyse de la scalabilité


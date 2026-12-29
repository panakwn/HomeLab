# Mosquitto

MQTT broker. Carries the messages between [Zigbee2MQTT](../zigbee2mqtt/README.md) and [Home Assistant](../home-assistant/README.md).

## Notes

- Listens on port 1883
- Anonymous connections are refused. Zigbee2MQTT and Home Assistant each have their own user
- Configuration and data are stored under `/srv/storage`, so they survive container recreation
- The logs go to Docker: `docker logs mosquitto`
- `passwd` contains the password hashes, so it is not in this repo

## Configuration

`/srv/storage/mosquitto-config/mosquitto.conf`:

```
listener 1883
allow_anonymous false
password_file /mosquitto/config/passwd
persistence true
persistence_location /mosquitto/data/
log_dest stdout
```

## Users

```bash
# -c creates the file and deletes any existing users, so only for the first one
docker exec -it mosquitto mosquitto_passwd -c /mosquitto/config/passwd homeassistant
docker exec -it mosquitto mosquitto_passwd /mosquitto/config/passwd zigbee2mqtt
docker exec mosquitto chown mosquitto:mosquitto /mosquitto/config/passwd
```

Mosquitto runs as user 1883, so it also needs access to the folder. Without it, it cannot open `passwd` and keeps restarting:

```bash
sudo chgrp 1883 /srv/storage/mosquitto-config
sudo chmod 750 /srv/storage/mosquitto-config
```

To add passwords to a running setup, set `password_file` first and keep `allow_anonymous true` until every client connects with its own user. Then change it to `false`.

## Check

```bash
docker exec mosquitto mosquitto_pub -h localhost -t test -m x    # must fail: not authorised
docker logs mosquitto 2>&1 | grep 'New client connected'         # shows the user of each client
```

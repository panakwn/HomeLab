# Mosquitto

MQTT broker. Carries the messages between [Zigbee2MQTT](../Zigbee2MQTT) and [Home Assistant](../Home%20Assistant).

## Notes

- Listens on port 1883
- Configuration, data and logs are stored under `/srv/storage`, so they survive container recreation

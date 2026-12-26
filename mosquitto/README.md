# Mosquitto

MQTT broker. Carries the messages between [Zigbee2MQTT](../zigbee2mqtt/README.md) and [Home Assistant](../home-assistant/README.md).

## Notes

- Listens on port 1883
- Configuration, data and logs are stored under `/srv/storage`, so they survive container recreation

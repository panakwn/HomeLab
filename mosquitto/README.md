# Mosquitto

MQTT broker. Carries the messages between [Zigbee2MQTT](../zigbee2mqtt/README.md) and [Home Assistant](../home-assistant/README.md).

## Notes

- Listens on port 1883
- Anonymous connections are refused, each client has its own user and password
- The logs go to Docker: `docker logs mosquitto`
- Configuration and data are stored under `/srv/storage`, so they survive container recreation

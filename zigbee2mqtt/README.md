# Zigbee2MQTT

Connects the Zigbee devices to Home Assistant, through a Sonoff ZBDongle-E and the [Mosquitto](../mosquitto/README.md) broker.

## Access

- `http://<server-ip>:8099`

## Notes

- The data is stored in the same folder as the compose file. `configuration.yaml` contains the Zigbee network key and the passwords, so only [an example](configuration.example.yaml) is in this repo
- The adapter is set by its `/dev/serial/by-id/` path, because names like `/dev/ttyUSB0` can change between reboots

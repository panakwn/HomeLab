# Zigbee2MQTT

Connects the Zigbee devices to Home Assistant, through a Sonoff ZBDongle-E and the [Mosquitto](../mosquitto/README.md) broker.

## Access

- `http://<server-ip>:8099`, asks for the `auth_token`

## Notes

- The data is stored in the same folder as the compose file. `configuration.yaml` contains the Zigbee network key and the passwords, so it is not in this repo
- The adapter is set by its `/dev/serial/by-id/` path, because names like `/dev/ttyUSB0` can change between reboots

## Passwords

In `configuration.yaml`, with the container stopped:

```yaml
mqtt:
  server: mqtt://<server-ip>:1883
  user: zigbee2mqtt
  password: '<mqtt-password>'
frontend:
  enabled: true
  auth_token: '<web-password>'
```

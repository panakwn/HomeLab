# Home Assistant

Home automation. Brings the Zigbee devices and the ESP32 projects together in one place.

## Access

- `http://<server-ip>:8123`

## Notes

- Runs with `network_mode: host`, so it can discover devices on the local network
- The configuration is stored at `/srv/storage/homeassistant-config`. It contains tokens and passwords, so it is not in this repo
- The USB device is set by its `/dev/serial/by-id/` path, because names like `/dev/ttyUSB0` can change between reboots
- [LLM Assistant](../llm-assistant/README.md) controls the lights through its API

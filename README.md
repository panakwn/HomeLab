# Homelab

This is my personal homelab — an old desktop repurposed as a home server. I built it mainly to self-host my media and have a NAS, but it's also where I learn and experiment with Linux, networking, and Docker.

## Security

- UFW firewall, allowing only necessary ports
- Remote access via WireGuard VPN only
- MQTT and the Zigbee2MQTT web page require a password
- Passwords, keys and tokens are not in this repo. The files here have placeholders like `<mqtt-password>`

## Services

| Service | What it does |
|---|---|
| [Immich](immich/README.md) | Photo library, replaces Google Photos |
| [Nextcloud](nextcloud/README.md) | File storage and sync, replaces Google Drive |
| [Jellyfin](jellyfin/README.md) | Media streaming server |
| [Home Assistant](home-assistant/README.md) | Home automation |
| [Zigbee2MQTT](zigbee2mqtt/README.md) + [Mosquitto](mosquitto/README.md) | Zigbee device integration via MQTT |
| [ESPHome](esphome/README.md) | Firmware for ESP boards |
| [Minecraft](minecraft/README.md) | Modded game server |
| [WireGuard](wireguard/README.md) | Self-hosted VPN for remote access, runs directly on the server without Docker |
| [Ollama](ollama/README.md) | Runs language models locally, CPU only |
| [LLM Assistant](llm-assistant/README.md) | Controls the Home Assistant lights with plain English (my thesis project) |

(Each Docker service has its own folder with a README explaining the setup and a "docker-compose.yml")

## IoT & Automation
 
Home Assistant runs alongside a Zigbee coordinator (Sonoff ZBDongle-E) and a small network of Zigbee devices — motion/presence sensors, door sensors, and smart bulbs. Device communication goes through Zigbee2MQTT and a local Mosquitto MQTT broker, keeping everything local with no cloud dependency.
 
A separate ESP32-based project controls the power and reset buttons of a PC remotely via Home Assistant.

## Hardware

| Part | Details |
|---|---|
| CPU | AMD FX-8320 (8 cores) |
| RAM | 24GB DDR3 |
| OS Disk | 223.6GB SSD (Ubuntu Server) |
| Storage | 2x 931.5GB HDDs (in RAID1) |

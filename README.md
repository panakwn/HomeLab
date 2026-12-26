# HomeLab

An old desktop turned into a home server. It runs my media, my smart home and a local AI assistant, and it is where I learn Linux, networking and Docker.

It is also the base of my thesis, *Design, Implementation and Evaluation of a Secure Self-Hosted Home Services Server*.

## Thesis project: LLM Assistant

Controls the lights of the house with plain English, using a language model that runs on this server without a GPU. No command leaves the local network.

- **27 of 28** test commands correct (96%), in about 5 seconds each
- Every answer of the model is checked before it reaches a device
- All 14 versions are kept, with what changed and the results of those measured so far

**[Read more](llm-assistant/README.md)** · [Versions and results](llm-assistant/versions/README.md)

## How it fits together

```mermaid
flowchart LR
    User([User]) --> LLM[LLM Assistant]
    LLM <--> Ollama[Ollama]
    LLM --> HA[Home Assistant]
    HA <--> MQTT[Mosquitto]
    MQTT <--> Z2M[Zigbee2MQTT]
    Z2M <--> Zigbee([Lights and sensors])
    ESPHome[ESPHome] --> ESP([ESP boards])
    ESP <--> HA
```

## Services

| Service | What it does |
|---|---|
| [LLM Assistant](llm-assistant/README.md) | Controls the lights with plain English |
| [Ollama](ollama/README.md) | Runs language models locally |
| [Home Assistant](home-assistant/README.md) | Home automation |
| [Zigbee2MQTT](zigbee2mqtt/README.md) | Connects the Zigbee devices |
| [Mosquitto](mosquitto/README.md) | MQTT broker |
| [ESPHome](esphome/README.md) | Firmware for ESP boards |
| [Jellyfin](jellyfin/README.md) | Media streaming |
| [Minecraft](minecraft/README.md) | Modded game server |
| [WireGuard](wireguard/README.md) | VPN for remote access |

Planned: [Samba](samba/README.md), for file sharing on the local network.

The server itself: [Docker](docker/README.md) · [Storage](storage/README.md)

## Security

- UFW firewall, allowing only necessary ports
- Remote access through WireGuard only
- Ollama is reachable only from the server itself
- Passwords, tokens and keys are not in this repo. Values like `<password>` and `<server-ip>` are placeholders

## Smart home

- Zigbee coordinator (Sonoff ZBDongle-E) with motion and presence sensors, door sensors and smart bulbs
- Everything goes through the local MQTT broker, with no cloud
- A separate ESP32 project presses the power and reset buttons of a PC through Home Assistant

## Hardware

| | |
|---|---|
| CPU | AMD FX-8320, 8 cores |
| RAM | 24GB DDR3 |
| GPU | None |
| System disk | 223.6GB SSD, Ubuntu Server 24.04 |
| Storage | 2x 931.5GB HDD in RAID1 |

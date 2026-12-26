# Jellyfin

Media server for movies, series and music, on the local network and remotely through [WireGuard](../wireguard/README.md).

## Why Jellyfin

It is open source and runs entirely locally. No subscription, no account, no data leaving the network.

## Access

- `http://<server-ip>:8096`, the same address through the VPN

## Notes

- The media is stored on the RAID1 array, at `/srv/storage/files/Jellyfin`
- The configuration is stored at `/srv/storage/jellyfin-config`, so it survives container recreation

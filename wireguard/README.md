# WireGuard

VPN for reaching the server from outside the house.

## Notes

- Runs directly on the server, not in Docker
- Starts at boot with systemd, as `wg-quick@wg0`
- The configuration is in `/etc/wireguard/wg0.conf`. It contains the private key, so it is not in this repo

## Useful commands

```bash
systemctl status wg-quick@wg0    # is it running
sudo wg show                     # connected devices
```

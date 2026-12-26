# Nextcloud

File storage and sync, as a replacement for Google Drive. It has apps for the phone and the computer.

## Access

- `http://<server-ip>:8088`, the same address in the apps
- Away from home through [WireGuard](../wireguard/README.md)

## Setup

Replace `<server-ip>` in `docker-compose.yml` first.

```bash
cp .env.example .env      # set two random passwords
chmod 600 .env
sudo install -d -o 33 -g 33 -m 770 /srv/storage/nextcloud
docker compose up -d
```

The first account created becomes the administrator. Then, to run the background jobs from the `cron` container:

```bash
docker compose exec --user www-data app php occ background:cron
```

## Notes

- Files are stored on the RAID1 array, at `/srv/storage/nextcloud`. The program and the database are on the SSD
- Only the files part is used. The dashboard, photos, activity and other extra apps are disabled
- The version is fixed to 35, because Nextcloud upgrades one major version at a time
- It uses plain HTTP, so it is for the local network and WireGuard only

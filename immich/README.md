# Immich

Photo and video library, as a replacement for Google Photos. The phone app uploads to this server instead of the cloud.

## Access

- `http://<server-ip>:2283`, the same address in the phone app
- Away from home through [WireGuard](../wireguard/README.md)

## Setup

```bash
cp .env.example .env      # set a random DB_PASSWORD, letters and numbers only
chmod 600 .env
docker compose up -d
```

The first account created becomes the administrator.

## Notes

- `docker-compose.yml` is the official one from the [Immich releases](https://github.com/immich-app/immich/releases), without changes
- Photos are stored on the RAID1 array, at `/srv/storage/immich`. The database is on the SSD
- `DB_PASSWORD` must not change after the first start, because the database keeps the first one

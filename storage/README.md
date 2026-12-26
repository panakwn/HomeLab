# Storage

Two 931.5GB drives in RAID1 (mirroring), with Linux software RAID (`mdadm`). If one drive fails, the data is still on the other. The usable capacity is that of one drive.

RAID protects from a broken drive, not from deleted files, so it does not replace a backup.

## Layout

Mounted at `/srv/storage`:

- `files/` — general files, with the media library in `files/Jellyfin/`
- `immich/` — photos and videos
- `nextcloud/` — personal files
- `<service>-config/` — configuration of the Docker services

## Why software RAID

- The state of the array is visible from the OS, so it is easier to debug
- It does not depend on a hardware controller. The array can be moved to any Linux machine

## Check the array

```bash
cat /proc/mdstat
```

A healthy array shows `[2/2] [UU]`.

## Setup

These steps erase the drives. Check the names with `lsblk` first.

```bash
sudo mdadm --create /dev/md0 --level=1 --raid-devices=2 /dev/<drive1> /dev/<drive2>
sudo mkfs.ext4 /dev/md0
sudo mkdir -p /srv/storage
sudo mount /dev/md0 /srv/storage
```

To mount it at boot, in `/etc/fstab`. The UUID is used because names like `/dev/sda` can change between reboots:

```
UUID=<your-uuid> /srv/storage ext4 defaults 0 2
```

# NAS & Storage

Network attached storage powered by a 2-drive RAID1 array. Sharing it over the local network with Samba is planned.

## Storage

Two 931.5GB drives configured in a RAID1 (mirroring) array using Linux's software RAID (`mdadm`).

RAID1 was chosen for redundancy — if one drive fails, data remains intact on the other one. The trade-off is that usable capacity equals one drive's size (~931GB).

The array is mounted at `/srv/storage` with these subdirectories:

- `files/` — general file storage, with the Jellyfin library in `files/Jellyfin/`
- `<service>-config/` — configuration of the Docker services

## Why software RAID over hardware RAID

Software RAID via `mdadm` was chosen over a dedicated hardware RAID controller because it's transparent — the array state is readable directly from the OS, easier to debug, and not tied to proprietary hardware. If the controller fails, the array can be rebuilt on any Linux machine.

## Setup

**1. Verify drives are detected**
```bash
lsblk
```

**2. Check array health**
```bash
cat /proc/mdstat
```
A healthy array shows `[2/2] [UU]`.

**3. Format the array**
```bash
sudo mkfs.ext4 /dev/md0
```

**4. Mount**
```bash
sudo mkdir -p /srv/storage
sudo mount /dev/md0 /srv/storage
sudo mkdir -p /srv/storage/files
```

**5. Auto-mount on boot via `/etc/fstab`**

UUID is used instead of device name (e.g. `/dev/sda`) because device names can change between reboots.
```bash
UUID=<your-uuid> /srv/storage ext4 defaults 0 2
```
 
## File Sharing

Planned, not running yet. See [Samba](../Samba).

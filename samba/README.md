# Samba

> Planned, not running yet.

File sharing on the local network, so the storage can be opened from Windows, Linux and macOS.

## Access

- Windows: `\\<server-ip>\files`
- Linux and macOS: `smb://<server-ip>/files`

## Notes

- Only `/srv/storage/files` is shared. The rest of `/srv/storage` has the configuration of the services, with their passwords and tokens
- Guests are not allowed. The Samba password is separate from the system one

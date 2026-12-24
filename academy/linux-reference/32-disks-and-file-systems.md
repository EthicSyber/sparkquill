---
title: Disks and file systems
group: Files
summary: Seeing disks, making and mounting a file system, fstab without a machine that no longer starts, growing a disk, LVM, checking and repairing, and practising with a file as a disk.
---
You can practise all of this without a second disk. A file can be one:

```text
$ cd ~/demo && truncate -s 200M disk.img
$ dev=$(sudo losetup --find --show disk.img); echo "$dev"
/dev/loop0
$ sudo mkfs.ext4 -q -L data "$dev"
$ sudo mkdir -p /mnt/data && sudo mount "$dev" /mnt/data
$ lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS "$dev"
NAME   SIZE FSTYPE LABEL MOUNTPOINTS
loop0  200M ext4   data  /mnt/data
$ df -h /mnt/data
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0      172M  152K  158M   1% /mnt/data
```

## fstab

```text
UUID=3f0c...  /srv/data  ext4  defaults,nofail,noatime  0  2
```

The fields are: what, where, type, options, `0`, and the order of checks (1 for `/`, 2 for others, 0 for never). Use the UUID from `lsblk -f`, because `/dev/sdb` can become `/dev/sdc` after a restart.

> [!PITFALL]
> A mistake in `/etc/fstab` can stop the machine from starting. Write `nofail` for everything but `/`, and test before you restart: `sudo findmnt --verify && sudo mount -a`.

| Option | Effect |
|---|---|
| `ro` | read-only |
| `noexec`, `nosuid`, `nodev` | no programs, no SUID, no devices: good for folders that others can write to |
| `noatime` | doesn't write down each time a file is read |
| `nofail` | the machine starts without this disk, too |

## Growing

```text
$ sudo umount /mnt/data && truncate -s 300M disk.img && sudo losetup -c "$dev"
$ sudo e2fsck -fp "$dev"; sudo resize2fs "$dev" 2>&1 | tail -1
data: 12/51200 files (0.0% non-contiguous), 7390/51200 blocks
$ sudo mount "$dev" /mnt/data && df -h --output=size,avail /mnt/data
 Size Avail
 266M  244M
```

On a real disk: enlarge it in the cloud or the hypervisor, then `growpart /dev/sda 1`, and then `resize2fs` (ext4) or `xfs_growfs` (XFS). Both work while the file system is mounted. XFS can't shrink.

## LVM

LVM puts a layer between disks and file systems: **physical volumes** make up a **group**, and **logical volumes** take space from it.

| Command | Does |
|---|---|
| `pvcreate /dev/sdb`, `vgcreate data /dev/sdb` | a disk becomes a group |
| `lvcreate -n www -L 20G data` | a volume of 20 GB, found at `/dev/data/www` |
| `lvextend -r -L +10G data/www` | grows the volume and the file system in it |
| `lvcreate -s -n snap -L 2G data/www` | a snapshot, such as before an update |
| `pvs`, `vgs`, `lvs` | what's there |

## Health

- `sudo fsck -n /dev/sdb1` looks without repairing. Never repair a file system that's mounted.
- `journalctl -k | grep -iE 'I/O error|ext4'` shows trouble that the kernel has met.
- `sudo smartctl -a /dev/sda` asks the disk itself.
- A file system that has suddenly become read-only has met an error. Save your data first.

```text
$ sudo umount /mnt/data; sudo losetup -d "$dev"; rm disk.img
```

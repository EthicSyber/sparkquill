---
title: "How to: rescue a server that doesn't start"
group: How to
summary: Work out at which step the start stops, get in with an older kernel, a rescue shell or a second system, repair the usual causes, and check before the next restart.
---
Look at the console first: the screen, the serial console, or the console page of your cloud provider. The last lines say how far it got.

| You see | It stops at | Go to |
|---|---|---|
| nothing, or "no bootable device" | the firmware doesn't find a boot loader | a second system, below |
| `grub>` or `grub rescue>` | GRUB doesn't find its files | a second system |
| `Kernel panic - not syncing: VFS: Unable to mount root fs` | the kernel has no driver or no initramfs | an older kernel |
| `(initramfs)` | the root disk isn't there, or damaged | `cat /proc/cmdline`, `blkid`, `fsck` |
| `You are in emergency mode` | a line in `/etc/fstab`, most of the time | the emergency shell |
| a login, but no network | the system is fine | [where does it fail?](/linux-reference/addresses-routes-and-sockets) |

## An older kernel

Hold Shift (BIOS) or press Esc (UEFI) while it starts, and choose "Advanced options". Ubuntu keeps the kernel before the current one. If that works, look at what the update did: `less /var/log/apt/history.log`.

## The emergency shell

Log in with root's password. On Ubuntu, root usually has none. Then press `e` in GRUB's menu and add this to the end of the line that starts with `linux`. It's for one start only:

| Add | Gives you |
|---|---|
| `systemd.unit=rescue.target` | few services, with login |
| `systemd.unit=emergency.target` | almost nothing, `/` is read-only |
| `init=/bin/bash` | a shell in place of systemd, without any password |

With the last two, begin with `mount -o remount,rw /`. After `init=/bin/bash`, end with `sync` and `reboot -f`.

> [!NOTE]
> So everybody who reaches the console can become root. Only an encrypted disk helps against that.

## The usual causes

**`/etc/fstab`.** A disk that's gone stops the start. This finds mistakes before they hurt:

```text
# cp /etc/fstab /root/fstab.good
# echo 'UUID=0a1b2c3d-0000-4000-8000-00000000feed /data ext4 defaults 0 2' >> /etc/fstab
# findmnt --verify | tail -4

0 parse errors, 2 errors, 1 warning
   [E] unreachable on boot required target: No such file or directory
   [E] unreachable on boot required source: UUID=0a1b2c3d-0000-4000-8000-00000000feed
   [W] your fstab has been modified, but systemd still uses the old version;
       use 'systemctl daemon-reload' to reload
# cp /root/fstab.good /etc/fstab
```

Write `nofail,x-systemd.device-timeout=10s` for every disk that the system can do without.

**A full disk.** Many services can't start. See [free a full disk](/linux-reference/how-to-free-a-full-disk).

**A broken file system.** `fsck -y /dev/sda2`, and only while it isn't mounted.

**A service that hangs.** `systemctl list-jobs` shows what everybody's waiting for.

## A second system

Start from a USB stick or the rescue system of the provider, or attach the disk to another virtual machine. Then work inside the broken system:

```bash
lsblk -f                          # which one is it?
sudo mount /dev/vdb1 /mnt
sudo mount /dev/vdb15 /mnt/boot/efi   # if there's one
for d in dev proc sys run; do sudo mount --rbind "/$d" "/mnt/$d"; done
sudo chroot /mnt /bin/bash

apt install --reinstall linux-image-generic
update-initramfs -u -k all
update-grub
```

If the disk could be dying, copy it first with `ddrescue`, and work on the copy.

## What did the last start say?

```text
$ journalctl --list-boots --no-pager | tail -2 | cut -c 1-99
IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY
  0 ed65da1c2a504eeb8aa507b0b2c865d3 Thu 2026-12-24 19:27:34 UTC Thu 2026-12-24 19:40:58 UTC
$ journalctl -b -p err --no-pager -o cat | sort | uniq -c | sort -rn | head -3 | cut -c 1-99
      6 Could not connect to 91.189.91.113:4460 (4.ntp.ubuntu.com) : Connection refused
      6 Could not connect to 91.189.91.112:4460 (3.ntp.ubuntu.com) : Connection refused
      6 Could not connect to 91.189.91.111:4460 (ntp-bootstrap.ubuntu.com) : Connection refused
$ systemctl --failed --no-pager --no-legend | head -3
$ systemd-analyze | tail -1
graphical.target reached after 43.351s in userspace.
```

`journalctl -b -1 -e` shows the end of the start before this one. From a second system: `journalctl -D /mnt/var/log/journal -b -1`.

## Before the next restart

`findmnt --verify`, `sshd -t`, `netplan try`, and a look at `df -h /boot`. Restart while you have time to repair it, and not on a Friday evening. [Level 4 of Linux full scale](/tracks/linux-full-scale) builds a system that goes back to the last good version by itself.

---
title: Packages
group: The system
summary: apt and dpkg - find, install, hold, undo, see where a file comes from, check that files are unchanged, repositories and their keys, and the same commands in other distributions.
---
| Command | Does |
|---|---|
| `sudo apt update` | fetches the lists. Installs nothing |
| `apt list --upgradable` | what's new |
| `sudo apt upgrade` | updates, and never removes a package |
| `sudo apt full-upgrade` | may also remove some |
| `apt search X`, `apt show X` | find, describe |
| `sudo apt install X=1.2-3` | exactly this version |
| `sudo apt remove X`, `purge X` | without, or with, its settings |
| `sudo apt autoremove` | what nobody needs any more |
| `sudo apt-mark hold X` | never update this one |
| `apt-get -s install X` | only says what would happen |

In scripts, use `apt-get` with `-y`, and set `DEBIAN_FRONTEND=noninteractive`. `apt` warns you that its output may change.

```text
$ dpkg -S /usr/bin/ss
iproute2: /usr/bin/ss
$ dpkg -L iproute2 | grep bin/ | head -3
/usr/bin/ip
/usr/bin/lnstat
/usr/bin/netshaper
$ dpkg -l openssh-server | tail -1 | awk '{ print $1, $2, $3 }'
ii openssh-server 1:10.2p1-2ubuntu3.8
$ apt-cache policy openssh-server | head -3
openssh-server:
  Installed: 1:10.2p1-2ubuntu3.8
  Candidate: 1:10.2p1-2ubuntu3.8
$ apt-mark showmanual | wc -l
166
```

`ii` means installed. `rc` means removed, with settings left behind.

## Are the files still what was installed?

```text
$ echo '# x' | sudo tee -a /usr/share/doc/iproute2/copyright > /dev/null
$ dpkg --verify iproute2
??5??????   /usr/share/doc/iproute2/copyright
$ sudo sed -i '$d' /usr/share/doc/iproute2/copyright; dpkg --verify iproute2 && echo unchanged
unchanged
```

`5` means that the checksum differs. A `c` after it marks a settings file, where that's normal.

## What happened when?

`/var/log/apt/history.log` has every run with its command line, and `zgrep ' upgrade ' /var/log/dpkg.log*` every single package.

## A repository of somebody else

```text
# /etc/apt/sources.list.d/tool.sources
Types: deb
URIs: https://packages.example.com/apt
Suites: stable
Components: main
Signed-By: /etc/apt/keyrings/tool.asc
```

`Signed-By` limits the key to this one repository. Without it, whoever has the key could replace any package on your machine.

> [!PITFALL]
> `curl https://... | sudo bash` runs whatever is there at this moment, as root. Download it, read it, and then run it.

## After an update

`cat /var/run/reboot-required` says if a restart is needed, and `sudo needrestart -r l` which services still use old libraries.

## Elsewhere

| | Debian, Ubuntu | Fedora, Red Hat | Alpine | Arch |
|---|---|---|---|---|
| install | `apt install` | `dnf install` | `apk add` | `pacman -S` |
| update all | `apt upgrade` | `dnf upgrade` | `apk upgrade` | `pacman -Syu` |
| who owns a file? | `dpkg -S` | `rpm -qf` | `apk info -W` | `pacman -Qo` |
| verify | `dpkg --verify` | `rpm -V` | `apk audit` | `pacman -Qkk` |

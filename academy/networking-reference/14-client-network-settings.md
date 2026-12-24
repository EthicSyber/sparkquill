---
title: Network settings on Windows, macOS and Linux
group: Addressing
summary: Finding and changing the address, gateway and DNS server on each system, and five checks that show where a connection breaks.
decks: [network-connectivity]
labs: [windows-network-checks, linux-networking, windows-wifi-client]
tags: [network-basics, troubleshooting, windows, macos, linux, ccna]
---
"The network is down" often means: this one computer has a wrong setting. Every computer needs the same four, whatever system it runs.

| Setting | Without it, or with a wrong one |
|---|---|
| **IP address** | nothing works |
| **Subnet mask** (or prefix) | some addresses work, and others don't |
| **Default gateway** | the own subnet works, and nothing beyond it |
| **DNS server** | addresses work, and names don't |

Usually all four come from [DHCP](/networking-reference/dhcp).

## See the settings

| | Windows | macOS | Linux |
|---|---|---|---|
| Address and mask | `ipconfig` | `ifconfig en0` | `ip addr` |
| Everything, with DNS and DHCP | `ipconfig /all` | `ipconfig getpacket en0` | `nmcli device show` or `networkctl status` |
| Gateway | `route print` | `netstat -rn` | `ip route` |
| DNS servers in use | `ipconfig /all` | `scutil --dns` | `resolvectl status` |
| MAC addresses of neighbors | `arp -a` | `arp -a` | `ip neigh` |

In PowerShell, `Get-NetIPConfiguration` shows address, gateway and DNS server together.

`en0` is often the Wi-Fi on a Mac, but not always: `networksetup -listallhardwareports` tells you. On Linux, `nmcli` belongs to NetworkManager, which most desktops use. Many servers use systemd-networkd, and there it is `networkctl`.

```text
$ ip addr show enp0s1
2: enp0s1: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue state UP group default qlen 1000
    link/ether da:80:5c:f9:c5:95 brd ff:ff:ff:ff:ff:ff
    inet 192.168.10.50/24 scope global enp0s1
       valid_lft forever preferred_lft forever
$ ip route
default via 192.168.10.1 dev enp0s1
192.168.10.0/24 dev enp0s1 proto kernel scope link src 192.168.10.50
```

- `UP` means that the interface is on, and `LOWER_UP` that it has a signal from the other end.
- The address is 192.168.10.50/24, and the gateway is 192.168.10.1.

## Read the address

| You see | It means |
|---|---|
| 192.168.x.x, 10.x.x.x, 172.16 to 172.31 | a private address, probably fine |
| **169.254.x.x** | nobody answered DHCP |
| 127.0.0.1 | the computer itself: every computer has it, so it tells you nothing about the network |
| an address from another range than your colleague's | wrong VLAN, wrong Wi-Fi, or a foreign DHCP server |
| fe80::... | an IPv6 link-local address, which every interface has |

Windows and macOS give themselves a 169.254 address when DHCP fails. Many Linux systems just have no IPv4 address then.

## Five checks, from the inside out

1. **Own address:** is there one, and is it from the right range?
2. **Gateway:** `ping 192.168.10.1`. If this fails, look at the cable, the VLAN or the Wi-Fi.
3. **Far away:** ping an address on the internet. If this fails and the gateway answers, look at the gateway or beyond.
4. **Name:** `nslookup www.example.com`. If only this fails, it is DNS.
5. **The service itself:** is the port open?

The first check that fails shows you where to look.

> [!PITFALL]
> A ping without an answer doesn't prove that a computer is off. Many firewalls block ping, also the one in Windows. Look in the ARP table: if the MAC address of a neighbor is there, it did answer at layer 2.

| | Windows | macOS | Linux |
|---|---|---|---|
| Ping four times | `ping 192.168.10.1` | `ping -c 4 192.168.10.1` | `ping -c 4 192.168.10.1` |
| The routers on the way | `tracert -d 198.51.100.10` | `traceroute -n 198.51.100.10` | `traceroute -n 198.51.100.10` |
| Ask DNS | `nslookup NAME` | `dig NAME` | `dig NAME` |
| Test a port | `Test-NetConnection HOST -Port 443` | `nc -vz HOST 443` | `nc -vz HOST 443` |

## Get a new address from DHCP

| System | Command |
|---|---|
| Windows | `ipconfig /release`, then `ipconfig /renew` |
| macOS | System Settings, Network, the connection, Details, TCP/IP, **Renew DHCP Lease** |
| Linux with NetworkManager | `nmcli connection up "NAME"` |
| Linux with networkd | `sudo networkctl renew enp0s1` |

## Set an address by hand

Servers and printers get a fixed address. Take one that DHCP doesn't give out, or two devices will have the same one some day.

> [!NOTE]
> Don't do this over a remote connection. One mistake, and you can't reach the computer any more. To practise, use a virtual machine.

**Windows**, in PowerShell as administrator:

```powershell
New-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 192.168.10.50 -PrefixLength 24 -DefaultGateway 192.168.10.1
Set-DnsClientServerAddress -InterfaceAlias "Ethernet" -ServerAddresses 192.168.10.5
```

The first command also turns DHCP off on this interface.

**macOS:**

```bash
networksetup -listallnetworkservices
sudo networksetup -setmanual "Ethernet" 192.168.10.50 255.255.255.0 192.168.10.1
sudo networksetup -setdnsservers "Ethernet" 192.168.10.5
```

Back to DHCP: `sudo networksetup -setdhcp "Ethernet"`, and `-setdnsservers "Ethernet" empty`.

**Ubuntu Server** uses Netplan. The settings are in a file in `/etc/netplan/`:

```yaml
network:
  version: 2
  ethernets:
    enp0s1:
      dhcp4: false
      addresses:
        - 192.168.10.50/24
      routes:
        - to: default
          via: 192.168.10.1
      nameservers:
        addresses: [192.168.10.5]
```

`sudo netplan try` turns it on, and goes back by itself if you don't confirm within two minutes. `sudo netplan apply` turns it on for good.

**Linux with NetworkManager:**

```bash
nmcli connection modify "Wired connection 1" ipv4.method manual ipv4.addresses 192.168.10.50/24 ipv4.gateway 192.168.10.1 ipv4.dns 192.168.10.5
nmcli connection up "Wired connection 1"
```

> [!TIP]
> `ip addr add` and `ip route add` also change the settings, but only until the next restart. That is good for a quick test, and a trap if you forget it.

## Typical mistakes

| What the user says | What it often is |
|---|---|
| "I reach the printer, but not the internet" | wrong or missing gateway |
| "I reach some servers, others not" | wrong mask |
| "The website works by its address only" | wrong DNS server |
| "It worked until I came back from the other office" | a fixed address that belongs there |
| "It says the address is in use" | two devices with the same one: a fixed address inside the DHCP range |

A gateway must be in the computer's own subnet. 192.168.10.140/25 can't use 192.168.10.1, because its subnet starts at .128.

## Check yourself

:::answer A PC has 169.254.18.7. The colleague next to it works. What do you check?
Whether the port or the Wi-Fi puts this PC in the right VLAN, then the cable. DHCP itself works, because the colleague has an address.
:::

:::answer A laptop pings 192.168.10.1 and 198.51.100.10, but no website opens by name. Which setting is it?
The DNS server.
:::

:::answer You set an address on a Linux server with `ip addr add`. The next morning, after a restart, it is gone. Why?
The command changes only the running system. Write the address into Netplan or NetworkManager.
:::

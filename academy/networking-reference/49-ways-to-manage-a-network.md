---
title: Ways to manage a network
group: Operations
summary: Command line, controllers, cloud and code compared, management paths that still work in an outage, and APIs with JSON.
decks: [network-operations]
tags: [device-management, cisco-ios, automation, ccna]
---
With five switches, you log in to each one. With five hundred, that no longer works. This page compares the ways, because most networks use more than one.

| Way | You | Good at | Weak at |
|---|---|---|---|
| **Command line** | log in to each device | finding faults, small networks | many devices, always the same |
| **Controller** | set a rule in one place | the same policy everywhere | it must be looked after itself |
| **Cloud-managed** | use the vendor's website | many small sites | needs the internet, and a licence |
| **Code** | write files that describe the network | reviews, history, repeating | you have to learn the tools |

## Device by device

Each device has three **planes**:

| Plane | Its job | Example |
|---|---|---|
| **Data** plane | moves the packets | forwarding, NAT |
| **Control** plane | works out where they should go | OSPF, spanning tree |
| **Management** plane | lets you in | SSH, SNMP, HTTPS |

In a traditional network, each device has all three and decides for itself. You bring them together by typing the right thing everywhere.

Someone fixes a problem at night, by hand, on one switch, and tells nobody. After a year, no two switches are the same. This is **configuration drift**.

## With a controller

A **controller** knows the whole network. You tell it what you want, and it sets up the devices.

```text
      your programs, the web page
                 |        northbound: REST API
          +------+------+
          | controller  |
          +------+------+
                 |        southbound: NETCONF, RESTCONF, SSH
      switches, routers, access points
```

- **Northbound** is the side towards people and programs.
- **Southbound** is the side towards the devices.

| Cisco product | Manages |
|---|---|
| **Catalyst Center** (once DNA Center) | campus switches and wireless |
| **Catalyst SD-WAN Manager** | the links between branches |
| **Meraki dashboard** | devices through the cloud |

If the controller is off, the network usually goes on with the last settings. You just can't change anything. Wireless is the exception: access points in local mode need their controller for the clients' traffic.

Controllers often build a **fabric**: the **underlay** is the physical network with simple routing, and the **overlay** puts virtual networks on top, in tunnels such as VXLAN.

## In the cloud

The devices connect out to the vendor's cloud and fetch their settings. A new switch in a branch only needs power and internet, and nobody with technical knowledge has to go there.

The users' traffic does *not* go through the cloud. So if the internet link fails, local traffic goes on, with the last known settings. What stops: changes, monitoring, and perhaps logins that need the cloud.

## As code

The network is described in text files, and a tool such as [Ansible](/networking-reference/automation-with-ansible) or Terraform makes it real. The files are in **Git**:

- You see who changed what, when and why.
- A colleague reads the change before it goes live.
- You can go back to yesterday.
- The tool finds drift, because it compares.

Keep passwords out of the files, or encrypt them.

## In-band and out-of-band

| | In-band | Out-of-band |
|---|---|---|
| Path | the same network as the users | a separate way |
| Examples | SSH to the switch's address | console cable, management port, console server with a mobile link |
| In an outage | gone too | still works |

> [!PITFALL]
> You change an access list or a trunk over SSH, and lock yourself out. Type `reload in 10` first. If you lose the connection, the router restarts in 10 minutes with the saved configuration. If all is well, type `reload cancel`, and only then save.

Whatever the path: use SSH and HTTPS, never Telnet and HTTP, which send passwords in plain text. Put management into a VLAN of its own, and let an access list say who may enter.

## How programs talk to devices

`show` output is made for people. Programs want data.

| Protocol | Over | Data |
|---|---|---|
| **NETCONF** | SSH, TCP 830 | XML |
| **RESTCONF** | HTTPS | JSON or XML |
| [SNMP](/networking-reference/snmp) | UDP 161 | single values, mostly to read |

NETCONF and RESTCONF use **YANG**, a language that describes which settings exist and what they may contain.

A **REST API** uses the methods of the web:

| Method | Does | Letter |
|---|---|---|
| GET | read | R |
| POST | create | C |
| PUT | replace | U |
| PATCH | change a part | U |
| DELETE | remove | D |

The letters are **CRUD**: create, read, update, delete. This asks a router for one setting:

```bash
curl -u ops -H "Accept: application/yang-data+json" https://r1.example.com/restconf/data/Cisco-IOS-XE-native:native/logging/monitor/severity
```

```json
{
  "Cisco-IOS-XE-native:severity": "informational"
}
```

| Answer | Meaning |
|---|---|
| 200 | it worked |
| 201 | created |
| 400 | the request is wrong |
| 401 | you aren't logged in |
| 403 | you are, but you may not |
| 404 | there is nothing at this address |
| 500 | the server has a problem |

## Read JSON

```json
{
  "hostname": "SW1",
  "vlans": [10, 20],
  "uplink": { "port": "Gi1/0/24", "up": true }
}
```

- `{ }` is an **object**: pairs of key and value.
- `[ ]` is an **array**: a list in order.
- Text is in double quotes. Numbers, `true`, `false` and `null` aren't.
- A comma stands between pairs, and none after the last one.

Here, the value of `port` inside `uplink` is `Gi1/0/24`.

## Check yourself

:::answer A company has 300 shops with one switch and one access point each, and no technicians there. Which way fits?
Cloud-managed. Someone plugs the devices in, and they fetch their settings.
:::

:::answer The core switch is unreachable over SSH, because routing is broken. How do you get in?
Out-of-band: through the console or a separate management network.
:::

:::answer A program gets a 403 from the controller's API. Is the password wrong?
No, that would be a 401. The user is known but isn't allowed to do this.
:::

---
title: Virtual machines and containers
group: Virtualization
summary: Hypervisors, what containers share, virtual switches, the port of a virtualization host, and what VRFs do for routers.
decks: [network-design, ccna-switching]
tags: [network-basics, virtualization, ccna]
---
A server that runs one program is bored most of the time. **Virtualization** lets many systems share it. For the network, that means: behind one switch port there may be fifty computers.

## Virtual machines

A **hypervisor** gives each virtual machine (VM) its share of CPU, memory, disk and network. Each VM has its own operating system and its own virtual network card, with its own MAC address. To the network it is a separate computer.

| Type | Runs | Examples | Used |
|---|---|---|---|
| **1** | directly on the hardware | VMware ESXi, Microsoft Hyper-V, KVM | data centers |
| **2** | as a program on an operating system | VirtualBox, VMware Workstation | your laptop |

VMs are also easy to copy, move to another host, and set back to an earlier state.

## Containers

A **container** holds one program with everything it needs, but no operating system kernel. All containers on a host share the **kernel of the host**. Docker is the best-known tool to build and run them. Kubernetes runs them on many hosts.

| | Virtual machine | Container |
|---|---|---|
| Brings along | a whole operating system | a program and its libraries |
| Size | gigabytes | often megabytes |
| Starts in | tens of seconds or more | about a second |
| Kernel | its own | the host's |
| Separation | strong | weaker, because the kernel is shared |
| Can run | another operating system | programs for the host's kernel |

They also go together: in most clouds, the containers run inside VMs.

> [!NOTE]
> On Windows and macOS, Docker Desktop starts a small Linux VM, and your Linux containers run in there. A Linux container always needs a Linux kernel.

## The network inside the host

The hypervisor has a **virtual switch**. It works like a real one: it forwards by MAC address, and it knows VLANs.

```text
   VM1 (VLAN 10)   VM2 (VLAN 10)   VM3 (VLAN 20)
        |               |               |
   +----+---------------+---------------+----+
   |             virtual switch              |
   +-------------------+---------------------+
                       | uplink (trunk)
                    real switch
```

- VM1 to VM2: same VLAN, same host. The frames never leave the server, so the real switch doesn't see them.
- VM1 to VM3: different VLANs. The frames go out to a router or a layer 3 switch, and come back.

This matters for finding faults. A packet capture on the real switch shows nothing of the first case.

Containers usually sit behind a small network of their own on the host, a **bridge**. They reach the outside through NAT with the host's address. To let others in, you **publish** a port:

```bash
docker run -d -p 8080:80 nginx
```

Port 8080 of the host now leads to port 80 of the container. Two containers can both use port 80 inside, but they can't share port 8080 of the host.

## The switch port of a host

VMs in three VLANs need all three on the cable, so the port is a **trunk**:

```text
SW1(config)# interface g1/0/24
SW1(config-if)# description VM-HOST-1
SW1(config-if)# switchport mode trunk
SW1(config-if)# switchport trunk allowed vlan 10,20,30
SW1(config-if)# spanning-tree portfast trunk
```

> [!PITFALL]
> **Port security** with its default of one MAC address shuts this port as soon as a second VM sends something. Leave it off here, or set a limit that fits.

When a VM moves to another host, its MAC address appears on another port. That is normal. It works only if the new port carries the same VLAN.

One cable is one point of failure for fifty VMs. Give the virtual switch two uplinks, best to two switches.

## Routers can be shared too: VRF

A **VRF** is a separate routing table on the same router. Two customers can both use 10.0.0.0/24, and their packets never meet.

```text
R1# show ip route vrf CUSTOMER-A
R1# ping vrf CUSTOMER-A 10.0.0.5
```

Think of it as VLANs for routing: a VLAN splits a switch, and a VRF splits a router. Without the word `vrf`, a command looks only at the normal table, which is a common reason for "the route is missing".

## In the cloud

| Model | You still look after |
|---|---|
| **IaaS**, infrastructure | the operating system and everything on it |
| **PaaS**, platform | your program and its data |
| **SaaS**, software | only users and settings |

## Check yourself

:::answer A new VM has no network. The other VMs on the host are fine. The new one is in VLAN 40. What do you check first?
Whether VLAN 40 exists on the switch and is allowed on the trunk to the host.
:::

:::answer Why can't a Linux host run a Windows program in a container without a VM?
Containers use the kernel of the host, and the program needs a Windows kernel.
:::

:::answer Two VMs on one host talk to each other, and your capture on the switch is empty. Is something wrong?
No. In the same VLAN, the virtual switch forwards the frames inside the host.
:::

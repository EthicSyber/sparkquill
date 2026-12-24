---
title: Spanning tree protection
group: Switching
summary: PortFast for fast edge ports, and BPDU guard, root guard, loop guard and BPDU filter, with where each one belongs.
decks: [ccna-switching]
labs: [cisco-spanning-tree]
tags: [switching, cisco-ios, stp, ccna]
---
Spanning tree trusts every switch that speaks to it. These features make edge ports faster, and keep an unexpected switch from changing your network.

| Feature | Where | What it does |
|---|---|---|
| PortFast | ports to PCs, printers, phones | forwards at once |
| BPDU guard | the same ports | shuts the port if a switch appears |
| Root guard | ports to switches that must never be root | blocks a better root |
| Loop guard | root and alternate ports | stops a port from opening when BPDUs go missing |
| BPDU filter | almost nowhere | stops sending or reading BPDUs |

## PortFast

A normal port waits 30 seconds before it forwards. A PC may have given up on DHCP by then. With PortFast, the port forwards at once.

It has a second effect. When a normal port goes up or down, the switch reports a **topology change**, and all switches forget their MAC addresses early and flood more. A PortFast port doesn't cause that.

```text
SW1(config)# interface g1/0/5
SW1(config-if)# switchport mode access
SW1(config-if)# spanning-tree portfast
```

For all access ports at once: `spanning-tree portfast default`. In newer releases the word is `spanning-tree portfast edge default`. In `show spanning-tree`, the port then says `Edge`.

> [!PITFALL]
> PortFast doesn't switch spanning tree off, but on a cable to another switch it can cause a loop for a moment. Use it for end devices only. The `trunk` form is for a server that carries several VLANs, not for another switch.

## BPDU guard

A PC never sends a BPDU. If one arrives on an edge port, somebody connected a switch. BPDU guard shuts the port at once and marks it **err-disabled**.

```text
SW1(config-if)# spanning-tree bpduguard enable
```

Or on every PortFast port: `spanning-tree portfast bpduguard default`.

To bring the port back, remove the switch, then:

```text
SW1# show interfaces status err-disabled
SW1# configure terminal
SW1(config)# interface g1/0/5
SW1(config-if)# shutdown
SW1(config-if)# no shutdown
```

The switch can also try again by itself:

```text
SW1(config)# errdisable recovery cause bpduguard
SW1(config)# errdisable recovery interval 300
```

## Root guard

Put root guard on ports that lead to switches which must never become the root. If a better BPDU arrives there, the port goes to **root-inconsistent** and stops forwarding. When those BPDUs stop, it recovers by itself.

```text
SW1(config-if)# spanning-tree guard root
```

BPDU guard refuses every switch. Root guard allows a switch, but not as the root.

## Loop guard

A fiber link has two strands. If one breaks, a switch may still send but no longer hear. A blocked port that hears no BPDUs thinks the way is free, opens, and makes a loop. Loop guard puts it in **loop-inconsistent** instead.

```text
SW1(config)# spanning-tree loopguard default
```

Root guard and loop guard can't be used on the same port.

## BPDU filter

On one interface, `spanning-tree bpdufilter enable` stops BPDUs both ways. That is as good as no spanning tree, and a loop there isn't noticed. The global form for PortFast ports is safer: if a BPDU does arrive, the port goes back to normal spanning tree.

## Check yourself

:::answer Someone connects a small switch to a wall socket, and the socket goes dead. What happened?
BPDU guard. The port is err-disabled. Take the switch away, then use `shutdown` and `no shutdown`.
:::

:::answer A branch switch with priority 0 is connected to your distribution switch. Which feature keeps your root in place, and still lets the branch work later?
Root guard. The port blocks as long as the better BPDUs arrive, and recovers after you fix the priority.
:::

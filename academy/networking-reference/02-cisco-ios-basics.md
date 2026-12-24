---
title: Getting around Cisco IOS
group: Start here
summary: The command modes, help and Tab, short commands, saving the configuration, and three settings that make the console pleasant.
decks: [ccna-labs]
labs: [cisco-ios-basics]
tags: [device-management, cisco-ios, ccna]
---
Routers and switches from Cisco run IOS, or its newer form IOS XE. You type commands at a prompt, and the prompt tells you which **mode** you are in. A command only works in its own mode.

## The modes

| Prompt | Mode | What you do there | How you get in |
|---|---|---|---|
| `R1>` | User EXEC | look at basic status | log in |
| `R1#` | Privileged EXEC | every `show`, `copy`, `debug` and `reload` | `enable` |
| `R1(config)#` | Global configuration | settings for the whole device | `configure terminal` |
| `R1(config-if)#` | Interface configuration | settings for one interface | `interface g0/0` |
| `R1(config-line)#` | Line configuration | the console and remote lines | `line con 0`, `line vty 0 4` |
| `R1(config-router)#` | Router configuration | a routing protocol | `router ospf 1` |

`exit` goes up one level. `end` or Ctrl+Z goes straight back to `R1#`. `disable` goes from `R1#` to `R1>`.

> [!TIP]
> To run a `show` command while you are in a configuration mode, put `do` in front: `do show ip interface brief`.

## Help and short commands

- `?` right after letters lists the commands that start with them: `cl?` shows `clear` and `clock`.
- `?` after a space lists what can come next: `clock set ?` asks for the time.
- **Tab** finishes a word when only one command fits.
- You don't have to finish words at all. `conf t` works because no other command fits those letters. If more than one fits, IOS answers `% Ambiguous command`.

Three error messages tell you what went wrong:

| Message | Meaning |
|---|---|
| `% Ambiguous command` | type more letters |
| `% Incomplete command.` | something has to follow |
| `% Invalid input detected at '^' marker.` | the word at the `^` is wrong, or you are in the wrong mode |

## Two configurations

- The **running configuration** is what the device does now. It is in RAM, so a restart loses it.
- The **startup configuration** is in NVRAM. The device loads it when it starts.

A change works at once, but it only survives a restart after you save it:

```text
R1# configure terminal
R1(config)# hostname BRANCH1
BRANCH1(config)# end
BRANCH1# copy running-config startup-config
Destination filename [startup-config]?
Building configuration...
[OK]
```

To undo a setting, type the same command with `no` in front.

## Filter long output

```text
R1# show running-config | include hostname
R1# show running-config | section line con 0
R1# show running-config | begin router ospf
```

`include` keeps matching lines, `section` keeps whole blocks, and `begin` starts at the first match.

## Three settings for a calmer console

```text
R1(config)# no ip domain-lookup
R1(config)# line con 0
R1(config-line)# logging synchronous
R1(config-line)# exec-timeout 10 0
```

- `no ip domain-lookup`: without it, IOS takes a mistyped word for a host name, asks DNS for it, and makes you wait.
- `logging synchronous`: a log message no longer lands in the middle of your typing. IOS prints it, then shows your line again.
- `exec-timeout 10 0`: minutes, then seconds. Ten minutes is the default. `exec-timeout 0 0` never logs you out, so keep it for a lab.

## Check yourself

:::answer You changed the host name and the power went out. What is the name after the restart?
The old one, unless you saved. The change was only in the running configuration.
:::

:::answer You type an interface command and get "Invalid input". The spelling is right. What do you check?
The prompt. You are probably still at `R1#` or `R1(config)#` instead of `R1(config-if)#`.
:::

:::answer What is the difference between `sh?` and `show ?`
`sh?` lists commands that start with *sh*. `show ?` lists what can follow `show`.
:::

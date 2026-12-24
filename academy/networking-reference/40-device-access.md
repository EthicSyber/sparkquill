---
title: Passwords, SSH and AAA
group: Security
summary: Protecting the console and remote access, how IOS stores passwords, setting up SSH, privilege levels, and RADIUS and TACACS+.
decks: [ccna-security]
labs: [cisco-secure-access, cisco-aaa-tacacs]
tags: [device-management, network-security, cisco-ios, ssh, aaa, ccna]
---
Whoever can log in to a router controls the network. So: a personal account for everyone, SSH only, and strong password hashes.

## The ways in

| Line | What it is |
|---|---|
| `line con 0` | the console port, with a cable to the device |
| `line aux 0` | an old port for a modem, on some routers |
| `line vty 0 4` | five remote sessions, for SSH or Telnet. Many devices have `vty 0 15` |

| On the line | Asks for |
|---|---|
| `login` | the password set on that line |
| `login local` | a user name and password from the device |
| `no login` | nothing at all |

With `login` and no password, the VTY lines refuse everyone: `Password required, but none set`.

## How passwords are stored

| Type | Made by | How safe |
|---|---|---|
| 0 | `password` | plain text |
| 7 | `service password-encryption` | broken: tools reverse it in a second |
| 5 | `secret` on older releases | MD5 hash, too weak today |
| 8 | `algorithm-type sha256` | good |
| 9 | `algorithm-type scrypt` | good, and Cisco calls it the stronger one |

```text
R1(config)# enable algorithm-type scrypt secret Long-Example-Phrase
R1(config)# username anna privilege 15 algorithm-type scrypt secret Another-Long-Phrase
R1(config)# service password-encryption
```

- Use `secret`, never `password`. If both `enable` forms are set, the secret wins.
- `service password-encryption` only hides plain passwords from someone who looks over your shoulder. Turning it off doesn't bring the old text back.
- From IOS XE 16.12, a type 5 entry is changed to type 9.

`privilege 15` puts a user straight at `R1#`. Level 1 is `R1>`. The levels between them can be given their own commands.

## Set up SSH

Telnet sends everything as plain text, the password too. SSH encrypts it. It needs a name, a domain, a key and a user:

```text
R1(config)# hostname R1
R1(config)# ip domain-name example.com
R1(config)# username anna algorithm-type scrypt secret Another-Long-Phrase
R1(config)# crypto key generate rsa modulus 2048
R1(config)# ip ssh version 2
R1(config)# line vty 0 4
R1(config-line)# login local
R1(config-line)# transport input ssh
R1(config-line)# exec-timeout 10 0
```

`transport input ssh` is what turns Telnet off. Do the same for `line vty 5 15` if the device has them.

> [!NOTE]
> Use a key of at least 2048 bits. Older books say 1024, but IOS XE 17.11 and later refuse a shorter key and turn SSH off.

Test it from a second window before you close the first: `ssh -l anna 10.1.1.1`. Then check with `show ip ssh` and `show ssh`.

To allow logins only from the administrators' network, put an access list on the lines:

```text
R1(config)# access-list 10 permit 10.1.99.0 0.0.0.255
R1(config)# line vty 0 4
R1(config-line)# access-class 10 in
```

## AAA

| Letter | Question |
|---|---|
| **Authentication** | who are you? |
| **Authorization** | what may you do? |
| **Accounting** | what did you do? |

With a hundred devices, nobody wants a hundred copies of each account. A central server answers for all of them, with one of two protocols:

| | RADIUS | TACACS+ |
|---|---|---|
| From | open standard | Cisco |
| Transport | UDP 1812 and 1813 | TCP 49 |
| Encrypts | only the password | the whole message body |
| The three As | authentication and authorization together | all three apart |
| Best for | users on the network: Wi-Fi, 802.1X, VPN | administrators on devices, command by command |

```text
R1(config)# aaa new-model
R1(config)# tacacs server TAC1
R1(config-server-tacacs)# address ipv4 10.1.99.5
R1(config-server-tacacs)# key Shared-Example-Key
R1(config-server-tacacs)# exit
R1(config)# aaa authentication login default group tacacs+ local
```

The word `local` at the end is your way in when the server is down. It is used only if the server doesn't *answer*, not if it says no.

> [!PITFALL]
> `aaa new-model` changes the login on all lines at once. Create a local user first, or you can lock yourself out.

## Proof of who you are

- something you **know**: a password or PIN
- something you **have**: a phone or a token
- something you **are**: a fingerprint

Two of the *same* kind, such as a password and a PIN, are not multi-factor.

People and doors count too. The exam asks about **user awareness** (posters, mails, fake phishing), **training**, and **physical access** (locked racks, badges).

## Check yourself

:::answer SSH doesn't start, and `crypto key generate rsa` complains. What is missing?
Usually the host name or the domain name. The key gets its name from both.
:::

:::answer Your team must log every command that an administrator types. RADIUS or TACACS+?
TACACS+. It handles authorization and accounting for each command.
:::

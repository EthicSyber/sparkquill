---
title: Copying files with SCP and SFTP
group: Security
summary: Why TFTP and FTP aren't enough, backing up a configuration over SSH, the router as an SCP server, and a safe IOS update.
decks: [network-operations]
labs: [cisco-file-transfer]
tags: [device-management, network-security, cisco-ios, ssh, scp, ccna]
---
You copy files to and from network devices for two reasons: to **save the configuration**, and to **update the software**. A configuration holds password hashes, addresses and your whole design. So nobody on the way should be able to read it, or change it.

| Protocol | Port | Login | Encrypted |
|---|---|---|---|
| TFTP | UDP 69 | none | no |
| FTP | TCP 21, and 20 for data | yes, in plain text | no |
| **SCP** | TCP 22 | the one of SSH | yes |
| **SFTP** | TCP 22 | the one of SSH | yes |

SCP and SFTP both run inside **SSH**. SFTP can also list, rename and delete files, and it isn't FTP with a lock: only the name is similar.

> [!NOTE]
> FTPS is something else again: FTP with TLS. It has nothing to do with SSH.

## The device copies to a server

Here the router is the client, and the server is a computer that accepts SSH.

```text
R1# copy running-config scp://ops@10.0.99.30/R1.cfg
R1# copy scp://ops@10.0.99.30/IMAGE.bin flash:
```

The order is always **from**, then **to**. IOS asks for the password and for whatever you left out.

Many IOS XE versions can use SFTP in the same way. Say first from which interface the connection should come:

```text
R1(config)# ip ssh source-interface g0/0
R1(config)# end
R1# copy running-config sftp://ops@10.0.99.30/R1.cfg
```

> [!PITFALL]
> `scp://ops:password@10.0.99.30/...` works too, but then the password stands in the command history, and perhaps in the logs. Leave it out and type it when IOS asks.

## A computer copies to the device

Now the router is the server. That takes SSH, a user with privilege level 15, and one line:

```text
R1(config)# username ops privilege 15 algorithm-type scrypt secret Str0ng-Phrase
R1(config)# ip scp server enable
```

If the router uses AAA, it must also know what the user may do. Without this line you get "Privilege denied", even with the right password:

```text
R1(config)# aaa new-model
R1(config)# aaa authentication login default local
R1(config)# aaa authorization exec default local
```

Then, on your computer:

```bash
scp -O IMAGE.bin ops@10.0.99.1:flash:IMAGE.bin
scp -O ops@10.0.99.1:flash:/R1.cfg .
```

The second line fetches a file from flash. To get the running configuration this way, write it there first: `copy running-config flash:R1.cfg`. Delete that file afterwards.

> [!NOTE]
> Why `-O`? Since OpenSSH 9.0, the command `scp` speaks the SFTP protocol. IOS has an SCP server, but no SFTP server. `-O` brings the old way back. Without it, the copy fails although SSH works.

Turn the server off again if you don't need it: `no ip scp server enable`.

## Between computers

```text
$ sftp ops@10.0.99.30
sftp> cd backup
sftp> put R1.cfg
Uploading R1.cfg to /home/ops/backup/R1.cfg
sftp> ls -l
sftp> bye
```

`put` sends, `get` fetches. When you connect for the first time, SSH shows the server's **fingerprint**. Compare it with the real one before you say yes. If it changes later, stop: either the server is new, or someone is between you and it.

## Update IOS safely

1. **Look:** `show version` tells the version and the image in use, and `dir flash:` tells the free space.
2. **Save:** copy the configuration and the old image to the server.
3. **Copy** the new image to flash.
4. **Check** that it arrived whole.
5. **Choose** it for the next start, and save.
6. **Restart** in the maintenance window, then look at `show version` again.

For step 4, compare this result with the value on Cisco's download page. A damaged image can leave you with a router that doesn't start:

```text
R1# verify /sha512 flash:IMAGE.bin
```

For step 5:

```text
R1(config)# no boot system
R1(config)# boot system flash:IMAGE.bin
R1(config)# end
R1# copy running-config startup-config
```

The `boot system` lines are tried from top to bottom. An old line above the new one wins, so remove it first. Keep the old image until the new one has proved itself.

Newer switches and routers with IOS XE often run in *install mode*. There, one command does steps 3 to 6: `install add file ... activate commit`.

## Bring a configuration back

| Command | Does |
|---|---|
| `copy scp: running-config` | **merges**: lines that the file doesn't have stay active |
| `copy scp: startup-config` | replaces the file for the next start |
| `configure replace flash:R1.cfg` | makes the running configuration **equal** to the file |

After an accident, a merge is often not what you want: the wrong lines are still there.

## It doesn't work

| You see | Look at |
|---|---|
| Connection refused | is SSH on? Does an access list on the lines block you? |
| Privilege denied | level 15, or `aaa authorization exec` |
| Permission denied | user name or password |
| It connects, then the copy fails at once | `ip scp server enable`, and `scp -O` |
| No space left on device | `dir flash:` |
| Very slow | normal on some devices, because the processor does the encryption |

## Check yourself

:::answer Which two of these encrypt the file on its way: TFTP, SCP, FTP, SFTP?
SCP and SFTP. Both run inside SSH.
:::

:::answer You restore yesterday's configuration with `copy scp: running-config`, but a wrong access list from today is still there. Why?
The copy merges. A line that is only in the running configuration stays. Use `configure replace`.
:::

:::answer Your user can log in with SSH, but `scp` says "Privilege denied". What is missing?
Privilege level 15 for the user. With AAA, also `aaa authorization exec default local`.
:::

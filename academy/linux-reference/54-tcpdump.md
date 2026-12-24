---
title: Watching packets with tcpdump
group: The network
summary: Capturing the right packets, filters, reading the flags, saving for Wireshark, and what a healthy, refused and silent connection look like.
---
```text
$ sudo timeout 3 tcpdump -ni eth0 -c 4 'tcp port 80 and host 198.51.100.80' 2>/dev/null > /tmp/cap & sleep 1; curl -s http://198.51.100.80/ > /dev/null; wait; cut -c 1-99 /tmp/cap
19:37:09.155457 IP 192.0.2.10.49032 > 198.51.100.80.80: Flags [S], seq 1231325972, win 64240, optio
19:37:09.155509 IP 198.51.100.80.80 > 192.0.2.10.49032: Flags [S.], seq 3129681173, ack 1231325973,
19:37:09.155516 IP 192.0.2.10.49032 > 198.51.100.80.80: Flags [.], ack 1, win 63, options [nop,nop,
19:37:09.155551 IP 192.0.2.10.49032 > 198.51.100.80.80: Flags [P.], seq 1:78, ack 1, win 63, option
```

The flags tell the story: `[S]` a connection starts, `[S.]` the answer, `[.]` received, `[P.]` data, `[F.]` the end, `[R]` or `[R.]` refused or broken off.

| Option | Does |
|---|---|
| `-n` | doesn't look up names. Always use it |
| `-i eth0`, `-i any` | which interface |
| `-c 100` | stops after 100 packets |
| `-w f.pcap`, `-r f.pcap` | into a file for Wireshark, from a file |
| `-A`, `-X` | shows the contents as text, as hex and text |
| `-v`, `-e` | more details, hardware addresses |
| `-G 3600 -W 24 -w %H.pcap` | a new file every hour, for a day |

## Filters

| Filter | Fits |
|---|---|
| `host 192.0.2.20`, `net 192.0.2.0/24` | an address, a network, in either direction |
| `src host A and dst port 443` | one direction |
| `port 53`, `portrange 8000-8100` | ports |
| `tcp[tcpflags] & tcp-syn != 0` | the start of connections |
| `icmp`, `arp`, `udp`, `ip6` | kinds of packets |
| `not port 22` | without your own SSH session |

Put the filter in single quotes, because of the `(` and the `&`.

## Three pictures

| You see | It means |
|---|---|
| `[S]`, `[S.]`, `[.]` | connected |
| `[S]`, `[R.]` | refused: nothing listens there |
| `[S]`, `[S]`, `[S]` with longer and longer pauses | no answer: a firewall, or the way back is broken |

Capture **on both sides**. If the `[S]` arrives at the server and its `[S.]` never reaches you, the way back is the problem.

> [!PITFALL]
> A capture holds everything that isn't encrypted, passwords included. Keep it short, keep it safe, and capture only where you're allowed to.

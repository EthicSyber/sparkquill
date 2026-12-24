---
title: DNS and curl
group: The network
summary: Asking for names with dig and resolvectl, how a name becomes an address, curl for requests, headers, times and APIs, and looking at a certificate.
---
```text
$ dig +short blog.sparkbox.example
www.sparkbox.example.
198.51.100.80
$ dig +noall +answer sparkbox.example MX
sparkbox.example.       300     IN      MX      10 mail.sparkbox.example.
$ dig +short -x 198.51.100.80
www.sparkbox.example.
$ getent hosts www.sparkbox.example
198.51.100.80   www.sparkbox.example
```

| Command | Asks |
|---|---|
| `dig NAME A`, `AAAA`, `MX`, `TXT`, `NS` | for this type |
| `dig @192.0.2.53 NAME` | this server |
| `dig +trace NAME` | from the root down, without any cache |
| `dig +short`, `+noall +answer` | with less around it |
| `resolvectl status`, `resolvectl query NAME` | which servers are used, and what `systemd-resolved` says |
| `sudo resolvectl flush-caches` | forgets the answers |
| `getent hosts NAME` | the way that programs ask, with `/etc/hosts` |

**`dig` doesn't look into `/etc/hosts`**, and programs do. If `dig` and `getent` give different answers, that's the reason. `/etc/nsswitch.conf` has the order.

In the full output, look at `status:`. `NOERROR` with no answer means that the name exists, but not with this type. `NXDOMAIN` means that there's no such name. `SERVFAIL` means that the server has trouble, often with DNSSEC.

## curl

```text
$ curl -s http://www.sparkbox.example/
<h1>Hello from the other side</h1>
$ curl -sI http://www.sparkbox.example/ | head -3
HTTP/1.1 200 OK
Server: nginx/1.28.3 (Ubuntu)
Date: Thu, 24 Dec 2026 19:37:05 GMT
$ curl -s -o /dev/null -w '%{http_code} connected after %{time_connect}s, done after %{time_total}s\n' http://www.sparkbox.example/
200 connected after 0.001199s, done after 0.001489s
$ curl -sf http://www.sparkbox.example/nope; echo "status $?"
status 22
```

| Option | Does |
|---|---|
| `-f` or `--fail-with-body` | a 404 or 500 counts as an error. **Without it, the status is 0** |
| `-sS` | no progress, but errors |
| `-L` | follows redirects |
| `-o FILE`, `-O` | into a file, with the name from the address |
| `-I`, `-v` | only the headers, everything |
| `-H 'Accept: application/json'` | a header |
| `--json '{"a":1}'` | sends JSON with `POST` |
| `-d 'a=1'`, `-F 'f=@pic.png'` | a form, a file |
| `--connect-timeout 5 --max-time 30` | gives up |
| `--retry 5 --retry-all-errors` | tries again |
| `--resolve NAME:443:192.0.2.20` | uses this address for the name. For testing before you change DNS |

In scripts: `curl -fsSL --max-time 30`.

> [!PITFALL]
> A password or token in the command line is visible to everybody with `ps`. Put it into a file that only you can read, and use `-H @file` or `--netrc-file`.

## Certificates

```bash
openssl s_client -connect example.org:443 -servername example.org </dev/null 2>/dev/null |
  openssl x509 -noout -subject -issuer -enddate
```

`curl -v` shows the same in its output. `-k` switches the check off. Never use it in anything that stays.

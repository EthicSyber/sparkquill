---
title: "LX10: Hardening"
group: "Part 3: Networks, logs and defence"
summary: Close every door that doesn't need to be open, from SSH and the firewall to sudo rules, lock out guessers, and write a script that notices when something changes back.
labs: [linux-hardening]
---
## What you'll build

A server with only the doors open that it needs, and `hardcheck.sh`, which compares the machine with your rules and reports what's off. Run it every day, and you'll notice when somebody opens a door again.

## What you'll learn

- Deciding what to protect, and from whom
- SSH: keys only, no root, a short list of people
- A firewall with `ufw`
- `sudo` rules that give one right and not all of them
- Fail2ban against guessing, and `auditd` for a record of who changed what
- Checking a machine against a list

> [!PITFALL]
> This lesson can lock you out. Use the practice machine. On a real server, keep a second SSH session open while you change SSH or the firewall, test with a **new** one, and only then close the old one. Know where your provider's console is before you need it.

## Step 1: think first

**Hardening** means taking away what isn't needed. Before you change anything, answer three questions:

| Question | For a small web server |
|---|---|
| What's worth protecting? | customer data, the site itself, the good name of the address |
| Who comes by? | mostly programs that try every address on the internet, now and then a person |
| How would they get in? | a guessed password, an old program with a known hole, something that was never meant to be public |

Those three ways in cover most break-ins on small servers. So the order is: updates, logins, open ports. [LX7](/tracks/linux-foundations/lx07-disks-packages-updates) dealt with updates. Look at the machine as it is now:

```text
$ sudo ss -tlnp | awk '{ print $4, $6 }'
Local Peer
0.0.0.0:80 users:(("nginx",pid=309,fd=5),("nginx",pid=308,fd=5),("nginx",pid=307,fd=5),("nginx",pid=306,fd=5),("nginx",pid=305,fd=5))
0.0.0.0:22 users:(("sshd",pid=350,fd=3),("systemd",pid=1,fd=58))
127.0.0.54:53 users:(("systemd-resolve",pid=174,fd=20))
127.0.0.53%lo:53 users:(("systemd-resolve",pid=174,fd=18))
0.0.0.0:8000 users:(("python3",pid=346,fd=3))
$ getent passwd | grep -E '/(ba)?sh$'
root:x:0:0:root:/root:/bin/bash
ubuntu:x:1000:1000:Ubuntu:/home/ubuntu:/bin/bash
maya:x:1001:1001::/home/maya:/bin/bash
$ sudo sshd -T | grep -E '^(passwordauthentication|permitrootlogin|x11forwarding|maxauthtries) '
maxauthtries 6
permitrootlogin prohibit-password
passwordauthentication yes
x11forwarding yes
```

There's a web server on port 80, as planned. Port 8000 is something that a colleague started "just for a moment". Maya has a password, and SSH accepts it. From another machine:

```text
web1$ curl -s http://sparkbox:8000/ | grep title
<title>Directory listing for /</title>
```

> [!NOTE]
> The commands with `web1$` run on the second machine from [LX8](/tracks/linux-foundations/lx08-networking). Always check from outside. A machine that looks at itself doesn't see its own firewall.

## Step 2: SSH

The settings are in `/etc/ssh/sshd_config`, but leave that file alone. Put yours in a file of its own in `/etc/ssh/sshd_config.d/`. For each setting the **first** value that SSH finds counts, and this folder is read first, in the order of the names. A low number such as `10-` wins over the `50-cloud-init.conf` that many cloud images have.

Is your own key in `~/.ssh/authorized_keys`? Check now, because in a moment there's no other way in:

```text
$ wc -l ~/.ssh/authorized_keys
1 /home/ubuntu/.ssh/authorized_keys
```

```text
# keys only, no root, and only the people on this list
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
AllowUsers ubuntu

# less to attack
X11Forwarding no
MaxAuthTries 3
LoginGraceTime 30
```

```text
$ cd ~/hard
$ sudo cp 10-hardening.conf /etc/ssh/sshd_config.d/
$ sudo sshd -t && echo 'no mistakes'
no mistakes
$ sudo systemctl try-reload-or-restart ssh
$ sudo sshd -T | grep -E '^(passwordauthentication|permitrootlogin|allowusers|maxauthtries) '
maxauthtries 3
permitrootlogin no
passwordauthentication no
allowusers ubuntu
```

`sshd -t` looks for mistakes, and `sshd -T` prints what's really in force. Trust `-T` and not the file, because another file may have been faster. Now test it from outside, with a key and as Maya:

```text
web1$ ssh ubuntu@sparkbox 'echo in with the key'
in with the key
web1$ ssh maya@sparkbox
maya@sparkbox: Permission denied (publickey).
```

Maya isn't even asked for a password. If they need to get in, they give you a public key, and you add their name to `AllowUsers`.

> [!TIP]
> Moving SSH to another port keeps the log quieter, but it isn't protection. A scan finds the new port in seconds.

## Step 3: the firewall

A firewall decides which packets may come in at all. The kernel does the work, and `ufw` is Ubuntu's simple way to tell it what to do. The order matters: **first** allow SSH, **then** switch it on.

```text
$ sudo ufw default deny incoming
Default incoming policy changed to 'deny'
(be sure to update your rules accordingly)
$ sudo ufw default allow outgoing
Default outgoing policy changed to 'allow'
(be sure to update your rules accordingly)
$ sudo ufw allow OpenSSH
Rules updated
$ sudo ufw allow 80/tcp comment 'web site'
Rules updated
$ sudo ufw --force enable
Firewall is active and enabled on system startup
$ sudo ufw status verbose
Status: active
Logging: on (low)
Default: deny (incoming), allow (outgoing), deny (routed)
New profiles: skip

To                         Action      From
--                         ------      ----
22/tcp (OpenSSH)           ALLOW IN    Anywhere
80/tcp                     ALLOW IN    Anywhere                   # web site
```

`--force` skips the question whether you're sure. Leave it out when you type this by hand.

```text
web1$ curl -s http://sparkbox/
<h1>sparkbox</h1>
web1$ curl -s -m 3 http://sparkbox:8000/; echo "status $?"
status 28
```

The site works. The forgotten server on port 8000 doesn't answer, and status 28 is `curl`'s "timed out". It still runs, so switch it off as well. A firewall is the second line of defence and not a reason to leave things running:

```text
$ sudo pkill -f 'http.server 8000'
```

Rules can be narrower. A database should only answer the machine that uses it:

```text
$ sudo ufw allow from 192.0.2.20 to any port 5432 proto tcp comment 'database for web1'
Rule added
$ sudo ufw status numbered
Status: active

     To                         Action      From
     --                         ------      ----
[ 1] OpenSSH                    ALLOW IN    Anywhere
[ 2] 80/tcp                     ALLOW IN    Anywhere                   # web site
[ 3] 5432/tcp                   ALLOW IN    192.0.2.20                 # database for web1
$ sudo ufw --force delete 3
Rule deleted
```

What `ufw` blocks is in the kernel log. Look with `journalctl -k -g 'UFW BLOCK'`.

> [!PITFALL]
> Docker writes its own firewall rules and goes round `ufw`. A container started with `-p 5432:5432` is open to the world even when `ufw` says no. Write `-p 127.0.0.1:5432:5432`, and check from outside.

Many providers have a firewall in their control panel too. Use both. One mistake then isn't enough to open a door.

## Step 4: sudo, but not for everything

Being in the group `sudo` means being root. A program that puts a new version of the site in place needs only one thing: to restart the web server. Give it that and no more:

```text
# deploy may restart the web server, and nothing else
deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart nginx, /usr/bin/systemctl reload nginx
```

Read it as: **deploy**, on **ALL** machines, may act as **root**, without a password, for exactly these two commands. Always let `visudo` check the file before it goes live, because a mistake in there can leave everybody without `sudo`:

```text
$ sudo useradd --system --create-home --shell /bin/bash deploy
$ sudo visudo -cf deploy.sudoers
deploy.sudoers: parsed OK
$ sudo install -m 440 deploy.sudoers /etc/sudoers.d/deploy
$ sudo -iu deploy sudo systemctl restart nginx && echo restarted
restarted
$ sudo -iu deploy sudo -n systemctl stop nginx
sudo: I'm sorry deploy. I'm afraid I can't do that
$ sudo -iu deploy sudo -n cat /etc/shadow
sudo: I'm sorry deploy. I'm afraid I can't do that
```

> [!PITFALL]
> Many harmless commands can start others. With `sudo` rights for `find`, `vim`, `less`, `tar` or `git`, somebody is root one line later:

```text
$ echo 'deploy ALL=(root) NOPASSWD: /usr/bin/find' | sudo tee /etc/sudoers.d/careless > /dev/null
$ sudo -iu deploy sudo find /etc/hostname -exec whoami \;
root
$ sudo rm /etc/sudoers.d/careless
```

Where a job is more than one fixed command, write a small script. It must belong to root, and `deploy` must not be able to change it. Then allow only that script.

> [!INTERVIEW]
> "What is least privilege?" Everybody, and every program, gets only the rights they need for their job. If one of them is taken over, the damage stops there. Services under their own user, narrow `sudo` rules and databases on `127.0.0.1` are three examples.

Remove rights that nobody uses any more. An old account is a door without anybody watching it:

```text
$ getent group sudo
sudo:x:27:ubuntu
$ sudo usermod --lock --expiredate 1 maya
$ sudo passwd --status maya
maya L 2026-12-23 0 99999 7 -1
```

`--lock` only stops the password. `--expiredate 1` closes the account, so a key doesn't work either.

## Step 5: lock out the guessers

With keys only, guessing is pointless, but it still fills your logs. **Fail2ban** reads them and blocks an address after a few failures. Install it with `sudo apt install fail2ban`. Your settings go in `jail.local`:

```ini
[DEFAULT]
# never lock yourself out: your own addresses
ignoreip = 127.0.0.1/8 ::1 192.0.2.0/24

[sshd]
maxretry = 4
findtime = 10m
bantime = 1h
# somebody who comes back stays out longer each time
bantime.increment = true
```

```text
$ sudo cp jail.local /etc/fail2ban/jail.local
$ sudo systemctl restart fail2ban
$ sleep 3; sudo fail2ban-client status sshd
Status for the jail: sshd
|- Filter
|  |- Currently failed: 0
|  |- Total failed:     0
|  `- Journal matches:  _SYSTEMD_UNIT=ssh.service + _COMM=sshd
`- Actions
   |- Currently banned: 0
   |- Total banned:     0
   `- Banned IP list:
```

Now `203.0.113.50` tries some names:

```text
$ sudo fail2ban-client status sshd
Status for the jail: sshd
|- Filter
|  |- Currently failed: 0
|  |- Total failed:     4
|  `- Journal matches:  _SYSTEMD_UNIT=ssh.service + _COMM=sshd
`- Actions
   |- Currently banned: 1
   |- Total banned:     1
   `- Banned IP list:   203.0.113.50
$ sudo grep -h -E 'Ban|Found' /var/log/fail2ban.log | tail -n 5
2026-12-23 01:35:37,658 fail2ban.filter         [1042]: INFO    [sshd] Found 203.0.113.50 - 2026-12-23 01:35:37
2026-12-23 01:35:38,658 fail2ban.filter         [1042]: INFO    [sshd] Found 203.0.113.50 - 2026-12-23 01:35:38
2026-12-23 01:35:39,658 fail2ban.filter         [1042]: INFO    [sshd] Found 203.0.113.50 - 2026-12-23 01:35:39
2026-12-23 01:35:40,907 fail2ban.filter         [1042]: INFO    [sshd] Found 203.0.113.50 - 2026-12-23 01:35:40
2026-12-23 01:35:41,001 fail2ban.actions        [1042]: NOTICE  [sshd] Ban 203.0.113.50
```

The fifth try gets no answer from SSH at all. If you ban somebody by mistake, `sudo fail2ban-client set sshd unbanip ADDRESS` lets them in again.

Newer versions of OpenSSH have a small version of this built in, `PerSourcePenalties`, which makes an address wait after failures. Fail2ban remembers for longer, and it can watch nginx and others too.

## Step 6: who changed that?

In [LX9](/tracks/linux-foundations/lx09-logs), `sudo bash` hid everything that came after it. **auditd** sees more, because it asks the kernel. Install it with `sudo apt install auditd`, and save these rules as `/etc/audit/rules.d/hardening.rules`:

```text
# who changed the accounts, the sudo rules or the SSH settings?
-a always,exit -F arch=b64 -F path=/etc/passwd -F perm=wa -F key=accounts
-a always,exit -F arch=b64 -F path=/etc/shadow -F perm=wa -F key=accounts
-a always,exit -F arch=b64 -F dir=/etc/sudoers.d -F perm=wa -F key=sudo-rules
-a always,exit -F arch=b64 -F dir=/etc/ssh -F perm=wa -F key=ssh-settings

# every command that a logged-in person runs as root, also inside "sudo bash"
-a always,exit -F arch=b64 -S execve -F euid=0 -F auid>=1000 -F auid!=unset -F key=root-commands
```

`perm=wa` means "written to, or its rights changed". `auid` is the **audit user**, the person who logged in. It stays the same after `sudo`, so the log shows that it was Tom and not only "root". On ARM machines write `arch=b64` just the same.

```bash
sudo augenrules --load
sudo auditctl -l
sudo ausearch -k accounts -i
sudo aureport --auth --summary
```

`ausearch` finds entries by the key at the end of the rule, and `-i` turns numbers into names. `aureport` sums up. Start with a few rules like these. A rule for every command of every user writes so much that nobody reads it.

> [!NOTE]
> `auditd` needs the real kernel of a machine. It works in Multipass and on a cloud server, but not in a container, and that's why there's no output here.

## Step 7: what else is there?

Two more searches are worth doing on every machine you take over. Files that everybody can write to, and programs that run with root's rights no matter who starts them (**setuid**, from [LX3](/tracks/linux-foundations/lx03-users-and-permissions)):

```text
$ sudo find /etc /usr/local /opt -xdev -type f -perm -0002
$ sudo find / -xdev -type f -perm -4000 2> /dev/null
/usr/lib/cargo/bin/sudo
/usr/lib/cargo/bin/su
/usr/lib/openssh/ssh-keysign
/usr/lib/dbus-1.0/dbus-daemon-launch-helper
/usr/bin/gpasswd
/usr/bin/chfn
/usr/bin/umount
/usr/bin/mount
/usr/bin/passwd
/usr/bin/chsh
/usr/bin/su
/usr/bin/sudo.ws
```

The first list should be empty. The second is short on a fresh Ubuntu. Save it. If a new name turns up one day, find out why.

## Project: hardcheck.sh

A server doesn't stay as you left it. Somebody opens a port for a test, an update brings a new setting, a colleague adds an account. This is called **drift**. The script knows how the server should be and reports every difference.

The rules for one server are in a file of their own, so the same script works everywhere:

```bash
# what this server should look like
PORTS="22 80 443"             # TCP ports that others may reach
ADMINS="ubuntu"               # the only members of the group sudo
DIRS="/etc /usr/local /opt"   # no file in here may be writable by everyone
```

Check SSH with `sshd -T`, the firewall with `ufw status verbose`, the open ports with `ss -tlnpH`, then accounts, updates and files. Don't stop at the first problem, count them. End with status 1 if there's at least one, and with 2 if the script couldn't look at all.

:::hint
`${address##*:}` cuts off everything up to the last colon. That turns `0.0.0.0:22` and `[::]:22` into `22`.
:::

:::solution
```bash
#!/bin/bash
# hardcheck.sh - compare this server with the rules in hardcheck.conf
# usage: sudo bash hardcheck.sh [CONFIG]     status 0: all good, 1: something is off, 2: could not check
set -uo pipefail
config=${1:-$(dirname "$0")/hardcheck.conf}
PORTS='' ADMINS='' DIRS=''
# shellcheck source=hardcheck.conf
source "$config" || exit 2

bad=0
good() { echo "ok    $1"; }
off() { echo "OFF   $1"; bad=$((bad + 1)); }

ssh_settings=$(sshd -T 2> /dev/null) || { echo 'cannot read the SSH settings: run this with sudo' >&2; exit 2; }
want() {   # want SETTING VALUE
    local now
    now=$(awk -v name="$1" '$1 == name { print $2 }' <<< "$ssh_settings")
    if [[ $now == "$2" ]]; then good "ssh: $1 is $2"; else off "ssh: $1 is ${now:-not set}, should be $2"; fi
}
listed() { [[ " $2 " == *" $1 "* ]]; }   # listed WORD "SEVERAL WORDS"

# SSH
want passwordauthentication no
want kbdinteractiveauthentication no
want permitrootlogin no
want x11forwarding no

# The firewall
firewall=$(ufw status verbose 2> /dev/null)
if [[ $firewall == *'Status: active'* && $firewall == *'deny (incoming)'* ]]; then
    good 'firewall: on, and closed unless a rule opens it'
else
    off 'firewall: not on, or open by default'
fi

# Listening programs that others could reach
before=$bad
while read -r address program; do
    port=${address##*:}
    case $address in 127.* | '[::1]'*) continue ;; esac
    listed "$port" "$PORTS" || off "port $port: open, but not on the list ($program)"
done < <(ss -tlnpH | awk '{ print $4, $6 }' | sort -u)
[[ $bad -gt $before ]] || good "ports: nothing listens apart from $PORTS"

# Accounts
others=$(getent passwd | awk -F: '$3 == 0 && $1 != "root" { print $1 }' | xargs)
if [[ -z $others ]]; then good 'accounts: only root has user number 0'; else off "accounts: $others has the rights of root"; fi
empty=$(getent shadow | awk -F: '$2 == "" { print $1 }' | xargs)
if [[ -z $empty ]]; then good 'accounts: none without a password'; else off "accounts: $empty can log in with an empty password"; fi
before=$bad
for user in $(getent group sudo | cut -d : -f 4 | tr , ' '); do
    listed "$user" "$ADMINS" || off "accounts: $user is in the group sudo, but not on the list"
done
[[ $bad -gt $before ]] || good "accounts: the admins are $ADMINS"

# Updates
if [[ $(apt-config dump APT::Periodic::Unattended-Upgrade) == *'"1"'* ]]; then
    good 'updates: installed automatically'
else
    off 'updates: not automatic'
fi

# Files that everybody can change
read -ra dirs <<< "$DIRS"
open_files=$(find "${dirs[@]}" -xdev -type f -perm -0002 | head -n 5 | xargs)
if [[ -z $open_files ]]; then good "files: none writable by everyone in $DIRS"; else off "files: everyone can write to $open_files"; fi

echo
if [[ $bad -eq 0 ]]; then echo 'all as it should be'; else echo "$bad off"; exit 1; fi
```

- `source` runs the settings file, so it must belong to root on a real server.
- `while read ... done < <(...)` keeps the loop in the same shell. After `... | while read`, the changes to `bad` would be lost, as you saw in [LX5](/tracks/linux-foundations/lx05-bash-scripts).
- "I couldn't check" gets its own status. A check that fails silently is worse than none.
:::

```text
$ sudo bash hardcheck.sh
ok    ssh: passwordauthentication is no
ok    ssh: kbdinteractiveauthentication is no
ok    ssh: permitrootlogin is no
ok    ssh: x11forwarding is no
ok    firewall: on, and closed unless a rule opens it
ok    ports: nothing listens apart from 22 80 443
ok    accounts: only root has user number 0
ok    accounts: none without a password
ok    accounts: the admins are ubuntu
ok    updates: installed automatically
ok    files: none writable by everyone in /etc /usr/local /opt

all as it should be
```

Now let it drift, the way it happens in real life:

```text
$ sudo ufw disable
Firewall stopped and disabled on system startup
$ sudo usermod -aG sudo maya
$ (python3 -m http.server 8000 > /dev/null 2>&1 &)
$ sleep 1; sudo bash hardcheck.sh | grep -v '^ok'
OFF   firewall: not on, or open by default
OFF   port 8000: open, but not on the list (users:(("python3",pid=1413,fd=3)))
OFF   accounts: maya is in the group sudo, but not on the list

3 off
```

Three changes, three lines. Put it right again:

```text
$ sudo ufw --force enable
Firewall is active and enabled on system startup
$ sudo gpasswd -d maya sudo
Removing user maya from group sudo
$ pkill -f 'http.server 8000'
$ sudo bash hardcheck.sh | tail -n 1
all as it should be
```

How do you test a script like this without wrecking a server for each case? With **stand-ins**: small programs called `sshd`, `ufw` and so on, which come first in `PATH` and print whatever the test needs. The script can't tell the difference:

```bash
#!/bin/bash
# check.sh - test hardcheck.sh on an invented server. Nothing on this machine is changed.
# Small stand-ins for sshd, ufw, ss, getent and apt-config come first in PATH and print files that we choose.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
bad=0

mkdir "$work/bin" "$work/files"
for command in sshd ufw ss apt-config; do
    printf '#!/bin/bash\ncat "%s/%s.txt"\n' "$work" "$command" > "$work/bin/$command"
done
# shellcheck disable=SC2016  # $1 belongs to the script that is being written
printf '#!/bin/bash\ncat "%s/$1.txt"\n' "$work" > "$work/bin/getent"
chmod +x "$work/bin/"*

good_server() {
    printf '%s no\n' passwordauthentication kbdinteractiveauthentication permitrootlogin x11forwarding > "$work/sshd.txt"
    printf 'Status: active\nDefault: deny (incoming), allow (outgoing)\n' > "$work/ufw.txt"
    printf 'LISTEN 0 128 %s 0.0.0.0:* users:(("%s"))\n' 0.0.0.0:22 sshd 127.0.0.1:5432 postgres > "$work/ss.txt"
    printf 'root:x:0:0\nubuntu:x:1000:1000\n' > "$work/passwd.txt"
    printf 'root:*:1\nubuntu:!:1\n' > "$work/shadow.txt"
    echo 'sudo:x:27:ubuntu' > "$work/group.txt"
    echo 'APT::Periodic::Unattended-Upgrade "1";' > "$work/apt-config.txt"
    printf 'PORTS="22"\nADMINS="ubuntu"\nDIRS="%s/files"\n' "$work" > "$work/test.conf"
    rm -f "$work/files/"*
}
expect() {   # expect "what" STATUS TEXT, then start again with a good server
    local out status=0
    out=$(PATH="$work/bin:$PATH" bash "$here/hardcheck.sh" "$work/test.conf" 2>&1) || status=$?
    if [[ $status -eq $2 && $out == *"$3"* ]]; then echo "ok    $1"; else echo "FAIL  $1: status $status"; echo "$out"; bad=1; fi
    good_server
}

good_server
expect 'a good server passes' 0 'all as it should be'
sed -i 's/^passwordauthentication no/passwordauthentication yes/' "$work/sshd.txt"
expect 'passwords for SSH' 1 'passwordauthentication is yes'
echo 'Status: inactive' > "$work/ufw.txt"
expect 'no firewall' 1 'OFF   firewall'
echo 'LISTEN 0 128 0.0.0.0:6379 0.0.0.0:* users:(("redis"))' >> "$work/ss.txt"
expect 'a database open to the world' 1 'port 6379'
echo 'LISTEN 0 128 [::]:6379 [::]:* users:(("redis"))' >> "$work/ss.txt"
expect 'the same with IPv6' 1 'port 6379'
echo 'helper:x:0:0' >> "$work/passwd.txt"
expect 'a second root' 1 'helper has the rights of root'
echo 'guest::1' >> "$work/shadow.txt"
expect 'an empty password' 1 'guest can log in'
echo 'sudo:x:27:ubuntu,sysupdate' > "$work/group.txt"
expect 'an unknown admin' 1 'sysupdate is in the group sudo'
echo 'APT::Periodic::Unattended-Upgrade "0";' > "$work/apt-config.txt"
expect 'no automatic updates' 1 'updates: not automatic'
touch "$work/files/job.sh"; chmod 666 "$work/files/job.sh"
expect 'a file that everyone can change' 1 'job.sh'
printf '#!/bin/bash\nexit 1\n' > "$work/bin/sshd"
expect 'without sudo it says so' 2 'run this with sudo'
if [[ $bad -eq 0 ]]; then echo 'all checks passed'; else exit 1; fi
```

```text
$ bash check.sh
ok    a good server passes
ok    passwords for SSH
ok    no firewall
ok    a database open to the world
ok    the same with IPv6
ok    a second root
ok    an empty password
ok    an unknown admin
ok    no automatic updates
ok    a file that everyone can change
ok    without sudo it says so
all checks passed
```

> [!CHALLENGE]
> Add a check for setuid programs: compare the ones on the machine with a saved list, and report each new one.

:::hint
`comm -13 OLD NEW` prints the lines that are only in the second file. Both must be sorted.
:::

:::solution
Save the list once, on a machine that you trust:

```bash
sudo find / -xdev -type f -perm -4000 2> /dev/null | sort | sudo tee /etc/hardcheck.setuid
```

Then add this before the last part of the script:

```bash
# Programs that run with root's rights
new=$(comm -13 /etc/hardcheck.setuid <(find / -xdev -type f -perm -4000 2> /dev/null | sort) | xargs)
if [[ -z $new ]]; then good 'setuid: nothing new'; else off "setuid: new since the list was made: $new"; fi
```
:::

## Quick reference

| Job | Command |
|---|---|
| SSH settings in force | `sudo sshd -T` |
| test, then reload | `sudo sshd -t && sudo systemctl try-reload-or-restart ssh` |
| allow, switch on, look | `sudo ufw allow OpenSSH`, `sudo ufw enable`, `sudo ufw status numbered` |
| for one address only | `sudo ufw allow from ADDRESS to any port PORT proto tcp` |
| test a `sudo` rule | `sudo visudo -cf FILE`, `sudo -l -U USER` |
| close an account | `sudo usermod --lock --expiredate 1 USER` |
| who's banned, let them back | `sudo fail2ban-client status sshd`, `... set sshd unbanip ADDRESS` |
| audit entries by key | `sudo ausearch -k KEY -i` |

For a longer list, read the **CIS Benchmark** for Ubuntu. `lynis` (`sudo apt install lynis`, then `sudo lynis audit system`) goes through a few hundred points by itself. Don't follow either blindly. Ask of each point what it protects you from.

## Self-check

1. You set `PasswordAuthentication no` in `/etc/ssh/sshd_config`, but SSH still asks for passwords. Why?

:::answer
A file in `/etc/ssh/sshd_config.d/` probably says `yes`. It's read first, and the first value wins. `sudo sshd -T | grep passwordauthentication` shows what's in force. Or you forgot to reload.
:::

2. In which order do you set up `ufw` on a server that you reach by SSH?

:::answer
First `ufw allow OpenSSH`, then `ufw enable`, then test with a new connection while the old one stays open. The other way round, you lock yourself out.
:::

3. A developer asks for `sudo` rights for `less`, to read log files. What do you do?

:::answer
Say no to that rule: `less` can start a shell, which would be a root shell. Put them in the group `adm` instead. It may read `/var/log` without `sudo`.
:::

4. Fail2ban is running. Can you leave passwords switched on?

:::answer
Better not. An attacker with a thousand addresses gets a few guesses from each, and never reaches the limit. Keys stop guessing altogether.
:::

## Checkpoint

Your server has one way in for people, one port for visitors, and a script that tells you when that changes. The [hardening lab](/labs/linux-hardening) hands you a server that somebody else set up. In [LX11](/tracks/linux-foundations/lx11-ship-it) you put everything together.

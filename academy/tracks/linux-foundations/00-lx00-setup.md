---
title: "LX0: Set up your Linux machine"
group: "Part 1: The shell"
summary: Get a real Ubuntu server you can break and rebuild in a minute, on a Mac, Windows or Linux computer, then open its shell, install the tools and edit your first file.
labs: [bash-basics]
---
## What you'll learn

- Create a small Linux **virtual machine** (VM) on your own computer
- Read the shell's prompt and run a few first commands
- Install software with `apt`
- Write a file with `nano`
- Save the machine's state, so no mistake is permanent

## Checklist

- [ ] a Linux machine called `sparkbox`, running Ubuntu 26.04
- [ ] you can open its shell and `whoami` answers `ubuntu`
- [ ] `tree --version` works, so you've installed something
- [ ] you know how to start again if you break it

## Why a separate machine?

This track deletes files, creates users, fills disks and changes firewalls. You learn that by doing it, and you want to do it somewhere that doesn't matter. A virtual machine is a complete computer that runs inside a window of your own: it has its own disk, users and network address. Break it, throw it away, make another.

macOS has a similar shell, but it isn't Linux. Many commands take different options, and it has no `systemd`, `apt` or `ufw`. Use the VM even if a command seems to work on your Mac.

> [!NOTE]
> The examples use **Ubuntu 26.04 LTS**, and every output in this track comes from a machine running it. Debian is nearly the same. On Fedora, Rocky or Arch the ideas are identical, but the package commands and some paths differ.

## Create the machine

Pick the row that fits your computer:

| You have | Use |
|---|---|
| a Mac (Apple Silicon or Intel) | Multipass, below |
| Windows | Multipass, or WSL (see further down) |
| Linux on your desktop | Multipass, so your own system stays safe |
| none of these will run | the smallest Ubuntu server from any cloud provider |

**Multipass** is Canonical's free tool for small Ubuntu machines. On macOS and Windows, download the installer from [canonical.com/multipass/install](https://canonical.com/multipass/install) and run it. On Linux, use `sudo snap install multipass`. Then, in your computer's own terminal:

```bash
multipass launch 26.04 --name sparkbox --cpus 2 --memory 2G --disk 10G
multipass shell sparkbox
```

The first command downloads Ubuntu, so it takes a few minutes once. The second one puts you inside. From here on, everything you type runs on the Linux machine, until you leave with `exit`.

These are the commands for looking after it. They run on **your computer**, not inside the VM:

| Command | Does |
|---|---|
| `multipass list` | shows your machines and their addresses |
| `multipass shell sparkbox` | opens a shell |
| `multipass stop sparkbox`, `multipass start sparkbox` | turns it off, on |
| `multipass transfer notes.txt sparkbox:` | copies a file into its home folder |
| `multipass delete --purge sparkbox` | deletes it for good |

### On Windows with WSL

WSL runs Linux inside Windows. In PowerShell as administrator:

```powershell
wsl --install -d Ubuntu-26.04
```

Restart if it asks, open **Ubuntu** from the Start menu, and choose a username and password. Where this track says `ubuntu`, you'll see your own name. WSL shares its network with Windows, so a few outputs in the networking lessons will look different.

## Read the prompt

```text
ubuntu@sparkbox:~$
│      │        │└ $ an ordinary user (# means root, the administrator)
│      │        └ the folder you're in (~ is your home folder)
│      └ the machine
└ the user
```

In the lessons, a line that starts with `$` is a command. Type what comes **after** the `$`, then press Enter. Lines without it are the output. If a command is longer than one line, its other lines start with `>`.

Try these:

```text
$ whoami
ubuntu
$ hostname
sparkbox
$ head -n 1 /etc/os-release
PRETTY_NAME="Ubuntu 26.04.1 LTS"
$ uname -m
x86_64
$ date
Wed Dec 23 01:02:38 UTC 2026
```

`uname -m` shows the processor: `x86_64` for Intel and AMD, `aarch64` for Apple Silicon. Everything in this track works on both.

If a command seems stuck, **Ctrl+C** stops it. If the prompt has turned into a lone `>`, the shell is waiting for a closing quote; Ctrl+C gets you out of that too.

## Install the tools

Ubuntu installs software from its own **package** archive with `apt`. `apt update` downloads the current list of packages, and `apt install` fetches the ones you name:

```bash
sudo apt update
sudo apt install tree acl jq shellcheck
```

`sudo` runs one command as the administrator. On Multipass machines it doesn't ask for a password. On a normal server it asks for yours, and shows nothing while you type it.

Then bring everything up to date:

```bash
sudo apt upgrade
```

> [!TIP]
> Ubuntu 26.04 ships many basic commands (`ls`, `sort`, `sudo` and others) in new versions written in Rust. They take the same options as the older GNU ones, so older books and answers still apply. Now and then an error message or a date is worded differently.

## Write a file

`nano` is an editor that runs in the terminal. The bottom two lines show its keys, where `^` means Ctrl:

```bash
nano hello.sh
```

Type these two lines:

```bash
#!/bin/bash
echo "Hello from $(hostname)"
```

Press **Ctrl+O** then Enter to save, and **Ctrl+X** to leave. Then run it:

```text
$ bash hello.sh
Hello from sparkbox
```

You've written your first script. `$(hostname)` ran a command and put its answer into the text.

`vim` is on nearly every server as well. If you ever land in it by accident, press Esc, type `:q!` and press Enter to leave without saving.

> [!TIP]
> Longer files are easier to write in VS Code on your own computer. Save them there and copy them over with `multipass transfer`, or paste them into `nano`.

## Save the machine's state

A **snapshot** remembers the whole machine as it is now. Take one while it's clean:

```bash
multipass stop sparkbox
multipass snapshot sparkbox --name clean
multipass start sparkbox
```

After an experiment goes wrong, go back:

```bash
multipass stop sparkbox
multipass restore sparkbox.clean
multipass start sparkbox
```

> [!NOTE]
> Snapshots depend on the system Multipass uses underneath, and Apple's own virtualization doesn't offer them. If the command says they're not supported, don't worry: `multipass delete --purge sparkbox` and a new `launch` give you a fresh machine in about a minute. Every project in this track starts from a script, so you can always rebuild it.

## Self-check

1. The prompt ends in `#` instead of `$`. What does that tell you?

:::answer
You're `root`, the administrator, and nothing will stop a mistake. Leave with `exit`, and use `sudo` for single commands instead.
:::

2. Why run `sudo apt update` before `sudo apt install`?

:::answer
`update` refreshes the list of available packages; it doesn't install anything. With an old list, `apt` may look for versions that no longer exist, or miss the package altogether.
:::

3. You ran a command and the prompt doesn't come back. What do you press?

:::answer
Ctrl+C, which stops the running command. Inside a program that takes over the whole screen, use its own way out: `q` in `less`, Ctrl+X in `nano`, `:q!` in `vim`.
:::

## Checkpoint

You have a Linux machine to learn on and a way back if it breaks. [Bash basics](/labs/bash-basics) is a five-minute warm-up in the browser. Then [LX1](/tracks/linux-foundations/lx01-finding-your-way) starts with somebody else's mess.

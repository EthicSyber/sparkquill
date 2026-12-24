/**
 * Short manual pages for the commands in a Terminal Lab.
 *
 * Written by scripts/make_fixtures.py from src/sparkquill/labman.py and
 * scripts/labman.template.js. Do not edit the built file: change those two.
 *
 * Each page is [summary, usage, [[option, meaning], ...], [[example, meaning], ...]].
 */

/** bash and zsh. */
export const POSIX_PAGES = Object.freeze({
  "adduser": ["add a user, or put a user in a group (Debian and Ubuntu)", "adduser [OPTIONS] USER [GROUP]", [["--system", "make an account for a service, not a person"], ["--disabled-password", "no password login; keys only"]], [["sudo adduser ada", "create ada, her home folder and her group"], ["sudo adduser ada sudo", "add ada to the sudo group"]]],
  "ansible": ["run one module on many machines", "ansible [-i INVENTORY] GROUP -m MODULE [-a ARGUMENTS]", [["-i FILE", "the inventory: which machines there are"], ["-m MODULE", "what to run"], ["-a ARGUMENTS", "its settings"]], [["ansible -i inventory.ini all -m ping", "can Ansible log in everywhere?"]]],
  "ansible-inventory": ["show the machines and groups of an inventory", "ansible-inventory [-i INVENTORY] --graph | --list | --host NAME", [["--graph", "groups and hosts as a tree"], ["--list", "everything as JSON"]], [["ansible-inventory -i inventory.ini --graph", "check the groups"]]],
  "ansible-playbook": ["bring machines into the state a playbook describes", "ansible-playbook [-i INVENTORY] [OPTIONS] PLAYBOOK", [["--check, -C", "only say what would change"], ["--diff, -D", "show the changed lines"], ["--limit GROUP", "only these machines"], ["--syntax-check", "only read the playbook"]], [["ansible-playbook -i inventory.ini site.yml --check", "a dry run"]]],
  "apt": ["install, update and remove packages (Debian and Ubuntu)", "apt COMMAND [PACKAGE ...]", [["update", "fetch the newest package lists"], ["upgrade", "install newer versions of what you have"], ["install PACKAGE", "install a package"], ["remove PACKAGE", "remove a package and keep its settings"], ["list --upgradable", "show what upgrade would change"]], [["sudo apt update && sudo apt upgrade", "bring the system up to date"]]],
  "at": ["run a command once, later", "at TIME", [["-l", "list the jobs that are waiting (same as atq)"], ["-d JOB", "delete a job (same as atrm)"]], [["echo 'reboot' | sudo at 03:00", "reboot at three in the morning"]]],
  "atq": ["list the jobs waiting in at", "atq", [], []],
  "atrm": ["delete a job waiting in at", "atrm JOB ...", [], [["atrm 4", "delete job 4"]]],
  "awk": ["pick out and work with columns of text", "awk [-F SEPARATOR] 'PROGRAM' [FILE ...]", [["-F SEPARATOR", "what divides the columns (default: spaces and tabs)"], ["$1, $2, $NF", "the first, the second and the last column"], ["$0", "the whole line"]], [["awk '{print $1}' access.log", "the first column of every line"], ["awk -F: '{print $1, $7}' /etc/passwd", "user names and their shells"]]],
  "bash": ["run a script, or start a new shell", "bash [OPTIONS] [SCRIPT] [ARGUMENTS]", [["-n", "check the syntax, run nothing"], ["-x", "show each command as it runs"], ["-c 'COMMANDS'", "run this text"]], [["bash -n deploy.sh", "find syntax errors before you run it"]]],
  "cargo": ["build, test and run Rust projects", "cargo COMMAND [OPTIONS]", [["new NAME", "start a project"], ["build --release", "compile with optimisations"], ["run -- ARGS", "build, then run with ARGS"], ["test", "run the tests"], ["clippy", "look for common mistakes"]], [["cargo run -- --help", "pass --help to your own program"]]],
  "cat": ["print whole files", "cat [OPTIONS] [FILE ...]", [["-n", "number the lines"]], [["cat notes.txt", "print notes.txt"], ["cat part1 part2", "print one file after the other"]]],
  "cd": ["change the current folder", "cd [FOLDER]", [["..", "the folder above"], ["~", "your home folder (also plain cd)"], ["-", "the folder you were in before"]], [["cd /var/log", "go to /var/log"]]],
  "chage": ["password ageing for a user", "chage [OPTIONS] USER", [["-l", "show the settings"], ["-M DAYS", "the password must change after this many days"], ["-E DATE", "the account stops working on this date"]], [["sudo chage -l ada", "when ada's password expires"]]],
  "chgrp": ["change the group a file belongs to", "chgrp [-R] GROUP FILE ...", [["-R", "the folder and everything in it"]], [["sudo chgrp devs plan.txt", "give plan.txt to the group devs"]]],
  "chmod": ["change who may read, write or run a file", "chmod [-R] MODE FILE ...", [["u g o a", "user (owner), group, others, all"], ["+ - =", "add, take away, set exactly"], ["r w x", "4 read, 2 write, 1 run (or enter, for a folder)"], ["-R", "the folder and everything in it"]], [["chmod +x backup.sh", "make a script runnable"], ["chmod 640 secrets.env", "owner reads and writes, group reads, others nothing"]]],
  "chown": ["change who owns a file", "chown [-R] USER[:GROUP] FILE ...", [["-R", "the folder and everything in it"]], [["sudo chown www-data:www-data index.html", "give a file to the web server"]]],
  "cmp": ["compare two files byte by byte", "cmp FILE1 FILE2", [["-s", "print nothing; only set the exit status"]], [["cmp a.bin b.bin", "silent when they are the same"]]],
  "cp": ["copy files", "cp [OPTIONS] FROM ... TO", [["-r", "copy folders too"], ["-p", "keep the owner, mode and times"], ["-i", "ask before replacing a file"]], [["cp app.conf app.conf.bak", "keep a copy before you edit"]]],
  "crontab": ["jobs that run on a schedule", "crontab [-u USER] [-l | -e | -r]", [["-l", "list the jobs"], ["-e", "edit the jobs"], ["-r", "remove every job, without asking"], ["-u USER", "another user's jobs (needs sudo)"]], [["crontab -l", "your own jobs"], ["0 3 * * * /home/ada/backup.sh", "a line in the table: every day at 03:00"]]],
  "csrutil": ["check System Integrity Protection on macOS", "csrutil status", [], [["csrutil status", "is it on?"]]],
  "curl": ["send a request to a URL and print the answer", "curl [OPTIONS] URL", [["-I", "only the headers"], ["-s", "no progress meter"], ["-o FILE", "save to a file"], ["-L", "follow redirects"], ["-v", "show the whole conversation"]], [["curl -I https://example.com", "is the site up, and what does it run?"]]],
  "cut": ["keep some columns of every line", "cut -d SEPARATOR -f LIST [FILE ...]", [["-d SEPARATOR", "one character (default: tab)"], ["-f LIST", "the columns, such as 1, 1,3 or 2-"], ["-c LIST", "characters instead of columns"]], [["cut -d: -f1 /etc/passwd", "every user name"]]],
  "date": ["print the date and time", "date [+FORMAT]", [["-u", "in UTC"], ["+FORMAT", "%Y %m %d %H %M %S make up the format"]], [["date +%Y-%m-%d", "2026-12-20"]]],
  "defaults": ["read and change macOS preferences", "defaults read|write|delete DOMAIN [KEY] [VALUE]", [], [["defaults read com.apple.dock", "every Dock setting"]]],
  "deluser": ["remove a user, or take one out of a group (Debian and Ubuntu)", "deluser [OPTIONS] USER [GROUP]", [["--remove-home", "delete the home folder too"]], [["sudo deluser ada sudo", "ada leaves the sudo group"]]],
  "df": ["how full each disk is", "df [OPTIONS] [FILE ...]", [["-h", "sizes people can read (G, M)"], ["-i", "inodes instead of space: a disk can run out of files"], ["-T", "show the filesystem type"]], [["df -h /", "space left on the main disk"]]],
  "dig": ["ask a DNS server", "dig [@SERVER] NAME [TYPE] [+short]", [["+short", "only the answer"], ["@SERVER", "ask this server"], ["-x ADDRESS", "from an address to a name"]], [["dig +short example.com MX", "the mail servers for a domain"]]],
  "dnf": ["install, update and remove packages (Fedora and RHEL)", "dnf COMMAND [PACKAGE ...]", [["install PACKAGE", "install a package"], ["upgrade", "update everything"]], [["sudo dnf install nginx", "install nginx"]]],
  "dscl": ["read users and groups on macOS", "dscl . COMMAND PATH", [], [["dscl . list /Users", "every account, system ones too"]]],
  "du": ["how much space folders use", "du [OPTIONS] [PATH ...]", [["-s", "one total for each path"], ["-h", "sizes people can read"], ["-d N", "go N folders deep"], ["-x", "stay on this disk"]], [["du -sh /var/* | sort -h", "what is big in /var, largest last"]]],
  "echo": ["print its arguments", "echo [-n] [TEXT ...]", [["-n", "no new line at the end"]], [["echo \"$HOME\"", "the value of a variable"]]],
  "env": ["print the environment, or run a command with changes to it", "env [NAME=VALUE ...] [COMMAND]", [], [["env | sort", "every variable, in order"]]],
  "export": ["give a variable to the programs you start", "export NAME=VALUE", [], [["export EDITOR=nano", "programs now open nano"]]],
  "false": ["do nothing, and fail (exit code 1)", "false", [], []],
  "file": ["say what kind of data a file holds", "file FILE ...", [], [["file download.jpg", "looks at the content, not at the name"]]],
  "find": ["search for files by name, type, size, owner or age", "find [FOLDER ...] [TESTS] [ACTION]", [["-name 'PATTERN'", "the name matches; quote the *"], ["-iname 'PATTERN'", "the same, ignoring case"], ["-type f|d", "only files, or only folders"], ["-size +10M", "larger than 10 MiB"], ["-mtime -1", "changed in the last day"], ["-user NAME", "owned by NAME"], ["-perm -4000", "the setuid bit is on"], ["-exec CMD {} +", "run CMD on what was found"]], [["find /var/log -name '*.log'", "every .log file under /var/log"], ["find . -type f -mtime -1", "files changed since yesterday"]]],
  "free": ["how much memory is in use", "free [-h]", [["-h", "sizes people can read"]], [["free -h", "read the \"available\" column, not \"free\""]]],
  "fuser": ["which processes use a file or port", "fuser [-v] FILE | PORT/tcp", [["-v", "show the user and the command"]], [["sudo fuser -v 80/tcp", "who has port 80?"]]],
  "getent": ["look up users, groups and hosts the way the system does", "getent DATABASE [KEY]", [["passwd, group, hosts", "the databases you will use most"]], [["getent group sudo", "who is in the sudo group"]]],
  "getfacl": ["show a file's access list", "getfacl FILE ...", [], [["getfacl plan.txt", "owner, group and any extra users"]]],
  "gpasswd": ["manage the members of a group", "gpasswd [-a | -d] USER GROUP", [["-a", "add the user"], ["-d", "remove the user"]], [["sudo gpasswd -d ada docker", "ada leaves the docker group"]]],
  "grep": ["print the lines that match a pattern", "grep [OPTIONS] PATTERN [FILE ...]", [["-i", "ignore case"], ["-v", "the lines that do not match"], ["-c", "count the lines"], ["-n", "show line numbers"], ["-r", "search every file in a folder"], ["-l", "only the names of the files"], ["-o", "only the part that matched"], ["-E", "extended patterns: + ? | ( ) without a backslash"], ["-F", "plain text, not a pattern"], ["-A N, -B N, -C N", "N lines after, before, or on both sides"]], [["grep -c \"Failed password\" auth.log", "how many failed logins"], ["grep -rn TODO src", "every TODO, with file and line"]]],
  "groupadd": ["make a group", "groupadd [-r] GROUP", [], [["sudo groupadd devs", "make the group devs"]]],
  "groups": ["the groups a user belongs to", "groups [USER]", [], [["groups ada", "the groups ada is in"]]],
  "head": ["print the start of a file", "head [-n N] [FILE ...]", [["-n N", "the first N lines (default 10)"]], [["head -n 5 access.log", "the first five lines"]]],
  "history": ["the commands you typed before", "history [N]", [], [["history 20", "the last twenty"]]],
  "host": ["a short DNS lookup", "host NAME [SERVER]", [], [["host example.com", "its addresses and mail servers"]]],
  "hostname": ["print the name of this machine", "hostname [-I]", [["-I", "its addresses instead (Linux)"]], [["hostname", "am I on the right server?"]]],
  "htop": ["a live list of processes, in colour", "htop", [], []],
  "id": ["who you are, as numbers and groups", "id [USER]", [["-u", "only the user number; 0 is root"], ["-nG", "only the group names"]], [["id ada", "ada's user, group and other groups"]]],
  "ifconfig": ["network interfaces (macOS and older Linux)", "ifconfig [INTERFACE]", [], [["ifconfig en0", "the address of the first interface on a Mac"]]],
  "ip": ["addresses, links and routes", "ip [-br] addr | link | route | neigh", [["-br", "brief: one line for each interface"], ["addr", "addresses"], ["route", "where packets go"], ["neigh", "neighbours on this network (the ARP table)"]], [["ip -br addr", "every interface and its address"], ["ip route get 192.0.2.10", "which way to one address"]]],
  "journalctl": ["read the systemd journal", "journalctl [OPTIONS]", [["-u UNIT", "one service"], ["-n N", "the last N lines"], ["-f", "follow new lines"], ["-p err", "errors and worse"], ["--since \"1 hour ago\"", "from a point in time"], ["-b", "since the machine started"]], [["journalctl -u nginx -n 50", "the last 50 lines from nginx"]]],
  "kill": ["send a signal to a process", "kill [-SIGNAL] PID ...", [["-TERM", "ask it to stop (default)"], ["-KILL, -9", "stop it at once; it can't tidy up"], ["-HUP", "many services read their settings again"]], [["kill 4242", "ask process 4242 to stop"]]],
  "killall": ["send a signal to every process with a name", "killall [-SIGNAL] NAME", [], [["killall Dock", "restart the Dock on macOS"]]],
  "last": ["who logged in, newest first", "last [-n N] [USER]", [], [["last -n 10", "the last ten logins"]]],
  "lastlog": ["the last login of every user", "lastlog [-u USER]", [], [["lastlog -u ada", "when ada last logged in"]]],
  "launchctl": ["control launchd, the service manager of macOS", "launchctl list | print | bootstrap | bootout | kickstart ...", [["list", "jobs that are loaded"], ["bootstrap gui/UID FILE", "load an agent"], ["bootout gui/UID FILE", "unload it"]], [["launchctl list | grep -v com.apple", "jobs that did not come from Apple"]]],
  "less": ["read a file page by page", "less [FILE]", [["Space, b", "a page forward, a page back"], ["/TEXT", "search; n goes to the next match"], ["G, g", "the end, the start"], ["q", "quit"]], [["less /var/log/syslog", "read a long file"]]],
  "log": ["read the unified log on macOS", "log show|stream [OPTIONS]", [["--last 1h", "the last hour"], ["--predicate 'TEST'", "only matching entries"]], [["log show --last 10m", "the last ten minutes"]]],
  "ls": ["list files and folders", "ls [OPTIONS] [PATH ...]", [["-l", "one on each line, with mode, owner, size and date"], ["-a", "include hidden files (names that start with a dot)"], ["-h", "with -l, sizes people can read"], ["-t", "newest first"], ["-S", "largest first"], ["-r", "the other way round"], ["-d", "the folder itself, not what is in it"]], [["ls -la", "everything here, with details"], ["ls -lt /var/log | head", "what changed last"]]],
  "lsblk": ["disks and partitions as a tree", "lsblk [-f]", [["-f", "show filesystems and labels"]], [["lsblk", "which disks are there?"]]],
  "lsof": ["open files, and network sockets are files too", "lsof [OPTIONS]", [["-i :PORT", "who uses a port"], ["-p PID", "what one process has open"], ["+L1", "files that are deleted but still take up space"], ["-nP", "numbers instead of names, which is faster"]], [["sudo lsof -i :443", "which process has port 443"]]],
  "man": ["read the manual page of a command", "man [SECTION] COMMAND", [["-k WORD", "search the summaries"]], [["man ls", "how ls works (q leaves the page)"]]],
  "mapfile": ["read lines into an array (Bash 4 and later; also called readarray)", "mapfile [-t] ARRAY", [["-t", "take the line breaks off"]], [["mapfile -t hosts < hosts.txt", "one element for each line"]]],
  "mdfind": ["search with Spotlight from the terminal (macOS)", "mdfind [-name TEXT] [QUERY]", [], [["mdfind -name invoice.pdf", "find a file by its name"]]],
  "mkdir": ["make a folder", "mkdir [-p] FOLDER ...", [["-p", "make the folders above it too, and don't mind if it exists"]], [["mkdir -p site/css", "both folders at once"]]],
  "mkfs": ["make a filesystem, which erases what was there", "mkfs -t TYPE DEVICE", [], [["sudo mkfs -t ext4 /dev/sdb1", "check the device name twice with lsblk"]]],
  "mktemp": ["make a temporary file or folder with a safe name", "mktemp [-d]", [["-d", "a folder"]], [["tmp=$(mktemp -d)", "keep the name in a variable"]]],
  "more": ["read a file page by page (less can do more)", "more [FILE]", [], []],
  "mount": ["attach a disk to a folder, or list what is attached", "mount [DEVICE FOLDER]", [], [["mount | grep sdb", "is the disk attached?"]]],
  "mv": ["move or rename files", "mv [-i] FROM ... TO", [["-i", "ask before replacing a file"]], [["mv draft.md final.md", "rename a file"]]],
  "nc": ["open or listen on a raw network connection", "nc [OPTIONS] HOST PORT", [["-z", "only test whether the port is open"], ["-v", "say what happens"], ["-l PORT", "listen"]], [["nc -zv 192.0.2.10 443", "is port 443 open?"]]],
  "netstat": ["network connections (ss is newer on Linux)", "netstat [OPTIONS]", [["-a", "all sockets"], ["-n", "numbers, no names"], ["-r", "the routing table"]], [["netstat -an | grep LISTEN", "what is listening"]]],
  "nginx": ["the nginx web server", "nginx [-t | -T | -s SIGNAL]", [["-t", "test the configuration"], ["-s reload", "read the configuration again"]], [["sudo nginx -t", "always before a reload"]]],
  "nproc": ["how many processor cores there are", "nproc", [], []],
  "nslookup": ["a simple DNS lookup", "nslookup NAME [SERVER]", [], [["nslookup example.com 192.0.2.53", "ask one server"]]],
  "open": ["open a file or app from the macOS terminal", "open [-a APP] FILE ...", [], [["open -a TextEdit notes.txt", "open a file in TextEdit"]]],
  "osascript": ["run AppleScript", "osascript [-e SCRIPT] [FILE]", [], [["osascript -e 'display notification \"Done\"'", "show a notification"]]],
  "passwd": ["change a password", "passwd [OPTIONS] [USER]", [["-l", "lock the password"], ["-S", "show its status"], ["-e", "it must change at the next login"]], [["sudo passwd -l ada", "ada can't log in with her password"]]],
  "pbcopy": ["copy text to the macOS clipboard", "COMMAND | pbcopy", [], [["pwd | pbcopy", "copy the current path"]]],
  "pbpaste": ["print the macOS clipboard", "pbpaste", [], []],
  "pgrep": ["find processes by name", "pgrep [OPTIONS] PATTERN", [["-a", "show the command line too"], ["-u USER", "only this user's"], ["-f", "match the whole command line"]], [["pgrep -a nginx", "every nginx process"]]],
  "ping": ["does a machine answer?", "ping [-c N] HOST", [["-c N", "stop after N tries"]], [["ping -c 3 192.0.2.1", "three tries, then a summary"]]],
  "pkill": ["send a signal to processes by name", "pkill [-SIGNAL] [-u USER] PATTERN", [], [["pkill -f report.py", "stop a script by its command line"]]],
  "plutil": ["check and print property lists (macOS)", "plutil [-lint | -p] FILE", [["-lint", "is the file valid?"], ["-p", "print it so you can read it"]], [["plutil -p com.example.job.plist", "read a launch agent"]]],
  "printf": ["print text with a format", "printf FORMAT [VALUE ...]", [], [["printf '%s\\n' \"$name\"", "safer than echo for any text"]]],
  "ps": ["list processes", "ps [OPTIONS]", [["aux", "every process, with user, CPU and memory"], ["-ef", "every process, with its parent"], ["--sort=-%cpu", "the busiest first (Linux)"], ["-p PID", "only one"]], [["ps aux --sort=-%mem | head", "what uses the most memory"]]],
  "pwd": ["print the folder you are in", "pwd", [], []],
  "python3": ["run Python", "python3 [FILE | -m MODULE | -c CODE] [ARGS]", [], [["python3 -m http.server 8000", "serve this folder to your browser"]]],
  "readlink": ["where a link points", "readlink [-f] FILE", [["-f", "follow every link to the end"]], [["readlink -f /proc/4242/exe", "the program behind a process"]]],
  "resolvectl": ["DNS settings with systemd", "resolvectl [status | query NAME]", [], [["resolvectl status", "which DNS servers are in use"]]],
  "rm": ["delete files. There is no bin to get them back from", "rm [OPTIONS] FILE ...", [["-r", "folders and everything in them"], ["-i", "ask about each one"], ["-f", "never ask, and don't mind missing files"]], [["rm -i *.tmp", "check each name before it goes"]]],
  "rustc": ["the Rust compiler", "rustc [OPTIONS] FILE", [["-O", "optimise"], ["--explain CODE", "explain an error"]], [["rustc --explain E0382", "what does this error mean?"]]],
  "rustup": ["manage Rust versions", "rustup COMMAND", [["update", "get the newest version"], ["component add NAME", "add clippy, rustfmt and others"]], [["rustup update stable", "update Rust"]]],
  "sed": ["change text as it streams past", "sed [-n] [-i] 'SCRIPT' [FILE ...]", [["s/OLD/NEW/g", "replace every OLD"], ["-n '5,10p'", "print only lines 5 to 10"], ["-i", "change the file itself (macOS needs -i '')"]], [["sed -n '5,10p' app.log", "lines 5 to 10"]]],
  "setfacl": ["give one more user or group access to a file", "setfacl -m ENTRY FILE ...", [["-m u:USER:rw", "add or change an entry"], ["-x u:USER", "remove it"]], [["setfacl -m u:bob:r plan.txt", "Bob may read it"]]],
  "sha256sum": ["checksums, to see whether a file changed", "sha256sum [-c] FILE ...", [["-c", "check files against a saved list"]], [["sha256sum -c SHA256SUMS", "is the download what they published?"]]],
  "shellcheck": ["find mistakes in shell scripts", "shellcheck FILE ...", [], [["shellcheck backup.sh", "read it before you run it"]]],
  "shortcuts": ["run Shortcuts from the terminal (macOS)", "shortcuts list | run NAME", [], [["shortcuts run \"Resize images\"", "run one"]]],
  "sort": ["put lines in order", "sort [OPTIONS] [FILE ...]", [["-n", "by number: 9 comes before 10"], ["-r", "the other way round"], ["-u", "drop repeated lines"], ["-h", "sizes such as 2K and 1G"], ["-k N", "by column N"]], [["sort access.log | uniq -c | sort -rn", "count lines, most common first"]]],
  "spctl": ["ask Gatekeeper about an app (macOS)", "spctl --status | --assess -v FILE", [], [["spctl --assess -v /Applications/App.app", "would macOS let it run?"]]],
  "ss": ["network sockets on Linux", "ss [OPTIONS]", [["-t -u", "TCP, UDP"], ["-l", "only listening"], ["-n", "numbers, no names"], ["-p", "which process"]], [["sudo ss -tulpn", "every listening port and who has it"]]],
  "ssh": ["a shell on another machine", "ssh [OPTIONS] [USER@]HOST [COMMAND]", [["-i FILE", "use this key"], ["-p PORT", "another port"], ["-L PORT:HOST:PORT", "bring a remote port to your machine"]], [["ssh ada@192.0.2.10 uptime", "run one command and come back"]]],
  "sshd": ["the SSH server", "sshd [-t | -T]", [["-t", "test the configuration"], ["-T", "print the settings in force"]], [["sudo sshd -t", "always before you restart it"]]],
  "stat": ["everything the system knows about a file", "stat [-c FORMAT] FILE ...", [["-c '%a %U %n'", "mode as a number, owner, name (Linux)"]], [["stat notes.txt", "size, mode, owner and all the times"]]],
  "strings": ["print the readable text in a file", "strings [OPTIONS] FILE", [["-n NUMBER", "only pieces of at least this many characters (4 if you don't say)"]], [["strings -n 8 upload.bin | less", "look for names and addresses"]]],
  "sudo": ["run one command as another user, usually root", "sudo [-u USER] COMMAND", [["-u USER", "as this user"], ["-l", "what am I allowed to run?"]], [["sudo -u postgres psql", "run as the user postgres"]]],
  "sw_vers": ["which macOS this is", "sw_vers", [], []],
  "system_profiler": ["everything about a Mac's hardware and software", "system_profiler [TYPE]", [], [["system_profiler SPHardwareDataType", "model, chip and memory"]]],
  "systemctl": ["control services with systemd", "systemctl COMMAND [UNIT]", [["status UNIT", "is it running, and its last log lines"], ["start, stop, restart UNIT", "now"], ["enable, disable UNIT", "at boot"], ["--failed", "what went wrong"], ["list-timers", "scheduled jobs"]], [["sudo systemctl enable --now nginx", "start it, now and at every boot"]]],
  "tail": ["print the end of a file", "tail [OPTIONS] [FILE ...]", [["-n N", "the last N lines (default 10)"], ["-n +N", "from line N to the end"], ["-f", "keep printing as the file grows (Ctrl+C stops it)"]], [["tail -n 20 auth.log", "the newest twenty lines"]]],
  "tar": ["pack files into one, or unpack them", "tar [OPTIONS] -f ARCHIVE [FILE ...]", [["-c, -x, -t", "create, extract, list"], ["-z", "with gzip (.tar.gz)"], ["-v", "name each file"], ["-C FOLDER", "work in this folder"]], [["tar -czf site.tar.gz site", "pack a folder"], ["tar -tzf site.tar.gz", "look before you unpack"]]],
  "tee": ["write to a file and to the screen", "COMMAND | tee [-a] FILE", [["-a", "add to the end"]], [["echo \"text\" | sudo tee /etc/motd", "write to a file only root may change"]]],
  "top": ["a live list of processes", "top", [["q", "quit"], ["M, P", "sort by memory, by CPU (Linux)"]], [["top -b -n 1 | head -15", "one snapshot (Linux)"]]],
  "touch": ["make an empty file, or set a file's time to now", "touch FILE ...", [], [["touch notes.txt", "make notes.txt if it isn't there"]]],
  "tr": ["swap or delete characters", "tr [-d] SET1 [SET2]", [["-d", "delete them"], ["-s", "squeeze repeats into one"]], [["tr a-z A-Z < names.txt", "capital letters"]]],
  "tree": ["folders and files as a tree", "tree [-L N] [FOLDER]", [["-L N", "N levels deep"]], [["tree -L 2", "two levels"]]],
  "true": ["do nothing, and succeed (exit code 0)", "true", [], []],
  "truncate": ["set the size of a file", "truncate -s SIZE FILE", [], [["sudo truncate -s 0 app.log", "empty a log that a program still has open"]]],
  "ufw": ["a simple firewall for Ubuntu", "ufw COMMAND", [["status verbose", "the rules in force"], ["allow PORT/tcp", "let traffic in"], ["deny PORT", "keep it out"], ["enable", "turn it on (allow SSH first)"]], [["sudo ufw allow 22/tcp", "before ufw enable, or you lock yourself out"]]],
  "umask": ["which rights new files do not get", "umask [MASK]", [], [["umask 027", "new files: nothing for others"]]],
  "uname": ["which kernel and machine this is", "uname [-a]", [["-a", "everything"], ["-r", "only the kernel version"]], [["uname -a", "kernel, version and processor type"]]],
  "uniq": ["join repeated lines that are next to each other", "uniq [OPTIONS] [FILE]", [["-c", "count them"], ["-d", "only lines that repeat"]], [["sort names.txt | uniq -c", "sort first, because uniq only looks at neighbours"]]],
  "uptime": ["how long the machine has run, and its load", "uptime", [], []],
  "useradd": ["make a user (the low-level tool)", "useradd [OPTIONS] USER", [["-m", "make a home folder"], ["-s SHELL", "the login shell"], ["-G GROUPS", "extra groups"]], [["sudo useradd -m -s /bin/bash ada", "a normal account"]]],
  "userdel": ["remove a user", "userdel [-r] USER", [["-r", "and the home folder"]], [["sudo userdel -r ada", "the account and its files"]]],
  "usermod": ["change a user", "usermod [OPTIONS] USER", [["-aG GROUP", "add to a group (without -a the other groups are lost)"], ["-L, -U", "lock, unlock the password"], ["-s SHELL", "change the login shell"]], [["sudo usermod -aG docker ada", "ada joins docker"]]],
  "w": ["who is logged in and what they are doing", "w [USER]", [], []],
  "wc": ["count lines, words and bytes", "wc [OPTIONS] [FILE ...]", [["-l", "only lines"], ["-w", "only words"], ["-c", "only bytes"]], [["grep error app.log | wc -l", "how many lines have an error"]]],
  "wget": ["download files", "wget [OPTIONS] URL", [["-O FILE", "save under this name"], ["-c", "carry on with a download that stopped"]], [["wget https://example.com/data.csv", "save data.csv here"]]],
  "who": ["who is logged in", "who [-b]", [["-b", "when the machine started"]], []],
  "whoami": ["print your user name", "whoami", [], []],
  "xargs": ["turn lines of text into arguments", "COMMAND | xargs [OPTIONS] COMMAND", [["-0", "lines end with a zero byte (use find -print0)"], ["-n N", "N arguments at a time"]], [["find . -name '*.tmp' -print0 | xargs -0 rm", "works with spaces in names"]]],
  "xxd": ["show a file in hex", "xxd [OPTIONS] [FILE]", [["-l NUMBER", "stop after this many bytes"], ["-r", "back from hex to bytes"]], [["xxd -l 16 photo.png", "the first bytes tell you the file type"]]],
  "zcat": ["print files packed with gzip", "zcat FILE.gz ...", [], [["zcat syslog.2.gz | head", "read an old log"]]],
  "zgrep": ["grep in files packed with gzip", "zgrep [OPTIONS] PATTERN FILE.gz ...", [], [["zgrep \"Failed password\" auth.log.*.gz", "search the old logs too"]]],
});

/** Command Prompt. */
export const CMD_PAGES = Object.freeze({
  "arp": ["addresses of machines on this network", "arp -a", [], [["arp -a", "every neighbour this PC has talked to"]]],
  "attrib": ["show or change file attributes", "attrib [+H | -H] [+R | -R] [FILE]", [["H", "hidden"], ["S", "system"], ["R", "read-only"]], [["attrib *.*", "the attributes of every file here"]]],
  "cd": ["show or change the current folder", "cd [/D] [FOLDER]", [["/D", "change the drive too"], ["..", "the folder above"]], [["cd /d D:\\Backup", "go to a folder on another drive"]]],
  "chdir": ["show or change the current folder (same as cd)", "chdir [/D] [FOLDER]", [], []],
  "cls": ["clear the screen", "cls", [], []],
  "copy": ["copy files", "copy [/Y] FROM TO", [["/Y", "replace without asking"]], [["copy app.config app.config.bak", "keep a copy before you edit"]]],
  "del": ["delete files. They do not go to the Recycle Bin", "del [/P] [/S] FILE ...", [["/P", "ask about each one"], ["/S", "in every folder below too"]], [["del /p *.tmp", "check each name before it goes"]]],
  "dir": ["list files and folders", "dir [PATH] [OPTIONS]", [["/A", "include hidden and system files"], ["/A:H", "only hidden ones"], ["/B", "names only"], ["/S", "every folder below too"], ["/O:D", "in order of date"]], [["dir /a", "everything here"], ["dir /s /b *.log", "the full path of every .log file"]]],
  "dotnet": ["build, test and run .NET projects", "dotnet COMMAND [OPTIONS]", [["new TEMPLATE", "start a project"], ["build", "compile"], ["run", "build and run"], ["test", "run the tests"]], [["dotnet new console -o Hello", "a new console program"]]],
  "echo": ["print text or a variable", "echo [TEXT]", [], [["echo %USERNAME%", "the value of a variable"]]],
  "find": ["print the lines that contain a text", "find [/I] [/C] [/N] [/V] \"TEXT\" [FILE ...]", [["/I", "ignore case"], ["/C", "count the lines"], ["/N", "show line numbers"], ["/V", "the lines without it"]], [["find /c \"ERROR\" app.log", "how many errors. The quotes are required"]]],
  "findstr": ["search text, with patterns if you need them", "findstr [OPTIONS] TEXT [FILE ...]", [["/I", "ignore case"], ["/N", "show line numbers"], ["/S", "every folder below too"], ["/V", "the lines that do not match"], ["/M", "only the names of the files"], ["/C:\"TEXT\"", "one text with spaces in it. Without /C: each word counts on its own"], ["/R", "treat it as a pattern"]], [["findstr /i error app.log", "every line with error"], ["findstr /c:\"access denied\" app.log", "exactly these words"]]],
  "help": ["short help for a command", "help [COMMAND]", [], [["help dir", "the same as dir /?"]]],
  "hostname": ["print the name of this PC", "hostname", [], []],
  "ipconfig": ["network settings", "ipconfig [/all | /flushdns | /renew]", [["/all", "DNS servers, DHCP and MAC addresses too"], ["/flushdns", "forget cached DNS answers"]], [["ipconfig /all", "everything about each adapter"]]],
  "more": ["read a file page by page", "more [FILE]", [], [["ipconfig /all | more", "one screen at a time"]]],
  "move": ["move or rename files", "move [/Y] FROM TO", [], [["move draft.txt final.txt", "rename a file"]]],
  "net": ["users, groups, shares and services", "net user | localgroup | share | use | start | stop ...", [["user", "the accounts on this PC"], ["localgroup administrators", "who is an administrator"], ["use", "network drives"], ["start", "services that are running"]], [["net localgroup administrators", "who has full control?"]]],
  "netsh": ["network settings, Wi-Fi included", "netsh wlan show interfaces | networks | profiles", [["wlan show interfaces", "the Wi-Fi connection you have now"], ["wlan show networks mode=bssid", "every network and access point in reach"], ["wlan connect name=PROFILE", "join a network this PC knows"], ["wlan delete profile name=PROFILE", "forget a network"]], [["netsh wlan show interfaces", "band, channel and signal"]]],
  "netstat": ["network connections", "netstat [OPTIONS]", [["-a", "listening ports too"], ["-n", "numbers, no names"], ["-o", "the process number (PID)"], ["-b", "the program (needs an administrator)"]], [["netstat -ano | findstr LISTENING", "what is listening, and its PID"]]],
  "nslookup": ["ask a DNS server", "nslookup NAME [SERVER]", [], [["nslookup example.com", "the address of a name"]]],
  "ping": ["does a machine answer?", "ping [-n N] HOST", [["-n N", "how many tries (default 4)"], ["-t", "until you press Ctrl+C"]], [["ping -n 2 192.0.2.1", "two tries"]]],
  "qprocess": ["list processes", "qprocess [*]", [], []],
  "query": ["users, sessions and processes on this machine", "query user | session | process", [], [["query user", "who is logged on?"]]],
  "quser": ["who is logged on", "quser", [], []],
  "reg": ["read and change the registry", "reg query | add | delete KEY [OPTIONS]", [["query KEY /s", "every key below too"], ["/v NAME", "one value"]], [["reg query HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run", "programs that start when you log on"]]],
  "sc": ["control services", "sc query | qc | start | stop [SERVICE]", [["query", "services that are running"], ["qc SERVICE", "its settings, with the path of the program"]], [["sc qc Spooler", "which program is this service?"]]],
  "schtasks": ["scheduled tasks", "schtasks /Query | /Create | /Delete | /Run [OPTIONS]", [["/Query /FO LIST /V", "every task, with all details"], ["/TN NAME", "one task"]], [["schtasks /query /fo list /v", "what runs, when and as whom"]]],
  "set": ["show or set variables", "set [NAME=VALUE]", [], [["set", "every variable"]]],
  "systeminfo": ["Windows version, memory, updates and more", "systeminfo", [], [["systeminfo | findstr /c:\"OS Version\"", "only the version"]]],
  "taskkill": ["stop a process", "taskkill /PID N | /IM NAME [/F]", [["/PID N", "by its number"], ["/IM NAME", "every process with this name"], ["/F", "force it"]], [["taskkill /pid 4242", "ask process 4242 to stop"]]],
  "tasklist": ["list processes", "tasklist [OPTIONS]", [["/SVC", "the services inside each one"], ["/V", "user and window title"], ["/FI \"FILTER\"", "only some, such as \"PID eq 4242\""]], [["tasklist /fi \"pid eq 4242\"", "which program has this PID?"]]],
  "tree": ["folders as a tree", "tree [FOLDER] [/F]", [["/F", "files too"]], [["tree /f", "folders and files"]]],
  "type": ["print a file", "type FILE ...", [], [["type notes.txt", "print notes.txt"]]],
  "ver": ["print the Windows version", "ver", [], []],
  "wevtutil": ["read event logs", "wevtutil qe LOG [OPTIONS]", [["/c:N", "N events"], ["/rd:true", "newest first"], ["/f:text", "as text"]], [["wevtutil qe Security /c:5 /rd:true /f:text", "the five newest security events"]]],
  "whoami": ["who you are", "whoami [/groups | /priv | /all]", [["/groups", "your groups"], ["/priv", "your privileges"]], [["whoami /priv", "what this session may do"]]],
  "wmic": ["an old tool for system information (PowerShell replaces it)", "wmic ALIAS get PROPERTIES", [], [["wmic process get name,processid", "use Get-CimInstance on new systems"]]],
});

/** PowerShell, under the full name of each cmdlet. */
export const POWERSHELL_PAGES = Object.freeze({
  "Clear-Host": ["Clears the screen.", "Clear-Host", [], []],
  "ConvertFrom-Json": ["Turns JSON text into objects.", "ConvertFrom-Json [-InputObject] <string>", [], [["Get-Content app.json -Raw | ConvertFrom-Json", "read a JSON file"]]],
  "Disable-ScheduledTask": ["Turns a scheduled task off and keeps it.", "Disable-ScheduledTask [-TaskName] <string> [-TaskPath <string>]", [], [["Disable-ScheduledTask -TaskName Cleanup", "it won't run until you enable it"]]],
  "Enable-ScheduledTask": ["Turns a scheduled task on.", "Enable-ScheduledTask [-TaskName] <string>", [], []],
  "Export-ScheduledTask": ["Prints a scheduled task as XML.", "Export-ScheduledTask [-TaskName] <string>", [], [["Export-ScheduledTask Cleanup | Out-File Cleanup.xml", "keep a copy"]]],
  "Get-Acl": ["Shows who may do what with a file, folder or registry key.", "Get-Acl [-Path] <string>", [], [["(Get-Acl C:\\Logs).Access", "one row for each rule"]]],
  "Get-Alias": ["Shows which cmdlet a short name stands for.", "Get-Alias [-Name <string>] [-Definition <string>]", [], [["Get-Alias ls", "ls is Get-ChildItem"]]],
  "Get-ChildItem": ["Lists what is in a folder.", "Get-ChildItem [-Path] <string> [-Filter <string>] [-Recurse] [-Force] [-File] [-Directory]", [["-Recurse", "every folder below too"], ["-Force", "hidden and system items too"], ["-Filter", "a pattern such as *.log"], ["-File, -Directory", "only one kind"]], [["Get-ChildItem C:\\Logs -Filter *.log -Recurse", "every .log file"], ["Get-ChildItem | Sort-Object Length -Descending", "largest first"]]],
  "Get-CimInstance": ["Reads system information from Windows.", "Get-CimInstance [-ClassName] <string> [-Filter <string>]", [], [["Get-CimInstance Win32_OperatingSystem", "version and last boot"]]],
  "Get-Command": ["Finds commands.", "Get-Command [-Name <string>] [-Verb <string>] [-Noun <string>]", [], [["Get-Command -Noun Service", "everything that works on services"]]],
  "Get-Content": ["Prints the lines of a file.", "Get-Content [-Path] <string> [-TotalCount <n>] [-Tail <n>] [-Wait] [-Raw]", [["-TotalCount", "the first lines (also -Head)"], ["-Tail", "the last lines"], ["-Wait", "keep printing as the file grows"], ["-Raw", "one text instead of separate lines"]], [["Get-Content app.log -Tail 20", "the newest twenty lines"]]],
  "Get-Date": ["Shows the date and time.", "Get-Date [-Format <string>]", [], [["Get-Date -Format yyyy-MM-dd", "2026-12-20"]]],
  "Get-EventLog": ["Reads the classic event logs (Windows PowerShell only).", "Get-EventLog [-LogName] <string> [-Newest <n>]", [], [["Get-EventLog System -Newest 10", "use Get-WinEvent on new systems"]]],
  "Get-FileHash": ["Works out a file's checksum.", "Get-FileHash [-Path] <string> [-Algorithm SHA256|SHA1|MD5]", [], [["Get-FileHash setup.exe", "SHA-256, to compare with the published one"]]],
  "Get-Help": ["Shows help for a command.", "Get-Help [-Name] <string> [-Examples] [-Full]", [], [["Get-Help Get-ChildItem -Examples", "only the examples"]]],
  "Get-Item": ["Gets one file, folder or registry key.", "Get-Item [-Path] <string>", [], [["(Get-Item app.log).LastWriteTime", "when it last changed"]]],
  "Get-ItemProperty": ["Reads the values of a registry key or the properties of a file.", "Get-ItemProperty [-Path] <string> [-Name <string>]", [], [["Get-ItemProperty HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run", "programs that start when you log on"]]],
  "Get-LocalGroupMember": ["Lists who is in a local group.", "Get-LocalGroupMember [-Group] <string>", [], [["Get-LocalGroupMember Administrators", "who has full control?"]]],
  "Get-LocalUser": ["Lists the accounts on this PC.", "Get-LocalUser [-Name <string>]", [], [["Get-LocalUser | Where-Object Enabled", "accounts that can log on"]]],
  "Get-Location": ["Shows the folder you are in.", "Get-Location", [], []],
  "Get-Member": ["Shows what an object can do and what it knows.", "<command> | Get-Member", [], [["Get-Process | Get-Member", "properties and methods of a process"]]],
  "Get-NetIPAddress": ["Lists the addresses of this PC.", "Get-NetIPAddress [-AddressFamily IPv4|IPv6]", [], [["Get-NetIPAddress -AddressFamily IPv4", "only IPv4"]]],
  "Get-NetTCPConnection": ["Lists TCP connections and listening ports.", "Get-NetTCPConnection [-State <state>] [-LocalPort <n>] [-RemotePort <n>]", [["-State Listen", "ports that wait for connections"], ["-State Established", "connections that are open"]], [["Get-NetTCPConnection -State Listen | Select-Object LocalPort, OwningProcess", "which process has which port"]]],
  "Get-Process": ["Lists processes.", "Get-Process [-Name <string>] [-Id <n>]", [], [["Get-Process | Sort-Object CPU -Descending | Select-Object -First 5", "the five busiest"]]],
  "Get-ScheduledTask": ["Lists scheduled tasks.", "Get-ScheduledTask [-TaskName <string>] [-TaskPath <string>]", [], [["Get-ScheduledTask | Where-Object State -eq Ready", "tasks that will run"]]],
  "Get-ScheduledTaskInfo": ["Shows when a task last ran and when it runs next.", "Get-ScheduledTaskInfo [-TaskName] <string>", [], []],
  "Get-Service": ["Lists services.", "Get-Service [-Name <string>]", [], [["Get-Service | Where-Object Status -eq Running", "only the running ones"]]],
  "Get-WinEvent": ["Reads the event logs.", "Get-WinEvent [-LogName <string>] [-FilterHashtable <table>] [-MaxEvents <n>]", [["-MaxEvents", "how many, newest first"], ["-FilterHashtable", "by log, event number and time"]], [["Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4625} -MaxEvents 10", "the last ten failed logons"]]],
  "Measure-Object": ["Counts objects, and adds up their numbers.", "<command> | Measure-Object [-Property <string>] [-Sum] [-Average] [-Line]", [], [["Get-ChildItem -File | Measure-Object Length -Sum", "how much space the files take"]]],
  "New-ScheduledTaskAction": ["Describes what a scheduled task runs.", "New-ScheduledTaskAction -Execute <string> [-Argument <string>]", [], []],
  "New-ScheduledTaskTrigger": ["Describes when a scheduled task runs.", "New-ScheduledTaskTrigger -Daily -At <time>", [], [["New-ScheduledTaskTrigger -Daily -At 3am", "every night at three"]]],
  "Out-File": ["Writes output to a file.", "<command> | Out-File [-FilePath] <string> [-Append]", [], [["Get-Process | Out-File processes.txt", "keep a snapshot"]]],
  "Register-ScheduledTask": ["Creates a scheduled task.", "Register-ScheduledTask -TaskName <string> -Action <action> -Trigger <trigger>", [], []],
  "Select-Object": ["Keeps some properties, or some of the objects.", "<command> | Select-Object [-Property <names>] [-First <n>] [-Last <n>] [-Unique]", [], [["Get-Process | Select-Object Name, Id -First 5", "two columns of five processes"]]],
  "Select-String": ["Finds text in files.", "Select-String [-Pattern] <string> [-Path] <string> [-CaseSensitive] [-SimpleMatch] [-NotMatch]", [["-SimpleMatch", "plain text, not a pattern"], ["-CaseSensitive", "case matters (normally it does not)"], ["-NotMatch", "the lines that do not match"], ["-Context", "lines before and after"]], [["Select-String -Path *.log -Pattern error", "every error, with file and line"]]],
  "Set-Location": ["Goes to another folder.", "Set-Location [-Path] <string>", [], [["Set-Location C:\\Logs", "go to C:\\Logs"]]],
  "Sort-Object": ["Puts objects in order.", "<command> | Sort-Object [-Property <name>] [-Descending] [-Unique]", [], [["Get-ChildItem | Sort-Object LastWriteTime -Descending", "newest first"]]],
  "Start-ScheduledTask": ["Runs a scheduled task now.", "Start-ScheduledTask [-TaskName] <string>", [], []],
  "Stop-Process": ["Stops a process.", "Stop-Process [-Id] <n> [-Name <string>] [-Force]", [], [["Stop-Process -Id 4242", "stop one process by its number"]]],
  "Test-NetConnection": ["Tests whether a machine or a port answers.", "Test-NetConnection [-ComputerName] <string> [-Port <n>] [-TraceRoute]", [], [["Test-NetConnection 192.0.2.10 -Port 443", "TcpTestSucceeded says whether the port is open"]]],
  "Test-Path": ["Says whether a file or folder exists.", "Test-Path [-Path] <string>", [], [["Test-Path C:\\Logs\\app.log", "True or False"]]],
  "Unregister-ScheduledTask": ["Deletes a scheduled task.", "Unregister-ScheduledTask [-TaskName] <string> [-Confirm:$false]", [], []],
  "Where-Object": ["Keeps the objects that pass a test.", "<command> | Where-Object <property> <operator> <value>", [["-eq -ne", "equal, not equal"], ["-gt -lt", "greater than, less than"], ["-like -match", "a * pattern, a regular expression"]], [["Get-Service | Where-Object Status -eq Stopped", "the simple form"], ["Get-Process | Where-Object { $_.CPU -gt 100 }", "the form for longer tests"]]],
  "Write-Output": ["Sends text down the pipeline.", "Write-Output [-InputObject] <object>", [], []],
  "dotnet": ["Builds, tests and runs .NET projects.", "dotnet COMMAND [OPTIONS]", [["new TEMPLATE", "start a project"], ["build", "compile"], ["run", "build and run"], ["test", "run the tests"]], [["dotnet new console -o Hello", "a new console program"]]],
  "hostname": ["Prints the name of this PC.", "hostname", [], []],
  "schtasks": ["Works with scheduled tasks. The older tool.", "schtasks /Query | /Create | /Delete | /Run [OPTIONS]", [], [["schtasks /query /tn Cleanup /v /fo list", "one task with all details"]]],
  "whoami": ["Says who you are.", "whoami [/groups | /priv | /all]", [], [["whoami /priv", "what this session may do"]]],
  "Clear-DnsClientCache": ["Empties this PC's DNS cache.", "Clear-DnsClientCache", [], []],
  "ConvertTo-Json": ["Turns objects into JSON text.", "ConvertTo-Json [-Depth <int>] [-Compress]", [["-Depth", "how many levels to follow (2 if you don't say)"]], [["Get-Service | Select-Object Name, Status | ConvertTo-Json", "services as JSON"]]],
  "Disable-ADAccount": ["Turns off an account in Active Directory.", "Disable-ADAccount [-Identity] <name>", [], [["Disable-ADAccount svc-old", "nobody can sign in with it until Enable-ADAccount"]]],
  "Format-Hex": ["Shows a file or text in hex.", "Format-Hex [-Path] <string> [-Count <int>] [-Offset <int>]", [], [["Format-Hex photo.png -Count 16", "the first bytes tell you the file type"]]],
  "Format-List": ["Shows objects as a list, one property on each line.", "Format-List [[-Property] <names>]", [], [["Get-Item app.log | Format-List *", "every property"]]],
  "Get-ADDomain": ["Gets the Active Directory domain you are in.", "Get-ADDomain [[-Identity] <name>]", [], []],
  "Get-ADGroupMember": ["Gets the members of an Active Directory group.", "Get-ADGroupMember [-Identity] <name> [-Recursive]", [["-Recursive", "look inside groups that are members, and list only the accounts"]], [["Get-ADGroupMember 'Domain Admins' -Recursive", "everyone who has these rights"]]],
  "Get-ADUser": ["Gets users from Active Directory.", "Get-ADUser [-Identity] <name> | -Filter <string> [-Properties <names>]", [["-Filter *", "every user"], ["-Properties", "load more than the ten usual properties"]], [["Get-ADUser ada -Properties LastLogonDate", "one user, with one property more"], ["Get-ADUser -Filter 'Enabled -eq $false'", "the accounts that are turned off"]]],
  "Get-AuthenticodeSignature": ["Shows whether a file is signed, and by whom.", "Get-AuthenticodeSignature [-FilePath] <string>", [], []],
  "Get-DnsClientCache": ["Shows this PC's DNS cache.", "Get-DnsClientCache [[-Entry] <string>]", [], []],
  "Get-NetIPConfiguration": ["Shows the address, gateway and DNS server of each network interface.", "Get-NetIPConfiguration [-Detailed]", [], []],
  "Group-Object": ["Puts objects with the same value together, and counts them.", "Group-Object [[-Property] <name>] [-NoElement]", [["-NoElement", "only the counts, without the members"]], [["Get-Service | Group-Object Status -NoElement", "how many run, how many are stopped"]]],
  "Import-Csv": ["Reads a CSV file into objects.", "Import-Csv [-Path] <string> [-Delimiter <char>]", [], [["Import-Csv users.csv | Where-Object Role -eq admin", "only some lines"]]],
  "net": ["Users, groups, shares and the password policy, the old way.", "net COMMAND", [["user [NAME] [/domain]", "users"], ["group [NAME] /domain", "groups of the domain"], ["localgroup [NAME]", "groups of this PC"], ["accounts [/domain]", "the password policy"]], [["net localgroup Administrators", "who is an administrator here"]]],
  "nltest": ["Tests how this PC talks to its domain.", "nltest /OPTION", [["/dsgetdc:DOMAIN", "find a domain controller"], ["/domain_trusts", "domains that trust this one"]], []],
  "Resolve-DnsName": ["Asks DNS about a name.", "Resolve-DnsName [-Name] <string> [-Type <type>] [-Server <address>]", [["-Server", "ask this DNS server and not the usual one"]], [["Resolve-DnsName example.com -Type MX", "the mail servers"]]],
  "Set-ADAccountControl": ["Changes the security settings of an account in Active Directory.", "Set-ADAccountControl [-Identity] <name> [-DoesNotRequirePreAuth <bool>] [-PasswordNeverExpires <bool>]", [], [["Set-ADAccountControl ada -PasswordNeverExpires $false", "the password expires again"]]],
});

/** Short names PowerShell knows, in lower case. */
export const POWERSHELL_SHORT = Object.freeze({
  "cat": "Get-Content",
  "cd": "Set-Location",
  "chdir": "Set-Location",
  "clear": "Clear-Host",
  "cls": "Clear-Host",
  "fhx": "Format-Hex",
  "fl": "Format-List",
  "group": "Group-Object",
  "ipcsv": "Import-Csv",
  "tnc": "Test-NetConnection",
  "dir": "Get-ChildItem",
  "echo": "Write-Output",
  "gal": "Get-Alias",
  "gc": "Get-Content",
  "gci": "Get-ChildItem",
  "gcim": "Get-CimInstance",
  "gcm": "Get-Command",
  "gi": "Get-Item",
  "gl": "Get-Location",
  "gm": "Get-Member",
  "gip": "Get-NetIPConfiguration",
  "gp": "Get-ItemProperty",
  "gps": "Get-Process",
  "gsv": "Get-Service",
  "help": "Get-Help",
  "kill": "Stop-Process",
  "ls": "Get-ChildItem",
  "man": "Get-Help",
  "measure": "Measure-Object",
  "ps": "Get-Process",
  "pwd": "Get-Location",
  "select": "Select-Object",
  "sl": "Set-Location",
  "sls": "Select-String",
  "sort": "Sort-Object",
  "spps": "Stop-Process",
  "type": "Get-Content",
  "where": "Where-Object",
  "?": "Where-Object",
  "write": "Write-Output",
});

function rows(list, indent) {
  const wide = list.reduce((a, [name]) => (name.length <= 24 ? Math.max(a, name.length) : a), 0);
  return list.flatMap(([a, b]) => (a.length <= 24 ? [`${indent}${a.padEnd(wide)}  ${b}`] : [`${indent}${a}`, `${indent}    ${b}`]));
}

const examples = (list, indent, mark = '') => list.flatMap(([a, b]) => [`${indent}${mark}${a}`, `${indent}    ${b}`]);
const page = (table, name) => (Object.hasOwn(table, name) ? table[name] : null);

/** The manual page of `name` as `shell` shows it, or null when there isn't one. */
export function manual(shell, name) {
  const key = name.toLowerCase();
  if (shell === 'bash' || shell === 'zsh') {
    const found = page(POSIX_PAGES, name);
    if (!found) return null;
    const title = `${name.toUpperCase()}(1)`;
    const middle = 'SparkQuill short manual';
    const gap = ' '.repeat(Math.max(2, Math.floor((76 - 2 * title.length - middle.length) / 2)));
    const out = [title + gap + middle + gap + title, '', 'NAME', `    ${name} - ${found[0]}`, '', 'SYNOPSIS', `    ${found[1]}`];
    if (found[2].length) out.push('', 'OPTIONS', ...rows(found[2], '    '));
    if (found[3].length) out.push('', 'EXAMPLES', ...examples(found[3], '    '));
    return out.join('\n');
  }
  if (shell === 'cmd') {
    const found = page(CMD_PAGES, key);
    if (!found) return null;
    const out = [`${found[0][0].toUpperCase()}${found[0].slice(1)}.`, '', found[1]];
    if (found[2].length) out.push('', ...rows(found[2], '  '));
    if (found[3].length) out.push('', 'Examples:', ...examples(found[3], '  '));
    return out.join('\n');
  }
  if (shell === 'powershell') {
    const full = page(POWERSHELL_SHORT, key) || name;
    const cmdlet = Object.keys(POWERSHELL_PAGES).find((k) => k.toLowerCase() === full.toLowerCase());
    if (!cmdlet) return null;
    const found = POWERSHELL_PAGES[cmdlet];
    const out = ['NAME', `    ${cmdlet}`, '', 'SYNOPSIS', `    ${found[0]}`, '', 'SYNTAX', `    ${found[1]}`];
    if (found[2].length) out.push('', 'PARAMETERS', ...rows(found[2], '    '));
    const short = Object.keys(POWERSHELL_SHORT).filter((a) => POWERSHELL_SHORT[a] === cmdlet).sort();
    if (short.length) out.push('', 'ALIASES', `    ${short.join(', ')}`);
    if (found[3].length) out.push('', 'EXAMPLES', ...examples(found[3], '    ', 'PS> '));
    return out.join('\n');
  }
  return null;
}

const UNIX_ASKS = [/^man[ \t]+(?:[1-9][ \t]+)?([A-Za-z0-9_.+-]+)$/, /^help[ \t]+([A-Za-z0-9_.+-]+)$/, /^([A-Za-z0-9_.+-]+)[ \t]+--help$/];
const ASKS = Object.freeze({
  bash: UNIX_ASKS,
  zsh: UNIX_ASKS,
  cmd: [/^help[ \t]+([A-Za-z0-9_.-]+)$/i, /^([A-Za-z0-9_.-]+)[ \t]*\/\?$/i],
  powershell: [/^(?:get-help|help|man)[ \t]+(?:-name[ \t]+)?([A-Za-z0-9_.?-]+)(?:[ \t]+-(?:examples|full|detailed|online))?$/i, /^([A-Za-z0-9_.-]+)[ \t]+-\?$/i],
});

/** The command a line asks help for (man ls, dir /?, Get-Help Get-Item), or null. */
export function askedManual(shell, typed) {
  for (const re of ASKS[shell] || []) {
    const m = re.exec(typed);
    if (m) return m[1];
  }
  return null;
}

/** What the shell says when `name` has no page. `known`: the lab does know the command. */
export function noManual(shell, name, known) {
  if (known) return `[sim] There is no short manual for ${name} here.`;
  if (shell === 'cmd') return `This command is not supported by the help utility.  Try "${name} /?".`;
  if (shell === 'powershell') return `Get-Help: Get-Help could not find ${name} in a help file in this session.`;
  return `No manual entry for ${name}`;
}

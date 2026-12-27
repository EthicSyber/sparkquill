# Deck format (`sparkquill.deck/1`)

This is the **only** format SparkQuill accepts, everywhere: the `decks/` folder, `sparkquill validate`, the site build, and the web builder's **Import JSON**. Anything else is refused with an error that says why and how to fix it.

A deck is one JSON file in `decks/`, named `<id>.json`.

The canonical definition is [`schema/deck.schema.json`](../schema/deck.schema.json) (JSON Schema 2020-12). Point your editor at it for checking as you type: every deck SparkQuill writes starts with `"$schema": "../schema/deck.schema.json"`, which VS Code picks up automatically. The Python validator (`sparkquill.schema`) and the web validator (`web/assets/js/core/schema.js`) implement the same rules plus the few JSON Schema can't express, and the shared fixtures in `tests/fixtures/` prove they agree.

```json
{
  "$schema": "../schema/deck.schema.json",
  "schema": "sparkquill.deck/1",
  "id": "ccna-routing",
  "title": "IP Routing and OSPF",
  "description": "Routing tables, administrative distance, static routes and OSPF.",
  "tags": ["routing", "cisco-ios", "ccna"],
  "questions": [
    {
      "id": "q1",
      "type": "multiple-choice",
      "prompt": "Which route will the router use for 10.55.14.212?",
      "code": "Router# show ip route\nS    10.55.0.0/16 [1/0] via 192.168.1.1\nO    10.55.14.208/29 [110/12] via 192.168.1.4",
      "choices": [
        { "id": "A", "text": "The static /16" },
        { "id": "B", "text": "The OSPF /29" }
      ],
      "answer": "B",
      "category": "Routing Table",
      "difficulty": "expert",
      "explanation": "Longest prefix match wins before administrative distance is considered."
    }
  ]
}
```

## Deck fields

| Field | Required | Rules |
|---|---|---|
| `$schema` | no | Editor hint, ignored by SparkQuill |
| `schema` | yes | Exactly `"sparkquill.deck/1"` |
| `id` | yes | Lowercase slug: `a-z`, `0-9`, `-`; up to 64 characters; must match the file name |
| `title` | yes | Up to 120 characters |
| `description` | no | Up to 600 characters |
| `tags` | no | Up to 12 strings of up to 32 characters; stored lowercase |
| `exam` | no | The real exam the deck prepares for, see below. It turns on the mock exam |
| `questions` | yes | 1 to 1000 questions |

### The real exam (`exam`)

```json
"exam": {
  "questions": 90,
  "minutes": 165,
  "domains": [
    { "category": "Engagement Management", "weight": 13 },
    { "category": "Attacks & Exploits", "weight": 87 }
  ]
}
```

| Field | Required | Rules |
|---|---|---|
| `questions` | yes | How many questions the real exam has, 1 to 1000 |
| `minutes` | no | How long it lasts, 1 to 600. Leave it out when the exam has no clock that a quiz could copy, such as a 48-hour lab |
| `domains` | yes | 2 to 20 objects. `category` is the category of the questions in that domain, and at least one question must have it. `weight` is its percent of the exam, 1 to 100 |

A mock exam is as long as the deck allows with every domain at its share, and never longer than the real exam. It runs at the pace of the real exam, or at 72 seconds a question without `minutes`. The weights don't have to add up to exactly 100, because some published ones don't. Take all numbers from the exam's own page.

## Question fields

| Field | Required | Rules |
|---|---|---|
| `id` | yes | 1–40 characters of `A-Z a-z 0-9 _ -`; unique within the deck |
| `type` | yes | `multiple-choice`, `true-false`, `multi-select`, `ordering`, `matching`, or `command` (typed answer). The last three are described below |
| `lesson` | no | A short briefing shown before the question (when the player turns lessons on). Up to 4000 characters, same formatting as `prompt` |
| `prompt` | yes | Up to 4000 characters. Blank lines make paragraphs; `` `backticks` `` make inline code, and `` $`x^2`$ `` makes [math](MATH.md#show-a-formula) |
| `code` | no | Exhibit shown in a monospace block (device output, tables). Whitespace is kept. Up to 8000 characters |
| `image` | no | A picture, such as a network diagram: `{ "file", "alt" }`. See below |
| `graph` | no | A graph or shape as lines of text, up to 3000 characters. See [Draw a graph](MATH.md#draw-a-graph) |
| `choices` | yes, except `command` | 2–8 objects `{ "id", "text" }`. Ids are unique; texts are unique (ignoring case). `true-false` needs exactly 2, `ordering` at least 3. In a `matching` question each choice also has a `pair` |
| `decoys` | no | `matching` only: up to 8 extra options that go with nothing |
| `answer` | yes, except `command` and `matching` | A choice id. For `multi-select`, an array of 2 or more ids, with at least one choice left wrong. For `ordering`, an array with every id in the right order |
| `category` | no | Up to 80 characters. Used for filters and the results breakdown |
| `difficulty` | no | Exactly `entry`, `intermediate`, `advanced` or `expert` |
| `timeLimit` | no | Seconds allowed when the player turns on the timed challenge: a whole number from 5 to 900. A late answer counts as wrong and is marked as timed out |
| `explanation` | no | Shown after answering. Up to 4000 characters |

`lesson` and `timeLimit` work on every question type. Questions without them play exactly as before.

`command` questions also take the fields in the next section.

## Pictures (`image`)

```json
"image": {
  "file": "vlan-trunk.svg",
  "alt": "PC1 in VLAN 10 is connected to SW1. PC3 in VLAN 10 is connected to SW2. The trunk between SW1 and SW2 allows VLANs 1 and 20."
}
```

- `file` is an SVG, PNG or WebP file in `decks/images/`, with a name of lowercase letters, digits and dashes.
- `alt` is required, up to 1000 characters. Say everything the question needs, without giving the answer away: a screen reader reads it, and `sparkquill play` prints it instead of the picture.
- `sparkquill check` refuses a missing picture, one that no question shows, one over 200 kB, and an SVG with anything but shapes and text.

A deck saved in the browser can use the pictures of the published decks, but can't bring its own.

## Putting things in order (`"type": "ordering"`)

The player sorts the choices. They always start mixed up, never in the right order, whatever order the file has them in. An answer counts only when every choice is in its place.

```json
{
  "id": "q8",
  "type": "ordering",
  "prompt": "A laptop asks a DHCP server for an address. Put the four messages in order.",
  "choices": [
    { "id": "A", "text": "Discover" },
    { "id": "B", "text": "Offer" },
    { "id": "C", "text": "Request" },
    { "id": "D", "text": "Acknowledge" }
  ],
  "answer": ["A", "B", "C", "D"]
}
```

Say in the prompt where the order starts ("from the bottom up", "from most to fewest"), and use it only when one order is right.

## Matching (`"type": "matching"`)

The player picks an option for each choice. The options are every `pair` plus the `decoys`, sorted, so their order gives nothing away. There is no `answer`, because the pairs are the answer.

```json
{
  "id": "q9",
  "type": "matching",
  "prompt": "Match each protocol to its port.",
  "choices": [
    { "id": "A", "text": "SSH", "pair": "22" },
    { "id": "B", "text": "DNS", "pair": "53" },
    { "id": "C", "text": "HTTPS", "pair": "443" }
  ],
  "decoys": ["80"]
}
```

Two choices may share a `pair` (TCP for both SSH and HTTPS), but there must be at least 2 different options. A decoy stops the last match from being free. A decoy that is also a `pair` is refused.

## Typed answers (`"type": "command"`)

The player types a command or a line of code into a terminal-style prompt instead of picking a choice. Use it for CLI commands (Cisco IOS, Bash, PowerShell) and for code answers (Python, C#, JavaScript, HTML, CSS, SQL), on one line or several.

```json
{
  "id": "q12",
  "type": "command",
  "prompt": "Show a one-line summary of every interface and its IP address.",
  "shell": "R1#",
  "accept": ["show ip interface brief"],
  "match": "abbrev",
  "language": "cisco-ios",
  "category": "Verification",
  "difficulty": "entry",
  "explanation": "`sh ip int br` is the short form you will type most often."
}
```

| Field | Required | Rules |
|---|---|---|
| `accept` | yes | 1–20 accepted answers, each up to 500 characters. Any one counts as correct. Trimmed; no duplicates |
| `match` | no | How typed answers are compared: `command` (default), `abbrev`, `code`, `exact`, `regex` or `math`. Left out when it is `command` |
| `caseSensitive` | no | `true` or `false`. Overrides the match mode's default; left out when it equals the default |
| `shell` | no | Prompt shown before the input, e.g. `R1#`, `$`, `PS>`, `>>>`. Up to 40 characters. The player picks one from `language` when it is missing |
| `language` | no | `cisco-ios`, `bash`, `powershell`, `python`, `csharp`, `javascript`, `html`, `css`, `sql`, `kql` or `text`. Labels the terminal |
| `multiline` | no | `true` when the answer takes several lines: a configuration block or a short script. The player gets a box where Enter starts a new line. Left out when it is `false` |
| `form` | no | `math` only: how the answer has to be written, `any` (default), `simplest`, `expanded`, `factored`, `scientific`, `split` (logarithms, products of sines and cosines, or fractions, taken apart) or `joined` (one logarithm, or one function of an angle) |
| `tolerance` | no | `math` only: how far off a number may be, above 0 and up to 1000000 |
| `example` | no | `regex` only: a readable answer to show the player instead of the pattern. It must be one the question accepts. Up to 500 characters |

A `command` question must not have `choices` or `answer`, and the fields above are refused on every other type. `prompt`, `code`, `category`, `difficulty` and `explanation` work as usual.

**Match modes**

| Mode | Case by default | What counts as the same | Example: accepted → also correct |
|---|---|---|---|
| `command` | ignored | Runs of spaces become one; outer spaces ignored | `ls -la` → `LS   -la` |
| `abbrev` | ignored | Same number of words. A word made only of letters and dashes may be shortened to any prefix of 2+ letters; other words (numbers, addresses, `0/1`) must be complete | `show ip interface brief` → `sh ip int br`; `copy running-config startup-config` → `copy run start` |
| `code` | **matters** | Spaces are ignored except between two word characters (`return x`) and inside quotes, which are kept exactly | `print('hi')` → `print( 'hi' )`, but not `print(' hi')` |
| `exact` | **matters** | Only outer spaces are ignored | `13100` → ` 13100 ` |
| `regex` | ignored | The whole trimmed answer must match the pattern | `nmap\s+-p-\s+10\.0\.0\.5` |
| `math` | small letters and capitals are different letters | The value is the same. See [Mark an answer as math](MATH.md#mark-an-answer-as-math) | `1/2` → `0.5`, `2/4` |

`math` works in questions only, not in labs, and `caseSensitive`, `multiline` and `example` don't go with it.

`abbrev` does not expand interface names (`gi0/1` is not `gigabitethernet0/1`); list the short form as another accepted answer if you want it. Regex patterns must work the same in Python and JavaScript, so `(?P<name>…)`, named groups, inline flags like `(?i)`, `\A`, `\Z` and `\z` are refused; use `caseSensitive` instead of flags. Blank answers and answers over 1000 characters are never correct.

**Answers with several lines**

```json
{
  "id": "q10",
  "type": "command",
  "prompt": "From global configuration mode, make GigabitEthernet0/1 an access port in VLAN 20.",
  "shell": "SW1(config)#",
  "accept": ["interface g0/1\nswitchport mode access\nswitchport access vlan 20"],
  "match": "abbrev",
  "language": "cisco-ios",
  "multiline": true
}
```

With `"multiline": true` the lines are compared one by one with the match mode, and empty lines don't count.

- `abbrev` also skips lines with only `!`. The order of the lines matters, so list each order you want to accept.
- `code` in Python compares the blocks: any indentation width works, as long as each line sits in the same block. In other languages a line break counts as a space.
- `exact` keeps the spaces at the start of each line, which suits YAML.
- `regex` sees the whole answer, with `\n` between the lines.

The code that compares answers lives in `src/sparkquill/matching.py` and `web/assets/js/core/matching.js`; `tests/fixtures/matching.json` keeps them in step.

Validation reports every problem at once, with paths such as `questions[4].answer`.

**Strict rules**

- Unknown fields are errors at every level (a typo like `"explaination"` is caught, not ignored).
- Lengths are counted the way JavaScript counts them (UTF-16 units), so a deck that passes in Python also passes in the browser.
- A single-answer question's `answer` must be a string; use `multi-select` for several answers.
- In `decks/`, every `.json` file must be a valid deck named after its id. Any other file (except `README.md`) stops the build.

## Terminal labs

A lab is a simulated shell session: a briefing, then objectives the player completes by typing real commands. Every output comes from the lab file: written out by hand, or worked out from the small set of `files` a lab can carry. Nothing runs on the player's machine. Labs live in `labs/<id>.json` (only lab files and a `README.md` are allowed there) and use their own format, `sparkquill.lab/1`, defined by [`schema/lab.schema.json`](../schema/lab.schema.json).

```json
{
  "$schema": "../schema/lab.schema.json",
  "schema": "sparkquill.lab/1",
  "id": "bash-basics",
  "title": "Bash basics: find your way around",
  "platform": "linux",
  "shell": "bash",
  "difficulty": "entry",
  "timeLimit": 300,
  "briefing": "A command is a program name, then options, then arguments.",
  "objectives": [
    {
      "id": "pwd",
      "task": "Print the folder you are in.",
      "hint": "pwd (print working directory)",
      "accept": ["pwd"],
      "output": "/home/analyst"
    }
  ],
  "commands": [
    { "accept": ["whoami"], "output": "analyst" }
  ]
}
```

**Lab fields**

| Field | Required | Rules |
|---|---|---|
| `$schema` | no | Editor hint, ignored |
| `schema` | yes | Exactly `"sparkquill.lab/1"` |
| `id` | yes | Same slug rules as a deck id; must match the file name |
| `title`, `description`, `tags` | `title` only | Same limits as on a deck |
| `platform` | yes | `linux`, `macos`, `windows`, `cisco` for a router or switch, or `any` for a language console |
| `shell` | yes | `bash` or `zsh` on Linux and macOS; `cmd` or `powershell` on Windows; `ios` on Cisco; `python`, `csharp`, `rust`, `javascript` or `go` (language consoles) with platform `any` |
| `difficulty` | no | Same values as on a question |
| `host`, `user` | no | Shown in the prompt. Default `sparkbox` and `analyst`; `root` gets a `#` prompt |
| `cwd` | no | Starting folder shown in the prompt. For `ios`, the starting mode: `>` (default) or `#` |
| `timeLimit` | no | Seconds for the whole lab, 30 to 3600. Leave it out for an untimed lab |
| `briefing` | yes | The lesson shown before the terminal opens. Up to 4000 characters |
| `objectives` | yes | 1 to 20 tasks, completed in any order |
| `commands` | no | Up to 120 extra commands that print output but complete nothing (for exploring) |
| `files` | no | Up to 200 files and folders of a small read-only disk, for `bash`, `zsh`, `cmd` and `powershell`. See [Files in a lab](#files-in-a-lab) |
| `config` | no | `ios` labs: the running configuration at the start, up to 20,000 characters. See [The configuration of a Cisco lab](#the-configuration-of-a-cisco-lab) |

**Objective and command fields**

| Field | Required | Rules |
|---|---|---|
| `id` | objectives | Unique within the lab |
| `task`, `hint` | `task` on objectives | What to do, and the text `hint` prints |
| `accept`, `match`, `caseSensitive` | `accept` | Accepted commands, compared exactly like typed-answer questions (`command` match by default) |
| `in` | no | Only counts when the current folder is this one (after a `cd`), or for `ios` this mode, such as `(config-if)#` |
| `output` | see rule | Text printed when the command runs. Whitespace is kept |
| `cwd` | see rule | Changes the current folder (for `cd`-style commands), or for `ios` the mode |
| `explanation` | no | Shown when the objective completes |
| `after` | no | Objectives only: the id of an objective higher up that must be solved first. Use it to check a fix with a command that also works before the fix |
| `section` | no | Objectives of an `ios` lab with `config`: the command counts only in this section, such as `interface GigabitEthernet0/1` |

A command needs `output` or `cwd`. In a language console (prompts `>>>`, `>`, `>>`, and `gore>` for Go), the "command" is the name a line starts with, so `print(x)` counts as `print`; use `match: "code"` or `regex` for code answers. Lines the lab does not know get the language's error for an unknown name (`NameError`, `CS0103`, `E0425`, `ReferenceError`, `undefined`). Commands the lab does not know get the shell's real "not found" message, or "(no output in this simulation)" for well-known commands. `help`, `hint`, `tasks`, `history`, `clear` (`cls`, `Clear-Host`) and `exit` are built in. **Cisco IOS labs** (`"platform": "cisco", "shell": "ios"`) keep the IOS mode where other labs keep the folder: `>`, `#`, `(config)#`, `(config-if)#`, `(config-subif)#`, `(config-if-range)#`, `(config-router)#`, `(config-line)#`, `(config-vlan)#`, `(config-std-nacl)#`, `(config-ext-nacl)#`, `(dhcp-config)#`, `(config-route-map)#` and `(config-server-tacacs)#`. The prompt is `host` (default `Router`) plus the mode. Every IOS lab understands `enable`, `disable`, `configure terminal` (`conf t`), `end`, `exit` and the commands that enter a sub-mode (`interface g0/1`, `interface range f0/1 - 12`, `router ospf 1`, `line vty 0 4`, `vlan 10`, `ip access-list extended NAME`, `ip dhcp pool NAME`, `route-map NAME permit 10`, `tacacs server NAME`) without listing them. As on a real router, a global command typed in a sub-mode runs in `(config)#` and moves there, `do CMD` runs an EXEC (`#`) command without leaving configuration mode, and `hostname NAME` renames the prompt. Unknown lines get `% Unknown command…` in EXEC modes and `% Invalid input detected at '^' marker.` in configuration modes, and `show` in configuration mode gets a tip about `do`. Use `"match": "abbrev"` so `sh ip int br` counts; list `conf t` and interface spellings (`g0/1`, `gi0/1`, `GigabitEthernet0/1`) yourself, because words with digits must match in full. Give configuration objectives an `explanation`, since IOS prints nothing when a command works.

### The configuration of a Cisco lab

With `config`, the router keeps a real running configuration. Every configuration command changes it, and `show running-config` prints it:

```json
"config": "hostname R1\n!\ninterface GigabitEthernet0/0\n no ip address\n shutdown\n!\nline vty 0 4\n login\nend",
"objectives": [
  { "id": "ip", "task": "Give G0/0 the address 192.0.2.1/24.", "accept": ["ip address 192.0.2.1 255.255.255.0"], "match": "abbrev",
    "in": "(config-if)#", "section": "interface GigabitEthernet0/0", "explanation": "IOS prints nothing when it works." },
  { "id": "run", "task": "Show the configuration of G0/0.", "accept": ["show running-config interface GigabitEthernet0/0"], "match": "abbrev", "in": "#" }
]
```

- `no` takes a line out, and a second `ip address` or `description` replaces the first. A range changes every port in it.
- `show running-config` also takes `interface g0/0`, `| section`, `| include`, `| exclude` and `| begin`, with `^`, `$` and `|` in the text. These need no `output`.
- `copy running-config startup-config` and `write memory` save it, and `show startup-config` prints what was saved.
- In these labs interface names can be shortened in any way (`g0/0`, `gi 0/0`), so you don't list the spellings. Only ports in `config` exist. Loopbacks, VLAN interfaces, port channels and subinterfaces can be created.
- An `output` that starts with an IOS error, such as `% 10.0.0.0 overlaps with GigabitEthernet0/1`, means the router refused the command, so nothing changes.
- Other `show` commands still need an `output`. The simulator doesn't work out routes or neighbours.

Every line of `config` must be a command the simulator knows. The list is `GRAMMAR` in `src/sparkquill/iosconf.py`, and `sparkquill check` names the lines it doesn't know.

### Files in a lab

With `files`, commands such as `ls`, `cd`, `cat` and `grep` answer by themselves and always agree with each other, so you write a file once and not its every listing:

```json
"files": [
  { "path": "/home/analyst/notes.txt", "content": "TODO\n- read auth.log", "modified": "2026-12-20 12:01" },
  { "path": "/var/log/auth.log", "content": "Dec 20 11:40:17 sparkbox sshd[2391]: Failed password for root", "owner": "root:adm" },
  { "path": "/opt/tool", "size": 2457600, "mode": "755" },
  { "path": "/root", "dir": true, "mode": "700" }
]
```

| Field | Required | Rules |
|---|---|---|
| `path` | yes | The full path: `/var/log/auth.log`, or `C:\\Logs\\app.log` on Windows. Folders on the way are made for you |
| `dir` | no | `true` for a folder (needed only for an empty one, or to give it a mode or a date) |
| `content` | no | The text, up to 20,000 characters. A last line break is added |
| `size` | no | Bytes of a binary file, instead of `content`. It's listed, but it can't be read |
| `modified` | no | `YYYY-MM-DD HH:MM`. Without it: 2026-12-01 09:00, and a folder takes the newest time inside it |
| `owner`, `mode` | no | bash and zsh: `root` or `root:adm`, and `640` or `4755`. Someone who may not read a file gets "Permission denied", and `sudo` gets past it |
| `hidden` | no | `true` for the Hidden attribute on Windows. On Linux and macOS a name that starts with a dot is hidden |

What answers from the files:

- **bash and zsh:** `ls`, `cat`, `less`, `more`, `head`, `tail`, `wc`, `grep`, `egrep`, `sort`, `uniq`, `cut`, `awk` (printing columns), `find`, `file`, `echo`, `pwd`, `cd`, `whoami` and `hostname`, with pipes, wildcards, `sudo`, `$HOME`, `~` and `2>/dev/null`
- **CMD:** `dir`, `type`, `more`, `findstr`, `find`, `echo` and `cd`, with pipes and wildcards
- **PowerShell:** `Get-ChildItem`, `Get-Content`, `Select-String`, `Measure-Object`, `Select-Object`, `Sort-Object`, `Test-Path`, `Get-Location`, `Set-Location`, `Write-Output` and their aliases

An option that isn't simulated says "no output in this simulation" rather than something wrong. Nothing changes the disk: there is no `rm`, `mv` or `>`.

**JavaScript and Go.** The consoles look like `node` and [gore](https://github.com/x-motemen/gore). With `"match": "code"`, a semicolon at the end of a line never matters. In JavaScript, `'a'` and `"a"` are the same, and so are `n => n` and `(n) => n`, so you list each answer once.

**Code on several lines.** In a `python` lab with `"match": "code"`, an accepted answer can hold a whole block, with `\n` between the lines. The console asks for the next line until the block is finished. Line breaks count, and each line must sit in the same block as in your answer, but the player may indent by any width. In the lab builder, end each answer with a line that says `---` when an answer has several lines.

An objective on files needs no `output`. It counts when the command is accepted **and** finds something, so `cat notes.txt` in the wrong folder, or a search with no result (also when `-c` or `wc -l` prints 0), doesn't count. Give the objective an `output` when finding nothing is the answer. The same command with the path written another way (`cat ./notes.txt`, `cat ~/notes.txt`) counts too.

A typed line is tried in this order: objectives, `commands`, manual pages, files, built-ins. A canned `output` therefore always wins over the files. `man ls`, `ls --help`, `dir /?` and `Get-Help Get-ChildItem` print a short manual page in every system lab, and Tab completes commands and paths. Tab never uses the objectives, so it gives no answers away.

The simulator lives in `src/sparkquill/labs.py` (with `labfs.py` for files and `labman.py` for manual pages and `iosconf.py` for Cisco configurations) and `web/assets/js/core/lab.js` (with `labfs.js`, `labman.js` and `iosconf.js`); `tests/fixtures/labs/` keeps them in step.

The website's **lab builder** (`lab-builder.html`) writes this format. It checks every rule while you type, tries every accepted answer the way a player would, and exports the file.

## Catalog (`decks/index.json` in the built site)

Generated by `sparkquill build`, together with `labs/index.json`. Neither is stored in the repository.

## Other formats

Nothing else is accepted as a deck. A spreadsheet comes in with `sparkquill import-csv questions.csv` (columns in [CLI.md](CLI.md)), which writes a proper deck.

Files from CCNA_STUDY and QuizModel, the projects SparkQuill replaced, could be converted until 2.0. If you still have one, the last 1.x version does it: `pip install "sparkquill<2"`, then `sparkquill convert FILE`.

## Shared decks and labs

A deck or lab can travel inside a link (`sparkquill share`, or **Share** on the website). The link is the address of `shared.html` plus `#deck=1.` or `#lab=1.` and the deck or lab:

1. the file as compact JSON, without `$schema`
2. compressed in the zlib format (its checksum catches a link that was cut off or changed)
3. written in URL-safe base64 without `=`

The `1` is the version of this packing. The part after `#` is never sent to a server. A link can be up to 32,000 characters long, and what it unpacks to follows the same rules and the same 2 MB limit as a file. For a bigger one, `shared.html#from=` and the address of a public file on GitHub does the same job.

The code is `src/sparkquill/share.py` and `web/assets/js/core/share.js`; `tests/fixtures/share.json` keeps them in step.

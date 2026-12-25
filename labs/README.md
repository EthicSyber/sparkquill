# labs/

Every Terminal Lab the website publishes lives here, one file per lab, named `<id>.json`.

Only the SparkQuill lab format is accepted: see [Terminal labs in docs/SCHEMA.md](../docs/SCHEMA.md#terminal-labs). `sparkquill check` and CI refuse anything else, so a broken lab never reaches the site.

Labs run in a system shell (`bash`, `zsh`, `cmd`, `powershell`), on a Cisco router or switch (`ios`, with `"platform": "cisco"`), or in a language console (`python`, `csharp`, `rust`, `javascript`, `go`, with `"platform": "any"`). IOS labs keep the mode (`#`, `(config-if)#` …) in `cwd` and `in`, and should use `"match": "abbrev"`. For code answers use `"match": "code"`, or `regex` with a backreference so any variable name works (`\[\s*(\w+)\s+for\s+\1\s+in ...`). A Python answer can have [several lines](../docs/SCHEMA.md#terminal-labs). Every objective needs an `output`, a `cwd` or an `explanation`, unless the lab's `files` or `config` answer it. Give a Cisco lab a `config`, and `show running-config` prints what the player typed ([how it works](../docs/SCHEMA.md#the-configuration-of-a-cisco-lab)).

The website's [lab builder](https://ethicsyber.github.io/sparkquill/lab-builder.html) writes these files, with a terminal to try them in. An accepted answer goes to the first open objective it fits; `after` makes a check wait for its fix.

```bash
sparkquill validate labs        # check everything here
sparkquill lab bash-basics      # try one in your terminal
sparkquill share bash-basics    # a link that holds the whole lab
sparkquill import-link "https://..."   # save a lab someone shared with you
```

Give a system lab `files` and `ls`, `cd`, `cat`, `grep` and friends answer by themselves ([Files in a lab](../docs/SCHEMA.md#files-in-a-lab)). Write outputs by hand only for the rest, copied from the real tool. Keep IP addresses in the documentation ranges (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`) or private ranges and never put real hostnames, accounts or secrets in a lab.

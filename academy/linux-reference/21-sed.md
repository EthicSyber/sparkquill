---
title: sed
group: Text
summary: Changing text in a stream - replace, delete, insert, line ranges, changing files safely, and the few lines you'll need again and again.
---
`sed` reads line by line, applies your commands, and prints the result.

```text
$ cd ~/demo && cat > app.conf <<'END'
> # main
> port = 80
> host = web1
> 
> [tls]
> port = 443
> #cert = /etc/ssl/a.pem
> END
$ sed 's/web1/web2/' app.conf | head -3
# main
port = 80
host = web2
$ sed -n '/^\[tls\]/,$p' app.conf
[tls]
port = 443
#cert = /etc/ssl/a.pem
$ sed '/^#/d; /^$/d' app.conf
port = 80
host = web1
[tls]
port = 443
```

## Which lines?

| Before the command | Means |
|---|---|
| `3`, `$` | line 3, the last line |
| `2,5` | lines 2 to 5 |
| `/re/` | lines that fit |
| `/a/,/b/` | from a line with `a` to the next with `b` |
| `/re/!` | all lines that don't fit |

## Commands

| Command | Does |
|---|---|
| `s/a/b/`, `s/a/b/g`, `s/a/b/2` | replace the first, all, or the second |
| `s\|/usr\|/opt\|` | any character can separate, which is handy for paths |
| `d`, `p` | delete, print (with `-n`, only those) |
| `i text`, `a text`, `c text` | a line before, after, or in its place |
| `y/abc/xyz/` | swap single characters |
| `q` | stop |

`&` in the replacement is what was found, and `\1` the first group. `-E` turns on extended expressions:

```text
$ sed -E 's/^(\w+) = (.*)$/\1: "\2"/' app.conf | sed -n '2,3p'
port: "80"
host: "web1"
```

## Change a setting in one section

```text
$ sed -i.bak '/^\[tls\]/,/^\[/ s/^port = .*/port = 8443/' app.conf
$ diff app.conf.bak app.conf
6c6
< port = 443
---
> port = 8443
```

`-i` changes the file, and `-i.bak` keeps the old one. `sed` writes a new file and puts it in the place of the old one. So a symbolic link becomes a normal file, unless you add `--follow-symlinks`.

> [!PITFALL]
> `sed -i` succeeds even if nothing was found. After an important change, check with `grep -q` that the new line is there.

## Lines to keep

| Line | Does |
|---|---|
| `sed -n '100,120p;120q' f` | lines 100 to 120 of a large file, without reading the rest |
| `sed 's/[[:space:]]*$//'` | removes spaces at the end of lines |
| `sed 's/\r$//'` | removes the line ends of Windows |
| `sed 's/^#\(cert\)/\1/'` | switches a line on that was a comment |
| `sed "s/x/$(printf '%s' "$v" \| sed 's/[&/\]/\\&/g')/"` | puts any text into a replacement |

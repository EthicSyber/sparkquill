---
title: os, sys, subprocess and shutil
group: Standard library
summary: Environment variables, command-line arguments and exit codes, running other programs safely, and copying, moving and archiving files.
---
## os and sys

```python
import os, sys

os.environ.get("API_KEY")              # None if unset
os.environ.get("PORT", "8000")         # with a default
os.getenv("HOME")
os.getcwd(); os.chdir("/tmp")
os.cpu_count()
os.getpid()

sys.argv                               # ['script.py', 'arg1', ...]
sys.version_info >= (3, 12)
sys.platform                           # 'darwin', 'linux', 'win32'
sys.executable                         # the running Python
sys.exit(1)                            # non-zero = failure for shells and CI
print("error!", file=sys.stderr)
```

> [!TIP]
> Keep secrets (API keys, passwords) in environment variables or a `.env` file that is in `.gitignore`, never in your code. Read them with `os.environ`; the third-party `python-dotenv` loads a `.env` file for you.

## subprocess: run other programs

```python
import subprocess

result = subprocess.run(
    ["git", "status", "--short"],      # a list: no shell, no quoting problems
    capture_output=True, text=True, check=True, timeout=30,
)
print(result.stdout)
result.returncode                      # 0 on success
```

| Argument | Does |
|---|---|
| `capture_output=True` | collect stdout and stderr instead of printing |
| `text=True` | strings instead of bytes |
| `check=True` | raise `CalledProcessError` if the exit code isn't 0 |
| `timeout=30` | raise `TimeoutExpired` if it hangs |
| `cwd="path"` | run in another folder |
| `env={**os.environ, "X": "1"}` | change the environment |
| `input="data"` | send to stdin |

> [!WARNING]
> Avoid `shell=True` with any value that came from a user or a file: `subprocess.run(f"ping {host}", shell=True)` lets `host = "x; rm -rf ~"` run. Pass a list instead. If you really need a shell string, quote each piece with `shlex.quote`.

```python
import shutil
if shutil.which("ffmpeg") is None:    # is a program installed?
    sys.exit("ffmpeg not found; install it first")
```

For long-running processes you read line by line, use `subprocess.Popen(..., stdout=subprocess.PIPE, text=True)` and loop over `proc.stdout`.

## shutil: whole files and trees

```python
import shutil
shutil.copy2("a.txt", "backup/")          # copy a file (keeps timestamps)
shutil.copytree("site", "site-backup", dirs_exist_ok=True)
shutil.move("old/report.pdf", "archive/")
shutil.rmtree("build", ignore_errors=True)
shutil.make_archive("backup-2026-12-21", "zip", root_dir="notes")   # creates backup-2026-12-21.zip
shutil.unpack_archive("backup.zip", "restore/")
shutil.disk_usage("/")                    # total, used, free bytes
```

## Try it

```python
import os, shutil, subprocess, sys

result = subprocess.run([sys.executable, "-c", "print(6 * 7)"],
                        capture_output=True, text=True, check=True)
print("child said:", result.stdout.strip())
print("python found at:", shutil.which("python3") is not None)
print("mode:", os.environ.get("APP_MODE", "development"))
total, used, free = shutil.disk_usage("/")
print(f"disk: {used / total:.0%} used")
```

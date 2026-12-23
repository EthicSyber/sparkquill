---
title: Lab setup (Mac)
group: Using the Academy
summary: Set up your coding lab once for every track: Homebrew, Git, the .NET SDK, Node.js, VS Code and its extensions, a folder layout, and a quick check that everything works.
---
Do this once, in about 30 minutes, and every track works the same way. Each track also starts with a short **Module 0** that checks the parts that track needs.

## What you'll install

| Tool | Needed for | Check command |
|---|---|---|
| Homebrew | installing everything else | `brew --version` |
| Git | saving your work, every track | `git --version` |
| .NET SDK (11) | C# Guide, Pocket Quest, Sentinel, Cinderdeep, Small C# tools, ASP.NET Core | `dotnet --version` |
| Node.js (LTS) | JavaScript (Node parts and tooling) | `node --version` |
| VS Code | editing everything | `code --version` |
| A modern browser | JavaScript, the Academy, testing APIs | Chrome, Safari, Firefox or Edge |

## 1. Homebrew

Homebrew is the package manager for macOS. Open **Terminal** and paste the install command from [brew.sh](https://brew.sh). When it finishes, it prints two `echo ... >> ~/.zprofile` / `eval ...` lines for Apple Silicon Macs: **run them**, then open a new terminal window.

```bash
brew --version
```

## 2. Git

```bash
brew install git
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
```

## 3. The .NET SDK

Install the **.NET 11 SDK** for macOS **Arm64** (Apple Silicon) from [dot.net](https://dotnet.microsoft.com/download), or with Homebrew:

```bash
brew install --cask dotnet-sdk
dotnet --list-sdks          # should show 11.0.x
```

For ASP.NET Core over HTTPS on your machine, trust the development certificate once:

```bash
dotnet dev-certs https --trust
```

## 4. Node.js

Pick **one** option:

- **Simple:** download the **LTS** installer from [nodejs.org](https://nodejs.org).
- **Flexible** (switch versions per project later): use a version manager:

```bash
brew install fnm
echo 'eval "$(fnm env --use-on-cd --shell zsh)"' >> ~/.zshrc
source ~/.zshrc
fnm install --lts
```

Then check:

```bash
node --version
npm --version
```

## 5. VS Code and extensions

Install VS Code from [code.visualstudio.com](https://code.visualstudio.com). Open it, press **⇧⌘P**, run **Shell Command: Install 'code' command in PATH**, then install the extensions from the terminal:

```bash
code --install-extension ms-dotnettools.csdevkit        # C#: IntelliSense, debugging, tests
code --install-extension humao.rest-client             # run .http files (ASP.NET track)
code --install-extension dbaeumer.vscode-eslint         # JavaScript linting (J27+)
code --install-extension esbenp.prettier-vscode         # formatting for JS, HTML, CSS
code --install-extension ms-vscode.live-server          # Live Preview for HTML pages
```

> [!TIP]
> JetBrains **Rider** is an excellent alternative for C# and ASP.NET (and handles JavaScript too). Everything in the tracks works in either editor.

## 6. Your lab folder

Keep all your practice code in one place, with one folder per track:

```bash
mkdir -p ~/CodingLab/{csharp-guide,pocket-quest,sentinel,cinderdeep,csharp-tools,aspnet,javascript,html-css}
cd ~/CodingLab
git init
dotnet new gitignore        # ignores bin/, obj/ and editor files
echo "node_modules/" >> .gitignore
```

```text
~/CodingLab/
  csharp-guide/    M01/, M02/, ... one console project per module
  pocket-quest/    PocketQuest/
  sentinel/        Sentinel/
  cinderdeep/      Cinderdeep.slnx, src/, tests/
  csharp-tools/    one folder for each tool: Dupes/, Leakcheck/, ...
  aspnet/          QuoteApi/, BooksApi/, EventsApi/, ...
  javascript/      j01/, j02/, ... an index.html + app.js per module
  html-css/        h01/, h02/, ... an index.html + styles.css per module
.gitignore
```

> [!HINT]
> Commit after every finished module: `git add . && git commit -m "Finish J3"`. It costs ten seconds, and your history becomes a record of your progress that you can always go back to.

## 7. Check everything at once

Paste this into the terminal. Every line should print a version, not "command not found":

```bash
for cmd in brew git dotnet node npm code; do
  printf "%-7s " "$cmd"
  if command -v "$cmd" >/dev/null; then "$cmd" --version | head -1; else echo "MISSING"; fi
done
```

Then a 60-second smoke test of each stack:

```bash
cd ~/CodingLab/csharp-guide && dotnet new console -n Smoke && dotnet run --project Smoke
cd ~/CodingLab/javascript && node -e 'console.log("Node works:", 6 * 7)'
cd ~/CodingLab/aspnet && dotnet new web -n SmokeWeb && cd SmokeWeb && dotnet run
#   open the URL it prints; you should see "Hello World!". Ctrl+C to stop.
```

Delete the smoke projects afterwards (`rm -rf ~/CodingLab/csharp-guide/Smoke ~/CodingLab/aspnet/SmokeWeb`).

## Troubleshooting

| Problem | Fix |
|---|---|
| `command not found: dotnet` (or `node`, `code`) | open a **new** terminal window; if it persists, re-run the installer's PATH step |
| `dotnet --list-sdks` shows no 11.0 | install the .NET 11 SDK (not just the runtime) |
| a .NET project says it targets a version you don't have | change `<TargetFramework>` in the `.csproj` to the version you have, e.g. `net10.0` |
| "address already in use" | another app is on that port: stop it, or run with `--urls http://localhost:5300` |
| the browser warns about the HTTPS certificate | run `dotnet dev-certs https --trust`, then restart the browser |
| VS Code doesn't show C# errors | open the **folder** containing the `.csproj`, not a single file |
| `fnm` not found after install | check that the `eval "$(fnm env ...)"` line is in `~/.zshrc`, then open a new terminal |

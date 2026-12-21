---
title: "How to: build a command-line tool"
group: How to
summary: Parse arguments and options, print help, use exit codes and stderr properly, read from stdin for pipes, and package the result as a dotnet tool.
---
## Reading args by hand

For a tool with one or two commands, `args` and a `switch` are enough:

```csharp
// usage: wc2 [--lines] [file]
bool linesOnly = false;
string? path = null;

foreach (string a in args)
{
    switch (a)
    {
        case "-l" or "--lines": linesOnly = true; break;
        case "-h" or "--help":
            Console.WriteLine("usage: wc2 [--lines] [file]\nCounts lines and words in a file, or stdin.");
            return 0;
        case var flag when flag.StartsWith('-'):
            Console.Error.WriteLine($"wc2: unknown option {flag}");
            return 2;
        default: path = a; break;
    }
}

TextReader input = path is null ? Console.In : File.OpenText(path);   // read stdin when no file: works in pipes
int lines = 0, words = 0;
while (input.ReadLine() is string line)
{
    lines++;
    words += line.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries).Length;
}

Console.WriteLine(linesOnly ? $"{lines}" : $"{lines} lines, {words} words");
return 0;
```

```bash
dotnet run -- --lines notes.txt
cat notes.txt | dotnet run -- -l
```

## Conventions that make a tool pleasant

| Do | Why |
|---|---|
| Results to **stdout**, messages and errors to **stderr** | `tool > out.txt` keeps errors on screen |
| Exit `0` on success, `1` on failure, `2` on bad usage | scripts and CI can check `$?` |
| Support `--help` and `-h` | the first thing people type |
| Read stdin when no file is given | it fits into pipes |
| Offer `--json` for machine-readable output | other tools can consume it |
| No colour when output is redirected | check `Console.IsOutputRedirected` |

## System.CommandLine for real tools

```bash
dotnet add package System.CommandLine
```

```csharp
using System.CommandLine;

var file = new Argument<FileInfo>("file") { Description = "The log to scan" };
var level = new Option<string>("--level", "-l") { Description = "Minimum level", DefaultValueFactory = _ => "WARN" };
var json = new Option<bool>("--json") { Description = "Print JSON" };

var root = new RootCommand("Scan a log file for problems") { file, level, json };
root.SetAction(parse =>
{
    FileInfo f = parse.GetValue(file)!;
    if (!f.Exists) { Console.Error.WriteLine($"No such file: {f.FullName}"); return 1; }
    // ... scan ...
    return 0;
});

return root.Parse(args).Invoke();
```

You get `--help`, validation, typo suggestions and tab completion for free. The API changed between preview releases; check the version you install against its docs.

## Ship it as a dotnet tool

```xml
<!-- in the .csproj -->
<PackAsTool>true</PackAsTool>
<ToolCommandName>logscan</ToolCommandName>
<PackageId>EthicSyber.LogScan</PackageId>
<Version>1.0.0</Version>
```

```bash
dotnet pack -c Release
dotnet tool install --global --add-source ./bin/Release EthicSyber.LogScan
logscan app.log --level ERROR
dotnet tool uninstall --global EthicSyber.LogScan
```

Or publish a single native file people can run without .NET installed: see [publishing](/reference/how-to-publish-an-app).

> [!TIP]
> Hand-parsing `args` is fine for one or two options. System.CommandLine adds `--help`, validation and tab completion, and packing the app as a dotnet tool lets anyone install it with one command.

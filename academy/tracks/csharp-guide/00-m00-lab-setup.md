---
title: "M0: Lab setup"
group: "Part 0: Lab setup"
summary: Get your C# lab ready in 15 minutes: check the .NET SDK and VS Code, create a project per module, learn the run-edit-debug loop, and set up Git.
labs: [dotnet-cli-workflow]
---
## What you'll do

- Check the tools this guide needs
- Create the folder you'll use for every module
- Run, edit and **debug** your first program
- Commit your work with Git

If you haven't installed anything yet, do the shared [Lab setup](/docs/lab-setup) page first, then come back.

## Checklist

- [ ] `dotnet --list-sdks` shows an 11.0 SDK
- [ ] VS Code has the **C# Dev Kit** extension (or you're using Rider)
- [ ] `~/CodingLab/csharp-guide` exists and is inside a Git repository

## Create the module 1 project

```bash
cd ~/CodingLab/csharp-guide
dotnet new console -n M01
code M01
```

In VS Code, open `Program.cs`, then open the integrated terminal with **⌃`** and run:

```bash
dotnet run
```

## The edit-run loop

```bash
dotnet watch run
```

Now change the text in `Program.cs` and save. The program reruns automatically. Keep `dotnet watch` running while you work through a module. If it ever gets confused, press Ctrl+C and start it again.

## Debugging: your most underused tool

1. Click in the gutter to the left of a line number in `Program.cs`: a **red dot** (breakpoint) appears.
2. Press **F5** (choose **C#** if VS Code asks).
3. The program stops at your breakpoint. Hover over variables to see their values, look at the **Variables** panel, and step through with **F10** (next line) and **F11** (into a method).

> [!HINT]
> When a program does something you don't expect, set a breakpoint just before it and look at the actual values. It's faster than adding `Console.WriteLine` everywhere, and it shows you everything at once.

> [!PITFALL]
> If F5 runs a different project, or does nothing, make sure you opened the **project folder** (`M01`), not the parent folder or a single file.

## Save your progress

```bash
cd ~/CodingLab
git add csharp-guide/M01
git commit -m "M1: first program"
```

## How to work through each module

1. Read a section and **type** the examples into your module project.
2. Do the practice exercises **before** opening the hints. Open a hint only after 10 minutes of being stuck.
3. Build the project in its own console project (`dotnet new console -n M02Project`).
4. Answer the self-check questions out loud or in a note on the lesson page.
5. Tick **Mark this lesson complete**, and commit.

Next: **M1: How C# runs, and your first program**.

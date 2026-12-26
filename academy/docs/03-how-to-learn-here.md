---
title: How to learn in the Academy
group: Using the Academy
summary: The tracks, the lesson format, the callout boxes, notes, and how lessons connect to quizzes, labs and your Claude tutoring chats.
---
## The tracks

| Track | Kind | Best for |
|---|---|---|
| [The C# Guide](/tracks/csharp-guide) | full tutorial and reference, a project per module | learning C# thoroughly, topic by topic, and looking things up later |
| [Pocket Quest](/tracks/pocket-quest) | one project: a console RPG that becomes a web API | learning C# by building, with fun stakes |
| [Sentinel](/tracks/sentinel) | one project: a security log analyzer | applying C# to a real business problem in cyber |
| [Cinderdeep](/tracks/cinderdeep) | one project: a stealth roguelike for the terminal | practising C# on game problems: random levels, line of sight, path finding, replays |
| [Small C# tools](/tracks/csharp-tools) | six separate tools, one for each lesson, in any order | useful programs in an evening: files, Git, the web, encryption, parsing, networking |
| [ASP.NET Core](/tracks/aspnet) | full tutorial, a project per module | building web APIs and apps with .NET |
| [Django](/tracks/django) | one small site, then a help desk, then full-scale projects | building web applications in Python, from the first page to sites that hold up |
| [JavaScript](/tracks/javascript) | full tutorial, runnable examples | the language of the browser, from zero |
| [HTML & CSS](/tracks/html-css) | full tutorial, live resizable previews | page structure, styling, layout and accessibility |
| [Java from the ground up](/tracks/java-foundations) | full tutorial, a program per module that you attack and repair | learning Java from zero, with secure coding in every lesson |
| [Algebra from the ground up](/tracks/algebra) | one idea per lesson, worked examples, graphs you can move | learning algebra from the start, or repairing the part that never made sense |
| [Beautiful pages](/tracks/web-templates) | a finished page template in every lesson | design with HTML and CSS: space, type, colour and motion, after HTML & CSS H15 |

Each tutorial track starts with a **Module 0: Lab setup** (M0, A0, J0, H0) that checks the tools that track needs. Do the shared [Lab setup](/docs/lab-setup) once first.

A good rhythm for C#: learn a concept in the Guide, build with it in Pocket Quest, then use it in Sentinel a few days later. Seeing the same idea in several contexts is what makes it stick. Start ASP.NET Core once you're through C# Guide Part 4. JavaScript and HTML & CSS can run alongside everything else; do HTML & CSS H1–H14 before JavaScript J14.

## The lesson format

Every written lesson follows the same shape, so you always know where you are:

1. **Why**: what the project needs now.
2. **Pseudocode**: the plan in words. Try writing the code from this alone before reading on.
3. **Code / step by step**: numbered steps, naming which file and which spot each change goes in.
4. **How it works**: the mental model, then traces and tables.
5. **Challenge**: apply it yourself, somewhere else in the project.
6. **Self-check**: answer these out loud or in a note, *before* looking anything up.
7. **Checkpoint**: what you finished and what's next.

## The colored boxes

> [!NOTE]
> Background worth knowing: how something works under the hood.

> [!PITFALL]
> The mistake most people make here.

> [!INTERVIEW]
> What gets asked about this in job interviews, and the answer that scores.

> [!TIP]
> A shortcut or habit worth having.

> [!CHALLENGE]
> Your turn.

> [!CHECK]
> Questions to test yourself.

## Practice in SparkQuill

Lessons that have a matching quiz deck or Terminal Lab end with a **Practice in SparkQuill** box. Do the lesson, then take the quiz to check what stuck, or open the lab to type the commands for real. Finished lessons, quizzes and labs all earn XP on the same profile.

To practise reading data, open the [data dashboard](/data-dashboard). It opens your own files (CSV, JSON, logs, Excel, SQLite, Parquet and XML) and comes with practice files, such as [a night-time SSH attack](/data-dashboard#ssh-attack), each with questions to answer from the data.

## Notes

Every lesson and reference page has a **Your notes** box at the bottom. Notes are written in Markdown: `**bold**`, `*italic*`, backticks for `code`, three backticks on their own lines for a code block, `-` or `1.` for lists, `>` for a quote, `#` for a heading and `[text](https://…)` for a link. Press **Preview** to see the note before you save it. Good things to note:

- the self-check answers, in your own words
- the bug you hit and how you fixed it
- anything that surprised you

All notes are also listed on the [Academy home](/academy#notes), where you can export and import them, or download them all as one Markdown file to keep with your own notes. The **Back up** button on the home page saves your XP profile and every note in one file, and **Restore** merges it back, in this browser or another one.

## With your Claude chats

The Academy mirrors the tutoring project you run with Claude:

- Say **"resume"** in a project chat to continue the main track; Claude reads your roadmap's progress log and handoff.
- Say **"drill"** in a separate chat for one-concept drills.
- When you finish a lesson in a chat, press **Mark as done** at the bottom of the lesson, and paste your best explanation into a note.

## When a lesson says "outline"

Outline lessons show what they'll cover but aren't written yet. They get written as you reach them, and you can write them yourself: see [Adding and editing content](/docs/adding-content).

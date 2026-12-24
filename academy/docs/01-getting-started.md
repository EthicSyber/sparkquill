---
title: Getting started
group: Using the Academy
summary: What the Academy is, how to open it, where your progress and notes are kept, and how to back them up.
---
## What this is

The **SparkQuill Academy** is a set of lesson tracks that sits next to the quizzes and Terminal Labs. Lessons teach, quizzes check what stuck, and labs let you practise at a prompt. Most lessons end with a **Practice in SparkQuill** box that links to the matching quiz deck or lab.

> [!TIP]
> New machine? Do the [Lab setup](/docs/lab-setup) first. It installs everything the tracks need, and checks it works.

## Open it

- **Online:** open the SparkQuill site and choose **Academy** in the menu. Nothing to install.
- **On your Mac:** in your SparkQuill folder, run `sparkquill serve` and open **http://localhost:8080/academy.html**. This is the same site, served from your copy of the repository.

```bash
cd ~/Developer/sparkquill
source .venv/bin/activate
sparkquill serve
```

The Academy works offline once the page has loaded: lessons are plain HTML, and runnable examples run inside your browser.

## Where your data lives

| What | Where |
|---|---|
| Lessons marked done | your browser's storage for the site |
| Your notes | your browser's storage for the site |
| XP, ranks and badges | your browser's storage (the same profile as quizzes and labs) |
| Lessons, reference and docs | `academy/**/*.md` in the repository |

Nothing is sent anywhere. That also means progress stays in the browser you used: the online site and `localhost` keep separate copies.

## Back up and move your notes

On the [Academy home](/academy#notes), **Export** downloads your notes and done marks as one JSON file. **Import** on another browser (or after clearing site data) merges them back in. Imports are checked first, and a damaged file is refused with the reason.

To save everything at once, use **Back up** under Your progress on the home page. That file holds your notes too, with your XP, quiz history, memory cards, flags, paused runs, and your own decks and labs. **Restore** merges it into any browser.

> [!PITFALL]
> Clearing your browser's site data deletes notes and progress. Export or back up first if there is something you want to keep.

## Coming from CodingAcademy?

The Academy used to be a separate Blazor app called CodingAcademy. Every track, reference page and doc moved here unchanged, with the same lesson keys. Notes from the old app lived in `App_Data/notes.json`; to keep one, paste it into the notes box on the lesson it belongs to.

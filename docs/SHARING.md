# Share a deck or lab

You can give somebody a deck or a lab you made, and they can play it in their own browser. They don't need an account, and neither do you, unless you want the short link in the second part.

Want to see it first? [Watch a short recording](https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-share.gif).

## Which way to choose

| Way | Good for | You need |
|---|---|---|
| [A link](#a-link) | most decks and labs | nothing |
| [A short link, with a Gist](#a-short-link-with-a-gist) | big decks, long links that get cut off, decks you'll change later | a GitHub account |
| [The file](#the-file) | somebody who can't open links, or a copy to keep | nothing |

> **Keep in mind:** the answers are always part of what you share. Somebody who knows how can read them, so don't use a shared deck as a graded test.

## A link

1. Find your deck under [Your decks](https://ethicsyber.github.io/sparkquill/quizzes.html#custom-title) on the Quizzes page, or your lab under [Your labs](https://ethicsyber.github.io/sparkquill/terminal.html#your-labs) on the Labs page.
2. Press **Share**. The same button is at the top of the deck builder and the lab builder.
3. Press **Copy link** and send it: in a chat, a mail, or anywhere else you can paste text. On a phone, **Send…** opens your apps.

![The Share dialog for the deck Home network basics: a box with the link, the Copy link button, and a line that opens the part about GitHub.](pictures/share.png)

The whole deck is packed into the link itself, so it's never uploaded anywhere. That has two effects:

- **A link never changes.** If you edit your deck later, send a new link.
- **A link gets longer with every question.** Some chat apps cut long links short, and SparkQuill tells you when yours is long enough for that to happen. Beyond 32,000 characters, about 150 to 200 questions, it makes no link at all. Use a Gist or the file then.

## A short link, with a Gist

A [Gist](https://gist.github.com/) is a page on GitHub that holds a file. You put the deck there once, and SparkQuill makes a short link to it.

### 1. Download the file

Press **Share**, open **A short link, with GitHub**, and press **Download the deck file** (or **Download the lab file**). Leave this page open: you'll come back to it.

### 2. Make the Gist

1. Open [gist.github.com](https://gist.github.com/) and sign in.
2. Drag the file you downloaded into the big text box. Check that the name above it ends in `.json`.
3. Press **Create secret gist**. If you want people to find it by searching, choose **Create public gist** from the arrow next to the button.
4. Copy the address of the page you land on. It looks like `https://gist.github.com/your-name/` and a long row of letters and digits.

> **Secret doesn't mean private.** A secret Gist isn't listed or searchable, but anybody who has its address can read it. Both kinds work with SparkQuill.

### 3. Make the link

![The part of the Share dialog about GitHub: the address of a Gist is filled in, and the short link stands below it with a Copy link button.](pictures/gist.png)

1. Go back to SparkQuill and paste the address under **Address on GitHub**.
2. Press **Make the link**, then **Copy link**.
3. Open the link yourself once, to be sure that it works.

### Change it later

Edit the Gist on GitHub and paste in the new version of your file. The link stays the same, and whoever opens it from then on gets the new version. Copies that people saved before stay as they are.

A file in a public GitHub repository works the same way: open the file on GitHub and copy its address.

## The file

**Export JSON** in the [deck builder](https://ethicsyber.github.io/sparkquill/builder.html) and in the [lab builder](https://ethicsyber.github.io/sparkquill/lab-builder.html) saves a file that you can send like any other. The other person opens the same builder, presses **Import JSON**, chooses the file and saves it.

## Open what somebody sent you

Click the link. If your program doesn't make it clickable, copy it and paste it on the [Shared with you](https://ethicsyber.github.io/sparkquill/shared.html) page. The address of a Gist works there too.

![A shared deck before it is saved: its title and description, two questions of two kinds, and the buttons Save and Save and start.](pictures/open.png)

- You see what's in it first. Nothing is saved until you press **Save** or **Save & start**.
- If it's on GitHub, SparkQuill asks before it gets it from there.
- If you already have a different one with the same id, you choose between **Save as a copy** and **Replace mine**.

Nobody has checked a shared deck, so look an answer up if it seems wrong. A lab can't do anything to your computer: its terminal is only simulated.

## From the terminal

With the [sparkquill package](PYTHON.md#install) you can do the same without a browser:

```bash
sparkquill share decks/home-network-basics.json   # prints the link; an id works too
sparkquill import-link "PASTE THE LINK HERE"      # saves the deck or lab as a file
```

`import-link` reads links that hold the whole deck. It never goes online, so it can't open a short one.

## When something goes wrong

| Message | What to do |
|---|---|
| This link is damaged | Part of it was cut off on the way. Ask for it again, or for the file or a short link |
| … is too big for a link | Use a Gist or send the file |
| This link was made by a newer version of SparkQuill | Reload the page, then open the link again |
| GitHub has no public file at this address | The Gist was deleted, the address is wrong, or the repository is private |
| GitHub is not answering right now | Too many requests came from your network. Try again in an hour |
| This Gist has 2 decks or labs in it | Add the file you want to the end of the address. The message shows how |
| … is not a SparkQuill deck or lab | The Gist or file holds something else. Export it from the builder again |

How the links are built is described under [Shared decks and labs](SCHEMA.md#shared-decks-and-labs).

# Build your first deck

In about ten minutes you'll have a small quiz of your own, saved in your browser and ready to play. You need nothing but the website: no account, and nothing to install.

Want to see it first? [Watch a short recording](https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-builder.gif).

## 1. Open the builder

Go to the [deck builder](https://ethicsyber.github.io/sparkquill/builder.html). You can also get there from the home page, with **Build a deck**, or from **+ New deck** at the bottom of the [Quizzes](https://ethicsyber.github.io/sparkquill/quizzes.html) page.

Your draft is saved in this browser while you type, so you can close the page and go on later.

## 2. Name the deck

![The top of the builder: a row of buttons from Save to Redo, and below it the title Home network basics, the deck id home-network-basics, the tag networking and a description.](pictures/deck.png)

- **Title** is the only field you have to fill in here.
- **Deck id** is made from the title. It becomes the file name, so most people leave it alone.
- **Tags** are words to sort by, with commas between them. Your deck shows them as labels.
- **Description** is the line under the title on the deck's card.

## 3. Write a question

The builder starts with an empty multiple choice question.

![A finished question: the text "What does DNS turn a name into?", four choices with An IP address marked as correct, an explanation, and the word Ready in green.](pictures/question.png)

1. Type the question.
2. Fill in the choices. Use **+ Add choice** for more, or ✕ to remove one. A question can have two to eight.
3. Mark the right one with **correct**.
4. Write an **explanation**. It's optional, but it's what people learn from when they get the answer wrong.

**Difficulty** and **category** are optional too. The results are split by both, and you can start a quiz with only one category.

When nothing is missing, the question says **✓ Ready**.

> **Tip:** The choices are shuffled each time, so don't write an answer like "Both A and C".

## 4. Add a typed answer

Buttons for every kind of question are below the last one. **+ Typed answer** makes one where people type a command or a line of code instead of choosing.

![The fields of a typed answer: the prompt is a dollar sign, the language is Bash, two spellings of a ping command are accepted, and a test with extra spaces says accepted.](pictures/typed.png)

- Put every right answer in **Accepted answers**, one on each line.
- Type an answer in the box below to test it. In the picture, the extra spaces don't matter.
- **Shell prompt** is what stands before the input, such as `$` or `R1#`.

These are all the kinds:

| Kind | What people do | What you fill in |
|---|---|---|
| Multiple choice | choose one | the choices, one marked correct |
| True / false | choose one | which one is right |
| Select all that apply | choose several | the choices, every right one ticked |
| Typed answer | type a command, code, a number or [math](MATH.md) | every answer you accept |
| Put in order | sort the choices | the choices in the right order |
| Match pairs | find what belongs together | each choice and what it goes with |

You can move a question with its arrows, copy it with ⧉ or delete it with ✕. **Undo** brings back anything you changed on this page.

## 5. Save it

Press **Save**. If something is missing, nothing is saved yet, and the question lists what to fix:

![A question with five problems listed in red: the text of four choices is required, and an answer is required.](pictures/problems.png)

`choices[0].text is required` means that the first choice is empty: the list counts from zero. `answer is required` means that no choice is marked as correct.

## 6. Play it

**Save & play** saves the deck and opens it. Try every question once, the way somebody else would, and read your explanations.

![The deck being played: the question about DNS was answered correctly, and the explanation is shown below the choices.](pictures/play.png)

Later you'll find the deck under **Your decks** on the [Quizzes](https://ethicsyber.github.io/sparkquill/quizzes.html#custom-title) page, where you can play, edit, share or delete it.

![The Your decks part of the Quizzes page, with one deck and its buttons, among them Edit, Share and Delete.](pictures/your-decks.png)

## 7. Keep a copy

Your decks live in this browser and nowhere else. If you clear its data, they're gone. There are two ways to keep them safe:

- **Export JSON** in the builder saves this one deck as a file. **Import JSON** opens it again, in any browser.
- **Back up** on the [home page](https://ethicsyber.github.io/sparkquill/#progress-title) saves all your decks and labs, your results and your notes in one file. **Restore** brings them back.

## Start from a deck that's already there

You don't have to start with an empty page. Every published deck has a **Remix** button that opens a copy of it in the builder. Change what you like and save it: the original stays as it is.

## Write questions in a spreadsheet

For a lot of questions, a spreadsheet is quicker. This way needs [Python and the sparkquill package](PYTHON.md#install):

```bash
sparkquill import-csv questions.csv --title "Home network basics"
```

That checks every row and writes `decks/home-network-basics.json`, or names the rows that need fixing. The [columns](CLI.md#csv-columns) are on the command line page. Open the file in the builder with **Import JSON**.

## What next

- Write [formulas, math answers and graphs](MATH.md).
- [Share your deck](SHARING.md) with a link, a Gist or a file.
- Look up a field in the [deck format](SCHEMA.md), for example the time limit of a question.
- Put your decks on a website of your own with [`sparkquill init`](PYTHON.md#init-start-a-site-of-your-own).

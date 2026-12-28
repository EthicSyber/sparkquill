---
title: "ST31: Surprises"
group: "Unit 2: Chance"
summary: Three questions on which nearly everybody is wrong, and all the tools on one page.
---
## What you'll learn

- why shared birthdays are common
- what to do when a host opens a door
- how to choose the right tool

## 23 people

How many people do you need in a room for a better than even chance that two of them have the same birthday? Most people guess about 180. The answer is **23**.

Turn it around, as in [ST21](/tracks/statistics/st21-at-least-once): how likely is it that all birthdays are **different**? The first person can have any day. The second must miss one day, the third two, and so on:

```math
\frac{365}{365} \cdot \frac{364}{365} \cdot \frac{363}{365} \cdot \ldots \cdot \frac{343}{365} \approx 0.493
```

So the chance of at least one match is $`1 - 0.493 = 0.507`$. With 50 people, it's 97%.

Why does it feel wrong? You think of yourself. That somebody has **your** birthday is rare. But there are $`\binom{23}{2} = 253`$ pairs in the room, and any of them will do.

```graph
alt: The chance of a shared birthday for 0 to 70 people, as a curve that looks like a stretched S. It passes one half at 23 and is close to 1 at 60.
title: The chance that two share a birthday
x: 0..72
y: 0..1.1
xstep: 10
ystep: 0.25
y = 1 - e^(-(x*(x - 1))/730 - x*(x - 1)*(2x - 1)/1598700) for 1..72
point (23, 0.507) "23 people"
point (50, 0.970)
text (56, 0.9) "50 people"
```

That matters for computers, too. If a system gives every file one of a million short names at random, two files share a name much sooner than you'd think: after about 1200 files.

## Three doors

In a TV show, there's a car behind one of three doors, and a goat behind each of the others. You choose door 1. The host **knows** where the car is. He opens another door, always one with a goat, and asks: do you want to switch?

It seems that two doors are left, so it's fifty-fifty. It isn't.

| The car is behind | You stay | You switch |
|---|---|---|
| door 1 | car | goat |
| door 2 | goat | car |
| door 3 | goat | car |

All three rows are equally likely. If you stay, you win in one row of three. If you switch, you win in two. **Switching doubles your chance, from $`\frac{1}{3}`$ to $`\frac{2}{3}`$.**

The host gives you information, because he isn't allowed to open the door with the car. When this puzzle was in a magazine in 1990, thousands of readers wrote angry letters, among them professors of mathematics. The magazine was right.

> Still not sure? Take 100 doors. You choose one. The host opens 98 doors with goats. Do you really think your first choice is as good as the one door he left closed?

## Two children

*A family has two children. At least one of them is a girl. How likely are both girls?* Take a boy and a girl as equally likely. The four families are GG, GB, BG and BB. Only BB is out. So it's $`\frac{1}{3}`$.

*The older one is a girl. How likely are both girls?* Now GG and GB are left, so it's $`\frac{1}{2}`$.

One word makes the difference. In questions about chance, **what exactly do you know, and how did you find out?**

## Which tool?

| The question says | Tool | Lesson |
|---|---|---|
| not | 1 minus the chance | [ST19](/tracks/statistics/st19-or-and-not) |
| or | add, minus both | [ST19](/tracks/statistics/st19-or-and-not) |
| and, independent | multiply | [ST20](/tracks/statistics/st20-one-after-the-other) |
| at least one | 1 minus none | [ST21](/tracks/statistics/st21-at-least-once) |
| and, without putting back | multiply, with changed numbers | [ST22](/tracks/statistics/st22-without-putting-back) |
| given, if you know that | make the whole smaller | [ST23](/tracks/statistics/st23-if-you-already-know) |
| a sign, and you want the cause | Bayes | [ST24](/tracks/statistics/st24-turn-it-around) |
| in order | $`\frac{n!}{(n - k)!}`$ | [ST25](/tracks/statistics/st25-how-many-orders) |
| without an order | $`\binom{n}{k}`$ | [ST26](/tracks/statistics/st26-when-order-doesnt-matter) |
| on average | value times chance, all added | [ST28](/tracks/statistics/st28-what-to-expect) |
| how far off | the root of the variance | [ST29](/tracks/statistics/st29-how-far-off) |

> [!PITFALL]
> If you're stuck, don't look for a formula. Imagine 1000 tries, and count. It's slower, and it's nearly always right.

> [!TIP]
> [`birthday(23)`](/math#birthday%2823%29) works it out, and [`birthday(1200, 1000000)`](/math#birthday%281200%2C%201000000%29) does the same for the million names.

## Practice

1. You roll two dice. How likely is the first number larger than the second?
2. Two people were born in the same week. How likely on the same day of the week?
3. A show has 4 doors, and a car behind one. You choose a door. How likely is it the right one?
4. The host opens 2 doors with goats, and leaves yours and one other closed. How likely do you win if you switch?

A bag holds 3 red and 2 blue marbles.

5. You take two without putting back. How likely is one of each color?
6. You take one, put it back, and do that three times. How likely is red at least once? Type a decimal.
7. You take two without putting back. How likely is the second one blue?

And two more.

8. 12 people take a coat without looking, and each coat belongs to one of them. How many get their own on average?
9. A family has three children, and at least one is a girl. How likely are at least two girls?

:::solution Answers
1. $`\frac{5}{12}`$
2. $`\frac{1}{7}`$
3. $`\frac{1}{4}`$
4. $`\frac{3}{4}`$
5. $`\frac{3}{5}`$
6. 0.936
7. $`\frac{2}{5}`$
8. 1
9. $`\frac{4}{7}`$
:::

## Self-check

> [!CHECK]
> - Why are 23 people enough?
> - What does the host tell you by opening a door?
> - Which words in a question tell you to add, and which to multiply?

## Checkpoint

You know what one try, two tries and a hundred tries do on average. The next unit looks at the whole picture: how likely is **each** result? Until then, take the quiz and the [Chance](/decks/chance) deck.

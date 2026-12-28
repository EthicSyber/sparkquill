---
title: "ST95: Connected isn't caused"
group: "Unit 6: Connections"
summary: The last lesson, and the most important one.
---
## What you'll learn

- four reasons why two things go together
- how a third thing can turn a result upside down
- how to find out what causes what

## Ice cream and sharks

On days when a lot of ice cream is sold, more people are bitten by sharks. The correlation is real. Should you ban ice cream?

Of course not. It's summer. On hot days, people eat ice cream, **and** they swim in the sea. The heat is behind both. This is called a **confounder**: a third thing that moves the two others.

> **If x and y go together, there are four possible reasons: x causes y, y causes x, something else causes both, or it's luck.**

| What people see | What's behind it |
|---|---|
| Where there are more firefighters, there's more damage | large fires need more of both |
| Children with bigger feet read better | they're older |
| People in the hospital are sicker than others | they went there because they're sick |
| In the US, people ate more and more cheese, and more and more students got a doctor's degree | both just grew |

## Upside down

In 1986, doctors compared two treatments for kidney stones.

| | Treatment A | Treatment B |
|---|---|---|
| All patients | 273 of 350: 78% | 289 of 350: **83%** |

So B is better. Now look at small and large stones on their own:

| | Treatment A | Treatment B |
|---|---|---|
| Small stones | 81 of 87: **93%** | 234 of 270: 87% |
| Large stones | 192 of 263: **73%** | 55 of 80: 69% |

A is better for the small stones **and** for the large ones, and still worse in total! How can that be?

The doctors gave A mostly to the hard cases: 263 of its 350 patients had large stones. B mostly got the easy ones. So the total doesn't compare the treatments. It compares hard cases with easy ones. This is **Simpson's paradox**: a connection can turn around when you look at the groups.

With dots, it looks like this. All together, the line falls. In each group, it climbs.

```graph
alt: Two groups of five dots. In each one the dots climb, but the second group lies further right and lower, so the line through all ten dots falls.
title: Each group climbs, all together fall
x: -0.4..11
y: -0.6..11
scatter (1, 7) (2, 7.5) (3, 8.5) (4, 9) (5, 10)
scatter (6, 1) (7, 2) (8, 2.5) (9, 3) (10, 4)
dashed line (1, 6.9) (5, 9.9)
dashed line (6, 1.1) (10, 3.9)
fit (1, 7) (2, 7.5) (3, 8.5) (4, 9) (5, 10) (6, 1) (7, 2) (8, 2.5) (9, 3) (10, 4)
```

## How do you find out?

**The best way: an experiment.** Let **chance** decide who gets what ([ST72](/tracks/statistics/st72-comparing-two-groups)). Then every confounder is spread evenly over both groups, even the ones that nobody has thought of. If there's still a difference, it's caused.

**If you can't do that**, because nobody may be forced to smoke, for example, you need patience. In the 1950s, it was clear that smokers get lung cancer more often. But that alone was no proof. Doctors then collected:

- Is the connection **strong**? Heavy smokers got it more than 10 times as often.
- Does the cause come **first**?
- Does **more** smoke mean more cancer? And does it go down for those who stop?
- Is it the same in other countries, for men and women?
- Is there a **way** how it could work?
- Does it stay if you compare only people of the same age, the same job, the same city?

Not one of these is a proof. All of them together are.

## What you can do now

That was the whole track. You started with a list of numbers in [ST0](/tracks/statistics/st00-questions-with-many-answers). Now you can

1. **describe** data, with a middle, a spread and an honest picture
2. **reckon** with chance, and turn a question around
3. **recognize** the shape of luck: hits, waits and bells
4. **estimate** something about everybody from a few, and say how sure you are
5. **test** if luck alone could have done it
6. **connect** two things, predict, and stop where the data stop

And the most important tool costs nothing. It's to ask, at every number: *Compared with what? Who was asked? How sure is that? And what else could it be?*

> [!PITFALL]
> "Correlation isn't causation" is no reason to throw every connection away. A connection is a clue. It tells you where to dig.

> [!TIP]
> Before you believe a connection, look for a third thing for one minute. With a bit of practice, you'll nearly always find one.

## Practice

In a school, the taller children know more words.

1. Is there a connection?
2. What's behind it: the height, or something else?

Two doctors operate. Doctor A: 90 of 100 easy operations go well, and 270 of 900 hard ones. Doctor B: 720 of 900 easy ones go well, and 20 of 100 hard ones.

3. What's A's share for easy operations?
4. What's A's share for hard operations?
5. Which doctor is better at easy operations, A or B?
6. Which doctor is better at hard operations, A or B?
7. Which doctor has the higher share in total, A or B?

Think it through.

8. People who own a boat live longer. Will you live longer if you buy one?
9. In an experiment, who should decide which person gets which treatment?

:::solution Answers
1. Yes
2. Something else
3. 0.9
4. 0.3
5. A
6. A
7. B
8. No
9. Chance
:::

## Self-check

> [!CHECK]
> - What are the four reasons why two things go together?
> - How can a treatment be better in every group and still worse in total?
> - Why does an experiment show what causes what?

## Checkpoint

You've finished statistics and probability! Take the last quiz, and practice with the [Connections](/decks/connections) deck. And the next time somebody shows you a number, you'll know what to ask.

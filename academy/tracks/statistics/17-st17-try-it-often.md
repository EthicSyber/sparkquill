---
title: "ST17: Try it often"
group: "Unit 2: Chance"
summary: One try tells you nothing. A thousand tell you a lot.
---
## What you'll learn

- what happens when you try something again and again
- why luck has no memory
- how to find a chance that you can't count

## Roll 600 times

The chance of a six is $`\frac{1}{6}`$. So do you get exactly one six in six rolls? Usually not. You may get none, or three.

But keep rolling. After each roll, work out which share of all your rolls so far was a six. Here a computer does it 600 times. Each number $`k`$ is a new game with new luck.

```graph
alt: A line shows the share of sixes in 600 rolls. At the start it jumps up and down wildly. Later it gets calmer and stays close to a dashed line at one sixth. A slider gives new luck.
title: The share of sixes, roll after roll
x: 0..600
y: 0..0.5
xstep: 100
ystep: 0.1
slider k = 1 (1..20 step 1)
tries 1/6 for 600 from k "share of sixes"
dashed line (0, 1/6) (600, 1/6)
```

At the start, the line jumps. Every single roll counts a lot. Then it gets calmer, and it settles close to $`\frac{1}{6} \approx 0.167`$, whatever luck you choose.

> **The law of large numbers:** the more often you try, the closer the share of hits gets to the probability.

This is what a probability means in real life. It says nothing about the next roll, and a lot about the next ten thousand.

## The share, not the number

Be careful what gets closer. Say you toss a coin and count the heads:

| Tosses | Heads | Share of heads | Heads more than half |
|---|---|---|---|
| 10 | 6 | 60% | 1 |
| 100 | 54 | 54% | 4 |
| 10000 | 5050 | 50.5% | 50 |

The **share** gets closer to 50%. The **number** of extra heads doesn't get smaller, and it can even grow. It just matters less and less, because it's divided by more and more tosses.

## Luck has no memory

You've tossed five heads in a row. Now tails is "due", isn't it?

No. The coin doesn't know what happened before. The chance of tails is still $`\frac{1}{2}`$. The five heads don't get paid back. They get watered down: among 10000 tosses, five extra heads don't matter.

> [!PITFALL]
> "I've lost ten times, so I'm about to win" has cost people a lot of money. It's called the **gambler's fallacy**. For dice, coins and lottery balls, the past changes nothing.

The opposite can be true for things that aren't fair. If a coin shows heads 95 times in 100 tosses, don't bet on tails because it's due. Look at the coin.

## When you can't count

A thumbtack lands on its back or on its side. You can't count equally likely results here. But you can throw it 500 times. If it lands on its back 310 times, the chance is about

```math
\frac{310}{500} = 0.62
```

Insurance companies, weather services and doctors work like that all day. How far off such a number can be is a question for a later unit.

> [!TIP]
> [`tries(1/6, 10000)`](/math#tries%281%2F6%2C%2010000%29) rolls 10000 times and shows how the share settles. Add a number at the end for other luck: [`tries(1/6, 10000, 7)`](/math#tries%281%2F6%2C%2010000%2C%207%29).

## Practice

1. A fair coin showed heads four times in a row. How likely is heads next?
2. You roll a fair die 1200 times. About how many sixes do you expect?
3. A roulette wheel with only red and black fields, half of each, showed red ten times. How likely is black next?

A bottle cap was thrown 400 times. It landed on its open side 140 times.

4. What's your best guess for the chance of the open side? Type a decimal.
5. About how often will it land like that in 2000 throws?

Think it through.

6. What gets closer to its goal in the long run, the share of heads or the number of heads?
7. A family has three girls. Can that be plain luck?
8. After 1000 tosses, there were 20 heads too many. Does the coin make up for that later?
9. You toss a coin 1000 times and get 512 heads. How many more than half is that?

:::solution Answers
1. $`\frac{1}{2}`$
2. 200
3. $`\frac{1}{2}`$. Luck has no memory.
4. 0.35
5. 700
6. The share
7. Yes. That happens to one in eight families with three children.
8. No
9. 12
:::

## Self-check

> [!CHECK]
> - What does the law of large numbers say?
> - Why isn't tails due after five heads?
> - How do you find a probability if the results aren't equally likely?

## Checkpoint

To count results, you need a list of all of them. With two dice, that's harder than it looks: [ST18](/tracks/statistics/st18-every-possible-result).

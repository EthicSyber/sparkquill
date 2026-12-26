---
title: "AL10: From words to an equation"
group: "Unit 1: Solving equations"
summary: Turn a question in plain words into an equation, solve it, and check that the answer makes sense.
---
## What you'll learn

- a way to start when you don't know how to start
- how phrases turn into expressions
- the kinds of questions you'll meet most, and how each one is set up

## Five steps

1. **Read it twice.** What's asked? Write it down in words, with its unit.
2. **Name it.** "Let $`x`$ be ..." is a full sentence, such as "Let $`x`$ be the number of adult tickets". Write the other unknown things with the same letter.
3. **Find what's equal.** Look for two ways to say the same amount. That's your equation.
4. **Solve it.** You can do this part.
5. **Answer the question**, in a sentence, and test it against **the words**, not the equation. If the equation was wrong, only the words can tell.

> [!TIP]
> Stuck on step 3? Guess an answer and test it. If you guess 10 adult tickets, what would you calculate to see whether it's right? Write that calculation down with $`x`$ in place of the 10, and you have the equation.

## Words and symbols

| Words | Expression |
|---|---|
| 5 more than a number | $`x + 5`$ |
| 5 less than a number | $`x - 5`$ |
| twice a number, less 3 | $`2x - 3`$ |
| twice the sum of a number and 3 | $`2(x + 3)`$ |
| a third of a number | $`\frac{x}{3}`$ |
| 20% of a number | $`0.2x`$ |
| a price after 20% off | $`0.8x`$ |
| the number after $`n`$ | $`n + 1`$ |

> [!PITFALL]
> "5 less than a number" is $`x - 5`$, not $`5 - x`$. The order of the words isn't the order of the symbols. Try it with a real number: 5 less than 12 is 7.

## Two kinds of tickets

*A theater sold 90 tickets for $1,020. Adults pay $14 and children $8. How many adult tickets were sold?*

Let $`x`$ be the number of adult tickets. There were 90 in all, so $`90 - x`$ were for children. The money from both kinds adds up to 1020:

```math
\begin{aligned}
14x + 8(90 - x) &= 1020 && \text{multiply out} \\
14x + 720 - 8x &= 1020 && \text{collect like terms} \\
6x + 720 &= 1020 && \text{subtract 720 from both sides} \\
6x &= 300 && \text{divide both sides by 6} \\
x &= 50
\end{aligned}
```

50 adult tickets were sold. Test it with the words: 50 adults pay $700, 40 children pay $320, and together that's $1,020.

The step to remember is $`90 - x`$. When you know the total, one part is the total minus the other part.

## One after the other

*Three whole numbers in a row add up to 72. Which are they?*

Let $`n`$ be the smallest. The next ones are $`n + 1`$ and $`n + 2`$:

```math
\begin{aligned}
n + (n + 1) + (n + 2) &= 72 && \text{collect like terms} \\
3n + 3 &= 72 && \text{subtract 3 from both sides} \\
3n &= 69 && \text{divide both sides by 3} \\
n &= 23
\end{aligned}
```

The numbers are 23, 24 and 25. Notice that the question asked for three numbers, not for $`n`$.

## Percent

*A laptop costs $680 after 15% off. What did it cost before?*

Let $`p`$ be the old price. After 15% off, 85% is left:

```math
\begin{aligned}
0.85p &= 680 && \text{divide both sides by 0.85} \\
p &= 800
\end{aligned}
```

It cost $800. Test: 15% of 800 is 120, and 800 less 120 is 680.

> [!PITFALL]
> Adding 15% to 680 gives 782, which is wrong. The 15% was taken from the **old** price, and that's the number you don't know.

## Two on the way

*A backup job copies 60 GB an hour. Two hours later a second one starts, which copies 90 GB an hour. When has the second one copied as much as the first?*

Let $`t`$ be the hours since the **second** job started. The first one has then been running for $`t + 2`$ hours. Amount is speed times time:

```math
\begin{aligned}
60(t + 2) &= 90t && \text{multiply out} \\
60t + 120 &= 90t && \text{subtract } 60t \text{ from both sides} \\
120 &= 30t && \text{divide both sides by 30} \\
4 &= t
\end{aligned}
```

```graph
title: Two backup jobs
alt: Two rising lines. The first job starts at 120 GB and rises by 60 an hour. The second starts at 0 and rises by 90 an hour. They meet after 4 hours at 360 GB.
x: 0..6
y: 0..500
xstep: 1
ystep: 100
y = 60(x + 2) "first job"
y = 90x "second job"
point (4, 360) "4 hours, 360 GB"
```

After 4 hours. Test: the first job has copied for 6 hours, $`60 \cdot 6 = 360`$ GB, and the second $`90 \cdot 4 = 360`$ GB.

## Does it make sense?

Before you write the answer down, look at it. Can you sell half a ticket? Can a price be negative? Is a bike going 400 miles an hour? The equation doesn't know what it's about, so it can't warn you.

## Practice

Write "Let ... be ..." for each one, then the equation.

1. Twice a number, less 7, is 25. Which number is it?
2. A plumber charges $45 for coming and $60 an hour. The bill is $225. How many hours did the work take?
3. A rectangle is 4 cm longer than it's wide. Going all the way around it is 48 cm. How wide is it?
4. Two whole numbers in a row add up to 137. What's the smaller one?
5. A phone costs $459 after 10% off. What did it cost before?
6. A jar holds 40 coins, only dimes (10 cents) and quarters (25 cents). They're worth 640 cents. How many quarters are there?
7. Maya is 3 times as old as Leo. In 6 years, Maya will be twice as old as Leo. How old is Leo now?
8. A train leaves at 50 miles an hour. An hour later, another one follows on the next track at 75 miles an hour. How many hours does the second one need to catch up?

:::solution Answers
1. $`2x - 7 = 25`$, so $`x = 16`$.
2. $`45 + 60h = 225`$, so $`h = 3`$. It took 3 hours.
3. $`2w + 2(w + 4) = 48`$, so $`4w + 8 = 48`$ and $`w = 10`$. It's 10 cm wide and 14 cm long.
4. $`n + (n + 1) = 137`$, so $`n = 68`$.
5. $`0.9p = 459`$, so $`p = 510`$. It cost $510.
6. $`25q + 10(40 - q) = 640`$, so $`15q = 240`$ and $`q = 16`$. There are 16 quarters and 24 dimes.
7. $`3a + 6 = 2(a + 6)`$, where $`a`$ is Leo's age, so $`a = 6`$. Leo is 6 and Maya is 18. In 6 years they're 12 and 24.
8. $`50(t + 1) = 75t`$, so $`50 = 25t`$ and $`t = 2`$. It needs 2 hours, and both have gone 150 miles.
:::

## The whole unit on one page

| You see | You do | Lesson |
|---|---|---|
| parentheses | multiply out, every term | AL2, AL5 |
| fractions or decimals | multiply both sides to clear them | AL7 |
| like terms on one side | collect them | AL2, AL5 |
| letters on both sides | subtract the smaller one from both sides | AL6 |
| a number added to the letter | subtract it from both sides | AL3, AL4 |
| a number times the letter | divide both sides by it | AL3, AL4 |
| no letter left | false: no solution. True: every number | AL8 |
| several letters | treat the others as numbers | AL9 |
| an answer | test it in the first equation, or in the words | AL1, AL10 |

## Self-check

> [!CHECK]
> - What belongs in a "Let $`x`$ be ..." sentence?
> - You know there are 90 tickets and $`x`$ are for adults. How many are for children?
> - Why do you test the answer against the words and not against your equation?

## Checkpoint

That's unit 1. You can solve any linear equation, explain every line, and build one from a question. Play the [Solving equations](/decks/solving-equations) deck, where you type the answers, and then [Endless equations](/decks/generate:equations) until it's easy. Next: [AL11](/tracks/algebra/al11-points-on-a-plane), where unit 2 puts equations with two letters on a graph.

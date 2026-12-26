---
title: "AL20: Two unknowns in words"
group: "Unit 2: Lines and systems"
summary: Questions with two unknown numbers, each solved with two equations, from prices and mixtures to speeds with and against the current.
---
## What you'll learn

- how to set up two equations from a text
- three kinds of questions you'll meet again and again
- when two unknowns are easier than one

## Two unknowns, two equations

In [AL10](/tracks/algebra/al10-from-words-to-equations) you had to squeeze everything into one letter. Now you may give **each** unknown its own. In return, you need two facts, because one equation can't decide two numbers.

The steps are the same:

1. Name both: "Let $`x`$ be ... and $`y`$ be ...", with units.
2. Find two facts, and write one equation for each.
3. Solve the system, whichever way is shorter.
4. Answer in a sentence, and test it against the words.

## Two prices

*3 coffees and 2 bagels cost $19. 1 coffee and 4 bagels cost $18. What does each one cost?*

Let $`c`$ be the price of a coffee and $`b`$ the price of a bagel, in dollars. Each order is an equation:

```math
\begin{cases} 3c + 2b = 19 \\ c + 4b = 18 \end{cases}
```

Multiply the first one by -2 and add: $`-6c - 4b + c + 4b = -38 + 18`$, so $`-5c = -20`$ and $`c = 4`$. Then $`4 + 4b = 18`$ gives $`b = 3.5`$.

A coffee is $4 and a bagel $3.50. In the words: 3 coffees and 2 bagels are $`12 + 7 = 19`$ dollars, and the other order is $`4 + 14 = 18`$ dollars.

## Mixtures

*How much of a 10% salt solution and how much of a 40% one make 60 liters with 20% salt?*

Let $`x`$ be the liters of the 10% solution and $`y`$ the liters of the 40% one. One fact is about **all the liquid**, and the other about **only the salt**:

| | 10% | 40% | Mixed |
|---|---|---|---|
| liters | $`x`$ | $`y`$ | 60 |
| salt | $`0.1x`$ | $`0.4y`$ | $`0.2 \cdot 60 = 12`$ |

```math
\begin{cases} x + y = 60 \\ 0.1x + 0.4y = 12 \end{cases}
```

From the first one, $`x = 60 - y`$. Put that into the second:

```math
\begin{aligned}
0.1(60 - y) + 0.4y &= 12 && \text{multiply out} \\
6 - 0.1y + 0.4y &= 12 && \text{collect like terms} \\
6 + 0.3y &= 12 && \text{subtract 6 from both sides} \\
0.3y &= 6 && \text{divide both sides by 0.3} \\
y &= 20
\end{aligned}
```

You need 40 liters of the 10% solution and 20 liters of the 40% one, the pair $`(40, 20)`$.

> [!TIP]
> Make the table whenever there's an amount and a share, a price or a rate. Each **row** becomes an equation. This works for tickets, coins, savings accounts and shares of traffic as well.

Does it make sense? 20% is closer to 10% than to 40%, so there should be more of the weak solution. There is.

## With and against the current

*A boat goes 36 miles down a river in 2 hours. The way back takes 3 hours. How fast is the boat in still water, and how fast is the river?*

Let $`b`$ be the speed of the boat and $`r`$ that of the river, in miles an hour. Down the river, they add up. On the way back, the river takes its part away:

```math
\begin{cases} 2(b + r) = 36 \\ 3(b - r) = 36 \end{cases}
```

Divide first: $`b + r = 18`$ and $`b - r = 12`$. Add them: $`2b = 30`$, so $`b = 15`$, and then $`r = 3`$.

The boat goes 15 miles an hour, and the river 3. Test: $`2 \cdot (15 + 3) = 36`$ and $`3 \cdot (15 - 3) = 36`$. A plane with a headwind works the same way.

## One letter or two?

You solved the ticket question in AL10 with $`x`$ and $`90 - x`$. With two letters it's $`x + y = 90`$ and $`14x + 8y = 1020`$. If you solve the first for $`y`$ and substitute, you get exactly the old equation. Two letters mean less thinking before you start and a few more lines after. Take whichever you find easier to get right.

> [!PITFALL]
> Two equations that say the same thing are only one fact. "The two of them have $50" and "if you double everything, it's $100" can't tell you who has how much. You'll notice it, because everything cancels.

## Practice

Name both unknowns, write both equations, then solve.

1. Two numbers add up to 41, and their difference is 13. Which are they?
2. 2 pens and 5 notebooks cost $24. 4 pens and 3 notebooks cost $20. What does each one cost?
3. A box holds 34 screws, long and short. There are 6 more short ones than long ones. How many of each?
4. A lab mixes a 20% acid with a 50% acid and gets 30 liters of 30% acid. How much of each did it take?
5. A plane flies 1,200 miles with the wind in 2 hours, and back against it in 3 hours. How fast is the plane without wind, and how fast is the wind?
6. You put $5,000 into two accounts. One pays 3% a year, the other 5%, and after a year you get $190. How much is in each?
7. A rectangle is 3 times as long as it's wide, and going around it is 56 cm. How long and how wide is it?
8. A server handles small requests in 2 ms and large ones in 7 ms. It handled 500 requests in 1,750 ms, one after the other. How many were large?

:::solution Answers
1. $`x + y = 41`$ and $`x - y = 13`$, so the numbers are $`(27, 14)`$.
2. $`2p + 5n = 24`$ and $`4p + 3n = 20`$, so $`p = 2`$ and $`n = 4`$. A pen is $2, a notebook $4.
3. $`l + s = 34`$ and $`s = l + 6`$, so $`l = 14`$ and $`s = 20`$. That's 14 long and 20 short ones.
4. $`x + y = 30`$ and $`0.2x + 0.5y = 9`$, so it's $`(20, 10)`$: 20 liters of the 20% acid and 10 of the other.
5. $`2(p + w) = 1200`$ and $`3(p - w) = 1200`$, so $`p = 500`$ and $`w = 100`$, in miles an hour.
6. $`x + y = 5000`$ and $`0.03x + 0.05y = 190`$, so it's $`(3000, 2000)`$: $3,000 at 3% and $2,000 at 5%.
7. $`l = 3w`$ and $`2l + 2w = 56`$, so $`l = 21`$ and $`w = 7`$. It's 21 cm long and 7 cm wide.
8. $`s + g = 500`$ and $`2s + 7g = 1750`$, so $`s = 350`$ and $`g = 150`$. There were 150 large ones.
:::

## The whole unit on one page

| You have | You want | You do | Lesson |
|---|---|---|---|
| an equation | its picture | a table, or start and slope | AL11, AL13 |
| two points | the slope | rise over run | AL12 |
| a point and a slope, or two points | the equation | put a point in and find $`b`$ | AL14 |
| $`Ax + By = C`$ | where it meets the axes | set the other letter to 0 | AL15 |
| a slope | a parallel line | keep it | AL16 |
| a slope | a perpendicular line | turn it over and change the sign | AL16 |
| two equations | how many solutions | compare slopes and intercepts | AL17 |
| two equations | the pair | substitute, or add so that a letter cancels | AL18, AL19 |

## Self-check

> [!CHECK]
> - How many facts do you need for two unknowns?
> - What are the two rows of the table in a mixture question?
> - Why do you add the speeds in one direction and subtract them in the other?

## Checkpoint

That's unit 2. You can describe a line in every form, and find the one pair that fits two conditions. Play the [Lines and systems](/decks/lines-and-systems) deck, where you type the answers. Next: [AL21](/tracks/algebra/al21-inequalities), which asks when something is **more** or **less** instead of equal.

---
title: "AL37: Growth and decay"
group: "Unit 4: Powers and roots"
summary: When something grows by the same percentage again and again, time is the exponent. That's interest, viruses, radioactivity and brute force.
---
## What you'll learn

- how a percentage turns into a factor
- how to write growth as $`y = a \cdot b^x`$
- how to find the exponent in simple cases

## The same factor, again and again

You put 500 into an account with 4% interest a year. After one year you have 100% of it **and** 4% more, so 104%:

```math
500 \cdot 1.04 = 520
```

The year after, you get 4% of 520, not of 500. So multiply by 1.04 again, and again every year. After 10 years that's ten factors:

```math
500 \cdot 1.04^{10} \approx 740.12
```

Adding 20 each year would give only 700. The difference is the interest on the interest.

In general, a start $`a`$ and a factor $`b`$ for each step give

```math
y = a \cdot b^x
```

This is **exponential** growth: the unknown time stands in the exponent.

## From a percentage to a factor

| Change in each step | What's left or there | Factor |
|---|---|---|
| grows by 4% | 104% | 1.04 |
| grows by 30% | 130% | 1.3 |
| doubles | 200% | 2 |
| shrinks by 15% | 85% | 0.85 |
| halves | 50% | 0.5 |

A factor above 1 is growth, one between 0 and 1 is **decay**.

> [!PITFALL]
> "Shrinks by 15%" isn't the factor 0.15. That would mean only 15% are left. Ask what's **still there**: 85%.

```graph
alt: The curve y = a times b to the power of x, with sliders for a and b. For b above 1 it climbs faster and faster. For b below 1 it falls and gets closer and closer to the x-axis.
title: y = a * b^x
x: -1..8
y: -1..12
xstep: 1
ystep: 2
slider a = 1 (0.5..4 step 0.5)
slider b = 1.4 (0.4..2 step 0.1)
y = a*b^x
point (0, a) "start"
show "After 1 step" = a*b
show "After 5 steps" = a*b^5
```

Two things to see: the curve always starts at $`a`$, because $`b^0 = 1`$. And decay never reaches zero. Half of something is always something.

## Lines add, powers multiply

In [AL13](/tracks/algebra/al13-slope-and-start) the change was the same **amount** in each step: a line. Here it's the same **factor**. To tell them apart in a table, look at the differences and at the quotients:

| Step | 0 | 1 | 2 | 3 | |
|---|---|---|---|---|---|
| A | 3 | 6 | 9 | 12 | plus 3 each time: $`y = 3 + 3x`$ |
| B | 3 | 6 | 12 | 24 | times 2 each time: $`y = 3 \cdot 2^x`$ |

They start alike. After 20 steps, A is at 63, and B is above 3 million.

## Find the exponent

A worm infects 5 computers, and the number doubles every hour. When are 640 infected?

```math
\begin{aligned}
5 \cdot 2^x &= 640 && \text{divide both sides by 5} \\
2^x &= 128 && \text{write 128 as a power of 2} \\
2^x &= 2^7 && \text{same base, so the exponents are equal} \\
x &= 7
\end{aligned}
```

After 7 hours. The last step works whenever both sides are powers of the **same base**, because a different exponent gives a different number. Sometimes you have to make the bases equal first:

```math
\begin{aligned}
4^x &= 8 && \text{both are powers of 2} \\
2^{2x} &= 2^3 && \text{same base, so the exponents are equal} \\
2x &= 3 && \text{divide both sides by 2} \\
x &= \frac{3}{2}
\end{aligned}
```

If there's no common base, try whole numbers. When has money doubled at 4% a year? $`1.04^{17} \approx 1.948`$ and $`1.04^{18} \approx 2.026`$, so in the 18th year. The exact way needs **logarithms**. They're made to undo exactly this, and they come in algebra 2.

> [!NOTE]
> Attack and defense both live on this curve. One more letter multiplies the work for guessing a password by 26, while computers get faster only by a certain factor every few years. A few more letters buy decades.

## Practice

1. What's the factor when something grows by 7% in each step?
2. What's the factor when something shrinks by 20% in each step?
3. A town has 8000 people and grows by 5% a year. How many are there after 2 years? Work out $`8000 \cdot 1.05^2`$.
4. A phone costs 800 and loses 25% of its value each year. What is it worth after 3 years?
5. Half of a drug is gone every 6 hours. You take 200 mg. How much is left after 24 hours?
6. $`2^x = 64`$
7. $`3 \cdot 5^x = 75`$
8. $`9^x = 27`$
9. $`2^{x + 1} = \frac{1}{8}`$
10. A file is copied, and every hour each copy makes 2 more, so the number triples. After how many hours does one file turn into 243?

:::solution Answers
1. $`1.07`$
2. $`0.8`$, because 80% are still there.
3. $`8820`$
4. $`337.5`$, from $`800 \cdot 0.75^3 = 337.5`$.
5. $`12.5`$ mg. 24 hours are 4 steps: $`200 \cdot 0.5^4 = 12.5`$.
6. $`x = 6`$
7. $`x = 2`$, from $`5^x = 25`$.
8. $`x = \frac{3}{2}`$, from $`3^{2x} = 3^3`$.
9. $`x = -4`$, from $`x + 1 = -3`$.
10. $`x = 5`$ hours, from $`3^x = 243`$.
:::

## The whole unit on one page

| You have | Do this | Lesson |
|---|---|---|
| the same base, multiplied | add the exponents | AL30 |
| the same base, divided | subtract the exponents | AL30 |
| a power of a power | multiply the exponents | AL31 |
| a power of a product | give the exponent to every factor | AL31 |
| exponent 0 | it's 1 | AL32 |
| a negative exponent | move the factor across the fraction line | AL32 |
| a very long number | one figure in front of the point, times a power of ten | AL33 |
| $`x^2 = a`$ | take the root, plus and minus | AL34 |
| a root of a large number | pull out the largest square | AL35 |
| an exponent that's a fraction | root below, power above | AL36 |
| the same percentage in each step | a factor, and time as the exponent | AL37 |

## Self-check

> [!CHECK]
> - What's the factor for "shrinks by 3%"?
> - How do you see in a table whether something grows by an amount or by a factor?
> - What do you need before you may say that the exponents are equal?

## Checkpoint

That's unit 4. Play the [Powers and roots](/decks/powers-and-roots) deck, where you type the answers. Next: [AL38](/tracks/algebra/al38-what-a-polynomial-is), which starts **polynomials**: sums of powers, and soon the answer to what $`(x + 3)^2`$ really is.

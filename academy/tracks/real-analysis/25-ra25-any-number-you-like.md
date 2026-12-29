---
title: "RA25: Any number you like"
group: "Unit 2: Infinite sums"
summary: Change the order of a conditional series, and it adds up to whatever you want.
---
## What you'll learn

- how the same terms can have another sum
- Riemann's recipe for any number
- why absolute series are safe from this

## The sum that changed

Let $`s = 1 - \frac{1}{2} + \frac{1}{3} - \frac{1}{4} + \dots = \ln(2)`$. Now take one positive term, then **two** negative ones, and so on:

```math
1 - \frac{1}{2} - \frac{1}{4} + \frac{1}{3} - \frac{1}{6} - \frac{1}{8} + \frac{1}{5} - \dots
```

Each term of the old series is there exactly once. But put the first two of each block together: $`1 - \frac{1}{2} = \frac{1}{2}`$, $`\frac{1}{3} - \frac{1}{6} = \frac{1}{6}`$, $`\frac{1}{5} - \frac{1}{10} = \frac{1}{10}`$. You get

```math
\frac{1}{2} - \frac{1}{4} + \frac{1}{6} - \frac{1}{8} + \dots = \frac{1}{2}\left(1 - \frac{1}{2} + \frac{1}{3} - \frac{1}{4} + \dots\right) = \frac{s}{2}
```

Half the sum, with the same terms! For finitely many numbers, order never matters. For endlessly many, it can.

## Riemann's recipe

It gets worse, or better.

> [!NOTE]
> **Riemann.** If $`\sum a_n`$ converges conditionally, then for every number $`g`$ there's an order of the terms with the sum $`g`$.

> **Why?** Both piles from [RA24](/tracks/real-analysis/ra24-without-the-signs) pass every number, and the terms go to 0. Now follow this recipe: as long as you aren't above $`g`$, take the next term of the positive pile. As soon as you're above $`g`$, take terms of the negative pile, until you're at $`g`$ or below. Then go on with the positive ones, and so on.
>
> You can always cross $`g`$ again, because what's left of each pile still passes every number. So every term gets its turn. After each crossing, you're away from $`g`$ by at most the term that crossed it. Those terms go to 0, so the sums go to $`g`$. ∎

```graph
alt: The partial sums of a new order that goes to 1.2, for the first 16 terms, joined by lines. They cross the dashed line at 1.2 again and again, and stay closer and closer to it.
title: Riemann's recipe with the goal 1.2
x: 0..16.6
y: 0.6..1.5
xstep: 2
ystep: 0.1
dashed line (0, 1.2) (1, 1.2)
segment (1, 1.0000) (2, 1.3333)
segment (2, 1.3333) (3, 0.8333)
segment (3, 0.8333) (4, 1.0333)
segment (4, 1.0333) (5, 1.1762)
segment (5, 1.1762) (6, 1.2873)
segment (6, 1.2873) (7, 1.0373)
segment (7, 1.0373) (8, 1.1282)
segment (8, 1.1282) (9, 1.2051)
segment (9, 1.2051) (10, 1.0385)
segment (10, 1.0385) (11, 1.1051)
segment (11, 1.1051) (12, 1.1640)
segment (12, 1.1640) (13, 1.2166)
segment (13, 1.2166) (14, 1.0916)
segment (14, 1.0916) (15, 1.1392)
segment (15, 1.1392) (16, 1.1827)
point (1, 1.0000)
point (2, 1.3333)
point (3, 0.8333)
point (4, 1.0333)
point (5, 1.1762)
point (6, 1.2873)
point (7, 1.0373)
point (8, 1.1282)
point (9, 1.2051)
point (10, 1.0385)
point (11, 1.1051)
point (12, 1.1640)
point (13, 1.2166)
point (14, 1.0916)
point (15, 1.1392)
point (16, 1.1827)
```

You can also reach $`\infty`$: take positive terms until you pass 1, then one negative term, then positive ones until you pass 2, and so on.

## The safe ones

> [!NOTE]
> If $`\sum a_n`$ converges absolutely, every order gives the same sum.

> **Why?** Let $`\varepsilon > 0`$. Choose $`N`$ so that the sizes of all terms after $`a_N`$ add up to less than $`\varepsilon`$. In the new order, wait until $`a_1, \dots, a_N`$ have all appeared. From then on, the old and the new partial sum both contain these $`N`$ terms. They differ only in later terms, and those add up to less than $`\varepsilon`$ in size. So the difference of the two goes to 0. ∎

So absolute convergence is what makes a series behave like a normal sum. That's why the word is everywhere in analysis.

> [!PITFALL]
> This isn't a proof that $`\ln(2) = \frac{\ln(2)}{2}`$. The two series are different series: they have different partial sums. A series is its terms **in their order**.

> [!TIP]
> `greedy(2, 20)` ([try it](/math#greedy%282%2C%2020%29)) follows Riemann's recipe to your number. `reorder(1, 2)` ([try it](/math#reorder%281%2C%202%29)) tells you the sum for blocks of 1 positive and 2 negative terms.

## Practice

You follow the recipe with $`1, \frac{1}{3}, \frac{1}{5}, \dots`$ and $`-\frac{1}{2}, -\frac{1}{4}, \dots`$.

1. $`g = 1.2`$. What are the first three terms?
2. $`g = 0`$. What are the first four terms?

Can you change its sum by changing the order?

3. $`\sum \frac{(-1)^n}{n^2}`$
4. $`\sum \frac{(-1)^n}{\sqrt{n}}`$
5. $`\sum \frac{1}{2^n}`$
6. $`1 - \frac{1}{2} + \frac{1}{3} - \dots + \frac{1}{99}`$, which has an end

And now:

7. With $`p`$ positive and $`q`$ negative terms per block, the sum is $`\ln(2) + \frac{1}{2}\ln\left(\frac{p}{q}\right)`$. What's the sum for $`p = 4`$ and $`q = 1`$?
8. And which blocks give the sum 0?
9. In the recipe, how far from $`g`$ can you be right after you cross it with $`\frac{1}{101}`$?

:::solution Answers
1. $`1, \frac{1}{3}, -\frac{1}{2}`$. The sum passes 1.2 at 1.333.
2. $`1, -\frac{1}{2}, -\frac{1}{4}, -\frac{1}{6}`$. The first term is taken at 0, because 0 isn't above 0. After that, the sum is still above 0.
3. No. It converges absolutely.
4. Yes. It converges conditionally.
5. No.
6. No. For finitely many terms, order never matters.
7. $`\ln(2) + \frac{1}{2}\ln(4) = 2\ln(2)`$.
8. $`p = 1`$ and $`q = 4`$. Then $`\frac{1}{2}\ln\left(\frac{1}{4}\right) = -\ln(2)`$.
9. At most $`\frac{1}{101}`$. You can't jump further than your step.
:::

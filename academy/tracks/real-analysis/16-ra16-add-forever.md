---
title: "RA16: Add forever"
group: "Unit 2: Infinite sums"
summary: A sum without an end is a limit, and nothing else.
---
## What you'll learn

- what $`\sum_{n=1}^{\infty} a_n`$ means, exactly
- why the first terms never decide anything
- what "terms far out" have to do with it

## You can't add forever

Nobody can add endlessly many numbers. So what does this mean?

```math
\frac{1}{2} + \frac{1}{4} + \frac{1}{8} + \frac{1}{16} + \dots = 1
```

It's about something you can do: stop after $`N`$ terms. That's the **partial sum** $`s_N`$:

```math
s_N = a_1 + a_2 + \dots + a_N
```

Here, $`s_1 = \frac{1}{2}`$, $`s_2 = \frac{3}{4}`$, $`s_3 = \frac{7}{8}`$. The partial sums are a sequence, and you know everything about sequences from unit 1.

> [!NOTE]
> The series $`\sum_{n=1}^{\infty} a_n`$ **converges** to $`s`$ if its partial sums $`s_N`$ have the limit $`s`$. If they have no limit, it **diverges**.

So a series isn't a new kind of thing. It's a sequence that's told by its steps.

```graph
alt: The partial sums of 1/2 + 1/4 + 1/8 and so on as points for N from 1 to 8. The jump from each one to the next is half as large as the one before, and they come close to a dashed line at the height 1.
title: Partial sums of the halves
x: 0..8.6
y: 0..1.15
xstep: 1
ystep: 0.25
dashed line (0, 1) (1, 1)
point (1, 0.5)
point (2, 0.75)
point (3, 0.875)
point (4, 0.9375)
point (5, 0.9688)
point (6, 0.9844)
point (7, 0.9922)
point (8, 0.9961)
```

## The geometric series, with proof

For $`q \ne 1`$, multiply $`s_N = 1 + q + q^2 + \dots + q^N`$ by $`1 - q`$. Everything in the middle cancels:

```math
s_N = \frac{1 - q^{N + 1}}{1 - q}
```

If $`-1 < q < 1`$, then $`q^{N + 1} \to 0`$ ([RA10](/tracks/real-analysis/ra10-caught-in-between)), so

```math
\sum_{n=0}^{\infty} q^n = \frac{1}{1 - q}
```

If $`q \ge 1`$ or $`q \le -1`$, the series diverges. You'll see a short reason in [RA18](/tracks/real-analysis/ra18-small-isnt-enough).

## What you get for free

The rules for limits ([RA9](/tracks/real-analysis/ra09-plus-times-and-over)) carry over at once:

- If $`\sum a_n = s`$ and $`\sum b_n = t`$, then $`\sum (a_n + b_n) = s + t`$.
- $`\sum c \cdot a_n = c \cdot s`$ for every number $`c`$.

> **The first terms don't matter.** Change, add or leave out finitely many terms. Then a series that converged still converges, and one that diverged still diverges.

> **Why?** From some place on, all partial sums change by the same number $`c`$. And $`s_N + c`$ has a limit exactly if $`s_N`$ has one. ∎

The **sum** changes, of course. Only the answer to "does it converge?" stays.

## Without knowing the sum

Most series have a sum that nobody can write down in a nicer way. But [RA15](/tracks/real-analysis/ra15-close-to-each-other) tells you how to find out whether there's a limit without knowing it: the terms of the sequence have to come close to each other. The distance between $`s_M`$ and $`s_N`$ with $`M > N`$ is a block of terms:

```math
s_M - s_N = a_{N + 1} + a_{N + 2} + \dots + a_M
```

> [!NOTE]
> **Cauchy's test.** $`\sum a_n`$ converges exactly if for each $`\varepsilon > 0`$ there's a place from which on **every** block of terms, however long, has a sum below $`\varepsilon`$ in size.

Nearly every proof in this unit ends with that sentence.

> [!PITFALL]
> $`1 - 1 + 1 - 1 + \dots`$ has the partial sums 1, 0, 1, 0 and so on. They stay bounded, and still there's no limit. It doesn't help to put brackets around pairs: $`(1 - 1) + (1 - 1) + \dots`$ is another series, with other partial sums.

> [!TIP]
> `partialsums(1/2^n, n, 1, 8)` ([try it](/math#partialsums%281%2F2%5En%2C%20n%2C%201%2C%208%29)) lists partial sums, and `sum(1/2^n, n, 1, inf)` ([try it](/math#sum%281%2F2%5En%2C%20n%2C%201%2C%20inf%29)) finds the limit if it can.

## Practice

1. $`a_n = \frac{1}{3^n}`$. What's $`s_2`$?
2. What's $`\sum_{n=0}^{\infty} \left(\frac{2}{3}\right)^n`$?
3. What's $`\sum_{n=1}^{\infty} \left(\frac{2}{3}\right)^n`$? (It starts at 1.)
4. The partial sums are $`s_N = \frac{2N}{N + 1}`$. What's the sum of the series?
5. And what's $`a_5`$ in that series?

True or false?

6. A series with bounded partial sums converges.
7. If $`\sum a_n`$ converges, $`\sum 5 a_n`$ does so, too.
8. You change the first million terms of a series that converges. It still converges.
9. What's $`s_{10}`$ of $`1 - 1 + 1 - 1 + \dots`$?

:::solution Answers
1. $`\frac{1}{3} + \frac{1}{9} = \frac{4}{9}`$.
2. $`\frac{1}{1 - \frac{2}{3}} = 3`$.
3. $`3 - 1 = 2`$. The term with $`n = 0`$ is missing.
4. $`2`$. That's the limit of $`s_N`$.
5. $`s_5 - s_4 = \frac{10}{6} - \frac{8}{5} = \frac{1}{15}`$.
6. False. $`1 - 1 + 1 - \dots`$ is an example. It's true if no term is negative.
7. True.
8. True, but its sum changes.
9. $`0`$. Five pairs cancel.
:::

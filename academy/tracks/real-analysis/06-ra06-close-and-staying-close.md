---
title: "RA6: Close, and staying close"
group: "Unit 1: Numbers and limits"
summary: The most important sentence in analysis: what it means that a sequence has a limit.
---
## What you'll learn

- the exact meaning of $`\lim_{n \to \infty} a_n = L`$
- how to read it as a game between two people
- what it means that a sequence has no limit

## What "as close as you like" means

A sequence is an endless list of numbers $`a_1, a_2, a_3, \dots`$ In [PC39](/tracks/precalculus/pc39-as-close-as-you-like), a limit was a number that you get as close to as you like. That's a good picture, but it's no definition yet. Look at this list:

```math
1, \frac{1}{2}, 1, \frac{1}{3}, 1, \frac{1}{4}, 1, \dots
```

Some terms get as close to 0 as you like. Still, 0 isn't the limit, because the sequence always goes back to 1. It has to come close, **and stay close**.

> [!NOTE]
> A sequence $`a_n`$ has the **limit** $`L`$ if for each $`\varepsilon > 0`$, there's a place $`N`$ so that $`|a_n - L| < \varepsilon`$ for all $`n \ge N`$.

You write $`\lim_{n \to \infty} a_n = L`$ or $`a_n \to L`$, and you say that the sequence **converges** to $`L`$.

## A game

Read it as a game. The other player names a distance $`\varepsilon`$, as mean as they like. You answer with a place $`N`$. You win if from there on, every single term is closer to $`L`$ than $`\varepsilon`$. The limit is $`L`$ if you can win every time.

```graph
alt: The terms 1 + (-1)^n/n for n from 1 to 16 as points. They jump above and below the height 1 and come closer. Two dashed level lines at 0.8 and 1.2 show the band. From n = 6 on, all points are between them.
title: From n = 6 on, inside the band
x: 0..16.5
y: -0.2..1.8
xstep: 2
ystep: 0.2
y = 1
dashed line (0, 0.8) (1, 0.8)
dashed line (0, 1.2) (1, 1.2)
point (1, 0)
point (2, 1.5)
point (3, 0.6667)
point (4, 1.25)
point (5, 0.8)
point (6, 1.167)
point (7, 0.8571)
point (8, 1.125)
point (9, 0.8889)
point (10, 1.1)
point (11, 0.9091)
point (12, 1.083)
point (13, 0.9231)
point (14, 1.071)
point (15, 0.9333)
point (16, 1.062)
```

In the picture, $`L = 1`$ and $`\varepsilon = 0.2`$. The first terms jump in and out of the band. From $`n = 6`$ on, all of them are inside. For a narrower band, you'd answer with a larger $`N`$.

> [!NOTE]
> $`a_n \to L`$ means: each band around $`L`$, however narrow, has all terms inside, except finitely many.

**The first proof.** Show that $`\frac{1}{n} \to 0`$.

> **Why?** Somebody chooses an $`\varepsilon > 0`$. By Archimedes, there's an $`N`$ with $`\frac{1}{N} < \varepsilon`$. For $`n \ge N`$, we get $`|\frac{1}{n} - 0| = \frac{1}{n} \le \frac{1}{N} < \varepsilon`$. ∎

Every proof like this has the same shape. First, $`\varepsilon`$ is given. Then you name $`N`$. Then you check.

## No limit

What does it mean that $`L`$ is **not** the limit? As in [DM7](/tracks/discrete-math/dm07-turn-it-around), turn everything around: there's one $`\varepsilon`$ for which no $`N`$ works. So however far out you go, some term is still at least $`\varepsilon`$ away.

**An example.** $`a_n = (-1)^n`$ has no limit at all. Suppose it's $`L`$, and choose $`\varepsilon = 1`$. Then some term 1 and some term $`-1`$ are both closer to $`L`$ than 1. By the detour through $`L`$, they're less than 2 apart. But $`|1 - (-1)| = 2`$. ∎

A sequence without a limit **diverges**.

> [!PITFALL]
> The order of the words matters. "For each $`\varepsilon`$ there's an $`N`$" lets $`N`$ depend on $`\varepsilon`$. "There's an $`N`$ for all $`\varepsilon`$" would mean that the sequence sits exactly on $`L`$ from some place on.

> [!TIP]
> `fromwhere(1 + (-1)^n/n, 1/5)` ([try it](/math#fromwhere%281%20%2B%20%28-1%29%5En%2Fn%2C%201%2F5%29)) plays your side of the game: it answers with the first $`N`$ that works.

## Practice

What's the limit?

1. $`a_n = 3 + \frac{1}{n}`$
2. $`a_n = \frac{(-1)^n}{n}`$
3. $`a_n = 7`$ for all $`n`$

For $`a_n = \frac{1}{n}`$ and $`L = 0`$, what's the smallest $`N`$ that works?

4. $`\varepsilon = 0.1`$
5. $`\varepsilon = 0.003`$

Does it converge?

6. $`a_n = n`$
7. $`1, 0, 1, 0, 0, 1, 0, 0, 0, 1, \dots`$
8. $`a_n = 5`$ for $`n < 1000`$, and $`a_n = 2`$ for all others

And now:

9. All terms with $`n \ge 40`$ are closer to $`L`$ than 0.5. Does $`N = 100`$ work for $`\varepsilon = 0.5`$, too?

:::solution Answers
1. $`3`$. The distance is $`\frac{1}{n}`$.
2. $`0`$. The distance is $`\frac{1}{n}`$ again.
3. $`7`$. The distance is 0, and any $`N`$ works.
4. $`11`$. $`\frac{1}{10}`$ is equal, not smaller.
5. $`334`$. $`\frac{1}{0.003} \approx 333.3`$.
6. No. It leaves every band.
7. No. The ones come less and less often, but they never stop.
8. Yes. The limit is 2, and the first 999 terms don't matter.
9. Yes. If all terms from 40 on are close, then all terms from 100 on are.
:::

## Self-check

> [!CHECK]
> - What's the definition of a limit, in your own words?
> - Who chooses $`\varepsilon`$, and who chooses $`N`$?
> - How do you show that a sequence has no limit?

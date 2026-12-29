---
title: "RA15: Close to each other"
group: "Unit 1: Numbers and limits"
summary: You can see that a sequence converges without knowing the limit: its terms get close to each other.
---
## What you'll learn

- what a Cauchy sequence is
- why it's the same as a convergent one
- why that fails for fractions

## No limit in sight

The definition of a limit needs $`L`$. Often you don't have it. The ceiling theorem helps, but only if the sequence is monotone. Here's a test for every sequence.

If all terms are close to $`L`$ from some place on, then they're also close to each other, by the detour through $`L`$. Is the opposite true? If the terms crowd together, is there something that they crowd around?

> [!NOTE]
> A sequence is a **Cauchy sequence** if for each $`\varepsilon > 0`$, there's a place $`N`$ so that $`|a_m - a_n| < \varepsilon`$ for **all** $`m, n \ge N`$.

> [!NOTE]
> **Cauchy's test.** A sequence of real numbers converges exactly if it's a Cauchy sequence.

> **Why? One direction.** Let $`a_n \to L`$. From some $`N`$ on, all terms are closer to $`L`$ than $`\frac{\varepsilon}{2}`$. So $`|a_m - a_n| \le |a_m - L| + |L - a_n| < \varepsilon`$.
>
> **The other direction** has three steps. First, the sequence is bounded: with $`\varepsilon = 1`$, all terms from $`N`$ on are closer than 1 to $`a_N`$, and the finitely many others don't matter. Second, by Bolzano-Weierstrass, some subsequence goes to a number $`L`$. Third, the others can't stay away: far out, each term $`a_n`$ is closer than $`\frac{\varepsilon}{2}`$ to a picked term $`a_m`$, and that one is closer than $`\frac{\varepsilon}{2}`$ to $`L`$. So $`|a_n - L| < \varepsilon`$. ∎

All of unit 1 is in this proof: completeness, the ceiling, nested intervals, picking, and the detour.

## Neighbors aren't enough

> [!PITFALL]
> It isn't enough that **neighbors** get close to each other. For $`a_n = \sqrt{n}`$, the step $`\sqrt{n + 1} - \sqrt{n}`$ goes to 0. But $`\sqrt{n}`$ passes every number. The test needs **all** pairs far out, also those with a long way between them.

If the steps shrink fast enough, it works:

> [!NOTE]
> If each step is at most $`q`$ times the step before, with some $`q < 1`$, then the sequence converges.

> **Why?** Let $`d`$ be the first step. The later ones are at most $`dq`$, $`dq^2`$ and so on. From $`a_n`$ to $`a_m`$ with $`m > n`$, the detour through all the terms between them has at most the length
>
> ```math
> dq^{n - 1} + dq^n + dq^{n + 1} + \dots \le \frac{dq^{n - 1}}{1 - q}
> ```
>
> by the geometric series from [CA60](/tracks/calculus/ca60-never-done-still-a-number). That goes to 0. ∎

**An example.** Start with 0 and 1, and always take the middle of the last two: $`0, 1, \frac{1}{2}, \frac{3}{4}, \frac{5}{8}, \frac{11}{16}, \dots`$ Each step is half as long as the one before, so the sequence converges. (The limit is $`\frac{2}{3}`$.)

## Holes, once more

Take the Babylonian fractions $`1, \frac{3}{2}, \frac{17}{12}, \frac{577}{408}, \dots`$ They're fractions, and they get close to each other. In $`\mathbb{R}`$, they go to $`\sqrt{2}`$. But if you only know fractions, they go nowhere: they crowd around a hole.

So "every Cauchy sequence converges" is another way to say that $`\mathbb{R}`$ has no holes. That's why it's also called completeness. You'll use the same idea for functions in unit 5, where there's no larger and smaller at all.

> [!TIP]
> `cauchyfrom((-1)^n/n, 1/10)` ([try it](/math#cauchyfrom%28%28-1%29%5En%2Fn%2C%201%2F10%29)) finds the first $`N`$ for a given $`\varepsilon`$, without the limit.

## Practice

Is it a Cauchy sequence?

1. $`a_n = \frac{1}{n}`$
2. $`a_n = (-1)^n`$
3. $`a_n = \sqrt{n}`$
4. $`a_n = 3 + \frac{(-1)^n}{2^n}`$

And now:

5. From $`n = 10`$ on, how far apart can two terms of $`\frac{1}{n}`$ be, at most? Give the smallest number that no distance passes.
6. $`a_n \to L`$, and all terms from $`N`$ on are closer than 0.05 to $`L`$. Below which number is $`|a_m - a_n|`$ from there on? Give the smallest one that's sure.
7. The steps are 1, $`\frac{1}{3}`$, $`\frac{1}{9}`$ and so on, always upwards, and the start is 0. What's the limit?
8. The start is 0, and the steps are $`1, -\frac{1}{2}, \frac{1}{4}, -\frac{1}{8}, \dots`$ What's the limit?
9. Does every Cauchy sequence of fractions have a limit that's a fraction?

:::solution Answers
1. Yes. It converges.
2. No. Neighbors are always 2 apart.
3. No. It isn't bounded.
4. Yes. It converges to 3.
5. $`\frac{1}{10}`$. All of them are between 0 and $`\frac{1}{10}`$.
6. $`0.1`$. The detour through $`L`$.
7. $`\frac{3}{2}`$. $`\frac{1}{1 - \frac{1}{3}}`$.
8. $`\frac{2}{3}`$. $`\frac{1}{1 + \frac{1}{2}}`$. It's the sequence of middles from above.
9. No. The Babylonian fractions go to $`\sqrt{2}`$.
:::

## Self-check

> [!CHECK]
> - How does a Cauchy sequence differ from the definition of a limit?
> - Why aren't close neighbors enough?
> - Where does the proof use that $`\mathbb{R}`$ has no holes?

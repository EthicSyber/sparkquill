---
title: "RA14: Pick and choose"
group: "Unit 1: Numbers and limits"
summary: A bounded sequence may jump around forever. But you can always pick terms that settle down.
---
## What you'll learn

- what a subsequence is
- the theorem of Bolzano and Weierstrass
- what limit superior and limit inferior are

## Leave some out

Take a sequence, and cross out terms, but keep infinitely many, in the same order. What's left is a **subsequence**. From $`1, 2, 3, 4, \dots`$, you can pick the even numbers, or the primes.

The sequence $`(-1)^n`$ has no limit. But the even places have $`1, 1, 1, \dots`$, and the odd places have $`-1, -1, -1, \dots`$ Both converge.

> [!NOTE]
> If $`a_n \to L`$, then every subsequence goes to $`L`$, too.

> **Why?** From $`N`$ on, all terms are close to $`L`$. Then the ones that you've picked from there on are, too. ∎

So here's a quick proof that a sequence has no limit: find two subsequences with different limits.

## Something always settles

> [!NOTE]
> **Bolzano-Weierstrass.** Every bounded sequence has a subsequence that converges.

> **Why?** All terms are in some interval $`[a, b]`$. Cut it in the middle. At least one of the halves has infinitely many terms, because two finite numbers don't make infinity. Keep such a half, and cut it again, and so on. You get nested intervals, and each one has infinitely many terms.
>
> Now pick a term from the first interval, then a later one from the second, then a later one from the third. There's always a later one, because infinitely many are left. By [RA11](/tracks/real-analysis/ra11-up-but-never-over), exactly one number $`s`$ is in all the intervals. The term from interval number $`k`$ is at most $`\frac{b - a}{2^k}`$ away from $`s`$. So the picked terms go to $`s`$. ∎

```graph
alt: Four bars under each other. The first one goes from 0 to 8. The second one is its right half, from 4 to 8. The third one is the left half of that, from 4 to 6, and the fourth one is the right half of that, from 5 to 6. Dots on each bar crowd between 5 and 6.
title: Keep a half with infinitely many
grid: none
x: -0.5..8.5
y: 0..5
segment (0, 4.5) (8, 4.5)
segment (4, 3.5) (8, 3.5)
segment (4, 2.5) (6, 2.5)
segment (5, 1.5) (6, 1.5)
dashed segment (4, 4.5) (4, 3.5)
dashed segment (8, 4.5) (8, 3.5)
dashed segment (4, 3.5) (4, 2.5)
dashed segment (6, 3.5) (6, 2.5)
dashed segment (5, 2.5) (5, 1.5)
dashed segment (6, 2.5) (6, 1.5)
point (0.7, 4.5)
point (2.1, 4.5)
point (3.2, 4.5)
point (4.6, 4.5)
point (5.3, 4.5)
point (5.5, 4.5)
point (5.7, 4.5)
point (6.6, 4.5)
point (7.4, 4.5)
point (4.6, 3.5)
point (5.3, 3.5)
point (5.5, 3.5)
point (5.7, 3.5)
point (6.6, 3.5)
point (7.4, 3.5)
point (4.6, 2.5)
point (5.3, 2.5)
point (5.5, 2.5)
point (5.7, 2.5)
point (5.3, 1.5)
point (5.5, 1.5)
point (5.7, 1.5)
```

It works for the wildest sequences. $`\sin(n)`$ jumps around without a pattern, and still, some of its terms go to a limit. The theorem doesn't tell you which ones.

## The largest and the smallest

A number that some subsequence goes to is called a **cluster point**. A bounded sequence can have one, several, or infinitely many of them.

> [!NOTE]
> The largest cluster point of a bounded sequence is its **limit superior** $`\operatorname{limsup}`$, and the smallest one is its **limit inferior** $`\operatorname{liminf}`$. The sequence converges exactly if both are equal.

You can also get the limit superior without picking: let $`s_n`$ be the supremum of all terms from place $`n`$ on. These numbers can only fall, because you leave out more and more terms. Their limit is the limit superior.

**An example.** $`a_n = (-1)^n(1 + \frac{1}{n})`$. The even places go to 1, from above. The odd places go to $`-1`$. So the limit superior is 1, though all even terms are above 1. The supremum is $`\frac{3}{2}`$, the term with $`n = 2`$.

> [!PITFALL]
> The limit superior isn't the supremum. A single large term at the start changes the supremum, but never the limit superior.

> [!TIP]
> `clusters((-1)^n*(1 + 1/n))` ([try it](/math#clusters%28%28-1%29%5En%2A%281%20%2B%201%2Fn%29%29)) finds all of them, and `clusters(cos(n*pi/3))` ([try it](/math#clusters%28cos%28n%2Api%2F3%29%29)) has four.

## Practice

$`a_n = 2 + (-1)^n \cdot \frac{n}{n + 1}`$.

1. What's the limit of the terms with even $`n`$?
2. What's the limit superior?
3. What's the limit inferior?
4. What's the infimum of all terms? First look at the odd places.

How many cluster points does it have?

5. $`\cos\left(\frac{n\pi}{2}\right)`$
6. $`5 + \frac{(-1)^n}{n}`$
7. $`1, 1, 2, 1, 2, 3, 1, 2, 3, 4`$, and only up to 4 from there on, again and again

And now:

8. Does the sequence $`n`$ have a subsequence that converges?
9. $`a_n \to 3`$. What's the limit of $`a_{2n}`$?

:::solution Answers
1. $`3`$. $`\frac{n}{n + 1} \to 1`$.
2. $`3`$. It's the larger one of the two cluster points.
3. $`1`$. The odd places have $`2 - \frac{n}{n + 1}`$.
4. $`1`$. The odd terms fall from $`\frac{3}{2}`$ to 1, and never reach it.
5. $`3`$. The values are 0, $`-1`$, 0, 1, again and again.
6. $`1`$. It converges to 5.
7. $`4`$. The numbers 1, 2, 3 and 4.
8. No. Every subsequence passes every number, too.
9. $`3`$. A subsequence has the same limit.
:::

## Self-check

> [!CHECK]
> - What may you do when you pick a subsequence?
> - Why does one of the halves always have infinitely many terms?
> - How does the limit superior differ from the supremum?

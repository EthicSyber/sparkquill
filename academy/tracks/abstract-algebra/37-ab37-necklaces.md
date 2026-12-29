---
title: "AB37: Necklaces"
group: "Unit 3: Groups at work"
summary: Beads on a string, and a clock that turns them. One formula counts them all, and Euler's numbers show up again.
---
## What you'll learn

- how to count necklaces of any length
- what changes if you may flip them
- why a prime number of beads is easy

## Turn the beads

A necklace has 6 beads, each one black or white. You may turn it. Two necklaces are the same if you can turn one into the other. How many are there?

The clock $`Z_6`$ acts on the beads. Turn by $`k`$ beads. You know from [AB11](/tracks/abstract-algebra/ab11-round-the-clock) how the loops look: with $`d = \gcd(k, 6)`$, there are $`d`$ loops, all of the same length.

| Turn by | Loops | Keeps |
|---|---|---|
| 0 | 6 | $`2^6 = 64`$ |
| 1 or 5 | 1 | $`2^1 = 2`$ each |
| 2 or 4 | 2 | $`2^2 = 4`$ each |
| 3 | 3 | $`2^3 = 8`$ |

```math
\frac{64 + 2 \cdot 2 + 2 \cdot 4 + 8}{6} = 14
```

## Any length

Turns with the same order have the same loops. A turn of the order $`d`$ has loops of the length $`d`$, so there are $`\frac{n}{d}`$ of them. And how many turns have the order $`d`$? On a clock, it's $`\varphi(d)`$, the number of generators of a clock with $`d`$ numbers.

> [!NOTE]
> With $`n`$ beads and $`k`$ colors, the number of necklaces is
>
> $`\frac{1}{n} \sum_{d \mid n} \varphi(d) \cdot k^{n/d}`$
>
> The sum goes over all divisors $`d`$ of $`n`$.

**An example.** 4 beads and 3 colors. The divisors are 1, 2 and 4, with $`\varphi(1) = 1`$, $`\varphi(2) = 1`$ and $`\varphi(4) = 2`$:

```math
\frac{1 \cdot 3^4 + 1 \cdot 3^2 + 2 \cdot 3^1}{4} = 24
```

## A prime number of beads

If $`n = p`$ is a prime, there are only two divisors, and the formula is short:

```math
\frac{k^p + (p - 1) \cdot k}{p}
```

There's a nice reason. A necklace with only one color looks the same from everywhere. Every other one looks different after each of the $`p`$ turns, so it stands for $`p`$ rows of beads. So $`k^p - k`$ is a multiple of $`p`$. That's **Fermat's little theorem** once more, made of beads.

## Flip it, too

A bracelet can be taken off and put on the other way round. Now the group is $`D_n`$, with $`n`$ flips on top.

- If $`n`$ is **odd**, each flip goes through one bead. It has $`\frac{n + 1}{2}`$ loops.
- If $`n`$ is **even**, half of the flips go through two beads, with $`\frac{n}{2} + 1`$ loops. The other half goes through none, with $`\frac{n}{2}`$ loops.

For 6 beads and 2 colors, the turns keep 84. The flips add $`3 \cdot 2^4 + 3 \cdot 2^3 = 72`$. And $`\frac{84 + 72}{12} = 13`$.

So 14 necklaces, but only 13 bracelets. One pair of necklaces are mirror images of each other.

> [!PITFALL]
> Always ask what's allowed: only turns, or flips, too? "How many necklaces" has two answers.

> [!TIP]
> `necklaces(6, 2)` ([try it](/math#necklaces%286%2C%202%29)) and `bracelets(6, 2)` ([try it](/math#bracelets%286%2C%202%29)) show the whole count, for up to 200 beads.

## Practice

How many necklaces are there, with turns only?

1. 3 beads, 2 colors
2. 5 beads, 2 colors
3. 4 beads, 2 colors
4. 8 beads, 2 colors
5. 7 beads, 3 colors

How many bracelets are there, with turns and flips?

6. 5 beads, 2 colors
7. 4 beads, 3 colors
8. 7 beads, 2 colors

And now:

9. What's the smallest number of beads for which there are more necklaces than bracelets with 2 colors?

:::solution Answers
1. $`4`$. $`\frac{8 + 2 \cdot 2}{3} = 4`$.
2. $`8`$. $`\frac{32 + 4 \cdot 2}{5} = 8`$.
3. $`6`$. $`\frac{16 + 4 + 2 \cdot 2}{4} = 6`$.
4. $`36`$. $`\frac{256 + 16 + 2 \cdot 4 + 4 \cdot 2}{8} = 36`$.
5. $`315`$. $`\frac{2187 + 6 \cdot 3}{7} = 315`$.
6. $`8`$. $`\frac{40 + 5 \cdot 8}{10} = 8`$.
7. $`21`$. $`\frac{96 + 2 \cdot 27 + 2 \cdot 9}{8} = 21`$.
8. $`18`$. $`\frac{140 + 7 \cdot 16}{14} = 18`$.
9. $`6`$. Up to 5 beads, every necklace is its own mirror image after a turn.
:::

## Self-check

> [!CHECK]
> - How many loops does a turn by $`k`$ beads have?
> - Where does $`\varphi`$ come from in the formula?
> - What do flips change?

---
title: "AB79: No formula for degree five"
group: "Unit 5: Fields and codes"
summary: For 300 years, people looked for a formula for degree 5. Then two young men proved that there's nothing to find.
---
## What you'll learn

- an equation of degree 5 whose zeros can't be written with roots
- how to prove it with everything from this track
- what the theorem doesn't say

## One bad equation

It's enough to find one polynomial of degree 5 whose group isn't solvable. Take this one:

```math
f = x^5 - 4x + 2
```

> [!NOTE]
> The Galois group of $`x^5 - 4x + 2`$ is $`S_5`$. So no formula with plus, minus, times, divided and roots gives its zeros.

The proof takes four steps, and each one is an old friend.

**It's irreducible.** Eisenstein with 2, from [AB58](/tracks/abstract-algebra/ab58-from-clocks-to-fractions): 2 divides 4 and 2, and 4 doesn't divide 2.

**There's a loop of five.** So for a zero $`a`$, $`\mathbb{Q}(a)`$ has the degree 5. By the tower rule, 5 divides $`[L : \mathbb{Q}]`$, and that's the size of the group. Cauchy's theorem from [AB40](/tracks/abstract-algebra/ab40-a-count-that-proves-things) gives a member of order 5. In $`S_5`$, only loops of five have that order.

**There's a single swap.** Look at the curve:

```graph
alt: The curve of x to the fifth minus 4x plus 2. It crosses the x-axis three times: near -1.5, near 0.5 and near 1.2.
title: y = x^5 - 4x + 2 has three real zeros
x: -2..2
y: -8..10
y = x^5 - 4x + 2
```

$`f(-2) = -22`$, $`f(0) = 2`$, $`f(1) = -1`$ and $`f(2) = 26`$. The sign changes three times, so there are at least three real zeros. More are impossible: between two zeros, the slope is 0 somewhere, and $`5x^4 - 4`$ has only two real zeros. So two zeros aren't real, and they're conjugates: $`c + di`$ and $`c - di`$. Now replace $`i`$ by $`-i`$. That's an automorphism. It keeps the three real zeros and swaps the other two.

**Together, they make everything.** Name the zeros so that the swap is $`(1 \; 2)`$. Some power of the loop of five brings 1 to 2 right away, so call it $`(1 \; 2 \; 3 \; 4 \; 5)`$. Turn the swap around with the loop, as in [AB24](/tracks/abstract-algebra/ab24-seen-from-elsewhere): you get $`(2 \; 3)`$, $`(3 \; 4)`$ and $`(4 \; 5)`$. By [AB17](/tracks/abstract-algebra/ab17-what-do-they-make), swaps of neighbors make all of $`S_5`$.

And $`S_5`$ isn't solvable, by the last lesson. ∎

## What it doesn't say

- **It doesn't say that there are no zeros.** There are five, and Newton's method from [NM19](/tracks/numerical-methods/nm19-twice-as-many-digits) gives the first one in a blink: about 0.5085.
- **It doesn't say that every equation of degree 5 is bad.** $`x^5 - 2`$ is easy. Its group has 20 members and is solvable. But no single formula works for all of them, because it would also work for ours.
- **It isn't about 5 alone.** For each degree above 5, multiply $`f`$ by powers of $`x`$. The bad zeros are still there.

Paolo Ruffini had the idea in 1799, with a gap in the proof. Niels Henrik Abel closed the case in 1824, at 21. Galois found out **which** equations have a formula. He was 20 when he died in a duel in 1832. The night before, he wrote a long letter about his ideas to a friend. It took years until somebody understood it.

## Checkpoint

You started this track with a square cut out of paper. Look where its eight moves have led:

- **Symmetry** is what you can do so that nobody notices. The moves are a group.
- **Subgroups and quotients** take a group apart. Lagrange's theorem says what fits.
- **Groups at work** count patterns, solve puzzles, and prove what can't be solved.
- **Rings and fields** add a second operation. Primes, clocks and polynomials follow the same rules.
- **Finite fields** repair discs and keep secrets.
- **Galois** put it all together: an equation has a symmetry group, and that group knows whether there's a formula.

The puzzle with 14 and 15 swapped, the cube with one twisted corner, the angle in three parts and the formula for degree 5: all of them were beaten by the same idea. Don't try all ways. Find something that never changes.

> [!PITFALL]
> "Nobody has found a formula" and "there's no formula" are different sentences. The first one can change tomorrow. The second one can't.

> [!TIP]
> `galois(x^5 - 4x + 2)` ([try it](/math#galois%28x%5E5%20-%204x%20%2B%202%29)) confirms it in another way: it factors the polynomial on many clocks and looks at the lengths of the loops.

## Practice

Can the zeros be written with roots?

1. $`x^5 - 2`$
2. $`x^5 - x - 1`$
3. $`(x^2 - 2)(x^3 - 2)`$
4. $`x^4 - x - 1`$
5. $`x^5 - 6x + 3`$
6. $`x^6 - 4x^2 + 2x`$

And now:

7. How many real zeros does $`x^5 - 6x + 3`$ have?
8. How many members does the group of $`x^5 - 4x + 2`$ have?
9. How many swaps of neighbors do you need to make $`S_5`$?

:::solution Answers
1. Yes. The zeros are $`\sqrt[5]{2}`$ times the fifth roots of one.
2. No. Its group is $`S_5`$, too.
3. Yes. They're $`\pm\sqrt{2}`$ and $`\sqrt[3]{2}`$ times the third roots of one.
4. Yes. Degree 4 always works.
5. No. Eisenstein with 3, and it has three real zeros, so the same proof works.
6. No. It's $`x \cdot (x^5 - 4x + 2)`$.
7. $`3`$. The values at $`-2`$, 0, 1 and 2 are $`-17`$, 3, $`-2`$ and 23.
8. $`120`$. $`5! = 120`$.
9. $`4`$. $`(1 \; 2)`$, $`(2 \; 3)`$, $`(3 \; 4)`$ and $`(4 \; 5)`$.
:::

## Self-check

> [!CHECK]
> - Where does the loop of five come from, and where does the swap?
> - What does the theorem say, and what doesn't it say?
> - Which idea of this track did you like best?

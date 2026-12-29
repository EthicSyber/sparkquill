---
title: "AB51: Whole numbers with i"
group: "Unit 4: Rings and polynomials"
summary: Put a whole number of steps to the right and a whole number of steps up together, and you get a ring with its own primes.
---
## What you'll learn

- what the Gaussian integers are
- how the norm turns their questions into questions about whole numbers
- which numbers divide them

## A grid of numbers

In [AT13](/tracks/algebra-2/at13-a-root-for-minus-one), you met $`i`$ with $`i^2 = -1`$. Now take only the complex numbers with whole parts, such as $`3 + 2i`$ and $`-1 - 4i`$. In the plane from [AT19](/tracks/algebra-2/at19-a-plane-of-numbers), they're the points of a grid.

> [!NOTE]
> The **Gaussian integers** $`\mathbb{Z}[i]`$ are all numbers $`a + bi`$ with whole numbers $`a`$ and $`b`$.

Sums and products stay on the grid, so it's a ring:

```math
(3 + 2i)(1 - 4i) = 3 - 12i + 2i - 8i^2 = 11 - 10i
```

## The norm

> [!NOTE]
> The **norm** of $`z = a + bi`$ is $`N(z) = a^2 + b^2`$. It's always true that $`N(zw) = N(z) \cdot N(w)`$.

> **Why?** $`N(z) = z \cdot \bar z`$, the number times its conjugate. So $`N(zw) = zw \cdot \bar z \bar w = z \bar z \cdot w \bar w`$. ∎

In the example, $`N(3 + 2i) = 13`$ and $`N(1 - 4i) = 17`$. And $`11^2 + 10^2 = 221 = 13 \cdot 17`$.

The norm is a whole number from 0 up. That's why it's so useful: it brings questions about $`\mathbb{Z}[i]`$ back to $`\mathbb{Z}`$.

**Units.** From $`zw = 1`$ follows $`N(z) \cdot N(w) = 1`$, so $`N(z) = 1`$. The only solutions of $`a^2 + b^2 = 1`$ are $`1`$, $`-1`$, $`i`$ and $`-i`$. They're a group, the clock with 4 numbers, and they turn the grid by quarter turns.

**Divisors.** If $`w`$ divides $`z`$, then $`N(w)`$ divides $`N(z)`$. So there's little to try.

## Does it divide?

To divide, multiply with the conjugate, as in [AT17](/tracks/algebra-2/at17-divide-with-the-conjugate):

```math
\frac{11 - 10i}{3 + 2i} = \frac{(11 - 10i)(3 - 2i)}{13} = \frac{13 - 52i}{13} = 1 - 4i
```

If both parts come out whole, it divides. For $`\frac{5 + i}{2 + i} = \frac{11 - 3i}{5}`$, they don't.

Two numbers that differ only by a unit are called **associated**. $`2 + i`$, $`-1 + 2i`$, $`-2 - i`$ and $`1 - 2i`$ belong together, as 5 and $`-5`$ do in $`\mathbb{Z}`$. They divide the same numbers.

> [!PITFALL]
> If $`N(w)`$ divides $`N(z)`$, $`w`$ doesn't have to divide $`z`$. $`2 + i`$ and $`1 + 2i`$ both have the norm 5, but neither divides the other.

> [!TIP]
> `(3 + 2i)(1 - 4i)` ([try it](/math#%283%20%2B%202i%29%281%20-%204i%29)) and `gaussdivide(11 - 10i, 3 + 2i)` ([try it](/math#gaussdivide%2811%20-%2010i%2C%203%20%2B%202i%29)) do the arithmetic.

## Practice

Calculate, and write the answer as $`a + bi`$.

1. $`(2 + 3i)(4 - i)`$
2. $`(1 + i)^2`$
3. $`\frac{7 + 4i}{2 - i}`$, if it divides

And now:

4. What's the norm of $`6 - 5i`$?
5. What's the norm of $`(1 + 2i)^4`$?
6. Does $`1 + i`$ divide $`7 + 3i`$?
7. Does $`1 + i`$ divide $`4 + 3i`$?
8. How many Gaussian integers have the norm 25?
9. How many of them are associated with 5?

:::solution Answers
1. $`11 + 10i`$. $`8 - 2i + 12i - 3i^2 = 11 + 10i`$.
2. $`2i`$. $`1 + 2i - 1 = 2i`$.
3. $`2 + 3i`$. $`\frac{(7 + 4i)(2 + i)}{5} = \frac{10 + 15i}{5}`$.
4. $`61`$. $`36 + 25 = 61`$.
5. $`625`$. $`5^4 = 625`$.
6. Yes. $`\frac{(7 + 3i)(1 - i)}{2} = 5 - 2i`$.
7. No. $`\frac{(4 + 3i)(1 - i)}{2} = \frac{7 - i}{2}`$ isn't whole. And 2 doesn't divide 25.
8. $`12`$. 4 like 5 on the axes, and 8 like $`3 + 4i`$.
9. $`4`$. $`5`$, $`5i`$, $`-5`$ and $`-5i`$.
:::

## Self-check

> [!CHECK]
> - Why does the norm of a product split?
> - Which four numbers are units in $`\mathbb{Z}[i]`$?
> - How do you find out whether one Gaussian integer divides another?

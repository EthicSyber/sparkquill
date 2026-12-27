---
title: "AT14: Two parts"
group: "Unit 2: Complex numbers"
summary: A complex number has a real part and an imaginary part. You add and subtract them part by part.
---
## What you'll learn

- what a complex number is
- how to add and subtract them
- when two of them are equal

## Old and new together

Add a real number and a multiple of $`i`$. You can't make $`2 + 3i`$ any shorter, because there's nothing on the number line that it could be. So it stays as it is, and it's **one** number with two parts:

> **A complex number has the form $`a + bi`$, with real numbers $`a`$ and $`b`$.** $`a`$ is its **real part**, and $`b`$ is its **imaginary part**.

"Complex" means "put together", and not "complicated".

- $`2 + 3i`$ has the real part 2 and the imaginary part 3.
- $`4 - i`$ has the real part 4 and the imaginary part -1.
- $`5i`$ is complex as well, with the real part 0.
- 7 is complex as well, with the imaginary part 0. So every real number is a complex number, too.

> [!PITFALL]
> The imaginary part of $`2 + 3i`$ is 3, and not $`3i`$. It tells you **how many** $`i`$ there are.

## Add and subtract

Put real parts together, and imaginary parts together. It's the same as collecting like terms:

```math
(3 + 2i) + (4 - 5i) = 3 + 4 + 2i - 5i = 7 - 3i
```

When you subtract, the minus sign goes to **both** parts:

```math
(3 + 2i) - (4 - 5i) = 3 + 2i - 4 + 5i = -1 + 7i
```

You multiply by a real number the same way, part by part:

```math
2(3 + 2i) - 3i = 6 + 4i - 3i = 6 + i
```

## When are two of them equal?

> **Two complex numbers are equal exactly when their real parts are equal and their imaginary parts are equal.**

**Why?** Say that $`a + bi = c + di`$. Then $`a - c = (d - b)i`$. On the left stands a real number, and on the right a multiple of $`i`$. Square both sides: the left side is 0 or more, and the right side is 0 or less. So both are 0, which means $`a = c`$ and $`b = d`$.

So **one** equation between complex numbers is worth **two** equations between real ones. *For which real $`x`$ and $`y`$ is $`(x + 1) + 2yi = 5 - 6i`$?*

- Real parts: $`x + 1 = 5`$, so $`x = 4`$.
- Imaginary parts: $`2y = -6`$, so $`y = -3`$.

> [!TIP]
> There's no "larger" and "smaller" for complex numbers. Neither $`i > 0`$ nor $`i < 0`$ can be true: in both cases, $`i \cdot i`$ would have to be positive, but it's -1.

## Practice

1. Calculate $`(2 + 7i) + (5 - 3i)`$.
2. Calculate $`(6 - i) - (2 + 4i)`$.
3. Calculate $`(-3 + 2i) - (-3 - 2i)`$.
4. Calculate $`4(1 - 2i) + 3i`$.
5. Calculate $`5 - (2 - i) + 6i`$.
6. Calculate $`\frac{1}{2}(6 + 5i) - 2i`$.
7. What's the imaginary part of $`8 - 9i`$?
8. What's the real part of $`-4i`$?
9. For which real $`x`$ is $`3x + 2i = 12 + 2i`$?
10. For which real $`y`$ is $`7 + (y - 2)i = 7 + 10i`$?

:::solution Answers
1. $`7 + 4i`$
2. $`4 - 5i`$
3. $`4i`$. The real parts cancel out.
4. $`4 - 5i`$, from $`4 - 8i + 3i`$.
5. $`3 + 7i`$
6. $`3 + \frac{i}{2}`$, from $`3 + \frac{5}{2}i - 2i`$.
7. $`-9`$, without the $`i`$.
8. $`0`$
9. $`x = 4`$. The imaginary parts are equal already.
10. $`y = 12`$
:::

## Self-check

> [!CHECK]
> - What are the two parts of $`-1 + 6i`$?
> - Is 5 a complex number?
> - Why does one complex equation give you two real ones?

## Checkpoint

Adding was easy. When you multiply, two $`i`$ meet: [AT15](/tracks/algebra-2/at15-multiply-them).

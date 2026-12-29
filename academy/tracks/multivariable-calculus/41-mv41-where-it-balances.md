---
title: "MV41: Where it balances"
group: "Unit 3: Double and triple integrals"
summary: The mass of a plate, and the one point where you can hold it up with a finger.
---
## What you'll learn

- how to find the mass of a plate from its density
- how to find its center of mass
- what symmetry tells you for free

## The mass

A plate has the density $`\rho(x, y)`$ (the Greek letter *rho*): so many kilograms on every square meter, maybe more here and less there. A tiny piece weighs $`\rho \, dA`$, so

```math
M = \iint_D \rho \, dA
```

## The seesaw

On a seesaw, a child far from the middle counts more than one close to it: mass times distance ([CA57](/tracks/calculus/ca57-the-point-of-balance)). Every tiny piece of the plate pulls with its mass $`\rho \, dA`$ at the distance $`x`$ from the y-axis. Add up all of it, and you get the **moment** $`\iint x\rho \, dA`$.

If the whole mass sat at one single point $`(\bar x, \bar y)`$, it should pull just as hard. So $`\bar x \cdot M`$ is the same as the moment:

> **center of mass:** $`\bar x = \frac{1}{M} \iint_D x\rho \, dA \qquad \bar y = \frac{1}{M} \iint_D y\rho \, dA`$

It's the average of $`x`$ and the average of $`y`$, with heavy places counted more.

## A triangle

Cut the triangle with the corners $`(0, 0)`$, $`(3, 0)`$ and $`(3, 3)`$ out of cardboard. The density is the same everywhere, so take 1.

```math
M = \frac{9}{2} \qquad \iint x \, dA = \int_0^3 \int_0^x x \, dy \, dx = 9 \qquad \iint y \, dA = \int_0^3 \frac{x^2}{2} \, dx = \frac{9}{2}
```

So $`\bar x = 2`$ and $`\bar y = 1`$:

```graph
alt: A triangle with the corners (0, 0), (3, 0) and (3, 3). It balances at the point (2, 1).
x: -0.4..3.8
y: -0.4..3.4
size: equal
polygon (0, 0) (3, 0) (3, 3)
point (2, 1) "balance"
```

That's the mean of the three corners, $`\frac{0 + 3 + 3}{3}`$ and $`\frac{0 + 0 + 3}{3}`$. It works for every triangle, but only for triangles.

## Heavier on one side

Now the same triangle gets thicker to the right, with $`\rho = x`$. Then

```math
M = \int_0^3 x^2 \, dx = 9 \qquad \iint x \cdot x \, dA = \int_0^3 x^3 \, dx = \frac{81}{4}
```

and $`\bar x = \frac{9}{4}`$. The point has moved to the right, to the heavier side. As it should.

## A half disk

Take the upper half of a disk with the radius $`R`$ and the density 1. It's the same on the left and on the right, so $`\bar x = 0`$, without any calculation. For $`\bar y`$, use polar coordinates:

```math
\iint y \, dA = \int_0^{\pi} \int_0^R r\sin t \cdot r \, dr \, dt = 2 \cdot \frac{R^3}{3}
```

Divide by the area $`\frac{\pi R^2}{2}`$: $`\bar y = \frac{4R}{3\pi} \approx 0.42R`$. That's below the half of the height, because there's more cardboard at the bottom.

> [!PITFALL]
> The balance point doesn't have to be **in** the plate. For a ring, it's in the middle of the hole.

> [!TIP]
> `balance(x, (y, 0, x), (x, 0, 3))` ([try it](/math#balance%28x%2C%20%28y%2C%200%2C%20x%29%2C%20%28x%2C%200%2C%203%29%29)) takes the density and the region. It also understands $`r`$ and $`t`$: `balance(1, (r, 0, 2), (t, 0, pi))` ([try it](/math#balance%281%2C%20%28r%2C%200%2C%202%29%2C%20%28t%2C%200%2C%20pi%29%29)).

## Practice

1. A square from $`(0, 0)`$ to $`(2, 2)`$ has the density $`\rho = 1 + x`$. How large is its mass?
2. What's $`\bar x`$ there?
3. And $`\bar y`$?
4. Where does the triangle with the corners $`(0, 0)`$, $`(6, 0)`$ and $`(0, 3)`$ balance, if the density is the same everywhere?
5. A disk with the radius 2 has the density $`\rho = r`$. How large is its mass?
6. Where does it balance?
7. The region between $`y = x^2`$ and $`y = 1`$ has the density 1. What's $`\bar x`$?
8. And $`\bar y`$?
9. How high is the balance point of a half disk with the radius $`3\pi`$ cm, above its straight edge? In centimeters

:::solution Answers
1. $`8`$. $`\int_0^2 2(1 + x) \, dx = 4 + 4`$
2. $`\frac{7}{6}`$. $`\int_0^2 2(x + x^2) \, dx = 4 + \frac{16}{3} = \frac{28}{3}`$, divided by 8
3. $`1`$. The density doesn't change in the direction of $`y`$.
4. $`(2, 1)`$. The mean of the corners
5. $`\frac{16\pi}{3}`$. $`2\pi \int_0^2 r^2 \, dr`$
6. $`(0, 0)`$. It's equally heavy in all directions.
7. $`0`$. Left and right are the same.
8. $`\frac{3}{5}`$. The area is $`\frac{4}{3}`$, and $`\iint y \, dA = \int_{-1}^{1} \frac{1 - x^4}{2} \, dx = \frac{4}{5}`$.
9. $`4`$. $`\frac{4R}{3\pi}`$ with $`R = 3\pi`$
:::

## Self-check

> [!CHECK]
> - What does a tiny piece of the plate add to the moment?
> - Why do you divide by the mass?
> - When do you know a coordinate without calculating?

## Checkpoint

You can balance a plate now. But try to **spin** it. Two wheels with the same mass can be easy or hard to turn: [MV42](/tracks/multivariable-calculus/mv42-hard-to-turn).

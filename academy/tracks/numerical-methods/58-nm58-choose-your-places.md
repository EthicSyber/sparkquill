---
title: "NM58: Choose your places"
group: "Unit 4: Slopes and areas from numbers"
summary: Gauss needs half as many heights, because he picks where to look.
---
## What you'll learn

- why two well-chosen places beat three even ones
- how to move Gauss's places to any range
- when you can't use them

## Two free wishes

You want the area from $`-1`$ to 1, and you may look at the curve only **twice**. Where?

The trapezoid rule looks at $`-1`$ and 1, and it's exact for lines. But you're free now. Take the places $`-p`$ and $`p`$, and let each one count 1, so that a flat line comes out right. The rule is then

```math
f(-p) + f(p)
```

For $`x`$ and $`x^3`$, both sides cancel, and 0 is right. For $`x^2`$, the true area is $`\frac{2}{3}`$, and the rule says $`2p^2`$. Make them equal:

```math
2p^2 = \frac{2}{3}
```

So $`p^2 = \frac{1}{3}`$, and

```math
p = \frac{1}{\sqrt{3}} \approx 0.577
```

That's it. With two places, you're exact for 1, $`x`$, $`x^2`$ and $`x^3`$. Simpson needs three places for the same.

```graph
alt: The curve y = x^3 - x^2/2 + 1 from -1 to 1 and the line through its two Gauss points at -0.577 and 0.577. What the line has too much on some pieces, it has too little on the others.
title: Two places are enough for a cubic
x: -1.4..1.4
y: -1.1..2
xstep: 0.5
ystep: 0.5
y = x^3 - x^2/2 + 1 for x in -1.15..1.15
dashed line (-1, 0.5) (1, 1.1667)
dashed segment (-1, 0) (-1, -0.5)
dashed segment (1, 0) (1, 1.5)
point (-0.5774, 0.6409)
point (0.5774, 1.0258)
```

## Four wishes from two places

Every place gives you **two** choices: where it is, and how much it counts. So with $`n`$ places, you have $`2n`$ choices, and you can be exact for $`2n`$ powers, up to the degree $`2n - 1`$. Carl Friedrich Gauss found this in 1814.

| Places | Where | How much they count | Exact up to |
|---|---|---|---|
| 1 | $`0`$ | $`2`$ | $`x`$ |
| 2 | −0.5774, 0.5774 | 1, 1 | $`x^3`$ |
| 3 | −0.7746, 0, 0.7746 | $`\frac{5}{9}`$, $`\frac{8}{9}`$, $`\frac{5}{9}`$ | $`x^5`$ |

One place is just the midpoint rule. The places for more points are crowded at the edges, as Chebyshev's places were in [NM38](/tracks/numerical-methods/nm38-crowd-the-edges). No program works them out by hand. They're in tables.

## To another range

You want the area from $`a`$ to $`b`$. Its middle is $`m = \frac{a + b}{2}`$, and half its length is $`r = \frac{b - a}{2}`$. Then

- each place $`p`$ moves to $`m + r \cdot p`$
- at the end, you multiply by $`r`$

For $`e^x`$ from 0 to 1 with two places: $`m = r = 0.5`$, so the places are 0.2113 and 0.7887. The heights are 1.2353 and 2.2005.

```math
0.5 \cdot (1.2353 + 2.2005) = 1.7179
```

The true area is $`e - 1 \approx 1.71828`$. The error is 0.0004. Simpson with three heights is off by 0.0006.

## How fast it gets better

For $`e^{-x^2}`$ from 0 to 1, with the same number of heights each time:

| Heights | Trapezoids | Simpson | Gauss |
|---|---|---|---|
| 3 | $`0.016`$ | $`0.00036`$ | $`0.0000096`$ |
| 5 | $`0.0038`$ | $`0.000031`$ | $`0.000000006`$ |

If a function is smooth and slow to work out, Gauss is hard to beat.

## When you can't use it

- If you have a **table**, the places are given. Nobody measured at 0.2113.
- If you want more digits, all places change. Old heights are lost, but Romberg can use them again.
- If the curve has a **corner** or a wall, the magic is gone.

> [!PITFALL]
> Don't forget to multiply by half of the length at the end. For the range from 0 to 1, that's 0.5.

> [!TIP]
> `gaussarea(e^x, 0, 1, 2)` ([try it](/math#gaussarea%28e%5Ex%2C%200%2C%201%2C%202%29)) does all the steps, and `gausspoints(3)` ([try it](/math#gausspoints%283%29)) shows the places and how much they count.

## Practice

1. What does Gauss with two places say for $`x^2`$ from $`-1`$ to 1? Write a fraction.
2. And for $`3x^2 + 5x`$?
3. What does it say for $`x^4`$? Write a fraction.
4. The range is from 2 to 8. What's half of its length?
5. Where does the place 0 move to?
6. You use one place for $`x^2`$ from 0 to 6. What's the result?
7. Up to which degree is Gauss with 5 places exact?
8. How many places do you need to be exact for $`x^7`$?
9. What do the weights $`\frac{5}{9}`$, $`\frac{8}{9}`$ and $`\frac{5}{9}`$ add up to?

:::solution Answers
1. $`\frac{2}{3}`$. $`\frac{1}{3} + \frac{1}{3}`$
2. $`2`$. $`x`$ cancels, and $`x^2`$ gives $`3 \cdot \frac{2}{3}`$.
3. $`\frac{2}{9}`$. $`\frac{1}{9} + \frac{1}{9}`$. The true area is $`\frac{2}{5}`$.
4. $`3`$. $`\frac{8 - 2}{2}`$
5. $`5`$. To the middle
6. $`54`$. $`3 \cdot 2 \cdot 3^2`$. The true area is 72.
7. $`9`$. $`2 \cdot 5 - 1`$
8. $`4`$. $`2 \cdot 4 - 1 = 7`$
9. $`2`$. That's the length of the range.
:::

## Self-check

> [!CHECK]
> - Why does each place give you two choices?
> - Why do the weights always add up to 2?
> - Why is Gauss of no use for a table of measurements?

## Checkpoint

Gauss's places are the same for every function. But some curves are lazy almost everywhere and wild in one spot. Shouldn't you look more often there? [NM59](/tracks/numerical-methods/nm59-work-where-its-hard).

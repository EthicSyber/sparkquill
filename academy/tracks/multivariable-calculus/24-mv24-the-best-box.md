---
title: "MV24: The best box"
group: "Unit 2: Peaks and valleys"
summary: Turn a question from real life into a valley, step by step.
---
## What you'll learn

- how to build a function from a question in words
- how to use a rule to save a letter
- how to check that the answer makes sense

## An open box

A box without a lid should hold 32 liters, which is 32 dm³. How do you build it with as little cardboard as possible?

**1. Name things.** The bottom is $`x`$ by $`y`$, the height is $`h`$, all in dm.

**2. What should be small?** The area: the bottom, and two pairs of walls:

```math
A = xy + 2xh + 2yh
```

**3. What's the rule?** The volume is $`xyh = 32`$.

**4. Save a letter.** $`h = \frac{32}{xy}`$. Put it in:

```math
A(x, y) = xy + \frac{64}{y} + \frac{64}{x}
```

**5. Find the level places.**

```math
A_x = y - \frac{64}{x^2} = 0 \qquad A_y = x - \frac{64}{y^2} = 0
```

The first one says $`y = \frac{64}{x^2}`$. In the second one:

```math
x = \frac{64 x^4}{64^2} = \frac{x^4}{64} \quad\Rightarrow\quad x^3 = 64 \quad\Rightarrow\quad x = 4
```

($`x = 0`$ is no box.) Then $`y = 4`$ and $`h = \frac{32}{16} = 2`$.

**6. Is it a valley?** $`A_{xx} = \frac{128}{x^3} = 2`$, $`A_{yy} = 2`$ and $`A_{xy} = 1`$. So $`D = 4 - 1 = 3 > 0`$: yes.

```graph
alt: An open box with a square bottom, twice as wide as it's high.
view: 55, 25
x: -4.8..3.8
y: -3.5..3.0
polygon (0, 0, 0) (4, 0, 0) (4, 4, 0) (0, 4, 0)
polygon (0, 0, 0) (0, 4, 0) (0, 4, 2) (0, 0, 2)
polygon (0, 0, 0) (4, 0, 0) (4, 0, 2) (0, 0, 2)
segment (4, 4, 0) (4, 4, 2)
segment (4, 0, 2) (4, 4, 2)
segment (0, 4, 2) (4, 4, 2)
text (4.4, 2, 0) "x = 4"
text (2, 4.7, 0) "y = 4"
text (4, 4.5, 1) "h = 2"
```

**7. Does it make sense?** The box is as wide as it's deep, and half as high. The area is $`16 + 16 + 16 = 48`$ dm². The bottom, the walls left and right, and the walls front and back all need the same amount. That's typical for a best solution: everything is in balance.

> [!NOTE]
> Why half as high? Think of two such boxes, one turned upside down on the other. Together they are a cube, and a cube is the best closed box.

> [!PITFALL]
> Use the rule **before** you take derivatives. If you treat $`x`$, $`y`$ and $`h`$ as three free letters, the best answer is a box with no cardboard at all. It just doesn't hold any water.

## Largest instead of smallest

The same steps work for profit. A baker sells $`x`$ breads and $`y`$ cakes per hour. More of them means lower prices, so the profit is

```math
P = 20x + 16y - x^2 - xy - y^2
```

$`P_x = 20 - 2x - y = 0`$ and $`P_y = 16 - x - 2y = 0`$ give $`x = 8`$ and $`y = 4`$. $`D = 4 - 1 = 3`$, and $`P_{xx} = -2`$: a peak.

> [!TIP]
> `critical(x*y + 64/x + 64/y)` ([try it](/math#critical%28x%2Ay%20%2B%2064%2Fx%20%2B%2064%2Fy%29)) finds the box, and `critical(20x + 16y - x^2 - x*y - y^2)` ([try it](/math#critical%2820x%20%2B%2016y%20-%20x%5E2%20-%20x%2Ay%20-%20y%5E2%29)) the bakery.

## Practice

1. Three positive numbers have the sum 12, and their product should be as large as possible. How large is each of them?
2. How large is the product?
3. A **closed** box should hold 27 dm³ with the smallest area. How long is each side?
4. How large is its area?
5. An **open** box should hold 108 dm³ with the smallest area. How long is a side of the bottom?
6. How high is it?
7. How large is its area?
8. How much profit does the baker from the lesson make per hour?
9. $`P = 10x + 12y - x^2 - y^2`$. How large is the largest value?

:::solution Answers
1. $`4`$. All three are the same.
2. $`64`$
3. $`3`$. A cube
4. $`54`$. $`6 \cdot 9`$ dm²
5. $`6`$. $`A = xy + \frac{216}{x} + \frac{216}{y}`$ gives $`x^3 = 216`$.
6. $`3`$. $`\frac{108}{36}`$, half as high as it's wide
7. $`108`$. $`36 + 4 \cdot 18`$ dm²
8. $`112`$. $`160 + 64 - 64 - 32 - 16`$
9. $`61`$. At $`(5, 6)`$: $`25 + 36`$
:::

## Self-check

> [!CHECK]
> - Which two formulas do you need for a question with a rule?
> - What happens if you forget the rule?
> - Which quick checks tell you that an answer makes sense?

## Checkpoint

Until now, the letters could be any size. But a farm ends at its fence, and nobody bakes a negative number of cakes. What if the best place lies outside of what's allowed? [MV25](/tracks/multivariable-calculus/mv25-inside-the-fence).

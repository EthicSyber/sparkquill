---
title: "AT37: x in the exponent"
group: "Unit 4: Exponentials and logarithms"
summary: In an exponential function, every step to the right multiplies the height by the same number.
---
## What you'll learn

- what the graph of $`y = a \cdot b^x`$ looks like
- why it never reaches zero
- how to move it, and what happens to its range

## From points to a curve

In [AL37](/tracks/algebra/al37-growth-and-decay), $`2^x`$ counted steps: after 1 hour, after 2 hours. But you know what $`2^{1/2}`$ is ([AL36](/tracks/algebra/al36-roots-as-exponents)), and $`2^{-3}`$, and so $`2^x`$ has a value for **every** fraction $`x`$. The gaps between the fractions close up as well, and the points become a smooth curve. That's an **exponential function**:

```math
f(x) = a \cdot b^x
```

The base $`b`$ is positive and not 1. With a negative base, $`b^{1/2}`$ would be no real number, and 1 to any power is just 1.

```graph
alt: The curves y = 2 to the power of x, which rises, and y = one half to the power of x, which falls. They are mirror images in the y-axis, they cross at height 1, and both get close to the x-axis on one side.
x: -5..5
y: -1..9
xstep: 1
ystep: 1
y = 2^x
y = 0.5^x
text (3.3, 7.3) "2^x"
text (-2.1, 7.3) "0.5^x"
point (0, 1)
```

What you can read off:

- **At 0**, the height is $`a`$, because $`b^0 = 1`$.
- **One step to the right** multiplies the height by $`b`$. One step to the left divides by it.
- For $`b > 1`$ the curve rises, for $`0 < b < 1`$ it falls.
- The height is **never 0** and never negative, if $`a`$ is positive. Half of something is always something.

So the domain is all real numbers, the range is $`y > 0`$, and the x-axis is a horizontal asymptote. This time only on **one** side: on the other, the curve leaves every line behind.

## Two ways to write a fall

$`0.5^x`$ and $`2^{-x}`$ are the same function:

```math
0.5^x = \left(\frac{1}{2}\right)^x = 2^{-x}
```

And $`f(-x)`$ is the mirror image in the y-axis ([AT6](/tracks/algebra-2/at06-flip-and-stretch)). That's why the two curves in the picture are mirror images.

## Move it

Slides work as for every graph ([AT5](/tracks/algebra-2/at05-slide-a-graph)). $`y = 2^x - 3`$ is 3 lower, so its asymptote is 3 lower, too: $`y = -3`$. Its range is $`y > -3`$, and now it can cut the x-axis.

A slide to the **side** has a surprise in it:

```math
2^{x + 3} = 2^x \cdot 2^3 = 8 \cdot 2^x
```

Three steps to the left are the same as 8 times as high. An exponential function can't tell the two apart.

> [!PITFALL]
> $`3 \cdot 2^x`$ isn't $`6^x`$. The power comes first, then the 3. For $`x = 2`$, one is 12, and the other is 36.

## Find the rule

Two numbers decide the function: the height at 0, and the factor. *A curve $`y = a \cdot b^x`$ goes through $`(0, 5)`$ and $`(1, 15)`$.* The start is $`a = 5`$. One step makes 15 out of 5, so $`b = 3`$. The rule is $`y = 5 \cdot 3^x`$.

## Practice

1. Let $`f(x) = 3 \cdot 2^x`$. What is $`f(4)`$?
2. Let $`f(x) = 3 \cdot 2^x`$. What is $`f(-2)`$?
3. Does $`y = 5 \cdot 0.8^x`$ rise or fall?
4. Which horizontal asymptote does $`y = 2^x - 3`$ have?
5. Which heights does $`y = 4 \cdot 3^x + 1`$ reach?
6. A curve $`y = a \cdot b^x`$ goes through $`(0, 5)`$ and $`(1, 20)`$. Find its rule.
7. A curve $`y = a \cdot b^x`$ falls through $`(0, 80)`$ and $`(2, 20)`$. Find its rule.
8. Write $`2^{x + 4}`$ as a number times $`2^x`$.
9. Write $`(1/3)^x`$ as a power of 3.
10. Where does $`y = 2^x - 8`$ cut the x-axis?

:::solution Answers
1. $`48`$
2. $`\dfrac{3}{4}`$
3. It falls, because the base 0.8 is below 1.
4. $`y = -3`$
5. $`y > 1`$
6. $`y = 5 \cdot 4^x`$
7. $`y = 80 \cdot 0.5^x`$. Two steps make a quarter of it, so one step makes half.
8. $`16 \cdot 2^x`$
9. $`3^{-x}`$
10. $`x = 3`$
:::

## Self-check

> [!CHECK]
> - What do $`a`$ and $`b`$ tell you about the graph?
> - Why does the curve have an asymptote on only one side?
> - Why is the range of $`y = 2^x + 5`$ not all real numbers?

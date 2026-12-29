---
title: "NM10: Small ones first"
group: "Unit 1: Rounding and errors"
summary: A million small errors in one sum, and two simple ways to keep them down.
---
## What you'll learn

- how errors pile up in a long sum
- why you add small numbers first
- how to catch what gets lost, and put it back

## A long sum

Add 1000, and then 0.4 again and again, five times. The true sum is 1002. The machine with 4 digits says:

```math
1000 + 0.4 = 1000.4 \to 1000
```

And that happens five times. It could happen a million times, and the sum would still be 1000. Each single step is rounded correctly, and all the small numbers are gone.

## First trick: small ones first

Turn the order around:

```math
0.4 + 0.4 + 0.4 + 0.4 + 0.4 = 2
```

```math
1000 + 2 = 1002
```

Perfect. As long as the sum is small, small numbers still count.

> **Add from small to large.**

There's a famous example, $`1 + \frac{1}{2} + \frac{1}{3} + \frac{1}{4} + \dots`$ In [CA61](/tracks/calculus/ca61-the-terms-have-to-vanish), you've seen that this sum grows without end. On a computer with 32 bits, it doesn't. At about 15.4, the terms get so small that they don't change the sum anymore, and it stands still forever.

## Second trick: catch what falls off

Sorting costs time, and sometimes you don't know the numbers in advance. In 1965, William Kahan found a trick that needs neither. You carry a small bag with you. Whatever gets lost in one step goes into the bag, and it's added to the next number.

With 1000 and three times 0.4:

| Step | Next number, with the bag | Exact sum | New sum | In the bag |
|---|---|---|---|---|
| 1 | 0.4 | 1000.4 | 1000 | 0.4 |
| 2 | 0.4 + 0.4 = 0.8 | 1000.8 | 1001 | -0.2 |
| 3 | 0.4 - 0.2 = 0.2 | 1001.2 | 1001 | 0.2 |

At the end, the machine says 1001. The true sum is 1001.2, and it can't be stored any better with four digits. What's still in the bag even tells you the rest.

How does the machine know what got lost? It subtracts: new sum minus old sum, minus the number it wanted to add. Here, cancellation is a friend. It leaves exactly the digits that fell off.

> [!PITFALL]
> For a program that tries to be clever, $`(s + x) - s - x`$ is just 0, and it might "simplify" the trick away. In languages like C, you have to forbid that.

## Third trick: use what's there

Python has `math.fsum`, a sum that rounds only once at the very end:

```python
>>> sum([0.1] * 10)
0.9999999999999999
>>> math.fsum([0.1] * 10)
1.0
```

Since Python 3.12, the normal `sum` has a bag as well, and gives 1.0.

> [!TIP]
> `addup([1000, 0.4, 0.4, 0.4], 4)` ([try it](/math#addup%28%5B1000%2C%200.4%2C%200.4%2C%200.4%5D%2C%204%29)) compares the given order, small to large and the correction.

## Practice

The machine keeps 3 significant digits. The numbers are 100, 0.3, 0.3 and 0.3.

1. What's the true sum?
2. What does the machine get from left to right?
3. What does it get if it starts with the small ones?
4. With a bag: after the first step, what's in the bag?
5. What's the second number, with the bag?
6. After the second step, the sum is 101. What's in the bag now?
7. A counter adds 0.1 a thousand times, and it's off by 0.0001 each time, always in the same direction. How far off is the end?
8. If the errors go up and down by chance, about how large is the end error after 100 steps: 100 times one error, or 10 times?
9. Which numbers should you add first?

:::solution Answers
1. $`100.9`$. $`100 + 3 \cdot 0.3`$
2. $`100`$. Each time, 100.3 is rounded to 100.
3. $`101`$. $`100 + 0.9 = 100.9 \to 101`$
4. $`0.3`$. All of it got lost.
5. $`0.6`$. $`0.3 + 0.3`$
6. $`-0.4`$. $`100.6 - 101`$
7. $`0.1`$. $`1000 \cdot 0.0001`$
8. $`10`$ times. Chance errors grow only with the square root of the number of steps.
9. The small ones. They still count as long as the sum is small.
:::

## Self-check

> [!CHECK]
> - Why can a million small numbers get lost?
> - What's in Kahan's bag?
> - Which tool of Python rounds only once?

## Checkpoint

So far, the way you calculate was to blame. But some questions are touchy all by themselves, and no trick helps. [NM11](/tracks/numerical-methods/nm11-touchy-questions).

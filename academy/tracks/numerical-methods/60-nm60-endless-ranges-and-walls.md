---
title: "NM60: Endless ranges and walls"
group: "Unit 4: Slopes and areas from numbers"
summary: A new letter turns a hard area into an easy one.
---
## What you'll learn

- what to do at a corner
- how a new letter takes away a wall
- how to handle a range without an end

## Three kinds of trouble

All the rules like smooth curves on short ranges. In [CA51](/tracks/calculus/ca51-all-the-way-to-infinity), you've seen shapes that go on forever and still have a finite area. A computer has to work with them, too.

## A corner: cut there

$`\sqrt{x^2}`$ from $`-1`$ to 2 has a corner at 0. Gauss with three places gives 2.603 instead of 2.5. But cut the range at 0, and you have two straight lines. Each part is exact with a **single** strip: $`0.5 + 2 = 2.5`$.

That's always the first thing to try: **cut the range where something happens.**

## A wall: take a new letter

The area below $`\frac{1}{\sqrt{x}}`$ from 0 to 1 is 2. But the curve has no height at 0. The midpoint rule doesn't look there, so it gives you something:

| Strips | Middles | Error |
|---|---|---|
| 1 | $`1.414`$ | $`0.586`$ |
| 10 | $`1.809`$ | $`0.191`$ |
| 100 | $`1.940`$ | $`0.060`$ |

A hundred times the work leaves a tenth of the error. That's awful. Now use a new letter, as in [CA38](/tracks/calculus/ca38-gears-in-reverse): $`x = u^2`$, so $`dx = 2u\,du`$.

```math
\int_0^1 \frac{1}{\sqrt{x}}\,dx = \int_0^1 \frac{1}{u} \cdot 2u\,du = \int_0^1 2\,du
```

The wall is gone. It's a flat line, and every rule is exact.

```graph
alt: The curve y = 1/sqrt(x) from 0 to 1, which goes up without an end near 0.
title: Before: a wall at 0
x: -0.15..1.25
y: -0.4..4.4
xstep: 0.5
ystep: 1
y = 1/sqrt(x) for x in 0.055..1
dashed segment (1, 0) (1, 1)
hollow point (0.25, 2)
hollow point (1, 1)
```

```graph
alt: The flat line y = 2 from 0 to 1, a rectangle with the area 2.
title: After: the same area, as a rectangle
x: -0.15..1.25
y: -0.4..4.4
xstep: 0.5
ystep: 1
polygon (0, 0) (1, 0) (1, 2) (0, 2)
hollow point (0.5, 2)
hollow point (1, 2)
```

Here, you could've found the area by hand. But the trick also works where you can't. $`\frac{\cos x}{\sqrt{x}}`$ turns into $`2\cos(u^2)`$, and that's as smooth as you can wish for.

## No end: fold it up

How large is the area below $`\frac{1}{1 + x^2}`$ from 1 to infinity? Take $`x = \frac{1}{u}`$. If $`x`$ goes from 1 to infinity, $`u`$ goes from 1 to 0. With $`dx = -\frac{1}{u^2}\,du`$, you get

```math
\int_1^{\infty} \frac{1}{1 + x^2}\,dx = \int_0^1 \frac{1}{u^2 + 1}\,du
```

An endless range has become a short one. Three strips with middles give 0.7877. The true area is $`\frac{\pi}{4} \approx 0.7854`$.

## Or cut off the tail

Some curves fall so fast that the rest doesn't matter. For $`e^{-x}`$, everything after 10 has the area $`e^{-10}`$, and that's less than 0.00005. For $`e^{-x^2}`$, you can stop at 5: what's left is smaller than $`10^{-11}`$.

Then you have **two** errors: the one from cutting and the one from the rule. There's no point in making one of them tiny if the other one is large.

Be careful with slow curves. After 100, $`\frac{1}{x^2}`$ still has the area 0.01. There, fold it up instead.

> [!PITFALL]
> Not every endless shape has an area. $`\frac{1}{x}`$ from 1 to infinity has none. A program still gives you some number, and it grows with the range. Check first that the area exists.

> [!TIP]
> `middles(1/sqrt(x), 0, 1, 100)` ([try it](/math#middles%281%2Fsqrt%28x%29%2C%200%2C%201%2C%20100%29)) shows how slow the plain way is. Then try `middles(2cos(x^2), 0, 1, 10)` ([try it](/math#middles%282cos%28x%5E2%29%2C%200%2C%201%2C%2010%29)).

## Practice

1. What does the midpoint rule with 1 strip say for $`\frac{1}{\sqrt{x}}`$ from 0 to 4? Its true area is 4. Round to 2 decimals.
2. $`x = u^2`$ and $`x`$ goes from 0 to 9. Up to which number does $`u`$ go?
3. What does $`\frac{3}{\sqrt{x}}\,dx`$ become with $`x = u^2`$? Write the number before $`du`$.
4. How large is the area below $`\frac{1}{x^2}`$ from 50 to infinity?
5. $`x = \frac{1}{u}`$, and $`x`$ goes from 4 to infinity. Up to which number does $`u`$ go, starting at 0? Write a decimal.
6. What does $`\frac{1}{x^3}\,dx`$ become with $`x = \frac{1}{u}`$, without the sign? Write a term with $`u`$, and leave out $`du`$.
7. A curve is $`x`$ from 0 to 1 and $`3 - 2x`$ from 1 to 1.5. Where do you cut?
8. How large is its whole area? Write a decimal.
9. The area below $`e^{-x}`$ after 5 is $`e^{-5}`$. Is that less than 0.01?

:::solution Answers
1. $`2.83`$. $`\frac{4}{\sqrt{2}}`$
2. $`3`$.
3. $`6`$. $`\frac{3}{u} \cdot 2u`$
4. $`0.02`$. $`\frac{1}{50}`$
5. $`0.25`$. $`\frac{1}{4}`$
6. $`u`$. $`u^3 \cdot \frac{1}{u^2}`$
7. At 1. That's where the corner is.
8. $`0.75`$. $`0.5 + 0.25`$
9. Yes. It's about 0.0067.
:::

## Self-check

> [!CHECK]
> - What's the first thing to try at a corner?
> - What does the factor $`2u`$ do to the wall?
> - When can you simply cut off the tail, and when not?

## Checkpoint

You can handle one letter now, even with walls and without an end. But a volume has two or three letters, and a problem in physics or finance can have hundreds. Then something strange happens. [NM61](/tracks/numerical-methods/nm61-too-many-corners).

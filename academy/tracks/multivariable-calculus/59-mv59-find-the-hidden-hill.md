---
title: "MV59: Find the hidden hill"
group: "Unit 4: Curves and vector fields"
summary: From the arrows back to the function: integrate, compare, and fill in what's missing.
---
## What you'll learn

- how to find a potential in two steps
- how to do it with three letters
- how to use it for an integral

## Two steps

The field $`(2xy, x^2 + 3)`$ passes the test: both cross derivatives are $`2x`$. So there's a function $`f`$ with

```math
f_x = 2xy \qquad f_y = x^2 + 3
```

**Step 1.** Undo the first one: integrate for $`x`$, with $`y`$ as a number. That's $`x^2 y`$. But what about the constant? Anything without an $`x`$ disappears if you take the derivative for $`x`$. So the "constant" may have $`y`$ in it:

```math
f = x^2 y + g(y)
```

**Step 2.** Use the second one. The derivative for $`y`$ is $`x^2 + g'(y)`$, and it has to be $`x^2 + 3`$. So $`g'(y) = 3`$, and $`g(y) = 3y`$:

```math
f = x^2 y + 3y
```

> **Integrate for the first letter. Compare the other derivative, and integrate what's missing.**

Check it, that's quick: take both derivatives, and you're back at the field. You can add any number to $`f`$. A hill on a higher plateau has the same slopes.

```graph
alt: The surface of f = x²y + 3y, drawn three times flatter. It was found from its slopes alone.
title: The hill behind the arrows, three times flatter
slider a = 35 (0..360 step 5)
view: a, 25, 0.5
x: -3.5..3.5
y: -3.8..3.8
surface x^2*y/3 + y for x in -2..2, y in -2..2
axes 3
```

## Three letters

The same with one more step. $`\vec{F} = (2x, z, y + 1)`$:

1. Integrate $`2x`$ for $`x`$: $`f = x^2 + g(y, z)`$.
2. The derivative for $`y`$ has to be $`z`$: so $`f = x^2 + yz + h(z)`$.
3. The derivative for $`z`$ is $`y + h'(z)`$, and it has to be $`y + 1`$: so $`f = x^2 + yz + z`$.

## If it doesn't work

Try it with $`(-y, x)`$. Step 1 gives $`-xy + g(y)`$. Its derivative for $`y`$ is $`-x + g'(y)`$, and it has to be $`x`$. Then $`g'(y) = 2x`$. But $`g`$ can't have an $`x`$ in it! That's how you notice, if you skipped the test.

## What it's good for

How much is $`\int_C (2xy, x^2 + 3) \cdot d\vec{r}`$ from $`(0, 0)`$ to $`(1, 2)`$, along any path? With $`f`$, it's one line:

```math
f(1, 2) - f(0, 0) = 2 + 6 = 8
```

> [!PITFALL]
> Don't integrate both parts and add them up. For $`(y, x)`$, that gives $`xy + xy = 2xy`$, twice too much. What's in both only counts once.

> [!TIP]
> `potential((2x*y, x^2 + 3))` ([try it](/math#potential%28%282x%2Ay%2C%20x%5E2%20%2B%203%29%29)) shows both steps, and `potential((2x, z, y + 1))` ([try it](/math#potential%28%282x%2C%20z%2C%20y%20%2B%201%29%29)) all three.

## Practice

Find $`f`$, with $`f = 0`$ at the origin.

1. $`\nabla f = (2x, 2y)`$
2. $`\nabla f = (y, x)`$
3. $`\nabla f = (3x^2 y^2, 2x^3 y)`$
4. $`\nabla f = (y, x + 4y)`$
5. $`\nabla f = (y\cos x, \sin x)`$
6. $`\nabla f = (yz, xz, xy)`$
7. $`\nabla f = (1, 2y, 3z^2)`$

And use it:

8. $`\int_C (y, x + 4y) \cdot d\vec{r}`$ from $`(0, 0)`$ to $`(3, 1)`$?
9. $`\int_C (yz, xz, xy) \cdot d\vec{r}`$ from $`(1, 1, 1)`$ to $`(2, 3, 4)`$?

:::solution Answers
1. $`x^2 + y^2`$
2. $`xy`$
3. $`x^3 y^2`$. Both derivatives fit right away.
4. $`xy + 2y^2`$. $`g'(y) = 4y`$
5. $`y\sin x`$
6. $`xyz`$
7. $`x + y^2 + z^3`$
8. $`5`$. $`3 \cdot 1 + 2 \cdot 1`$
9. $`23`$. $`24 - 1`$
:::

## Self-check

> [!CHECK]
> - Why can the "constant" have a letter in it?
> - How do you check your result?
> - What happens in step 2 if the field is no gradient?

## Checkpoint

The most famous potential of all is energy. Why can't you build a machine that runs forever? [MV60](/tracks/multivariable-calculus/mv60-energy-stays).

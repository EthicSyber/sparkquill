---
title: "AL35: Simplify and combine roots"
group: "Unit 4: Powers and roots"
summary: A root can be split between factors. Pull out what comes out even, and roots that looked different turn into like terms.
---
## What you'll learn

- how to multiply, divide and split roots
- how to pull a square out of a root
- how to add roots, and get them out from below a fraction line

## A root can be split between factors

$`\sqrt{4 \cdot 9} = \sqrt{36} = 6`$, and $`\sqrt{4} \cdot \sqrt{9} = 2 \cdot 3 = 6`$. That's no accident. Square $`\sqrt{a} \cdot \sqrt{b}`$, and each root is there twice, so you get $`a \cdot b`$. For numbers that aren't negative:

```math
\sqrt{a} \cdot \sqrt{b} = \sqrt{a \cdot b}
```

The same goes for a fraction: $`\sqrt{\frac{9}{16}} = \frac{\sqrt{9}}{\sqrt{16}} = \frac{3}{4}`$.

> [!PITFALL]
> It doesn't work for a **sum**. $`\sqrt{9 + 16} = \sqrt{25} = 5`$, but $`\sqrt{9} + \sqrt{16} = 3 + 4 = 7`$. It's the same trap as $`(x + 3)^2`$.

## Pull out the square

Use the rule backward. Look for the **largest square number** that divides what's under the root, and split it off:

```math
\begin{aligned}
\sqrt{50} &= \sqrt{25 \cdot 2} \\
&= \sqrt{25} \cdot \sqrt{2} \\
&= 5\sqrt{2}
\end{aligned}
```

$`\sqrt{50}`$ and $`5\sqrt{2}`$ are the same number, about 7.071. The second form is called **simplest form**: no square number is left under the root.

If you don't see the largest one, take any and go on:

```math
\begin{aligned}
\sqrt{72} &= \sqrt{4 \cdot 18} \\
&= 2\sqrt{18} \\
&= 2\sqrt{9 \cdot 2} \\
&= 2 \cdot 3\sqrt{2} \\
&= 6\sqrt{2}
\end{aligned}
```

What comes out is **multiplied** by what's already outside.

## Like roots add up

$`3\sqrt{2} + 4\sqrt{2} = 7\sqrt{2}`$, for the same reason as $`3x + 4x = 7x`$. And $`\sqrt{2} + \sqrt{3}`$ stays as it is, like $`x + y`$. So simplify first, then look for like terms:

```math
\begin{aligned}
\sqrt{12} + \sqrt{27} &= 2\sqrt{3} + 3\sqrt{3} \\
&= 5\sqrt{3}
\end{aligned}
```

## Multiply, then simplify

```math
\begin{aligned}
2\sqrt{6} \cdot 5\sqrt{3} &= 2 \cdot 5 \cdot \sqrt{6 \cdot 3} \\
&= 10\sqrt{18} \\
&= 10 \cdot 3\sqrt{2} \\
&= 30\sqrt{2}
\end{aligned}
```

A root times itself is what's inside: $`\sqrt{7} \cdot \sqrt{7} = 7`$. That's the definition.

## No root below the line

$`\frac{6}{\sqrt{3}}`$ is a fine number, but by custom a finished answer has no root in the denominator. Multiply above and below by that root. It's a multiplication by 1, so the value stays:

```math
\begin{aligned}
\frac{6}{\sqrt{3}} &= \frac{6 \cdot \sqrt{3}}{\sqrt{3} \cdot \sqrt{3}} \\
&= \frac{6\sqrt{3}}{3} \\
&= 2\sqrt{3}
\end{aligned}
```

The custom is useful: in this form you can see at once that $`\frac{6}{\sqrt{3}}`$ and $`2\sqrt{3}`$ are like terms.

## Letters under a root

From [AL34](/tracks/algebra/al34-square-roots) you know that $`\sqrt{x^2} = |x|`$. So:

```math
\begin{aligned}
\sqrt{9x^2} &= \sqrt{9} \cdot \sqrt{x^2} \\
&= 3|x|
\end{aligned}
```

If you know that $`x`$ isn't negative, for example because it's a length, you may leave out the bars.

## Practice

Write each one in simplest form.

1. $`\sqrt{18}`$
2. $`\sqrt{75}`$
3. $`3\sqrt{20}`$
4. $`\sqrt{2} \cdot \sqrt{8}`$
5. $`\sqrt{\frac{7}{36}}`$
6. $`5\sqrt{3} - 2\sqrt{3}`$
7. $`\sqrt{8} + \sqrt{50}`$
8. $`2\sqrt{3} \cdot 4\sqrt{6}`$
9. $`\frac{10}{\sqrt{5}}`$
10. $`\sqrt{49x^2}`$

:::solution Answers
1. $`3\sqrt{2}`$, from $`\sqrt{9 \cdot 2}`$.
2. $`5\sqrt{3}`$, from $`\sqrt{25 \cdot 3}`$.
3. $`6\sqrt{5}`$, because $`\sqrt{20} = 2\sqrt{5}`$.
4. $`4`$, the root of 16.
5. $`\frac{\sqrt{7}}{6}`$
6. $`3\sqrt{3}`$
7. $`7\sqrt{2}`$, from $`2\sqrt{2} + 5\sqrt{2}`$.
8. $`24\sqrt{2}`$, from $`8\sqrt{18}`$.
9. $`2\sqrt{5}`$, from $`\frac{10\sqrt{5}}{5}`$.
10. $`7|x|`$
:::

## Self-check

> [!CHECK]
> - Which square number do you look for in $`\sqrt{48}`$?
> - Why is $`\sqrt{a + b}`$ not $`\sqrt{a} + \sqrt{b}`$? Give two numbers that show it.
> - Why may you multiply above and below by the same root?

## Checkpoint

You can bring any square root into its simplest form. Next: [AL36](/tracks/algebra/al36-roots-as-exponents), where roots turn out to be powers after all.

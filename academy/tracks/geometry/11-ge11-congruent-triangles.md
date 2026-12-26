---
title: "GE11: Congruent triangles"
group: "Unit 2: Congruent triangles"
summary: Two triangles that fit exactly on each other. The order of the letters says which corner lands where.
---
## What you'll learn

- what it means that two triangles are congruent
- how to read which parts match
- how to use it to find sides and angles

## Cut one out

Draw a triangle, cut it out and lay it on another one. If it fits exactly, so that every corner lands on a corner, the two are **congruent**. You may turn it, and you may flip it over.

```graph
alt: Two triangles of the same size and shape. The second one, D E F, is the first one, A B C, turned by a quarter turn. Matching sides have the same number of strokes, and matching angles the same number of arcs.
title: The same triangle, turned
grid: none
x: -1..10
y: -0.9..4.9
point A = (0, 0)
point B = (4, 0)
point C = (1, 3)
polygon A B C
point D = (6, 4)
point E = (6, 0)
point F = (9, 3)
polygon D E F
equal A B
equal D E
equal 2 B C
equal 2 E F
equal 3 A C
equal 3 D F
angle B A C
angle E D F
angle 2 C B A
angle 2 F E D
angle 3 A C B
angle 3 D F E
```

Here $`A`$ lands on $`D`$, $`B`$ on $`E`$, and $`C`$ on $`F`$. In signs:

```math
\triangle ABC \cong \triangle DEF
```

The sign $`\cong`$ means "is congruent to".

## The order says who matches whom

Read the two names letter by letter: first with first, second with second, third with third.

| $`\triangle ABC`$ | $`\triangle DEF`$ |
|---|---|
| $`\angle A`$ | $`\angle D`$ |
| $`\angle B`$ | $`\angle E`$ |
| $`\angle C`$ | $`\angle F`$ |
| $`AB`$ | $`DE`$ |
| $`BC`$ | $`EF`$ |
| $`AC`$ | $`DF`$ |

These are six pairs, and in every pair both parts are equally large. They're called **matching** parts, or corresponding parts.

You don't even need a drawing. From $`\triangle KLM \cong \triangle RST`$ you know that $`LM = ST`$, because those are the second and the third letters.

> [!PITFALL]
> A single triangle can be named in any order. But as soon as you write $`\cong`$, the order is a claim. $`\triangle ABC \cong \triangle DEF`$ and $`\triangle ABC \cong \triangle EDF`$ say different things, and usually only one of them is true.

## Find a missing part

*$`\triangle ABC \cong \triangle DEF`$. $`\angle A`$ is 72° and $`\angle E`$ is 45°. $`AC`$ is 8 long. How large is $`\angle C`$, and how long is $`DF`$?*

$`\angle E`$ matches $`\angle B`$, so $`\angle B`$ is 45° as well. Now you know two angles of the first triangle:

```math
180 - 72 - 45 = 63
```

So $`\angle C`$ is 63°. And $`DF`$ matches $`AC`$, so it's 8 long.

*Again $`\triangle ABC \cong \triangle DEF`$. $`BC`$ is $`4x - 7`$ long, and $`EF`$ is $`2x + 9`$.* Matching sides are equal, and that's your equation:

```math
\begin{aligned}
4x - 7 &= 2x + 9 && \text{subtract } 2x \\
2x - 7 &= 9 && \text{add 7} \\
2x &= 16 && \text{divide by 2} \\
x &= 8
\end{aligned}
```

Both sides are $`4 \cdot 8 - 7 = 25`$ long.

## How much do you have to check?

To be sure that two triangles are congruent, you could compare all six pairs. That's a lot of measuring. Do you really need all of them? If you know two sides and the angle between them, can the third side still be what it likes?

It can't. **Three** well chosen parts are enough, and the next lessons show which ones, and why.

> [!TIP]
> Before you compare two triangles, look for what they share or what must be equal: a side that belongs to both, vertical angles, angles at parallel lines. Often you have two parts before you've read the question to the end.

## Practice

$`\triangle ABC \cong \triangle PQR`$.

1. Which angle matches $`\angle B`$?
2. Which side matches $`PR`$?
3. $`AB`$ is 6 long, $`BC`$ is 9 and $`AC`$ is 11. How long is $`QR`$?
4. $`\angle A`$ is 80°, and $`\angle Q`$ is 35°. How large is $`\angle R`$?
5. $`AC`$ is $`5x`$ long, and $`PR`$ is $`2x + 21`$. How long is $`PR`$?
6. $`\angle C`$ is $`3x + 4`$ and $`\angle R`$ is $`4x - 13`$, in degrees. How large is $`\angle C`$?
7. The sides of $`\triangle ABC`$ are 24 long altogether. How long are those of $`\triangle PQR`$?

Now without that triangle.

8. $`\triangle XYZ \cong \triangle MKL`$. Finish the sentence: $`YX`$ is as long as …
9. Are two triangles congruent if both have a 90° angle and a side of 5?

:::solution Answers
1. $`\angle Q`$. Both are second.
2. $`AC`$, the first and the third letter.
3. 9 long, like $`BC`$.
4. 65°, because $`\angle P`$ is 80° and $`180 - 80 - 35 = 65`$.
5. 35. From $`5x = 2x + 21`$ comes $`x = 7`$, and $`5 \cdot 7 = 35`$.
6. 55°. From $`3x + 4 = 4x - 13`$ comes $`x = 17`$, and $`3 \cdot 17 + 4 = 55`$.
7. 24 too, because all matching sides are equal.
8. $`KM`$. $`Y`$ matches $`K`$, and $`X`$ matches $`M`$.
9. Not always. The other sides can be anything. One can be long and thin, and the other one short.
:::

## Self-check

> [!CHECK]
> - What may you do with a triangle when you test whether it fits?
> - What does the order of the letters tell you?
> - How many pairs of matching parts are there?

## Checkpoint

Next you'll build a triangle from as few pieces as possible, and see that it can only turn out one way: [GE12](/tracks/geometry/ge12-two-sides-and-the-angle-between).

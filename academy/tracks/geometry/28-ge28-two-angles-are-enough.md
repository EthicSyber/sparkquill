---
title: "GE28: Two angles are enough"
group: "Unit 4: Similar shapes"
summary: If two angles of two triangles are equal, the triangles are similar. It's the rule you'll use most.
---
## What you'll learn

- the AA rule
- why it's true
- how to spot similar triangles in a drawing

## The rule

In [GE13](/tracks/geometry/ge13-two-angles-and-a-side) you saw that three equal angles don't make triangles congruent. They fix the **shape**, but not the size. And that's exactly what similar means:

> **AA: if two angles of one triangle equal two angles of another one, the triangles are similar.**

Two are enough, because the third is what's missing from 180°.

## Why

Take $`\triangle ABC`$ and $`\triangle DEF`$ with $`\angle A = \angle D`$ and $`\angle B = \angle E`$. Now make a copy of $`\triangle ABC`$ that's larger or smaller, with the factor $`\frac{DE}{AB}`$.

- The copy has the same angles as $`\triangle ABC`$, so the same as $`\triangle DEF`$ at both places.
- Its side that matches $`AB`$ is now $`AB \cdot \frac{DE}{AB}`$ long, and that's $`DE`$.

Two angles and the side between them are equal, so by ASA the copy is **congruent** to $`\triangle DEF`$. So $`\triangle DEF`$ is a scaled copy of $`\triangle ABC`$, and that's what similar means.

## Three pictures to know

**Two crossing lines between parallels.** The vertical angles are equal, and so are the alternate interior angles.

```graph
alt: Two parallel segments, A B below and D C above. The segments A C and B D cross at M. The angles at A and C are marked as equal, and so are the two at M.
title: An hourglass
grid: none
x: -1..8
y: -0.9..5
point A = (0, 0)
point B = (6.4, 0)
point M = (3.2, 2.5)
point C = (5.12, 4)
point D = (1.28, 4)
segment A B
segment D C
segment A C
segment B D
parallel A B
parallel D C
angle B A M
angle D C M
angle 2 A M B
angle 2 C M D
```

So $`\triangle ABM \sim \triangle CDM`$.

**A line across a triangle, parallel to a side.** The angle at the top belongs to both triangles, and the corresponding angles are equal.

```graph
alt: A triangle A B C. The segment D E runs from side A C to side B C, parallel to A B. The angles at A and D are marked as equal.
title: A small one inside the large one
grid: none
x: -1..8
y: -0.9..5.2
point A = (0, 0)
point B = (7, 0)
point C = (2.4, 4.5)
point D = (0.96, 1.8)
point E = (5.16, 1.8)
polygon A B C
segment D E
parallel A B
parallel D E
angle B A D
angle E D C
```

So $`\triangle ABC \sim \triangle DEC`$.

**Two right triangles that share an angle.** Each has a right angle, and the shared one is the second.

## Use it

*In the hourglass, $`AB`$ is 12, $`CD`$ is 8, and $`AM`$ is 9 long. How long is $`CM`$?* First write down what matches: $`\triangle ABM \sim \triangle CDM`$. So $`AB`$ belongs to $`CD`$, and $`AM`$ to $`CM`$:

```math
\begin{aligned}
\frac{x}{9} &= \frac{8}{12} && \text{multiply by 9} \\
x &= 6
\end{aligned}
```

> [!PITFALL]
> In the hourglass, the triangles are turned. $`A`$ matches $`C`$, not $`D`$. Write the similarity with the letters in the right order **before** you write a proportion, and read the sides off it.

## A proof with it

*Given: $`\angle ACB`$ and $`\angle ADE`$ are right angles, $`D`$ lies on $`AB`$, and $`E`$ on $`AC`$. Prove: $`AD \cdot AB = AE \cdot AC`$.*

```graph
alt: A triangle A B C with a right angle at C. D lies on A B, and E on A C. The segment D E makes a right angle with A B at D.
grid: none
x: -1..8.6
y: -0.9..4.8
point A = (0, 0)
point B = (7.4, 0)
point C = (5, sqrt(12))
point D = (3, 0)
point E = (3, 0.6*sqrt(12))
segment A B
segment B C
segment A C
segment D E
angle A D E
angle A C B
```

| Step | Reason |
|---|---|
| 1. $`\angle ADE = \angle ACB`$ | both are right angles |
| 2. $`\angle DAE = \angle CAB`$ | it's the same angle |
| 3. $`\triangle ADE \sim \triangle ACB`$ | AA |
| 4. $`\frac{AD}{AC} = \frac{AE}{AB}`$ | matching sides |
| 5. $`AD \cdot AB = AE \cdot AC`$ | cross multiply |

> [!TIP]
> When a proof asks for a **product** of lengths, look for two similar triangles. The product comes from a proportion.

## Practice

1. A triangle has angles of 40° and 75°, another one 75° and 65°. Are they similar?
2. A triangle has angles of 30° and 80°, another one 80° and 60°. Are they similar?
3. Two right triangles each have an angle of 28°. Are they similar?
4. Are all isosceles triangles similar?
5. In the hourglass, $`AB`$ is 15, $`CD`$ is 6, and $`BM`$ is 10. How long is $`DM`$?
6. In the hourglass, $`AM`$ is 8, $`CM`$ is 6, and $`CD`$ is 9. How long is $`AB`$?
7. In the second picture, $`AB`$ is 20, $`DE`$ is 12, and $`CD`$ is 9. How long is $`CA`$?
8. In the last drawing, $`AD`$ is 6, $`AC`$ is 12, and $`AE`$ is 8. How long is $`AB`$?

:::solution Answers
1. Yes. The first one's third angle is $`180 - 40 - 75 = 65`$, so both have 40°, 65° and 75°.
2. No. The first one has 30°, 70° and 80°, the second one 40°, 60° and 80°.
3. Yes. 28° and the right angle are two equal angles.
4. No. They can be narrow or wide. But two with the same angle at the top are.
5. 4. From $`\frac{x}{10} = \frac{6}{15}`$ comes $`x = 4`$.
6. 12. From $`\frac{x}{9} = \frac{8}{6}`$ comes $`x = 12`$.
7. 15. From $`\frac{x}{9} = \frac{20}{12}`$ comes $`x = 15`$.
8. 16. From $`6x = 8 \cdot 12`$ comes $`x = 16`$.
:::

## Self-check

> [!CHECK]
> - Why are two angles enough?
> - Where are the equal angles in an hourglass?
> - What do you write down before the proportion?

## Checkpoint

Sometimes you know sides instead of angles. There's a rule for that, too: [GE29](/tracks/geometry/ge29-similar-by-their-sides).

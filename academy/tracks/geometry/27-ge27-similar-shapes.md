---
title: "GE27: Similar shapes"
group: "Unit 4: Similar shapes"
summary: The same shape in another size: angles stay, and every length grows by the same factor.
---
## What you'll learn

- what "similar" means
- what the scale factor is, and how to find it
- how to find missing sides

## Make it larger

Zoom into a picture. Everything gets longer, but nothing gets crooked. A right angle stays a right angle, and a side that was twice as long as another one still is.

```graph
alt: A triangle and a copy of it that a slider makes larger or smaller. All angles stay the same, and all sides change by the same factor.
grid: none
x: -1..11
y: -1..6.4
slider k = 1.5 (0.5..2 step 0.25)
point A = (0, 0)
point B = (3, 0)
point C = (1, 2.4)
polygon A B C
point D = (4.4, 0)
point E = (4.4 + 3*k, 0)
point F = (4.4 + k, 2.4*k)
polygon D E F
show "DE / AB" = dist(D, E)/dist(A, B)
show "EF / BC" = dist(E, F)/dist(B, C)
show "Angle A" = angle(B, A, C)
show "Angle D" = angle(E, D, F)
```

> **Two shapes are similar when their matching angles are equal, and their matching sides all have the same ratio.** That ratio is the **scale factor**.

The sign is $`\sim`$. In $`\triangle ABC \sim \triangle DEF`$, the order of the letters tells you what matches, as with congruent triangles: $`A`$ with $`D`$, $`B`$ with $`E`$, $`C`$ with $`F`$.

```math
\frac{DE}{AB} = \frac{EF}{BC} = \frac{DF}{AC}
```

Congruent shapes are similar, too. Their scale factor is 1.

## Both parts count

> [!PITFALL]
> For shapes with four sides or more, equal angles aren't enough, and neither are equal ratios. A square and a long rectangle both have four right angles, but they aren't similar. A square and a rhombus have sides in the same ratio, but different angles.

For triangles it's easier. That's the next lesson.

## Find the factor, then the sides

*$`\triangle ABC \sim \triangle DEF`$. $`AB`$ is 6, $`BC`$ is 9, $`AC`$ is 12, and $`DE`$ is 10 long. How long are the others?*

```graph
alt: Two similar triangles. The first has the sides A B = 6, B C = 9 and A C = 12. In the second, D E = 10 is known, and the other two sides are unknown.
title: The same shape, another size
grid: none
x: -0.6..16.4
y: -1.2..4.4
point A = (0, 0)
point C = (5.6, 0)
point B = (1.925, 2.033)
polygon A B C
point D = (6.4, 0)
point F = (6.4 + 5.6*5/3, 0)
point E = (6.4 + 1.925*5/3, 2.033*5/3)
polygon D E F
text (0.5, 1.4) "6"
text (4.2, 1.4) "9"
text (2.8, -0.5) "12"
text (7.4, 2.1) "10"
text (13.4, 2.1) "?"
text (11, -0.5) "?"
```

$`AB`$ and $`DE`$ match, so the scale factor from the first triangle to the second is

```math
\frac{10}{6} = \frac{5}{3}
```

Multiply every side by it:

```math
\begin{aligned}
9 \cdot \frac{5}{3} &= 15 \\
12 \cdot \frac{5}{3} &= 20
\end{aligned}
```

$`EF`$ is 15 long, and $`DF`$ is 20. To go back from the second triangle to the first, **divide** by the factor, or multiply by $`\frac{3}{5}`$.

You can also write a proportion and skip the factor:

```math
\begin{aligned}
\frac{x}{9} &= \frac{10}{6} && \text{multiply by 9} \\
x &= 15
\end{aligned}
```

> [!TIP]
> A factor larger than 1 makes things larger, one between 0 and 1 makes them smaller. Look at your result: does the larger triangle have the longer sides?

## Maps and models

A map with the scale $`1 : 50000`$ is similar to the land. 1 cm on the map is 50,000 cm outside, and that's 500 m. *Two villages are 7 cm apart on the map:*

```math
7 \cdot 500 = 3500
```

They're 3500 m apart, or 3.5 km. A floor plan, a model train and a photo work the same way.

## Practice

$`\triangle ABC \sim \triangle DEF`$ in the first five.

1. Which angle is as large as $`\angle F`$?
2. $`AB`$ is 4, and $`DE`$ is 12. What's the scale factor from $`\triangle ABC`$ to $`\triangle DEF`$?
3. The factor is 2.5, and $`BC`$ is 8. How long is $`EF`$?
4. $`AB`$ is 10, $`DE`$ is 4, and $`AC`$ is 15. How long is $`DF`$?
5. $`AB`$ is 9, $`BC`$ is 12, $`DE`$ is 15. How long is $`EF`$?
6. A photo is 10 cm wide and 15 cm high. A print of it is 24 cm wide. How high is it?
7. On a map with the scale $`1 : 25000`$, a trail is 18 cm long. How many meters is that?
8. A rectangle is 4 by 6, another one 6 by 8. Are they similar?
9. Are any two squares similar? Any two equilateral triangles?

:::solution Answers
1. $`\angle C`$. Both stand in the third place.
2. 3, because $`12 \div 4 = 3`$.
3. 20, because $`8 \cdot 2.5 = 20`$.
4. 6. From $`\frac{x}{15} = \frac{4}{10}`$ comes $`x = 6`$.
5. 20. From $`\frac{x}{12} = \frac{15}{9}`$ comes $`x = 20`$.
6. 36. From $`\frac{x}{15} = \frac{24}{10}`$ comes $`x = 36`$, in centimeters.
7. 4500, because 1 cm is 250 m outside, and $`18 \cdot 250 = 4500`$.
8. No. $`6 \div 4 = 1.5`$, but $`8 \div 6`$ is about 1.33. The ratios differ, even though both sides grew by 2.
9. Yes, both. The angles are always the same, and all sides of a shape are equal, so there's only one ratio.
:::

## Self-check

> [!CHECK]
> - What stays the same in similar shapes, and what changes?
> - How do you find the scale factor?
> - Why isn't it similar when you make every side 2 longer?

## Checkpoint

Checking three angles and three ratios is a lot of work. Two angles do: [GE28](/tracks/geometry/ge28-two-angles-are-enough).

---
title: "GE32: Twice as large, four times the paint"
group: "Unit 4: Similar shapes"
summary: What happens to area and volume when lengths grow, and why giants can't exist.
---
## What you'll learn

- how the distance around a shape grows
- why area grows with the square of the scale factor
- what volume does

## Around it

The **perimeter** of a shape is the length of its edge, all sides together. If every side is $`k`$ times as long, so is the sum:

```math
k \cdot a + k \cdot b + k \cdot c = k(a + b + c)
```

> **The perimeter grows by the scale factor $`k`$**, like every length.

## Area

The **area** of a shape tells you how much surface it covers: how many squares with sides of 1 fit into it. Make a square twice as large. How many of the small ones fit into the large one?

```graph
alt: Three squares side by side with sides of 1, 2 and 3. The second is divided into 4 small squares, and the third into 9.
title: 1, 4 and 9
grid: none
x: -0.6..8.6
y: -0.7..3.6
polygon (0, 0) (1, 0) (1, 1) (0, 1)
polygon (2, 0) (4, 0) (4, 2) (2, 2)
segment (3, 0) (3, 2)
segment (2, 1) (4, 1)
polygon (5, 0) (8, 0) (8, 3) (5, 3)
segment (6, 0) (6, 3)
segment (7, 0) (7, 3)
segment (5, 1) (8, 1)
segment (5, 2) (8, 2)
```

Twice as long **and** twice as wide, so it's $`2 \cdot 2 = 4`$ times as much.

And for shapes that aren't squares? Cover them with tiny squares, as finely as you like. Every tiny square becomes $`k^2`$ times as large, so everything does. You've even seen it: the three midsegments cut a triangle into **four** half as long ([GE24](/tracks/geometry/ge24-the-midsegment)).

> **The area grows by $`k^2`$, the square of the scale factor.**

*Two similar triangles have sides of 6 and 9 that match. The small one has an area of 20. How large is the other one?*

```math
\begin{aligned}
\frac{9}{6} &= 1.5 \\
1.5^2 &= 2.25 \\
20 \cdot 2.25 &= 45
\end{aligned}
```

> [!PITFALL]
> "Twice as large" can mean two things. A pizza with twice the **width** has four times the **area**. So one of 40 cm is a much better deal than two of 20 cm at half the price each.

## Back from the area

*A photo should cover twice the area. By which factor do you make it wider?* Now you know $`k^2`$ and look for $`k`$:

```math
k^2 = 2
```

So $`k = \sqrt{2}`$, about 1.41. Photocopiers have a button for exactly that: 141 % makes A4 into A3.

## Volume

The **volume** tells you how many cubes with edges of 1 fit into a body. Twice as long, twice as wide **and** twice as high is $`2 \cdot 2 \cdot 2 = 8`$ times as much:

> **The volume grows by $`k^3`$.** And so does the weight, if it's made of the same stuff.

| Scale factor | Lengths | Areas | Volumes |
|---|---|---|---|
| 2 | 2 | 4 | 8 |
| 3 | 3 | 9 | 27 |
| 10 | 10 | 100 | 1000 |
| $`k`$ | $`k`$ | $`k^2`$ | $`k^3`$ |

That's why there are no giants. A person 10 times as tall would weigh $`10^3 = 1000`$ times as much, but the bones would only be $`10^2 = 100`$ times as thick, measured by the area where you cut through them. Every bone would carry 10 times its usual load, and break. An elephant needs thick legs, and an ant can do with threads.

*A model of a ship is made with the scale $`1 : 20`$. It needs 0.5 kg of paint. How much does the ship need?* Paint covers an area:

```math
0.5 \cdot 20^2 = 200
```

It needs 200 kg.

> [!TIP]
> Ask what is being measured. Fences, wires and edges: $`k`$. Paint, cloth, land: $`k^2`$. Water, sand, weight: $`k^3`$.

## Practice

1. A triangle has a perimeter of 24. How large is the perimeter of a similar one with the factor 2.5?
2. A shape has an area of 7. How large is the area with the factor 3?
3. Two similar shapes have the areas 9 and 25. What's the scale factor?
4. A garden is drawn with the scale $`1 : 100`$. On the plan it covers 60 cm². How many square centimeters is that outside? And how many square meters?
5. Matching sides of two similar triangles are 8 and 12 long. The larger one has an area of 36. How large is the smaller one?
6. A cube is made 4 times as long, wide and high. How many times as heavy is it?
7. A bottle holds 0.5 liters. A similar one is twice as high. How much does it hold?
8. A model car is $`1 : 10`$ and weighs 1.2 kg. How heavy is a car of the same material?
9. A small candle is 6 cm high and burns for 4 hours. A similar one is 9 cm high. How long does it burn, if the wax burns equally fast?

:::solution Answers
1. 60, because $`24 \cdot 2.5 = 60`$.
2. 63, because $`7 \cdot 3^2 = 63`$.
3. $`\frac{5}{3}`$, because $`k^2 = \frac{25}{9}`$, and a factor is positive.
4. 600000, because $`60 \cdot 100^2 = 600000`$. A square meter has 10,000 of them, so it's 60 m².
5. 16. The factor is $`8 \div 12 = \frac{2}{3}`$, and $`36 \cdot \frac{4}{9} = 16`$.
6. 64, because $`4^3 = 64`$.
7. 4, because $`0.5 \cdot 2^3 = 4`$, in liters.
8. 1200, because $`1.2 \cdot 10^3 = 1200`$, in kilograms.
9. 13.5. The factor is $`9 \div 6 = 1.5`$, and $`4 \cdot 1.5^3 = 13.5`$, in hours.
:::

## Self-check

> [!CHECK]
> - By what does the area grow when all lengths get three times as long?
> - How do you find the scale factor from two areas?
> - Why does an elephant need thicker legs than a large ant would?

## The whole unit on one page

| You know | You get | From |
|---|---|---|
| $`\frac{a}{b} = \frac{c}{d}`$ | $`a \cdot d = c \cdot b`$ | [GE26](/tracks/geometry/ge26-ratios-and-proportions) |
| similar shapes | equal angles, and one scale factor for all sides | [GE27](/tracks/geometry/ge27-similar-shapes) |
| two equal angles | similar triangles (AA) | [GE28](/tracks/geometry/ge28-two-angles-are-enough) |
| three equal ratios, or two and the angle between | similar triangles (SSS, SAS) | [GE29](/tracks/geometry/ge29-similar-by-their-sides) |
| a parallel to a side | both other sides cut in the same ratio | [GE30](/tracks/geometry/ge30-parallel-lines-cut-in-ratio) |
| a bisector in a triangle | the opposite side cut in the ratio of the others | [GE30](/tracks/geometry/ge30-parallel-lines-cut-in-ratio) |
| a shadow and a stick | the height of a tree | [GE31](/tracks/geometry/ge31-measure-from-far-away) |
| the scale factor $`k`$ | lengths times $`k`$, areas times $`k^2`$, volumes times $`k^3`$ | this lesson |

## Checkpoint

That's unit 4. Test yourself with [Similar shapes](/decks/similar-shapes). The next unit takes right triangles apart into similar ones, and finds the most famous formula of all.

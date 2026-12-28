---
title: "LA3: Mix it"
group: "Unit 1: Vectors and their combinations"
summary: Some of this and some of that: a linear combination.
---
## What you'll learn

- what a linear combination is
- how two arrows make a grid of their own
- how to read one off a picture

## A shopping list for vectors

A bar has 20 g of carbohydrates and 10 g of protein, and a shake has 10 g and 30 g. So these are two vectors, $`\vec{u} = (20, 10)`$ and $`\vec{v} = (10, 30)`$. You eat 3 bars and drink 2 shakes. What did you get?

```math
3 \cdot (20, 10) + 2 \cdot (10, 30) = (60, 30) + (20, 60) = (80, 90)
```

80 g of carbohydrates, and 90 g of protein. You've just mixed two vectors, and this has a name.

> **A linear combination of vectors is a sum in which each one gets a number in front:** $`a\vec{u} + b\vec{v}`$.

The numbers in front are called **weights** or coefficients. They can be negative, 0 or fractions, and there can be as many vectors as you like: $`2\vec{u} - \vec{v} + 5\vec{w}`$ is a linear combination of three.

"Linear" means that the vectors are only stretched and added. Nothing gets squared, and no two vectors get multiplied.

## The grid of two arrows

Move the weights, and watch where the mix goes:

```graph
alt: Two arrows, u to (2, 1) and v to (-1, 1), and the tilted grid that they make. Sliders for a and b choose the weights. A dashed path goes a times along u and then b times along v, and an arrow leads to the mix.
title: a times u plus b times v
size: equal
x: -7..7
y: -4..6
xstep: 1
ystep: 1
slider a = 2 (-3..3 step 0.5)
slider b = 1 (-3..3 step 0.5)
lattice (2, 1) (-1, 1)
vector (0, 0) (2, 1) "u"
vector (0, 0) (-1, 1) "v"
dashed segment (0, 0) (2*a, a)
dashed segment (2*a, a) (2*a - b, a + b)
vector (0, 0) (2*a - b, a + b) "mix"
```

$`\vec{u} = (2, 1)`$ and $`\vec{v} = (-1, 1)`$ make a grid with tilted boxes. On its lines, you count like on squared paper: 2 boxes along $`\vec{u}`$ and 1 box along $`\vec{v}`$ brings you to $`2\vec{u} + \vec{v}`$. With whole weights, you're always at a crossing. With $`a = 0.5`$, you're half a box along.

Which place is that on ordinary paper? Work it out:

```math
2 \cdot (2, 1) + 1 \cdot (-1, 1) = (3, 3)
```

So one place has two addresses: $`(3, 3)`$ on squared paper, and $`(2, 1)`$ on the tilted one. In unit 3, you'll change between addresses all the time.

## You know the most famous mix already

The ordinary grid comes from two special arrows, $`(1, 0)`$ and $`(0, 1)`$. Every vector is a mix of them, and the weights are simply its components:

```math
(5, -3) = 5 \cdot (1, 0) - 3 \cdot (0, 1)
```

They're called $`\vec{e_1}`$ and $`\vec{e_2}`$, the **unit vectors** of the axes. In $`\mathbb{R}^n`$ there are $`n`$ of them, with a single 1 each.

> [!PITFALL]
> The weights don't have to add up to 1 or to 100%. A linear combination is allowed to be longer than all of its parts together, or to be $`\vec{0}`$.

> [!TIP]
> `combine([3, 2], [[20, 10], [10, 30]])` ([try it](/math#combine%28%5B3%2C%202%5D%2C%20%5B%5B20%2C%2010%5D%2C%20%5B10%2C%2030%5D%5D%29)) takes the weights first, and then a list of the vectors.

## Practice

Take $`\vec{u} = (1, 2)`$ and $`\vec{v} = (3, -1)`$.

1. What's $`2\vec{u} + \vec{v}`$?
2. What's $`\vec{u} - 2\vec{v}`$?
3. What's $`0\vec{u} + 4\vec{v}`$?
4. What's $`\frac{1}{2}\vec{u} + \frac{1}{2}\vec{v}`$?

Now with more components, or with more vectors.

5. $`3 \cdot (1, 0, 2) - 2 \cdot (0, 1, 1)`$
6. $`2 \cdot (1, 1) + 3 \cdot (1, 0) - 4 \cdot (0, 1)`$
7. Which weight does $`(1, 0, 0)`$ get in the mix that gives $`(7, -2, 5)`$, if the other two vectors are $`(0, 1, 0)`$ and $`(0, 0, 1)`$?
8. A bag of screws has 10 large ones and 50 small ones, and a box has 40 large ones and 20 small ones. You buy 4 bags and 1 box. Write the number of large and small screws as a vector.
9. In the picture above, which place do you reach with $`a = -1`$ and $`b = 2`$?

:::solution Answers
1. $`(5, 3)`$
2. $`(-5, 4)`$
3. $`(12, -4)`$
4. $`(2, \frac{1}{2})`$, the middle between both tips.
5. $`(3, -2, 4)`$
6. $`(5, -2)`$
7. $`7`$
8. $`(80, 220)`$
9. $`(-4, 1)`$
:::

## Self-check

> [!CHECK]
> - What is a linear combination?
> - What do whole weights mean in the tilted grid?
> - Which weights mix a vector from the unit vectors of the axes?

## Checkpoint

You know the weights, and get the mix. Usually, life asks the other way around: here's what I want, how much of each do I need? [LA4](/tracks/linear-algebra/la04-find-the-right-mix).

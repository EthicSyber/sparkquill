---
title: "DM25: Who's linked to whom"
group: "Unit 2: Sets, functions and relations"
summary: A relation is any set of arrows, and four questions tell you a lot about it.
---
## What you'll learn

- what a relation is
- the words reflexive, symmetric, antisymmetric and transitive
- how to find the pair that breaks one of them

## Any arrows you like

"Is larger than", "is a friend of", "divides", "links to". Each of these connects some pairs and not others. A **relation** on a set $`A`$ is a set of pairs, so it's a subset of $`A \times A`$. If $`(a, b)`$ is in the relation $`R`$, you write $`a \mathrel{R} b`$.

Here's "divides" on $`\{1, 2, 3, 4\}`$:

```graph
alt: Four dots 1, 2, 3 and 4 with a loop at each. Arrows go from 1 to 2, from 1 to 3, from 1 to 4 and from 2 to 4.
title: a divides b
grid: none
x: -3..3
y: -2..2
curve (-1.87 + 0.32cos(t), -1.17 + 0.32sin(t)) for t in 0..2pi
curve (-1.87 + 0.32cos(t), 1.17 + 0.32sin(t)) for t in 0..2pi
curve (1.87 + 0.32cos(t), -1.17 + 0.32sin(t)) for t in 0..2pi
curve (1.87 + 0.32cos(t), 1.17 + 0.32sin(t)) for t in 0..2pi
vector (-1.6, -0.87) (-1.6, 0.87)
vector (-1.47, -1) (1.47, -1)
vector (-1.49, -0.93) (1.49, 0.93)
vector (-1.47, 1) (1.47, 1)
point (-1.6, -1) "1"
point (-1.6, 1) "2"
point (1.6, -1) "3"
point (1.6, 1) "4"
```

There's an arrow from 2 to 4, because 2 divides 4. Each number divides itself, so each one has a loop. As a set, the relation has 8 pairs: four loops, and $`(1, 2), (1, 3), (1, 4), (2, 4)`$.

On a set with $`n`$ members, there are $`n^2`$ pairs, and each one is in or out. So there are $`2^{n^2}`$ relations. For 4 members, that's already 65,536.

## Four questions

**Reflexive:** is everything linked to itself? All the loops are there.

```math
\forall a: \; a \mathrel{R} a
```

**Symmetric:** does each link go both ways? Every arrow has an arrow back.

```math
\forall a, b: \; a \mathrel{R} b \rightarrow b \mathrel{R} a
```

**Antisymmetric:** does no link between two different members go both ways? If there's an arrow back, then it's a loop.

```math
\forall a, b: \; (a \mathrel{R} b \land b \mathrel{R} a) \rightarrow a = b
```

**Transitive:** do two arrows in a row always have a shortcut?

```math
\forall a, b, c: \; (a \mathrel{R} b \land b \mathrel{R} c) \rightarrow a \mathrel{R} c
```

| Relation | Reflexive | Symmetric | Antisymmetric | Transitive |
|---|---|---|---|---|
| $`a = b`$ | yes | yes | yes | yes |
| $`a \le b`$ | yes | no | yes | yes |
| $`a < b`$ | no | no | yes | yes |
| $`a`$ divides $`b`$ (on $`\mathbb{N}`$) | yes | no | yes | yes |
| $`a \ne b`$ | no | yes | no | no |
| has the same birthday as | yes | yes | no | yes |
| is a friend of | no | yes | no | no |

Look at $`<`$. It's antisymmetric, because $`a < b`$ and $`b < a`$ never happen together. An arrow with a false start is true, as in [DM2](/tracks/discrete-math/dm02-if-then).

Why isn't $`\ne`$ transitive? $`1 \ne 2`$ and $`2 \ne 1`$, but $`1 \ne 1`$ is false. The $`a`$ and the $`c`$ in the rule may be the same!

## One pair breaks it

All four are "for all" sentences, so one counterexample is enough. Look at this relation:

```graph
alt: Three dots 1, 2 and 3 in a row. Arrows go from 1 to 2, from 2 to 1 and from 2 to 3.
grid: none
x: -3..3
y: -1..1
vector (-1.87, 0) (-0.13, 0)
vector (-0.13, 0) (-1.87, 0)
vector (0.13, 0) (1.87, 0)
point (-2, 0) "1"
point (0, 0) "2"
point (2, 0) "3"
```

It's $`\{(1, 2), (2, 1), (2, 3)\}`$ on $`\{1, 2, 3\}`$.

- Not reflexive, because $`(1, 1)`$ is missing.
- Not symmetric, because $`(2, 3)`$ has no way back.
- Not antisymmetric, because $`(1, 2)`$ and $`(2, 1)`$ are both there.
- Not transitive, because $`(1, 2)`$ and $`(2, 3)`$ are there, but $`(1, 3)`$ isn't.

> [!PITFALL]
> Antisymmetric isn't the opposite of symmetric. This relation is neither of them, and $`=`$ is both.

> [!TIP]
> `properties({(1, 2), (2, 1), (2, 3)}, {1, 2, 3})` ([try it](/math#properties%28%7B%281%2C%202%29%2C%20%282%2C%201%29%2C%20%282%2C%203%29%7D%2C%20%7B1%2C%202%2C%203%7D%29)) asks all four questions and shows the pair that breaks each one. `relate(mod(y, x) = 0, x, y, {1, 2, 3, 4})` ([try it](/math#relate%28mod%28y%2C%20x%29%20%3D%200%2C%20x%2C%20y%2C%20%7B1%2C%202%2C%203%2C%204%7D%29)) makes the set of pairs out of a statement.

## Practice

Is it reflexive, symmetric, antisymmetric, transitive? All relations are on $`\{1, 2, 3\}`$.

1. $`\{(1, 1), (2, 2), (3, 3), (1, 2)\}`$
2. $`\{(1, 2), (2, 1)\}`$
3. $`\{(1, 2), (2, 3), (1, 3)\}`$
4. The empty relation $`\varnothing`$

For people:

5. Is "lives in the same house as" transitive?
6. Is "is a parent of" transitive?
7. Is "is at least as old as" symmetric?

Count:

8. How many pairs does the relation $`a \le b`$ have on $`\{1, 2, 3, 4, 5\}`$?
9. How many relations are there on a set with 3 members?

:::solution Answers
1. Reflexive, antisymmetric and transitive. It isn't symmetric, because $`(2, 1)`$ is missing.
2. Symmetric only. For transitive, $`(1, 1)`$ is missing.
3. Antisymmetric and transitive. It's $`a < b`$.
4. Symmetric, antisymmetric and transitive. It isn't reflexive, because $`(1, 1)`$ is missing.
5. Yes. If Ada lives with Ben and Ben lives with Cleo, then Ada lives with Cleo.
6. No. A parent of a parent is a grandparent.
7. No. A grandmother is at least as old as her grandson, but not the other way round.
8. $`15`$, because $`5 + 4 + 3 + 2 + 1 = 15`$.
9. $`512`$, because $`2^9 = 512`$.
:::

## Self-check

> [!CHECK]
> - What does a transitive relation look like with arrows?
> - Can a relation be symmetric and antisymmetric?
> - Why is $`<`$ antisymmetric, although $`a < b`$ and $`b < a`$ never happen?

## Checkpoint

Two kinds of relations are so useful that they have names. The first kind sorts everything into drawers. That's [DM26](/tracks/discrete-math/dm26-the-same-in-a-way).

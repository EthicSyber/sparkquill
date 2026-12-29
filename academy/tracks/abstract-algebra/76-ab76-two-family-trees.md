---
title: "AB76: Two family trees"
group: "Unit 5: Fields and codes"
summary: The fields inside a splitting field make a family tree. So do the subgroups of its group. It's the same tree, upside down.
---
## What you'll learn

- how subgroups and fields belong together
- how to find all fields between two fields without searching
- what normal subgroups mean for fields

## What stays still?

Take $`x^3 - 2`$ from the last lesson, with the zeros $`a`$, $`aw`$ and $`aw^2`$, the splitting field $`L`$, and the group $`S_3`$. Number the zeros 1, 2 and 3.

Choose a subgroup $`H`$ and ask: which numbers in $`L`$ stay still under everyone in $`H`$? They're a field, because sums and products of numbers that don't move don't move either.

- $`\{e, (2 \; 3)\}`$ keeps $`a`$. So the field is $`\mathbb{Q}(a)`$.
- The three turns, $`Z_3`$, move all zeros. But they keep $`w = \frac{aw}{a}`$, because the next zero divided by the one before is always $`w`$. So the field is $`\mathbb{Q}(w)`$.
- $`S_3`$ keeps only the fractions.
- $`\{e\}`$ keeps everything.

The more moves, the fewer numbers stay still. So the tree turns upside down:

```graph
alt: A family tree of fields. L with degree 6 is at the top. Below it are Q(a), Q(aw) and Q(aw²) with degree 3, and Q(w) with degree 2 a little lower. Q is at the bottom. Every one of the four is linked to L and to Q.
title: The fields
grid: none
x: 0..8
y: 0..9
segment (4, 7.72) (1, 5.28)
segment (4, 7.72) (3, 5.28)
segment (4, 7.72) (5, 5.28)
segment (4, 7.72) (7, 3.28)
segment (1, 4.72) (4, 1.28)
segment (3, 4.72) (4, 1.28)
segment (5, 4.72) (4, 1.28)
segment (7, 2.72) (4, 1.28)
text (4, 8) "L"
text (1, 5) "Q(a)"
text (3, 5) "Q(aw)"
text (5, 5) "Q(aw²)"
text (7, 3) "Q(w)"
text (4, 1) "Q"
```

```graph
alt: A family tree of subgroups of S3, with the smallest one at the top. {e} is at the top. Below it are three subgroups with 2 members, and Z3 with 3 members a little lower. S3 is at the bottom. Every one of the four is linked to {e} and to S3.
title: The subgroups, upside down
grid: none
x: 0..8
y: 0..9
segment (4, 7.72) (1, 5.28)
segment (4, 7.72) (3, 5.28)
segment (4, 7.72) (5, 5.28)
segment (4, 7.72) (7, 3.28)
segment (1, 4.72) (4, 1.28)
segment (3, 4.72) (4, 1.28)
segment (5, 4.72) (4, 1.28)
segment (7, 2.72) (4, 1.28)
text (4, 8) "{e}"
text (1, 5) "(2 3)"
text (3, 5) "(1 3)"
text (5, 5) "(1 2)"
text (7, 3) "Z3"
text (4, 1) "S3"
```

Here, $`(2 \; 3)`$ stands for the subgroup with $`e`$ and this swap. It sits where $`\mathbb{Q}(a)`$ is, because it keeps $`a`$.

> [!NOTE]
> **Fundamental theorem of Galois theory:** let $`L`$ be the splitting field of a polynomial over $`\mathbb{Q}`$, and $`G`$ its group.
>
> - Each field between $`\mathbb{Q}`$ and $`L`$ belongs to exactly one subgroup $`H`$: the moves that keep it still.
> - $`[L : K]`$ is the size of $`H`$, and $`[K : \mathbb{Q}]`$ is the number of its cosets.

The proof takes a few pages, and it uses only what you know: bases, zeros and counting.

## Why that's so good

There are infinitely many numbers in $`L`$. Finding all fields inside looks hopeless. But $`S_3`$ has only six subgroups, and you can list them. So there are exactly six fields, with $`\mathbb{Q}`$ and $`L`$.

**An example.** $`\mathbb{Q}(\sqrt{2}, \sqrt{3})`$ has the group $`Z_2 \times Z_2`$. It has three subgroups with 2 members, so there are three fields of degree 2 inside. $`\mathbb{Q}(\sqrt{2})`$ and $`\mathbb{Q}(\sqrt{3})`$ are clear. The third one belongs to the move that changes both signs. It keeps $`\sqrt{2} \cdot \sqrt{3}`$, so it's $`\mathbb{Q}(\sqrt{6})`$.

It also works for finite fields. $`\mathbb{F}_{64}`$ over $`\mathbb{F}_2`$ has the group $`Z_6`$, made by the Frobenius map. Its subgroups are the divisors of 6, and that's the picture from [AB67](/tracks/abstract-algebra/ab67-a-field-in-a-field).

## Normal means: a splitting field again

In the tree of $`S_3`$, $`Z_3`$ is normal, and the three with 2 members aren't. What does that mean for the fields?

If you move a field with $`s`$, its subgroup $`H`$ becomes $`sHs^{-1}`$. So $`\mathbb{Q}(a)`$ moves to $`\mathbb{Q}(aw)`$. But $`\mathbb{Q}(w)`$ stays in its place, though its numbers move inside.

> [!NOTE]
> $`H`$ is normal exactly if its field $`K`$ is a splitting field, too. Then the group of $`K`$ over $`\mathbb{Q}`$ is $`G/H`$.

$`\mathbb{Q}(w)`$ is the splitting field of $`x^2 + x + 1`$, and its group is $`S_3/Z_3`$, with 2 members. The quotient groups from [AB27](/tracks/abstract-algebra/ab27-calculate-with-whole-classes) have come home: they were invented for this.

> [!PITFALL]
> Large subgroups belong to small fields. If the picture confuses you, start with the ends: $`\{e\}`$ keeps all of $`L`$, and $`G`$ keeps only $`\mathbb{Q}`$.

> [!TIP]
> `galois(x^4 - 2)` ([try it](/math#galois%28x%5E4%20-%202%29)) gives the group, and `subgroups(D_4)` ([try it](/math#subgroups%28D_4%29)) lists its subgroups. So you know all fields between $`\mathbb{Q}`$ and the splitting field.

## Practice

$`G`$ is the group of a polynomial, and $`L`$ is its splitting field. How many fields are there from $`\mathbb{Q}`$ to $`L`$, with both of them?

1. $`G = Z_2 \times Z_2`$
2. $`G = Z_4`$
3. $`G = Z_{12}`$
4. $`G = Z_7`$
5. $`G = D_4`$

And now, for $`x^3 - 2`$ with $`G = S_3`$:

6. How many fields between $`\mathbb{Q}`$ and $`L`$ have the degree 3 over $`\mathbb{Q}`$?
7. $`K`$ belongs to a subgroup with 3 members. What's $`[K : \mathbb{Q}]`$?
8. Is $`\mathbb{Q}(\sqrt[3]{2})`$ the splitting field of a polynomial over $`\mathbb{Q}`$?
9. $`G`$ has 24 members, and $`H`$ is a normal subgroup with 4. How many members does the group of its field over $`\mathbb{Q}`$ have?

:::solution Answers
1. $`5`$. $`\{e\}`$, three with 2 members, and all.
2. $`3`$. One for each divisor of 4.
3. $`6`$. One for each divisor of 12.
4. $`2`$. Only the two ends.
5. $`10`$. $`D_4`$ has 10 subgroups.
6. $`3`$. They belong to the three subgroups with 2 members.
7. $`2`$. $`6 : 3 = 2`$.
8. No. Its subgroup isn't normal.
9. $`6`$. $`24 : 4 = 6`$.
:::

## Self-check

> [!CHECK]
> - Which numbers belong to a subgroup?
> - Why does the tree turn upside down?
> - What do normal subgroups mean for the fields?

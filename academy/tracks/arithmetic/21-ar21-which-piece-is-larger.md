---
title: "AR21: Which piece is larger?"
group: "Unit 2: Fractions"
summary: Four ways to compare fractions, and often you don't have to calculate at all.
---
## What you'll learn

- how to compare fractions with the same bottom or the same top
- how to use 1 and one half as a landmark
- what always works

## Same pieces

Which is more, $`\frac{5}{8}`$ or $`\frac{3}{8}`$? Both are eighths, so just count: 5 pieces are more than 3 pieces. $`\frac{5}{8} > \frac{3}{8}`$

> [!NOTE]
> **Same bottom: the larger top wins.** The pieces have the same size, so more pieces are more.

## Same number of pieces

Which is more, $`\frac{3}{5}`$ or $`\frac{3}{7}`$? You get 3 pieces both times. But fifths are larger than sevenths. $`\frac{3}{5} > \frac{3}{7}`$

> [!NOTE]
> **Same top: the smaller bottom wins.** It's the same number of pieces, and they're larger.

## Landmarks

Often, one look is enough.

- **Is one of them more than 1?** $`\frac{9}{8}`$ is, and $`\frac{12}{13}`$ isn't.
- **Is one of them more than a half?** Half of 9 is 4 and a half, so $`\frac{5}{9}`$ is more than $`\frac{1}{2}`$. Half of 13 is 6 and a half, so $`\frac{6}{13}`$ is less. So $`\frac{5}{9} > \frac{6}{13}`$, without any calculation.
- **What's missing to 1?** $`\frac{7}{8}`$ and $`\frac{8}{9}`$ both miss a single piece. The ninth is smaller, so less is missing: $`\frac{8}{9} > \frac{7}{8}`$.

```graph
alt: Two bars of the same length. 7 of 8 parts and 8 of 9 parts are filled. The part that is missing is smaller in the second one.
grid: none
x: -0.5..15.5
y: -0.4..3
polygon (0, 1.6) (10.5, 1.6) (10.5, 2.6) (0, 2.6)
segment (10.5, 1.6) (12, 1.6)
segment (10.5, 2.6) (12, 2.6)
segment (12, 1.6) (12, 2.6)
segment (1.5, 1.6) (1.5, 2.6)
segment (3, 1.6) (3, 2.6)
segment (4.5, 1.6) (4.5, 2.6)
segment (6, 1.6) (6, 2.6)
segment (7.5, 1.6) (7.5, 2.6)
segment (9, 1.6) (9, 2.6)
text (13.8, 2.1) "7/8"
polygon (0, 0) (10.67, 0) (10.67, 1) (0, 1)
segment (10.67, 0) (12, 0)
segment (10.67, 1) (12, 1)
segment (12, 0) (12, 1)
segment (1.333, 0) (1.333, 1)
segment (2.667, 0) (2.667, 1)
segment (4, 0) (4, 1)
segment (5.333, 0) (5.333, 1)
segment (6.667, 0) (6.667, 1)
segment (8, 0) (8, 1)
segment (9.333, 0) (9.333, 1)
text (13.8, 0.5) "8/9"
```

## What always works

$`\frac{3}{4}`$ and $`\frac{5}{6}`$: different tops, different bottoms, both more than a half. So make the pieces equal.

Quarters and sixths both can be cut into twelfths:

```math
\frac{3}{4} = \frac{9}{12} \qquad \frac{5}{6} = \frac{10}{12}
```

9 is less than 10, so $`\frac{3}{4} < \frac{5}{6}`$.

> [!NOTE]
> **Write both with the same bottom, and compare the tops.** The product of the two bottoms always works.

With the bottoms 4 and 6, you could also take $`4 \times 6 = 24`$. That's $`\frac{18}{24}`$ and $`\frac{20}{24}`$, with the same winner. If you look closely, the tops are $`3 \times 6`$ and $`5 \times 4`$: each top times the *other* bottom. That's a shortcut, and people call it **cross-multiplying**.

> [!PITFALL]
> Don't compare "how many pieces are missing" if the pieces are different. $`\frac{2}{3}`$ misses 1 piece and $`\frac{7}{9}`$ misses 2, and still $`\frac{7}{9}`$ is larger, because $`\frac{2}{3} = \frac{6}{9}`$.

In the 1980s, a restaurant in the USA is said to have sold a burger with $`\frac{1}{3}`$ pound of meat for the price of the famous one with $`\frac{1}{4}`$ pound. It failed. Many people thought they got less, because 3 is less than 4. You know better now.

> [!TIP]
> `compare(3/4, 5/6)` ([try it](/math#compare%283%2F4%2C%205%2F6%29)) shows how the pieces are made equal. To sort more than two, `samebottom(2/3, 3/5, 7/10)` ([try it](/math#samebottom%282%2F3%2C%203%2F5%2C%207%2F10%29)) gives them all the same bottom.

## Practice

Write $`<`$, $`>`$ or $`=`$ between them:

1. $`\frac{4}{9}`$ and $`\frac{7}{9}`$
2. $`\frac{2}{11}`$ and $`\frac{2}{7}`$
3. $`\frac{11}{10}`$ and $`\frac{19}{20}`$
4. $`\frac{2}{3}`$ and $`\frac{3}{5}`$
5. $`\frac{4}{10}`$ and $`\frac{6}{15}`$
6. $`\frac{5}{8}`$ and $`\frac{7}{12}`$

Find the fraction:

7. Which one is the largest: $`\frac{1}{2}`$, $`\frac{3}{7}`$ or $`\frac{5}{9}`$?
8. Which one is the smallest: $`\frac{2}{3}`$, $`\frac{3}{5}`$ or $`\frac{7}{10}`$?
9. Which fraction with the bottom 8 lies between $`\frac{1}{4}`$ and $`\frac{1}{2}`$?

:::solution Answers
1. $`\frac{4}{9} < \frac{7}{9}`$. The pieces are the same.
2. $`\frac{2}{11} < \frac{2}{7}`$. Sevenths are larger than elevenths.
3. $`\frac{11}{10} > \frac{19}{20}`$. Only the first one is more than 1.
4. $`\frac{2}{3} > \frac{3}{5}`$, because $`\frac{10}{15} > \frac{9}{15}`$.
5. $`\frac{4}{10} = \frac{6}{15}`$. Both are $`\frac{2}{5}`$.
6. $`\frac{5}{8} > \frac{7}{12}`$, because $`\frac{15}{24} > \frac{14}{24}`$.
7. $`\frac{5}{9}`$. It's the only one that's more than a half.
8. $`\frac{3}{5}`$. With the bottom 30, they are $`\frac{20}{30}`$, $`\frac{18}{30}`$ and $`\frac{21}{30}`$.
9. $`\frac{3}{8}`$, between $`\frac{2}{8}`$ and $`\frac{4}{8}`$
:::

## Self-check

> [!CHECK]
> - Two fractions have the same top. Which one is larger, and why?
> - How do you see that 7/15 is less than a half?
> - What can you do if no trick works?

## Checkpoint

You can compare any two fractions. In [AR22](/tracks/arithmetic/ar22-same-pieces-just-count), you start to add them, and with equal pieces, that's as easy as counting.

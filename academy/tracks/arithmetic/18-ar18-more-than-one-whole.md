---
title: "AR18: More than one whole"
group: "Unit 2: Fractions"
summary: Change between 7/4 and 1 3/4, and know when to use which.
---
## What you'll learn

- how to spot a fraction that's larger than 1
- how to turn it into a mixed number
- how to get back

## Seven quarters

You have a pizza with 4 slices, and another one of the same kind with 3 slices left. All slices are quarters, so you have 7 of them: $`\frac{7}{4}`$.

```graph
alt: Two bars, each cut into 4 equal parts. The first one is full, and 3 parts of the second one are filled.
grid: none
x: -0.5..15.5
y: -0.4..3
polygon (0, 1.6) (12, 1.6) (12, 2.6) (0, 2.6)
segment (3, 1.6) (3, 2.6)
segment (6, 1.6) (6, 2.6)
segment (9, 1.6) (9, 2.6)
text (13.8, 2.1) "4/4"
polygon (0, 0) (9, 0) (9, 1) (0, 1)
segment (9, 0) (12, 0)
segment (9, 1) (12, 1)
segment (12, 0) (12, 1)
segment (3, 0) (3, 1)
segment (6, 0) (6, 1)
text (13.8, 0.5) "3/4"
```

You'd rather say "one and three quarters". That's a **mixed number**, a whole number and a fraction next to each other:

```math
\frac{7}{4} = 1\frac{3}{4}
```

If the top is less than the bottom, the fraction is less than 1. If it's more, there's at least one whole in it. Such a fraction is often called *improper*, but there's nothing wrong with it.

## From the fraction to the mixed number

How many whole ones are in $`\frac{17}{5}`$? A whole one needs 5 fifths. So ask: *how often does 5 go into 17?*

3 times, and 2 are left. So it's 3 whole ones and 2 fifths: $`\frac{17}{5} = 3\frac{2}{5}`$.

> [!NOTE]
> **Divide the top by the bottom.** The result is the whole number, the rest is the new top, and the bottom stays.

So that's what became of the rest from [AR11](/tracks/arithmetic/ar11-share-it-out). "17 divided by 5 is 3, rest 2" has always meant $`3\frac{2}{5}`$.

If there's no rest, it's a whole number: $`\frac{20}{5} = 4`$.

## And back

How many quarters are in $`2\frac{3}{4}`$? The 2 whole ones are $`2 \times 4 = 8`$ quarters. 3 more, and it's 11: $`2\frac{3}{4} = \frac{11}{4}`$.

> [!NOTE]
> **Whole number times bottom, plus top.** The bottom stays.

You need this a lot, because it's easier to calculate with $`\frac{11}{4}`$ than with $`2\frac{3}{4}`$.

> [!PITFALL]
> There's a hidden **plus** in a mixed number: $`2\frac{3}{4}`$ is $`2 + \frac{3}{4}`$. It isn't $`2 \times \frac{3}{4}`$. In algebra, a number right next to something means times, so there, people write $`\frac{11}{4}`$ to avoid the confusion.

## Which one is better?

- **Mixed numbers** are for people. Everybody has an idea of $`2\frac{3}{4}`$ hours. Nobody has one of $`\frac{11}{4}`$ hours.
- **Fractions** are for calculating.

They also tell you at a glance between which whole numbers you are. $`\frac{38}{7} = 5\frac{3}{7}`$ is between 5 and 6.

> [!TIP]
> `mixed(17/5)` ([try it](/math#mixed%2817%2F5%29)) shows the way to the mixed number. Type a mixed number with a space, as in `2 3/4` ([try it](/math#2%203%2F4)), and you get the fraction.

## Practice

Write it as a mixed number or as a whole number:

1. $`\frac{9}{4}`$
2. $`\frac{23}{6}`$
3. $`\frac{30}{5}`$
4. $`\frac{100}{9}`$

Write it as a fraction:

5. $`1\frac{2}{3}`$
6. $`4\frac{5}{8}`$
7. $`10\frac{1}{2}`$

Find the number:

8. Between which two whole numbers is $`\frac{45}{8}`$? Write the smaller one.
9. A film takes 135 minutes. How many hours is that, as a mixed number with quarters?

:::solution Answers
1. $`2\frac{1}{4}`$: $`9 = 2 \times 4 + 1`$
2. $`3\frac{5}{6}`$: $`23 = 3 \times 6 + 5`$
3. $`6`$. There's no rest.
4. $`11\frac{1}{9}`$: $`100 = 11 \times 9 + 1`$
5. $`\frac{5}{3}`$: $`1 \times 3 + 2 = 5`$
6. $`\frac{37}{8}`$: $`4 \times 8 + 5 = 37`$
7. $`\frac{21}{2}`$: $`10 \times 2 + 1 = 21`$
8. $`5`$. It's $`5\frac{5}{8}`$, so it's between 5 and 6.
9. $`2\frac{1}{4}`$. Two hours are 120 minutes, and the other 15 are a quarter of an hour.
:::

## Self-check

> [!CHECK]
> - How do you see at once that a fraction is larger than 1?
> - What happens to the rest of a division?
> - Which sign is hidden in a mixed number?

## Checkpoint

You can write the same number in two ways. There are many more ways, and in [AR19](/tracks/arithmetic/ar19-same-amount-other-pieces), you learn to make them.

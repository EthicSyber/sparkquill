---
title: "DM39: Stars and bars"
group: "Unit 3: Counting"
summary: Choosing with repeats looks hard, until you draw it as a row of stars with a few bars in between.
---
## What you'll learn

- how to count choices with repeats
- how many solutions an equation like $`x + y + z = 8`$ has
- which of the four basic formulas you need

## Six donuts

A shop has 4 kinds of donuts. You buy a box of 6, and you may take the same kind several times. How many different boxes are there?

$`4^6`$ is wrong, because the order in the box doesn't count. Dividing by $`6!`$ is wrong, too, because the boxes weren't counted equally often. That's the pitfall from [DM35](/tracks/discrete-math/dm35-divide-by-the-doubles).

So draw a box. Write a star for each donut, sorted by kind, and a bar between two kinds:

```text
**|*||***
```

Two of the first kind, one of the second, none of the third, three of the fourth. For 4 kinds, you need 3 bars. Every box is a row of 6 stars and 3 bars, and every such row is a box. So count the rows. There are 9 places, and you choose 6 of them for the stars:

```math
\binom{9}{6} = 84
```

> [!NOTE]
> You take $`k`$ things of $`n`$ kinds, with repeats and without an order. The number of ways is
>
> ```math
> \binom{n + k - 1}{k}
> ```

It's the trick with the ways through a city again: turn what you want into a row that's easy to count.

## Solutions of an equation

How many solutions does $`x + y + z = 8`$ have in natural numbers, with 0 allowed?

That's a box of 8 donuts of 3 kinds: $`x`$ of the first, $`y`$ of the second, $`z`$ of the third. So it's $`\binom{10}{8} = \binom{10}{2} = 45`$.

And if each number has to be **at least 1**? Put one of each kind into the box first. Then 5 are left to choose: $`\binom{7}{5} = 21`$. You can also see it in the stars. 8 stars in a row have 7 gaps between them, and you choose 2 of the gaps for the bars: $`\binom{7}{2} = 21`$.

With other lower limits, it works the same way: put the minimum in first, and share out the rest.

## An upper limit

How many solutions have $`x \le 3`$, if 0 is allowed again? Count the rest: solutions with $`x \ge 4`$. Put 4 into $`x`$ first, and 4 are left: $`\binom{6}{4} = 15`$. So it's $`45 - 15 = 30`$.

## Which formula?

You choose $`k`$ things from $`n`$. Two questions lead you to the right formula:

| | With an order | Without an order |
|---|---|---|
| **with repeats** | $`n^k`$ | $`\binom{n + k - 1}{k}`$ |
| **without repeats** | $`\frac{n!}{(n - k)!}`$ | $`\binom{n}{k}`$ |

With $`n = 5`$ and $`k = 3`$, the numbers are 125, 35, 60 and 10.

> [!PITFALL]
> Which one are the kinds, and which one are the things you take? The bars belong to the **kinds**, and there's one bar less than kinds. "10 euros for 3 people" has 10 stars and 2 bars.

> [!TIP]
> `multichoose(4, 6)` ([try it](/math#multichoose%284%2C%206%29)) takes the kinds first, then how many you take.

## Practice

1. An ice cream shop has 5 kinds. You want 3 scoops in a cup, and the order doesn't count. How many cups are there?
2. How many solutions does $`x + y = 10`$ have in natural numbers, with 0 allowed?
3. How many does $`x + y + z + w = 6`$ have?
4. How many does $`x + y + z = 10`$ have if each number is at least 1?
5. In how many ways can you give 7 equal coins to 3 children?
6. And if each child gets at least 2 of them?
7. You throw 3 equal dice at once. How many different results are there?
8. How many terms does $`(a + b + c)^4`$ have, after you multiply out and add up what's equal?
9. A code has 4 digits, and they never get smaller from left to right, like 0227. How many such codes are there?

:::solution Answers
1. $`35`$, because $`\binom{7}{3} = 35`$.
2. $`11`$, because $`x`$ can be 0 to 10.
3. $`84`$, because $`\binom{9}{3} = 84`$.
4. $`36`$, because $`\binom{9}{2} = 36`$.
5. $`36`$, because $`\binom{9}{2} = 36`$.
6. $`3`$. After 2 for each, only 1 coin is left.
7. $`56`$, because $`\binom{8}{3} = 56`$.
8. $`15`$. The exponents of a, b and c add up to 4, so it's $`\binom{6}{4} = 15`$.
9. $`715`$. Take 4 digits of 10 kinds, and there's only one way to sort them: $`\binom{13}{4} = 715`$.
:::

## Self-check

> [!CHECK]
> - What do the stars stand for, and what do the bars?
> - Why is there one bar less than kinds?
> - How do you deal with "at least 2 for each"?

## Checkpoint

You can count a lot now. [DM40](/tracks/discrete-math/dm40-more-pigeons-than-holes) shows that sometimes you only need to compare two numbers, and you know something for certain.

---
title: "AR10: Cut it into boxes"
group: "Unit 1: Whole numbers"
summary: Long multiplication is a rectangle, cut at the tens. First with boxes, then in the short way.
---
## What you'll learn

- how to multiply large numbers with boxes
- how the short way on paper hides the same boxes
- how to check a product

## The boxes

*$`23 \times 14`$?* Think of a rectangle with 14 rows and 23 columns. Cut it at the tens: 23 is $`20 + 3`$, and 14 is $`10 + 4`$. That makes four boxes:

```graph
alt: A rectangle that is 23 wide and 14 high, cut into four boxes: 20 by 10 is 200, 3 by 10 is 30, 20 by 4 is 80, and 3 by 4 is 12.
x: -4..25
y: -1.5..17
grid: none
polygon (0, 4) (20, 4) (20, 14) (0, 14)
polygon (20, 4) (23, 4) (23, 14) (20, 14)
polygon (0, 0) (20, 0) (20, 4) (0, 4)
polygon (20, 0) (23, 0) (23, 4) (20, 4)
text (10, 9) "200"
text (21.5, 9) "30"
text (10, 2) "80"
text (21.5, 2) "12"
text (10, 15.3) "20"
text (21.5, 15.3) "3"
text (-1.5, 9) "10"
text (-1.5, 2) "4"
```

Each box is easy: a digit times a digit, with some zeros. Then add them up:

```math
23 \times 14 = 200 + 30 + 80 + 12 = 322
```

> [!NOTE]
> **Every part of the first number meets every part of the second number.** With two digits each, that's four products. With three digits times two, it's six.

> [!PITFALL]
> $`23 \times 14`$ isn't $`20 \times 10 + 3 \times 4 = 212`$. That's only two of the four boxes. The other two are as real as these.

## The short way

On paper, you put the boxes of one row together. $`47 \times 36`$:

1. **Times 6.** $`6 \times 7 = 42`$: write 2, carry 4. $`6 \times 4 + 4 = 28`$. So it's 282.
2. **Times 3.** This 3 is worth 30, so write a 0 first. $`3 \times 7 = 21`$: write 1, carry 2. $`3 \times 4 + 2 = 14`$. So it's 1,410.
3. **Add the lines.**

| | thousands | hundreds | tens | ones |
|---|---|---|---|---|
| | | | 4 | 7 |
| × | | | 3 | 6 |
| $`6 \times 47`$ | | 2 | 8 | 2 |
| $`30 \times 47`$ | 1 | 4 | 1 | 0 |
| = | 1 | 6 | 9 | 2 |

Some people leave the 0 out and just move the second line one place to the left. It's the same thing. Write the 0 until you never forget it.

If there's a 0 inside, as in $`214 \times 306`$, its line would be only zeros. Skip it, but keep the places: the 3 is worth 300, so its line starts with **two** zeros.

```math
214 \times 306 = 214 \times 6 + 214 \times 300 = 1284 + 64200 = 65484
```

## Is it right?

- **Estimate**: $`47 \times 36 \approx 50 \times 40 = 2000`$. 1,692 fits, 16,920 wouldn't.
- **Look at the last digit**: $`7 \times 6 = 42`$, so the product has to end in 2.
- **Swap** the factors and do it again, if it's important.

> [!TIP]
> `boxes(23, 14)` ([try it](/math#boxes%2823%2C%2014%29)) draws the boxes as a table, and `column(47 * 36)` ([try it](/math#column%2847%20%2A%2036%29)) does it the short way.

## Practice

Do them on paper, with boxes or in the short way.

1. $`6 \times 34`$
2. $`12 \times 13`$
3. $`27 \times 45`$
4. $`63 \times 58`$
5. $`125 \times 24`$
6. $`307 \times 52`$
7. $`99 \times 47`$. There's a fast way.
8. How many boxes do you get for a number with three digits times a number with three digits, if no digit is 0?
9. A phone screen has 1,080 columns and 2,400 rows of dots. How many dots are that?

:::solution Answers
1. $`204`$: $`180 + 24`$
2. $`156`$: $`100 + 30 + 20 + 6`$
3. $`1215`$: $`135 + 1080`$
4. $`3654`$: $`504 + 3150`$
5. $`3000`$. In the head: $`125 \times 8 \times 3`$.
6. $`15964`$: $`614 + 15350`$
7. $`4653`$. It's $`100 \times 47`$, less one 47: $`4700 - 47`$.
8. $`9`$. Each of the three parts meets three others.
9. $`2592000`$, about two and a half million. $`108 \times 24 = 2592`$, and then three zeros.
:::

## Self-check

> [!CHECK]
> - Where are the four boxes of $`47 \times 36`$ in the short way?
> - Why does the second line start with a 0?
> - Which digit does $`438 \times 57`$ end in?

## Checkpoint

You can multiply anything. The way back is division, and it has two faces: [AR11](/tracks/arithmetic/ar11-share-it-out).

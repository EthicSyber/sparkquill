---
title: "AL21: More, less, at least, at most"
group: "Unit 3: Inequalities"
summary: Read the four signs, test a number, and draw all the solutions of an inequality on a number line.
---
## What you'll learn

- what $`<`$, $`>`$, $`\le`$ and $`\ge`$ say
- why an inequality has endlessly many solutions
- how to draw all of them in one picture

## A claim about more or less

An equation says that two sides are equal. Most real questions are looser: a lift carries **at most** 8 people, a password needs **at least** 12 characters. An **inequality** says which side is larger:

| Sign | Read it as | With 5 |
|---|---|---|
| $`x < 5`$ | x is less than 5 | 5 itself doesn't count |
| $`x > 5`$ | x is greater than 5 | 5 itself doesn't count |
| $`x \le 5`$ | x is less than **or equal to** 5 | 5 counts |
| $`x \ge 5`$ | x is greater than **or equal to** 5 | 5 counts |

The sign is open toward the larger side and points at the smaller one. The line below $`\le`$ and $`\ge`$ is what's left of an equals sign.

## Test a number

Like an equation, an inequality is a claim you can test. Take $`2x + 1 > 7`$:

- For $`x = 5`$ it says $`11 > 7`$. That's true, so 5 is a solution.
- For $`x = 3`$ it says $`7 > 7`$. That's false: 7 isn't more than itself.
- For $`x = 3.1`$ it says $`7.2 > 7`$. That's true.

So 5 works, 3.1 works, and so do 4, 100 and 3.0001. There's no list of all solutions, because every number to the right of 3 is one. That's why we draw them.

## The number line

Numbers grow from left to right. "Less" means "further left", also below zero: $`-4 < -1`$, because $`-4`$ is further left.

```graph
alt: A number line from -5 to 5. A thick line starts at 2 with a hollow end and goes on to the right forever.
title: x > 2
number line: -5..5
mark x > 2
```

```graph
alt: A number line from -5 to 5. A thick line starts at 2 with a filled end and goes on to the right forever.
title: x >= 2
number line: -5..5
mark x >= 2
```

- A **hollow** end means: up to here, but this number itself doesn't count ($`<`$ and $`>`$).
- A **filled** end means: this number counts too ($`\le`$ and $`\ge`$).
- The arrow means that it never stops.

Move the end and see what stays the same:

```graph
alt: A number line where a slider moves the end of the part that is less than or equal to a.
number line: -5..5
slider a = -1 (-4..4 step 0.5)
mark x <= a
show "The end" = a
```

> [!TIP]
> When x stands on the left, the sign itself is the arrow: $`x < 2`$ goes left, $`x > 2`$ goes right.

## Turn the whole thing around

"3 is less than x" and "x is greater than 3" are the same claim. You may swap the sides when you turn the sign with them: $`3 < x`$ is $`x > 3`$. Do that first whenever x stands on the right, then the tip above works.

> [!PITFALL]
> Swapping the sides without the sign changes the meaning. $`4 > x`$ is $`x < 4`$, not $`x > 4`$. Test it with 0: $`4 > 0`$ is true, and so is $`0 < 4`$.

## Words into signs

| Words | Sign |
|---|---|
| more than, over, above | $`>`$ |
| less than, under, below | $`<`$ |
| at least, no less than, minimum | $`\ge`$ |
| at most, no more than, up to, maximum | $`\le`$ |

> [!PITFALL]
> "At least" sounds small but means **or more**. "You must be at least 16" is $`a \ge 16`$. When you aren't sure, ask whether the number itself is allowed, and whether a larger one is.

## Practice

1. Is $`-3`$ a solution of $`x > -5`$?
2. Is $`4`$ a solution of $`3x - 2 < 10`$?
3. Is $`4`$ a solution of $`3x - 2 \le 10`$?
4. Draw $`x < 1`$ on a number line.
5. Draw $`x \ge -2`$ on a number line.
6. Write $`7 > x`$ with x on the left.
7. Write $`-1 \le x`$ with x on the left.
8. A bag may weigh at most 23 kg. Write it with a sign, with $`w`$ for the weight.
9. You need more than 50 points to pass. Write it with a sign, with $`p`$ for the points.

:::solution Answers
1. Yes. $`-3`$ is to the right of $`-5`$, so $`-3 > -5`$.
2. No. It says $`10 < 10`$, and a number isn't less than itself.
3. Yes. It says $`10 \le 10`$, and equal is allowed.
4. A hollow end at 1, and the line goes to the left.
5. A filled end at $`-2`$, and the line goes to the right.
6. $`x < 7`$
7. $`x \ge -1`$
8. $`w \le 23`$. A bag of exactly 23 kg is fine.
9. $`p > 50`$. With exactly 50 points you don't pass.
:::

## Self-check

> [!CHECK]
> - What's the difference between a hollow and a filled end?
> - Why can't you write down all solutions of $`x > 2`$ as a list?
> - Which sign is "no less than"?

## Checkpoint

You can read, test and draw an inequality. Next: [AL22](/tracks/algebra/al22-solve-an-inequality), where x isn't alone yet.

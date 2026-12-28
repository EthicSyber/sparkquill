---
title: "AR51: Walk the line"
group: "Unit 4: Negative numbers"
summary: Add numbers below zero with your feet: plus goes to the right, minus to the left.
---
## What you'll learn

- how to add on the number line with negative numbers
- what happens when you add a negative number
- how to go past zero in two steps

## Right and left

It's $`-3`$ degrees, and it gets 5 degrees warmer. Start at $`-3`$ and go 5 steps to the right:

```graph
alt: A number line from -5 to 5. A jump of 5 leads from -3 to 2.
number line: -5..5
y: -0.9..1.6
xstep: 1
curve (-0.5 + 2.5cos(t), 0.9sin(t)) for t in 0..pi
text (-0.5, 1.2) "+5"
point (-3, 0)
point (2, 0)
```

You arrive at 2, so $`-3 + 5 = 2`$.

> [!NOTE]
> - **Add a positive number**: go to the **right**.
> - **Add a negative number**: go to the **left**.

## Add something negative

What is $`4 + (-6)`$? Think of money. You have 4 euros, and then a debt of 6 euros **comes on top**. Of course you have less than before. So you go 6 to the left, from 4 to $`-2`$:

```graph
alt: A number line from -5 to 5. A jump of 6 to the left leads from 4 to -2.
number line: -5..5
y: -0.9..1.6
xstep: 1
curve (1 + 3cos(t), 0.9sin(t)) for t in 0..pi
text (1, 1.2) "-6"
point (4, 0)
point (-2, 0)
```

```math
4 + (-6) = 4 - 6 = -2
```

Adding a debt of 6 is the same as losing 6. So **plus and minus together are a minus**.

The brackets are there because two signs shouldn't stand right next to each other. They don't do anything else.

> [!PITFALL]
> Adding doesn't always make a number larger. That was only so as long as you added positive numbers.

## Stop at zero

If you cross zero, make two jumps, as in [AR3](/tracks/arithmetic/ar03-make-a-ten) with the next ten. *$`-8 + 13`$:* 8 steps bring you to 0, and 5 of the 13 are left. So it's 5.

*$`-8 + 3`$:* 3 steps aren't enough to reach 0. You're still 5 away: $`-5`$.

## Both negative

*$`-4 + (-3)`$:* you start on the left and go even further to the left. A debt of 4 and a debt of 3 are a debt of 7: $`-7`$.

> [!TIP]
> `walk(-3 + 5)` ([try it](/math#walk%28-3%20%2B%205%29)) tells you every step of the way. It works with longer sums, too.

## Practice

1. $`-6 + 4`$
2. $`-2 + 9`$
3. $`5 + (-3)`$
4. $`3 + (-7)`$
5. $`-5 + (-6)`$
6. $`-12 + 12`$
7. $`-7 + 0`$
8. Which number is missing? $`-4 + \square = 3`$

Find the number:

9. You owe 25 euros and earn 40 euros. How many euros do you have after you've paid what you owe?

:::solution Answers
1. $`-2`$. The 4 steps don't reach 0.
2. $`7`$: 2 steps to 0, and 7 more
3. $`2`$
4. $`-4`$: 3 steps to 0, and 4 more
5. $`-11`$
6. $`0`$. They're opposites.
7. $`-7`$
8. $`7`$: 4 steps to 0, and 3 more
9. $`15`$: $`-25 + 40`$
:::

## Self-check

> [!CHECK]
> - In which direction do you go when you add -4?
> - Why is 4 + (-6) the same as 4 - 6?
> - When does a sum with a negative number end up at 0?

## Checkpoint

For small numbers, walking is perfect. For $`-250 + 387`$, you'd be on your way for a while. In [AR52](/tracks/arithmetic/ar52-debts-and-money), you find the shortcut.

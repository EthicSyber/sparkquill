---
title: "DM65: What's left over"
group: "Unit 5: Whole numbers and primes"
summary: Every division has exactly one rest, and that small number is worth keeping.
---
## What you'll learn

- how to divide with a rest, also below 0
- what "mod" is
- where you use rests every day

## One way to divide

> [!NOTE]
> For every whole number $`a`$ and every whole number $`n \ge 1`$, there's exactly one pair $`q`$ and $`r`$ with
>
> ```math
> a = q \cdot n + r \quad \text{and} \quad 0 \le r < n
> ```
>
> $`q`$ is the **quotient**, and $`r`$ is the **rest** (or remainder).

For 100 and 7: $`100 = 14 \cdot 7 + 2`$. The rest is 2.

> *Why is there only one?* Say $`a = qn + r = q'n + r'`$. Then $`r - r' = (q' - q) \cdot n`$, so $`n`$ divides the difference of the rests. But both of them are between 0 and $`n - 1`$, so they're less than $`n`$ apart. The only multiple of $`n`$ that's so close to 0 is 0 itself. ∎

The quotient is written $`\lfloor \frac{a}{n} \rfloor`$, the fraction rounded **down**. And for the rest, there's a short name: $`a \bmod n`$. You've seen it in the secret code of [DM24](/tracks/discrete-math/dm24-there-and-back).

## Below zero

What's $`-7 \bmod 5`$? The rest can't be negative. So go **down** to the next multiple of 5, and that's $`-10`$:

```math
-7 = (-2) \cdot 5 + 3
```

The rest is 3. On a number line, you always count from the next multiple on the left.

```graph
alt: A number line from -10 to 5 with the multiples of 5 marked. From -10, an arrow goes 3 steps to the right to -7. From 0, another arrow goes 3 steps to the right to 3.
grid: none
x: -11.5..6.5
y: -1.5..1.8
segment (-11, 0) (6, 0)
vector (-10, 0.5) (-7, 0.5)
vector (0, 0.5) (3, 0.5)
text (-8.5, 1) "3"
text (1.5, 1) "3"
point (-10, 0) "-10"
point (-7, 0) "-7"
point (-5, 0) "-5"
point (0, 0) "0"
point (3, 0) "3"
point (5, 0) "5"
```

> [!PITFALL]
> Programming languages don't agree here. In Python, `-7 % 5` is 3, as in math. In C, Java and JavaScript, it's `-2`, because they round toward 0. If a number could be negative, write `((a % n) + n) % n` there.

## Rests at work

**The day of the week.** Today is Monday. Which day is it in 100 days? The days repeat every 7, and $`100 \bmod 7 = 2`$. So it's Wednesday.

**The time.** It's 22:00, and a download takes 50 hours. $`(22 + 50) \bmod 24 = 72 \bmod 24 = 0`$, so it's done at midnight.

**Sharing work.** A web service has 8 servers. The user with the number 4711 goes to server $`4711 \bmod 8 = 7`$. No list, no memory, and the users are spread evenly.

**Going around.** The last place in a list with 5 entries is 4, if you count from 0. The next place after 4 should be 0 again: $`(4 + 1) \bmod 5 = 0`$. Every carousel on a web page works like that.

## Same rest

Two numbers have the same rest exactly when $`n`$ divides their difference. 100 and 23 both have the rest 2 for 7, and $`100 - 23 = 77`$. That's the relation from [DM26](/tracks/discrete-math/dm26-the-same-in-a-way). It gets its own way of calculating in [DM73](/tracks/discrete-math/dm73-around-the-clock).

> [!TIP]
> `mod(-7, 5)` ([try it](/math#mod%28-7%2C%205%29)) does it for you. It also shows the line that proves it.

## Practice

What's the rest?

1. 50 divided by 8
2. 1000 divided by 9
3. $`-1`$ divided by 10
4. $`-23`$ divided by 6
5. 5 divided by 12

Think:

6. It's Friday. Which day is it in 45 days?
7. How many whole numbers from 1 to 100 leave the rest 4 when you divide them by 7?
8. A number leaves the rest 7 for 12. Which rest does it leave for 4?
9. A number leaves the rest 3 for 5. Do you know the rest for 10?

:::solution Answers
1. $`2`$, because $`50 = 6 \cdot 8 + 2`$.
2. $`1`$, because $`1000 = 111 \cdot 9 + 1`$.
3. $`9`$, because $`-1 = (-1) \cdot 10 + 9`$.
4. $`1`$, because $`-23 = (-4) \cdot 6 + 1`$.
5. $`5`$. The quotient is 0.
6. Monday, because $`45 = 6 \cdot 7 + 3`$.
7. $`14`$: 4, 11, 18, up to 95.
8. $`3`$. $`12k + 7 = 4(3k + 1) + 3`$.
9. No. It's 3 or 8.
:::

## Self-check

> [!CHECK]
> - Why is there only one rest?
> - What's $`-1 \bmod n`$?
> - When do two numbers have the same rest?

## Checkpoint

The digits of a number are rests, too. Once you see that, you can write numbers with other digits, as computers do. Go to [DM66](/tracks/discrete-math/dm66-other-digits).

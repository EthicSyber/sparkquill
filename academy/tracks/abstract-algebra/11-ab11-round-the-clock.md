---
title: "AB11: Round the clock"
group: "Unit 1: Symmetry and groups"
summary: The simplest groups are clocks. How far do you get if you always go on by the same amount?
---
## What you'll learn

- the group of a clock with $`n`$ numbers
- how often you can go on until you're back at 0
- which numbers reach every place

## Add on a clock

It's 9 o'clock. In 5 hours, it's 2. On a clock with 12 numbers, 9 and 5 make 2, because 14 is too far and you take away 12.

> [!NOTE]
> $`Z_n`$ is the clock with the numbers from 0 to $`n - 1`$. You add as usual, and only keep the rest after dividing by $`n`$.

You know such calculations from [DM73](/tracks/discrete-math/dm73-around-the-clock). It's a group: 0 does nothing, and 5 is undone by 7, because together they're 12, so 0. And it's commutative, because adding is.

```math
9 + 5 \equiv 2 \pmod{12}
```

The turns of a polygon are the same thing. A quarter turn is 1 on a clock with 4 numbers, and three quarters are 3.

## Always the same step

Start at 0, and go 8 on, again and again:

```graph
alt: A clock with the numbers 0 to 11. Starting at 0, steps of 8 lead to 8, then to 4, and back to 0. They make a triangle.
title: Always 8 hours on
grid: none
x: -2.3..2.3
y: -2.1..2.1
circle (0, 0) 1.5
text (0, 1.8) "0"
text (0.9, 1.5588) "1"
text (1.5588, 0.9) "2"
text (1.8, 0) "3"
text (1.5588, -0.9) "4"
text (0.9, -1.5588) "5"
text (0, -1.8) "6"
text (-0.9, -1.5588) "7"
text (-1.5588, -0.9) "8"
text (-1.8, -0) "9"
text (-1.5588, 0.9) "10"
text (-0.9, 1.5588) "11"
vector (0, 1.5) (-1.299, -0.75)
vector (-1.299, -0.75) (1.299, -0.75)
vector (1.299, -0.75) (0, 1.5)
```

After 3 steps, you're back at 0. In the last lessons, that was the **order**: how often you do something until you're home. On this clock, 8 has the order 3.

What about the others? You're back when the steps add up to a multiple of 12. For 8, that's 24, the least common multiple of 8 and 12. And $`\frac{24}{8} = 3`$. There's a shorter way to write it:

> [!NOTE]
> On the clock with $`n`$ numbers, $`k`$ has the order $`\dfrac{n}{\gcd(k, n)}`$.

| Step | Shared with 12 | Order |
|---|---|---|
| 1 | 1 | 12 |
| 2 | 2 | 6 |
| 3 | 3 | 4 |
| 4 | 4 | 3 |
| 5 | 1 | 12 |
| 6 | 6 | 2 |

## Who reaches everything?

With steps of 5, you get to 5, 10, 3, 8, 1, 6, 11, 4, 9, 2, 7 and 0. That's **every** number. It works, because 5 and 12 share no factor. A member that reaches everything is called a **generator**.

On the clock with 12 numbers, there are four of them: 1, 5, 7 and 11. In [DM79](/tracks/discrete-math/dm79-strangers-to-n), you counted such numbers with $`\varphi(n)`$. Here, $`\varphi(12) = 4`$.

You can **hear** this. The 12 notes of a piano's octave are a clock. A step of 7 notes is a fifth. Because 7 and 12 share no factor, going up by fifths takes you through all 12 notes. That's the circle of fifths, and it's the reason why you can tune a piano with it. With steps of 4, a major third, you're back after 3 notes.

> [!PITFALL]
> On a clock, you add. So "$`a`$ three times" means $`3a`$, and not $`a^3`$. The order of 8 is 3, because $`8 + 8 + 8 = 24`$ is 0 on the clock.

> [!TIP]
> `around(8, 12)` ([try it](/math#around%288%2C%2012%29)) shows the way around, and `generators(12)` ([try it](/math#generators%2812%29)) lists the order of every number.

## Practice

What's the order?

1. 3 on the clock with 12 numbers
2. 10 on the clock with 15 numbers
3. 7 on the clock with 20 numbers
4. 0 on the clock with 9 numbers

And now:

5. What undoes 5 on the clock with 16 numbers?
6. How many numbers on the clock with 10 numbers reach everything?
7. Does 6 reach every number on the clock with 9 numbers?
8. You take a pill every 9 hours, for the first time at 8 in the morning. After how many hours do you take one at 8 in the morning again?
9. A star with 5 points: you connect every second of 5 dots on a circle, without lifting the pen, and you reach all of them. Does it work the same way with every second of 6 dots?

:::solution Answers
1. $`4`$, because $`\frac{12}{3} = 4`$.
2. $`3`$. They share 5, and $`\frac{15}{5} = 3`$.
3. $`20`$. They share no factor.
4. $`1`$. You're home already.
5. $`11`$, because $`5 + 11 = 16`$.
6. $`4`$: 1, 3, 7 and 9.
7. No. They share 3, so it only reaches 0, 6 and 3.
8. $`72`$ hours. The order of 9 on the clock with 24 numbers is $`\frac{24}{3} = 8`$, and $`8 \cdot 9 = 72`$.
9. No. 2 and 6 share a factor, so you only reach 3 dots.
:::

## Self-check

> [!CHECK]
> - What's the order of $`k`$ on the clock with $`n`$ numbers?
> - When does a step reach every number?
> - Why do fifths lead through all 12 notes?

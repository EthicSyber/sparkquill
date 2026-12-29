---
title: "NM0: Almost three tenths"
group: "Unit 1: Rounding and errors"
summary: A computer adds 0.1 and 0.2 and misses. Here's why nobody noticed, and why it still matters.
---
## What you'll learn

- why a computer gets 0.1 + 0.2 a tiny bit wrong
- what this track is about
- why a wrong answer can still be a good one

## A strange sum

Open Python, or the console of your browser, and type:

```python
>>> 0.1 + 0.2
0.30000000000000004
```

That's not a mistake in the program. Nearly every language says the same, on nearly every computer. And yet, $`0.1 + 0.2 = 0.3`$, as you've known for a long time.

The reason is simple. A computer has only so much room for a number. It keeps about 16 digits, and the rest is cut off. That's plenty for most numbers, but a computer counts in base 2, and in base 2, 0.1 has digits that never end. So it never had 0.1 in the first place. It had the closest number that fits:

```text
0.1000000000000000055511151231257827...
```

> **A computer calculates with numbers that are almost right.**

## You do it, too

You've done this yourself. How much is $`\frac{1}{3}`$ on paper? You write 0.333 and stop at some point. Then three thirds are suddenly 0.999:

```math
0.333 + 0.333 + 0.333 = 0.999
```

You know that this should be 1, and you don't worry. You cut off some digits, and that has a price. A computer does the same with every number and at every step, a few billion times a second.

## Is that bad?

Mostly not. The error above is in the 17th digit. If you measured the way from here to the moon with that precision, you'd be off by less than the width of a hair.

But errors can **grow**. A few harmless steps, one after the other, can turn an error in the 17th digit into one in the first. Then the computer shows you a number that looks as good as any other, and nothing about it is true. That's what the first unit is about: where errors come from, when they grow, and how you stop them.

## Good enough, on purpose

The rest of the track turns this around. Most problems of the real world have no neat answer. There's no formula for the solution of $`x = \cos x`$, none for the area below the bell curve, and none for the path of three planets. But there are ways to get closer and closer, until the answer is good enough for a bridge, a weather report or a flight to Mars.

This part of mathematics is called **numerical methods**. Its question isn't "what's the exact answer?" but two others:

- How do you get close?
- How do you **know** that you're close?

> [!TIP]
> `stored(0.1)` ([try it](/math#stored%280.1%29)) shows what a computer keeps instead of 0.1, digit by digit.

> [!NOTE]
> The tools on this page know the difference. When you type $`0.1 + 0.2`$ there, they work with fractions and say 0.3. When a tool shows what a computer does, it says so.

## Practice

1. Which language says that $`0.1 + 0.2`$ is exactly 0.3: Python, JavaScript or neither?
2. You round $`\frac{1}{3}`$ to 0.33. What's 0.33, taken three times?
3. How much is missing to 1 then?
4. You round $`\frac{2}{3}`$ to 0.667. What's 0.667, taken three times?
5. You round $`\frac{1}{6}`$ to 0.17. What do you get for six sixths?
6. How far is that from 1?
7. About how many digits of a number does a computer keep: 6, 16 or 60?
8. A counter adds 0.1 a hundred times, but it stores 0.09 instead of 0.1. What does it show?
9. How much should it show?

:::solution Answers
1. Neither. Both count in base 2, and there, neither of the two numbers ends.
2. $`0.99`$. $`3 \cdot 0.33`$
3. $`0.01`$. $`1 - 0.99`$
4. $`2.001`$. A little too much this time, because you rounded up.
5. $`1.02`$. $`6 \cdot 0.17`$
6. $`0.02`$. A small error in one piece, taken six times
7. $`16`$. Sometimes it's 15, and sometimes 17.
8. $`9`$. $`100 \cdot 0.09`$
9. $`10`$. A small error at each step adds up.
:::

## Self-check

> [!CHECK]
> - Why isn't $`0.1 + 0.2`$ exactly 0.3 on a computer?
> - When is a tiny error dangerous?
> - What are the two questions of this track?

## Checkpoint

You know that a computer is almost always a little off. Next, you'll measure how much. [NM1](/tracks/numerical-methods/nm01-how-wrong-is-it).

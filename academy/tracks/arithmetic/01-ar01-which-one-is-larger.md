---
title: "AR1: Which one is larger?"
group: "Unit 1: Whole numbers"
summary: Compare two numbers from the left, put them on a line, and use the signs for less and greater.
---
## What you'll learn

- how to compare numbers of any length
- what the signs $`<`$ and $`>`$ say
- how to put numbers on a line

## More digits win

Which is larger, 998 or 1,002? You don't need to calculate. 1,002 has four digits, so it has at least one thousand. 998 hasn't a single one.

> [!NOTE]
> 1. The number with **more digits** is larger (without zeros at the front).
> 2. With **equally many digits**, compare them from the left. The first place where they differ decides.

*4,507 or 4,570?* The thousands are the same, 4 and 4. So are the hundreds, 5 and 5. The tens differ: 0 is less than 7. So 4,507 is smaller, and the 7 at its end can't save it any more.

Why from the left? One more ten is worth more than all the ones together could ever be, because the ones only go up to 9. The bigger place always wins.

## Two signs

- $`4507 < 4570`$ is read "4,507 is **less than** 4,570".
- $`4570 > 4507`$ is read "4,570 is **greater than** 4,507".

Both say the same thing. The sign is always open toward the larger number, like a mouth that wants the bigger piece.

If two numbers are the same, you write $`=`$, such as $`3 + 4 = 7`$. It doesn't mean "here comes the answer". It means: **both sides are worth the same**. That's why $`7 = 3 + 4`$ is just as right.

## Numbers on a line

Put the numbers on a line, with the same distance from each one to the next. Smaller ones are on the left, larger ones on the right.

```graph
alt: A number line from 0 to 100 with points at 35, 62 and a point that you can move with a slider.
number line: 0..100
xstep: 10
slider n = 48 (0..100 step 1)
point (35, 0) "35"
point (62, 0) "62"
point (n, 0) "n"
show "n" = n
```

Move the point. As long as it's to the right of 35 and to the left of 62, it's **between** them. You can write that in one go: $`35 < n < 62`$.

The line also shows how far apart two numbers are. 35 and 62 are neighbors on a line up to 1,000, and far apart on a line up to 100. "Large" always depends on what you compare with.

## In order

To sort a list, group the numbers by length first. Then compare those of the same length.

*Sort 1,120, 987, 1,102 and 1,012.* 987 has three digits, so it's first. The others start with 1. Their hundreds are 1, 1 and 0, so 1,012 is next. The last two differ in the tens: 0 and 2. So 987, 1,012, 1,102, 1,120.

> [!PITFALL]
> Computers sometimes sort numbers like words: 1, 10, 100, 2, 20. A file called "photo10" then stands in front of "photo2". They compare the first letter, and don't care about the number of digits. With "photo02", it works.

> [!TIP]
> `compare(4507, 4570)` ([try it](/math#compare%284507%2C%204570%29)) tells you which digit decides.

## Practice

Write $`<`$, $`>`$ or $`=`$ between them:

1. 7,089 and 7,098
2. 12,000 and 9,999
3. $`40 + 7`$ and $`7 + 40`$

Find the number:

4. Which number comes right before 5,000?
5. What's the smallest number with four digits?
6. Which whole number lies in the middle between 20 and 30?
7. What's the largest number that you can make from the digits 3, 0, 8 and 5, each used once?
8. And the smallest one with four digits?
9. How many whole numbers are between 10 and 15, without these two?

:::solution Answers
1. $`7089 < 7098`$. The tens decide: 8 is less than 9.
2. $`12000 > 9999`$. Five digits against four.
3. $`40 + 7 = 7 + 40`$. Both are 47.
4. $`4999`$
5. $`1000`$
6. $`25`$. It's 5 away from both.
7. $`8530`$. Put the largest digit in the place that's worth the most.
8. $`3058`$. A 0 can't be at the front, so the 3 goes there, and then the smallest digits first.
9. $`4`$: 11, 12, 13 and 14.
:::

## Self-check

> [!CHECK]
> - Why do you compare from the left, and not from the right?
> - What does the sign $`=`$ really say?
> - How do you write "n is between 5 and 9" with two signs?

## Checkpoint

You can put any numbers in order. Often, you don't even need the exact number. In [AR2](/tracks/arithmetic/ar02-close-enough), you make numbers simpler without lying about them.

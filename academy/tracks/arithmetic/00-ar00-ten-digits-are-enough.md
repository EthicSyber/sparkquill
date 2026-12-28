---
title: "AR0: Ten digits are enough"
group: "Unit 1: Whole numbers"
summary: Why the place of a digit decides what it's worth, and how to read numbers of any size.
---
## What you'll learn

- what each digit of a number is worth
- why there's a 0
- how to read a long number aloud

## Count in bundles

Here's a heap of matches. How many are there? If you count one by one and somebody talks to you, you start again. So people make bundles: ten matches make a bundle, ten bundles make a box, ten boxes make a crate.

| Crates | Boxes | Bundles | Matches |
|---|---|---|---|
| 2 | 4 | 0 | 7 |

You can say how many there are by reading the row: 2 4 0 7. That's 2,407 matches.

This is all there is to our numbers. There are only ten **digits**, 0 to 9, and still you can write any number with them. When a place is full, ten of it become one of the next place.

> [!NOTE]
> The **place** of a digit decides what it's worth. From right to left, the places are worth 1, 10, 100, 1,000 and so on. Each place is worth ten times as much as the one to its right.

So the 4 in 2,407 isn't four. It's four hundred:

```math
2407 = 2000 + 400 + 0 + 7
```

This is the **expanded form** of the number: every digit with its full worth.

## What the 0 is for

There are no bundles in the table above. Why write a 0 at all? Leave it out, and you get 247, a completely different number. The 0 says: *nothing here, but this place exists.* It pushes the 2 and the 4 to where they belong.

At the very front, a 0 pushes nothing. 0247 is just 247.

> [!PITFALL]
> "Three thousand and fifty" isn't 3,50 or 30,050. Fill the places one by one: 3 thousands, 0 hundreds, 5 tens, 0 ones. It's 3,050.

## Read a long number

Long numbers are read in **groups of three**, and that's what the commas are for. Each group is a number up to 999, followed by its name.

| Group | thousands | (no name) |
|---|---|---|
| 40,507 | 40 | 507 |
| 218,036 | 218 | 36 |

So 40,507 is *forty thousand five hundred seven*. For longer numbers, the names go on: **thousand, million, billion, trillion**. Each one is a thousand times as much as the one before.

*What's 1,200,034?* The groups are 1, 200 and 034: one million two hundred thousand thirty-four.

How large is a million? A million seconds are about 11 and a half days. A billion seconds are almost 32 years. The names sound alike. The numbers aren't.

> [!TIP]
> `places(40507)` ([try it](/math#places%2840507%29)) shows what each digit is worth, and `words(1200034)` ([try it](/math#words%281200034%29)) reads a number for you.

## Practice

1. What's the 7 worth in 4,732?
2. What's the 3 worth in 53,018?
3. $`6000 + 80 + 2`$ is the expanded form of which number?
4. Write five thousand and nine with digits.
5. Write twelve thousand three hundred forty with digits.
6. How many hundreds are in 1,000?
7. How many tens are there in 460, all in all?
8. What's the largest number with three digits?
9. In 2,222, how many times as much as the last 2 is the 2 next to it worth?

:::solution Answers
1. $`700`$. It's in the hundreds place.
2. $`3000`$. From the right: 8 ones, 1 ten, 0 hundreds, 3 thousands.
3. $`6082`$. There are no hundreds, so a 0 holds that place.
4. $`5009`$. No hundreds and no tens: two zeros.
5. $`12340`$. The group in front is 12, the group behind it 340.
6. $`10`$. Ten of a place make one of the next place.
7. $`46`$. The 4 hundreds are 40 tens, and there are 6 more. (The digit in the tens place is just the 6.)
8. $`999`$. One more, and you need a fourth place.
9. $`10`$. One is worth 20, the other one 2.
:::

## Self-check

> [!CHECK]
> - What does the place of a digit tell you?
> - What would go wrong without a 0?
> - Where do you put the commas in 7050000, and how do you read it?

## Checkpoint

You can read any number and say what each digit is worth. In [AR1](/tracks/arithmetic/ar01-which-one-is-larger), you put two numbers next to each other and decide which one is larger.

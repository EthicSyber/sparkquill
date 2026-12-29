---
title: "NM2: Digits that count"
group: "Unit 1: Rounding and errors"
summary: How many digits of a number can you trust, and how many should you write down?
---
## What you'll learn

- which digits of a number count
- how to round to three significant digits
- why a long answer can be a lie

## Zeros in front don't count

How exact is 0.0042 meters? You could also call it 4.2 millimeters, and then the zeros in front are gone. They only say where the point is. What you know about the number is in the 4 and the 2.

> **The significant digits of a number start at the first digit that isn't 0.**

So 0.0042 has 2 significant digits, 3.14 has 3, and 20.05 has 4. Zeros **between** other digits count. Zeros at the **end**, after a point, count too: whoever writes 2.50 instead of 2.5 wants to say that they've checked the last digit.

## Round to so many digits

To round 0.0040371 to 3 significant digits:

1. Go to the first digit that isn't 0. That's the 4.
2. Count 3 digits from there: 4, 0, 3.
3. Look at the next one. It's a 7, so round up: 0.00404.

The same with a large number: 12345 with 2 significant digits is 12000. Here, the zeros only fill up the places. Did somebody count exactly 12000, or round? You can't see it. That's why scientists write $`1.2 \cdot 10^4`$. In this form, only digits that count are left.

## Digits and the relative error

Significant digits and the relative error tell the same story. With 3 significant digits, the last digit is off by half a unit at most:

| Number | Off by at most | Relative error |
|---|---|---|
| 1.00 | 0.005 | 0.5% |
| 5.00 | 0.005 | 0.1% |
| 9.99 | 0.005 | about 0.05% |

So 3 digits always mean "off by half a percent at most", no matter where the point is. Each more digit makes that ten times better.

> **With $`n`$ significant digits, the relative error is at most $`5 \cdot 10^{-n}`$.**

> [!PITFALL]
> A ruler shows that a circle is 12.3 centimeters wide. Your calculator says that its area is 118.8228881404 square centimeters. Only the first 3 digits are worth something: about 119. The others weren't measured. They only look clever.

## A rule of thumb

- When you **multiply or divide**, the result has about as many good digits as the worst of the numbers that go in.
- When you **add**, look at the places after the point: $`12.1 + 0.0345`$ is $`12.1345`$, but you know the first number only up to one place after the point, so say 12.1.
- Round **once**, at the end. If you round after every step, you pay every time.

> [!TIP]
> `sigfigs(0.0040371, 3)` ([try it](/math#sigfigs%280.0040371%2C%203%29)) rounds step by step, and `precisely(sqrt(2), 40)` ([try it](/math#precisely%28sqrt%282%29%2C%2040%29)) shows 40 digits of a value, if you ever need them.

## Practice

1. How many significant digits does 0.00506 have?
2. And 70.30?
3. Round 0.0278 to 2 significant digits.
4. Round 987654 to 3 significant digits.
5. Round $`\frac{2}{3}`$ to 4 significant digits.
6. Round 0.99951 to 3 significant digits.
7. A rectangle is 2.1 by 3.45 meters. What's its area, with as many digits as make sense?
8. A number has 5 significant digits. What's the largest relative error, as a decimal?
9. Write 0.00031 as a number from 1 to 10, times a power of ten.

:::solution Answers
1. $`3`$. The 5, the 0 between and the 6
2. $`4`$. The last 0 was written on purpose.
3. $`0.028`$. After 2 and 7 comes an 8, so round up.
4. $`988000`$. After 987 comes a 6.
5. $`0.6667`$. After four times 6 comes another 6.
6. $`1`$. You'd write 1.00, to show that 3 digits count.
7. $`7.2`$. It's 7.245, but 2.1 has only two good digits.
8. $`0.00005`$. $`5 \cdot 10^{-5}`$
9. $`3.1 \cdot 10^{-4}`$. The point moves by 4 places.
:::

## Self-check

> [!CHECK]
> - Which zeros count, and which don't?
> - What do 3 good digits say about the relative error?
> - Why should you round only at the end?

## Checkpoint

You can say how good a number is. Now find out why a computer can't even keep 0.1. For that, look behind the point in base 2. [NM3](/tracks/numerical-methods/nm03-base-two-after-the-point).

---
title: "AR20: As short as possible"
group: "Unit 2: Fractions"
summary: Divide the top and the bottom by the same number until there's nothing left to divide.
---
## What you'll learn

- how to shorten a fraction
- how to see quickly what a number can be divided by
- how to do it in one go

## Back to large pieces

Someone tells you: "I've already read $`\frac{60}{80}`$ of the book." That's right, but you'd rather hear "three quarters". It's the same number with smaller numbers in it.

In [AR19](/tracks/arithmetic/ar19-same-amount-other-pieces), you multiplied the top and the bottom by the same number. That works backward, too:

> [!NOTE]
> **Divide the top and the bottom by the same number, and the value of the fraction stays the same.** This is called *shortening*, *reducing* or *simplifying*.

```math
\frac{60}{80} = \frac{60 \div 10}{80 \div 10} = \frac{6}{8} = \frac{6 \div 2}{8 \div 2} = \frac{3}{4}
```

3 and 4 have nothing in common but the 1. So it's done: the fraction is **as short as possible**, or in **lowest terms**.

You don't have to find the largest number at once. Small steps lead to the same end.

## What can it be divided by?

You don't need to try everything. Often, the digits tell you.

| By | How you see it | Example |
|---|---|---|
| 2 | the last digit is 0, 2, 4, 6 or 8 | 138 |
| 5 | the last digit is 0 or 5 | 145 |
| 10 | the last digit is 0 | 130 |
| 3 | the sum of the digits can be divided by 3 | 144: 1 + 4 + 4 = 9 |
| 9 | the sum of the digits can be divided by 9 | 432: 4 + 3 + 2 = 9 |

Why does it work with 3? Take 144. The 100 is 99 and 1 more. The 40 is $`4 \times 9`$ and 4 more. The 99 and the 36 can be divided by 3 anyway. What's left is $`1 + 4 + 4`$, the digits.

*Shorten $`\frac{84}{126}`$.* Both are even, so divide by 2: $`\frac{42}{63}`$. The sums of the digits are 6 and 9, so divide by 3: $`\frac{14}{21}`$. Both are in the table of 7: $`\frac{2}{3}`$.

## In one go

You divided by 2, by 3 and by 7. All in all, that's by $`2 \times 3 \times 7 = 42`$. If you'd seen that at once, a single step would have been enough:

```math
\frac{84}{126} = \frac{84 \div 42}{126 \div 42} = \frac{2}{3}
```

42 is the largest number that divides both 84 and 126. It's their **greatest common divisor**.

There's a way to find it that is more than 2,000 years old. If a number divides both, it also divides their difference: $`126 - 84 = 42`$. And 42 goes into 84 twice. Done. You find more about this trick in [DM67](/tracks/discrete-math/dm67-euclids-shortcut), much later.

> [!PITFALL]
> You may only divide the **whole** top and the **whole** bottom. In $`\frac{2 + 5}{2 + 7}`$, you can't cross out the 2. It's $`\frac{7}{9}`$, not $`\frac{5}{7}`$.

## Always finish

An answer such as $`\frac{12}{18}`$ isn't wrong, but nobody sees at once that it's two thirds. So shorten the result at the end. In the quizzes here, both are accepted. At school, they often aren't.

> [!TIP]
> `shorten(84/126)` ([try it](/math#shorten%2884%2F126%29)) shows each step, and `gcd(84, 126)` ([try it](/math#gcd%2884%2C%20126%29)) finds the largest number that divides both.

## Practice

Shorten as much as possible:

1. $`\frac{6}{10}`$
2. $`\frac{15}{25}`$
3. $`\frac{24}{36}`$
4. $`\frac{18}{45}`$
5. $`\frac{70}{400}`$
6. $`\frac{48}{16}`$
7. $`\frac{105}{180}`$

Find the number:

8. What's the largest number that divides both 40 and 56?
9. 35 of 84 seats are taken. Which part is that, as short as possible?

:::solution Answers
1. $`\frac{3}{5}`$, divided by 2
2. $`\frac{3}{5}`$, divided by 5
3. $`\frac{2}{3}`$, divided by 12, or by 2, 2 and 3
4. $`\frac{2}{5}`$. The sums of the digits are both 9, so divide by 9.
5. $`\frac{7}{40}`$, divided by 10
6. $`3`$. $`48 \div 16 = 3`$, so it's a whole number.
7. $`\frac{7}{12}`$, divided by 5 and by 3
8. $`8`$. The difference is 16. 16 doesn't go into 40, but 8 goes into both.
9. $`\frac{5}{12}`$, divided by 7
:::

## Self-check

> [!CHECK]
> - When is a fraction as short as possible?
> - How do you see that 5,112 can be divided by 9?
> - Does a fraction get smaller when you shorten it?

## Checkpoint

You can write any fraction in its shortest form. In [AR21](/tracks/arithmetic/ar21-which-piece-is-larger), you find out which one of two fractions is larger.

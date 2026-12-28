---
title: "AR38: Digits that never stop"
group: "Unit 3: Decimals"
summary: See why some fractions have digits that repeat without end, and how to turn them back.
---
## What you'll learn

- why $`\frac{1}{3}`$ is 0.333…
- how to see before you divide whether the digits will end
- why 0.999… is 1

## One divided by three

- 3 doesn't fit into 1. Write 0, and the point.
- $`10 \div 3`$ is 3, rest 1.
- $`10 \div 3`$ is 3, rest 1.
- $`10 \div 3`$ is 3, rest 1.

The rest is the same as before, so everything after it is the same, too. It never stops. We write 0.333… and the three dots say: it goes on like this. In books, you also find a line over the part that repeats.

> [!NOTE]
> A **repeating decimal** has a digit or a group of digits that comes again and again, without end.

*$`\frac{5}{11}`$?* $`50 \div 11`$ is 4, rest 6. $`60 \div 11`$ is 5, rest 5. And 5 was where we started. So it's 0.454545… with the group 45.

*$`\frac{1}{6}`$?* $`10 \div 6`$ is 1, rest 4. $`40 \div 6`$ is 6, rest 4. So it's 0.1666… Here, only the 6 repeats.

## It has to end or repeat

If you divide by 7, the rest can only be 0, 1, 2, 3, 4, 5 or 6. If it's 0, you're done. If not, there are only six others. After six steps at the latest, one of them comes a second time, and from there on, it all repeats.

So **every** fraction is a decimal that ends or repeats. $`\frac{1}{7}`$ uses all six: 0.142857142857…

## When does it end?

A decimal that ends is tenths, hundredths or thousandths. So its bottom has to go into 10, 100, 1000 or further. These numbers are made only of 2s and 5s, because $`10 = 2 \times 5`$.

> [!NOTE]
> **Shorten the fraction first.** If its bottom is made only of 2s and 5s, the decimal ends. If there's any other prime number in it, it repeats.

- $`\frac{1}{8}`$ ends: $`8 = 2 \times 2 \times 2`$
- $`\frac{1}{40}`$ ends: $`40 = 2 \times 2 \times 2 \times 5`$
- $`\frac{1}{12}`$ repeats: there's a 3 in $`12 = 2 \times 2 \times 3`$.
- $`\frac{3}{12}`$ ends! Shortened, it's $`\frac{1}{4}`$.

> [!PITFALL]
> 0.33 isn't $`\frac{1}{3}`$. It's $`\frac{33}{100}`$, a bit less: $`3 \times 0.33 = 0.99`$. If you cut a repeating decimal, it's rounded. As a fraction, it stays exact, and that's why many people calculate with fractions as long as they can.

## And back

*Which fraction is 0.454545…?* Here's a trick. Take the number 100 times, and the point moves past one group: 45.454545… Now take the number away once. The endless tails are the same, so they disappear:

- 100 times it is 45.4545…
- 1 time it is 0.4545…
- 99 times it is 45.

So the number is $`\frac{45}{99} = \frac{5}{11}`$.

With one digit that repeats, take it 10 times, and it's ninths: 0.777… is $`\frac{7}{9}`$.

And 0.999…? That's $`\frac{9}{9} = 1`$. Not almost 1, but exactly 1. If you don't believe it: $`\frac{1}{3}`$ is 0.333…, and three of them are 0.999…, and also a whole one. It's two names for one number, just as 0.5 and 0.50.

> [!TIP]
> `todecimal(5/11)` ([try it](/math#todecimal%285%2F11%29)) stops when a rest comes back. `tofraction(0, 45)` ([try it](/math#tofraction%280%2C%2045%29)) turns 0.454545… into a fraction. In the second place are the digits that repeat.

## Practice

Which digits repeat? Write the group once.

1. $`\frac{2}{3}`$
2. $`\frac{2}{11}`$
3. $`\frac{5}{6}`$

Write it as a fraction, as short as possible:

4. 0.555…
5. 0.121212…
6. 0.666…

Find the number:

7. How many of these end: $`\frac{1}{16}`$, $`\frac{1}{15}`$, $`\frac{6}{15}`$, $`\frac{7}{25}`$, $`\frac{1}{9}`$?
8. Round $`\frac{2}{3}`$ to two digits after the point.
9. Which digit is at place 20 after the point of $`\frac{5}{11}`$, which is 0.454545…?

:::solution Answers
1. $`6`$: 0.666…
2. $`18`$: 0.181818…
3. $`3`$: 0.8333…
4. $`\frac{5}{9}`$
5. $`\frac{4}{33}`$: $`\frac{12}{99}`$, divided by 3
6. $`\frac{2}{3}`$: $`\frac{6}{9}`$, shortened
7. $`3`$. 16 is made of 2s, $`\frac{6}{15} = \frac{2}{5}`$, and 25 is made of 5s. The others have a 3 in the bottom.
8. $`0.67`$. The next digit is a 6, so it goes up.
9. $`5`$. The 4 stands at the places 1, 3, 5 and so on, and the 5 at the even ones.
:::

## Self-check

> [!CHECK]
> - Why does the division by 7 repeat after six digits at the latest?
> - How do you see that 1/50 ends?
> - Why is 0.33 not the same as 1/3?

## Checkpoint

You can go from fractions to decimals and back. Now it's time to calculate, and that's where decimals shine. In [AR39](/tracks/arithmetic/ar39-point-under-point), you add them.

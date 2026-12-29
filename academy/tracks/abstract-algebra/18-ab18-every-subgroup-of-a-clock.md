---
title: "AB18: Every subgroup of a clock"
group: "Unit 2: Inside a group"
summary: A clock has exactly one subgroup for each divisor. So the divisors tell you everything.
---
## What you'll learn

- how to find every subgroup of a clock
- why there's exactly one for each divisor
- what two of them share, and what they make together

## All of them

Which subgroups does $`Z_{12}`$ have? Try every number: $`\langle 1 \rangle`$ and $`\langle 5 \rangle`$ are everything, $`\langle 2 \rangle`$ and $`\langle 10 \rangle`$ are the even numbers, and so on. In the end, there are only six:

```graph
alt: The six subgroups of the clock with 12 numbers. The one with 12 members is at the top. Below are 6 and 4 members, then 3 and 2 members, and 1 member at the bottom. Lines lead from 1 to 2 and 3, from 2 to 4 and 6, from 3 to 6, and from 4 and 6 to 12.
title: All subgroups of a clock with 12 numbers
grid: none
x: -3..3
y: -3..3
segment (0, -2.12) (-1.5, -1.08)
segment (0, -2.12) (1.5, -1.08)
segment (-1.5, -0.52) (-1.5, 0.52)
segment (1.5, -0.52) (-1.5, 0.52)
segment (1.5, -0.52) (1.5, 0.52)
segment (-1.5, 1.08) (0, 2.12)
segment (1.5, 1.08) (0, 2.12)
text (0, 2.4) "12 members"
text (-1.5, 0.8) "6: the even ones"
text (1.5, 0.8) "4: 0, 3, 6, 9"
text (-1.5, -0.8) "3: 0, 4, 8"
text (1.5, -0.8) "2: 0, 6"
text (0, -2.4) "1: 0"
```

A line means: the lower one is inside the upper one. The sizes are 1, 2, 3, 4, 6 and 12. Those are exactly the divisors of 12.

> [!NOTE]
> The clock with $`n`$ numbers has exactly **one** subgroup with $`d`$ members for each divisor $`d`$ of $`n`$, and no others. It's made by $`\frac{n}{d}`$.

> Why? Take any subgroup with more than 0 in it, and look at its smallest number $`k`$ above 0. Every other number $`m`$ in there is a multiple of $`k`$: if it left a rest, then the rest would be in the subgroup, too, and it would be smaller than $`k`$. The same goes for $`n`$ itself, which is 0. So $`k`$ divides $`n`$, and the subgroup is $`\langle k \rangle`$ with $`\frac{n}{k}`$ members. ∎

That's the argument with the smallest number that you know from Euclid in [DM67](/tracks/discrete-math/dm67-euclids-shortcut).

A cyclic group is a clock in other clothes. So the same is true for every cyclic group, such as the powers of 3 in $`U_7`$.

## Share and join

Take $`\langle 4 \rangle`$ and $`\langle 6 \rangle`$ on the clock with 24 numbers:

- $`\langle 4 \rangle = \{0, 4, 8, 12, 16, 20\}`$
- $`\langle 6 \rangle = \{0, 6, 12, 18\}`$

They **share** 0 and 12. That's $`\langle 12 \rangle`$, and 12 is the least common multiple of 4 and 6. **Together**, they make $`\langle 2 \rangle`$, and 2 is the greatest common divisor.

> [!NOTE]
> If $`a`$ and $`b`$ divide $`n`$, then $`\langle a \rangle`$ and $`\langle b \rangle`$ share $`\langle \operatorname{lcm}(a, b) \rangle`$, and together they make $`\langle \gcd(a, b) \rangle`$.

So a picture of the divisors is a picture of the subgroups. You drew the first one in [DM27](/tracks/discrete-math/dm27-first-things-first), as an order of things.

## Whole numbers

The whole numbers with $`+`$ are like a clock that never ends. The same argument with the smallest number shows: every subgroup is made of the multiples of one number. You write them $`2\mathbb{Z}`$, $`3\mathbb{Z}`$ and so on. $`\{0\}`$ is $`0\mathbb{Z}`$.

> [!PITFALL]
> A larger number makes a **smaller** subgroup: $`\langle 6 \rangle`$ is inside $`\langle 3 \rangle`$, and not the other way round.

> [!TIP]
> `subgroups(Z_12)` ([try it](/math#subgroups%28Z_12%29)) lists every subgroup with its members.

## Practice

How many subgroups does it have?

1. $`Z_{12}`$
2. $`Z_7`$
3. $`Z_{16}`$
4. $`Z_{30}`$

And now:

5. Which number between 1 and 19 is the smallest one that makes the subgroup of $`Z_{20}`$ with 4 members?
6. What's the largest number in the subgroup of $`Z_{18}`$ with 3 members?
7. How many members do $`\langle 4 \rangle`$ and $`\langle 6 \rangle`$ share in $`Z_{24}`$?
8. How many members does $`\langle 4, 6 \rangle`$ have in $`Z_{24}`$?
9. Which positive number makes everything that $`4\mathbb{Z}`$ and $`6\mathbb{Z}`$ share?

:::solution Answers
1. $`6`$, one for each of 1, 2, 3, 4, 6 and 12.
2. $`2`$. 7 is a prime, so there's only $`\{0\}`$ and everything.
3. $`5`$, for 1, 2, 4, 8 and 16.
4. $`8`$, for 1, 2, 3, 5, 6, 10, 15 and 30.
5. $`5`$, because $`\frac{20}{4} = 5`$.
6. $`12`$. It's 0, 6 and 12.
7. $`2`$: 0 and 12.
8. $`12`$. Together, they make 2.
9. $`12`$, the least common multiple.
:::

## Self-check

> [!CHECK]
> - How many subgroups does a clock with $`n`$ numbers have?
> - Which argument shows that there are no others?
> - What do $`\langle a \rangle`$ and $`\langle b \rangle`$ share?

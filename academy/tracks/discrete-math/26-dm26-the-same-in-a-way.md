---
title: "DM26: The same, in a way"
group: "Unit 2: Sets, functions and relations"
summary: If things count as the same in one respect, they fall into drawers with nothing left over.
---
## What you'll learn

- what an equivalence relation is
- how it cuts a set into classes
- why clocks and calendars work with classes

## Same drawer

You sort your socks by color. Two socks belong together if they have the same color. They aren't the same sock, but **for this purpose** they count as the same.

"Has the same color as" has three properties from [DM25](/tracks/discrete-math/dm25-whos-linked-to-whom):

- A sock has the same color as itself: **reflexive**.
- If one matches the other, then the other matches the one: **symmetric**.
- If the first matches the second and the second matches the third, the first matches the third: **transitive**.

A relation with all three is called an **equivalence relation**. You often write $`a \sim b`$ for it.

## The same rest

This one is the most important of all. Two whole numbers count as the same if they leave the **same rest** when you divide by 3:

```graph
alt: Seven dots with the numbers 1 to 7. Lines join 1, 4 and 7, a line joins 2 and 5, and a line joins 3 and 6.
title: The same rest after dividing by 3
grid: none
x: -3..3
y: -1.6..1.6
segment (-2.59, 0.88) (-1.61, -0.88)
segment (-1.59, -0.88) (-0.81, 0.88)
segment (-2.58, 0.9) (-0.82, 0.9)
segment (0.4, 0.88) (0.4, -0.88)
segment (2, 0.88) (2, -0.88)
point (-2.6, 0.9) "1"
point (-1.6, -0.9) "4"
point (-0.8, 0.9) "7"
point (0.4, 0.9) "2"
point (0.4, -0.9) "5"
point (2, 0.9) "3"
point (2, -0.9) "6"
```

You write $`1 \equiv 7 \pmod 3`$ and say "1 is congruent to 7 modulo 3". You can also check it with a difference: $`a`$ and $`b`$ leave the same rest exactly when $`a - b`$ is divisible by 3.

Let's prove the three properties with the difference:

> **Reflexive:** $`a - a = 0`$, and 0 is divisible by 3.
>
> **Symmetric:** if $`a - b = 3k`$, then $`b - a = 3(-k)`$.
>
> **Transitive:** if $`a - b = 3k`$ and $`b - c = 3m`$, then $`a - c = 3k + 3m = 3(k + m)`$. ∎

## Classes

The **class** of $`a`$ is everything that's equivalent to $`a`$. It's written $`[a]`$. For the rest after dividing by 3, there are exactly three classes:

- $`[0] = \{\dots, -3, 0, 3, 6, 9, \dots\}`$
- $`[1] = \{\dots, -2, 1, 4, 7, 10, \dots\}`$
- $`[2] = \{\dots, -1, 2, 5, 8, 11, \dots\}`$

$`[1]`$, $`[4]`$ and $`[7]`$ are three names for the same class. Each member can speak for its drawer.

> [!NOTE]
> The classes of an equivalence relation cut the set into pieces. Each member is in **exactly one** class.
>
> A cut like this is called a **partition**: no piece is empty, no two overlap, and nothing is left over.

Why can't two classes overlap a bit?

> Let $`c`$ be in $`[a]`$ and in $`[b]`$. Then $`a \sim c`$ and $`c \sim b`$, so $`a \sim b`$, because the relation is transitive. So $`a`$ and $`b`$ are in the same class, and $`[a] = [b]`$. ∎

It works in the other direction, too. Cut a set into pieces in any way you like, and "is in the same piece as" is an equivalence relation. So equivalence relations and partitions are the same thing, seen from two sides.

## You know many classes

| Set | Count as the same if | A class |
|---|---|---|
| Days | they're the same day of the week | all Mondays |
| Fractions $`\frac{a}{b}`$ | $`a \cdot d = b \cdot c`$ | $`\frac{1}{2}, \frac{2}{4}, \frac{3}{6}`$ and so on |
| Triangles | they're similar | all with the angles 30°, 60°, 90° |
| Hours | the clock shows the same | 3, 15, 27 and so on |

A fraction is really a class: $`\frac{1}{2}`$ and $`\frac{2}{4}`$ are different ways to write it, but the same number.

What day of the week is it 100 days from a Monday? $`100 = 14 \cdot 7 + 2`$, so 100 is in the class of 2. It's a Wednesday.

> [!PITFALL]
> "Is close to" isn't transitive. If each city is close to the next one, the first may still be far from the last. So "close" doesn't give you clean drawers.

> [!TIP]
> `classes(relate(mod(x - y, 3) = 0, x, y, {1, 2, 3, 4, 5, 6, 7}))` ([try it](/math#classes%28relate%28mod%28x%20-%20y%2C%203%29%20%3D%200%2C%20x%2C%20y%2C%20%7B1%2C%202%2C%203%2C%204%2C%205%2C%206%2C%207%7D%29%29)) makes the relation and then the classes. If something is missing, it says what.

## Practice

Is it an equivalence relation? If not, which property fails?

1. "has the same first letter as", for words
2. $`a \le b`$, for numbers
3. "has a common friend with", for people
4. $`|a| = |b|`$, for whole numbers

Work with rests:

5. Is $`17 \equiv 5 \pmod 4`$?
6. Is $`23 \equiv 9 \pmod 5`$?
7. Which numbers from 1 to 20 are in the class of 3 modulo 6?
8. How many classes are there modulo 10?
9. It's 9 o'clock. What does a clock with 12 hours show 50 hours later?

:::solution Answers
1. Yes. There's one class for each letter.
2. No. It isn't symmetric.
3. No. It isn't transitive: Ada and Ben can share one friend, and Ben and Cleo another one.
4. Yes. The classes are $`\{0\}, \{1, -1\}, \{2, -2\}`$ and so on.
5. Yes, because $`17 - 5 = 12`$ is divisible by 4.
6. No. $`23 - 9 = 14`$ isn't divisible by 5.
7. $`3, 9, 15`$
8. $`10`$, one for each rest from 0 to 9.
9. $`11`$, because $`50 = 4 \cdot 12 + 2`$ and $`9 + 2 = 11`$.
:::

## Self-check

> [!CHECK]
> - Which three properties make an equivalence relation?
> - Why can't a member be in two different classes?
> - What does $`a \equiv b \pmod n`$ say about $`a - b`$?

## Checkpoint

Classes put things side by side. The other famous kind of relation puts them in a line, or almost. That's [DM27](/tracks/discrete-math/dm27-first-things-first).

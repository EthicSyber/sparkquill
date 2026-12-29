---
title: "RA30: Not on any list"
group: "Unit 2: Infinite sums"
summary: The real numbers can't be listed, and most of them have no name.
---
## What you'll learn

- why every list of real numbers misses one
- a proof with nested intervals, and one with digits
- why nearly all numbers aren't the zero of any polynomial

## Try to list them

All fractions fit on a list. What about all real numbers between 0 and 1? You met Cantor's answer in [DM30](/tracks/discrete-math/dm30-more-than-endless). Now you have the tools to prove it with nothing left out.

> [!NOTE]
> For every list $`x_1, x_2, x_3, \dots`$ of real numbers, there's a number in $`[0, 1]`$ that isn't on it.

> **Why?** Cut $`[0, 1]`$ into three equal parts, with their ends. The number $`x_1`$ can't be in all three. (It can be in two, if it's an end that they share. That's why it's three parts and not two.) Take a part without $`x_1`$, and call it $`I_1`$. Cut $`I_1`$ into three, and take a part $`I_2`$ without $`x_2`$. And so on.
>
> The intervals $`I_1, I_2, I_3, \dots`$ are nested, and their lengths are $`\frac{1}{3^n} \to 0`$. By [RA11](/tracks/real-analysis/ra11-up-but-never-over), there's a number $`s`$ in all of them. But $`x_1`$ isn't in $`I_1`$, $`x_2`$ isn't in $`I_2`$, and so on. So $`s`$ is none of them. ∎

Look at where completeness comes in: the number $`s`$ exists only because nested intervals have a point in common. For fractions alone, the same steps would end in a hole. And they must, because the fractions do fit on a list!

A set that doesn't fit on any list is **uncountable**.

## The same with digits

Cantor's **diagonal** makes it concrete. Write the numbers of the list as decimals. Now build a new number: its digit $`n`$ is 5, unless digit $`n`$ of $`x_n`$ is 5. Then it's 4.

| | digits | on the diagonal | new digit |
|---|---|---|---|
| $`x_1`$ | **3** 1 4 1 | 3 | 5 |
| $`x_2`$ | 2 **5** 0 0 | 5 | 4 |
| $`x_3`$ | 9 9 **9** 9 | 9 | 5 |
| $`x_4`$ | 5 4 5 **5** | 5 | 4 |

The new number, $`0.5454\dots`$, differs from each $`x_n`$ at place $`n`$. But some numbers have two names ([RA27](/tracks/real-analysis/ra27-digits-without-end))! That's why the new digits are only 4 and 5. A row without 0 and 9 at the end has just one name, so different digits mean different numbers.

## Numbers without an equation

$`\sqrt{2}`$ is a zero of $`x^2 - 2`$. A number that's a zero of a polynomial with whole numbers in it is called **algebraic**. All fractions are, and all roots, and most numbers that you can write down in a simple way.

> [!NOTE]
> The algebraic numbers are countable. So there are uncountably many numbers that aren't zeros of any such polynomial. They are called **transcendental**.

> **Why?** Give each polynomial a weight: its degree, plus the sizes of all its numbers. For each weight, there are only finitely many polynomials, and each one has finitely many zeros. So list the zeros by weight: first weight 1, then 2, and so on. If the other numbers were countable, too, you could mix the two lists, and all real numbers would be on one. ∎

It's a strange proof. It shows that nearly all numbers are transcendental, and it doesn't show you a single one. $`\pi`$ and $`e`$ are, but that takes much more work.

And this isn't the end. You can only describe a number in finitely many words, and the texts with finitely many letters are countable. So nearly all real numbers can't be described at all. They are there, and nobody will ever mention one of them.

> [!PITFALL]
> You can't fix the list by adding the missing number. The new list misses another one. The proof works for **every** list.

> [!TIP]
> `offthelist([0.31, 1/3, 0.777])` ([try it](/math#offthelist%28%5B0.31%2C%201%2F3%2C%200.777%5D%29)) goes down the diagonal of your own list.

## Practice

Countable or uncountable?

1. The whole numbers, with the negative ones
2. All numbers between 0 and 0.001
3. The irrational numbers
4. All points in the plane with two fractions as coordinates
5. All endless rows of 0 and 1

And now:

6. The list starts with 0.55, 0.11, and the rule is as above. What are the first two digits of the new number?
7. Why doesn't the diagonal prove that the fractions are uncountable? It gives you a number that isn't on the list of all fractions.
8. Which polynomial has $`\sqrt{2} + 1`$ as a zero?
9. How many polynomials of the form $`x + c`$ have the weight 3? (That's the degree plus the sizes of all numbers.)

:::solution Answers
1. Countable: 0, 1, -1, 2, -2 and so on.
2. Uncountable. Stretch it by 1000.
3. Uncountable. Otherwise, mix them with the fractions.
4. Countable.
5. Uncountable. The diagonal works here, too.
6. $`4`$ and $`5`$, so $`0.45`$.
7. The new number isn't a fraction. So nothing is missing from the list.
8. $`(x - 1)^2 - 2 = x^2 - 2x - 1`$.
9. $`2`$. $`1 + 1 + |c| = 3`$ gives $`c = 1`$ and $`c = -1`$.
:::

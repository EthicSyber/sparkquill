---
title: "AB10: The whole table"
group: "Unit 1: Symmetry and groups"
summary: A small group fits into a table. And the table follows the rules of a sudoku.
---
## What you'll learn

- how to read the table of a group
- why every member comes up once in each row
- how many groups with 2, 3 and 4 members there are

## Read a table

Here are the moves of a rectangle: $`e`$ does nothing, $`h`$ is the half turn, $`s`$ flips from side to side, and $`u`$ flips upside down.

| | e | h | s | u |
|---|---|---|---|---|
| **e** | e | h | s | u |
| **h** | h | e | u | s |
| **s** | s | u | e | h |
| **u** | u | s | h | e |

For $`ab`$, take the **row** of $`a`$ and the **column** of $`b`$. The table tells you everything about the group:

- **What does nothing?** The member whose row looks like the top line. That's $`e`$.
- **How do you undo $`a`$?** Look for $`e`$ in the row of $`a`$. The column is the way back. Here, each one undoes itself.
- **Is it commutative?** Then the table is its own mirror image along the diagonal. This one is.

Only the brackets are hard to see. You'd have to check every three members.

## A sudoku

In every row, each member comes up exactly once. That's true for every group.

> *Why?* Suppose the row of $`a`$ has the same entry in the columns of $`b`$ and $`c`$. Then $`ab = ac`$. Cancel $`a`$, and $`b = c`$. So nothing comes up twice. And with as many places as members, nothing is missing. ∎

The same is true for the columns. Such a table is called a **Latin square**.

## Fill it yourself

How many groups with 3 members are there? Call them $`e, a, b`$. The row and the column of $`e`$ are clear. What's $`aa`$? In the row of $`a`$, there's already an $`a`$, so it's $`e`$ or $`b`$.

- If $`aa = e`$, then $`ab`$ would have to be $`b`$. But there's already a $`b`$ in that column. That doesn't work.
- So $`aa = b`$, and everything else follows.

| | e | a | b |
|---|---|---|---|
| **e** | e | a | b |
| **a** | a | b | e |
| **b** | b | e | a |

There's **only one** way. Every group with 3 members is this one, only with other names. The three turns of a triangle are, and the clock with 3 numbers is, too.

With 4 members, there are two. One is the rectangle from above. The other one is the four turns of a square:

| | e | a | b | c |
|---|---|---|---|---|
| **e** | e | a | b | c |
| **a** | a | b | c | e |
| **b** | b | c | e | a |
| **c** | c | e | a | b |

They're really different: in the first one, everybody undoes themselves. In the second one, only $`e`$ and $`b`$ do.

> [!PITFALL]
> Every table of a group is a Latin square. But not every Latin square is a group! From 5 members on, there are some in which brackets matter.

> [!TIP]
> `optable(mod(a + b, 4), a, b, {0, 1, 2, 3})` ([try it](/math#optable%28mod%28a%20%2B%20b%2C%204%29%2C%20a%2C%20b%2C%20%7B0%2C%201%2C%202%2C%203%7D%29)) makes the table of a rule for you.

## Practice

Use the last table, with $`e, a, b, c`$.

1. What's $`bc`$?
2. What undoes $`a`$?
3. What's $`c^3`$?
4. Which $`x`$ solves $`bx = a`$?
5. Is the group commutative?

And now:

6. How many groups with 2 members are there, if names don't matter?
7. In a group with 7 members, how many different members are in the row of $`a`$?
8. In a group with 4 members, $`e, p, q, r`$, you know that $`pq = r`$ and $`pp = e`$. What's $`pr`$?
9. Is a table a group's table as soon as each row and each column has every member once?

:::solution Answers
1. $`a`$
2. $`c`$. In the row of $`a`$, the $`e`$ is in the column of $`c`$.
3. $`a`$, because $`cc = b`$ and $`bc = a`$.
4. $`c`$. In the row of $`b`$, the $`a`$ is in the column of $`c`$.
5. Yes. The table is its own mirror image.
6. $`1`$. The other member has to undo itself.
7. $`7`$, each one exactly once.
8. $`q`$. The row of $`p`$ is $`p, e, r`$ so far, and only $`q`$ is missing.
9. No. The brackets might matter.
:::

## Self-check

> [!CHECK]
> - How do you find the way back in a table?
> - Why does no member come up twice in a row?
> - How many different groups with 4 members are there?

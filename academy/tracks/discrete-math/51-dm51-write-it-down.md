---
title: "DM51: Write it down"
group: "Unit 4: Graphs and networks"
summary: A list of neighbors or a table with 0 and 1: two ways to store a network, and each one is good at something else.
---
## What you'll learn

- how to write a network as a list and as a matrix
- which one needs less space
- what a sum of a row tells you

## Three ways

Here's a network with four dots:

```graph
alt: Four dots a, b, c and d at the corners of a square. All the sides are lines, and so is the diagonal from a to c.
grid: none
x: -1.7..1.7
y: -1.7..1.7
segment (-0.98, 1) (0.98, 1)
segment (1, 0.98) (1, -0.98)
segment (0.98, -1) (-0.98, -1)
segment (-1, -0.98) (-1, 0.98)
segment (-0.99, 0.99) (0.99, -0.99)
point (-1, 1) "a"
point (1, 1) "b"
point (1, -1) "c"
point (-1, -1) "d"
```

**As a set of lines:** $`\{(a, b), (a, c), (a, d), (b, c), (c, d)\}`$. That's short, and it's what the math tools of SparkQuill take. But to find the neighbors of c, you have to look through all of it.

**As a list of neighbors:**

| Dot | Neighbors |
|---|---|
| a | b, c, d |
| b | a, c |
| c | a, b, d |
| d | a, c |

Each line is in it twice, once at each end. So the list has as many entries as the sum of the degrees: $`2 \cdot 5 = 10`$.

**As a matrix:** the rows and the columns stand for a, b, c, d. Write a 1 if there's a line, and a 0 if there isn't:

```math
A = \begin{pmatrix} 0 & 1 & 1 & 1 \\ 1 & 0 & 1 & 0 \\ 1 & 1 & 0 & 1 \\ 1 & 0 & 1 & 0 \end{pmatrix}
```

This is the **adjacency matrix**. "Adjacent" is the word for two dots with a line between them.

## Read the matrix

- On the diagonal, there are only zeros, because no dot is linked to itself.
- It's **symmetric**: if a is linked to c, then c is linked to a.
- Each row adds up to the degree of its dot. The first one gives $`0 + 1 + 1 + 1 = 3`$.
- All the entries together add up to twice the number of lines.

If the lines have a direction, like one-way streets, the matrix isn't symmetric any more. Then a row tells you where you can go, and a column where you can come from.

## Which one is better?

A social network has a billion people, and each of them has about 200 friends.

- The matrix would have $`10^9 \cdot 10^9 = 10^{18}`$ entries, nearly all of them 0. No computer has that much memory.
- The list has about $`2 \cdot 10^{11}`$ entries. That's a lot, but it fits.

On the other hand, "are these two linked?" takes one look into the matrix, and in the list you have to search. So:

> [!NOTE]
> - **Few lines** (most networks in real life): use the list.
> - **Nearly all lines**, or you want to calculate with it: use the matrix.

In Python, the list is a dictionary of sets, and then the question "are they linked?" is quick, too:

```python
net = {
    "a": {"b", "c", "d"},
    "b": {"a", "c"},
    "c": {"a", "b", "d"},
    "d": {"a", "c"},
}
print("b" in net["d"])    # False
print(len(net["c"]))      # 3, the degree
```

> [!PITFALL]
> The matrix depends on the order of the dots. Two different matrices can belong to the same network. You only have to put the rows and the columns into another order.

> [!TIP]
> `adjmatrix({(a, b), (a, c), (a, d), (b, c), (c, d)})` ([try it](/math#adjmatrix%28%7B%28a%2C%20b%29%2C%20%28a%2C%20c%29%2C%20%28a%2C%20d%29%2C%20%28b%2C%20c%29%2C%20%28c%2C%20d%29%7D%29)) writes down the matrix.

## Practice

1. A network has 6 dots and 9 lines. How many entries does its matrix have?
2. How many of them are 1?
3. How many entries does the list of neighbors have?
4. A row of the matrix is 0, 1, 1, 0, 1, 1. What's the degree of that dot?
5. How many zeros does the matrix of $`K_8`$ have?
6. How many ones does the matrix of $`C_{10}`$ have?
7. Can this be the matrix of a network without directions? The first row is 0, 1, 0, the second one is 1, 0, 1, and the third one is 1, 1, 0.
8. The matrix of a network has 30 ones. How many lines are there?
9. A network has 1000 dots, and every degree is 4. Which share of the matrix is 1? Answer in percent.

:::solution Answers
1. $`36`$, because $`6 \cdot 6 = 36`$.
2. $`18`$, two for each line.
3. $`18`$, two for each line as well.
4. $`4`$
5. $`8`$, only the ones on the diagonal.
6. $`20`$
7. No. The first row says that there's no line from 1 to 3, and the third row says that there's one from 3 to 1.
8. $`15`$
9. $`0.4`$ percent, because $`\frac{4 \cdot 1000}{1000 \cdot 1000} = 0.004`$.
:::

## Self-check

> [!CHECK]
> - Why is the adjacency matrix symmetric?
> - What's the sum of a row?
> - When is a list better than a matrix?

## Checkpoint

A matrix is something to calculate with. In [DM52](/tracks/discrete-math/dm52-can-you-get-there), you multiply it by itself, and it counts ways for you.

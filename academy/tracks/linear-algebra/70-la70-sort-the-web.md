---
title: "LA70: Sort the web"
group: "Unit 5: Eigenvalues"
summary: A page is important if important pages link to it. That sounds like a circle, but it's an eigenvector.
---
## What you'll learn

- how links turn into a matrix
- why importance is a steady state
- what the random jumps are for

## Which page comes first?

Millions of pages contain the word "pizza". Which ones should a search engine show at the top? Counting words doesn't help: anybody can write "pizza" a thousand times.

Larry Page and Sergey Brin had a better idea. A link is a vote. But not every vote counts the same:

> **A page is important if important pages link to it.**

To know how important a page is, you need to know how important the others are. It sounds as if you'd never get anywhere.

## A small web

```graph
alt: Three pages A, B and C, with arrows for their links: from A to B, from A to C, from B to C and from C to A.
title: Three pages and four links
x: -1..7
y: -1..5
grid: none
point A = (0, 0)
point B = (6, 0)
point C = (3, 4)
vector (0.4, 0) (5.6, 0)
vector (5.7, 0.4) (3.3, 3.6)
vector (0.1, 0.5) (2.5, 3.9)
vector (2.8, 3.4) (0.5, 0.2)
```

A links to B and C, so it gives half of its vote to each. B links only to C, and C only to A. Write the votes into columns:

```math
M = \begin{bmatrix}0 & 0 & 1 \\ \frac{1}{2} & 0 & 0 \\ \frac{1}{2} & 1 & 0\end{bmatrix}
```

Each column adds up to 1. It's a Markov chain! Imagine somebody who clicks on links at random for ever. The columns say where they go next, and the steady state says how much of their time they spend on each page. That's the importance:

```math
\begin{bmatrix}0 & 0 & 1 \\ \frac{1}{2} & 0 & 0 \\ \frac{1}{2} & 1 & 0\end{bmatrix} \begin{bmatrix}0.4 \\ 0.2 \\ 0.4\end{bmatrix} = \begin{bmatrix}0.4 \\ 0.2 \\ 0.4\end{bmatrix}
```

A and C are on top. A has only one link, but it comes from an important page. The circle was no problem at all, because an eigenvector is exactly that: numbers that explain each other.

## Random jumps

The real web isn't so nice. Some pages have no links, so whoever gets there is stuck. Some groups only link to each other, and collect all the visitors. So the person gets a second habit:

- with a chance of 85%, they follow a link
- with a chance of 15%, they jump to any page of the web

```math
G = 0.85 \cdot M + 0.15 \cdot \frac{1}{n} \begin{bmatrix}1 & 1 & 1 \\ 1 & 1 & 1 \\ 1 & 1 & 1\end{bmatrix}
```

Here $`n`$ is the number of pages. Now you can get from everywhere to everywhere in one step. So there's exactly one steady state, and every start leads to it. All the other eigenvalues have a size of at most 0.85.

## Billions of rows

Nobody solves a system with billions of rows. You start with equal shares and multiply by $`G`$ again and again. After 50 steps, the rest has shrunk to

```math
0.85^{50} \approx 0.0003
```

And each step is quick, because nearly all the numbers in $`M`$ are 0: a page links to a few others, and not to billions.

This is called **PageRank**. Today, search engines use hundreds of other hints as well. But the idea is still used everywhere: for sports teams, for scientific papers, for the animals in a food web, and for finding out which proteins matter in a cell.

> [!NOTE]
> The name is a joke. It ranks web pages, and it was invented by Larry Page.

> [!PITFALL]
> The number of links alone isn't enough. A thousand pages that nobody links to have hardly any vote to give away. So buying links from empty pages doesn't help much.

> [!TIP]
> `steady([[0, 0, 1], [1/2, 0, 0], [1/2, 1, 0]])` ([try it](/math#steady%28%5B%5B0%2C%200%2C%201%5D%2C%20%5B1%2F2%2C%200%2C%200%5D%2C%20%5B1%2F2%2C%201%2C%200%5D%5D%29)) finds the shares of the three pages.

## Practice

1. A page has 4 links. Which share of its vote does each one get?
2. In the small web, somebody starts at A. What are the chances for A, B and C after one click?
3. And after two clicks?

Another small web: A links to B. B links to A and to C. C links to A.

4. What's the column of B?
5. What are the shares in the steady state?
6. Which page is the least important?

And the jumps:

7. A web has 100 pages, and nobody links to yours. What share does it get from the 15% of jumps?
8. A page has no links. What does its column in $`M`$ add up to?
9. After how many steps is $`0.85^n`$ less than 0.01 for the first time?

:::solution Answers
1. $`\frac{1}{4}`$
2. $`\left(0, \frac{1}{2}, \frac{1}{2}\right)`$
3. $`\left(\frac{1}{2}, 0, \frac{1}{2}\right)`$
4. $`\left(\frac{1}{2}, 0, \frac{1}{2}\right)`$
5. $`(0.4, 0.4, 0.2)`$
6. C. It only gets half a vote from B.
7. $`0.0015`$
8. $`0`$. That's why the person has to jump away from there.
9. $`29`$
:::

## Self-check

> [!CHECK]
> - Why is the importance of all pages an eigenvector?
> - What would go wrong without the random jumps?
> - Why is each step quick, even for billions of pages?

## Checkpoint

So far, every machine had real directions. But a turn has none. Or does it? [LA71](/tracks/linear-algebra/la71-when-everything-turns)

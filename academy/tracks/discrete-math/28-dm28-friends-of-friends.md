---
title: "DM28: Friends of friends"
group: "Unit 2: Sets, functions and relations"
summary: If you may take as many steps as you like, you need every shortcut, and there's a way to find them all.
---
## What you'll learn

- how to put two relations in a row
- how to make a relation transitive with as few new links as possible
- when you can stop looking for more

## Where can I get?

An airline flies from $`a`$ to $`b`$, from $`b`$ to $`c`$, from $`c`$ to $`d`$, and from $`d`$ back to $`b`$. As a relation, that's $`R = \{(a, b), (b, c), (c, d), (d, b)\}`$.

```graph
alt: Four dots a, b, c and d. Arrows go from a to b, from b to c, from c to d and from d to b.
grid: none
x: -3..3
y: -1.8..1.8
vector (-2.27, 0) (-0.73, 0)
vector (-0.48, 0.06) (1.48, 1.04)
vector (1.6, 0.97) (1.6, -0.97)
vector (1.48, -1.04) (-0.48, -0.06)
point (-2.4, 0) "a"
point (-0.6, 0) "b"
point (1.6, 1.1) "c"
point (1.6, -1.1) "d"
```

There's no direct flight from $`a`$ to $`d`$. But you can get there if you change planes. Which cities can you reach from which, with any number of flights?

## Two steps

Do $`R`$ and then $`R`$ again. You know this from functions: walk on from where the arrow ends. $`R \circ R`$ is the set of all pairs with **exactly two** flights:

| First flight | Second flight | Together |
|---|---|---|
| (a, b) | (b, c) | (a, c) |
| (b, c) | (c, d) | (b, d) |
| (c, d) | (d, b) | (c, b) |
| (d, b) | (b, c) | (d, c) |

It's also written $`R^2`$. In the same way, $`R^3`$ has all the pairs with exactly three flights.

Now you can say "transitive" in a short way: $`R`$ is transitive exactly when $`R^2 \subseteq R`$. Two steps never get you anywhere new.

## Add all the shortcuts

Take $`R`$ and add all the pairs that you can reach in two, three or more steps. The result is called the **transitive closure** $`R^+`$. It's the smallest transitive relation that has all of $`R`$ in it.

```math
R^+ = R \cup R^2 \cup R^3 \cup \dots
```

For the airline:

1. Start with the 4 flights.
2. Add $`(a, c), (b, d), (c, b), (d, c)`$. Now there are 8 pairs.
3. Look again. There's $`(a, d)`$, because of $`(a, c)`$ and $`(c, d)`$. And there are $`(b, b), (c, c), (d, d)`$: from $`b`$, you can fly in a circle and be back at $`b`$. That makes 12.
4. Look once more. Nothing is new, so you're done.

You can get everywhere from everywhere, except to $`a`$. No flight ends there.

## Does it ever stop?

The sum above goes on forever, but the work doesn't:

> [!NOTE]
> On a set with $`n`$ members, $`n`$ steps are always enough.
>
> ```math
> R^+ = R \cup R^2 \cup \dots \cup R^n
> ```

> Take the shortest way from $`x`$ to $`y`$. If it came through the same place twice, you could cut out the round trip, and the way would be shorter. So all the places after the start are different. There are only $`n`$ places, so the way has at most $`n`$ steps. ∎

It's the trick with the shortest and the smallest from [DM11](/tracks/discrete-math/dm11-suppose-its-false): look at the best one, and show that it can't be better.

## Other closures

You can repair other properties in the same way, always with as few new pairs as possible:

- **Reflexive closure:** add all the loops.
- **Symmetric closure:** add an arrow back for each arrow.

If you do all three, you get the smallest **equivalence relation** that has $`R`$ in it. Its classes are the groups that hang together somehow. In a social network, that's everybody you can reach through friends of friends of friends.

> [!PITFALL]
> "Closure" doesn't mean that you may add whatever you like. The relation with **all** pairs is transitive, too, but it's usually too large. You only add what's forced.

A database can do this for you. This query finds everybody below one boss, no matter how many levels:

```sql
WITH RECURSIVE below AS (
    SELECT id FROM people WHERE boss = 1
    UNION
    SELECT p.id FROM people p JOIN below b ON p.boss = b.id
)
SELECT id FROM below;
```

It starts with one step and adds one more until nothing is new.

> [!TIP]
> `closure({(a, b), (b, c), (c, d), (d, b)})` ([try it](/math#closure%28%7B%28a%2C%20b%29%2C%20%28b%2C%20c%29%2C%20%28c%2C%20d%29%2C%20%28d%2C%20b%29%7D%29)) shows which shortcuts come in which round.

## Practice

Let $`R = \{(1, 2), (2, 3), (3, 4)\}`$.

1. $`R^2`$
2. $`R^3`$
3. How many pairs does $`R^+`$ have?

Let $`S = \{(1, 2), (2, 1)\}`$ on the set $`\{1, 2, 3\}`$.

4. $`S^+`$
5. Which pairs are missing to make $`S`$ reflexive?

What's the transitive closure of these relations in plain words?

6. "is a parent of"
7. $`b = a + 1`$, on the whole numbers

And in general:

8. $`T`$ is transitive already. What's $`T^+`$?
9. A set has 6 members. What's the largest number of steps that a shortest way can need?

:::solution Answers
1. $`\{(1, 3), (2, 4)\}`$
2. $`\{(1, 4)\}`$
3. $`6`$, because $`3 + 2 + 1 = 6`$.
4. $`\{(1, 1), (1, 2), (2, 1), (2, 2)\}`$
5. $`(1, 1), (2, 2), (3, 3)`$
6. "is an ancestor of"
7. $`a < b`$, because you can go up by 1 as often as you like.
8. $`T`$ itself. Nothing is missing.
9. $`6`$, for a way that goes around and ends where it started.
:::

## Self-check

> [!CHECK]
> - What does $`R^2`$ mean?
> - Why is the transitive closure the **smallest** repair?
> - Why are $`n`$ steps enough?

## Checkpoint

So far, most sets were finite. Now for the ones that never end. [DM29](/tracks/discrete-math/dm29-a-hotel-with-no-end) takes you to a hotel where all the rooms are taken, and there's still a room for you.

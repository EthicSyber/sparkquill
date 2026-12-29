---
title: "AB6: The way back"
group: "Unit 1: Symmetry and groups"
summary: Everything you did can be undone. Last thing first.
---
## What you'll learn

- how to undo a permutation
- why you undo several moves in the opposite order
- how to solve equations with moves

## Turn the arrows around

`[2, 3, 1]` takes 1 to 2, 2 to 3 and 3 to 1. The way back takes 2 to 1, 3 to 2 and 1 to 3, so it's `[3, 1, 2]`. It's called the **inverse**. For a permutation $`p`$, it's written as $`p^{-1}`$:

```math
p^{-1} p = p p^{-1} = e
```

With loops, it's even easier: read each loop backward. The inverse of (1 2 3)(4 5) is (3 2 1)(5 4), and that's the same as (1 3 2)(4 5).

A loop of 2 is its own way back. Swap two things, swap them again, and all is as before.

## Or just go on

There's a second way. If $`p`$ has the order 6, then $`p^6 = e`$. So after one time, do it five more times, and you're home:

```math
p^{-1} = p^{5}
```

In general, $`p^{-1} = p^{n-1}`$ if the order is $`n`$. If you miss a floor with an elevator that only goes in circles, stay in it.

## Socks and shoes

In the morning, you put on your socks first and then your shoes. In the evening, you take off the shoes first. To undo two things, undo the **last** one first:

> [!NOTE]
> $`(ab)^{-1} = b^{-1} a^{-1}`$

> *Why?* Put them together: $`(ab)(b^{-1} a^{-1}) = a (b b^{-1}) a^{-1} = a e a^{-1} = a a^{-1} = e`$. ∎

That's how you'd undo ten turns of a puzzle cube, too: backward, each one the other way round. You don't need to know anything about the cube. You only need to remember what you did.

## Equations

Which move $`x`$ do you have to do **after** $`a`$, so that the result is $`b`$? As an equation, that's $`xa = b`$. Undo $`a`$ on the right of both sides:

```math
x = b a^{-1}
```

And if $`x`$ comes **before** $`a`$, then $`ax = b`$, and you have to undo $`a`$ on the left:

```math
x = a^{-1} b
```

Take $`a`$ as (1 2) and $`b`$ as (1 2 3). Then $`a^{-1}`$ is (1 2) again. For $`xa = b`$, that's first (1 2) and then (1 2 3): 1 goes to 2 and on to 3, 2 goes to 1 and on to 2, 3 goes to 1. So $`x`$ is (1 3).

> [!PITFALL]
> With numbers, you divide both sides by $`a`$. Here, you have to say **on which side**. If you undo $`a`$ on the left of one side and on the right of the other, the result is wrong.

> [!TIP]
> `undo([2, 3, 1, 5, 4])` ([try it](/math#undo%28%5B2%2C%203%2C%201%2C%205%2C%204%5D%29)) turns the arrows around, and `repeat([2, 3, 1, 5, 4], 5)` ([try it](/math#repeat%28%5B2%2C%203%2C%201%2C%205%2C%204%5D%2C%205%29)) goes on instead.

## Practice

What's the way back? Write it in the same form.

1. `[3, 1, 2]`
2. `[2, 1, 3]`
3. `[4, 1, 2, 3]`
4. (1 4 2 3). Start with 1.

And now:

5. $`p`$ has the order 8. Which positive power of $`p`$ is $`p^{-1}`$? Give the exponent.
6. What's $`(abc)^{-1}`$: $`a^{-1} b^{-1} c^{-1}`$ or $`c^{-1} b^{-1} a^{-1}`$?
7. How many of the 6 permutations of three things undo themselves?
8. First you do (1 2 3). What do you have to do then, so that the result is (1 2)? Write the loop.
9. How many of the 24 permutations of four things undo themselves? Think of the loops that are allowed.

:::solution Answers
1. `[2, 3, 1]`
2. `[2, 1, 3]`. It undoes itself.
3. `[2, 3, 4, 1]`
4. (1 3 2 4)
5. $`7`$, because $`p^7 p = p^8 = e`$.
6. $`c^{-1} b^{-1} a^{-1}`$. The last one is undone first.
7. $`4`$: nothing, and the three swaps.
8. (1 3). $`x = b a^{-1}`$ is first (1 3 2) and then (1 2). 1 goes to 3, 3 goes to 2 and on to 1, and 2 goes to 1 and back to 2.
9. $`10`$: nothing, 6 swaps, and 3 times two swaps at once.
:::

## Self-check

> [!CHECK]
> - How do you undo a loop?
> - Why do you undo the last move first?
> - What does it mean to undo something on the left?

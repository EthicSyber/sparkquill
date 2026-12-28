---
title: "DM63: As much as fits"
group: "Unit 4: Graphs and networks"
summary: The most that can flow through a network is exactly as much as fits through its narrowest cut.
---
## What you'll learn

- what a flow is
- how to make it as large as possible
- why a cut proves that there's no more

## Water in pipes

Water flows from the source s to the sink t. Each pipe has a direction, and a limit for how many liters per second fit through:

```graph
alt: Pipes with a direction and a limit: s to a 8, s to b 5, a to b 3, a to c 4, b to c 2, b to d 6, c to t 7 and d to t 5.
grid: none
x: -3.7..3.7
y: -1.9..1.9
vector (-2.88, 0.07) (-1.12, 1.13)
vector (-2.88, -0.07) (-1.12, -1.13)
vector (-1, 1.06) (-1, -1.06)
vector (-0.86, 1.2) (0.86, 1.2)
vector (-0.91, -1.09) (0.91, 1.09)
vector (-0.86, -1.2) (0.86, -1.2)
vector (1.12, 1.13) (2.88, 0.07)
vector (1.12, -1.13) (2.88, -0.07)
text (-2.12, 0.81) "8"
text (-2.12, -0.81) "5"
text (-1.24, 0) "3"
text (0, 1.44) "4"
text (0.25, -0.2) "2"
text (0, -1.44) "6"
text (2.12, 0.81) "7"
text (2.12, -0.81) "5"
point (-3, 0) "s"
point (-1, 1.2) "a"
point (-1, -1.2) "b"
point (1, 1.2) "c"
point (1, -1.2) "d"
point (3, 0) "t"
```

> [!NOTE]
> A **flow** gives a number to each line, with two rules:
>
> - No line gets more than its limit.
> - At every dot except for s and t, as much flows out as flows in.
>
> The **value** of the flow is what leaves s, and that's what arrives at t.

How much can arrive at most?

## Send more

Find any way from s to t where every pipe still has room, and send as much as the narrowest one allows:

1. s, a, c, t: the narrowest pipe has 4. Send 4.
2. s, b, c, t: b to c lets only 2 through. Send 2.
3. s, b, d, t: there's room for 3 in s to b now. Send 3.
4. s, a, b, d, t: d to t has only 2 left. Send 2.

Together, that's $`4 + 2 + 3 + 2 = 11`$. Now there's no way left with room on every pipe.

There's one more trick. You're also allowed to send something **back** through a pipe that's in use. That means: send less through it, and let it go another way. It's the same idea as the swap in [DM62](/tracks/discrete-math/dm62-everybody-gets-a-partner). With this trick, the method of Lester Ford and Delbert Fulkerson never gets stuck too early.

## Is that really all?

You could look for another hour. Or you look for a **cut**: split the dots into two groups, with s in one and t in the other. Everything that arrives at t has to cross from the first group to the second one. So the flow can't be larger than all the limits of the lines that lead over.

Take s, a, b and d as the first group. The lines that lead over are a to c with 4, b to c with 2, and d to t with 5. Together, $`4 + 2 + 5 = 11`$. So more than 11 is impossible, and 11 is what you have. You're done.

> [!NOTE]
> **Max-flow min-cut theorem:** the largest flow is exactly as large as the smallest cut.

> *Why?* Say no way with room is left. Let the first group be all the dots that you can still reach from s. Every line that leads out of it is full, or you'd reach its end. And nothing flows back in, or you could send it back. So the flow is exactly as large as this cut. ∎

It's the pattern of this whole unit: to show that it works, there's a solution. To show that it can't be better, there's an obstacle. And the two meet exactly.

## A matching is a flow

Take the people and the jobs from [DM62](/tracks/discrete-math/dm62-everybody-gets-a-partner). Add a source with a line to every person, and a sink with a line from every job. Every limit is 1. Then each person gives at most one liter, and each job takes at most one. The largest flow **is** the largest matching.

Many questions turn into flows this way: how many ways without a shared road lead from one town to another one, who works which shift, or whether a team can still win the league.

> [!PITFALL]
> In a cut, only the lines from the group of s **to** the group of t count. A line in the other direction doesn't.

> [!TIP]
> `maxflow({(s, a, 8), (s, b, 5), (a, b, 3), (a, c, 4), (b, c, 2), (b, d, 6), (c, t, 7), (d, t, 5)}, s, t)` ([try it](/math#maxflow%28%7B%28s%2C%20a%2C%208%29%2C%20%28s%2C%20b%2C%205%29%2C%20%28a%2C%20b%2C%203%29%2C%20%28a%2C%20c%2C%204%29%2C%20%28b%2C%20c%2C%202%29%2C%20%28b%2C%20d%2C%206%29%2C%20%28c%2C%20t%2C%207%29%2C%20%28d%2C%20t%2C%205%29%7D%2C%20s%2C%20t%29)) shows every step, and the cut at the end.

## Practice

The network has the one-way lines (s, a, 6), (s, b, 4), (a, b, 2), (a, t, 3), (b, t, 8).

1. How much can you send over s, a, t?
2. How much over s, b, t?
3. How much more over s, a, b, t after that?
4. How large is the largest flow?
5. How large is the cut with only s in the first group?
6. How large is the cut with s and a in the first group?

Think:

7. All the limits are whole numbers. Can the largest flow be 7.5?
8. All limits are doubled. The largest flow was 11. How large is it now?
9. All limits are 1, and the largest flow is 3. How many ways from s to t are there that share no line?

:::solution Answers
1. $`3`$, because a to t is the narrowest pipe.
2. $`4`$
3. $`2`$, because of a to b.
4. $`9`$, because $`3 + 4 + 2 = 9`$.
5. $`10`$, because $`6 + 4 = 10`$.
6. $`9`$, because $`4 + 2 + 3 = 9`$. So it's the smallest cut.
7. No. The smallest cut is a sum of whole numbers.
8. $`22`$, because every cut is twice as large.
9. $`3`$. Each way carries exactly 1.
:::

## Self-check

> [!CHECK]
> - Which two rules does a flow have?
> - How do you prove that a flow is as large as possible?
> - How does a matching turn into a flow?

## Checkpoint

That's the end of Unit 4. You can find ways, trees, colors, pairs and flows, and you know which questions are easy and which ones are hard. Practice with [Endless networks](/decks/generate:networks), and type your answers in the deck [Graphs and networks](/decks/graphs-and-networks). Next, back to the oldest objects of mathematics: whole numbers, and the primes they're made of.

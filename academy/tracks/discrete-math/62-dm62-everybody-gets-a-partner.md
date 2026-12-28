---
title: "DM62: Everybody gets a partner"
group: "Unit 4: Graphs and networks"
summary: Match people with jobs, swap along a zigzag if you're stuck, and know when it's hopeless.
---
## What you'll learn

- what a matching is
- how to get one more pair by swapping
- the one reason why it can fail

## People and jobs

Four people and four jobs. A line means that this person can do this job:

```graph
alt: Four people 1 to 4 on the left, four jobs a to d on the right. 1 can do a and b, 2 only a, 3 can do a and c, and 4 can do b, c and d.
grid: none
x: -2.7..2.7
y: -2.2..2.2
segment (-1.98, 1.5) (1.98, 1.5)
segment (-1.98, 1.5) (1.98, 0.5)
segment (-1.98, 0.5) (1.98, 1.5)
segment (-1.98, -0.49) (1.98, 1.49)
segment (-1.98, -0.5) (1.98, -0.5)
segment (-1.98, -1.49) (1.98, 0.49)
segment (-1.98, -1.5) (1.98, -0.5)
segment (-1.98, -1.5) (1.98, -1.5)
point (-2, 1.5) "1"
point (-2, 0.5) "2"
point (-2, -0.5) "3"
point (-2, -1.5) "4"
point (2, 1.5) "a"
point (2, 0.5) "b"
point (2, -0.5) "c"
point (2, -1.5) "d"
```

> [!NOTE]
> A **matching** is a set of lines in which no two share a dot. So everybody has at most one partner. It's **perfect** if everybody has one.

In the language of [DM23](/tracks/discrete-math/dm23-no-arrow-twice), a matching that gives a job to everybody on the left is an injective function that only uses the lines.

## Stuck? Swap!

Give out the jobs one after the other. 1 takes a. Now 2 can only do a, and it's taken. Is that the end? No. 1 can also do b. So 2 takes a, and 1 moves to b:

```text
2 -- a == 1 -- b
```

Read it like this: -- is a free line, and == is a pair. The way starts and ends at someone without a partner, and free lines and pairs take turns. It's called an **augmenting path**. Swap everything on it: the free lines become pairs, and the pair becomes free. Before, there was 1 pair on it, and now there are 2.

Go on: 3 takes c, because a is taken. And 4 takes d. Everybody has a job: 1 b, 2 a, 3 c, 4 d.

> [!NOTE]
> A matching is as large as possible exactly when there's **no** augmenting path.

So look for one with BFS, swap, and repeat until there's none left. You never have to start again.

## When it's hopeless

Now say that 1 **can't** do b any more. Then 1 and 2 can both only do a. Two people, one job: it can't work. That's the pigeonhole principle from [DM40](/tracks/discrete-math/dm40-more-pigeons-than-holes).

Any group of people who together know too few jobs is a reason why it fails. The amazing thing is that it's the **only** reason:

> [!NOTE]
> **Hall's marriage theorem:** everybody on the left gets a partner exactly when every group on the left has together at least as many possible partners as it has members.

One direction is clear. For the other one, look at someone who stays alone, and follow all the zigzag ways from there. You reach some people and some jobs. All these jobs are taken (or you could swap), and each of them by one of these people. So the group has exactly one member more than it has jobs.

So again, there's a short proof in both cases: show the pairs, or show the group. Philip Hall proved this in 1935. The story about marriages came later.

## A quick test

If everybody on the left has exactly $`k`$ lines, and everybody on the right does, too, with $`k \ge 1`$, then there's a perfect matching. Take any group of $`m`$ people. $`k \cdot m`$ lines start there, and each job can take at most $`k`$ of them. So there are at least $`m`$ jobs.

That's why this works: split a deck of 52 cards into 13 piles of 4. Then you can always choose one card from each pile, so that you get one of each kind, from ace to king. Always!

## If wishes count

In real life, people have favorites. Then you don't only want pairs, but **stable** ones: no two people should like each other better than the partners they got. David Gale and Lloyd Shapley found a method for that in 1962. It gives young doctors a hospital and children a school, and there was a Nobel prize for it.

> [!PITFALL]
> "No free line is left" doesn't mean "as many pairs as possible". 1 with a, and then stuck: that's a matching that you can't simply extend, but you can still improve it with a swap.

> [!TIP]
> `matching({(1, a), (1, b), (2, a), (3, a), (3, c), (4, b), (4, c), (4, d)})` ([try it](/math#matching%28%7B%281%2C%20a%29%2C%20%281%2C%20b%29%2C%20%282%2C%20a%29%2C%20%283%2C%20a%29%2C%20%283%2C%20c%29%2C%20%284%2C%20b%29%2C%20%284%2C%20c%29%2C%20%284%2C%20d%29%7D%29)) shows each swap. If somebody stays alone, it names the group that has too few partners.

## Practice

How many pairs are possible at most?

1. In $`K_{3,5}`$
2. In the ring $`C_{10}`$
3. In the lines (1, a), (2, a), (3, a), (3, b)
4. In the lines (1, a), (1, b), (2, b), (2, c), (3, c)

Think:

5. A perfect matching has 9 pairs. How many dots does the network have?
6. How many perfect matchings does $`K_{4,4}`$ have?
7. How many perfect matchings does $`C_6`$ have?
8. In a class, every girl knows exactly 3 boys, and every boy knows exactly 3 girls. Can they all dance at the same time, each with somebody they know?
9. Five people together can do only four different jobs. Can each of them get a job of their own?

:::solution Answers
1. $`3`$, one for each on the smaller side.
2. $`5`$
3. $`2`$. 1 and 2 only have a.
4. $`3`$, with 1 a, 2 b, 3 c.
5. $`18`$
6. $`24`$, because $`4! = 24`$.
7. $`2`$. Take every second line, and there are two ways to start.
8. Yes. All the degrees are equal, so there's a perfect matching.
9. No, by the pigeonhole principle.
:::

## Self-check

> [!CHECK]
> - What does an augmenting path look like?
> - What's the only reason why somebody has to stay alone?
> - Why is there a perfect matching if all the degrees are equal?

## Checkpoint

One last question for this unit: how much water fits through a network of pipes at once? [DM63](/tracks/discrete-math/dm63-as-much-as-fits) answers it, and finds the matching again.

---
title: "RA18: Small isn't enough"
group: "Unit 2: Infinite sums"
summary: The terms have to go to 0. But some sums grow forever, even with terms that do.
---
## What you'll learn

- a quick test that a series diverges
- why the harmonic series passes every number
- how slow it is

## A test in one line

> [!NOTE]
> If $`\sum a_n`$ converges, then $`a_n \to 0`$.

> **Why?** $`a_n = s_n - s_{n - 1}`$. Both partial sums go to the same number $`s`$, so the difference goes to $`s - s = 0`$. ∎

Use it the other way round: **if the terms don't go to 0, the series diverges.** That's done in one look.

- $`\sum \frac{n}{n + 1}`$ diverges, because its terms go to 1.
- $`\sum (-1)^n`$ diverges, because its terms don't go anywhere.
- $`\sum q^n`$ diverges for $`q \ge 1`$ and for $`q \le -1`$, because the terms never get smaller than 1 in size.

## The door that doesn't open

And if the terms do go to 0? Then you know **nothing** yet. The most famous example is the **harmonic series**:

```math
1 + \frac{1}{2} + \frac{1}{3} + \frac{1}{4} + \frac{1}{5} + \dots
```

> [!NOTE]
> The harmonic series diverges.

> **Why?** Put the terms into blocks that double their length: $`\frac{1}{2}`$, then $`\frac{1}{3} + \frac{1}{4}`$, then $`\frac{1}{5} + \dots + \frac{1}{8}`$. The block that ends at $`\frac{1}{2^k}`$ has $`2^{k - 1}`$ terms, and none of them is smaller than $`\frac{1}{2^k}`$. So each block is at least $`2^{k - 1} \cdot \frac{1}{2^k} = \frac{1}{2}`$. After $`k`$ blocks, the sum is at least $`1 + \frac{k}{2}`$, and that passes every number. ∎

Nicole Oresme found this proof around 1350, 300 years before calculus. In the words of Cauchy's test: there's always one more block with a sum of at least $`\frac{1}{2}`$, however far out you are.

```graph
alt: The terms 1/2 to 1/16 as bars. Under each block of bars, a line shows where it starts and ends: 1/2 alone, 1/3 to 1/4, 1/5 to 1/8 and 1/9 to 1/16. The blocks get twice as long each time, and the bars in each one are at least as high as its last bar.
title: Every block adds at least 1/2
x: 1..17
y: -0.08..0.55
xstep: 2
ystep: 0.1
polygon (1.6, 0) (2.4, 0) (2.4, 0.5000) (1.6, 0.5000)
polygon (2.6, 0) (3.4, 0) (3.4, 0.3333) (2.6, 0.3333)
polygon (3.6, 0) (4.4, 0) (4.4, 0.2500) (3.6, 0.2500)
polygon (4.6, 0) (5.4, 0) (5.4, 0.2000) (4.6, 0.2000)
polygon (5.6, 0) (6.4, 0) (6.4, 0.1667) (5.6, 0.1667)
polygon (6.6, 0) (7.4, 0) (7.4, 0.1429) (6.6, 0.1429)
polygon (7.6, 0) (8.4, 0) (8.4, 0.1250) (7.6, 0.1250)
polygon (8.6, 0) (9.4, 0) (9.4, 0.1111) (8.6, 0.1111)
polygon (9.6, 0) (10.4, 0) (10.4, 0.1000) (9.6, 0.1000)
polygon (10.6, 0) (11.4, 0) (11.4, 0.0909) (10.6, 0.0909)
polygon (11.6, 0) (12.4, 0) (12.4, 0.0833) (11.6, 0.0833)
polygon (12.6, 0) (13.4, 0) (13.4, 0.0769) (12.6, 0.0769)
polygon (13.6, 0) (14.4, 0) (14.4, 0.0714) (13.6, 0.0714)
polygon (14.6, 0) (15.4, 0) (15.4, 0.0667) (14.6, 0.0667)
polygon (15.6, 0) (16.4, 0) (16.4, 0.0625) (15.6, 0.0625)
segment (1.6, -0.03) (2.4, -0.03)
segment (2.6, -0.03) (4.4, -0.03)
segment (4.6, -0.03) (8.4, -0.03)
segment (8.6, -0.03) (16.4, -0.03)
```

## Slower than you think

How far do you have to go until the sum passes 10? To 12367 terms. And for 100? The number of terms has 44 digits. A computer that adds a billion terms per second, and that started at the Big Bang, would be nowhere near that. If you only looked at the numbers, you'd swear that the series converges. That's why proofs are worth the trouble.

The growth is like $`\ln(N)`$. In unit 4, you'll see why.

## Something in between

$`\sum \frac{1}{n}`$ diverges, and $`\sum \frac{1}{n^2}`$ converges ([RA17](/tracks/real-analysis/ra17-almost-all-cancels)). So the question isn't whether the terms go to 0. It's **how fast** they do it. All tests in this unit answer that question.

> [!PITFALL]
> "The terms go to 0, so it converges" is the most common mistake with series. The other direction is true, and only that one.

> [!TIP]
> `converges(1/n)` ([try it](/math#converges%281%2Fn%29)) names a reason. `partialsums(1/n, n, 1, 20)` ([try it](/math#partialsums%281%2Fn%2C%20n%2C%201%2C%2020%29)) shows you the slow walk.

## Practice

What does the test with the limit of the terms tell you? "Diverges" or "nothing"?

1. $`\sum \frac{2n}{5n + 1}`$
2. $`\sum \frac{1}{\sqrt{n}}`$
3. $`\sum \cos\left(\frac{1}{n}\right)`$
4. $`\sum \frac{1}{n^2}`$
5. $`\sum \left(1 + \frac{1}{n}\right)^n`$

True or false?

6. If $`a_n \to 0`$, then $`\sum a_n`$ converges.
7. If $`\sum a_n`$ converges, then $`\sum (a_n + 1)`$ diverges.

And now:

8. How many blocks do you need until the proof above shows that the sum is at least 6?
9. Does $`\sum \frac{1}{100n}`$ converge?

:::solution Answers
1. Diverges. The terms go to $`\frac{2}{5}`$.
2. Nothing. The terms go to 0. (It diverges, as the next lesson shows.)
3. Diverges. The terms go to 1.
4. Nothing. (It converges.)
5. Diverges. The terms go to $`e`$.
6. False. The harmonic series is an example.
7. True. The terms $`a_n + 1`$ go to 1.
8. $`10`$. $`1 + \frac{10}{2} = 6`$. That's at $`\frac{1}{1024}`$.
9. No. If it did, 100 times it would converge, too, and that's the harmonic series.
:::

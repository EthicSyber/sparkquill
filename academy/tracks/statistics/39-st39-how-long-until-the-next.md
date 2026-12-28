---
title: "ST39: How long until the next?"
group: "Unit 3: Distributions"
summary: Waiting for something that can happen at any moment.
---
## What you'll learn

- how to find chances for the time until the next event
- how this fits together with the Poisson distribution
- why an old part can be as good as a new one

## No bus schedule

A shop has one customer every 10 minutes on average. They come at random, one independent of the other. The last one has just left. How long will it take until the next one comes?

"More than 5 minutes" means: **no** customer in 5 minutes. You know how to do that. In 5 minutes you expect half a customer, so by [ST37](/tracks/statistics/st37-rare-and-random)

```math
e^{-0.5} \approx 0.607
```

> **The wait is longer than $`x`$ with the chance $`e^{-x/\mu}`$, if it's $`\mu`$ on average.**

This is the **exponential distribution**. It's the wait for the first hit, [ST36](/tracks/statistics/st36-waiting-for-the-first), but without steps.

```graph
alt: A curve that starts at one tenth and falls. The area from 0 to a point that can be dragged is the chance that the next customer comes by then.
title: Waiting for the next customer
x: -2..45
y: -0.012..0.115
drag A = (5, 0) step 1
y = e^(-x/10)/10 for 0..45
area e^(-x/10)/10 for 0..A_x
show "chance of a wait up to A" = 1 - e^(-A_x/10)
```

The curve is highest at 0. Short waits are the most common ones. Long waits are rare, but they can get very long.

## Mean and median

The average wait is 10 minutes. How likely do you wait longer than that? $`e^{-1} \approx 0.368`$. So only 37% of the waits are longer than the average, and 63% are shorter. It's skewed to the right, and that pulls the mean up, just as in [ST5](/tracks/statistics/st05-which-middle).

The median is where half of the waits are over: $`e^{-x/10} = 0.5`$, so $`x = 10 \cdot \ln 2 \approx 6.93`$ minutes.

If you know exponential decay from [AT38](/tracks/algebra-2/at38-doubling-and-halving), this is the same curve, and the median is the half-life. Each atom waits for its own decay, and none of them knows how old it is.

## No memory

You've waited for 20 minutes, and nobody has come. How much longer will it take? 10 minutes on average, the same as at the start.

> [!PITFALL]
> "No memory" fits customers, radioactive atoms and cosmic rays that hit a memory chip. It does **not** fit things that wear out. An old car breaks down more easily than a new one, and a 90-year-old has fewer years ahead than a child. For those, you need other curves.

> [!TIP]
> [`expcdf(10, 5)`](/math#expcdf%2810%2C%205%29) is the chance that the next one comes within 5 minutes, if it takes 10 on average.

## Practice

A server fails once every 100 days on average, and it doesn't wear out. Round to three decimals.

1. How likely does it run for more than 100 days without a failure?
2. How likely does it fail within 200 days?

A help line gets a call every 4 minutes on average. Round to three decimals.

3. How likely does the next call come within 2 minutes?
4. You leave the desk for one minute. How likely do you miss no call?

5. 10 buses an hour come at random. How many minutes do you wait on average?

Think it through.

6. How likely is a wait longer than the median?
7. You've waited for 15 minutes already, and the average wait is 8 minutes. How many more minutes do you wait on average?
8. A light bulb gets weaker with time. Is its life exponential?
9. How likely is a wait longer than twice the median?

:::solution Answers
1. 0.368
2. 0.865
3. 0.393
4. 0.779
5. 6
6. $`\frac{1}{2}`$
7. 8
8. No
9. $`\frac{1}{4}`$
:::

## Self-check

> [!CHECK]
> - What does "longer than x" mean in terms of events?
> - Why is the median smaller than the mean here?
> - Which things have no memory, and which ones do?

## Checkpoint

Now for the most famous curve of all. [ST40](/tracks/statistics/st40-the-bell-curve).

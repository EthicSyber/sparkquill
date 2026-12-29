---
title: "NM15: Check what you get"
group: "Unit 1: Rounding and errors"
summary: Three disasters, and the habits that would have stopped them.
---
## What you'll learn

- how to compare two results the right way
- what inf and nan want to tell you
- a short list of checks for every calculation

## Never ask "is it equal?"

```python
>>> 0.1 + 0.2 == 0.3
False
```

After this unit, that's no surprise. A program with a line like this waits forever for a moment that never comes. Ask if the two are **close enough**:

```math
|a - b| \le \text{tolerance}
```

How large should the tolerance be? A fixed one like $`10^{-9}`$ is fine for numbers around 1. For the distance to the sun in meters, it's much too strict, because even the gap between two numbers is larger there. So use a **relative** one: the difference may be a small part of the numbers.

```python
>>> math.isclose(0.1 + 0.2, 0.3)
True
```

By default, `isclose` allows a relative difference of $`10^{-9}`$. If you compare with 0, you have to give an absolute tolerance, because no relative one works there.

## inf and nan

If a number gets too large, a computer says inf. If something makes no sense, it says nan, "not a number". A nan is contagious: whatever you calculate with it is nan again. And it isn't equal to anything, not even to itself. If you find one in your result, don't throw it away. Go back to the first place where it showed up. That's where the mistake is.

## Three true stories

**The stock exchange, 1982.** Vancouver started a new index at 1000 points. It was updated about 3000 times a day, and each time, the computer **cut off** the digits after the third place instead of rounding. Every time, that was hardly anything, but always **downward**. After 22 months, the index stood at 524.811. Calculated properly, it was 1098.892.

**The missile, 1991.** An air defense system counted time in tenths of a second, with 24 bits. You know that 0.1 has no end in base 2. The error was about 0.000000095 seconds for each tick. After 100 hours, that's

```math
100 \cdot 3600 \cdot 10 \cdot 0.000000095 \approx 0.34
```

seconds. In that time, a missile flies more than half a kilometer. The system looked at the wrong place, and 28 soldiers died.

**The rocket, 1996.** The first Ariane 5 broke apart 37 seconds after its start. A program had put a speed, stored in 64 bits, into a box with 16 bits. It worked in the older, slower rocket. Here, the number was above 32767, the largest one that fits.

None of these machines was broken. Each one did exactly what it had been told.

## The checklist

1. **Estimate first.** Do you expect 5 or 5000? Then you notice a slipped point.
2. **Do it again with another step or with more digits.** The digits that stay the same are probably right.
3. **Do it another way.** If two ways agree, that's a very good sign.
4. **Put it back in.** For an equation, check whether the solution solves it.
5. **Try a case that you know.** A program that gets $`\int_0^1 x \, dx`$ wrong won't get your problem right.
6. **Look for a minus** between numbers that are nearly equal.

> [!PITFALL]
> Many digits aren't a sign of quality. Every computer shows you 16 digits, even if none of them is right.

> [!TIP]
> `offby(524.811, 1098.892)` ([try it](/math#offby%28524.811%2C%201098.892%29)) shows how wrong the index was, and `stored(0.1)` ([try it](/math#stored%280.1%29)) why the clock ran away.

## Practice

1. The tolerance is 0.001. Are 2.0004 and 2 close enough?
2. The relative tolerance is 0.01. Are 1000 and 1008 close enough?
3. And 1 and 1.02?
4. What's the sum of nan and 5?
5. A clock loses 0.001 seconds in each minute. How many seconds does it lose in 100 hours?
6. An index loses 0.0005 at each update, on average. How much does it lose in 3000 updates?
7. A box with 16 bits holds whole numbers up to 32767. What's that plus one, as a power of 2? Give the exponent.
8. With $`h = 0.1`$, you get 0.74622, with $`h = 0.05`$ 0.74676, and with $`h = 0.025`$ 0.74681. To how many places after the point do the last two agree, if you round them?
9. Is `x == 0.3` a good question after a long calculation?

:::solution Answers
1. Yes. They differ by 0.0004.
2. Yes. 8 is less than 1% of 1000.
3. No. Here, 0.02 is 2%.
4. nan. It's contagious.
5. $`6`$. $`100 \cdot 60 \cdot 0.001`$
6. $`1.5`$. $`3000 \cdot 0.0005`$, and that's one day
7. $`15`$. $`2^{15} = 32768`$
8. $`4`$. Both are 0.7468.
9. No. Ask if the difference is small enough.
:::

## Self-check

> [!CHECK]
> - When do you need a relative tolerance, and when an absolute one?
> - What do you do if you find a nan?
> - Which two checks work even if you don't know the right answer?

## Checkpoint

That's the first unit. You know where errors come from, when they grow, and how to keep an eye on them. Now it's time to use a computer for what it does best: guess, check and get closer, until an equation that nobody can solve is solved. That's unit 2.

---
title: "NM31: Which way?"
group: "Unit 2: Solving equations step by step"
summary: Choose the right method, and find out where a planet is.
---
## What you'll learn

- how to choose a method for a problem
- how good programs combine several of them
- how to solve an equation that's 400 years old

## Your toolbox

| Method | Needs | Speed | Safe? |
|---|---|---|---|
| Bisection | a bracket | one digit in 3 or 4 steps | yes |
| False position | a bracket | often better, sometimes terrible | yes |
| Secant | two guesses | digits times 1.6 | no |
| Newton | a guess and a slope | digits times 2 | no |
| Newton with a bracket | a bracket and a slope | digits times 2 | yes |
| Fixed point | $`x = g(x)`$ | depends on the slope | if the slope is small |

A few questions lead you to the right one:

1. **Can you get a bracket?** Then take a safe method.
2. **Can you get the slope?** Then use Newton steps inside the bracket.
3. **No slope?** Use secant steps inside the bracket.
4. **Many equations at once?** Newton for several letters, or round by round if they're linear and huge.

Richard Brent put this together in 1973. His method keeps a bracket, tries fast steps first, and cuts in half if they don't help. In Python, it's called `brentq`, and it's what most people should use for one equation.

## Where's the planet?

A planet doesn't move at a constant speed. Close to the sun, it's faster. Johannes Kepler found the rule in 1609, and an equation comes with it:

```math
E - k \cdot \sin E = M
```

$`M`$ is known: it grows evenly with the time. The number $`k`$ says how long and narrow the orbit is. (Astronomers write $`e`$, but that letter is taken here.) You're looking for $`E`$, because from that, you get the place. There's no formula for it. Kepler himself wrote that he couldn't solve it exactly, and that he'd be grateful to anyone who could.

Take a comet with $`k = 0.5`$ at $`M = 1`$.

**Is there a solution?** Let $`f(E) = E - 0.5 \sin E - 1`$. $`f(1) \approx -0.42`$ and $`f(2) \approx 0.55`$, so there's one between 1 and 2.

**Round and round.** The equation is almost a fixed-point rule already: $`E = 1 + 0.5 \sin E`$. The slope is $`0.5 \cos E`$, and that's never larger than 0.5. So it settles, wherever you start:

```math
1 \to 1.4207 \to 1.4944 \to 1.4985 \to 1.4987
```

Near the solution, the slope is only 0.036. That's a lucky case, and one digit more for each step is easy to get.

**Newton.** The slope of $`f`$ is $`1 - 0.5 \cos E`$. From 1, you get 1.5765, then 1.5002, and then 1.498702. One more step, and it's right to ten digits: 1.498701134.

**Check it.** $`1.498701 - 0.5 \cdot \sin(1.498701) \approx 1.000000`$. That's $`M`$.

For orbits like that of the Earth, with $`k = 0.0167`$, three rounds are enough. For a comet with $`k = 0.99`$, the slope can be almost 1, and going round and round crawls. Then take Newton with a bracket. Each problem has its own best way.

## What to do with a new problem

1. **Look.** Draw it, or make a table of signs.
2. **Choose.** Safe first, fast second.
3. **Solve.** With a tolerance and an emergency brake.
4. **Check.** Put it back in. Ask how touchy the question was.

> [!PITFALL]
> Don't ask for the fastest method if you solve one equation once. The computer is done before you've finished thinking about it. Take the safe one.

> [!TIP]
> `fixedpoint(E = 1 + 0.5sin(E), 1)` ([try it](/math#fixedpoint%28E%20%3D%201%20%2B%200.5sin%28E%29%2C%201%29)), `newton(E - 0.5sin(E) = 1, 1)` ([try it](/math#newton%28E%20-%200.5sin%28E%29%20%3D%201%2C%201%29)) and `safenewton(E - 0.5sin(E) = 1, 1, 2)` ([try it](/math#safenewton%28E%20-%200.5sin%28E%29%20%3D%201%2C%201%2C%202%29)) all find the planet. Count their steps.

## Practice

Which method fits best: bisection, secant, Newton, or round by round?

1. You only learn whether a pressure is too high or too low, and you have a bracket.
2. You have a formula for the function and for its slope, and a very good guess.
3. The function is a simulation without a slope, and you have two good guesses.
4. A linear system with a million equations and a dominant diagonal.

And now the planet, with $`k = 0.5`$ and $`M = 2`$:

5. The rule is $`E = 2 + 0.5 \sin E`$. Start at 2. What comes out? Give 3 places after the point.
6. What's the slope of $`E - 0.5 \sin E`$ at $`E = 0`$?
7. How large can the slope of the rule be at most?
8. With $`k = 0`$, the orbit is a circle. What's $`E`$ for $`M = 2`$?
9. With $`M = \pi`$, the solution is $`\pi`$ for every $`k`$. What's $`\sin \pi`$?

:::solution Answers
1. Bisection. It only needs the sign.
2. Newton. Close to the zero, nothing is faster.
3. Secant. It needs only values.
4. Round by round. Elimination would take forever.
5. $`2.455`$. $`2 + 0.5 \cdot \sin 2 \approx 2.4546`$
6. $`0.5`$. $`1 - 0.5 \cdot \cos 0`$
7. $`0.5`$. $`0.5 \cos E`$ is largest if the cosine is 1.
8. $`2`$. Then the equation says $`E = M`$.
9. $`0`$. So $`\pi - k \cdot 0 = \pi`$ is always true.
:::

## Self-check

> [!CHECK]
> - Which questions do you ask before you choose a method?
> - Why do good programs combine a safe method with a fast one?
> - Why is Kepler's equation easy for the Earth and hard for some comets?

## Checkpoint

That's the second unit. No equation can hide from you anymore just because it has no formula. So far, you always knew the function. What if you only know a few of its points, from a measurement, and want to know what's between them? That's unit 3.

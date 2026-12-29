---
title: "NM79: Which step?"
group: "Unit 5: Simulating motion"
summary: A few questions tell you how to simulate a problem, and how to trust the result.
---
## What you'll learn

- which method to take for which problem
- a checklist for every simulation
- where to go from here

## Five questions

1. **What's the state?** Write down all numbers that you need to know to go on: places, speeds, amounts, temperatures.
2. **What are the rules?** One for each letter, with first derivatives only.
3. **Is it stiff?** If long steps explode although the solution is calm, take a backward method.
4. **Does energy stay, and is the time long?** Then take the leapfrog.
5. **Is it sometimes calm and sometimes wild?** Then let the steps fit.

And if nothing special comes up, take **RK4**.

## All methods at a glance

| Method | Looks per step | Order | Good for |
|---|---|---|---|
| Euler | 1 | 1 | a first try, and understanding |
| Heun, midpoint | 2 | 2 | simple programs, steps that fit |
| RK4 | 4 | 4 | nearly everything |
| Leapfrog | 1 | 2 | planets, molecules, springs |
| Backward Euler | an equation | 1 | stiff problems, heat |

Euler's method is rarely the best one. But every other method grew out of it.

## A checklist

Before you trust a simulation:

- **Half the step.** Does the result stay the same? The change tells you the error, as in [NM67](/tracks/numerical-methods/nm67-how-far-off-is-it).
- **A known case.** Try a problem with a known answer first.
- **What should stay the same?** Check the energy, the mass, or the number of people.
- **Something extreme.** Set the push to 0. Take one planet only. Does the result make sense?
- **A tiny push.** If the result changes completely, don't trust the details.

Notice what's not on the list: "It looks good." Wrong simulations look good, too.

## Three kinds of errors

- **The model** is simpler than the world. Shorter steps don't help.
- **The steps** aren't endlessly small. Shorter steps help.
- **The rounding** of the computer adds up, as in [NM7](/tracks/numerical-methods/nm07-round-every-time). Shorter steps make it **worse**.

Usually, the first one is by far the largest. If you don't know the air drag better than to 10%, ten right digits are useless.

> [!PITFALL]
> Don't make the steps shorter and shorter without looking. At some point, the rounding wins, as for slopes in [NM13](/tracks/numerical-methods/nm13-not-too-small). With RK4, you're often there after a few thousand steps.

> [!TIP]
> `steprace(y' = -0.1(y - 20), y(0) = 80, 10, 20)` ([try it](/math#steprace%28y%27%20%3D%20-0.1%28y%20-%2020%29%2C%20y%280%29%20%3D%2080%2C%2010%2C%2020%29)) and `energyrace(-sin(x), (x, 1, 0), 60, 600)` ([try it](/math#energyrace%28-sin%28x%29%2C%20%28x%2C%201%2C%200%29%2C%2060%2C%20600%29)) let the methods race on your own problem.

## Practice

Which method do you take? Choose from: RK4, leapfrog, backward Euler, steps that fit.

1. The moons of Jupiter over 10,000 years.
2. A chemical reaction with parts that are a million times faster than others.
3. A comet that comes very close to the sun once.
4. A tank that slowly fills up, for an hour.
5. A rocket's height for one minute, with air and changing weight.

And now:

6. With half the step, a result changes from 7.31 to 7.312. Which kind of error is probably larger now, the steps or the model?
7. A simulation of a pond starts with 500 liters, nothing flows in or out, and at the end there are 520 liters. What does that tell you?
8. RK4 gives 4.000 with 1,000 steps, 4.000 with 10,000 steps and 4.003 with a trillion steps. What's going on?
9. Which three things do you write down first for a new simulation?

:::solution Answers
1. The leapfrog. The time is long, and the energy stays.
2. Backward Euler. That's stiff.
3. Steps that fit: long ones far away, short ones close to the sun.
4. RK4. It's calm and short.
5. RK4. There's friction, so no energy has to stay.
6. The model. The steps are already good to about three digits.
7. There's a mistake, or the steps are too long. The amount should stay the same.
8. The rounding has won. A trillion tiny errors add up.
9. The state, the rules and the step.
:::

## Self-check

> [!CHECK]
> - Which method do you take if nothing special comes up?
> - Name three checks for a simulation.
> - Which kind of error doesn't get better with shorter steps?

## Checkpoint

That's the whole track. You know how a computer rounds, how it finds zeros, how it draws a curve through points, how it measures slopes and areas, and now how it puts the world in motion. And you know the most important thing: how to find out if it's right. Pick something that moves, write down its state and its rules, and take the first step.

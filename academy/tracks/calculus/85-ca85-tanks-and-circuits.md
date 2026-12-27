---
title: "CA85: Tanks and circuits"
group: "Unit 6: Differential equations"
summary: What comes in, minus what goes out. That's the whole recipe.
---
## What you'll learn

- how to turn a story into a differential equation
- how to follow salt through a tank
- how a current grows in a coil

## In minus out

Most equations about the real world start with the same sentence:

> **How fast it changes = what comes in − what goes out.**

*A tank holds 100 liters of clean water. Salt water with 30 grams per liter flows in, 5 liters a minute. It mixes, and 5 liters a minute flow out. How much salt is in the tank?*

Call it $`Q`$, in grams. In: $`5 \cdot 30 = 150`$ grams a minute. Out: 5 of the 100 liters, and with them $`\frac{5}{100}`$ of the salt that's there:

```math
Q' = 150 - \frac{Q}{20}
```

That's the cooling equation from [CA81](/tracks/calculus/ca81-cooling-down). It rests at 3000, and it starts at 0:

```math
Q = 3000 - 3000e^{-t/20}
```

3000 grams in 100 liters are 30 grams per liter. In the end, the tank is as salty as what flows in. That's a good check.

## When the tank fills up

*Now 3 liters a minute come in with 20 grams per liter, and only 2 liters a minute flow out.* The tank holds 100 liters at the start, and $`100 + t`$ after $`t`$ minutes. So

```math
Q' = 60 - \frac{2Q}{100 + t}
```

It's linear, with $`p = \frac{2}{100 + t}`$. The factor is $`e^{2 \ln(100 + t)} = (100 + t)^2`$:

```math
\left((100 + t)^2 Q\right)' = 60(100 + t)^2 \qquad (100 + t)^2 Q = 20(100 + t)^3 + C
```

From $`Q(0) = 0`$ you get $`C = -20 \cdot 100^3`$, and

```math
Q = 20(100 + t) - \frac{20 \cdot 100^3}{(100 + t)^2}
```

After 100 minutes, 200 liters with 3500 grams of salt are in the tank.

```graph
alt: The salt in the two tanks over 100 minutes. In the first, it climbs fast and levels off near 3000 grams. In the second, it climbs more slowly but keeps going, and reaches 3500 grams after 100 minutes.
title: Grams of salt over time
x: -5..110
y: -300..4000
xstep: 20
ystep: 1000
y = 3000 - 3000e^(-x/20) for 0..110 "full tank"
y = 20(100 + x) - 20*100^3/(100 + x)^2 for 0..110
text (66, 1700) "it fills up"
dashed segment (0, 3000) (110, 3000)
point (100, 3500)
```

## The same equation with electricity

A coil doesn't like changes. If you connect a battery with the voltage $`V`$ to a coil $`L`$ and a resistor $`R`$, the current $`I`$ follows

```math
L I' + R I = V
```

*With $`L = 2`$, $`R = 10`$ and $`V = 30`$:* divide by 2, so $`I' + 5I = 15`$. It rests at 3, and from $`I(0) = 0`$ it's $`I = 3 - 3e^{-5t}`$. After one second, the coil has practically given up its resistance.

Salt, coffee, current: whoever solves one of them has solved them all. That's what math is good for.

## A recipe for stories

1. Give the unknown a letter and a unit.
2. Write what comes in and what goes out, per minute or per year.
3. Write down the start.
4. Look at the end first: where does it rest? Then solve.
5. Check the units, and compare the solution with step 4.

> [!PITFALL]
> What flows out depends on how salty the tank is **now**. It's the outflow times $`\frac{Q}{\text{volume}}`$, not times the 30 grams from the pipe.

> [!TIP]
> [`Q' = 60 - 2Q/(100 + t), Q(0) = 0`](/math#Q%27%20%3D%2060%20-%202Q%2F%28100%20%2B%20t%29%2C%20Q%280%29%20%3D%200) solves the tank that fills up.

## Practice

Use $`t`$ for the time in minutes and $`Q`$ for the salt in grams.

1. A tank holds 50 liters of clean water. 2 liters a minute with 10 grams per liter flow in, and 2 liters a minute flow out. Write the equation for $`Q`$.
2. Where does $`Q`$ rest in problem 1?
3. Solve problem 1.
4. A tank holds 200 liters with 1000 grams of salt. Clean water flows in and out, 10 liters a minute. Solve for $`Q`$.
5. When is half of the salt gone in problem 4? Write it exactly.
6. Solve $`I' + 4I = 20`$ with $`I(0) = 0`$.
7. You get 100 dollars a month and spend 5 percent of what you have each month. With $`y' = 100 - 0.05y`$, where does your money go in the end?
8. A drug drips into the blood at 6 mg an hour, and the body removes a share of 0.3 an hour. How many mg stay in the blood in the long run?

:::solution Answers
1. $`Q' = 20 - \dfrac{Q}{25}`$
2. At 500 grams. That's 10 grams per liter.
3. $`Q = 500 - 500e^{-t/25}`$
4. $`Q = 1000e^{-t/20}`$
5. $`t = 20 \ln 2`$
6. $`I = 5 - 5e^{-4t}`$
7. To 2000 dollars.
8. 20 mg
:::

## Self-check

> [!CHECK]
> - Which sentence stands behind all of these equations?
> - What changes when more flows in than out?
> - How can you check a solution without solving again?

## Checkpoint

What if there's a $`y^2`$ in it, and the letters can't be sorted? Then change the letter: [CA86](/tracks/calculus/ca86-a-new-letter-again).

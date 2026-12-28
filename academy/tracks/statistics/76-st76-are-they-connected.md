---
title: "ST76: Are they connected?"
group: "Unit 5: Tests"
summary: Two questions in one table.
---
## What you'll learn

- how to read a two-way table
- what you'd expect if two things have nothing to do with each other
- what a connection doesn't tell you

## Phones and sleep

100 people answer two questions: "Is your phone next to your bed?" and "Do you sleep well?"

| | Sleeps badly | Sleeps well | Together |
|---|---|---|---|
| Phone by the bed | 30 | 20 | **50** |
| Phone somewhere else | 15 | 35 | **50** |
| **Together** | **45** | **55** | **100** |

60% of the people with a phone by the bed sleep badly, and only 30% of the others. Is that luck?

The null hypothesis says that the two things are **independent**. You know what that means from [ST23](/tracks/statistics/st23-if-you-already-know): one of them doesn't change the chances of the other one.

## What would you expect?

45 of 100 people sleep badly. If the phone doesn't matter, that share is the same in both rows. So of the 50 people in the first row, you'd expect

```math
50 \cdot \frac{45}{100} = 22.5
```

> **Expected = row total · column total : everything**

Do that for each of the four fields:

| Expected | Sleeps badly | Sleeps well |
|---|---|---|
| Phone by the bed | 22.5 | 27.5 |
| Phone somewhere else | 22.5 | 27.5 |

Now it's the chi-squared from [ST75](/tracks/statistics/st75-does-it-fit). Every field is off by 7.5:

```math
\frac{7.5^2}{22.5} + \frac{7.5^2}{27.5} + \frac{7.5^2}{22.5} + \frac{7.5^2}{27.5} \approx 9.09
```

## The degrees of freedom

The totals are fixed. If you know **one** field of this table, you can work out the other three. So there's only 1 degree of freedom. In general:

```math
(\text{rows} - 1) \cdot (\text{columns} - 1)
```

For 1 degree of freedom, the line is at 3.84. 9.09 is far beyond it, and the p-value is 0.0026. The two things are connected.

```graph
alt: Two pairs of bars. With the phone by the bed, 30 sleep badly and 20 well. With the phone somewhere else, 15 sleep badly and 35 well.
title: Out of 50 people each
x: 0..5
y: -4..42
bars 30, 20, 15, 35 "bed: badly, bed: well, else: badly, else: well"
```

## A large table

The Titanic sank in 1912 with about 2200 people on board. Who survived?

| | First class | Second class | Third class | Crew |
|---|---|---|---|---|
| Survived | 203 | 118 | 178 | 212 |
| Died | 122 | 167 | 528 | 673 |

62% of the first class, and only 25% of the third. With $`(2 - 1) \cdot (4 - 1) = 3`$ degrees of freedom, chi-squared is 190. The line is at 7.81. Nobody needs a p-value for that.

Chi-squared says **that** there's a connection, but not **where**. For that, look at the fields that add the most. Here it's the first class, with far more survivors than expected.

## Connected isn't caused

So the phone ruins your sleep? Maybe. But it could also be:

- **The other way round.** People who can't sleep take their phone to bed.
- **Something else behind both.** People with a lot of stress sleep badly, and always want to be reachable.

A table can't tell these apart. An experiment can: let chance decide who puts the phone away.

> [!PITFALL]
> Each person belongs in **exactly one** field. If people may give two answers, or are asked twice, the test doesn't work.

> [!TIP]
> `chisqtable([[30, 20], [15, 35]])` ([try it](/math#chisqtable%28%5B%5B30%2C%2020%5D%2C%20%5B15%2C%2035%5D%5D%29)) takes the table row by row, without the totals. If you expect less than 5 in a field of a small table, [`fisher(7, 3, 2, 8)`](/math#fisher%287%2C%203%2C%202%2C%208%29) counts exactly.

## Practice

200 students, half of them from the morning group and half from the evening group. In the morning, 60 of 100 pass a test. In the evening, 30 of 100.

1. What share of the morning group passes?
2. What share of all students passes?

A table has 100 people in all. How many do you expect in the field?

3. The row has 60 people, and the column has 50.
4. The row has 50, and the column has 40.

In another field, you see 30 people, and expect 20.

5. How far is it off?
6. How much does this field add to chi-squared?

Think it through.

7. How many degrees of freedom does a table with 2 rows and 2 columns have?
8. Chi-squared is 5.1 with 1 degree of freedom. Is that significant at 5%?
9. How many degrees of freedom does a table with 3 rows and 4 columns have?

:::solution Answers
1. 0.6
2. 0.45
3. 30
4. 20
5. 10
6. 5
7. 1
8. Yes
9. 6
:::

## Self-check

> [!CHECK]
> - How do you find the expected number for a field?
> - Why does a table with two rows and two columns have only 1 degree of freedom?
> - Name three explanations for a connection.

## Checkpoint

Tests are cheap. A computer does a thousand of them before lunch. That's a problem. [ST77](/tracks/statistics/st77-many-tests-many-false-alarms).

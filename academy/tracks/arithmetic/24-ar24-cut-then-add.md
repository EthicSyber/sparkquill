---
title: "AR24: Cut, then add"
group: "Unit 2: Fractions"
summary: Add and subtract any fractions: first equal pieces, then count.
---
## What you'll learn

- how to add and subtract fractions with different bottoms
- how to check the result with an estimate
- what happens with more than two

## Half a pizza and a third

You eat $`\frac{1}{2}`$ of a pizza, and your friend eats $`\frac{1}{3}`$. How much is gone? You can't count "1 and 1 makes 2 pieces", because the pieces are different. It's like adding 1 dollar and 1 cent.

But you know what to do. In [AR23](/tracks/arithmetic/ar23-pieces-that-fit-both), you cut both into sixths:

```math
\frac{1}{2} + \frac{1}{3} = \frac{3}{6} + \frac{2}{6} = \frac{5}{6}
```

```graph
alt: Three bars of the same length with 6 parts each. 3 are filled, then 2, and in the last one 5.
grid: none
x: -0.5..15.5
y: -0.4..4.6
polygon (0, 3.2) (6, 3.2) (6, 4.2) (0, 4.2)
segment (6, 3.2) (12, 3.2)
segment (6, 4.2) (12, 4.2)
segment (12, 3.2) (12, 4.2)
segment (2, 3.2) (2, 4.2)
segment (4, 3.2) (4, 4.2)
segment (8, 3.2) (8, 4.2)
segment (10, 3.2) (10, 4.2)
text (13.8, 3.7) "1/2"
polygon (0, 1.6) (4, 1.6) (4, 2.6) (0, 2.6)
segment (4, 1.6) (12, 1.6)
segment (4, 2.6) (12, 2.6)
segment (12, 1.6) (12, 2.6)
segment (2, 1.6) (2, 2.6)
segment (6, 1.6) (6, 2.6)
segment (8, 1.6) (8, 2.6)
segment (10, 1.6) (10, 2.6)
text (13.8, 2.1) "1/3"
polygon (0, 0) (10, 0) (10, 1) (0, 1)
segment (10, 0) (12, 0)
segment (10, 1) (12, 1)
segment (12, 0) (12, 1)
segment (2, 0) (2, 1)
segment (4, 0) (4, 1)
segment (6, 0) (6, 1)
segment (8, 0) (8, 1)
text (13.8, 0.5) "5/6"
```

> [!NOTE]
> 1. Find a **common bottom**.
> 2. Write both fractions with it.
> 3. Add or subtract the **tops**. The bottom stays.
> 4. **Shorten** if you can.

## Subtracting

*$`\frac{5}{6} - \frac{3}{4}`$:* sixths and quarters both can be cut into twelfths. $`\frac{10}{12} - \frac{9}{12} = \frac{1}{12}`$. They're almost the same, and that's why so little is left.

## Is the result possible?

Fractions are perfect for a quick guess with the landmarks 0, $`\frac{1}{2}`$ and 1.

*$`\frac{7}{8} + \frac{4}{9}`$:* that's almost 1, and a bit less than a half. So it has to be a bit less than one and a half. Now calculate:

```math
\frac{7}{8} + \frac{4}{9} = \frac{63}{72} + \frac{32}{72} = \frac{95}{72} = 1\frac{23}{72}
```

That fits.

> [!PITFALL]
> $`\frac{1}{2} + \frac{1}{3}`$ isn't $`\frac{2}{5}`$. A guess finds this mistake at once: $`\frac{2}{5}`$ is *less* than the half that you started with. You can't add something and get less.

## Three or more

It works the same way. Find one bottom for all of them:

```math
\frac{1}{2} + \frac{1}{4} + \frac{1}{8} = \frac{4}{8} + \frac{2}{8} + \frac{1}{8} = \frac{7}{8}
```

Do you see what comes next? If you add $`\frac{1}{16}`$, you get $`\frac{15}{16}`$. Each time, half of what's missing gets filled. You'll come closer and closer to 1 and never get there. Many years of math later, this is called a *series*.

You may also change the order. In $`\frac{2}{3} + \frac{3}{5} + \frac{1}{3}`$, there are two friends: $`\frac{2}{3} + \frac{1}{3} = 1`$, so it's $`1\frac{3}{5}`$.

> [!TIP]
> `1/2 + 1/3` ([try it](/math#1%2F2%20%2B%201%2F3)) shows every step. Type a guess first, and then look.

## Practice

Shorten the result if you can:

1. $`\frac{1}{4} + \frac{1}{2}`$
2. $`\frac{1}{3} + \frac{2}{5}`$
3. $`\frac{3}{4} - \frac{2}{3}`$
4. $`\frac{1}{6} + \frac{3}{10}`$
5. $`\frac{7}{8} - \frac{5}{12}`$
6. $`\frac{4}{5} + \frac{2}{3}`$
7. $`\frac{1}{2} + \frac{1}{3} + \frac{1}{6}`$

Find the fraction:

8. You read $`\frac{1}{4}`$ of a book on Saturday and $`\frac{2}{5}`$ on Sunday. Which part have you read?
9. Which part is left?

:::solution Answers
1. $`\frac{3}{4}`$: $`\frac{1}{4} + \frac{2}{4}`$
2. $`\frac{11}{15}`$: $`\frac{5}{15} + \frac{6}{15}`$
3. $`\frac{1}{12}`$: $`\frac{9}{12} - \frac{8}{12}`$
4. $`\frac{7}{15}`$: $`\frac{5}{30} + \frac{9}{30} = \frac{14}{30}`$
5. $`\frac{11}{24}`$: $`\frac{21}{24} - \frac{10}{24}`$
6. $`1\frac{7}{15}`$: $`\frac{12}{15} + \frac{10}{15} = \frac{22}{15}`$
7. $`1`$: $`\frac{3}{6} + \frac{2}{6} + \frac{1}{6}`$
8. $`\frac{13}{20}`$: $`\frac{5}{20} + \frac{8}{20}`$
9. $`\frac{7}{20}`$: $`\frac{20}{20} - \frac{13}{20}`$
:::

## Self-check

> [!CHECK]
> - Why do the pieces have to be equal before you add?
> - Which quick guess shows that 1/2 + 1/3 can't be 2/5?
> - Which step comes last?

## Checkpoint

You can add and subtract any fractions. In [AR25](/tracks/arithmetic/ar25-wholes-and-parts-apart), whole numbers come along with them.

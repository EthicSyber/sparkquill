---
title: "AR31: Fractions in words"
group: "Unit 2: Fractions"
summary: Find out what the fraction belongs to, and turn a story about parts into a calculation.
---
## What you'll learn

- how to ask "a part of what?"
- how to tell the four operations apart in a story
- how to draw a bar when you're stuck

## A part of what?

*A bag of flour has 2 kg in it. You use $`\frac{1}{4}`$.* And: *you use $`\frac{1}{4}`$ kg.*

Those are different! The first one is a quarter **of the bag**, so it's $`\frac{1}{4} \times 2 = \frac{1}{2}`$ kg. The second one is an amount of its own, whatever is in the bag. What's left is $`2 - \frac{1}{2} = 1\frac{1}{2}`$ kg in the first case, and $`2 - \frac{1}{4} = 1\frac{3}{4}`$ kg in the second.

> [!NOTE]
> A fraction with a **unit** (kg, hours, cups) is an amount. You can add and subtract it. A fraction **of something** is a share. You multiply with it.

## Which operation is it?

| The story | The calculation |
|---|---|
| $`\frac{3}{4}`$ liter and $`\frac{1}{2}`$ liter together | add |
| How much more is it? How much is left? | subtract |
| $`\frac{2}{3}`$ of the 24 children, or 5 packs of $`\frac{3}{4}`$ kg | multiply |
| How many glasses of $`\frac{1}{5}`$ liter can you fill? | divide |

If you don't know which one it is, put easy whole numbers into the story. "How many glasses of 2 liters can I fill with 6 liters?" Of course: $`6 \div 2`$. With fractions, it's the same operation.

## Of the rest

*Ben has 60 euros. He spends $`\frac{1}{3}`$ on a book and $`\frac{1}{4}`$ **of the rest** on lunch. How much is left?*

After the book, $`\frac{2}{3}`$ are left, 40 euros. A quarter of **these 40** is 10. So 30 euros are left.

```graph
alt: Two bars that stand for 60 euros. In the first one, 2 of 3 parts are filled, 40 euros. In the second one, 3 of 6 parts are filled, 30 euros.
grid: none
x: -0.5..15.5
y: -0.4..3
polygon (0, 1.6) (8, 1.6) (8, 2.6) (0, 2.6)
segment (8, 1.6) (12, 1.6)
segment (8, 2.6) (12, 2.6)
segment (12, 1.6) (12, 2.6)
segment (4, 1.6) (4, 2.6)
text (13.8, 2.1) "40 left"
polygon (0, 0) (6, 0) (6, 1) (0, 1)
segment (6, 0) (12, 0)
segment (6, 1) (12, 1)
segment (12, 0) (12, 1)
segment (2, 0) (2, 1)
segment (4, 0) (4, 1)
segment (8, 0) (8, 1)
segment (10, 0) (10, 1)
text (13.8, 0.5) "30 left"
```

> [!PITFALL]
> Don't add $`\frac{1}{3}`$ and $`\frac{1}{4}`$ here. They belong to different wholes: one is a part of 60, the other one is a part of 40. Shares can only be added if they're shares **of the same thing**.

You can do it without euros, too: $`\frac{3}{4}`$ of $`\frac{2}{3}`$ is $`\frac{3}{4} \times \frac{2}{3} = \frac{1}{2}`$. Half of the money is left, no matter how much it was.

## Draw a bar

*After $`\frac{2}{5}`$ of the way, there are 18 km left. How long is the way?*

Draw a bar with 5 parts and cross out 2. The 18 km are the other **3** parts, so one part is 6 km, and the way is $`5 \times 6 = 30`$ km.

The 18 isn't $`\frac{2}{5}`$ of anything. With a bar, you see that at once.

## Does it make sense?

If you take a share of something, the result has to be less than the whole. If you fill small glasses, there must be more glasses than liters. A look at the size finds most mistakes, and it takes a second.

> [!TIP]
> `wholefrom(3/5, 18)` ([try it](/math#wholefrom%283%2F5%2C%2018%29)) finds the length of the way, and `60*(1 - 1/3)*(1 - 1/4)` ([try it](/math#60%2A%281%20-%201%2F3%29%2A%281%20-%201%2F4%29)) writes the whole story of Ben in one line.

## Practice

1. You drink $`\frac{3}{4}`$ liter in the morning and $`1\frac{1}{2}`$ liters in the afternoon. How many liters is that?
2. A recipe for 4 people needs $`\frac{2}{3}`$ of a cup of rice. How much do you need for 6 people?
3. How many glasses of $`\frac{1}{5}`$ liter can you fill from a bottle with $`1\frac{1}{2}`$ liters? Count only full ones.
4. A shirt costs 36 euros. In the sale, it's a quarter less. What does it cost now?
5. You have 80 euros. You spend $`\frac{2}{5}`$ on shoes and a third of the rest on a game. How many euros are left?
6. After $`\frac{3}{8}`$ of a book, you still have 200 pages to read. How many pages does it have?
7. In a class, $`\frac{1}{3}`$ come by bus, $`\frac{2}{5}`$ by bike, and the others walk. Which part of the class walks?
8. One tap fills $`\frac{1}{3}`$ of a tub in an hour, another one $`\frac{1}{6}`$. Both are open. After how many hours is the tub full?
9. Half of my cookies and half a cookie more go to Ana. Now I have 3 left. How many did I have?

:::solution Answers
1. $`2\frac{1}{4}`$: $`\frac{3}{4} + \frac{6}{4} = \frac{9}{4}`$
2. $`1`$ cup. For 2 people, it's $`\frac{1}{3}`$, and 6 people need 3 times as much.
3. $`7`$: $`\frac{3}{2} \times 5 = 7\frac{1}{2}`$, and the half glass doesn't count.
4. $`27`$ euros: a quarter is 9, and $`36 - 9 = 27`$.
5. $`32`$. 32 for the shoes, 48 are left. The game is 16, and 32 are left.
6. $`320`$. The 200 pages are 5 eighths, so one eighth is 40.
7. $`\frac{4}{15}`$: $`1 - \frac{5}{15} - \frac{6}{15}`$
8. $`2`$. Together, they fill $`\frac{1}{3} + \frac{1}{6} = \frac{1}{2}`$ in an hour.
9. $`7`$. Without the half cookie, I'd have $`3\frac{1}{2}`$, and that's one half of all. Ana got $`3\frac{1}{2} + \frac{1}{2} = 4`$, and nobody had to cut a cookie.
:::

## Self-check

> [!CHECK]
> - What's the difference between "1/4 kg" and "1/4 of the bag"?
> - When may you add two shares?
> - What do you do if you don't know which operation it is?

## Checkpoint

That's the second unit. You can calculate with fractions, and you know why each rule is what it is. But prices, scales and screens show something else: 2.75 instead of $`2\frac{3}{4}`$. In the next unit, you see that it's the same thing in other clothes.

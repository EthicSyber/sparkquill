---
title: "JV15: Many visitors at once"
group: "Part 3: Facing the internet"
summary: Virtual threads, waiting without standing still, and a ticket shop that sells a hundred seats almost ten thousand times.
decks: [java]
---
## What you'll build

`seats`, a ticket desk that thousands of people can storm at the same moment:

```text
$ java -jar target/seats-1.0.0.jar
Sold: 100, refused: 9900
```

100 seats, 10,000 tries, and exactly 100 sold.

## What you'll learn

- What a thread is, and why virtual ones are cheap
- Hand out work and collect the answers
- Why `x = x + 1` can go wrong
- Locks, atomic numbers and safe maps
- **Secure habit 16:** check and change in one step

## Threads

So far, your programs did one thing after another. A **thread** is a worker that goes through code by itself, and a program can have many. That's useful above all for **waiting**: while one thread waits for a slow server, others go on.

Java's **virtual threads** cost almost nothing, so you can have one for each task:

```java
void main() {
    long began = System.nanoTime();
    try (ExecutorService workers = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 10_000; i++) {
            workers.submit(() -> {
                Thread.sleep(Duration.ofSeconds(1));   // like waiting for a slow server
                return null;
            });
        }
    }
    IO.println("10000 waits of a second: " + Duration.ofNanos(System.nanoTime() - began).toMillis() + " ms");
}
```

```text
$ java Many.java
10000 waits of a second: 1073 ms
```

10,000 tasks that each wait for a second, and all are done after little more than one. An **executor** starts them, and at the end of the `try` it waits until the last one is finished.

`submit` hands you a `Future`, a promise of a result. `get` waits for it:

```java
void main() throws Exception {
    try (ExecutorService workers = Executors.newVirtualThreadPerTaskExecutor()) {
        Future<Integer> a = workers.submit(() -> "ember".length());
        Future<Integer> b = workers.submit(() -> "spark".length());
        IO.println(a.get() + b.get());
    }
}
```

```text
10
```

If the task threw an exception, `get` throws an `ExecutionException` with the original as its cause. If you never call `get`, you never hear of it. That's one more way to swallow an exception (habit 9).

## Break it: a hundred seats, sold ten thousand times

```java
int left = 100;
int sold = 0;

void buy() {
    if (left > 0) {
        int now = left;
        Thread.yield();        // somebody else gets a turn, as on any busy server
        left = now - 1;
        sold = sold + 1;
    }
}

void main() {
    try (ExecutorService visitors = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 10_000; i++) {
            visitors.submit(this::buy);
        }
    }
    IO.println("Seats: 100, sold: " + sold + ", left: " + left);
}
```

```text
$ java Naive.java
Seats: 100, sold: 9999, left: 88
```

`buy` checks whether there's a seat left, and then takes one away. For a single visitor it's perfect. With many, this happens:

| Ada's thread | Bob's thread | `left` |
|---|---|---|
| is `left` > 0? yes, 1 | | 1 |
| | is `left` > 0? yes, 1 | 1 |
| takes it | | 0 |
| | takes it, too | 0 |

Between looking and taking, the world changed. It's called a **race condition**. The `yield` in the program makes it happen often, so that you can see it. Without it, it happens now and then, on the busiest day of the year, and never on your own computer.

Attackers know this well. They send the same request fifty times in the same instant: use a gift card, take out money, redeem a coupon. If the check and the change are two steps, several of them get through.

## Secure habit 16: check and change in one step

> [!TIP]
> Whenever the pattern is "if it's allowed, then do it", make sure that nobody can get in between. Use a lock, an atomic operation, or a single command to the database.

You've done it twice already: `links.remove(token)` in JV12, and `UPDATE ... WHERE cents >= ?` in JV13.

**An atomic number** does one step that can't be split:

```java
void main() {
    AtomicInteger count = new AtomicInteger();
    try (ExecutorService workers = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 10_000; i++) {
            workers.submit(count::incrementAndGet);
        }
    }
    IO.println(count.get());
}
```

```text
10000
```

With `int count` and `count++` you'd often get less: `count++` reads, adds and writes, and these are three steps.

**A `ConcurrentHashMap`** can be used by many threads. An ordinary `HashMap` can't: it may lose entries, or break. But a safe map doesn't make **your two steps** safe:

```java
if (!map.containsKey(k)) { map.put(k, v); }   // still a race
map.putIfAbsent(k, v);                        // one step
map.merge(k, 1, Integer::sum);                // one step
```

**A lock** is for everything larger. Only one thread at a time can hold it.

## Build seats

```java
package seats;

import java.util.HashMap;
import java.util.Map;
import java.util.OptionalInt;
import java.util.concurrent.locks.ReentrantLock;

/** Sells numbered seats. Any number of threads may use it at the same time. */
public class SeatDesk {
    private final int seats;
    private final int maxPerBuyer;
    private final ReentrantLock lock = new ReentrantLock();
    private final Map<Integer, String> buyers = new HashMap<>();
    private final Map<String, Integer> perBuyer = new HashMap<>();

    public SeatDesk(int seats, int maxPerBuyer) {
        if (seats < 1 || maxPerBuyer < 1) {
            throw new IllegalArgumentException("needs at least one seat, and one per buyer");
        }
        this.seats = seats;
        this.maxPerBuyer = maxPerBuyer;
    }

    /** Sells the next free seat. Empty when all are sold, or this buyer has enough. */
    public OptionalInt buy(String buyer) {
        lock.lock();
        try {
            int have = perBuyer.getOrDefault(buyer, 0);
            if (buyers.size() == seats || have == maxPerBuyer) {
                return OptionalInt.empty();
            }
            int seat = buyers.size() + 1;
            buyers.put(seat, buyer);
            perBuyer.put(buyer, have + 1);
            return OptionalInt.of(seat);
        } finally {
            lock.unlock();
        }
    }

    public Map<Integer, String> soldSeats() {
        lock.lock();
        try {
            return Map.copyOf(buyers);
        } finally {
            lock.unlock();
        }
    }
}
```

- **`lock.lock()`** waits until nobody else has the lock. Between it and `unlock()`, this thread is alone with the two maps. So the checks and the changes belong together.
- **`finally`** gives the lock back, whatever happens. A lock that is never given back stops everybody.
- **Both limits** are checked under the same lock: no more than there are, and no more than 4 for each buyer.
- **`soldSeats` takes the lock too.** Reading while somebody writes is a race as well. It hands out a copy.
- **Do little while you hold it.** Never wait for a network, a file or a person with a lock in your hand, because everyone else waits with you.

```java
package seats;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    public static void main(String[] args) {
        SeatDesk desk = new SeatDesk(100, 4);
        AtomicInteger refused = new AtomicInteger();
        try (ExecutorService visitors = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 10_000; i++) {
                String buyer = "visitor" + i % 500;
                visitors.submit(() -> {
                    if (desk.buy(buyer).isEmpty()) {
                        refused.incrementAndGet();
                    }
                });
            }
        }
        System.out.println("Sold: " + desk.soldSeats().size() + ", refused: " + refused.get());
    }
}
```

> [!NOTE]
> If you ever need two locks at once, always take them in the same order everywhere. If Ada holds A and wants B, while Bob holds B and wants A, both wait forever. This is a **deadlock**. The simplest cure is to need only one.

A lock works inside one program. If your shop runs on three servers, each has a lock of its own, and the check has to live in the database they share.

## Test a race

A race doesn't show up in a normal test. You need many threads that start at the same instant, and many repeats:

```java
package seats;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.OptionalInt;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import org.junit.jupiter.api.RepeatedTest;
import org.junit.jupiter.api.Test;

class SeatDeskTest {
    /** Lets many buyers start at the same instant, and collects the seats they got. */
    private static List<Integer> rush(SeatDesk desk, int tries, int people) throws Exception {
        CountDownLatch start = new CountDownLatch(1);
        List<Future<OptionalInt>> answers = new ArrayList<>();
        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < tries; i++) {
                String buyer = "b" + i % people;
                answers.add(pool.submit(() -> {
                    start.await();
                    return desk.buy(buyer);
                }));
            }
            start.countDown();
        }
        List<Integer> seats = new ArrayList<>();
        for (Future<OptionalInt> answer : answers) {
            answer.get().ifPresent(seats::add);
        }
        return seats;
    }

    @RepeatedTest(50)
    void neverSellsASeatTwice() throws Exception {
        List<Integer> seats = rush(new SeatDesk(100, 4), 2_000, 500);
        assertEquals(100, seats.size());
        assertEquals(100, new HashSet<>(seats).size());
    }

    @RepeatedTest(50)
    void nobodyGetsMoreThanTheLimit() throws Exception {
        assertEquals(4, rush(new SeatDesk(100, 4), 500, 1).size());
    }

    @Test
    void saysNoWhenAllAreSold() {
        SeatDesk desk = new SeatDesk(1, 1);
        assertEquals(OptionalInt.of(1), desk.buy("ada"));
        assertTrue(desk.buy("bob").isEmpty());
    }
}
```

`CountDownLatch` is the starting gun: all buyers wait at `start.await()` until `countDown()`. `@RepeatedTest(50)` does it fifty times. A green run doesn't **prove** that there's no race, but these tests turn red at once when you take the lock out. Try it.

```text
$ mvn test
[INFO] Tests run: 101, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** Threads are cheap, but the server you call isn't. Let 1,000 tasks run with at most 10 at the same time.

:::hint
A `Semaphore` has a number of permits. `acquire` takes one or waits, `release` gives it back.
:::

:::solution
```java
void main() {
    Semaphore permits = new Semaphore(10);
    AtomicInteger now = new AtomicInteger();
    AtomicInteger most = new AtomicInteger();
    try (ExecutorService workers = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 1_000; i++) {
            workers.submit(() -> {
                permits.acquire();
                try {
                    most.accumulateAndGet(now.incrementAndGet(), Math::max);
                    Thread.sleep(1);
                } finally {
                    now.decrementAndGet();
                    permits.release();
                }
                return null;
            });
        }
    }
    IO.println("At most " + most.get() + " at a time");
}
```

```text
At most 10 at a time
```

This is habit 8 again, for work instead of memory.
:::

**2.** Give a slow task two seconds, and then go on without it.

:::solution
```java
void main() throws Exception {
    ExecutorService workers = Executors.newVirtualThreadPerTaskExecutor();
    Future<String> slow = workers.submit(() -> {
        Thread.sleep(Duration.ofMinutes(5));
        return "finally";
    });
    try {
        IO.println(slow.get(2, TimeUnit.SECONDS));
    } catch (TimeoutException e) {
        slow.cancel(true);
        IO.println("took too long");
    }
    workers.shutdownNow();
}
```

```text
took too long
```

`cancel(true)` interrupts the task, so that it doesn't go on in the background. Put the whole download from JV14 into such a task, and it has a limit on its total time.
:::

**3.** Let the guest book from JV14 serve many visitors at once with `server.setExecutor(Executors.newVirtualThreadPerTaskExecutor())`, before `start`. What else has to change?

:::answer
`entries` is now used by many threads at once, and an `ArrayDeque` isn't made for that. Use a lock in `add` around the check of the size, `removeLast` and `addFirst`, and take the same lock in `page` to make a copy. Build the page from the copy, after giving the lock back. Read the body **before** taking the lock: a visitor who sends one byte a minute would otherwise hold up everyone.
:::

## Quick reference

| Task | How |
|---|---|
| A thread for each task | `Executors.newVirtualThreadPerTaskExecutor()` in a `try` |
| Get the result | `future.get()`, or `get(2, TimeUnit.SECONDS)` |
| A shared number | `AtomicInteger`, `AtomicLong` |
| A shared map | `ConcurrentHashMap` with `merge`, `putIfAbsent` |
| Several steps together | `lock.lock(); try { ... } finally { lock.unlock(); }` |
| At most n at a time | `Semaphore` |

## Self-check

**Q1.** `if (map.containsKey(k)) { ... map.remove(k) }` with a `ConcurrentHashMap`: is it safe?

:::answer
No. Each call is safe by itself, but between the two another thread can remove the key. Use what `remove` returns: only one thread gets the value.
:::

**Q2.** Why does `unlock` stand in `finally`?

:::answer
So that the lock is given back when an exception is thrown. Otherwise every other thread waits forever.
:::

**Q3.** All your tests are green, a hundred times in a row. Is the program free of races?

:::answer
You can't be sure. Tests can show that a race exists, but not that there is none. So keep the shared data in one small class, with one lock, and check that by reading.
:::

## Checkpoint

Your programs keep their rules in a crowd. Next: [data from strangers](/tracks/java-foundations/jv16-data-from-strangers), where a visitor makes themselves the administrator.

---
title: "F4.3: A thousand worlds"
group: "Level 4: Expert (forgequorum)"
summary: A simulator with its own time, a bad network and machines that lie, in which one number decides everything. It finds the mistakes that nobody would have thought of.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

A world in a class. It has four or seven machines, a network that loses, delays and doubles messages, machines that freeze, and liars. Forty seconds pass in it within a few milliseconds. Then comes the next world:

```text
$ java -cp target/classes:target/test-classes forgequorum.Hunt 5000
nothing found in 5000 worlds
```

Before this line said "nothing", it said a lot of other things. This lesson is about them.

## What you'll learn

- Simulating a whole system in one thread
- Failures that can be repeated as often as you like
- What to check when nobody knows the right answer
- How machines catch up on what they've missed

## Break it: the room was too friendly

Our `Node` from the last lesson passed all its tests. In them, every message arrives, at once and in order. I put the same `Node` into the simulator you'll build in a moment. World 0 went well. World 1 didn't:

```text
found in world 1: a transfer never arrived (Silent at 6; 7 machines, 7% lost, height 5)
```

A few votes got lost, nobody repeated them, and everybody waited for the others, for ever. That one could have been foreseen. The next ones, I didn't see coming.

## Step 1: a world from a number

```java
package forgequorum;

import forgequorum.core.Block;
import forgequorum.core.Group;
import forgequorum.core.Ledger;
import forgequorum.core.Message;
import forgequorum.core.Node;
import forgequorum.core.Node.Send;
import forgequorum.core.Transfer;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Random;
import java.util.Set;
import java.util.TreeMap;

/** A whole group with its network and its bad luck, in one thread and with its own time. The seed decides everything. */
final class Simulation {
    private static final long PATIENCE = 500;
    private static final long CALM = 15_000;
    private static final long END = 40_000;
    static final Ledger START = Ledger.start(Map.of("ada", 100L, "bob", 100L, "cleo", 100L, "mallory", 100L));

    /** An honest machine. While it's frozen, it neither hears nor says anything. */
    private static final class Honest implements Machine {
        private final Node node;
        private long frozenUntil;

        Honest(Node node) {
            this.node = node;
        }

        @Override
        public List<Send> receive(long now, int from, Message message) {
            return now < frozenUntil ? List.of() : node.receive(now, message);
        }

        @Override
        public List<Send> tick(long now) {
            return now < frozenUntil ? List.of() : node.tick(now);
        }
    }

    private record Event(long time, long number, int from, int to, Message message) {}

    private final Random random;
    private final Group group;
    private final List<Machine> machines = new ArrayList<>();
    private final List<Honest> honest = new ArrayList<>();
    private final PriorityQueue<Event> events = new PriorityQueue<>((a, b) -> a.time() != b.time() ? Long.compare(a.time(), b.time()) : Long.compare(a.number(), b.number()));
    private final Map<Integer, Block> agreed = new TreeMap<>();
    private final Set<Transfer> fromHonestPeople = new HashSet<>();
    private final StringBuilder story = new StringBuilder();
    private final int loss;
    private final int slowness;
    private long now;
    private long numbers;
    private int cutOff = -1;

    Simulation(long seed) {
        random = new Random(seed);
        group = new Group(random.nextInt(5) == 0 ? 7 : 4);
        int liars = random.nextInt(group.liars() + 1);
        loss = random.nextInt(40);
        slowness = 1 + random.nextInt(1_500);
        Set<Integer> bad = new HashSet<>();
        while (bad.size() < liars) {
            bad.add(random.nextInt(group.size()));
        }
        for (int i = 0; i < group.size(); i++) {
            int me = i;
            ToyKeys keys = new ToyKeys(Group.name(me));
            if (!bad.contains(i)) {
                Honest machine = new Honest(new Node(me, group, START, keys, PATIENCE));
                honest.add(machine);
                machines.add(machine);
                continue;
            }
            Machine liar = switch (random.nextInt(4)) {
                case 0 -> new Liars.Silent();
                case 1 -> new Liars.Babbler(me, group, keys, random);
                default -> new Liars.TwoFaces(() -> new Node(me, group, START, keys, PATIENCE), group.size(), random);
            };
            machines.add(liar);
            story.append(liar.getClass().getSimpleName()).append(" at ").append(i).append("; ");
        }
        story.append(group.size()).append(" machines, ").append(loss).append("% lost");
    }

    String story() {
        return story.toString();
    }

    int blocks() {
        return agreed.size();
    }

    /** Runs everything, and throws an AssertionError if a promise is broken. */
    void run() {
        List<Transfer> later = transfers();
        List<Transfer> started = new ArrayList<>();
        for (long time = 0; time < END; time += 50) {
            advanceTo(time);
            if (time < CALM && random.nextInt(20) == 0) {
                badLuck();
            }
            if (!later.isEmpty() && random.nextInt(10) == 0) {
                started.add(later.removeFirst());
                submit(started.getLast());
            }
            if (time % 2_000 == 0) {
                started.forEach(this::submit);      // whoever gets no answer asks again
            }
            for (int i = 0; i < group.size(); i++) {
                send(i, machines.get(i).tick(now));
            }
            check();
        }
        everythingHasArrived();
    }

    private void submit(Transfer transfer) {
        for (int to = 0; to < group.size(); to++) {
            events.add(new Event(now + random.nextInt(100), numbers++, -1, to, new Message.Submit(transfer)));
        }
    }

    private List<Transfer> transfers() {
        List<Transfer> all = new ArrayList<>();
        for (int number = 1; number <= 5; number++) {
            for (String from : List.of("ada", "bob", "cleo")) {
                Transfer transfer = Transfer.signed(from, "mallory", 1 + random.nextInt(10), number, new ToyKeys(from));
                all.add(transfer);
                fromHonestPeople.add(transfer);
            }
            // Mallory spends the same coins twice.
            all.add(Transfer.signed("mallory", "ada", 20, number, new ToyKeys("mallory")));
            all.add(Transfer.signed("mallory", "bob", 20, number, new ToyKeys("mallory")));
        }
        return all;
    }

    private void badLuck() {
        if (random.nextBoolean()) {
            honest.get(random.nextInt(honest.size())).frozenUntil = now + random.nextInt(5_000);
        } else {
            cutOff = random.nextInt(group.size() + 1) - 1;
        }
    }

    private void advanceTo(long time) {
        while (!events.isEmpty() && events.peek().time() <= time) {
            Event event = events.remove();
            now = event.time();
            send(event.to(), machines.get(event.to()).receive(now, event.from(), event.message()));
        }
        now = time;
    }

    private void send(int from, List<Send> sends) {
        for (Send send : sends) {
            for (int to = 0; to < group.size(); to++) {
                if (to != from && (send.to() < 0 || send.to() == to)) {
                    deliver(from, to, send.message());
                }
            }
        }
    }

    /** Before it gets calm, messages may be lost, late, twice, or in another order. */
    private void deliver(int from, int to, Message message) {
        boolean isCalm = now >= CALM;
        if (!isCalm && (from == cutOff || to == cutOff || random.nextInt(100) < loss)) {
            return;
        }
        int copies = !isCalm && random.nextInt(10) == 0 ? 2 : 1;
        for (int i = 0; i < copies; i++) {
            events.add(new Event(now + 1 + random.nextInt(isCalm ? 30 : slowness), numbers++, from, to, message));
        }
    }

    /** Nobody honest may ever have another block at the same height, and no coin may appear or disappear. */
    private void check() {
        for (Honest machine : honest) {
            for (Block block : machine.node.finished()) {
                Block before = agreed.putIfAbsent(block.height(), block);
                if (before != null && !before.equals(block)) {
                    throw new AssertionError("two blocks at height " + block.height() + " (" + story + ")");
                }
            }
            if (machine.node.ledger().total() != START.total()) {
                throw new AssertionError("the coins don't add up (" + story + ")");
            }
        }
    }

    private void everythingHasArrived() {
        for (Honest machine : honest) {
            Set<Transfer> done = new HashSet<>();
            machine.node.finished().forEach(block -> done.addAll(block.transfers()));
            if (!done.containsAll(fromHonestPeople)) {
                throw new AssertionError("a transfer never arrived (" + story + ", height " + machine.node.height() + ")");
            }
        }
    }
}
```

All in one class, and in one thread:

- **Time is a number.** `events` is sorted by time. The loop takes the next event, sets the clock to its time and hands the message over. Nobody sleeps, so forty seconds take only as long as the computing does.
- **Everything random comes from one `Random` with a seed.** How many machines, who lies, which message gets lost, who freezes and when: all of it follows from one number. World 129 is the same world every time, also tomorrow, and also with ten extra `println` in the code.
- **Two events at the same time** are ordered by a running number. Without it, the order would depend on the insides of the queue, and the same world wouldn't stay the same.

Would you find these mistakes by starting four servers and pulling cables? Some. And then you'd have a log of something that happened once and never again.

## Step 2: what must always be true

No one can say what should happen in world 4711. But we know what must **never** happen, and what must happen **in the end**:

```java
/** Nobody honest may ever have another block at the same height, and no coin may appear or disappear. */
private void check() {
    for (Honest machine : honest) {
        for (Block block : machine.node.finished()) {
            Block before = agreed.putIfAbsent(block.height(), block);
            if (before != null && !before.equals(block)) {
                throw new AssertionError("two blocks at height " + block.height() + " (" + story + ")");
            }
        }
        if (machine.node.ledger().total() != START.total()) {
            throw new AssertionError("the coins don't add up (" + story + ")");
        }
    }
}
```

```java
private void everythingHasArrived() {
    for (Honest machine : honest) {
        Set<Transfer> done = new HashSet<>();
        machine.node.finished().forEach(block -> done.addAll(block.transfers()));
        if (!done.containsAll(fromHonestPeople)) {
            throw new AssertionError("a transfer never arrived (" + story + ", height " + machine.node.height() + ")");
        }
    }
}
```

The first is called *safety*: no two honest machines ever have different blocks, and no coin comes from nowhere. It's checked every 50 milliseconds, whatever has gone wrong.

The second is *liveness*: it goes on. This can't be demanded at every moment. If all cables are cut, nothing arrives, and that's nobody's fault. So after 15 seconds, the network calms down, and after 40, all transfers of honest people must be in all honest books. It was the second check that found most of my mistakes.

## Step 3: the liars

```java
package forgequorum;

import forgequorum.core.Ballot;
import forgequorum.core.Block;
import forgequorum.core.Group;
import forgequorum.core.Keys;
import forgequorum.core.Message;
import forgequorum.core.Node;
import forgequorum.core.Node.Send;
import forgequorum.core.Proof;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.Random;
import java.util.function.Supplier;

/** Machines that don't keep to the rules. Each has its own key, and nobody else's. */
final class Liars {
    private Liars() {}

    /** Says nothing at all. */
    record Silent() implements Machine {
        @Override
        public List<Send> receive(long now, int from, Message message) {
            return List.of();
        }

        @Override
        public List<Send> tick(long now) {
            return List.of();
        }
    }

    /** Runs the honest program twice with the same key, and shows one half of the group the first and the other half the second. */
    static final class TwoFaces implements Machine {
        private final Node first;
        private final Node second;
        private final int size;
        private final int half;

        TwoFaces(Supplier<Node> maker, int size, Random random) {
            first = maker.get();
            second = maker.get();
            this.size = size;
            half = 1 + random.nextInt((1 << size) - 2);
        }

        private boolean seesFirst(int node) {
            return (half >> node & 1) == 1;
        }

        private List<Send> split(List<Send> one, List<Send> other) {
            List<Send> all = new ArrayList<>();
            for (int to = 0; to < size; to++) {
                for (Send send : seesFirst(to) ? one : other) {
                    if (send.to() < 0 || send.to() == to) {
                        all.add(new Send(to, send.message()));
                    }
                }
            }
            return all;
        }

        /** Each face hears what its own half says. A transfer reaches only one of them, so that they suggest different blocks. */
        @Override
        public List<Send> receive(long now, int from, Message message) {
            boolean isForFirst = message instanceof Message.Submit(var transfer) ? transfer.to().hashCode() % 2 == 0 : seesFirst(from);
            return isForFirst ? split(first.receive(now, message), List.of()) : split(List.of(), second.receive(now, message));
        }

        @Override
        public List<Send> tick(long now) {
            return split(first.tick(now), second.tick(now));
        }
    }

    /** Votes for everything, repeats old messages, and makes up proofs and ballots in other people's names. */
    static final class Babbler implements Machine {
        private final int me;
        private final Group group;
        private final Keys keys;
        private final Random random;
        private final List<Message> heard = new ArrayList<>();
        private String hash = Block.FIRST.hash();
        private int height = 1;

        Babbler(int me, Group group, Keys keys, Random random) {
            this.me = me;
            this.group = group;
            this.keys = keys;
            this.random = random;
        }

        private Message.Cast ballot(Ballot.Kind kind, int about, String what, int name) {
            return new Message.Cast(new Ballot(kind, about, what, name, keys.sign(kind + " " + about + " " + what)));
        }

        @Override
        public List<Send> receive(long now, int from, Message message) {
            heard.add(message);
            if (message instanceof Message.Propose(Block block, _, _)) {
                hash = block.hash();
                height = block.height();
            }
            return random.nextInt(4) == 0 ? List.of(new Send(random.nextInt(group.size()), lie())) : List.of();
        }

        private Message lie() {
            int about = Math.max(1, height + random.nextInt(4) - 1);
            return switch (random.nextInt(7)) {
                case 0 -> ballot(Ballot.Kind.VOTE, about, Ballot.SKIP, me);
                case 1 -> ballot(Ballot.Kind.VOTE, height, hash, me);
                case 2 -> ballot(Ballot.Kind.FINISH, height, hash, me);
                case 3 -> ballot(Ballot.Kind.FINISH, height, hash, random.nextInt(group.size()));
                case 4 -> {
                    Ballot mine = ballot(Ballot.Kind.FINISH, height, hash, me).ballot();
                    yield new Message.Show(new Proof(Ballot.Kind.FINISH, height, hash, List.of(mine, mine, mine)), Optional.empty());
                }
                case 5 -> {
                    Block block = Block.of(about, hash, List.of());
                    yield new Message.Propose(block, keys.sign("propose " + block.hash()), List.of());
                }
                default -> heard.get(random.nextInt(heard.size()));
            };
        }

        @Override
        public List<Send> tick(long now) {
            return heard.isEmpty() ? List.of() : List.of(new Send(random.nextInt(group.size()), lie()));
        }
    }
}
```

- **`Silent`** says nothing. That's the harmless one.
- **`TwoFaces`** is my favorite. It runs the **honest** program, but twice, with the same key. One half of the group talks to the first, the other half to the second. Each half sees a perfect citizen.
- **`Babbler`** votes for everything, repeats old messages, and makes up proofs.

A liar has its own key and no other. That's the only thing it can't do: sign for somebody else.

And the signatures? Real ones would take most of the time here. `ToyKeys` has the same interface and is a thousand times faster. It's worthless against anybody who looks into it, but our liars don't.

## Step 4: saying it again, and asking

Now `Node` learns to live in this world. From time to time, it repeats what it has said, and tells everybody how far it is:

```java
/** Messages get lost. So from time to time, we repeat what we've said about this height, and ask what we've missed. */
private void remind() {
    tellAll(new Message.Status(me, height, finished.getLast().height(), wanted()));
    Message.Propose propose = proposals.get(height);
    if (propose != null) {
        tellAll(propose);
    }
    ballots.tailMap(finished.getLast().height(), false).values().stream().flatMap(here -> here.values().stream())
            .filter(ballot -> ballot.node() == me).sorted(Comparator.comparingInt(Ballot::height))
            .forEach(ballot -> tellAll(new Message.Cast(ballot)));
}
```

```java
/** What the other one asked for, with some of the blocks before it, and what was decided since. */
private void help(Message.Status status) {
    int to = status.node();
    if (to < 0 || to >= group.size() || to == me) {
        return;
    }
    Block block = blocks.get(status.wanted());
    List<Block> path = new ArrayList<>();
    while (path.size() < MAX_SHOWN && block != null && block.height() > status.finished()) {
        path.add(block);
        block = blocks.get(block.parent());
    }
    if (!path.isEmpty()) {
        out.add(new Send(to, new Message.Blocks(path)));
    }
    for (int each = Math.max(1, status.height()); each < height && each < status.height() + MAX_SHOWN; each++) {
        if (won.containsKey(each)) {
            show(to, won.get(each));
        }
        if (skipped.containsKey(each)) {
            show(to, skipped.get(each));
        }
    }
    lastFinish.filter(proof -> proof.height() > status.finished()).ifPresent(proof -> show(to, proof));
}
```

Repeating is harmless, because a message says something and doesn't do anything. "I vote for this block" means the same the third time. That's the cheapest way to deal with lost messages. Nobody has to keep a list of who has received what.

## Step 5: what the simulator found

I built it like that and thought I was done. Then I started the thousand worlds. Here's what came out, one after the other. The numbers are from the finished simulator, with only this one mistake put back in:

| What was wrong | Seen as | First world |
|---|---|---|
| A leader built on a block that had won. It had never seen the block **before** that one, and crashed | `No value present` | 12 |
| A machine knew that a block had won, but nobody could give it the block. The others only sent blocks together with their proof, and had jumped ahead without keeping that proof | a transfer never arrived | 12 |
| A leader built on a block that had won. The others had skipped that height, had never seen the proof, and refused to vote. Every time, for ever | a transfer never arrived | **2555** |

Look at the last one. The leader was right: the block had won. The others were right too: they hadn't seen a proof. Everybody was honest, everybody kept to the rules, and still the group stood still, 50 heights long. It happens in one of a few thousand worlds. In a real network, it would have been the outage on a Sunday that nobody can explain.

The three solutions:

**The leader waits** if it doesn't know everything. Skipping is always allowed, crashing isn't. The new part of `suggest`:

```java
Block parent = parent();
Optional<Ledger> known = ledgerAfter(parent);
if (known.isEmpty()) {
    return;         // a block has won, but we've never seen one of those before it
}
Ledger after = known.get();
```

**Whoever misses a block asks for its hash.** And whoever answers needs no proof and no signature, because the hash is all it takes:

```java
/** Only what we've asked for. Then we know at once what to ask for next: the one before it. */
private void found(Block block) {
    if (block.hash().equals(wanted())) {
        blocks.put(block.hash(), block);
    }
}
```

That's worth a second look. A block from a complete stranger, even from a liar, is fine as long as it has the hash you're looking for. And blocks that nobody asked for are thrown away. Otherwise anybody could fill our memory.

**Whoever suggests a block gives the reasons**, that is, the proofs that it builds on:

```java
private List<Proof> reasons(Block parent) {
    List<Proof> reasons = new ArrayList<>(skipped.subMap(Math.max(parent.height() + 1, height - MAX_REASONS), height).values());
    Optional.ofNullable(won.get(parent.height())).ifPresent(reasons::add);
    return reasons;
}
```

The one who wants something shows why it's allowed. This sentence will help you in other programs, too.

## Step 6: quiet when there's nothing to do

One more thing that no test had complained about. After two transfers, my group had a height of 54. It was making empty blocks, one after the other. Each one had to be finished, for which I made another one, which had to be finished. The books were right, and the disk would have been full one day.

```java
/** Something to add, something that isn't finished yet, or somebody else who has begun. Without work, nobody gets impatient. */
private boolean hasWork() {
    return waiting.values().stream().anyMatch(transfer -> ledger.with(transfer).isPresent())
            || !won.isEmpty() && won.lastKey() > finished.getLast().height() || ballots.containsKey(height);
}
```

Now nobody gets impatient without work, and a leader waits a moment before it makes an empty block. The test in the room, `aTransferArrivesEverywhereAndThenItIsQuiet`, makes sure that it stays like this. A simulator only finds what you check. **"Does nothing when there's nothing to do" is a promise too.**

```text
$ mvn test
[INFO] Running forgequorum.NodeTest
[INFO] Tests run: 6, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.148 s -- in forgequorum.NodeTest
[INFO] Running forgequorum.SimulationTest
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 4.244 s -- in forgequorum.SimulationTest
[INFO] Tests run: 19, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** Take `remind()` out of `goOn`, and run `Hunt`. Then put a `println` into `Node`, and let only the world that failed run again.

:::hint
`new Simulation(1).run()` is one world. A line with `now`, `me` and `height` in `enter` shows you at once who got stuck where.
:::

**2.** Why does the network have to calm down at some point? Wouldn't it be better if everything arrived without that?

:::answer
It can't be promised. If every message may take as long as it likes, nobody can tell a slow machine from a dead one. It's proven that then no protocol without dice can guarantee to come to a decision. Ours is always **right**, however bad the network is. It only **goes on** when the network works for a while.
:::

**3.** Write a liar of your own: one that's honest for 10 seconds and silent after that. Does the group survive?

:::solution
```java
record Quitter(Node node) implements Machine {
    @Override
    public List<Send> receive(long now, int from, Message message) {
        return now < 10_000 ? node.receive(now, message) : List.of();
    }

    @Override
    public List<Send> tick(long now) {
        return now < 10_000 ? node.tick(now) : List.of();
    }
}
```

It does, since there's never more than the allowed number of liars. For the others, it looks like a machine whose plug was pulled.
:::

## The files

:::solution src/main/java/forgequorum/core/Message.java
```java
package forgequorum.core;

import java.util.List;
import java.util.Optional;

/** Everything that machines tell each other. */
public sealed interface Message {
    /** Somebody wants to make a transfer. */
    record Submit(Transfer transfer) implements Message {}

    /** The leader of a height suggests a block. The reasons prove that its parent has won, and that all heights between are skipped. */
    record Propose(Block block, String signature, List<Proof> reasons) implements Message {
        public Propose {
            reasons = List.copyOf(reasons);
        }
    }

    record Cast(Ballot ballot) implements Message {}

    /** "This has been decided, and here's the proof." With the block, if there is one. */
    record Show(Proof proof, Optional<Block> block) implements Message {}

    /** Blocks that somebody asked for, the newest first. They need no signature: whoever knows the hash can check them. */
    record Blocks(List<Block> blocks) implements Message {
        public Blocks {
            blocks = List.copyOf(blocks);
        }
    }

    /** "This is how far I am. What have I missed?" The hash is one of a block that I need and don't know, or empty. */
    record Status(int node, int height, int finished, String wanted) implements Message {}
}
```
:::

:::solution src/main/java/forgequorum/core/Node.java
```java
package forgequorum.core;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;

/**
 * One machine of the group. It has no clock, no network and no disk: it's told what happens, and it answers with what to send.
 * That's why a simulator can run it a million times, and why the same input always gives the same output.
 */
public final class Node {
    /** For whom, or for everybody if it's -1. */
    public record Send(int to, Message message) {}

    private static final int EVERYBODY = -1;
    private static final int MAX_WAITING_EACH = 100;
    private static final int MAX_AHEAD = 50;
    private static final int MAX_SHOWN = 20;
    private static final int MAX_REASONS = 1_000;

    private final int me;
    private final Group group;
    private final Keys keys;
    private final long patience;

    /** What everybody agrees on, for ever. */
    private final List<Block> finished = new ArrayList<>(List.of(Block.FIRST));
    private Ledger ledger;

    /** Blocks that were suggested or won, by their hash. */
    private final Map<String, Block> blocks = new HashMap<>(Map.of(Block.FIRST.hash(), Block.FIRST));
    /** For each height: the proof that a block won, and the proof that it may be skipped. */
    private final TreeMap<Integer, Proof> won = new TreeMap<>();
    private final TreeMap<Integer, Proof> skipped = new TreeMap<>();
    private Optional<Proof> lastFinish = Optional.empty();

    /** The first statement of each machine per height and kind. A second one that's different doesn't count. */
    private final TreeMap<Integer, Map<String, Ballot>> ballots = new TreeMap<>();
    private final TreeMap<Integer, Message.Propose> proposals = new TreeMap<>();
    private final Map<String, Transfer> waiting = new LinkedHashMap<>();

    private int height = 1;
    private long since;
    private long nextReminder;
    private boolean hasProposed;
    private boolean hasVoted;
    private boolean hasSkipped;

    private long now;
    private List<Send> out = new ArrayList<>();

    /** The patience is how long to wait for a block when there's work to do. */
    public Node(int me, Group group, Ledger start, Keys keys, long patience) {
        this.me = me;
        this.group = group;
        this.ledger = start;
        this.keys = keys;
        this.patience = patience;
        this.nextReminder = patience;
    }

    public List<Block> finished() {
        return List.copyOf(finished);
    }

    public Ledger ledger() {
        return ledger;
    }

    public int height() {
        return height;
    }

    /** Time goes by. Has to be called often, whether something happens or not. */
    public List<Send> tick(long time) {
        return act(time, () -> { });
    }

    public List<Send> receive(long time, Message message) {
        return act(time, () -> {
            switch (message) {
                case Message.Submit(Transfer transfer) -> submit(transfer);
                case Message.Propose propose -> propose(propose);
                case Message.Cast(Ballot ballot) -> count(ballot);
                case Message.Show(Proof proof, var block) -> shown(proof, block);
                case Message.Blocks(List<Block> found) -> found.forEach(this::found);
                case Message.Status status -> help(status);
            }
        });
    }

    private List<Send> act(long time, Runnable what) {
        now = time;
        out = new ArrayList<>();
        what.run();
        goOn();
        return out;
    }

    private void tellAll(Message message) {
        out.add(new Send(EVERYBODY, message));
    }

    private void submit(Transfer transfer) {
        String key = transfer.from() + " " + transfer.number();
        int done = ledger.numbers().getOrDefault(transfer.from(), 0);
        boolean isInReach = transfer.number() > done && transfer.number() <= done + MAX_WAITING_EACH;
        if (isInReach && ledger.coins().containsKey(transfer.from()) && !waiting.containsKey(key) && transfer.isGenuine(keys)) {
            waiting.put(key, transfer);
        }
    }

    private boolean isInteresting(int about) {
        return about > finished.getLast().height() && about < height + MAX_AHEAD;
    }

    private void propose(Message.Propose propose) {
        Block block = propose.block();
        propose.reasons().forEach(reason -> shown(reason, Optional.empty()));
        if (isInteresting(block.height()) && !proposals.containsKey(block.height())
                && keys.isFrom(Group.name(group.leader(block.height())), "propose " + block.hash(), propose.signature())) {
            proposals.put(block.height(), propose);
        }
    }

    private static String slot(Ballot ballot) {
        return ballot.kind() + (ballot.hash().equals(Ballot.SKIP) ? " skip " : " block ") + ballot.node();
    }

    private void count(Ballot ballot) {
        if (!isInteresting(ballot.height()) || ballot.node() < 0 || ballot.node() >= group.size() || !ballot.isGenuine(keys)) {
            return;
        }
        // One vote for a block, one for skipping, and one to finish. An honest machine never needs more.
        Map<String, Ballot> here = ballots.computeIfAbsent(ballot.height(), _ -> new HashMap<>());
        here.putIfAbsent(slot(ballot), ballot);
        List<Ballot> same = here.values().stream().filter(each -> each.kind() == ballot.kind() && each.hash().equals(ballot.hash())).toList();
        if (same.size() >= group.majority()) {
            accept(new Proof(ballot.kind(), ballot.height(), ballot.hash(), same));
        }
    }

    private void shown(Proof proof, Optional<Block> block) {
        if (proof.height() > finished.getLast().height() && proof.isValid(group, keys)) {
            block.filter(it -> it.hash().equals(proof.hash())).ifPresent(it -> blocks.put(it.hash(), it));
            accept(proof);
        }
    }

    /** Only what we've asked for. Then we know at once what to ask for next: the one before it. */
    private void found(Block block) {
        if (block.hash().equals(wanted())) {
            blocks.put(block.hash(), block);
        }
    }

    private void accept(Proof proof) {
        if (proof.kind() == Ballot.Kind.FINISH) {
            if (lastFinish.isEmpty() || lastFinish.get().height() < proof.height()) {
                lastFinish = Optional.of(proof);
            }
        } else if (proof.hash().equals(Ballot.SKIP)) {
            skipped.putIfAbsent(proof.height(), proof);
        } else {
            won.putIfAbsent(proof.height(), proof);
        }
    }

    /** Does whatever is possible now, until nothing changes any more. */
    private void goOn() {
        do {
            finish();
            suggest();
            vote();
        } while (nextHeight());
        if (!hasWork()) {
            since = now;
        }
        if (now >= since + patience && !hasSkipped) {
            hasSkipped = true;
            cast(Ballot.Kind.VOTE, Ballot.SKIP);
        }
        if (now >= nextReminder) {
            nextReminder = now + patience;
            remind();
        }
    }

    /** Something to add, something that isn't finished yet, or somebody else who has begun. Without work, nobody gets impatient. */
    private boolean hasWork() {
        return waiting.values().stream().anyMatch(transfer -> ledger.with(transfer).isPresent())
                || !won.isEmpty() && won.lastKey() > finished.getLast().height() || ballots.containsKey(height);
    }

    private void cast(Ballot.Kind kind, String hash) {
        Ballot ballot = Ballot.signed(kind, height, hash, me, keys);
        tellAll(new Message.Cast(ballot));
        count(ballot);
    }

    /** With a decision about this height, we go to the next one. */
    private boolean nextHeight() {
        Proof block = won.get(height);
        Proof decided = block != null && blocks.containsKey(block.hash()) ? block : skipped.get(height);
        if (decided == null) {
            return false;
        }
        show(EVERYBODY, decided);
        if (decided == block && !hasSkipped) {
            cast(Ballot.Kind.FINISH, block.hash());
        }
        enter(height + 1);
        return true;
    }

    private void enter(int next) {
        height = next;
        since = now;
        hasProposed = false;
        hasVoted = false;
        hasSkipped = false;
    }

    private void show(int to, Proof proof) {
        out.add(new Send(to, new Message.Show(proof, Optional.ofNullable(blocks.get(proof.hash())))));
    }

    /** The newest block that has won, below this height. Everything between it and us has been skipped. */
    private Block parent() {
        for (int below = height - 1; below > finished.getLast().height(); below--) {
            Proof proof = won.get(below);
            if (proof != null && blocks.containsKey(proof.hash())) {
                return blocks.get(proof.hash());
            }
        }
        return finished.getLast();
    }

    /** What everybody would have after this block. Empty if it doesn't lead back to what's finished. */
    private Optional<Ledger> ledgerAfter(Block block) {
        if (block.height() <= finished.getLast().height()) {
            return block.equals(finished.getLast()) ? Optional.of(ledger) : Optional.empty();
        }
        return Optional.ofNullable(blocks.get(block.parent())).flatMap(this::ledgerAfter).flatMap(before -> before.withAll(block.transfers()));
    }

    private void suggest() {
        if (hasProposed || group.leader(height) != me || !hasWork()) {
            return;
        }
        Block parent = parent();
        Optional<Ledger> known = ledgerAfter(parent);
        if (known.isEmpty()) {
            return;         // a block has won, but we've never seen one of those before it
        }
        Ledger after = known.get();
        List<Transfer> chosen = new ArrayList<>();
        for (Transfer transfer : waiting.values()) {
            Optional<Ledger> next = after.with(transfer);
            if (next.isPresent() && chosen.size() < Block.MAX_TRANSFERS) {
                chosen.add(transfer);
                after = next.get();
            }
        }
        if (chosen.isEmpty() && now < since + patience / 4) {
            return;         // an empty block only helps to finish the one before it, and mostly that happens by itself
        }
        hasProposed = true;
        Block block = Block.of(height, parent.hash(), chosen);
        Message.Propose propose = new Message.Propose(block, keys.sign("propose " + block.hash()), reasons(parent));
        proposals.putIfAbsent(height, propose);
        tellAll(propose);
    }

    private List<Proof> reasons(Block parent) {
        List<Proof> reasons = new ArrayList<>(skipped.subMap(Math.max(parent.height() + 1, height - MAX_REASONS), height).values());
        Optional.ofNullable(won.get(parent.height())).ifPresent(reasons::add);
        return reasons;
    }

    /** One vote per height, and only for a block that we'd have accepted as our own. */
    private void vote() {
        Message.Propose propose = proposals.get(height);
        if (hasVoted || propose == null || !isGood(propose.block())) {
            return;
        }
        hasVoted = true;
        blocks.put(propose.block().hash(), propose.block());
        cast(Ballot.Kind.VOTE, propose.block().hash());
    }

    private boolean isGood(Block block) {
        Block parent = blocks.get(block.parent());
        if (parent == null || !hasWon(parent) || parent.height() >= block.height()) {
            return false;
        }
        for (int between = parent.height() + 1; between < block.height(); between++) {
            if (!skipped.containsKey(between)) {
                return false;
            }
        }
        return block.transfers().stream().allMatch(transfer -> transfer.isGenuine(keys))
                && ledgerAfter(parent).flatMap(before -> before.withAll(block.transfers())).isPresent();
    }

    private boolean hasWon(Block block) {
        Proof proof = won.get(block.height());
        return block.equals(finished.getLast()) || proof != null && proof.hash().equals(block.hash());
    }

    /** A finished block finishes all the blocks before it. */
    private void finish() {
        if (lastFinish.isEmpty() || lastFinish.get().height() <= finished.getLast().height()) {
            return;
        }
        List<Block> path = new ArrayList<>();
        Block block = blocks.get(lastFinish.get().hash());
        while (block != null && block.height() > finished.getLast().height()) {
            path.addFirst(block);
            block = blocks.get(block.parent());
        }
        if (block == null) {
            return;         // we don't know all of them yet
        }
        if (!block.equals(finished.getLast())) {
            throw new IllegalStateException("two different blocks are finished at height " + finished.getLast().height());
        }
        for (Block next : path) {
            ledger = ledger.withAll(next.transfers()).orElseThrow();
            finished.add(next);
            next.transfers().forEach(transfer -> waiting.remove(transfer.from() + " " + transfer.number()));
        }
        if (height <= finished.getLast().height()) {
            enter(finished.getLast().height() + 1);     // the others were faster
        }
        forget(finished.getLast().height());
    }

    private void forget(int upTo) {
        waiting.values().removeIf(transfer -> ledger.numbers().getOrDefault(transfer.from(), 0) >= transfer.number());
        ballots.headMap(upTo, true).clear();
        proposals.headMap(upTo, true).clear();
    }

    /** Messages get lost. So from time to time, we repeat what we've said about this height, and ask what we've missed. */
    private void remind() {
        tellAll(new Message.Status(me, height, finished.getLast().height(), wanted()));
        Message.Propose propose = proposals.get(height);
        if (propose != null) {
            tellAll(propose);
        }
        ballots.tailMap(finished.getLast().height(), false).values().stream().flatMap(here -> here.values().stream())
                .filter(ballot -> ballot.node() == me).sorted(Comparator.comparingInt(Ballot::height))
                .forEach(ballot -> tellAll(new Message.Cast(ballot)));
    }

    /** A block that we need and don't know: the finished one, or the one that our leader builds on, and then back from parent to parent, until there's one that we don't know. */
    private String wanted() {
        List<String> needed = new ArrayList<>(List.of(parent().hash()));
        Optional.ofNullable(proposals.get(height)).ifPresent(propose -> needed.addFirst(propose.block().parent()));
        lastFinish.ifPresent(proof -> needed.addFirst(proof.hash()));
        for (String hash : needed) {
            while (blocks.containsKey(hash) && blocks.get(hash).height() > finished.getLast().height()) {
                hash = blocks.get(hash).parent();
            }
            if (!blocks.containsKey(hash)) {
                return hash;
            }
        }
        return "";
    }

    /** What the other one asked for, with some of the blocks before it, and what was decided since. */
    private void help(Message.Status status) {
        int to = status.node();
        if (to < 0 || to >= group.size() || to == me) {
            return;
        }
        Block block = blocks.get(status.wanted());
        List<Block> path = new ArrayList<>();
        while (path.size() < MAX_SHOWN && block != null && block.height() > status.finished()) {
            path.add(block);
            block = blocks.get(block.parent());
        }
        if (!path.isEmpty()) {
            out.add(new Send(to, new Message.Blocks(path)));
        }
        for (int each = Math.max(1, status.height()); each < height && each < status.height() + MAX_SHOWN; each++) {
            if (won.containsKey(each)) {
                show(to, won.get(each));
            }
            if (skipped.containsKey(each)) {
                show(to, skipped.get(each));
            }
        }
        lastFinish.filter(proof -> proof.height() > status.finished()).ifPresent(proof -> show(to, proof));
    }
}
```
:::

:::solution src/test/java/forgequorum/Hunt.java
```java
package forgequorum;

import java.util.OptionalLong;
import java.util.stream.LongStream;

/** Looks for the first world in which something goes wrong. For planted mistakes, and for long nights. */
final class Hunt {
    private Hunt() {}

    static void main(String[] args) {
        long worlds = Long.parseLong(args[0]);
        OptionalLong first = LongStream.range(0, worlds).parallel().filter(Hunt::isBroken).findFirst();
        if (first.isEmpty()) {
            IO.println("nothing found in " + worlds + " worlds");
            return;
        }
        try {
            new Simulation(first.getAsLong()).run();
        } catch (RuntimeException | AssertionError e) {
            IO.println("found in world " + first.getAsLong() + ": " + e.getMessage());
        }
    }

    private static boolean isBroken(long seed) {
        try {
            new Simulation(seed).run();
            return false;
        } catch (RuntimeException | AssertionError e) {
            return true;
        }
    }
}
```
:::

:::solution src/test/java/forgequorum/Liars.java
```java
package forgequorum;

import forgequorum.core.Ballot;
import forgequorum.core.Block;
import forgequorum.core.Group;
import forgequorum.core.Keys;
import forgequorum.core.Message;
import forgequorum.core.Node;
import forgequorum.core.Node.Send;
import forgequorum.core.Proof;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.Random;
import java.util.function.Supplier;

/** Machines that don't keep to the rules. Each has its own key, and nobody else's. */
final class Liars {
    private Liars() {}

    /** Says nothing at all. */
    record Silent() implements Machine {
        @Override
        public List<Send> receive(long now, int from, Message message) {
            return List.of();
        }

        @Override
        public List<Send> tick(long now) {
            return List.of();
        }
    }

    /** Runs the honest program twice with the same key, and shows one half of the group the first and the other half the second. */
    static final class TwoFaces implements Machine {
        private final Node first;
        private final Node second;
        private final int size;
        private final int half;

        TwoFaces(Supplier<Node> maker, int size, Random random) {
            first = maker.get();
            second = maker.get();
            this.size = size;
            half = 1 + random.nextInt((1 << size) - 2);
        }

        private boolean seesFirst(int node) {
            return (half >> node & 1) == 1;
        }

        private List<Send> split(List<Send> one, List<Send> other) {
            List<Send> all = new ArrayList<>();
            for (int to = 0; to < size; to++) {
                for (Send send : seesFirst(to) ? one : other) {
                    if (send.to() < 0 || send.to() == to) {
                        all.add(new Send(to, send.message()));
                    }
                }
            }
            return all;
        }

        /** Each face hears what its own half says. A transfer reaches only one of them, so that they suggest different blocks. */
        @Override
        public List<Send> receive(long now, int from, Message message) {
            boolean isForFirst = message instanceof Message.Submit(var transfer) ? transfer.to().hashCode() % 2 == 0 : seesFirst(from);
            return isForFirst ? split(first.receive(now, message), List.of()) : split(List.of(), second.receive(now, message));
        }

        @Override
        public List<Send> tick(long now) {
            return split(first.tick(now), second.tick(now));
        }
    }

    /** Votes for everything, repeats old messages, and makes up proofs and ballots in other people's names. */
    static final class Babbler implements Machine {
        private final int me;
        private final Group group;
        private final Keys keys;
        private final Random random;
        private final List<Message> heard = new ArrayList<>();
        private String hash = Block.FIRST.hash();
        private int height = 1;

        Babbler(int me, Group group, Keys keys, Random random) {
            this.me = me;
            this.group = group;
            this.keys = keys;
            this.random = random;
        }

        private Message.Cast ballot(Ballot.Kind kind, int about, String what, int name) {
            return new Message.Cast(new Ballot(kind, about, what, name, keys.sign(kind + " " + about + " " + what)));
        }

        @Override
        public List<Send> receive(long now, int from, Message message) {
            heard.add(message);
            if (message instanceof Message.Propose(Block block, _, _)) {
                hash = block.hash();
                height = block.height();
            }
            return random.nextInt(4) == 0 ? List.of(new Send(random.nextInt(group.size()), lie())) : List.of();
        }

        private Message lie() {
            int about = Math.max(1, height + random.nextInt(4) - 1);
            return switch (random.nextInt(7)) {
                case 0 -> ballot(Ballot.Kind.VOTE, about, Ballot.SKIP, me);
                case 1 -> ballot(Ballot.Kind.VOTE, height, hash, me);
                case 2 -> ballot(Ballot.Kind.FINISH, height, hash, me);
                case 3 -> ballot(Ballot.Kind.FINISH, height, hash, random.nextInt(group.size()));
                case 4 -> {
                    Ballot mine = ballot(Ballot.Kind.FINISH, height, hash, me).ballot();
                    yield new Message.Show(new Proof(Ballot.Kind.FINISH, height, hash, List.of(mine, mine, mine)), Optional.empty());
                }
                case 5 -> {
                    Block block = Block.of(about, hash, List.of());
                    yield new Message.Propose(block, keys.sign("propose " + block.hash()), List.of());
                }
                default -> heard.get(random.nextInt(heard.size()));
            };
        }

        @Override
        public List<Send> tick(long now) {
            return heard.isEmpty() ? List.of() : List.of(new Send(random.nextInt(group.size()), lie()));
        }
    }
}
```
:::

:::solution src/test/java/forgequorum/Machine.java
```java
package forgequorum;

import forgequorum.core.Message;
import forgequorum.core.Node.Send;
import java.util.List;

/** Something in the simulated network that can be talked to: honest or not. */
interface Machine {
    List<Send> receive(long now, int from, Message message);

    List<Send> tick(long now);
}
```
:::

:::solution src/test/java/forgequorum/NodeTest.java
```java
package forgequorum;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import forgequorum.core.Ballot;
import forgequorum.core.Block;
import forgequorum.core.Group;
import forgequorum.core.Ledger;
import forgequorum.core.Message;
import forgequorum.core.Node;
import forgequorum.core.Node.Send;
import forgequorum.core.Proof;
import forgequorum.core.Transfer;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Queue;
import java.util.Set;
import org.junit.jupiter.api.Test;

/** Four machines in one room: every word is heard at once by everybody who's awake. */
class NodeTest {
    private static final Ledger START = Ledger.start(Map.of("ada", 100L, "bob", 100L, "mallory", 100L));
    private static final long PATIENCE = 500;

    private record Letter(int to, Message message) {}

    private final Group group = new Group(4);
    private final List<Node> nodes = new ArrayList<>();
    private final Queue<Letter> letters = new ArrayDeque<>();
    private Set<Integer> asleep = Set.of();
    private long now;

    NodeTest() {
        for (int i = 0; i < group.size(); i++) {
            nodes.add(new Node(i, group, START, new ToyKeys(Group.name(i)), PATIENCE));
        }
    }

    private void send(int from, List<Send> sends) {
        for (Send send : sends) {
            for (int to = 0; to < group.size(); to++) {
                if (to != from && (send.to() < 0 || send.to() == to)) {
                    letters.add(new Letter(to, send.message()));
                }
            }
        }
    }

    private void tellAll(Message message) {
        send(-1, List.of(new Send(-1, message)));
    }

    private void letTimePass(long millis) {
        for (long end = now + millis; now < end; now += 10) {
            for (int i = 0; i < group.size(); i++) {
                if (!asleep.contains(i)) {
                    send(i, nodes.get(i).tick(now));
                }
            }
            while (!letters.isEmpty()) {
                Letter letter = letters.remove();
                if (!asleep.contains(letter.to())) {
                    send(letter.to(), nodes.get(letter.to()).receive(now, letter.message()));
                }
            }
        }
    }

    private static Transfer pay(String from, String to, long amount, int number) {
        return Transfer.signed(from, to, amount, number, new ToyKeys(from));
    }

    private void everybodyHas(String name, long coins) {
        for (int i = 0; i < group.size(); i++) {
            if (!asleep.contains(i)) {
                assertEquals(coins, nodes.get(i).ledger().coins().get(name), "machine " + i);
            }
        }
    }

    @Test
    void aTransferArrivesEverywhereAndThenItIsQuiet() {
        tellAll(new Message.Submit(pay("ada", "bob", 30, 1)));
        letTimePass(20);
        everybodyHas("bob", 130);
        int height = nodes.getFirst().height();
        letTimePass(10_000);
        assertEquals(height, nodes.getFirst().height(), "without work, nothing happens");
    }

    @Test
    void aSleepingLeaderCostsPatienceAndNothingElse() {
        asleep = Set.of(1);         // the leader of height 1
        tellAll(new Message.Submit(pay("ada", "bob", 30, 1)));
        letTimePass(PATIENCE);
        everybodyHas("bob", 100);
        letTimePass(50);
        everybodyHas("bob", 130);
    }

    @Test
    void withTwoAsleepNothingIsDecidedAndNothingIsWrong() {
        asleep = Set.of(1, 2);
        tellAll(new Message.Submit(pay("ada", "bob", 30, 1)));
        letTimePass(20_000);
        everybodyHas("bob", 100);
    }

    @Test
    void aLeaderWithTwoStoriesCannotSplitTheGroup() {
        asleep = Set.of(1);
        ToyKeys liar = new ToyKeys(Group.name(1));
        Block one = Block.of(1, Block.FIRST.hash(), List.of(pay("mallory", "ada", 100, 1)));
        Block other = Block.of(1, Block.FIRST.hash(), List.of(pay("mallory", "bob", 100, 1)));
        for (int to : new int[] {0, 2, 3}) {
            Block block = to == 0 ? one : other;
            letters.add(new Letter(to, new Message.Propose(block, liar.sign("propose " + block.hash()), List.of())));
            letters.add(new Letter(to, new Message.Cast(new Ballot(Ballot.Kind.VOTE, 1, block.hash(), 1, liar.sign("VOTE 1 " + block.hash())))));
        }
        letTimePass(3 * PATIENCE);
        everybodyHas("bob", 200);           // three for this one, counting the liar, and only one for the other
        everybodyHas("ada", 100);
    }

    @Test
    void aProofNeedsThreeDifferentMachines() {
        Block block = Block.of(1, Block.FIRST.hash(), List.of());
        List<Ballot> votes = new ArrayList<>();
        for (int i = 0; i < 4; i++) {
            votes.add(new Ballot(Ballot.Kind.VOTE, 1, block.hash(), i, new ToyKeys(Group.name(i)).sign("VOTE 1 " + block.hash())));
        }
        ToyKeys keys = new ToyKeys("anybody");
        assertTrue(new Proof(Ballot.Kind.VOTE, 1, block.hash(), votes.subList(0, 3)).isValid(group, keys));
        List<List<Ballot>> bad = List.of(votes.subList(0, 2), List.of(votes.get(0), votes.get(1), votes.get(1)),
                List.of(votes.get(0), votes.get(1), new Ballot(Ballot.Kind.VOTE, 1, block.hash(), 2, votes.get(1).signature())),
                List.of(votes.get(0), votes.get(1), new Ballot(Ballot.Kind.VOTE, 1, block.hash(), 9, votes.get(1).signature())));
        for (List<Ballot> ballots : bad) {
            Proof proof = new Proof(Ballot.Kind.VOTE, 1, block.hash(), ballots);
            assertTrue(!proof.isValid(group, keys), ballots::toString);
            nodes.getFirst().receive(0, new Message.Show(proof, Optional.of(block)));
        }
        assertTrue(!new Proof(Ballot.Kind.FINISH, 1, block.hash(), votes).isValid(group, keys), "votes don't finish anything");
        assertEquals(1, nodes.getFirst().height());
    }

    @Test
    void twoMajoritiesAlwaysShareAnHonestMachine() {
        for (int size = 1; size <= 100; size++) {
            Group group = new Group(size);
            int shared = 2 * group.majority() - size;
            assertTrue(shared > group.liars(), "size " + size);
            assertTrue(size - group.liars() >= group.majority(), "the honest ones are enough, size " + size);
        }
    }
}
```
:::

:::solution src/test/java/forgequorum/Simulation.java
```java
package forgequorum;

import forgequorum.core.Block;
import forgequorum.core.Group;
import forgequorum.core.Ledger;
import forgequorum.core.Message;
import forgequorum.core.Node;
import forgequorum.core.Node.Send;
import forgequorum.core.Transfer;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Random;
import java.util.Set;
import java.util.TreeMap;

/** A whole group with its network and its bad luck, in one thread and with its own time. The seed decides everything. */
final class Simulation {
    private static final long PATIENCE = 500;
    private static final long CALM = 15_000;
    private static final long END = 40_000;
    static final Ledger START = Ledger.start(Map.of("ada", 100L, "bob", 100L, "cleo", 100L, "mallory", 100L));

    /** An honest machine. While it's frozen, it neither hears nor says anything. */
    private static final class Honest implements Machine {
        private final Node node;
        private long frozenUntil;

        Honest(Node node) {
            this.node = node;
        }

        @Override
        public List<Send> receive(long now, int from, Message message) {
            return now < frozenUntil ? List.of() : node.receive(now, message);
        }

        @Override
        public List<Send> tick(long now) {
            return now < frozenUntil ? List.of() : node.tick(now);
        }
    }

    private record Event(long time, long number, int from, int to, Message message) {}

    private final Random random;
    private final Group group;
    private final List<Machine> machines = new ArrayList<>();
    private final List<Honest> honest = new ArrayList<>();
    private final PriorityQueue<Event> events = new PriorityQueue<>((a, b) -> a.time() != b.time() ? Long.compare(a.time(), b.time()) : Long.compare(a.number(), b.number()));
    private final Map<Integer, Block> agreed = new TreeMap<>();
    private final Set<Transfer> fromHonestPeople = new HashSet<>();
    private final StringBuilder story = new StringBuilder();
    private final int loss;
    private final int slowness;
    private long now;
    private long numbers;
    private int cutOff = -1;

    Simulation(long seed) {
        random = new Random(seed);
        group = new Group(random.nextInt(5) == 0 ? 7 : 4);
        int liars = random.nextInt(group.liars() + 1);
        loss = random.nextInt(40);
        slowness = 1 + random.nextInt(1_500);
        Set<Integer> bad = new HashSet<>();
        while (bad.size() < liars) {
            bad.add(random.nextInt(group.size()));
        }
        for (int i = 0; i < group.size(); i++) {
            int me = i;
            ToyKeys keys = new ToyKeys(Group.name(me));
            if (!bad.contains(i)) {
                Honest machine = new Honest(new Node(me, group, START, keys, PATIENCE));
                honest.add(machine);
                machines.add(machine);
                continue;
            }
            Machine liar = switch (random.nextInt(4)) {
                case 0 -> new Liars.Silent();
                case 1 -> new Liars.Babbler(me, group, keys, random);
                default -> new Liars.TwoFaces(() -> new Node(me, group, START, keys, PATIENCE), group.size(), random);
            };
            machines.add(liar);
            story.append(liar.getClass().getSimpleName()).append(" at ").append(i).append("; ");
        }
        story.append(group.size()).append(" machines, ").append(loss).append("% lost");
    }

    String story() {
        return story.toString();
    }

    int blocks() {
        return agreed.size();
    }

    /** Runs everything, and throws an AssertionError if a promise is broken. */
    void run() {
        List<Transfer> later = transfers();
        List<Transfer> started = new ArrayList<>();
        for (long time = 0; time < END; time += 50) {
            advanceTo(time);
            if (time < CALM && random.nextInt(20) == 0) {
                badLuck();
            }
            if (!later.isEmpty() && random.nextInt(10) == 0) {
                started.add(later.removeFirst());
                submit(started.getLast());
            }
            if (time % 2_000 == 0) {
                started.forEach(this::submit);      // whoever gets no answer asks again
            }
            for (int i = 0; i < group.size(); i++) {
                send(i, machines.get(i).tick(now));
            }
            check();
        }
        everythingHasArrived();
    }

    private void submit(Transfer transfer) {
        for (int to = 0; to < group.size(); to++) {
            events.add(new Event(now + random.nextInt(100), numbers++, -1, to, new Message.Submit(transfer)));
        }
    }

    private List<Transfer> transfers() {
        List<Transfer> all = new ArrayList<>();
        for (int number = 1; number <= 5; number++) {
            for (String from : List.of("ada", "bob", "cleo")) {
                Transfer transfer = Transfer.signed(from, "mallory", 1 + random.nextInt(10), number, new ToyKeys(from));
                all.add(transfer);
                fromHonestPeople.add(transfer);
            }
            // Mallory spends the same coins twice.
            all.add(Transfer.signed("mallory", "ada", 20, number, new ToyKeys("mallory")));
            all.add(Transfer.signed("mallory", "bob", 20, number, new ToyKeys("mallory")));
        }
        return all;
    }

    private void badLuck() {
        if (random.nextBoolean()) {
            honest.get(random.nextInt(honest.size())).frozenUntil = now + random.nextInt(5_000);
        } else {
            cutOff = random.nextInt(group.size() + 1) - 1;
        }
    }

    private void advanceTo(long time) {
        while (!events.isEmpty() && events.peek().time() <= time) {
            Event event = events.remove();
            now = event.time();
            send(event.to(), machines.get(event.to()).receive(now, event.from(), event.message()));
        }
        now = time;
    }

    private void send(int from, List<Send> sends) {
        for (Send send : sends) {
            for (int to = 0; to < group.size(); to++) {
                if (to != from && (send.to() < 0 || send.to() == to)) {
                    deliver(from, to, send.message());
                }
            }
        }
    }

    /** Before it gets calm, messages may be lost, late, twice, or in another order. */
    private void deliver(int from, int to, Message message) {
        boolean isCalm = now >= CALM;
        if (!isCalm && (from == cutOff || to == cutOff || random.nextInt(100) < loss)) {
            return;
        }
        int copies = !isCalm && random.nextInt(10) == 0 ? 2 : 1;
        for (int i = 0; i < copies; i++) {
            events.add(new Event(now + 1 + random.nextInt(isCalm ? 30 : slowness), numbers++, from, to, message));
        }
    }

    /** Nobody honest may ever have another block at the same height, and no coin may appear or disappear. */
    private void check() {
        for (Honest machine : honest) {
            for (Block block : machine.node.finished()) {
                Block before = agreed.putIfAbsent(block.height(), block);
                if (before != null && !before.equals(block)) {
                    throw new AssertionError("two blocks at height " + block.height() + " (" + story + ")");
                }
            }
            if (machine.node.ledger().total() != START.total()) {
                throw new AssertionError("the coins don't add up (" + story + ")");
            }
        }
    }

    private void everythingHasArrived() {
        for (Honest machine : honest) {
            Set<Transfer> done = new HashSet<>();
            machine.node.finished().forEach(block -> done.addAll(block.transfers()));
            if (!done.containsAll(fromHonestPeople)) {
                throw new AssertionError("a transfer never arrived (" + story + ", height " + machine.node.height() + ")");
            }
        }
    }
}
```
:::

:::solution src/test/java/forgequorum/SimulationTest.java
```java
package forgequorum;

import java.util.stream.LongStream;
import org.junit.jupiter.api.Test;

class SimulationTest {
    static void run(long seed) {
        Simulation simulation = new Simulation(seed);
        try {
            simulation.run();
        } catch (RuntimeException | AssertionError e) {
            throw new AssertionError("seed " + seed + ": " + e.getMessage() + " [" + simulation.story() + "]", e);
        }
    }

    @Test
    void manyWorlds() {
        LongStream.range(0, Integer.getInteger("worlds", 1_000)).parallel().forEach(SimulationTest::run);
    }
}
```
:::

## Self-check

**Q1.** Why does everything random in the simulator come from one seed?

:::answer
Then a world is the same every time. A failure that you can repeat is one that you can understand.
:::

**Q2.** What's the difference between safety and liveness?

:::answer
Safety: something bad never happens, not for a moment. Liveness: something good happens in the end, as soon as the network works.
:::

**Q3.** Why may a block come from anybody, even without a signature?

:::answer
We asked for a certain hash. Only the right block has it, so it doesn't matter who sends it.
:::

## Checkpoint

Thousands of worlds, and nothing found. Is the program right now, or is the simulator too kind? There's a way to find out, and the answer hurt a little. Next: [nastier liars](/tracks/java-full-scale/f4-4-nastier).

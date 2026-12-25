---
title: "F4.2: Three of four"
group: "Level 4: Expert (forgequorum)"
summary: How machines agree although one of them lies, why it takes four of them and two rounds, and how to write that down as a class without a clock or a network.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

The heart of forgequorum: a class `Node` that suggests, votes and finishes. In a test, four of them sit in one room. One falls asleep, one tells two stories, and the rest still end up with the same book:

```text
$ mvn test
[INFO] Running forgequorum.NodeTest
[INFO] Tests run: 6, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.149 s -- in forgequorum.NodeTest
[INFO] Tests run: 18, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## What you'll learn

- How many votes a decision needs, and why
- Why one round of voting isn't enough
- Proofs that you can pass on
- Writing a protocol as a class that knows neither clock nor network

## Break it: how many votes?

Let's say one machine is the leader and suggests a block. Everybody checks it and votes. How many votes does it take? "More than half" sounds right. Let's not guess. This program tries out **every way to vote** for a group with one liar, who votes for both blocks or for none:

```java
/** Tries everything: how many votes does a block need, if one machine lies? */
void main() {
    for (int size = 3; size <= 7; size++) {
        for (int needed = 1; needed <= size; needed++) {
            boolean canSplit = false;
            int honest = size - 1;
            for (int votes = 0; votes < 1 << honest; votes++) {      // each honest machine votes for block A or block B
                int forA = Integer.bitCount(votes) + 1;              // the liar votes for both
                int forB = honest - Integer.bitCount(votes) + 1;
                canSplit |= forA >= needed && forB >= needed;
            }
            boolean canStop = honest < needed;                       // the liar says nothing at all
            IO.println(size + " machines, " + needed + " votes needed: " + (canSplit ? "two blocks can win" : canStop ? "a silent machine stops everything" : "good"));
        }
    }
}
```

```text
$ java lab/TryAll.java
3 machines, 1 votes needed: two blocks can win
3 machines, 2 votes needed: two blocks can win
3 machines, 3 votes needed: a silent machine stops everything
4 machines, 1 votes needed: two blocks can win
4 machines, 2 votes needed: two blocks can win
4 machines, 3 votes needed: good
4 machines, 4 votes needed: a silent machine stops everything
7 machines, 1 votes needed: two blocks can win
7 machines, 2 votes needed: two blocks can win
7 machines, 3 votes needed: two blocks can win
7 machines, 4 votes needed: two blocks can win
7 machines, 5 votes needed: good
7 machines, 6 votes needed: good
7 machines, 7 votes needed: a silent machine stops everything
```

With three machines, there's no good number. Two votes: both blocks can win. Three votes: one silent machine stops everything. That's why three weren't enough in the last lesson.

With four, there's exactly one good number: three. And with seven, "more than half" would be four, and it's wrong.

Here's the reason behind it. Take any two groups of three out of four machines. They have **at least two members in common**. Only one machine lies, so at least one of the common ones is honest. An honest machine votes only once. So the two groups can't have voted for different blocks.

```java
package forgequorum.core;

/** How many machines there are, and how many of them may lie without doing harm. */
public record Group(int size) {
    public Group {
        if (size < 1) {
            throw new IllegalArgumentException("a group needs a machine");
        }
    }

    public int liars() {
        return (size - 1) / 3;
    }

    /** So many that two such majorities always share an honest machine, and so few that the liars can't block one by silence. */
    public int majority() {
        return size - liars();
    }

    public int leader(int height) {
        return height % size;
    }

    public static String name(int node) {
        return "node " + node;
    }
}
```

A group of 4 holds out against one liar, 7 against two, 10 against three. That's `3 × liars + 1`.

## Why one round isn't enough

So: the leader suggests, three vote, done? Think about what each machine **knows**.

Machine 0 sees three votes for a block and writes it into its book, for ever. Then its cable breaks. Machines 1 and 2 have only seen two votes each, because one got lost. The leader is silent. They wait. How long? At some point, they have to go on without this block, or a single broken leader could stop the group. And then their books are different from the one of machine 0.

So machine 0 was too quick. It knew that the block had won. It didn't know that **the others can't get past it any more**. That takes a second round:

1. **VOTE**. "I'm for this block." With three votes, the block has *won*. Nobody writes anything into the book yet.
2. Whoever has waited too long votes for **skipping** this height. With three of those, everybody goes on without a block.
3. **FINISH**. Whoever has seen that a block has won says: "I've seen it, and **I've never voted to skip this height, and I never will**." With three of those, the block is *finished*. Now it goes into the book.

Here's why that's right. Say three machines have said FINISH. At least two of them are honest, and they'll never vote for skipping. That leaves two machines, which isn't enough for three skip votes. So nobody will ever get past this height without this block. Everything that comes later builds on it. It doesn't matter who has seen what, or when.

This kind of protocol is called *consensus*. Ours follows the idea of **Simplex**, published by Benjamin Chan and Rafael Pass in 2023. It's one of the shortest that are known. The older ones, such as PBFT from 1999, have a whole extra protocol for changing a broken leader. Here it's just a skipped height.

## Step 1: statements and proofs

```java
package forgequorum.core;

/**
 * One signed statement of one machine about one height.
 * VOTE: "I'm for this block", or, with SKIP as the hash, "I've waited long enough, let's go on without one".
 * FINISH: "I've seen that this block won, and I have never voted to skip this height, and never will."
 */
public record Ballot(Kind kind, int height, String hash, int node, String signature) {
    public enum Kind { VOTE, FINISH }

    public static final String SKIP = "skip";

    static Ballot signed(Kind kind, int height, String hash, int node, Keys keys) {
        return new Ballot(kind, height, hash, node, keys.sign(text(kind, height, hash)));
    }

    private static String text(Kind kind, int height, String hash) {
        return kind + " " + height + " " + hash;
    }

    boolean isGenuine(Keys keys) {
        return keys.isFrom(Group.name(node), text(kind, height, hash), signature);
    }
}
```

Compare the comment on FINISH with the text above. A promise that's part of a protocol belongs in the code, right where the next person will read it.

```java
package forgequorum.core;

import java.util.Comparator;
import java.util.List;

/** Enough ballots that say the same. Whoever has one can convince everybody else, without being trusted. */
public record Proof(Ballot.Kind kind, int height, String hash, List<Ballot> ballots) {
    public Proof {
        ballots = ballots.stream().sorted(Comparator.comparingInt(Ballot::node)).toList();
    }

    public boolean isValid(Group group, Keys keys) {
        return ballots.stream().allMatch(ballot -> ballot.kind() == kind && ballot.height() == height && ballot.hash().equals(hash))
                && ballots.stream().mapToInt(Ballot::node).filter(node -> node >= 0 && node < group.size()).distinct().count() >= group.majority()
                && ballots.size() <= group.size()
                && ballots.stream().allMatch(ballot -> ballot.isGenuine(keys));
    }
}
```

Three signed ballots together are a **proof**. Whoever has one can show it to anybody else, and doesn't have to be trusted for that. A liar can pass on a proof just as well as an honest machine. That's a big thing: from now on, it doesn't matter who says something. It matters what they can show.

`isValid` has four conditions, and each one keeps out an attack. All ballots are about the same thing. They come from **different** machines of the group. There aren't endlessly many of them. And every signature is right. One forgotten `distinct()`, and a single liar makes a proof out of three copies of its own vote.

## Step 2: what machines say to each other

```java
package forgequorum.core;

import java.util.Optional;

/** Everything that machines tell each other. */
public sealed interface Message {
    /** Somebody wants to make a transfer. */
    record Submit(Transfer transfer) implements Message {}

    /** The leader of a height suggests a block. */
    record Propose(Block block, String signature) implements Message {}

    record Cast(Ballot ballot) implements Message {}

    /** "This has been decided, and here's the proof." With the block, if there is one. */
    record Show(Proof proof, Optional<Block> block) implements Message {}
}
```

## Step 3: a machine without a clock

```java
/**
 * One machine of the group. It has no clock, no network and no disk: it's told what happens, and it answers with what to send.
 * That's why a simulator can run it a million times, and why the same input always gives the same output.
 */
public final class Node {
```

`Node` has two entrances, `receive` for a message and `tick` for the time. Both give back what has to be sent. It starts no thread, opens no socket and never calls `System.currentTimeMillis()`. The same input always gives the same output.

You know this from F2.2, where the clock came from outside. Here, it's the most important decision of the whole level. In the next lesson, a thousand worlds full of these machines run within seconds.

After each input, a machine does everything that has become possible:

```java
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
}
```

- **`finish`** writes finished blocks into the book. A finished block finishes all the blocks before it, because it contains their hashes.
- **`suggest`** makes a block, if this machine is the leader of this height. The leader changes with every height, so a bad one is only a nuisance now and then.
- **`vote`** checks the suggested block.
- **`nextHeight`** goes on when something has been decided.

And at the end comes the **patience**. Whoever has work and sees no decision for 500 milliseconds votes for skipping.

## Step 4: which block is a good one?

```java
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
```

This is the point where honest machines protect the book. A block gets a vote only if

- it builds on a block that has **won**,
- all heights between the two have been **skipped**, with a proof. Otherwise a leader could leave out a block that others have finished,
- every transfer is signed by its giver,
- and all of it is possible with the coins that are there.

"The leader will have checked that" isn't on the list. The leader may be the liar.

## Step 5: when to say FINISH

```java
/** With a decision about this height, we go to the next one. */
private boolean nextHeight() {
    Proof block = won.get(height);
    Proof decided = block != null && blocks.containsKey(block.hash()) ? block : skipped.get(height);
    if (decided == null) {
        return false;
    }
    tellAll(new Message.Show(decided, Optional.ofNullable(blocks.get(decided.hash()))));
    if (decided == block && !hasSkipped) {
        cast(Ballot.Kind.FINISH, block.hash());
    }
    enter(height + 1);
    return true;
}
```

The most important word of the whole program is `!hasSkipped`. This is the promise in the comment on `Ballot`, as code. In F4.4, we'll take it out and see what happens.

## Step 6: one room

```java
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
```

Four machines, a queue of letters, and a loop. Ten seconds go by in this test within a few milliseconds, since nobody really waits. The test for a leader with two stories:

```java
void aLeaderWithTwoStoriesCannotSplitTheGroup() {
    asleep = Set.of(1);
    ToyKeys liar = new ToyKeys(Group.name(1));
    Block one = Block.of(1, Block.FIRST.hash(), List.of(pay("mallory", "ada", 100, 1)));
    Block other = Block.of(1, Block.FIRST.hash(), List.of(pay("mallory", "bob", 100, 1)));
    for (int to : new int[] {0, 2, 3}) {
        Block block = to == 0 ? one : other;
        letters.add(new Letter(to, new Message.Propose(block, liar.sign("propose " + block.hash()))));
        letters.add(new Letter(to, new Message.Cast(new Ballot(Ballot.Kind.VOTE, 1, block.hash(), 1, liar.sign("VOTE 1 " + block.hash())))));
    }
    letTimePass(3 * PATIENCE);
    everybodyHas("bob", 200);           // three for this one, counting the liar, and only one for the other
    everybodyHas("ada", 100);
}
```

One machine gets one block, two get the other. Together with the liar's own vote, the second one has three, and wins. The first machine sees the proof and follows. And if it had been split differently, nobody would have won, and the next leader would have had a turn. Both are fine. **Which** block wins doesn't matter. That it's the same one everywhere does.

`withTwoAsleepNothingIsDecidedAndNothingIsWrong` is about the opposite. When too many are missing, the group stops. It doesn't guess. For a book about coins, silence is better than a wrong answer.

## Practice

**1.** How many machines do you need so that two may lie, and how many votes does a decision take then?

:::answer
Seven machines and five votes. `new Group(7).majority()` says the same: 7 − 2.
:::

**2.** Would it be safer if a group of four demanded all four votes?

:::solution
Two different blocks could never win, that's true. But a single silent machine could stop everything for ever. A liar doesn't even have to lie for that. You want both: never wrong, and always going on. Only three votes give you both.
:::

**3.** `count` keeps only the **first** vote of each machine per height. A liar sends two. What if the "wrong" one arrives first here?

:::solution
Then this machine perhaps doesn't see that a block has won. But the others do, and in `nextHeight`, everybody passes on the proof. A proof counts, no matter which single votes somebody has collected.
:::

## The files

:::solution src/main/java/forgequorum/core/Ballot.java
```java
package forgequorum.core;

/**
 * One signed statement of one machine about one height.
 * VOTE: "I'm for this block", or, with SKIP as the hash, "I've waited long enough, let's go on without one".
 * FINISH: "I've seen that this block won, and I have never voted to skip this height, and never will."
 */
public record Ballot(Kind kind, int height, String hash, int node, String signature) {
    public enum Kind { VOTE, FINISH }

    public static final String SKIP = "skip";

    static Ballot signed(Kind kind, int height, String hash, int node, Keys keys) {
        return new Ballot(kind, height, hash, node, keys.sign(text(kind, height, hash)));
    }

    private static String text(Kind kind, int height, String hash) {
        return kind + " " + height + " " + hash;
    }

    boolean isGenuine(Keys keys) {
        return keys.isFrom(Group.name(node), text(kind, height, hash), signature);
    }
}
```
:::

:::solution src/main/java/forgequorum/core/Group.java
```java
package forgequorum.core;

/** How many machines there are, and how many of them may lie without doing harm. */
public record Group(int size) {
    public Group {
        if (size < 1) {
            throw new IllegalArgumentException("a group needs a machine");
        }
    }

    public int liars() {
        return (size - 1) / 3;
    }

    /** So many that two such majorities always share an honest machine, and so few that the liars can't block one by silence. */
    public int majority() {
        return size - liars();
    }

    public int leader(int height) {
        return height % size;
    }

    public static String name(int node) {
        return "node " + node;
    }
}
```
:::

:::solution src/main/java/forgequorum/core/Message.java
```java
package forgequorum.core;

import java.util.Optional;

/** Everything that machines tell each other. */
public sealed interface Message {
    /** Somebody wants to make a transfer. */
    record Submit(Transfer transfer) implements Message {}

    /** The leader of a height suggests a block. */
    record Propose(Block block, String signature) implements Message {}

    record Cast(Ballot ballot) implements Message {}

    /** "This has been decided, and here's the proof." With the block, if there is one. */
    record Show(Proof proof, Optional<Block> block) implements Message {}
}
```
:::

:::solution src/main/java/forgequorum/core/Node.java
```java
package forgequorum.core;

import java.util.ArrayList;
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
        tellAll(new Message.Show(decided, Optional.ofNullable(blocks.get(decided.hash()))));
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
        Ledger after = ledgerAfter(parent).orElseThrow();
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
        Message.Propose propose = new Message.Propose(block, keys.sign("propose " + block.hash()));
        proposals.putIfAbsent(height, propose);
        tellAll(propose);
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
}
```
:::

:::solution src/main/java/forgequorum/core/Proof.java
```java
package forgequorum.core;

import java.util.Comparator;
import java.util.List;

/** Enough ballots that say the same. Whoever has one can convince everybody else, without being trusted. */
public record Proof(Ballot.Kind kind, int height, String hash, List<Ballot> ballots) {
    public Proof {
        ballots = ballots.stream().sorted(Comparator.comparingInt(Ballot::node)).toList();
    }

    public boolean isValid(Group group, Keys keys) {
        return ballots.stream().allMatch(ballot -> ballot.kind() == kind && ballot.height() == height && ballot.hash().equals(hash))
                && ballots.stream().mapToInt(Ballot::node).filter(node -> node >= 0 && node < group.size()).distinct().count() >= group.majority()
                && ballots.size() <= group.size()
                && ballots.stream().allMatch(ballot -> ballot.isGenuine(keys));
    }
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
            letters.add(new Letter(to, new Message.Propose(block, liar.sign("propose " + block.hash()))));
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

:::solution src/test/java/forgequorum/ToyKeys.java
```java
package forgequorum;

import forgequorum.core.Keys;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/** Signatures for the simulator: a thousand times faster than real ones, and only good if nobody looks into other people's pockets. */
record ToyKeys(String me) implements Keys {
    private static final Map<String, Long> SECRETS = new ConcurrentHashMap<>();

    private static String signature(String who, String text) {
        long secret = SECRETS.computeIfAbsent(who, name -> name.hashCode() * 0x9E3779B97F4A7C15L);
        return "s" + Long.toHexString((text.hashCode() * 31L + text.length()) * 0xBF58476D1CE4E5B9L ^ secret);
    }

    @Override
    public String sign(String text) {
        return signature(me, text);
    }

    @Override
    public boolean isFrom(String who, String text, String signature) {
        return signature(who, text).equals(signature);
    }
}
```
:::

## Self-check

**Q1.** Why do two majorities of three out of four never choose different blocks?

:::answer
They have at least two machines in common, and at most one of these lies. The honest one has voted only once.
:::

**Q2.** What does a machine promise when it says FINISH?

:::answer
That it has seen the block win, and that it has never voted to skip this height and never will. Three such promises make it impossible to get past this block.
:::

**Q3.** Why does `Node` get the time from outside?

:::answer
Then a test decides what time it is. Hours pass within milliseconds, and the same input always gives the same output.
:::

## Checkpoint

All six tests in the room are green. But in this room, every word is heard at once, and nobody ever stumbles. Real networks are different. Next: [a thousand worlds](/tracks/java-full-scale/f4-3-worlds).

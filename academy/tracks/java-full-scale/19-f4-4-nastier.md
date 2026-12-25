---
title: "F4.4: Nastier liars"
group: "Level 4: Expert (forgequorum)"
summary: Thirteen planted mistakes, four that nobody notices, and the thief who finds them. Then machines that crash, and why forgetting is the same as lying.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

Three things that belong together: a liar who's really after the coins, a memory that survives a crash, and a machine that can **name** whoever has lied, with evidence:

```text
$ mvn test
[INFO] Running forgequorum.NodeTest
[INFO] Tests run: 8, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.169 s -- in forgequorum.NodeTest
[INFO] Running forgequorum.SimulationTest
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 5.956 s -- in forgequorum.SimulationTest
[INFO] Tests run: 21, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## What you'll learn

- Checking the checker, once more
- Thinking like somebody who wants something
- Why a machine must write down what it says, before it says it
- Evidence instead of suspicion

## Break it: ten thousand worlds, and nobody notices

The simulator from the last lesson finds nothing any more. In F3.4 you've learned what that's worth: nothing, until you know what it **would** find. So I planted mistakes again, thirteen of them, one at a time. Each one takes away a rule that F4.2 called important. The table shows the first world in which something was noticed, out of 10,000:

| Rule that's missing | With the liars from F4.3 |
|---|---|
| One vote less is enough | world 4 |
| More than half is enough | 188 |
| Write into the book after the first round | 0 |
| FINISH, although I've voted to skip | 0 |
| A leader may leave out heights that weren't skipped | 24 |
| The same machine counts several times in a proof | 51 |
| Votes without checking the signature | 1 |
| Anybody may suggest, not only the leader | 3556 |
| A machine forgets its votes when it crashes | 0 |
| **Proofs without checking the signatures** | **nothing** |
| **Transfers without checking the signatures** | **nothing** |
| **Transfers of coins that nobody has** | **nothing** |
| **Building on a block that never won** | **nothing** |

Read the bold lines again. In this program, I could steal Ada's coins with a made-up signature, and ten thousand worlds would call it fine.

The liars were the reason. `TwoFaces` runs the honest program, only twice. So it never suggests a bad block! `Babbler` talks nonsense, but it isn't after anything. I had built **confused** machines, and no **thief**.

## Step 1: a thief

What would you do with machine 3 if you wanted to be rich? You'd behave perfectly, until it's your turn to suggest a block:

```java
/** Keeps to the rules until it may suggest a block. Then it tries to get something through that nobody should vote for. */
static final class Thief implements Machine {
    private final int me;
    private final Group group;
    private final Keys keys;
    private final Node node;
    private final Random random;
    private final Map<String, Block> madeUp = new HashMap<>();

    Thief(int me, Group group, Keys keys, Node node, Random random) {
        this.me = me;
        this.group = group;
        this.keys = keys;
        this.node = node;
        this.random = random;
    }

    @Override
    public List<Send> receive(long now, int from, Message message) {
        List<Send> sends = new ArrayList<>(node.receive(now, message).send().stream().flatMap(this::changed).toList());
        if (message instanceof Message.Status(int asking, _, _, String wanted) && madeUp.containsKey(wanted)) {
            sends.add(new Send(asking, new Message.Blocks(List.of(madeUp.get(wanted)))));
        }
        return sends;
    }

    @Override
    public List<Send> tick(long now) {
        List<Send> sends = new ArrayList<>(node.tick(now).send().stream().flatMap(this::changed).toList());
        if (random.nextInt(20) == 0) {
            sends.add(new Send(-1, random.nextBoolean() ? stolenTurn() : forgedProof()));
        }
        return sends;
    }

    private Stream<Send> changed(Send send) {
        if (send.message() instanceof Message.Propose(Block block, _, _) && group.leader(block.height()) == me) {
            Block evil = evil(block);
            List<Message> push = new ArrayList<>(List.of(propose(evil), mine(Ballot.Kind.VOTE, evil), mine(Ballot.Kind.FINISH, evil)));
            Optional.ofNullable(madeUp.get(evil.parent())).ifPresent(parent -> push.add(new Message.Blocks(List.of(parent))));
            return push.stream().map(message -> new Send(send.to(), message));
        }
        return Stream.of(send);
    }

    private Message mine(Ballot.Kind kind, Block block) {
        return new Message.Cast(new Ballot(kind, block.height(), block.hash(), me, keys.sign(kind + " " + block.height() + " " + block.hash())));
    }

    private Message.Propose propose(Block block) {
        return new Message.Propose(block, keys.sign("propose " + block.hash()), List.of());
    }

    private Block evil(Block good) {
        int number = node.ledger().numbers().getOrDefault("ada", 0) + 1;
        Block last = node.finished().getLast();
        return switch (random.nextInt(4)) {
            case 0 -> Block.of(good.height(), good.parent(), List.of(Transfer.signed("ada", "mallory", 50, number, keys)));
            case 1 -> {
                int next = node.ledger().numbers().getOrDefault("mallory", 0) + 1;
                yield Block.of(good.height(), good.parent(), List.of(Transfer.signed("mallory", "bob", 1_000, next, new ToyKeys("mallory"))));
            }
            case 2 -> Block.of(good.height(), last.hash(), List.of());      // as if nothing had won since
            default -> {
                Block never = Block.of(good.height() - 1, last.hash(), List.of());
                madeUp.put(never.hash(), never);
                yield last.height() < never.height() ? Block.of(good.height(), never.hash(), List.of()) : good;
            }
        };
    }

    /** A block for a height at which somebody else is the leader. */
    private Message stolenTurn() {
        return propose(Block.of(node.height() + random.nextInt(2), node.finished().getLast().hash(), List.of()));
    }

    /** "Everybody wants to finish my block", with signatures that are all its own. */
    private Message forgedProof() {
        Block last = node.finished().getLast();
        Block mine = Block.of(last.height() + 1, last.hash(), List.of());
        String signature = keys.sign("FINISH " + mine.height() + " " + mine.hash());
        List<Ballot> ballots = IntStream.range(0, group.size())
                .mapToObj(each -> new Ballot(Ballot.Kind.FINISH, mine.height(), mine.hash(), each, signature)).toList();
        return new Message.Show(new Proof(Ballot.Kind.FINISH, mine.height(), mine.hash(), ballots), Optional.of(mine));
    }
}
```

Four tricks for its own blocks: coins from Ada with a signature of its own, coins that Mallory doesn't have, leaving out what has won, and building on a block that it has made up. And two for in between: suggesting when it's somebody else's turn, and a proof in which it has signed for everybody.

The simulator needs a new question, too. The sum of all coins stays the same if somebody steals them. So it now also asks whether each transfer was really made by its giver:

```java
if (before == null && !block.transfers().stream().allMatch(each -> each.from().equals("mallory") || fromHonestPeople.contains(each))) {
    throw new AssertionError("somebody's coins were taken at height " + block.height() + " (" + story + ")");
}
```

Now the same thing again:

| Rule that's missing | With the thief |
|---|---|
| Proofs without checking the signatures | world 51 |
| Transfers without checking the signatures | 74 |
| Transfers of coins that nobody has | 16 |
| Building on a block that never won | 400 |

The last one took me three tries. My first thief did send its made-up block, but only when somebody asked for it, and by then it was too late. So I let it send the block along. Still nothing, in 20,000 worlds. Then I saw it: my thief **didn't vote for its own block**. The honest program inside of it had voted for the honest block. A thief who forgets to vote for himself isn't dangerous, and a test with him proves nothing.

When a planted mistake isn't found, there are two possible reasons: the rule isn't needed, or your attacker is bad. Nearly always, it's the attacker.

Two rows need a second look. "More than half" is found in world 188 with the old liars and in world 1037 with the new ones, because it takes seven machines and a lot of bad luck. "Anybody may suggest" is first noticed in world 8296 now. The normal test runs 1,000 worlds, so it would miss both. **That's what the nights are for**: `Hunt` with a million worlds, while you sleep.

## Step 2: forgetting is lying

Now the machines crash, too. The power goes, it comes back, and everything in memory is gone.

"Then it just asks the others", you might say. It can do that for the blocks. But there's one thing that no one else can tell it: **what it has said itself**. A machine votes for a block, crashes, starts again and votes for another one. It didn't want to lie. For the others, there's no difference.

So a machine writes down each promise **before** it makes it. `Node` still knows nothing about disks. It only says what has to be remembered:

```java
/** What to do now, in this order: first write down safely what we must never forget, and only then send. */
public record Todo(List<Message> remember, List<Send> send) {}
```

`cast` shows how it's used. First remember, then send:

```java
private void cast(Ballot.Kind kind, String hash) {
    Ballot ballot = Ballot.signed(kind, height, hash, me, keys);
    memory.add(new Message.Cast(ballot));
    tellAll(new Message.Cast(ballot));
    count(ballot);
}
```

After a crash, it gets everything back:

```java
/** After a crash: everything that we've ever written down. */
public Todo recall(long time, List<Message> memories) {
    return act(time, () -> {
        for (Message message : memories) {
            switch (message) {
                case Message.Cast(Ballot mine) -> ballots.computeIfAbsent(mine.height(), _ -> new HashMap<>()).put(slot(mine), mine);
                case Message.Propose propose -> {
                    proposals.put(propose.block().height(), propose);
                    blocks.put(propose.block().hash(), propose.block());
                }
                case Message.Show(Proof proof, var block) -> shown(proof, block);
                case Message.Blocks(List<Block> known) -> known.forEach(block -> blocks.put(block.hash(), block));
                default -> throw new IllegalArgumentException("nobody writes this down");
            }
        }
        enter(height);
    });
}
```

And `enter`, which begins a new height, no longer assumes that nothing has been said yet:

```java
private void enter(int next) {
    height = next;
    since = now;
    // After a crash, we may have said something about this height before.
    hasProposed = proposals.containsKey(next) && group.leader(next) == me;
    Map<String, Ballot> said = ballots.getOrDefault(next, Map.of());
    hasVoted = said.containsKey("VOTE block " + me);
    hasSkipped = said.containsKey("VOTE skip " + me);
}
```

What's **not** remembered is just as interesting: votes of others, waiting transfers, how far the others are. All of that can be asked for again. Only your own word can't.

In the simulator, a disk is a list, and a crash is a new `Node`:

```java
/** An honest machine with a disk. While it's frozen, it neither hears nor says anything. */
private static final class Honest implements Machine {
    private final Supplier<Node> maker;
    private final List<Message> disk = new ArrayList<>();
    private Node node;
    private long frozenUntil;

    Honest(Supplier<Node> maker) {
        this.maker = maker;
        this.node = maker.get();
    }

    private List<Send> carryOut(Todo todo) {
        disk.addAll(todo.remember());
        return todo.send();
    }

    /** The power goes: everything's gone except for the disk. */
    List<Send> crash(long now) {
        node = maker.get();
        return carryOut(node.recall(now, List.copyOf(disk)));
    }

    @Override
    public List<Send> receive(long now, int from, Message message) {
        return now < frozenUntil ? List.of() : carryOut(node.receive(now, message));
    }

    @Override
    public List<Send> tick(long now) {
        return now < frozenUntil ? List.of() : carryOut(node.tick(now));
    }
}
```

A crash can happen at any moment, between any two messages. The row "forgets its votes" in the table shows what would happen without `recall`: it's noticed in the very first world.

## Step 3: naming the liar

If a machine has signed two things that don't go together, then these two signatures are **evidence**. Nobody else could have made them:

```java
private void count(Ballot ballot) {
    if (!isInteresting(ballot.height()) || ballot.node() < 0 || ballot.node() >= group.size() || !ballot.isGenuine(keys)) {
        return;
    }
    // One vote for a block, one for skipping, and one to finish. An honest machine never needs more.
    Map<String, Ballot> here = ballots.computeIfAbsent(ballot.height(), _ -> new HashMap<>());
    Ballot before = here.putIfAbsent(slot(ballot), ballot);
    if (before != null && !before.hash().equals(ballot.hash())) {
        liars.putIfAbsent(ballot.node(), List.of(before, ballot));
    }
    Ballot skip = here.get("VOTE skip " + ballot.node());
    Ballot finish = here.get("FINISH block " + ballot.node());
    if (skip != null && finish != null) {
        liars.putIfAbsent(ballot.node(), List.of(skip, finish));
    }
    List<Ballot> same = here.values().stream().filter(each -> each.kind() == ballot.kind() && each.hash().equals(ballot.hash())).toList();
    if (same.size() >= group.majority()) {
        accept(new Proof(ballot.kind(), ballot.height(), ballot.hash(), same));
    }
}
```

Two pairs don't go together: two votes for different blocks at the same height, and a vote for skipping together with a FINISH. Both are promises from F4.2.

And what about a machine that's silent? It isn't named. The cable may be broken. **Being slow is no proof of anything.** If you put slow machines on a list of liars, you'll sooner or later throw out the honest ones, and one day an attacker will help you with that.

That's why the simulator checks the opposite as well: an honest machine must **never** look like a liar, however bad its luck:

```java
if (!bad.containsAll(machine.node.liars().keySet())) {
    throw new AssertionError("an honest machine looks like a liar: " + machine.node.liars() + " (" + story + ")");
}
```

This check turned out to be the sharpest of all. Forgetting and a FINISH after skipping are both noticed in world 0. The harm may come only much later, or never in this world. But the broken promise is visible at once. **Check the promises, not only the harm.**

## Practice

**1.** Plant a mistake of your own in `Node`, and count the worlds until it's found.

:::hint
Take a condition in `isGood`, `count` or `shown` and leave it out. Then run `java -cp target/classes:target/test-classes forgequorum.Hunt 10000`. Nothing found? Then think about who would use this hole, and write them.
:::

**2.** A machine's disk was replaced, and its journal is gone. May it just start again with an empty one?

:::solution
It could have voted at the current height, and it doesn't know that any more. So it counts as a liar, even if it's a nice one. With one of four, the group can take that. The safe way is a new key and a new place in the group. If you did it with two machines at the same time, all promises would be off.
:::

**3.** Why does `remember` contain the block that a machine votes for, and not only the vote?

:::answer
If a block wins, somebody must still have it. Suppose three have voted, and all three crash. The vote alone contains just the hash, and no one can make a block out of a hash.
:::

## The files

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

    /** What to do now, in this order: first write down safely what we must never forget, and only then send. */
    public record Todo(List<Message> remember, List<Send> send) {}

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

    /** The first statement of each machine per height and kind. A second one that's different is a lie. */
    private final TreeMap<Integer, Map<String, Ballot>> ballots = new TreeMap<>();
    private final TreeMap<Integer, Message.Propose> proposals = new TreeMap<>();
    private final Map<String, Transfer> waiting = new LinkedHashMap<>();

    private int height = 1;
    private long since;
    private long nextReminder;
    private boolean hasProposed;
    private boolean hasVoted;
    private boolean hasSkipped;

    /** For each machine that has said two things that don't go together: both of them, signed by itself. */
    private final Map<Integer, List<Ballot>> liars = new TreeMap<>();

    private long now;
    private List<Send> out = new ArrayList<>();
    private List<Message> memory = new ArrayList<>();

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

    public Map<Integer, List<Ballot>> liars() {
        return Map.copyOf(liars);
    }

    /** Time goes by. Has to be called often, whether something happens or not. */
    public Todo tick(long time) {
        return act(time, () -> { });
    }

    public Todo receive(long time, Message message) {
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

    /** After a crash: everything that we've ever written down. */
    public Todo recall(long time, List<Message> memories) {
        return act(time, () -> {
            for (Message message : memories) {
                switch (message) {
                    case Message.Cast(Ballot mine) -> ballots.computeIfAbsent(mine.height(), _ -> new HashMap<>()).put(slot(mine), mine);
                    case Message.Propose propose -> {
                        proposals.put(propose.block().height(), propose);
                        blocks.put(propose.block().hash(), propose.block());
                    }
                    case Message.Show(Proof proof, var block) -> shown(proof, block);
                    case Message.Blocks(List<Block> known) -> known.forEach(block -> blocks.put(block.hash(), block));
                    default -> throw new IllegalArgumentException("nobody writes this down");
                }
            }
            enter(height);
        });
    }

    private Todo act(long time, Runnable what) {
        now = time;
        out = new ArrayList<>();
        memory = new ArrayList<>();
        what.run();
        goOn();
        return new Todo(memory, out);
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
        Ballot before = here.putIfAbsent(slot(ballot), ballot);
        if (before != null && !before.hash().equals(ballot.hash())) {
            liars.putIfAbsent(ballot.node(), List.of(before, ballot));
        }
        Ballot skip = here.get("VOTE skip " + ballot.node());
        Ballot finish = here.get("FINISH block " + ballot.node());
        if (skip != null && finish != null) {
            liars.putIfAbsent(ballot.node(), List.of(skip, finish));
        }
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
            memory.add(new Message.Blocks(List.of(block)));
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
        memory.add(new Message.Cast(ballot));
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
        memory.add(new Message.Show(decided, Optional.ofNullable(blocks.get(decided.hash()))));
        if (decided == block && !hasSkipped) {
            cast(Ballot.Kind.FINISH, block.hash());
        }
        enter(height + 1);
        return true;
    }

    private void enter(int next) {
        height = next;
        since = now;
        // After a crash, we may have said something about this height before.
        hasProposed = proposals.containsKey(next) && group.leader(next) == me;
        Map<String, Ballot> said = ballots.getOrDefault(next, Map.of());
        hasVoted = said.containsKey("VOTE block " + me);
        hasSkipped = said.containsKey("VOTE skip " + me);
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
        memory.add(propose);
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
        memory.add(propose);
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
        memory.add(new Message.Show(lastFinish.get(), Optional.ofNullable(blocks.get(lastFinish.get().hash()))));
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
import forgequorum.core.Transfer;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Random;
import java.util.function.Supplier;
import java.util.stream.IntStream;
import java.util.stream.Stream;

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
            return isForFirst ? split(first.receive(now, message).send(), List.of()) : split(List.of(), second.receive(now, message).send());
        }

        @Override
        public List<Send> tick(long now) {
            return split(first.tick(now).send(), second.tick(now).send());
        }
    }

    /** Keeps to the rules until it may suggest a block. Then it tries to get something through that nobody should vote for. */
    static final class Thief implements Machine {
        private final int me;
        private final Group group;
        private final Keys keys;
        private final Node node;
        private final Random random;
        private final Map<String, Block> madeUp = new HashMap<>();

        Thief(int me, Group group, Keys keys, Node node, Random random) {
            this.me = me;
            this.group = group;
            this.keys = keys;
            this.node = node;
            this.random = random;
        }

        @Override
        public List<Send> receive(long now, int from, Message message) {
            List<Send> sends = new ArrayList<>(node.receive(now, message).send().stream().flatMap(this::changed).toList());
            if (message instanceof Message.Status(int asking, _, _, String wanted) && madeUp.containsKey(wanted)) {
                sends.add(new Send(asking, new Message.Blocks(List.of(madeUp.get(wanted)))));
            }
            return sends;
        }

        @Override
        public List<Send> tick(long now) {
            List<Send> sends = new ArrayList<>(node.tick(now).send().stream().flatMap(this::changed).toList());
            if (random.nextInt(20) == 0) {
                sends.add(new Send(-1, random.nextBoolean() ? stolenTurn() : forgedProof()));
            }
            return sends;
        }

        private Stream<Send> changed(Send send) {
            if (send.message() instanceof Message.Propose(Block block, _, _) && group.leader(block.height()) == me) {
                Block evil = evil(block);
                List<Message> push = new ArrayList<>(List.of(propose(evil), mine(Ballot.Kind.VOTE, evil), mine(Ballot.Kind.FINISH, evil)));
                Optional.ofNullable(madeUp.get(evil.parent())).ifPresent(parent -> push.add(new Message.Blocks(List.of(parent))));
                return push.stream().map(message -> new Send(send.to(), message));
            }
            return Stream.of(send);
        }

        private Message mine(Ballot.Kind kind, Block block) {
            return new Message.Cast(new Ballot(kind, block.height(), block.hash(), me, keys.sign(kind + " " + block.height() + " " + block.hash())));
        }

        private Message.Propose propose(Block block) {
            return new Message.Propose(block, keys.sign("propose " + block.hash()), List.of());
        }

        private Block evil(Block good) {
            int number = node.ledger().numbers().getOrDefault("ada", 0) + 1;
            Block last = node.finished().getLast();
            return switch (random.nextInt(4)) {
                case 0 -> Block.of(good.height(), good.parent(), List.of(Transfer.signed("ada", "mallory", 50, number, keys)));
                case 1 -> {
                    int next = node.ledger().numbers().getOrDefault("mallory", 0) + 1;
                    yield Block.of(good.height(), good.parent(), List.of(Transfer.signed("mallory", "bob", 1_000, next, new ToyKeys("mallory"))));
                }
                case 2 -> Block.of(good.height(), last.hash(), List.of());      // as if nothing had won since
                default -> {
                    Block never = Block.of(good.height() - 1, last.hash(), List.of());
                    madeUp.put(never.hash(), never);
                    yield last.height() < never.height() ? Block.of(good.height(), never.hash(), List.of()) : good;
                }
            };
        }

        /** A block for a height at which somebody else is the leader. */
        private Message stolenTurn() {
            return propose(Block.of(node.height() + random.nextInt(2), node.finished().getLast().hash(), List.of()));
        }

        /** "Everybody wants to finish my block", with signatures that are all its own. */
        private Message forgedProof() {
            Block last = node.finished().getLast();
            Block mine = Block.of(last.height() + 1, last.hash(), List.of());
            String signature = keys.sign("FINISH " + mine.height() + " " + mine.hash());
            List<Ballot> ballots = IntStream.range(0, group.size())
                    .mapToObj(each -> new Ballot(Ballot.Kind.FINISH, mine.height(), mine.hash(), each, signature)).toList();
            return new Message.Show(new Proof(Ballot.Kind.FINISH, mine.height(), mine.hash(), ballots), Optional.of(mine));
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
                    send(i, nodes.get(i).tick(now).send());
                }
            }
            while (!letters.isEmpty()) {
                Letter letter = letters.remove();
                if (!asleep.contains(letter.to())) {
                    send(letter.to(), nodes.get(letter.to()).receive(now, letter.message()).send());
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
    void whoeverSaysTwoThingsIsNamed() {
        ToyKeys liar = new ToyKeys(Group.name(1));
        for (String hash : List.of("one", "other")) {
            tellAll(new Message.Cast(new Ballot(Ballot.Kind.VOTE, 1, hash, 1, liar.sign("VOTE 1 " + hash))));
        }
        Ballot notHis = new Ballot(Ballot.Kind.VOTE, 1, Ballot.SKIP, 2, liar.sign("VOTE 1 skip"));
        tellAll(new Message.Cast(notHis));
        letTimePass(10);
        for (Node node : nodes) {
            assertEquals(Set.of(1), node.liars().keySet());
            assertTrue(node.liars().get(1).stream().map(Ballot::hash).toList().containsAll(List.of("one", "other")));
        }
    }

    @Test
    void afterACrashAMachineDoesNotVoteAgain() {
        Block one = Block.of(1, Block.FIRST.hash(), List.of());
        Block other = Block.of(1, Block.FIRST.hash(), List.of(pay("mallory", "bob", 1, 1)));
        ToyKeys leader = new ToyKeys(Group.name(1));
        List<Message> disk = nodes.getFirst().receive(0, new Message.Propose(one, leader.sign("propose " + one.hash()), List.of())).remember();
        assertEquals(2, disk.size(), "the block and the vote");
        for (List<Message> remembered : List.of(disk, List.<Message>of())) {
            Node again = new Node(0, group, START, new ToyKeys(Group.name(0)), PATIENCE);
            again.recall(0, remembered);
            List<Send> sends = again.receive(0, new Message.Propose(other, leader.sign("propose " + other.hash()), List.of())).send();
            assertEquals(remembered.isEmpty() ? 1 : 0, sends.size(), "only a machine that forgot votes twice");
        }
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
import forgequorum.core.Node.Todo;
import forgequorum.core.Transfer;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Random;
import java.util.Set;
import java.util.TreeMap;
import java.util.function.Supplier;

/** A whole group with its network and its bad luck, in one thread and with its own time. The seed decides everything. */
final class Simulation {
    private static final long PATIENCE = 500;
    private static final long CALM = 15_000;
    private static final long END = 40_000;
    static final Ledger START = Ledger.start(Map.of("ada", 100L, "bob", 100L, "cleo", 100L, "mallory", 100L));

    /** An honest machine with a disk. While it's frozen, it neither hears nor says anything. */
    private static final class Honest implements Machine {
        private final Supplier<Node> maker;
        private final List<Message> disk = new ArrayList<>();
        private Node node;
        private long frozenUntil;

        Honest(Supplier<Node> maker) {
            this.maker = maker;
            this.node = maker.get();
        }

        private List<Send> carryOut(Todo todo) {
            disk.addAll(todo.remember());
            return todo.send();
        }

        /** The power goes: everything's gone except for the disk. */
        List<Send> crash(long now) {
            node = maker.get();
            return carryOut(node.recall(now, List.copyOf(disk)));
        }

        @Override
        public List<Send> receive(long now, int from, Message message) {
            return now < frozenUntil ? List.of() : carryOut(node.receive(now, message));
        }

        @Override
        public List<Send> tick(long now) {
            return now < frozenUntil ? List.of() : carryOut(node.tick(now));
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
    private final Set<Integer> bad = new HashSet<>();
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
        while (bad.size() < liars) {
            bad.add(random.nextInt(group.size()));
        }
        for (int i = 0; i < group.size(); i++) {
            int me = i;
            ToyKeys keys = new ToyKeys(Group.name(me));
            if (!bad.contains(i)) {
                Honest machine = new Honest(() -> new Node(me, group, START, keys, PATIENCE));
                honest.add(machine);
                machines.add(machine);
                continue;
            }
            Supplier<Node> maker = () -> new Node(me, group, START, keys, PATIENCE);
            Machine liar = switch (random.nextInt(5)) {
                case 0 -> new Liars.Silent();
                case 1 -> new Liars.Babbler(me, group, keys, random);
                case 2 -> new Liars.Thief(me, group, keys, maker.get(), random);
                default -> new Liars.TwoFaces(maker, group.size(), random);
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
        Honest unlucky = honest.get(random.nextInt(honest.size()));
        switch (random.nextInt(3)) {
            case 0 -> unlucky.frozenUntil = now + random.nextInt(5_000);
            case 1 -> cutOff = random.nextInt(group.size() + 1) - 1;
            default -> send(machines.indexOf(unlucky), unlucky.crash(now));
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

    /** Nobody honest may ever have another block at the same height, no coin may appear or disappear, and nobody honest may be called a liar. */
    private void check() {
        for (Honest machine : honest) {
            for (Block block : machine.node.finished()) {
                Block before = agreed.putIfAbsent(block.height(), block);
                if (before != null && !before.equals(block)) {
                    throw new AssertionError("two blocks at height " + block.height() + " (" + story + ")");
                }
                if (before == null && !block.transfers().stream().allMatch(each -> each.from().equals("mallory") || fromHonestPeople.contains(each))) {
                    throw new AssertionError("somebody's coins were taken at height " + block.height() + " (" + story + ")");
                }
            }
            if (machine.node.ledger().total() != START.total()) {
                throw new AssertionError("the coins don't add up (" + story + ")");
            }
            if (!bad.containsAll(machine.node.liars().keySet())) {
                throw new AssertionError("an honest machine looks like a liar: " + machine.node.liars() + " (" + story + ")");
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

## Self-check

**Q1.** Why did ten thousand worlds not notice that transfers weren't checked any more?

:::answer
None of the liars ever suggested a stolen transfer. A test can only find what somebody in it tries.
:::

**Q2.** Why does a machine that forgets its votes count as a liar?

:::answer
It may vote for something else after the crash. For the others, that's two signed statements that don't go together.
:::

**Q3.** Why is a silent machine never called a liar?

:::answer
Silence can have harmless reasons, and it proves nothing. Two contradicting signatures do.
:::

## Checkpoint

The rules hold, and you know how well that has been tested. But all of this still happens inside of one program. Next, it gets real: [four real servers](/tracks/java-full-scale/f4-5-real), with keys, disks and cables.

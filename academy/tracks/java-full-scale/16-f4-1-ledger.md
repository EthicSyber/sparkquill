---
title: "F4.1: A ledger nobody can bend"
group: "Level 4: Expert (forgequorum)"
summary: Coins, signatures and a chain of blocks that anybody can check alone, and the first look at a machine that tells everybody something else.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

Until now, there was one computer, and you trusted it. In this level you don't. **forgequorum** is a ledger, a book that says who has how many coins. It lies on several machines, because a single one can break. And some of these machines **lie**: they've been taken over, or their owners would like to be richer.

Still, all the honest ones must have the same book, for ever. This problem is known as the *Byzantine generals*, after a famous paper from 1982. By the end, you'll run four servers, take one over, and watch the other three name it and go on.

First we need a ledger that can't be bent unnoticed:

```text
$ java -jar target/forgequorum-1.0.0.jar
two blocks, all right:       65 for ada, 300 together
the same transfer once more: block 3 has a transfer that isn't possible
mallory signs for ada:       block 3: ada never signed this transfer
30 becomes 31:               block 1: ada never signed this transfer
an old block is replaced:    block 2 doesn't continue block 1
```

## What you'll learn

- Why "ask three and believe two" isn't enough
- Signatures for transfers, and what has to be in the signed text
- Blocks that hold each other in place
- Objects that never change, and why this level is full of them

## Break it: ask three, believe two

The obvious plan against one liar: keep three copies. Everybody asks everybody and believes what most say. Two honest ones always win against one liar, don't they?

Mallory has 100 coins and signs two transfers over 100, one to Ada and one to Bob. Only one of them can count. Machine 0 heard of the first one first, machine 1 of the second. Machine 2 belongs to Mallory:

```java
import java.util.*;

/** Three copies of the ledger. Each asks the two others, and believes the majority. Machine 2 lies. */
void main() {
    String[][] says = new String[3][3];     // says[from][to]
    for (int from = 0; from < 3; from++) {
        for (int to = 0; to < 3; to++) {
            says[from][to] = switch (from) {
                case 0 -> "mallory paid ada";
                case 1 -> "mallory paid bob";
                default -> to == 0 ? "mallory paid ada" : "mallory paid bob";
            };
        }
    }
    for (int me = 0; me < 2; me++) {
        Map<String, Integer> votes = new TreeMap<>();
        for (int from = 0; from < 3; from++) {
            votes.merge(says[from][me], 1, Integer::sum);
        }
        String winner = Collections.max(votes.entrySet(), Map.Entry.comparingByValue()).getKey();
        IO.println("machine " + me + " hears " + votes + " and writes down: " + winner);
    }
}
```

```text
$ java lab/NaiveCopies.java
machine 0 hears {mallory paid ada=2, mallory paid bob=1} and writes down: mallory paid ada
machine 1 hears {mallory paid ada=1, mallory paid bob=2} and writes down: mallory paid bob
```

Both honest machines did everything right. Each has a majority of two against one. And now Ada and Bob both believe that they have Mallory's 100 coins.

The liar didn't break any signature and didn't get into any other machine. It just **told each of them something else**. That's the whole difference between a machine that's broken and one that lies. A broken one says nothing. A liar has a different story for everybody.

No clever counting saves these three. With three machines and one liar, it can't be done at all. That's been proven, and in the next lesson a small program tries it out. We'll need four.

## The plan for this level

```text
core   Transfer  Ledger  Block  History     what's right (this lesson)
       Group  Ballot  Proof  Message  Node  how they agree (F4.2)
test   Simulation  Liars                    a world full of bad luck (F4.3, F4.4)
real   RealKeys  Journal  Wire  Server      keys, disk, network (F4.5)
app    Main
```

As always, `core` touches nothing outside. In this level, that pays off more than ever before.

## Step 1: a transfer

```java
package forgequorum.core;

/** "Give some of my coins to somebody", signed by the giver. The number makes sure that it counts only once. */
public record Transfer(String from, String to, long amount, int number, String signature) {
    static final String NAME = "[a-z]{1,20}";

    public Transfer {
        if (!from.matches(NAME) || !to.matches(NAME) || amount < 1 || number < 1 || !signature.matches("[A-Za-z0-9_-]{1,100}")) {
            throw new IllegalArgumentException("not a transfer");
        }
    }

    public static Transfer signed(String from, String to, long amount, int number, Keys keys) {
        return new Transfer(from, to, amount, number, keys.sign(text(from, to, amount, number)));
    }

    private static String text(String from, String to, long amount, int number) {
        return "transfer " + from + " " + to + " " + amount + " " + number;
    }

    boolean isGenuine(Keys keys) {
        return keys.isFrom(from, text(from, to, amount, number), signature);
    }

    @Override
    public String toString() {
        return text(from, to, amount, number) + " " + signature;
    }
}
```

Three decisions:

- **The giver signs everything that matters**: from, to, how much, and a number. What isn't in the signed text can be changed by anybody who passes it on.
- **The number** starts at 1 and goes up by one with each transfer of the same person. Without it, Bob could hand in Ada's signed transfer a second time, and a third time. The signature would be right each time. This is called a *replay*.
- **The text can be read in only one way.** Names have only small letters, so a name can never contain a space and move the border between two fields.

Who can sign? That's an interface again, because a simulator will later need signatures that are a thousand times faster:

```java
package forgequorum.core;

/** Signs with our own key, and checks what others have signed. */
public interface Keys {
    String sign(String text);

    /** True only if this person or machine has signed exactly this text. */
    boolean isFrom(String who, String text, String signature);
}
```

## Step 2: the real signatures

```java
package forgequorum.real;

import forgequorum.core.Keys;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.Signature;
import java.util.Base64;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

/** Ed25519 signatures. Everything signed starts with the name of the group, so it's worth nothing in another one. */
public final class RealKeys implements Keys {
    private static final int MAX_CHECKED = 50_000;

    private record Checked(String who, String text, String signature) {}

    private final String group;
    private final PrivateKey mine;
    private final Map<String, PublicKey> all;
    /** The same signature reaches us many times: on its own, and in the proofs of the others. Only good ones are kept. */
    private final Set<Checked> checked = Collections.newSetFromMap(Collections.synchronizedMap(new LinkedHashMap<>(16, 0.75f, true) {
        @Override
        protected boolean removeEldestEntry(Map.Entry<Checked, Boolean> eldest) {
            return size() > MAX_CHECKED;
        }
    }));

    public RealKeys(String group, PrivateKey mine, Map<String, PublicKey> all) {
        this.group = group;
        this.mine = mine;
        this.all = Map.copyOf(all);
    }

    private byte[] bytes(String text) {
        return (group + "\n" + text).getBytes(StandardCharsets.UTF_8);
    }

    @Override
    public String sign(String text) {
        try {
            Signature signature = Signature.getInstance("Ed25519");
            signature.initSign(mine);
            signature.update(bytes(text));
            return Base64.getUrlEncoder().withoutPadding().encodeToString(signature.sign());
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("can't sign", e);
        }
    }

    @Override
    public boolean isFrom(String who, String text, String signature) {
        PublicKey key = all.get(who);
        Checked check = new Checked(who, text, signature);
        if (key == null) {
            return false;
        }
        if (checked.contains(check)) {
            return true;
        }
        try {
            Signature verifier = Signature.getInstance("Ed25519");
            verifier.initVerify(key);
            verifier.update(bytes(text));
            boolean isGood = verifier.verify(Base64.getUrlDecoder().decode(signature));
            if (isGood) {
                checked.add(check);
            }
            return isGood;
        } catch (GeneralSecurityException | IllegalArgumentException e) {
            return false;       // not even the shape of a signature
        }
    }
}
```

Ed25519 comes with Java. You've used it for the passes in [F2.3](/tracks/java-full-scale/f2-3-sessions). New are two things:

- **The name of the group is in every signed text.** Say you try things out in a test group with the same keys. Without the name, somebody could take your generous test transfers and hand them in at the real one.
- **It remembers good signatures.** In the next lesson, the same signature arrives again and again, in one proof after the other. Checking costs a lot, looking it up nearly nothing. It remembers the whole question: who, which text, which signature. And it has a limit, because everything that a stranger can fill needs one.

`nonsenseIsJustNotASignature` is a test that you should have for each function of this kind. "Not a signature" and "not even base64" are the same answer: `false`. If one of them were an exception, a stranger could end your program with it.

## Step 3: the ledger

```java
package forgequorum.core;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/** Who has how much, and how many transfers each has made. It never changes: a transfer leads to a new one. */
public record Ledger(Map<String, Long> coins, Map<String, Integer> numbers) {
    public Ledger {
        coins = Map.copyOf(coins);
        numbers = Map.copyOf(numbers);
    }

    public static Ledger start(Map<String, Long> coins) {
        return new Ledger(coins, Map.of());
    }

    /** Empty if this can't be done now: too few coins, an unknown name, or not the next number. */
    public Optional<Ledger> with(Transfer transfer) {
        long has = coins.getOrDefault(transfer.from(), 0L);
        boolean isNext = numbers.getOrDefault(transfer.from(), 0) + 1 == transfer.number();
        if (!isNext || has < transfer.amount() || !coins.containsKey(transfer.to()) || transfer.from().equals(transfer.to())) {
            return Optional.empty();
        }
        Map<String, Long> after = new HashMap<>(coins);
        after.merge(transfer.from(), -transfer.amount(), Long::sum);
        after.merge(transfer.to(), transfer.amount(), Long::sum);
        Map<String, Integer> next = new HashMap<>(numbers);
        next.put(transfer.from(), transfer.number());
        return Optional.of(new Ledger(after, next));
    }

    /** All of them in this order, or nothing. */
    public Optional<Ledger> withAll(List<Transfer> transfers) {
        Optional<Ledger> ledger = Optional.of(this);
        for (Transfer transfer : transfers) {
            ledger = ledger.flatMap(before -> before.with(transfer));
        }
        return ledger;
    }

    public long total() {
        return coins.values().stream().mapToLong(Long::longValue).sum();
    }
}
```

A `Ledger` **never changes**. `with` gives you a new one, or nothing if the transfer isn't possible. In F4.2, a machine will ask all the time: "What would we have if this block came next?" It may ask about three different blocks and use none of them. With an object that changes, you'd have to undo it each time, and one day you'd forget.

`withAll` is all or nothing, by the same means. Nothing has to be rolled back, since nothing was changed.

## Step 4: blocks

```java
package forgequorum.core;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.stream.Collectors;

/** A page of the ledger. It names the page before it by its hash, so nobody can change an old one unnoticed. */
public record Block(int height, String parent, List<Transfer> transfers, String hash) {
    static final int MAX_TRANSFERS = 100;
    public static final Block FIRST = of(0, "nothing", List.of());

    public Block {
        transfers = List.copyOf(transfers);
        if (transfers.size() > MAX_TRANSFERS || !hash.equals(hash(height, parent, transfers))) {
            throw new IllegalArgumentException("not a block");
        }
    }

    public static Block of(int height, String parent, List<Transfer> transfers) {
        return new Block(height, parent, transfers, hash(height, parent, transfers));
    }

    private static String hash(int height, String parent, List<Transfer> transfers) {
        String text = height + "\n" + parent + "\n" + transfers.stream().map(Transfer::toString).collect(Collectors.joining("\n"));
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("every Java has SHA-256", e);
        }
    }
}
```

A block is a page of the book. It contains the **hash** of the page before it. That page contains the hash of the one before, and so on. So the last hash stands for the whole book. If somebody changes one coin on the first page, all later hashes are different.

Look at the constructor: it computes the hash again and compares. There's no `Block` object with a wrong hash, not even for a moment. You don't have to remember to check it, because you can't get hold of one that wasn't checked.

## Step 5: checking alone

```java
package forgequorum.core;

/** How far somebody has checked the blocks, from the first one on. It believes nothing that it can't check itself. */
public record History(Ledger ledger, Block last) {
    public static History start(Ledger ledger) {
        return new History(ledger, Block.FIRST);
    }

    /** With one more block. Throws an IllegalArgumentException if this one can't come next. */
    public History with(Block block, Keys keys) {
        if (block.height() <= last.height() || !block.parent().equals(last.hash())) {
            throw new IllegalArgumentException("block " + block.height() + " doesn't continue block " + last.height());
        }
        for (Transfer transfer : block.transfers()) {
            if (!transfer.isGenuine(keys)) {
                throw new IllegalArgumentException("block " + block.height() + ": " + transfer.from() + " never signed this transfer");
            }
        }
        Ledger after = ledger.withAll(block.transfers())
                .orElseThrow(() -> new IllegalArgumentException("block " + block.height() + " has a transfer that isn't possible"));
        return new History(after, block);
    }
}
```

This little class is what everything is about. Give it the blocks, and it tells you who has how much. It asks nobody. Every signature, every sum and every hash is checked right here. In F4.5, a customer runs exactly this code against the answer of a machine that they don't trust.

So what's left for a liar to do? It can't invent transfers, and it can't change them. But it can show a **different book** that's also correct, like the two with Mallory's 100 coins. Both of them pass every check here. Which of two correct books counts can't be found out by checking. The machines have to agree on it.

```text
$ mvn test
[INFO] Tests run: 12, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** Leave the number out of the signed text, but keep it in the record. What can Bob do now?

:::solution
He takes Ada's old transfer, puts the next number in and hands it in again. The signature still fits, since it says nothing about the number. The rule: everything that decides something has to be signed.
:::

**2.** Why does `Ledger` refuse a transfer to oneself? No coins would get lost.

:::solution
It would be harmless here, because `with` changes one map step by step. But look at this version, which many people write first:

```java
long fromAfter = coins.get(from) - amount;
long toAfter = coins.get(to) + amount;
after.put(from, fromAfter);
after.put(to, toAfter);
```

If `from` and `to` are the same, the second `put` wins, and the coins have been doubled. Real money has been made this way. A case that nobody needs is best forbidden.
:::

**3.** Can the sum of all coins get too large for a `long`?

:::answer
Not through transfers, because they never change the sum. Only the start could be too large, and that's written by the people who found the group. Everything a stranger sends is safe.
:::

## The files

Make a new Maven project named `forgequorum`, with the `pom.xml` below.

:::solution .gitignore
```text
target/
lab/
```
:::

:::solution pom.xml
```xml
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.example</groupId>
  <artifactId>forgequorum</artifactId>
  <version>1.0.0</version>

  <properties>
    <maven.compiler.release>25</maven.compiler.release>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
  </properties>

  <dependencies>
    <dependency>
      <groupId>org.junit.jupiter</groupId>
      <artifactId>junit-jupiter</artifactId>
      <version>6.1.3</version>
      <scope>test</scope>
    </dependency>
  </dependencies>

  <build>
    <plugins>
      <plugin>
        <artifactId>maven-compiler-plugin</artifactId>
        <version>3.16.0</version>
        <configuration>
          <compilerArgs>
            <arg>-Xlint:all</arg>
            <arg>-Werror</arg>
          </compilerArgs>
        </configuration>
      </plugin>
      <plugin>
        <artifactId>maven-surefire-plugin</artifactId>
        <version>3.7.0</version>
      </plugin>
      <plugin>
        <artifactId>maven-jar-plugin</artifactId>
        <version>3.5.1</version>
        <configuration>
          <archive>
            <manifest>
              <mainClass>forgequorum.app.Main</mainClass>
            </manifest>
          </archive>
        </configuration>
      </plugin>
    </plugins>
  </build>
</project>
```
:::

:::solution src/main/java/forgequorum/app/Main.java
```java
package forgequorum.app;

import forgequorum.core.Block;
import forgequorum.core.History;
import forgequorum.core.Ledger;
import forgequorum.core.Transfer;
import forgequorum.real.RealKeys;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.PublicKey;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Shows what the ledger notices. In the last lesson, the real commands take its place. */
public final class Main {
    private Main() {}

    public static void main(String[] args) throws GeneralSecurityException {
        Map<String, KeyPair> pairs = new HashMap<>();
        Map<String, PublicKey> open = new HashMap<>();
        for (String name : List.of("ada", "bob", "mallory")) {
            pairs.put(name, KeyPairGenerator.getInstance("Ed25519").generateKeyPair());
            open.put(name, pairs.get(name).getPublic());
        }
        RealKeys ada = new RealKeys("demo", pairs.get("ada").getPrivate(), open);
        RealKeys mallory = new RealKeys("demo", pairs.get("mallory").getPrivate(), open);
        Ledger start = Ledger.start(Map.of("ada", 100L, "bob", 100L, "mallory", 100L));

        Transfer first = Transfer.signed("ada", "bob", 30, 1, ada);
        Block one = Block.of(1, Block.FIRST.hash(), List.of(first));
        Block two = Block.of(2, one.hash(), List.of(Transfer.signed("ada", "mallory", 5, 2, ada)));
        History history = History.start(start).with(one, ada).with(two, ada);
        IO.println("two blocks, all right:       " + history.ledger().coins().get("ada") + " for ada, " + history.ledger().total() + " together");

        tell("the same transfer once more", history, Block.of(3, two.hash(), List.of(first)), ada);
        tell("mallory signs for ada", history, Block.of(3, two.hash(), List.of(Transfer.signed("ada", "mallory", 50, 3, mallory))), ada);
        Transfer more = new Transfer("ada", "bob", 31, 1, first.signature());
        tell("30 becomes 31", History.start(start), Block.of(1, Block.FIRST.hash(), List.of(more)), ada);
        Block other = Block.of(1, Block.FIRST.hash(), List.of(Transfer.signed("ada", "bob", 3, 1, ada)));
        tell("an old block is replaced", History.start(start).with(other, ada), two, ada);
    }

    private static void tell(String what, History history, Block block, RealKeys keys) {
        try {
            history.with(block, keys);
            IO.println(what + ": nobody noticed!");
        } catch (IllegalArgumentException e) {
            IO.println("%-28s ".formatted(what + ":") + e.getMessage());
        }
    }
}
```
:::

:::solution src/main/java/forgequorum/core/Block.java
```java
package forgequorum.core;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.stream.Collectors;

/** A page of the ledger. It names the page before it by its hash, so nobody can change an old one unnoticed. */
public record Block(int height, String parent, List<Transfer> transfers, String hash) {
    static final int MAX_TRANSFERS = 100;
    public static final Block FIRST = of(0, "nothing", List.of());

    public Block {
        transfers = List.copyOf(transfers);
        if (transfers.size() > MAX_TRANSFERS || !hash.equals(hash(height, parent, transfers))) {
            throw new IllegalArgumentException("not a block");
        }
    }

    public static Block of(int height, String parent, List<Transfer> transfers) {
        return new Block(height, parent, transfers, hash(height, parent, transfers));
    }

    private static String hash(int height, String parent, List<Transfer> transfers) {
        String text = height + "\n" + parent + "\n" + transfers.stream().map(Transfer::toString).collect(Collectors.joining("\n"));
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("every Java has SHA-256", e);
        }
    }
}
```
:::

:::solution src/main/java/forgequorum/core/History.java
```java
package forgequorum.core;

/** How far somebody has checked the blocks, from the first one on. It believes nothing that it can't check itself. */
public record History(Ledger ledger, Block last) {
    public static History start(Ledger ledger) {
        return new History(ledger, Block.FIRST);
    }

    /** With one more block. Throws an IllegalArgumentException if this one can't come next. */
    public History with(Block block, Keys keys) {
        if (block.height() <= last.height() || !block.parent().equals(last.hash())) {
            throw new IllegalArgumentException("block " + block.height() + " doesn't continue block " + last.height());
        }
        for (Transfer transfer : block.transfers()) {
            if (!transfer.isGenuine(keys)) {
                throw new IllegalArgumentException("block " + block.height() + ": " + transfer.from() + " never signed this transfer");
            }
        }
        Ledger after = ledger.withAll(block.transfers())
                .orElseThrow(() -> new IllegalArgumentException("block " + block.height() + " has a transfer that isn't possible"));
        return new History(after, block);
    }
}
```
:::

:::solution src/main/java/forgequorum/core/Keys.java
```java
package forgequorum.core;

/** Signs with our own key, and checks what others have signed. */
public interface Keys {
    String sign(String text);

    /** True only if this person or machine has signed exactly this text. */
    boolean isFrom(String who, String text, String signature);
}
```
:::

:::solution src/main/java/forgequorum/core/Ledger.java
```java
package forgequorum.core;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/** Who has how much, and how many transfers each has made. It never changes: a transfer leads to a new one. */
public record Ledger(Map<String, Long> coins, Map<String, Integer> numbers) {
    public Ledger {
        coins = Map.copyOf(coins);
        numbers = Map.copyOf(numbers);
    }

    public static Ledger start(Map<String, Long> coins) {
        return new Ledger(coins, Map.of());
    }

    /** Empty if this can't be done now: too few coins, an unknown name, or not the next number. */
    public Optional<Ledger> with(Transfer transfer) {
        long has = coins.getOrDefault(transfer.from(), 0L);
        boolean isNext = numbers.getOrDefault(transfer.from(), 0) + 1 == transfer.number();
        if (!isNext || has < transfer.amount() || !coins.containsKey(transfer.to()) || transfer.from().equals(transfer.to())) {
            return Optional.empty();
        }
        Map<String, Long> after = new HashMap<>(coins);
        after.merge(transfer.from(), -transfer.amount(), Long::sum);
        after.merge(transfer.to(), transfer.amount(), Long::sum);
        Map<String, Integer> next = new HashMap<>(numbers);
        next.put(transfer.from(), transfer.number());
        return Optional.of(new Ledger(after, next));
    }

    /** All of them in this order, or nothing. */
    public Optional<Ledger> withAll(List<Transfer> transfers) {
        Optional<Ledger> ledger = Optional.of(this);
        for (Transfer transfer : transfers) {
            ledger = ledger.flatMap(before -> before.with(transfer));
        }
        return ledger;
    }

    public long total() {
        return coins.values().stream().mapToLong(Long::longValue).sum();
    }
}
```
:::

:::solution src/main/java/forgequorum/core/Transfer.java
```java
package forgequorum.core;

/** "Give some of my coins to somebody", signed by the giver. The number makes sure that it counts only once. */
public record Transfer(String from, String to, long amount, int number, String signature) {
    static final String NAME = "[a-z]{1,20}";

    public Transfer {
        if (!from.matches(NAME) || !to.matches(NAME) || amount < 1 || number < 1 || !signature.matches("[A-Za-z0-9_-]{1,100}")) {
            throw new IllegalArgumentException("not a transfer");
        }
    }

    public static Transfer signed(String from, String to, long amount, int number, Keys keys) {
        return new Transfer(from, to, amount, number, keys.sign(text(from, to, amount, number)));
    }

    private static String text(String from, String to, long amount, int number) {
        return "transfer " + from + " " + to + " " + amount + " " + number;
    }

    boolean isGenuine(Keys keys) {
        return keys.isFrom(from, text(from, to, amount, number), signature);
    }

    @Override
    public String toString() {
        return text(from, to, amount, number) + " " + signature;
    }
}
```
:::

:::solution src/main/java/forgequorum/real/RealKeys.java
```java
package forgequorum.real;

import forgequorum.core.Keys;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.Signature;
import java.util.Base64;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

/** Ed25519 signatures. Everything signed starts with the name of the group, so it's worth nothing in another one. */
public final class RealKeys implements Keys {
    private static final int MAX_CHECKED = 50_000;

    private record Checked(String who, String text, String signature) {}

    private final String group;
    private final PrivateKey mine;
    private final Map<String, PublicKey> all;
    /** The same signature reaches us many times: on its own, and in the proofs of the others. Only good ones are kept. */
    private final Set<Checked> checked = Collections.newSetFromMap(Collections.synchronizedMap(new LinkedHashMap<>(16, 0.75f, true) {
        @Override
        protected boolean removeEldestEntry(Map.Entry<Checked, Boolean> eldest) {
            return size() > MAX_CHECKED;
        }
    }));

    public RealKeys(String group, PrivateKey mine, Map<String, PublicKey> all) {
        this.group = group;
        this.mine = mine;
        this.all = Map.copyOf(all);
    }

    private byte[] bytes(String text) {
        return (group + "\n" + text).getBytes(StandardCharsets.UTF_8);
    }

    @Override
    public String sign(String text) {
        try {
            Signature signature = Signature.getInstance("Ed25519");
            signature.initSign(mine);
            signature.update(bytes(text));
            return Base64.getUrlEncoder().withoutPadding().encodeToString(signature.sign());
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("can't sign", e);
        }
    }

    @Override
    public boolean isFrom(String who, String text, String signature) {
        PublicKey key = all.get(who);
        Checked check = new Checked(who, text, signature);
        if (key == null) {
            return false;
        }
        if (checked.contains(check)) {
            return true;
        }
        try {
            Signature verifier = Signature.getInstance("Ed25519");
            verifier.initVerify(key);
            verifier.update(bytes(text));
            boolean isGood = verifier.verify(Base64.getUrlDecoder().decode(signature));
            if (isGood) {
                checked.add(check);
            }
            return isGood;
        } catch (GeneralSecurityException | IllegalArgumentException e) {
            return false;       // not even the shape of a signature
        }
    }
}
```
:::

:::solution src/test/java/forgequorum/HistoryTest.java
```java
package forgequorum;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import forgequorum.core.Block;
import forgequorum.core.History;
import forgequorum.core.Keys;
import forgequorum.core.Ledger;
import forgequorum.core.Transfer;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class HistoryTest {
    /** A signature that's easy to read: who signed, and nothing else. */
    private static final Keys KEYS = new Keys() {
        @Override
        public String sign(String text) {
            return "ada";
        }

        @Override
        public boolean isFrom(String who, String text, String signature) {
            return who.equals(signature);
        }
    };

    private final Ledger start = Ledger.start(Map.of("ada", 100L, "bob", 100L));
    private final History history = History.start(start);

    private static Block block(int height, Block parent, Transfer... transfers) {
        return Block.of(height, parent.hash(), List.of(transfers));
    }

    private void refuses(History history, Block block, String why) {
        IllegalArgumentException e = assertThrows(IllegalArgumentException.class, () -> history.with(block, KEYS));
        assertTrue(e.getMessage().contains(why), e.getMessage());
    }

    @Test
    void goodBlocksAreAddedAndHeightsMayBeMissing() {
        Block one = block(1, Block.FIRST, new Transfer("ada", "bob", 10, 1, "ada"));
        Block four = block(4, one, new Transfer("bob", "ada", 1, 1, "bob"));
        assertEquals(Map.of("ada", 91L, "bob", 109L), history.with(one, KEYS).with(four, KEYS).ledger().coins());
    }

    @Test
    void badBlocksAreNot() {
        Block one = block(1, Block.FIRST);
        refuses(history, block(1, one), "doesn't continue");
        refuses(history.with(one, KEYS), block(1, one), "doesn't continue");
        refuses(history, block(1, Block.FIRST, new Transfer("ada", "bob", 10, 1, "bob")), "never signed");
        refuses(history, block(1, Block.FIRST, new Transfer("ada", "bob", 101, 1, "ada")), "isn't possible");
    }

    @Test
    void theHashIsNeverBelieved() {
        assertThrows(IllegalArgumentException.class, () -> new Block(1, Block.FIRST.hash(), List.of(), Block.FIRST.hash()));
    }

    @Test
    void aBlockHasALimit() {
        List<Transfer> many = new ArrayList<>();
        for (int i = 1; i <= 101; i++) {
            many.add(new Transfer("ada", "bob", 1, i, "ada"));
        }
        assertThrows(IllegalArgumentException.class, () -> Block.of(1, Block.FIRST.hash(), many));
        assertEquals(100, Block.of(1, Block.FIRST.hash(), many.subList(0, 100)).transfers().size());
    }
}
```
:::

:::solution src/test/java/forgequorum/LedgerTest.java
```java
package forgequorum;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import forgequorum.core.Ledger;
import forgequorum.core.Transfer;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Random;
import org.junit.jupiter.api.Test;

class LedgerTest {
    private static final Ledger START = Ledger.start(Map.of("ada", 100L, "bob", 100L));

    private static Transfer pay(String from, String to, long amount, int number) {
        return new Transfer(from, to, amount, number, "x");
    }

    @Test
    void coinsMoveAndNoneGetsLost() {
        Ledger after = START.with(pay("ada", "bob", 30, 1)).orElseThrow();
        assertEquals(Map.of("ada", 70L, "bob", 130L), after.coins());
        assertEquals(Map.of("ada", 100L, "bob", 100L), START.coins(), "the old one stays as it was");
    }

    @Test
    void whatIsNotPossibleChangesNothing() {
        assertTrue(START.with(pay("ada", "bob", 101, 1)).isEmpty(), "too much");
        assertTrue(START.with(pay("ada", "bob", 1, 2)).isEmpty(), "number 1 is missing");
        assertTrue(START.with(pay("ada", "eve", 1, 1)).isEmpty(), "nobody knows eve");
        assertTrue(START.with(pay("eve", "ada", 1, 1)).isEmpty(), "nobody knows eve");
        assertTrue(START.with(pay("ada", "ada", 1, 1)).isEmpty(), "to herself");
        Ledger once = START.with(pay("ada", "bob", 1, 1)).orElseThrow();
        assertTrue(once.with(pay("ada", "bob", 1, 1)).isEmpty(), "the same one twice");
    }

    @Test
    void allOrNothing() {
        assertEquals(Optional.empty(), START.withAll(List.of(pay("ada", "bob", 100, 1), pay("ada", "bob", 1, 2))));
    }

    @Test
    void strangeTransfersCannotEvenBeWritten() {
        assertThrows(IllegalArgumentException.class, () -> pay("ada", "bob", -5, 1));
        assertThrows(IllegalArgumentException.class, () -> pay("ada", "bob", 0, 1));
        assertThrows(IllegalArgumentException.class, () -> pay("ada bob", "bob", 1, 1));
        assertThrows(IllegalArgumentException.class, () -> new Transfer("ada", "bob", 1, 1, "x\ntransfer bob ada 1 1 x"));
    }

    @Test
    void afterTenThousandRandomTransfersTheSumIsStillRight() {
        Random random = new Random(1);
        Ledger ledger = START;
        int done = 0;
        for (int i = 0; i < 10_000; i++) {
            String from = random.nextBoolean() ? "ada" : "bob";
            int number = ledger.numbers().getOrDefault(from, 0) + 1 - random.nextInt(2);
            Optional<Ledger> after = ledger.with(new Transfer(from, from.equals("ada") ? "bob" : "ada", 1 + random.nextInt(150), Math.max(1, number), "x"));
            done += after.isPresent() ? 1 : 0;
            ledger = after.orElse(ledger);
            assertEquals(200, ledger.total());
            assertTrue(ledger.coins().values().stream().allMatch(coins -> coins >= 0));
        }
        assertTrue(done > 1_000, "only " + done + " were possible");
    }
}
```
:::

:::solution src/test/java/forgequorum/RealKeysTest.java
```java
package forgequorum;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import forgequorum.real.RealKeys;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.PublicKey;
import java.util.Map;
import org.junit.jupiter.api.Test;

class RealKeysTest {
    private final KeyPair ada = newPair();
    private final KeyPair bob = newPair();
    private final Map<String, PublicKey> all = Map.of("ada", ada.getPublic(), "bob", bob.getPublic());
    private final RealKeys keys = new RealKeys("group one", ada.getPrivate(), all);

    private static KeyPair newPair() {
        try {
            return KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
        } catch (GeneralSecurityException e) {
            throw new AssertionError(e);
        }
    }

    @Test
    void aSignatureIsGoodForOneTextOfOnePersonInOneGroup() {
        String signature = keys.sign("hello");
        for (int i = 0; i < 2; i++) {       // the second time, the answer comes from memory
            assertTrue(keys.isFrom("ada", "hello", signature));
            assertFalse(keys.isFrom("ada", "hello!", signature));
            assertFalse(keys.isFrom("bob", "hello", signature));
            assertFalse(keys.isFrom("eve", "hello", signature));
            assertFalse(new RealKeys("group two", ada.getPrivate(), all).isFrom("ada", "hello", signature));
        }
    }

    @Test
    void nonsenseIsJustNotASignature() {
        for (String nonsense : new String[] {"", "x", "%%%", "ä", "A".repeat(86), "A".repeat(10_000)}) {
            assertFalse(keys.isFrom("ada", "hello", nonsense), nonsense);
        }
    }

    @Test
    void aTransferFitsIntoItsOwnRules() {
        assertEquals(86, keys.sign("hello").length());
    }
}
```
:::

## Self-check

**Q1.** What can a lying machine do that a broken one can't?

:::answer
Tell each of the others something different. A broken machine is silent, and everybody sees the same silence.
:::

**Q2.** Why does each transfer have a number inside the signed text?

:::answer
Without it, a signed transfer could be handed in again and again. With it, each one counts once.
:::

**Q3.** `History` checks everything. Why do the machines still have to agree on something?

:::answer
There can be two books that are both correct, for example with two different transfers of the same coins. Which one counts can't be computed. It has to be decided.
:::

## Checkpoint

You have a book that nobody can bend, and a problem that no check can solve. Next: [three of four](/tracks/java-full-scale/f4-2-votes).

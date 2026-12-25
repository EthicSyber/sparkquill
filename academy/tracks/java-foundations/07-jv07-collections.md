---
title: "JV7: Collections with a limit"
group: "Part 2: Real tools"
summary: Lists, sets and maps, sorting, and a counter that a stranger can fill until the program runs out of memory.
decks: [java]
---
## What you'll build

`gatewatch`, which counts failed logins and shows the names that deserve a closer look:

```text
$ java Gatewatch.java
root     3 failures
admin    2 failures
Not counted: 1
```

## What you'll learn

- `List`, `Set` and `Map`, and when to use which
- What `<String>` means
- Sort by any rule
- Collections nobody can change
- **Secure habit 8:** put a limit on everything that grows

## Three collections

An array has a fixed size. A **collection** grows as you add to it. Three of them do nearly all the work:

| Collection | Is | Ask it |
|---|---|---|
| `List` | values in order, repeats allowed | what is at position 3? |
| `Set` | each value at most once | is this one in there? |
| `Map` | keys, each with a value | what belongs to this key? |

### List

```java
List<String> names = new ArrayList<>();
names.add("ada");
names.add("bob");
names.add("ada");
IO.println(names);
IO.println(names.get(1) + ", " + names.size());
names.remove("ada");
IO.println(names);
```

```text
[ada, bob, ada]
bob, 3
[bob, ada]
```

`List<String>` is a list that holds only strings. The compiler refuses to add anything else. `List` is an **interface**: it says what a list can do. `ArrayList` is a class that does it. Use the interface as the type of your variables, so you can choose another class later.

`remove("ada")` took out only the first one.

### Set

```java
Set<String> allowed = new HashSet<>();
allowed.add("ada");
allowed.add("ada");
IO.println(allowed.size());
IO.println(allowed.contains("bob"));
```

```text
1
false
```

A set finds a value about equally fast whether it holds ten or ten million. That makes it the right place for a list of who is allowed. A `HashSet` keeps no order. Use `LinkedHashSet` for the order in which you added, or `TreeSet` for a sorted one.

### Map

```java
Map<String, Integer> stock = new HashMap<>();
stock.put("mug", 12);
stock.put("lamp", 3);
stock.put("mug", 11);
IO.println(stock.get("mug"));
IO.println(stock.get("chair"));
IO.println(stock.getOrDefault("chair", 0));
```

```text
11
null
0
```

A second `put` with the same key replaces the value. `get` hands you `null` for an unknown key, so prefer `getOrDefault`. Collections can't hold an `int`, only objects. `Integer` is an `int` in a box, and Java packs and unpacks it for you.

> [!PITFALL]
> `int n = stock.get("chair");` compiles, and then stops the program: Java tries to unpack `null`.

Counting is so common that maps have a method for it:

```java
Map<String, Integer> counts = new TreeMap<>();
for (String word : "to be or not to be".split(" ")) {
    counts.merge(word, 1, Integer::sum);
}
IO.println(counts);
```

```text
{be=2, not=1, or=1, to=2}
```

`merge` reads: put 1 if the word is new, otherwise combine the old value and 1 with `Integer::sum`. The `::` hands over a method without calling it. You'll see much more of this in JV11.

> [!NOTE]
> Sets and maps find things through `equals` and `hashCode`. Strings, numbers, enums and records have good ones. A class of your own doesn't until you write both, so use a record as a key.

## Lists nobody can change

`List.of(...)` makes a list that refuses changes. `List.copyOf(other)` makes such a copy of an existing one:

```java
void main() {
    List<String> admins = List.of("ada", "grace");
    IO.println(admins.contains("ada"));
    admins.add("mallory");
}
```

```text
true
Exception in thread "main" java.lang.UnsupportedOperationException
	at java.base/java.util.ImmutableCollections.uoe(ImmutableCollections.java:159)
	at java.base/java.util.ImmutableCollections$AbstractImmutableCollection.add(ImmutableCollections.java:164)
	at Main.main(Main.java:4)
```

Use them wherever you'd have used `clone()` in JV5: when a list goes into an object, and when it comes out.

## Break it: a million names

This is the heart of many login pages. It counts failures for each name, so that it can slow down whoever fails too often. A stranger picks the names:

```java
void main() {
    Map<String, Integer> failures = new HashMap<>();
    for (int i = 0; ; i++) {
        String name = "nobody" + i;                 // the attacker makes up a new name each time
        failures.merge(name, 1, Integer::sum);
        if (i % 100_000 == 0) {
            IO.println(failures.size() + " names");
        }
    }
}
```

Give the program 32 MB of memory, so you don't have to wait:

```text
$ java -Xmx32m Flood.java 2>&1 | head -4
1 names
100001 names
200001 names
Exception in thread "main" java.lang.OutOfMemoryError: Java heap space
```

The protection against guessing became the way to bring the service down. No password was needed, and no name had to exist. A bigger machine only takes a little longer. This is a **denial of service** attack, and the cause is always the same: a collection grows with what strangers send, and nothing says stop.

## Secure habit 8: put a limit on everything that grows

> [!TIP]
> For every list, map, file and queue that is filled from outside, decide how large it may get, and what happens then. Write both into the code.

"What happens then" matters as much as the number. You can refuse new entries, throw out the oldest, or stop. But never drop something silently: count it, so that somebody notices.

## Build gatewatch

```java
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Counts failed logins per name, for a limited number of names. */
public class FailureCounter {
    public record Entry(String name, int failures) {}

    private final int maxNames;
    private final Map<String, Integer> counts = new HashMap<>();
    private long notCounted = 0;

    public FailureCounter(int maxNames) {
        if (maxNames < 1) {
            throw new IllegalArgumentException("maxNames must be at least 1");
        }
        this.maxNames = maxNames;
    }

    public void add(String name) {
        if (!name.matches("[a-z][a-z0-9_-]{2,19}")) {
            notCounted++;
        } else if (counts.containsKey(name) || counts.size() < maxNames) {
            counts.merge(name, 1, Integer::sum);
        } else {
            notCounted++;
        }
    }

    /** The names with at least this many failures, the most failures first. */
    public List<Entry> suspicious(int atLeast) {
        List<Entry> found = new ArrayList<>();
        for (Map.Entry<String, Integer> e : counts.entrySet()) {
            if (e.getValue() >= atLeast) {
                found.add(new Entry(e.getKey(), e.getValue()));
            }
        }
        found.sort(Comparator.comparingInt(Entry::failures).reversed().thenComparing(Entry::name));
        return List.copyOf(found);
    }

    public int names() {
        return counts.size();
    }

    public long notCounted() {
        return notCounted;
    }
}
```

- **`add`** takes three roads. A name that can't be a user name is only counted. A name that is known, or for which there's room, goes into the map. Everything else is counted as not counted. So the map can never have more than `maxNames` entries.
- **`Map.Entry`** is one key with its value. `entrySet()` hands you all of them.
- **`sort`** takes a **comparator**, a rule for which comes first. Read it aloud: compare by failures, reversed, then by name. The second rule makes the order the same every time, even when two names are level.
- **`List.copyOf`** gives the caller a list that can't be changed.

```java
void main() {
    FailureCounter counter = new FailureCounter(1_000);
    List<String> failed = List.of("ada", "root", "bob", "root", "admin", "root", "admin", "Robert'); --");
    for (String name : failed) {
        counter.add(name);
    }
    for (FailureCounter.Entry e : counter.suspicious(2)) {
        IO.println("%-8s %d failures".formatted(e.name(), e.failures()));
    }
    IO.println("Not counted: " + counter.notCounted());
}
```

`%-8s` fills the text up to 8 places, so that the columns line up.

## Check it

```java
void check(boolean ok, String what) {
    IO.println((ok ? "ok    " : "WRONG ") + what);
}

void main() {
    FailureCounter counter = new FailureCounter(100);
    counter.add("root");
    for (int i = 0; i < 1_000_000; i++) {
        counter.add("nobody" + i);
    }
    counter.add("root");

    check(counter.names() == 100, "a flood of names stops at the limit");
    check(counter.notCounted() == 999_901, "and the rest is reported");
    check(counter.suspicious(2).equals(List.of(new FailureCounter.Entry("root", 2))), "known names still count");
    check(counter.suspicious(3).isEmpty(), "nobody has three");
}
```

```text
$ java -Xmx32m CounterCheck.java
ok    a flood of names stops at the limit
ok    and the rest is reported
ok    known names still count
ok    nobody has three
```

A million made-up names, in the same 32 MB, and `root` is still counted.

> [!NOTE]
> The limit has a price. Once it's reached, a new name isn't counted any more, so an attacker could fill the counter first and guess afterwards. A real login page therefore also counts by network address, clears old entries after some minutes, and raises an alarm when `notCounted` climbs.

## Practice

**1.** Two lists hold who has a badge and who left the company. Print everyone who left but still has a badge, sorted.

:::hint
Sets have `retainAll`, which keeps only what is in the other collection too.
:::

:::solution
```java
Set<String> badges = Set.of("ada", "bob", "linus", "grace");
Set<String> left = Set.of("linus", "bob", "ken");
Set<String> problem = new TreeSet<>(badges);
problem.retainAll(left);
IO.println(problem);
```

```text
[bob, linus]
```

`new TreeSet<>(badges)` makes a copy, so `badges` stays as it is. Every company should run this one regularly.
:::

**2.** This stops with an exception. Why? Repair it.

```java
List<Integer> ports = new ArrayList<>(List.of(22, 23, 80));
for (int port : ports) {
    if (port == 22) {
        ports.remove(Integer.valueOf(port));
    }
}
```

:::solution
You may not change a list while a `for` walks through it. Java notices and throws a `ConcurrentModificationException`. `removeIf` does it safely:

```java
List<Integer> ports = new ArrayList<>(List.of(22, 23, 80));
ports.removeIf(port -> port == 22);
IO.println(ports);
```

```text
[23, 80]
```

`port -> port == 22` is a small method without a name: it takes a port and answers true or false. More in JV11.
:::

**3.** Write a history that keeps only the last 3 entries.

:::hint
`ArrayDeque` can add at one end and remove at the other.
:::

:::solution
```java
Deque<String> last = new ArrayDeque<>();
for (String page : List.of("home", "shop", "mug", "cart", "pay")) {
    if (last.size() == 3) {
        last.removeFirst();
    }
    last.addLast(page);
}
IO.println(last);
```

```text
[mug, cart, pay]
```
:::

## Quick reference

| Task | How |
|---|---|
| New list, set, map | `new ArrayList<>()`, `new HashSet<>()`, `new HashMap<>()` |
| Can't be changed | `List.of(...)`, `List.copyOf(list)`, also for `Set` and `Map` |
| Is it in there? | `set.contains(x)`, `map.containsKey(k)` |
| Value or a default | `map.getOrDefault(k, 0)` |
| Count | `map.merge(k, 1, Integer::sum)` |
| Go through a map | `for (var e : map.entrySet())` |
| Remove some | `list.removeIf(x -> ...)` |
| Sort by a rule | `list.sort(Comparator.comparing(Person::name))` |

## Self-check

**Q1.** You check thousands of times whether a name is allowed. List or set?

:::answer
A set. A list looks at its values one after another, while a hash set goes straight to the right place.
:::

**Q2.** Why isn't more memory the answer to the flood of names?

:::answer
The attacker sends names for free, and nothing stops the map from growing. More memory only moves the moment of the crash. A limit removes it.
:::

**Q3.** Why does `suspicious` return `List.copyOf(found)`?

:::answer
So that the caller gets a list that can't be changed. Nobody can add or remove a suspicious name afterwards by accident.
:::

## Checkpoint

Your programs can hold as much as they should, and not more. Next: [exceptions](/tracks/java-foundations/jv08-exceptions), and a security check that was switched off by an empty pair of braces.

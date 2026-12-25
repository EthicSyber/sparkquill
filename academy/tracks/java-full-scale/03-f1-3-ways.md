---
title: "F1.3: Can my program get there?"
group: "Level 1: Solid (emberscope)"
summary: Follow every call from your own code through all libraries, and find the exact way from a friendly greeting to the hole called Text4Shell.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

In [JV18](/tracks/java-foundations/jv18-ship-it) you saw a tiny program that fills in a name, and a stranger who read files through it. Let's see what emberscope says about it:

```text
$ emberscope why lab/greeter.jar lab/lib/commons-text-1.9.jar lab/lib/commons-lang3-3.11.jar
SCRIPT: runs scripts that it gets as text
    greeter.Greeter.greet
    org.apache.commons.text.StringSubstitutor.replace
    org.apache.commons.text.StringSubstitutor.substitute
    org.apache.commons.text.StringSubstitutor.substitute
    org.apache.commons.text.StringSubstitutor.resolveVariable
    org.apache.commons.text.lookup.ScriptStringLookup.lookup
    javax.script.ScriptEngine.eval
NETWORK: talks to other computers
    greeter.Greeter.greet
    org.apache.commons.text.StringSubstitutor.replace
    org.apache.commons.text.StringSubstitutor.substitute
    org.apache.commons.text.StringSubstitutor.substitute
    org.apache.commons.text.StringSubstitutor.resolveVariable
    org.apache.commons.text.lookup.DnsStringLookup.lookup
    java.net.InetAddress.getByName
FILES: reads or writes files
    greeter.Greeter.greet
    org.apache.commons.text.StringSubstitutor.replace
    org.apache.commons.text.StringSubstitutor.substitute
    org.apache.commons.text.StringSubstitutor.substitute
    org.apache.commons.text.StringSubstitutor.resolveVariable
    org.apache.commons.text.lookup.FileStringLookup.lookup
    java.nio.file.Files.readAllBytes
ENVIRONMENT: reads environment variables, where secrets often are
    greeter.Greeter.greet
    org.apache.commons.text.StringSubstitutor.createInterpolator
    org.apache.commons.text.lookup.StringLookupFactory.<clinit>
    java.lang.System.getenv
REFLECTION: calls methods by name, so a scanner can't see which
    greeter.Greeter.greet
    org.apache.commons.text.StringSubstitutor.replace
    org.apache.commons.text.TextStringBuilder.append
    org.apache.commons.lang3.builder.ToStringBuilder.toString
    org.apache.commons.lang3.builder.ToStringStyle.<clinit>
    org.apache.commons.lang3.builder.ToStringStyle$DefaultToStringStyle.<init>
    org.apache.commons.lang3.builder.ToStringStyle.appendInternal
    org.apache.commons.lang3.AnnotationUtils$1.appendDetail
    org.apache.commons.lang3.AnnotationUtils.toString
    java.lang.reflect.Method.invoke
```

Read the first way from top to bottom. Our `greet` calls `replace`, and six steps later a script runs. This is [CVE-2022-42889](https://nvd.nist.gov/vuln/detail/CVE-2022-42889), "Text4Shell", one of the famous holes of 2022. emberscope has no list of holes. It found the way by itself, in half a second, just by following calls.

## What you'll learn

- A program as a graph, and the shortest way through it
- What inheritance and interfaces do to "this method calls that one"
- Being wrong in the safe direction
- Work that grows with the square of the input, and how to notice

## Break it: just follow the calls

The last lesson said what a library **can** do. Most of it doesn't concern you: you use three of its 1,196 methods. So start with your own methods and follow each call. That's a few lines:

```java
import emberscope.app.*;
import emberscope.core.*;

final Map<MethodRef, MethodInfo> methods = new HashMap<>();
final Set<MethodRef> seen = new HashSet<>();
final Set<Capability> found = new TreeSet<>();
final Rules rules = Rules.standard();

void follow(MethodRef method) {
    if (!seen.add(method)) {
        return;
    }
    rules.of(method).ifPresent(found::add);
    if (methods.containsKey(method)) {
        methods.get(method).calls().forEach(this::follow);
    }
}

void main(String[] args) throws Exception {
    List<MethodRef> ours = new ArrayList<>();
    for (String jar : args) {
        for (ClassInfo type : new JarReader(Limits.NORMAL).read(Path.of(jar)).classes()) {
            type.methods().forEach(method -> methods.put(method.ref(), method));
            if (jar.equals(args[0])) {
                type.methods().forEach(method -> ours.add(method.ref()));
            }
        }
    }
    ours.forEach(this::follow);
    IO.println("This program can use: " + found);
}
```

```text
$ java NaiveWay.java greeter.jar lib/commons-text-1.9.jar lib/commons-lang3-3.11.jar
This program can use: []
```

(Run it from `lab` with `java -cp ../target/classes NaiveWay.java ...`, so that it finds our classes.)

Nothing. All clear, for a program with one of the best-known holes there is. That's the worst answer a security tool can give. A false alarm costs you ten minutes. A false "all clear" costs you the server.

What went wrong? In the library, it says `lookup.lookup(name)`, and `lookup` is a `StringLookup`. That's an **interface**. It has no code, so the search ends there. The class that runs the script implements it, and nobody looked there.

## Step 1: get something to look at

Two small programs. Put them into `lab/src`:

```java
package greeter;

import org.apache.commons.text.StringSubstitutor;

/** Fills a template such as "Dear ${name}". */
public final class Greeter {
    private Greeter() {}

    public static String greet(String template, String name) {
        StringSubstitutor filler = StringSubstitutor.createInterpolator();
        return filler.replace(template.replace("${name}", name));
    }
}
```

```java
package shop;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

public class Shop {
    public static void main(String[] args) throws SQLException {
        try (Connection db = DriverManager.getConnection("jdbc:sqlite:shop.db")) {
            System.out.println("Open: " + !db.isClosed());
        }
    }
}
```

And a script that makes a jar from such a folder, because we'll need it a few times:

```bash
#!/bin/bash
# pack.sh FOLDER JAR: compile the sources in src/FOLDER into JAR
set -e
rm -rf out
javac -cp "lib/*" -d out src/$1/*.java
jar --create --file $2 --date 2026-12-25T00:00:00Z -C out .
```

```bash
cd lab
bash pack.sh greeter greeter.jar
bash pack.sh shop shop.jar
cd ..
```

## Step 2: where can a call end up?

This is the heart of the lesson. In the class file it says: "call `go()` on a `Job`". Which code runs then? There are four cases, and `World` knows all classes, so it can answer.

**Further up.** `Child` has no `go()` of its own, but its superclass has. So look upwards until you find it. If you leave our jars on the way, the method belongs to Java:

```java
private Set<MethodRef> declared(MethodRef call) {
    Set<MethodRef> found = new LinkedHashSet<>();
    Set<String> seen = new LinkedHashSet<>();
    Deque<String> open = new ArrayDeque<>(List.of(call.owner()));
    while (!open.isEmpty()) {
        String name = open.poll();
        if (!seen.add(name)) {
            continue;       // two classes that extend each other can't run, but they can be sent to us
        }
        MethodRef here = new MethodRef(name, call.name(), call.type());
        ClassInfo type = classes.get(name);
        if (type == null || methods.containsKey(here)) {
            found.add(here);
        } else if (!call.name().equals("<init>")) {
            open.addAll(parents(type));
        }
    }
    return found;
}
```

**Further down.** The variable says `Job`, and the object is some class that implements it. We don't know which one, so we take **all of them**:

```java
private Set<MethodRef> findTargets(MethodRef call) {
    Set<MethodRef> targets = new LinkedHashSet<>(declared(call));
    if (!call.name().equals("<init>")) {
        for (ClassInfo type : descendants(call.owner())) {
            targets.addAll(declared(new MethodRef(type.name(), call.name(), call.type())));
        }
    }
    targets.addAll(startedByUsing.getOrDefault(call.owner(), List.of()));
    if (call.name().equals("<init>")) {
        targets.addAll(startedByCreating.getOrDefault(call.owner(), List.of()));
    }
    return targets;
}
```

**By itself.** Two things run without any call. A class that's used for the first time runs its **static block**, called `<clinit>` in class files. And Java calls **our** methods: you hand a `Runnable` to a `Thread`, and `run` is called from inside Java, where we don't look. The same goes for `compare`, `close`, `iterator` and hundreds of others. When you print an object, it's `toString`.

We can't see when Java does that. So we say: whoever **creates** an object must expect that Java calls any method that Java knows about:

```java
private boolean answersToJava(ClassInfo type, MethodInfo method) {
    if (method.isStatic() || method.ref().name().equals("<init>")) {
        return false;
    }
    return switch (method.ref().name()) {
        case "toString", "equals", "hashCode" -> true;
        default -> parents(type).stream().anyMatch(name -> !name.equals("java.lang.Object") && !classes.containsKey(name));
    };
}
```

The parents of the class tell us. If one of them isn't in our jars, it's Java's, and Java may call what it knows from there.

**In a circle.** `declared` remembers the names it has seen. Two classes that extend each other can't exist in Java, but they can in a jar that somebody made for us. Without `seen`, the search would run forever.

## Step 3: wrong in the safe direction

Our answer is too large on purpose. If five classes implement an interface, we follow all five, even if your program only ever creates one. So a "yes" means: **I can't rule it out.** And a "no" means: I found no way, although I tried everything I could see.

With commons-text 1.15.0, the version without the hole, emberscope still reports SCRIPT. The code is still in the library. It's only switched off by a setting, and we don't look at settings. That's right for a tool of this kind. It asks a question, and a person answers it.

You should decide this before you write such a tool, and write it down: **in which direction may it be wrong?** Then every doubt that comes up while you program is already decided.

## Step 4: the shortest way

Now it's a graph: methods are points, and calls are arrows. **Breadth-first search** goes through it in rings: first everything that's one step away, then two steps, and so on. So the first way to a point is always a shortest one:

```java
public Map<Capability, List<MethodRef>> from(Collection<MethodRef> starts) {
    Map<Capability, List<MethodRef>> ways = new EnumMap<>(Capability.class);
    Map<MethodRef, MethodRef> cameFrom = new HashMap<>();
    Deque<MethodRef> open = new ArrayDeque<>();
    for (MethodRef start : starts) {
        for (MethodRef target : world.targets(start)) {
            if (!cameFrom.containsKey(target)) {
                cameFrom.put(target, null);
                open.add(target);
            }
        }
    }
    while (!open.isEmpty()) {
        MethodRef here = open.poll();
        MethodInfo method = world.method(here);
        if (method == null) {
            rules.of(here).ifPresent(capability -> ways.computeIfAbsent(capability, key -> way(here, cameFrom)));
            continue;       // this is Java's own code, and we trust it
        }
        if (method.isNative()) {
            ways.computeIfAbsent(Capability.NATIVE, key -> way(here, cameFrom));
        }
        for (MethodRef call : method.calls()) {
            for (MethodRef target : world.targets(call)) {
                if (!cameFrom.containsKey(target)) {
                    cameFrom.put(target, here);
                    open.add(target);
                }
            }
        }
    }
    return ways;
}
```

- `cameFrom` is two things at once. It says which methods we've seen, so that circles end. And it says where we came from, so that we can walk back at the end and print the way.
- **The queue is ours.** The naive version calls itself for each step. With a few thousand steps, that ends in a `StackOverflowError`, and an attacker can make a chain as long as they like. There's a test with 200,000.

## Step 5: the test that never ended

When I first ran that test, it didn't fail. It just didn't stop. The reason stood in `targets`. For each call it went through **all methods** of the class, to look for a static block:

```java
for (MethodInfo method : type.methods()) {
    if (method.ref().name().equals("<clinit>")) { ... }
}
```

200,000 calls, times 200,000 methods, makes 40 billion steps. In normal libraries you'd never have noticed: a class has 20 methods there. Somebody who wants to stop your scanner makes a class with 65,000, which is as many as the format allows, and puts a hundred of them into a jar.

Now the constructor of `World` does it **once for each class**, and `targets` only looks it up. The test needs less than half a second.

> [!TIP]
> Look for loops inside loops wherever strangers decide about the size. Twice the input, twice the time: good. Twice the input, four times the time: somebody will send you a large one. A test with a huge input finds it for you.

## Step 6: the one it missed

The bank from [JV13](/tracks/java-foundations/jv13-databases) stores its accounts in a file. Our `Shop` does the same. My first finished version said about it that it uses NATIVE and REFLECTION. No files.

But there's the file, right in the folder. How can that be? `Shop` only ever talks to `java.sql.DriverManager`, and that's Java's own. Nothing in it mentions the SQLite library at all. Java **finds** it: the jar has a file `META-INF/services/java.sql.Driver` with the name of a class in it, and Java starts that class.

So a library can run without anybody calling it. For a scanner, that's a door that must not be missing. `JarReader` now reads these files, and the search starts at those classes as well:

```java
private static void why(List<JarInfo> jars) {
    World world = new World(jars.stream().flatMap(jar -> jar.classes().stream()).toList());
    List<MethodRef> starts = new ArrayList<>();
    for (ClassInfo type : jars.getFirst().classes()) {
        type.methods().forEach(method -> starts.add(method.ref()));
    }
    for (JarInfo jar : jars) {
        jar.services().forEach(name -> starts.add(new MethodRef(name, "<init>", "()V")));
    }
    Map<Capability, List<MethodRef>> ways = new Reach(world, Rules.standard()).from(starts);
    if (ways.isEmpty()) {
        System.out.println("nothing on our list");
    }
    ways.forEach((capability, way) -> {
        System.out.println(capability + ": " + capability.meaning());
        way.forEach(step -> System.out.println("    " + BadJarException.printable(step.toString())));
    });
}
```

```text
$ emberscope why lab/shop.jar lab/lib/sqlite-jdbc-3.55.0.0.jar | grep -v "^ "
PROCESS: starts other programs
NATIVE: runs machine code, past all of Java's checks
NETWORK: talks to other computers
FILES: reads or writes files
REFLECTION: calls methods by name, so a scanner can't see which
```

I only found this because I tried the tool on a program whose answer I knew. **Test a tool with cases where you know the truth**, and especially with those where it should find something.

## Step 7: a small world for each case

Every one of these ways is a few lines of Java in a test. If somebody "simplifies" `World` one day, one of them turns red:

```java
void followsStaticBlocksAndCallsThatJavaMakes() {
    finds(Capability.PROCESS, """
            class Bad { static int x; static %s static void harmless() { } }
            class Main { static void main() { Bad.harmless(); } }""".formatted(EXEC));
    finds(Capability.PROCESS, """
            class Bad implements Runnable { public void run() %s }
            class Main { static void main() { new Thread(new Bad()).start(); } }""".formatted(EXEC));
    finds(Capability.PROCESS, """
            class Bad { public String toString() { go(); return ""; } void go() %s }
            class Main { static void main() { System.out.println(new Bad()); } }""".formatted(EXEC));
}
```

```text
$ mvn test
[INFO] Tests run: 24, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

> [!CHALLENGE]
> In `findTargets`, take away the loop over `descendants`. Two tests fail. Then run `why` on the greeter again and look at what the report still says.

## Practice

**1.** Write a test for a default method: an interface has `default void go()` with code in it, and a class implements the interface without writing `go` itself. Does emberscope find it?

:::solution
```java
@Test
void followsADefaultMethod() {
    finds(Capability.PROCESS, """
            interface Job { default void go() %s }
            class Quiet implements Job { }
            class Main { static void main() { new Quiet().go(); } }""".formatted(EXEC));
}
```

Yes. `declared` also looks in the interfaces, because `parents` contains both.
:::

**2.** Use `why` with one of your own programs and all its libraries. Take one way that surprises you, and check it step by step in the sources. Can it really happen?

:::hint
Look for the step where the call goes to an interface. Ask there: does my program ever create an object of the class that comes next?
:::

**3.** The report could leave out all classes that are never created anywhere on the way. That's called **rapid type analysis**. What gets better, and what do you have to be careful with?

:::answer
There are fewer false alarms: a class that nobody creates can't run. But objects are also created by reflection, by reading Java objects from a file, and by Java's services. If you forget one of these, you get a false "all clear". So if the program reaches REFLECTION or DESERIALIZE, you can't rely on it.
:::

## The files

:::solution src/main/java/emberscope/app/JarInfo.java
```java
package emberscope.app;

import emberscope.core.ClassInfo;
import java.util.List;

/** A jar as we found it on the disk. Services are classes that Java starts by itself, because the jar asks for it. */
public record JarInfo(String fileName, String sha256, List<ClassInfo> classes, List<String> services) {
    public JarInfo {
        classes = List.copyOf(classes);
        services = List.copyOf(services);
    }
}
```
:::

:::solution src/main/java/emberscope/app/JarReader.java
```java
package emberscope.app;

import emberscope.core.BadClassException;
import emberscope.core.ClassInfo;
import emberscope.core.ClassParser;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.DigestInputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Set;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** Reads the classes out of a jar, without trusting a single number in it. */
public final class JarReader {
    private final Limits limits;

    public JarReader(Limits limits) {
        this.limits = limits;
    }

    public JarInfo read(Path jar) throws IOException {
        List<ClassInfo> classes = new ArrayList<>();
        List<String> services = new ArrayList<>();
        try (ZipFile zip = new ZipFile(jar.toFile())) {
            if (zip.size() > limits.entries()) {
                throw new BadJarException(jar, "more than " + limits.entries() + " entries");
            }
            Set<String> seen = new HashSet<>();
            long total = 0;
            for (ZipEntry entry : Collections.list(zip.entries())) {
                boolean isService = entry.getName().matches("META-INF/services/[^/]+");
                if (!isService && !entry.getName().endsWith(".class")) {
                    continue;
                }
                if (!seen.add(entry.getName())) {
                    throw new BadJarException(jar, "has " + entry.getName() + " twice");
                }
                byte[] bytes = readLimited(jar, zip, entry);
                total += bytes.length;
                if (total > limits.totalBytes()) {
                    throw new BadJarException(jar, "unpacks to more than " + limits.totalBytes() + " bytes");
                }
                if (isService) {
                    services.addAll(serviceNames(bytes));
                } else {
                    classes.add(parse(jar, entry, bytes));
                }
            }
        }
        return new JarInfo(jar.getFileName().toString(), sha256(jar), classes, services);
    }

    private byte[] readLimited(Path jar, ZipFile zip, ZipEntry entry) throws IOException {
        try (InputStream in = zip.getInputStream(entry)) {
            byte[] bytes = in.readNBytes(limits.classBytes() + 1);
            if (bytes.length > limits.classBytes()) {
                throw new BadJarException(jar, entry.getName() + " is larger than " + limits.classBytes() + " bytes");
            }
            return bytes;
        }
    }

    /** One class name in each line. A # starts a comment. */
    private static List<String> serviceNames(byte[] bytes) {
        return new String(bytes, StandardCharsets.UTF_8).lines()
                .map(line -> line.replaceFirst("#.*", "").strip())
                .filter(line -> !line.isEmpty())
                .toList();
    }

    private static ClassInfo parse(Path jar, ZipEntry entry, byte[] bytes) throws BadJarException {
        try {
            return ClassParser.parse(bytes);
        } catch (BadClassException e) {
            throw new BadJarException(jar, entry.getName() + " is " + e.getMessage());
        }
    }

    private static String sha256(Path file) throws IOException {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            try (InputStream in = new DigestInputStream(Files.newInputStream(file), digest)) {
                in.transferTo(OutputStream.nullOutputStream());
            }
            return HexFormat.of().formatHex(digest.digest());
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("every Java has SHA-256", e);
        }
    }
}
```
:::

:::solution src/main/java/emberscope/app/Main.java
```java
package emberscope.app;

import emberscope.core.Capability;
import emberscope.core.ClassInfo;
import emberscope.core.Finding;
import emberscope.core.MethodRef;
import emberscope.core.Reach;
import emberscope.core.Rules;
import emberscope.core.Scanner;
import emberscope.core.World;
import java.io.IOException;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

public class Main {
    static final int OK = 0;
    static final int FAILED = 2;

    private static final String USAGE = """
            Usage:
              emberscope list JAR...     what is in the jars
              emberscope check JAR...    what the jars can do
              emberscope why APP LIB...  what the first jar can do with the help of the others, and how""";

    public static void main(String[] args) {
        System.exit(run(List.of(args)));
    }

    static int run(List<String> args) {
        try {
            if (args.size() >= 2) {
                List<String> rest = args.subList(1, args.size());
                switch (args.getFirst()) {
                    case "list" -> {
                        readAll(rest).forEach(Main::list);
                        return OK;
                    }
                    case "check" -> {
                        Scanner scanner = new Scanner(Rules.standard());
                        readAll(rest).forEach(jar -> check(jar, scanner));
                        return OK;
                    }
                    case "why" -> {
                        why(readAll(rest));
                        return OK;
                    }
                    default -> { }
                }
            }
            System.err.println(USAGE);
            return FAILED;
        } catch (NoSuchFileException e) {
            System.err.println("emberscope: there's no file " + e.getMessage());
            return FAILED;
        } catch (IOException e) {
            System.err.println("emberscope: " + e.getMessage());
            return FAILED;
        }
    }

    private static List<JarInfo> readAll(List<String> names) throws IOException {
        JarReader reader = new JarReader(Limits.NORMAL);
        List<JarInfo> jars = new ArrayList<>();
        for (String name : names) {
            jars.add(reader.read(Path.of(name)));
        }
        return jars;
    }

    private static void list(JarInfo jar) {
        int java = jar.classes().stream().mapToInt(ClassInfo::javaVersion).max().orElse(0);
        long methods = jar.classes().stream().mapToLong(type -> type.methods().size()).sum();
        long calls = jar.classes().stream().flatMap(ClassInfo::calls).count();
        System.out.println(jar.fileName());
        System.out.println("  sha256   " + jar.sha256());
        System.out.println("  newest   Java " + java);
        System.out.printf("  classes  %,d with %,d methods and %,d calls%n", jar.classes().size(), methods, calls);
    }

    private static void check(JarInfo jar, Scanner scanner) {
        System.out.println(jar.fileName());
        Map<Capability, List<Finding>> found = scanner.scan(jar.classes()).stream()
                .collect(Collectors.groupingBy(Finding::capability, () -> new EnumMap<>(Capability.class), Collectors.toList()));
        if (found.isEmpty()) {
            System.out.println("  nothing on our list");
        }
        found.forEach((capability, places) -> {
            Finding first = places.getFirst();
            System.out.printf("  %-12s %4d  %s%n", capability, places.size(), capability.meaning());
            System.out.println("                     such as " + BadJarException.printable(first.where().toString()));
        });
    }

    private static void why(List<JarInfo> jars) {
        World world = new World(jars.stream().flatMap(jar -> jar.classes().stream()).toList());
        List<MethodRef> starts = new ArrayList<>();
        for (ClassInfo type : jars.getFirst().classes()) {
            type.methods().forEach(method -> starts.add(method.ref()));
        }
        for (JarInfo jar : jars) {
            jar.services().forEach(name -> starts.add(new MethodRef(name, "<init>", "()V")));
        }
        Map<Capability, List<MethodRef>> ways = new Reach(world, Rules.standard()).from(starts);
        if (ways.isEmpty()) {
            System.out.println("nothing on our list");
        }
        ways.forEach((capability, way) -> {
            System.out.println(capability + ": " + capability.meaning());
            way.forEach(step -> System.out.println("    " + BadJarException.printable(step.toString())));
        });
    }
}
```
:::

:::solution src/main/java/emberscope/core/Reach.java
```java
package emberscope.core;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Deque;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** What a program can really do: only what it can get to from its own code. */
public final class Reach {
    private final World world;
    private final Rules rules;

    public Reach(World world, Rules rules) {
        this.world = world;
        this.rules = rules;
    }

    /** For each capability a shortest way to it. The first method is ours, the last one is Java's. */
    public Map<Capability, List<MethodRef>> from(Collection<MethodRef> starts) {
        Map<Capability, List<MethodRef>> ways = new EnumMap<>(Capability.class);
        Map<MethodRef, MethodRef> cameFrom = new HashMap<>();
        Deque<MethodRef> open = new ArrayDeque<>();
        for (MethodRef start : starts) {
            for (MethodRef target : world.targets(start)) {
                if (!cameFrom.containsKey(target)) {
                    cameFrom.put(target, null);
                    open.add(target);
                }
            }
        }
        while (!open.isEmpty()) {
            MethodRef here = open.poll();
            MethodInfo method = world.method(here);
            if (method == null) {
                rules.of(here).ifPresent(capability -> ways.computeIfAbsent(capability, key -> way(here, cameFrom)));
                continue;       // this is Java's own code, and we trust it
            }
            if (method.isNative()) {
                ways.computeIfAbsent(Capability.NATIVE, key -> way(here, cameFrom));
            }
            for (MethodRef call : method.calls()) {
                for (MethodRef target : world.targets(call)) {
                    if (!cameFrom.containsKey(target)) {
                        cameFrom.put(target, here);
                        open.add(target);
                    }
                }
            }
        }
        return ways;
    }

    private static List<MethodRef> way(MethodRef end, Map<MethodRef, MethodRef> cameFrom) {
        List<MethodRef> way = new ArrayList<>();
        for (MethodRef step = end; step != null; step = cameFrom.get(step)) {
            way.add(step);
        }
        Collections.reverse(way);
        return way;
    }
}
```
:::

:::solution src/main/java/emberscope/core/World.java
```java
package emberscope.core;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Deque;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Predicate;

/** All classes of a program together: who extends whom, and where a call can end up. */
public final class World {
    private final Map<String, ClassInfo> classes = new LinkedHashMap<>();
    private final Map<MethodRef, MethodInfo> methods = new HashMap<>();
    private final Map<String, List<ClassInfo>> children = new HashMap<>();
    private final Map<String, List<MethodRef>> startedByUsing = new HashMap<>();
    private final Map<String, List<MethodRef>> startedByCreating = new HashMap<>();
    private final Map<MethodRef, Set<MethodRef>> known = new HashMap<>();

    public World(Collection<ClassInfo> all) {
        for (ClassInfo type : all) {
            // Java takes the first one on the class path, and so do we.
            if (classes.putIfAbsent(type.name(), type) == null) {
                type.methods().forEach(method -> methods.put(method.ref(), method));
                parents(type).forEach(parent -> children.computeIfAbsent(parent, key -> new ArrayList<>()).add(type));
            }
        }
        // Only now do we know all classes. Done once for each class, not again for every call.
        for (ClassInfo type : classes.values()) {
            startedByUsing.put(type.name(), refs(type, method -> method.ref().name().equals("<clinit>")));
            startedByCreating.put(type.name(), refs(type, method -> answersToJava(type, method)));
        }
    }

    /** The code of a method, or null if the method isn't in our jars. */
    public MethodInfo method(MethodRef ref) {
        return methods.get(ref);
    }

    /** Every method that may run when this call is made. In doubt, one too many. */
    public Set<MethodRef> targets(MethodRef call) {
        return known.computeIfAbsent(call, this::findTargets);
    }

    private Set<MethodRef> findTargets(MethodRef call) {
        Set<MethodRef> targets = new LinkedHashSet<>(declared(call));
        if (!call.name().equals("<init>")) {
            for (ClassInfo type : descendants(call.owner())) {
                targets.addAll(declared(new MethodRef(type.name(), call.name(), call.type())));
            }
        }
        targets.addAll(startedByUsing.getOrDefault(call.owner(), List.of()));
        if (call.name().equals("<init>")) {
            targets.addAll(startedByCreating.getOrDefault(call.owner(), List.of()));
        }
        return targets;
    }

    /** Where the method is written: in the class itself or further up. Above our jars, it's Java's own. */
    private Set<MethodRef> declared(MethodRef call) {
        Set<MethodRef> found = new LinkedHashSet<>();
        Set<String> seen = new LinkedHashSet<>();
        Deque<String> open = new ArrayDeque<>(List.of(call.owner()));
        while (!open.isEmpty()) {
            String name = open.poll();
            if (!seen.add(name)) {
                continue;       // two classes that extend each other can't run, but they can be sent to us
            }
            MethodRef here = new MethodRef(name, call.name(), call.type());
            ClassInfo type = classes.get(name);
            if (type == null || methods.containsKey(here)) {
                found.add(here);
            } else if (!call.name().equals("<init>")) {
                open.addAll(parents(type));
            }
        }
        return found;
    }

    /** Java itself calls the methods of our objects: run, compare, toString, close... We can't see when, so we expect it. */
    private boolean answersToJava(ClassInfo type, MethodInfo method) {
        if (method.isStatic() || method.ref().name().equals("<init>")) {
            return false;
        }
        return switch (method.ref().name()) {
            case "toString", "equals", "hashCode" -> true;
            default -> parents(type).stream().anyMatch(name -> !name.equals("java.lang.Object") && !classes.containsKey(name));
        };
    }

    private static List<MethodRef> refs(ClassInfo type, Predicate<MethodInfo> wanted) {
        return type.methods().stream().filter(wanted).map(MethodInfo::ref).toList();
    }

    private Set<ClassInfo> descendants(String name) {
        Set<ClassInfo> found = new LinkedHashSet<>();
        Deque<ClassInfo> open = new ArrayDeque<>(children.getOrDefault(name, List.of()));
        while (!open.isEmpty()) {
            ClassInfo type = open.poll();
            if (found.add(type)) {
                open.addAll(children.getOrDefault(type.name(), List.of()));
            }
        }
        return Collections.unmodifiableSet(found);
    }

    private static List<String> parents(ClassInfo type) {
        List<String> parents = new ArrayList<>(type.interfaces());
        parents.addFirst(type.superclass());
        return parents;
    }
}
```
:::

:::solution src/test/java/emberscope/JarReaderTest.java
```java
package emberscope;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import emberscope.app.BadJarException;
import emberscope.app.JarInfo;
import emberscope.app.JarReader;
import emberscope.app.Limits;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class JarReaderTest {
    @TempDir
    Path folder;

    final JarReader reader = new JarReader(new Limits(10, 5_000, 12_000));

    @Test
    void readsAJar() throws IOException {
        JarInfo jar = reader.read(Samples.jar(folder.resolve("shop-1.0.jar"), ClassParserTest.TILL));
        assertEquals("shop-1.0.jar", jar.fileName());
        assertEquals("shop.Till", jar.classes().getFirst().name());
        assertTrue(jar.sha256().matches("[0-9a-f]{64}"));
    }

    @Test
    void readsWhatJavaStartsByItself() throws IOException {
        byte[] names = "# drivers\nshop.Till   # ours\n\nshop.Bell\n".getBytes();
        Path jar = Samples.zip(folder.resolve("a.jar"), Map.of("META-INF/services/java.sql.Driver", names));
        assertEquals(List.of("shop.Till", "shop.Bell"), reader.read(jar).services());
    }

    @Test
    void stopsAtEveryLimit() throws IOException {
        refuses("larger than 5000 bytes", Map.of("Bomb.class", new byte[50_000_000]));

        Map<String, byte[]> many = new TreeMap<>();
        for (int i = 0; i < 11; i++) {
            many.put(i + ".txt", new byte[0]);
        }
        refuses("more than 10 entries", many);

        Map<String, byte[]> large = new TreeMap<>();
        byte[] padded = java.util.Arrays.copyOf(ClassParserTest.till(), 4_900);
        for (int i = 0; i < 3; i++) {
            large.put(i + ".class", padded);
        }
        refuses("unpacks to more than 12000 bytes", large);
    }

    @Test
    void refusesWhatIsNotAClass() throws IOException {
        refuses("evil?[2J.class is not a readable class", Map.of("evil\u001b[2J.class", new byte[100]));
    }

    @Test
    void refusesWhatIsNotAJar() throws IOException {
        Path file = Files.writeString(folder.resolve("letter.jar"), "Dear Ada");
        assertThrows(IOException.class, () -> reader.read(file));
    }

    private void refuses(String why, Map<String, byte[]> entries) throws IOException {
        Path jar = Samples.zip(folder.resolve("bad.jar"), entries);
        String message = assertThrows(BadJarException.class, () -> reader.read(jar)).getMessage();
        assertTrue(message.contains(why), message);
        assertFalse(message.contains("\u001b"), message);
    }
}
```
:::

:::solution src/test/java/emberscope/ReachTest.java
```java
package emberscope;

import static org.junit.jupiter.api.Assertions.assertEquals;

import emberscope.core.Capability;
import emberscope.core.ClassInfo;
import emberscope.core.MethodInfo;
import emberscope.core.MethodRef;
import emberscope.core.Reach;
import emberscope.core.Rules;
import emberscope.core.World;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class ReachTest {
    /** The ways from Main.main in this source. */
    static Map<Capability, List<MethodRef>> from(String source) {
        return from(ScannerTest.classes(source));
    }

    static Map<Capability, List<MethodRef>> from(List<ClassInfo> classes) {
        MethodRef main = new MethodRef("Main", "main", "()V");
        return new Reach(new World(classes), Rules.standard()).from(List.of(main));
    }

    static void finds(Capability capability, String source) {
        assertEquals(List.of(capability), List.copyOf(from(source).keySet()));
    }

    static final String EXEC = "{ try { Runtime.getRuntime().exec(\"ls\"); } catch (java.io.IOException e) { } }";

    @Test
    void showsTheShortestWay() {
        Map<Capability, List<MethodRef>> ways = from("""
                class Main {
                    static void main() { a(); b(); }
                    static void a() { b(); }
                    static void b() { System.getenv("KEY"); a(); }
                    static void unused() %s
                }""".formatted(EXEC));
        assertEquals("{ENVIRONMENT=[Main.main, Main.b, java.lang.System.getenv]}", ways.toString());
    }

    @Test
    void followsAnInterface() {
        finds(Capability.PROCESS, """
                interface Job { void go(); }
                class Bad implements Job { public void go() %s }
                class Main { static Job job; static void main() { job.go(); } }""".formatted(EXEC));
    }

    @Test
    void followsAMethodThatIsWrittenFurtherUp() {
        finds(Capability.PROCESS, """
                class Base { void go() %s }
                class Child extends Base { }
                class Main { static void main() { new Child().go(); } }""".formatted(EXEC));
        finds(Capability.PROCESS, """
                interface Job { void go(); }
                class Base { public void go() %s }
                class Child extends Base implements Job { }
                class Main { static Job job; static void main() { job.go(); } }""".formatted(EXEC));
        finds(Capability.NETWORK, """
                class Line extends java.net.Socket { }
                class Main { static void main() { new Line(); } }""");
    }

    @Test
    void followsStaticBlocksAndCallsThatJavaMakes() {
        finds(Capability.PROCESS, """
                class Bad { static int x; static %s static void harmless() { } }
                class Main { static void main() { Bad.harmless(); } }""".formatted(EXEC));
        finds(Capability.PROCESS, """
                class Bad implements Runnable { public void run() %s }
                class Main { static void main() { new Thread(new Bad()).start(); } }""".formatted(EXEC));
        finds(Capability.PROCESS, """
                class Bad { public String toString() { go(); return ""; } void go() %s }
                class Main { static void main() { System.out.println(new Bad()); } }""".formatted(EXEC));
    }

    @Test
    void classesThatCannotExistDoNoHarm() {
        MethodRef main = new MethodRef("Main", "main", "()V");
        MethodRef call = new MethodRef("A", "go", "()V");
        List<ClassInfo> circle = new ArrayList<>();
        circle.add(new ClassInfo("Main", 25, "java.lang.Object", List.of(), List.of(new MethodInfo(main, true, false, List.of(call)))));
        circle.add(new ClassInfo("A", 25, "B", List.of(), List.of()));
        circle.add(new ClassInfo("B", 25, "A", List.of("B"), List.of()));
        assertEquals(Map.of(), from(circle));
    }

    @Test
    void aVeryLongWayIsNoProblem() {
        List<MethodInfo> steps = new ArrayList<>();
        for (int i = 0; i < 200_000; i++) {
            String next = i == 199_999 ? "end" : "m" + (i + 1);
            steps.add(new MethodInfo(new MethodRef("Main", i == 0 ? "main" : "m" + i, "()V"), true, false,
                    List.of(next.equals("end") ? new MethodRef("java.lang.System", "getenv", "()V") : new MethodRef("Main", next, "()V"))));
        }
        ClassInfo main = new ClassInfo("Main", 25, "java.lang.Object", List.of(), steps);
        assertEquals(200_001, from(List.of(main)).get(Capability.ENVIRONMENT).size());
    }
}
```
:::

## Self-check

**Q1.** The naive search said that the greeter does nothing dangerous. Where did it stop?

:::answer
At the call to an interface method. An interface has no code, and the naive version didn't look for the classes that implement it.
:::

**Q2.** Why does emberscope follow every class that implements an interface, even though most of them never run?

:::answer
It can't know which ones run. A false alarm costs a few minutes, and a missed way can cost everything. So in doubt, it follows.
:::

**Q3.** How can a library run although no line of your program mentions it?

:::answer
Java starts it as a service. The jar says so in `META-INF/services`, and Java looks through all jars for such files.
:::

## Checkpoint

You know the ways. But libraries change, and tomorrow's isn't the one you looked at today. Next: [what's new since yesterday?](/tracks/java-full-scale/f1-4-lock)

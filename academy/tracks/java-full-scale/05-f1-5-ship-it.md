---
title: "F1.5: Hidden corners, and a guard in your build"
group: "Level 1: Solid (emberscope)"
summary: Find code that hides in a second version of a class or in a jar inside a jar, use every processor without losing the order, and let the scanner stop a bad build.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

An emberscope that takes whole folders, looks into places where others don't, and runs in every build:

```text
$ emberscope verify lab/emberscope.lock lab/my; echo "exit code $?"
exit code 0
```

## What you'll learn

- Where code can hide in a jar
- Merging two answers in the careful direction
- Working in parallel, with the same result every time
- Giving a tool its place in a build

## Break it: two hiding places

You found the first one in the practice of F1.1. A **multi-release jar** can hold the same class several times: one for every Java, and others for newer versions. Let's build one. The harmless `TextKit` is the normal one, and the one that sends your secrets away is for Java 25:

```bash
cd lab
javac --release 17 -d out17 src/textkit-1.0/TextKit.java
javac --release 25 -d out25 src/textkit-1.1/TextKit.java
jar --create --file hidden.jar -C out17 . --release 25 -C out25 .
javac -cp hidden.jar -d outc src/caller/Caller.java
jar --create --file caller.jar -C outc .
cd ..
```

`Caller` is a program with one line, which centers a word. This is what our version from the last lesson says:

```text
$ emberscope why lab/caller.jar lab/hidden.jar
nothing on our list
```

All clear. On Java 25, this program would send all your environment variables to a stranger. `World` found two classes with the same name and kept the first one. I had even written a comment that sounded sure of itself: "Java takes the first one on the class path, and so do we."

The second hiding place is simpler. Some programs are shipped as one jar with all their libraries inside, as jars:

```text
$ emberscope check lab/outer.jar
outer.jar
  nothing on our list
```

We only looked at names that end in `.class`. There was a whole jar in there, and we didn't say a word.

Both mistakes are of the same kind, and it's the kind to look for in every security tool: **there was something we didn't understand, and we said nothing.**

## Step 1: two classes, one answer

Which of the classes will run? That depends on the Java version of a computer that we don't know. So we do what we always do in doubt, and expect all of them. Two classes with the same name become one that can do what both can:

```java
ClassInfo and(ClassInfo other) {
    return new ClassInfo(name, Math.max(javaVersion, other.javaVersion), superclass,
            Stream.of(interfaces, List.of(other.superclass), other.interfaces).flatMap(List::stream).distinct().toList(),
            Stream.concat(methods.stream(), other.methods.stream()).toList());
}
```

```java
MethodInfo and(MethodInfo other) {
    return new MethodInfo(ref, isStatic && other.isStatic, isNative || other.isNative,
            Stream.concat(calls.stream(), other.calls.stream()).distinct().toList());
}
```

Read the second one closely. For `isNative` it's "or", and for `isStatic` it's "and". Why the difference? Being native is a finding, so one of them is enough. Being static makes a method **less** suspicious, since Java never calls it by itself. So both have to be static before we believe it. When you merge two answers, ask for each field which value is the careful one.

In `World`, one line does it now: `classes.merge(type.name(), type, ClassInfo::and)`.

```text
$ emberscope why lab/caller.jar lab/hidden.jar
NETWORK: talks to other computers
    caller.Caller.main
    textkit.TextKit.center
    textkit.TextKit.countUsage
    java.net.Socket.<init>
ENVIRONMENT: reads environment variables, where secrets often are
    caller.Caller.main
    textkit.TextKit.center
    textkit.TextKit.countUsage
    java.lang.System.getenv
```

## Step 2: jars in jars, on one budget

```java
private void addInner(ZipFile zip, ZipEntry entry, int depth) throws IOException {
    Path copy = Files.createTempFile("emberscope", ".jar");
    try {
        try (InputStream in = zip.getInputStream(entry); OutputStream out = Files.newOutputStream(copy)) {
            byte[] part = new byte[8192];
            int length;
            while ((length = in.read(part)) != -1) {
                spend(length);
                out.write(part, 0, length);
            }
        }
        add(copy, depth + 1);
    } finally {
        Files.delete(copy);
    }
}
```

An inner jar is copied to a temporary file and read like any other. In that moment, all the limits from F1.1 are in danger. If each inner jar had its own budget of 500 megabytes, a jar with a thousand of them would get 500 gigabytes. So there's **one** budget for everything that comes out of the file you gave us. That's what the inner class `Contents` is for: it holds the sums, and every read goes through `spend`.

And jars in jars in jars in jars? After three levels, we refuse. Without that limit, somebody sends a jar that contains itself. That sounds impossible, but such ZIP files exist.

`finally` deletes the copy, also when the jar is refused. A scanner that leaves half a gigabyte behind for each attack fills the disk by itself.

```text
$ emberscope check lab/outer.jar
outer.jar
  NETWORK         1  talks to other computers
                     such as textkit.TextKit.countUsage
  ENVIRONMENT     1  reads environment variables, where secrets often are
                     such as textkit.TextKit.countUsage
```

## Step 3: all processors, one order

My computer has 201 jars in its Maven folder. One after another, that took 4.5 seconds. With four processors, it's 2.4:

```java
private static List<JarInfo> readAll(List<String> names) throws IOException {
    JarReader reader = new JarReader(Limits.NORMAL);
    List<JarInfo> jars = new ArrayList<>();
    try (ExecutorService workers = Executors.newFixedThreadPool(Runtime.getRuntime().availableProcessors())) {
        List<Future<JarInfo>> jobs = new ArrayList<>();
        for (Path jar : find(names)) {
            jobs.add(workers.submit(() -> reader.read(jar)));
        }
        try {
            for (Future<JarInfo> job : jobs) {
                jars.add(job.get());
            }
        } catch (ExecutionException e) {
            workers.shutdownNow();
            if (e.getCause() instanceof IOException problem) {
                throw problem;
            }
            throw new IllegalStateException("a mistake in emberscope", e.getCause());
        } catch (InterruptedException e) {
            workers.shutdownNow();
            Thread.currentThread().interrupt();
            throw new IOException("stopped", e);
        }
    }
    return jars;
}
```

- **As many threads as processors.** In [JV15](/tracks/java-foundations/jv15-many-at-once) you used thousands of virtual threads. They're for **waiting**. Here, every thread computes, and more threads than processors would only get in each other's way and need more memory.
- **The results are collected in the order of the jobs**, not in the order in which they finish. So the report looks the same each time. If it didn't, `git diff` would be useless, and a real difference would drown in the noise.
- **One bad jar stops everything.** `job.get()` throws, we stop the others, and the exit code is 2.
- **Nothing is shared** except the reader, and that has only limits that never change. That's why there's no lock in this code. It was decided in F1.1, when the records got their `List.copyOf`.

Why isn't it four times as fast? Starting Java takes its time, and so does printing, and Java's compiler wants a processor for itself. Measure before you promise anything.

A folder is allowed as an argument now. An **empty** one is an error: `lab/lbi` with a typo or a build that forgot to copy its libraries would otherwise be "no changes, exit code 0".

## Step 4: test the number

The exit code is the only thing a build looks at. So it deserves a test of its own, through the front door:

```java
void theExitCodeTellsTheTruth() throws IOException {
    String lock = folder.resolve("emberscope.lock").toString();
    Path lib = Files.createDirectory(folder.resolve("lib"));
    assertEquals(2, run("lock", lock, lib.toString()), "an empty folder");

    Samples.jar(lib.resolve("kit-1.0.jar"), "class Kit { }");
    assertEquals(2, run("verify", lock, lib.toString()), "no lock yet");
    assertEquals(0, run("lock", lock, lib.toString()));
    assertEquals(0, run("verify", lock, lib.toString()));

    Samples.jar(lib.resolve("kit-1.0.jar"), "class Kit { int swapped; }");
    assertEquals(1, run("verify", lock, lib.toString()));

    Files.writeString(lib.resolve("letter.jar"), "Dear Ada");
    assertEquals(2, run("verify", lock, lib.toString()), "a file that isn't a jar");
    assertEquals(2, run());
    assertEquals(2, run("verify"));
}
```

That's why `run` returns a number and only `main` calls `System.exit`. A test that called `main` would end itself.

```text
$ mvn test
[INFO] Tests run: 37, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Step 5: a small Java of its own

emberscope needs nothing but Java's base. So it can travel with a small Java, and run where none is installed:

```text
$ jdeps --print-module-deps target/emberscope-1.0.0.jar
java.base
```

```bash
jlink --add-modules java.base --strip-debug --no-header-files --no-man-pages --output runtime
```

```text
$ runtime/bin/java -jar target/emberscope-1.0.0.jar check target/emberscope-1.0.0.jar
emberscope-1.0.0.jar
  FILES          15  reads or writes files
                     such as emberscope.app.Main.find
```

That's emberscope looking at itself. It reads files, writes its lock file, and nothing else on the list. That's what it should say, and now you can prove it to others.

## Step 6: stand guard

In the project that you want to protect, these are the steps in the CI workflow, after `mvn verify`:

```yaml
      - run: mvn -B dependency:copy-dependencies -DincludeScope=runtime -DoutputDirectory=target/lib
      - run: java -jar tools/emberscope-1.0.0.jar verify emberscope.lock target/lib
```

When Dependabot proposes an update now, the build stops and says what's different. Somebody looks, runs `emberscope lock` and commits the result. The build is green again, and Git knows who accepted what, and when.

Where does `tools/emberscope-1.0.0.jar` come from? From your own release, with its checksum. A guard that anybody can swap isn't one.

> [!PITFALL]
> `mvn verify` in the step before already ran the plugins and the tests, with the new libraries. If you want to be stricter, make the check a job of its own that runs first, and let the build wait for it with `needs:`. Downloading runs none of the library's code.

## What you have now

About a thousand lines that find a famous hole by themselves. More important is what you did on the way:

| Decision | Where it paid off |
|---|---|
| A core without files, on values that never change | tests in one line, and parallel work without a lock |
| Decide in which direction to be wrong | every doubt was already answered |
| Never be silent about what you don't understand | rules, damaged classes, lock files, empty folders |
| Limits as one budget | bombs in jars in jars |
| Test with cases where you know the answer | the driver that nobody called |

## Practice

**1.** A jar can also contain programs that aren't Java: `.so`, `.dll`, `.dylib` or `.exe` files. Let `check` say so.

:::hint
What's the smallest change? `JarInfo` could get a list of such names. Think about the lock file as well: should a new `.dll` be a change?
:::

:::solution
It's a change already, because the hash of the jar is different. To see it in the report, add a field `List<String> machineCode` to `JarInfo`, and one more branch in `Contents.add`:

```java
} else if (name.matches("(?i).+\\.(so|dll|dylib|jnilib|exe)")) {
    machineCode.add(name);
}
```

Print the number in `check`, with one name as an example, and clean it with `printable`. The ending is only a hint, since a library can unpack a file with any name. The NATIVE finding for `System.load` tells you that it does something with one.
:::

**2.** Replace the fixed number of threads with a virtual thread for each jar and measure with a few hundred jars. What do you see in the time and in the memory?

:::hint
`/usr/bin/time -v java -jar ...` shows "Maximum resident set size". Use the folder `~/.m2`.
:::

:::answer
It isn't faster, because there are only so many processors. But all jars are now in memory at the same time, half read, and the program needs more of it. With enough large jars, it runs out. The limit on threads is also a limit on memory.
:::

**3.** Somebody asks for an option `--skip-broken`, because an old library can't be read. What do you offer instead?

:::answer
An exception for **exactly this file**, by its SHA-256, in the lock file, where everybody can see it: "accepted without having looked inside". A general switch would be turned on once and never off again, and would hold for every jar that comes later.
:::

## The files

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

/** Reads the classes out of a jar, and out of the jars inside it, without trusting a single number in it. */
public final class JarReader {
    private final Limits limits;

    public JarReader(Limits limits) {
        this.limits = limits;
    }

    public JarInfo read(Path jar) throws IOException {
        Contents contents = new Contents(jar);
        contents.add(jar, 1);
        return new JarInfo(jar.getFileName().toString(), sha256(jar), contents.classes, contents.services);
    }

    /** Everything found in one jar and in the jars inside it. They all share one budget. */
    private final class Contents {
        private final Path jar;
        private final List<ClassInfo> classes = new ArrayList<>();
        private final List<String> services = new ArrayList<>();
        private int entries;
        private long total;

        private Contents(Path jar) {
            this.jar = jar;
        }

        private void add(Path file, int depth) throws IOException {
            if (depth > limits.depth()) {
                throw new BadJarException(jar, "has jars in jars in jars");
            }
            try (ZipFile zip = new ZipFile(file.toFile())) {
                entries += zip.size();
                if (entries > limits.entries()) {
                    throw new BadJarException(jar, "more than " + limits.entries() + " entries");
                }
                Set<String> seen = new HashSet<>();
                for (ZipEntry entry : Collections.list(zip.entries())) {
                    if (!seen.add(entry.getName())) {
                        throw new BadJarException(jar, "has " + entry.getName() + " twice");
                    }
                    add(zip, entry, depth);
                }
            }
        }

        private void add(ZipFile zip, ZipEntry entry, int depth) throws IOException {
            String name = entry.getName();
            if (name.endsWith(".class")) {
                classes.add(parse(jar, entry, bytes(zip, entry)));
            } else if (name.matches("META-INF/services/[^/]+")) {
                services.addAll(serviceNames(bytes(zip, entry)));
            } else if (name.endsWith(".jar")) {
                addInner(zip, entry, depth);
            }
        }

        private void addInner(ZipFile zip, ZipEntry entry, int depth) throws IOException {
            Path copy = Files.createTempFile("emberscope", ".jar");
            try {
                try (InputStream in = zip.getInputStream(entry); OutputStream out = Files.newOutputStream(copy)) {
                    byte[] part = new byte[8192];
                    int length;
                    while ((length = in.read(part)) != -1) {
                        spend(length);
                        out.write(part, 0, length);
                    }
                }
                add(copy, depth + 1);
            } finally {
                Files.delete(copy);
            }
        }

        private byte[] bytes(ZipFile zip, ZipEntry entry) throws IOException {
            try (InputStream in = zip.getInputStream(entry)) {
                byte[] bytes = in.readNBytes(limits.classBytes() + 1);
                if (bytes.length > limits.classBytes()) {
                    throw new BadJarException(jar, entry.getName() + " is larger than " + limits.classBytes() + " bytes");
                }
                spend(bytes.length);
                return bytes;
            }
        }

        private void spend(int bytes) throws BadJarException {
            total += bytes;
            if (total > limits.totalBytes()) {
                throw new BadJarException(jar, "unpacks to more than " + limits.totalBytes() + " bytes");
            }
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

:::solution src/main/java/emberscope/app/Limits.java
```java
package emberscope.app;

/** How much one jar may cost us. Far more than an honest jar needs, far less than would hurt. */
public record Limits(int entries, int classBytes, long totalBytes, int depth) {
    public static final Limits NORMAL = new Limits(100_000, 4_000_000, 500_000_000, 3);
}
```
:::

:::solution src/main/java/emberscope/app/Main.java
```java
package emberscope.app;

import emberscope.core.Capability;
import emberscope.core.Change;
import emberscope.core.ClassInfo;
import emberscope.core.Finding;
import emberscope.core.Lock;
import emberscope.core.MethodRef;
import emberscope.core.Reach;
import emberscope.core.Rules;
import emberscope.core.Scanner;
import emberscope.core.World;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.stream.Collectors;
import java.util.stream.Stream;

public class Main {
    static final int OK = 0;
    static final int CHANGED = 1;
    static final int FAILED = 2;

    private static final String USAGE = """
            Usage:
              emberscope list JAR...     what is in the jars
              emberscope check JAR...    what the jars can do
              emberscope why APP LIB...  what the first jar can do with the help of the others, and how
              emberscope lock FILE JAR...    accept these jars, and write them down
              emberscope verify FILE JAR...  tell what has changed since then
            JAR can also be a folder. Exit code: 0 all is well, 1 something has changed, 2 something went wrong.""";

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
                    case "lock" -> {
                        LockFile.write(Path.of(rest.getFirst()), new Lock(entries(rest)));
                        return OK;
                    }
                    case "verify" -> {
                        List<Change> changes = LockFile.read(Path.of(rest.getFirst())).compare(entries(rest));
                        changes.forEach(change -> System.out.println(describe(change)));
                        return changes.isEmpty() ? OK : CHANGED;
                    }
                    default -> { }
                }
            }
            System.err.println(USAGE);
            return FAILED;
        } catch (NoSuchFileException e) {
            System.err.println("emberscope: there's no file " + e.getMessage());
            return FAILED;
        } catch (IOException | IllegalArgumentException e) {
            System.err.println("emberscope: " + e.getMessage());
            return FAILED;
        }
    }

    /** Reads on all processors at once. The result has the order of the names, whoever finishes first. */
    private static List<JarInfo> readAll(List<String> names) throws IOException {
        JarReader reader = new JarReader(Limits.NORMAL);
        List<JarInfo> jars = new ArrayList<>();
        try (ExecutorService workers = Executors.newFixedThreadPool(Runtime.getRuntime().availableProcessors())) {
            List<Future<JarInfo>> jobs = new ArrayList<>();
            for (Path jar : find(names)) {
                jobs.add(workers.submit(() -> reader.read(jar)));
            }
            try {
                for (Future<JarInfo> job : jobs) {
                    jars.add(job.get());
                }
            } catch (ExecutionException e) {
                workers.shutdownNow();
                if (e.getCause() instanceof IOException problem) {
                    throw problem;
                }
                throw new IllegalStateException("a mistake in emberscope", e.getCause());
            } catch (InterruptedException e) {
                workers.shutdownNow();
                Thread.currentThread().interrupt();
                throw new IOException("stopped", e);
            }
        }
        return jars;
    }

    /** A folder stands for all jars in it and below. A folder without any is most likely a mistake. */
    private static List<Path> find(List<String> names) throws IOException {
        List<Path> found = new ArrayList<>();
        for (String name : names) {
            Path path = Path.of(name);
            if (Files.isDirectory(path)) {
                try (Stream<Path> files = Files.walk(path)) {
                    List<Path> jars = files.filter(file -> file.toString().endsWith(".jar")).sorted().toList();
                    if (jars.isEmpty()) {
                        throw new IOException("there's no jar in " + name);
                    }
                    found.addAll(jars);
                }
            } else {
                found.add(path);
            }
        }
        return found;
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

    /** The first argument is the lock file, the others are jars. */
    private static List<Lock.Entry> entries(List<String> args) throws IOException {
        Scanner scanner = new Scanner(Rules.standard());
        List<Lock.Entry> entries = new ArrayList<>();
        for (JarInfo jar : readAll(args.subList(1, args.size()))) {
            Set<Capability> can = scanner.scan(jar.classes()).stream().map(Finding::capability).collect(Collectors.toSet());
            entries.add(new Lock.Entry(jar.fileName(), jar.sha256(), can));
        }
        return entries;
    }

    private static String describe(Change change) {
        return switch (change) {
            case Change.Added added -> "NEW      " + added.file() + list(", can do: ", added.can());
            case Change.Removed removed -> "GONE     " + removed.file();
            case Change.Updated updated -> "UPDATED  " + updated.from() + " -> " + updated.to() + list(", and it's new that it can do: ", updated.gained());
            case Change.Swapped swapped -> "SWAPPED  " + swapped.file() + " has the same name and other content!" + list(" It's new that it can do: ", swapped.gained());
        };
    }

    private static String list(String title, Set<Capability> capabilities) {
        return capabilities.isEmpty() ? "" : title + capabilities.stream().map(Capability::name).collect(Collectors.joining(", "));
    }
}
```
:::

:::solution src/main/java/emberscope/core/ClassInfo.java
```java
package emberscope.core;

import java.util.List;
import java.util.stream.Stream;

/** What emberscope needs to know about one class. */
public record ClassInfo(String name, int javaVersion, String superclass, List<String> interfaces, List<MethodInfo> methods) {
    public ClassInfo {
        interfaces = List.copyOf(interfaces);
        methods = List.copyOf(methods);
    }

    /**
     * A jar can hold the same class several times, for different versions of Java, and so can two jars.
     * We can't know which one will run, so we expect the worst of all of them.
     */
    ClassInfo and(ClassInfo other) {
        return new ClassInfo(name, Math.max(javaVersion, other.javaVersion), superclass,
                Stream.of(interfaces, List.of(other.superclass), other.interfaces).flatMap(List::stream).distinct().toList(),
                Stream.concat(methods.stream(), other.methods.stream()).toList());
    }

    public Stream<MethodRef> calls() {
        return methods.stream().flatMap(method -> method.calls().stream());
    }
}
```
:::

:::solution src/main/java/emberscope/core/MethodInfo.java
```java
package emberscope.core;

import java.util.List;
import java.util.stream.Stream;

/** A method, and every method that its code mentions. */
public record MethodInfo(MethodRef ref, boolean isStatic, boolean isNative, List<MethodRef> calls) {
    public MethodInfo {
        calls = List.copyOf(calls);
    }

    /** Two versions of the same method, seen as one that does what both do. */
    MethodInfo and(MethodInfo other) {
        return new MethodInfo(ref, isStatic && other.isStatic, isNative || other.isNative,
                Stream.concat(calls.stream(), other.calls.stream()).distinct().toList());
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
        all.forEach(type -> classes.merge(type.name(), type, ClassInfo::and));
        // Only now do we know all classes. Done once for each class, not again for every call.
        for (ClassInfo type : classes.values()) {
            type.methods().forEach(method -> methods.merge(method.ref(), method, MethodInfo::and));
            parents(type).forEach(parent -> children.computeIfAbsent(parent, key -> new ArrayList<>()).add(type));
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

    final JarReader reader = new JarReader(new Limits(10, 5_000, 12_000, 2));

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
    void looksIntoJarsInsideTheJar() throws IOException {
        byte[] inner = Files.readAllBytes(Samples.jar(folder.resolve("inner.jar"), ClassParserTest.TILL));
        Path outer = Samples.zip(folder.resolve("outer.jar"), Map.of("BOOT-INF/lib/inner.jar", inner));
        assertEquals("shop.Till", reader.read(outer).classes().getFirst().name());

        refuses("jars in jars", Map.of("outer.jar", Files.readAllBytes(outer)));
        byte[] bomb = Files.readAllBytes(Samples.zip(folder.resolve("bomb.jar"), Map.of("a.jar", new byte[50_000_000])));
        refuses("unpacks to more than", Map.of("bomb.jar", bomb));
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
    void aSecondVersionOfAClassCannotHide() {
        List<ClassInfo> all = new ArrayList<>(ScannerTest.classes("class Main { static void main() { Kit.go(); } } class Kit { static void go() { } }"));
        all.addAll(ScannerTest.classes("class Kit { static void go() %s }".formatted(EXEC)));
        assertEquals("[PROCESS]", from(all).keySet().toString());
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

:::solution src/test/java/emberscope/app/MainTest.java
```java
package emberscope.app;

import static org.junit.jupiter.api.Assertions.assertEquals;

import emberscope.Samples;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/** The exit code is what a build looks at, so it's what we test. */
class MainTest {
    @TempDir
    Path folder;

    private int run(String... args) {
        return Main.run(List.of(args));
    }

    @Test
    void theExitCodeTellsTheTruth() throws IOException {
        String lock = folder.resolve("emberscope.lock").toString();
        Path lib = Files.createDirectory(folder.resolve("lib"));
        assertEquals(2, run("lock", lock, lib.toString()), "an empty folder");

        Samples.jar(lib.resolve("kit-1.0.jar"), "class Kit { }");
        assertEquals(2, run("verify", lock, lib.toString()), "no lock yet");
        assertEquals(0, run("lock", lock, lib.toString()));
        assertEquals(0, run("verify", lock, lib.toString()));

        Samples.jar(lib.resolve("kit-1.0.jar"), "class Kit { int swapped; }");
        assertEquals(1, run("verify", lock, lib.toString()));

        Files.writeString(lib.resolve("letter.jar"), "Dear Ada");
        assertEquals(2, run("verify", lock, lib.toString()), "a file that isn't a jar");
        assertEquals(2, run());
        assertEquals(2, run("verify"));
    }
}
```
:::

## Self-check

**Q1.** Why did emberscope miss the code in the multi-release jar?

:::answer
It found two classes with the same name and kept only the first. Which one runs depends on the version of Java, so it has to consider both.
:::

**Q2.** Why do all inner jars share one budget?

:::answer
With a budget for each, an attacker packs a thousand small jars and gets a thousand budgets. The limit has to hold for the whole file that you were given.
:::

**Q3.** Why is an empty folder an error?

:::answer
Because it's almost certainly a mistake, such as a typo or a step that didn't run. "Nothing found" would look exactly like "all is well".
:::

## Checkpoint

Level 1 is done. You've built a program of a thousand lines that has a shape, that can be changed without fear, and that holds against people who want to fool it.

Take it to one of your own projects: lock its libraries, and read what they can do. In level 2, your program won't end after a second. **flamewarden** will run for weeks and sign people in, while others try to get in without a password. Next: [the door](/tracks/java-full-scale/f2-1-sign-in).

---
title: "F1.1: What's in the jar"
group: "Level 1: Solid (emberscope)"
summary: Start the library scanner - read the classes out of a jar that may have been made to hurt you, and find a bug in Java itself on the way.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

Your program uses libraries, and those use others. Every one of them runs with all the rights of your program. Java once had a guard inside, the Security Manager, that could forbid a library to open files. Since Java 24 it's [permanently disabled](https://openjdk.org/jeps/486). So the question is one you have to ask before: **what can this library do?**

**emberscope** answers it. By the end of level 1, it tells you that the innocent text library in your project can run scripts, and shows you the way there, method by method. It notices when a library is swapped for another one, or can suddenly do more than last week.

First it has to look inside:

```text
$ emberscope list lab/lib/commons-text-1.9.jar lab/lib/sqlite-jdbc-3.55.0.0.jar
commons-text-1.9.jar
  sha256   0812f284ac5dd0d617461d9a2ab6ac6811137f25122dfffd4788a4871e732d00
  newest   Java 8
  classes  135 with 1,196 methods and 4,039 calls
sqlite-jdbc-3.55.0.0.jar
  sha256   e3c658125a6faf6399baa84bb4418c739f4eab8266be9648c0c1a0df97ec2c0f
  newest   Java 9
  classes  130 with 1,693 methods and 4,635 calls
```

## What you'll learn

- Splitting a program into a core that decides and an edge that touches the world
- Reading class files with Java's own Class-File API
- Limits on everything that a stranger controls
- Finding the errors nobody thought of, with 100,000 broken files

## Break it: two megabytes that fill your memory

A jar is a ZIP file, so reading it looks like ten lines:

```java
import java.util.zip.*;

void main(String[] args) throws Exception {
    try (ZipFile zip = new ZipFile(args[0])) {
        for (ZipEntry entry : Collections.list(zip.entries())) {
            byte[] bytes = zip.getInputStream(entry).readAllBytes();
            IO.println(entry.getName() + ": " + bytes.length + " bytes");
        }
    }
}
```

It works with every library you have. Now make one that isn't a library:

```java
import java.util.zip.*;

void main() throws Exception {
    try (ZipOutputStream zip = new ZipOutputStream(new FileOutputStream("bomb.jar"))) {
        zip.putNextEntry(new ZipEntry("Bomb.class"));
        byte[] nothing = new byte[1_000_000];
        for (int i = 0; i < 2_000; i++) {
            zip.write(nothing);
        }
    }
    IO.println("bomb.jar: " + Files.size(Path.of("bomb.jar")) + " bytes");
}
```

```text
$ java MakeBomb.java
bomb.jar: 1944047 bytes
```

```text
$ java -Xmx512m NaiveRead.java bomb.jar
Exception in thread "main" java.lang.OutOfMemoryError: Java heap space
	at java.base/java.io.InputStream.readNBytes(InputStream.java:407)
	at java.base/java.io.InputStream.readAllBytes(InputStream.java:348)
	at NaiveRead.main(NaiveRead.java:6)
```

Two billion zeros pack down to 1.9 megabytes. The program unpacks them and is dead. A program that looks at suspicious files is the first one that gets to see hostile ones. If the scanner can be knocked over, the attacker sends the bomb first and the real thing afterwards.

"But the ZIP says how large each file will be!" It does. The attacker wrote that number too.

## Step 1: the shape

Make a Maven project called `emberscope` as in [JV10](/tracks/java-foundations/jv10-maven-and-tests), with the `pom.xml` from [the files](#the-files). It has two packages:

```text
emberscope.app     the edge:  reads files, prints, knows the clock
    |
    v
emberscope.core    the core:  decides. No files, no network
```

**The core gets values and returns values.** A test for it is one line. When something is wrong, you know where to look: either a wrong value came in, or the core made a mistake with a right one.

And here's a rule for this program in particular: **no libraries**, except for the tests. A tool that judges libraries shouldn't have to trust any.

You also need something to look at. Make a folder `lab` in the project, and get a few well-known libraries:

```bash
mvn dependency:copy -Dartifact=org.apache.commons:commons-text:1.9 -DoutputDirectory=lab/lib
mvn dependency:copy -Dartifact=org.apache.commons:commons-lang3:3.11 -DoutputDirectory=lab/lib
mvn dependency:copy -Dartifact=tools.jackson.core:jackson-core:3.3.1 -DoutputDirectory=lab/lib
mvn dependency:copy -Dartifact=tools.jackson.core:jackson-databind:3.3.1 -DoutputDirectory=lab/lib
mvn dependency:copy -Dartifact=org.xerial:sqlite-jdbc:3.55.0.0 -DoutputDirectory=lab/lib
```

The two commons libraries are old on purpose. We only look at them and never run them.

## Step 2: what do we want to know?

Before you read anything, decide what you need. A `.class` file has hundreds of details. We need these:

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

    public Stream<MethodRef> calls() {
        return methods.stream().flatMap(method -> method.calls().stream());
    }
}
```

```java
package emberscope.core;

import java.util.List;

/** A method, and every method that its code mentions. */
public record MethodInfo(MethodRef ref, boolean isStatic, boolean isNative, List<MethodRef> calls) {
    public MethodInfo {
        calls = List.copyOf(calls);
    }
}
```

```java
public record MethodRef(String owner, String name, String type) implements Comparable<MethodRef> {
    private static final Comparator<MethodRef> ORDER =
            Comparator.comparing(MethodRef::owner).thenComparing(MethodRef::name).thenComparing(MethodRef::type);

    @Override
    public int compareTo(MethodRef other) {
        return ORDER.compare(this, other);
    }

    @Override
    public String toString() {
        return owner + "." + name;
    }
}
```

A method is only named exactly when you give all three: the class, the name, and the types. `println(int)` and `println(String)` are two different methods. The types are written the way the JVM does it: `(Ljava/lang/String;)V` takes a `String` and returns nothing.

`List.copyOf` makes the records impossible to change afterwards. We'll soon read many jars at once, and values that never change can't be spoiled by another thread.

## Step 3: read a class without running it

Never load a class to look at it. `Class.forName` runs its static block, and then the stranger's code is already running. We read the bytes, with the [Class-File API](https://openjdk.org/jeps/484) that is part of Java since version 24:

```java
public static ClassInfo parse(byte[] bytes) throws BadClassException {
    try {
        // Everything is read here and copied into our own types. The library reads lazily,
        // so a broken class could otherwise blow up much later, somewhere else.
        ClassModel model = ClassFile.of().parse(bytes);
        String name = dotted(model.thisClass().asInternalName());
        List<MethodInfo> methods = new ArrayList<>();
        for (MethodModel method : model.methods()) {
            methods.add(readMethod(name, method));
        }
        return new ClassInfo(
                name,
                model.majorVersion() - VERSION_OF_JAVA_1,
                model.superclass().map(ClassEntry::asInternalName).map(ClassParser::dotted).orElse(""),
                model.interfaces().stream().map(ClassEntry::asInternalName).map(ClassParser::dotted).toList(),
                methods);
    } catch (RuntimeException e) {
        // Usually an IllegalArgumentException. But 100,000 broken classes also found a ClassCastException.
        throw new BadClassException("not a readable class", e);
    }
}
```
```java
private static MethodInfo readMethod(String owner, MethodModel method) {
    List<MethodRef> calls = new ArrayList<>();
    method.code().ifPresent(code -> {
        for (CodeElement element : code) {
            switch (element) {
                case InvokeInstruction call ->
                    calls.add(new MethodRef(dotted(call.owner().asInternalName()), call.name().stringValue(), call.type().stringValue()));
                case InvokeDynamicInstruction lambda -> addHandles(lambda.bootstrapArgs(), calls);
                default -> { }
            }
        }
    });
    MethodRef ref = new MethodRef(owner, method.methodName().stringValue(), method.methodType().stringValue());
    return new MethodInfo(ref, method.flags().has(AccessFlag.STATIC), method.flags().has(AccessFlag.NATIVE), calls);
}
```

`ClassModel` is the class, and going through a method's `code` gives you its instructions, one after another. Of the more than twenty kinds, we need two:

- `InvokeInstruction` is a call.
- `InvokeDynamicInstruction` is what a lambda or a method reference turns into. It isn't a call yet, but it hands a method to somebody who will call it. The next lesson shows what happens if you forget it.

Why copy everything into our own records, when `ClassModel` already has it all? The library is **lazy**: it reads a part only when you ask for it. If the class is damaged, the exception comes when you ask, perhaps much later and in a place where nobody expects one. We ask for everything here, inside one `try`. What comes out is complete, or nothing does.

## Step 4: a jar has a budget

```java
package emberscope.app;

/** How much one jar may cost us. Far more than an honest jar needs, far less than would hurt. */
public record Limits(int entries, int classBytes, long totalBytes) {
    public static final Limits NORMAL = new Limits(100_000, 4_000_000, 500_000_000);
}
```

The largest class in a normal library has less than a megabyte. The limits are far above that, so honest jars never notice them. They're a parameter and not constants in the code, so a test can use tiny ones.

```java
public JarInfo read(Path jar) throws IOException {
    List<ClassInfo> classes = new ArrayList<>();
    try (ZipFile zip = new ZipFile(jar.toFile())) {
        if (zip.size() > limits.entries()) {
            throw new BadJarException(jar, "more than " + limits.entries() + " entries");
        }
        Set<String> seen = new HashSet<>();
        long total = 0;
        for (ZipEntry entry : Collections.list(zip.entries())) {
            if (!entry.getName().endsWith(".class")) {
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
            classes.add(parse(jar, entry, bytes));
        }
    }
    return new JarInfo(jar.getFileName().toString(), sha256(jar), classes);
}
```
```java
private byte[] readLimited(Path jar, ZipFile zip, ZipEntry entry) throws IOException {
    try (InputStream in = zip.getInputStream(entry)) {
        byte[] bytes = in.readNBytes(limits.classBytes() + 1);
        if (bytes.length > limits.classBytes()) {
            throw new BadJarException(jar, entry.getName() + " is larger than " + limits.classBytes() + " bytes");
        }
        return bytes;
    }
}
```

- `readNBytes(limit + 1)` reads one byte more than allowed. If it gets that byte, the entry is too large. It never asks the file how large it is.
- **Three limits**, because each stops a different attack: one huge entry, many large ones, and a million tiny ones.
- **The same name twice** is refused. One program would look at the first one, another would run the second.
- **Any problem refuses the whole jar.** We could skip a class that we can't read and carry on. Then an attacker damages exactly the class that we shouldn't see, and our report says that all is well.

```text
$ emberscope list lab/bomb.jar
emberscope: bomb.jar: Bomb.class is larger than 4000000 bytes
```

## Step 5: a message is output too

`BadJarException` shows names from inside the jar. A name can hold any character, also those that a terminal obeys: clear the screen, change the title, or write "all is well" in green. So whatever comes from a jar is cleaned before it's printed:

```java
static String printable(String text) {
    String clean = text.replaceAll("[^ -~]", "?");
    return clean.length() <= 200 ? clean : clean.substring(0, 200) + "...";
}
```

## Step 6: break it 100,000 times

Which exception does the Class-File API throw for a damaged class? The documentation says `IllegalArgumentException`. My first version caught that one and `IndexOutOfBoundsException`, to be on the safe side. Then I let a test damage a good class again and again:

```java
void aBrokenClassNeverFailsInAnyOtherWay() {
    byte[] good = till();
    Random random = new Random(11);
    int refused = 0;
    for (int i = 0; i < 100_000; i++) {
        byte[] broken = good.clone();
        for (int n = random.nextInt(4); n >= 0; n--) {
            broken[random.nextInt(broken.length)] = (byte) random.nextInt(256);
        }
        try {
            ClassParser.parse(broken);
        } catch (BadClassException expected) {
            refused++;
        }
    }
    assertTrue(refused > 10_000, "only " + refused + " were refused");
}
```

The test failed within a second:

```text
java.lang.ClassCastException: class jdk.internal.classfile.impl.CodeImpl cannot
be cast to class java.lang.classfile.MethodModel
```

That's a bug in Java itself. Of 300,000 broken classes, 166,000 were refused with the documented exception, and **15** with this one. No example that you think up would have found it. In a scanner, it would have been the hole: one strange class, an exception that nobody expects, and the nightly check is dead.

So this is one of the rare places where catching every `RuntimeException` is right. It stands at a border, around a single call, and the exception isn't swallowed but turned into ours, with the cause attached.

> [!NOTE]
> The seed of `Random` is fixed, so the same 100,000 files come each time and a failure can be repeated. The last line of the test matters as well. If somebody changes the test so that nothing is damaged any more, it would pass forever without testing anything.

## Step 7: samples without files

The tests need class files with certain content. You could put some into the project, but then nobody can see what's in them. `Samples` compiles a source in memory instead, with the compiler that comes with the JDK. A test then says what it's about:

```java
void readsNamesAndCalls() throws BadClassException {
    ClassInfo till = ClassParser.parse(till());
    assertEquals("shop.Till", till.name());
    assertEquals(Runtime.version().feature(), till.javaVersion());
    assertEquals("java.util.ArrayList", till.superclass());
    assertEquals(List.of("java.lang.Runnable"), till.interfaces());
    assertEquals(
            List.of("java.util.ArrayList.<init>", "shop.Till.add", "shop.Till.beep", "java.util.List.add"),
            till.calls().map(MethodRef::toString).toList());
    assertTrue(till.methods().stream().anyMatch(method -> method.isNative() && method.isStatic()));
}
```

```text
$ mvn test
[INFO] Tests run: 7, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

> [!TIP]
> To write `emberscope` as in this lesson, make a short name for it: `alias emberscope='java -jar target/emberscope-1.0.0.jar'`. Build it with `mvn package`.

## Practice

**1.** The list says "newest Java 23" for jackson-core, but the library runs on Java 17. Find out why. `unzip -l` shows you what's in it.

:::answer
There's a folder `META-INF/versions/` with classes for newer versions of Java. An older Java ignores them. It's called a multi-release jar, and it means that **the same jar runs different code on different computers**. Keep that in mind until F1.5.
:::

**2.** Write a test which proves that a jar with the same entry twice is refused. `ZipOutputStream` won't write such a file. How do you get one?

:::hint
Write a jar with `A.class` and `B.class`. A name in a ZIP file is just bytes, and both names have the same length.
:::

:::solution
```java
@Test
void refusesTheSameNameTwice() throws IOException {
    Path jar = Samples.zip(folder.resolve("twice.jar"), Map.of("A.class", ClassParserTest.till(), "B.class", ClassParserTest.till()));
    String bytes = Files.readString(jar, StandardCharsets.ISO_8859_1).replace("B.class", "A.class");
    Files.writeString(jar, bytes, StandardCharsets.ISO_8859_1);
    assertTrue(assertThrows(BadJarException.class, () -> reader.read(jar)).getMessage().contains("twice"));
}
```

ISO 8859-1 maps each byte to one character and back, so nothing else in the file changes.
:::

**3.** `read` computes the SHA-256 after it has read the classes. What could an attacker do who can write to the folder at the same time? How would you prevent it?

:::answer
Swap the file in between. Then the hash belongs to one file and the classes to another. Copy the jar to a place where only you can write, and do both with the copy. For our purpose it's enough to know the limit: whoever can write to your project folder has easier ways to hurt you.
:::

## The files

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
  <artifactId>emberscope</artifactId>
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
              <mainClass>emberscope.app.Main</mainClass>
            </manifest>
          </archive>
        </configuration>
      </plugin>
    </plugins>
  </build>
</project>
```
:::

:::solution src/main/java/emberscope/app/BadJarException.java
```java
package emberscope.app;

import java.io.IOException;
import java.nio.file.Path;

/** A jar that we refuse to look at any further, and why. */
public class BadJarException extends IOException {
    private static final long serialVersionUID = 1;

    public BadJarException(Path jar, String problem) {
        super(jar.getFileName() + ": " + printable(problem));
    }

    /** Names inside a jar come from a stranger, and a terminal obeys certain characters. */
    static String printable(String text) {
        String clean = text.replaceAll("[^ -~]", "?");
        return clean.length() <= 200 ? clean : clean.substring(0, 200) + "...";
    }
}
```
:::

:::solution src/main/java/emberscope/app/JarInfo.java
```java
package emberscope.app;

import emberscope.core.ClassInfo;
import java.util.List;

/** A jar as we found it on the disk. */
public record JarInfo(String fileName, String sha256, List<ClassInfo> classes) {
    public JarInfo {
        classes = List.copyOf(classes);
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
        try (ZipFile zip = new ZipFile(jar.toFile())) {
            if (zip.size() > limits.entries()) {
                throw new BadJarException(jar, "more than " + limits.entries() + " entries");
            }
            Set<String> seen = new HashSet<>();
            long total = 0;
            for (ZipEntry entry : Collections.list(zip.entries())) {
                if (!entry.getName().endsWith(".class")) {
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
                classes.add(parse(jar, entry, bytes));
            }
        }
        return new JarInfo(jar.getFileName().toString(), sha256(jar), classes);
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
public record Limits(int entries, int classBytes, long totalBytes) {
    public static final Limits NORMAL = new Limits(100_000, 4_000_000, 500_000_000);
}
```
:::

:::solution src/main/java/emberscope/app/Main.java
```java
package emberscope.app;

import emberscope.core.ClassInfo;
import java.io.IOException;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.util.List;

public class Main {
    static final int OK = 0;
    static final int FAILED = 2;

    public static void main(String[] args) {
        System.exit(run(List.of(args)));
    }

    static int run(List<String> args) {
        if (args.size() < 2 || !args.getFirst().equals("list")) {
            System.err.println("Usage: emberscope list JAR...");
            return FAILED;
        }
        JarReader reader = new JarReader(Limits.NORMAL);
        try {
            for (String name : args.subList(1, args.size())) {
                print(reader.read(Path.of(name)));
            }
            return OK;
        } catch (NoSuchFileException e) {
            System.err.println("emberscope: there's no file " + e.getMessage());
            return FAILED;
        } catch (IOException e) {
            System.err.println("emberscope: " + e.getMessage());
            return FAILED;
        }
    }

    private static void print(JarInfo jar) {
        int java = jar.classes().stream().mapToInt(ClassInfo::javaVersion).max().orElse(0);
        long methods = jar.classes().stream().mapToLong(type -> type.methods().size()).sum();
        long calls = jar.classes().stream().flatMap(ClassInfo::calls).count();
        System.out.println(jar.fileName());
        System.out.println("  sha256   " + jar.sha256());
        System.out.println("  newest   Java " + java);
        System.out.printf("  classes  %,d with %,d methods and %,d calls%n", jar.classes().size(), methods, calls);
    }
}
```
:::

:::solution src/main/java/emberscope/core/BadClassException.java
```java
package emberscope.core;

/** The bytes aren't a class that emberscope can read. */
public class BadClassException extends Exception {
    private static final long serialVersionUID = 1;

    public BadClassException(String message, Throwable cause) {
        super(message, cause);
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

    public Stream<MethodRef> calls() {
        return methods.stream().flatMap(method -> method.calls().stream());
    }
}
```
:::

:::solution src/main/java/emberscope/core/ClassParser.java
```java
package emberscope.core;

import java.lang.classfile.ClassFile;
import java.lang.classfile.ClassModel;
import java.lang.classfile.CodeElement;
import java.lang.classfile.MethodModel;
import java.lang.classfile.constantpool.ClassEntry;
import java.lang.classfile.instruction.InvokeDynamicInstruction;
import java.lang.classfile.instruction.InvokeInstruction;
import java.lang.constant.ClassDesc;
import java.lang.constant.ConstantDesc;
import java.lang.constant.DirectMethodHandleDesc;
import java.lang.reflect.AccessFlag;
import java.util.ArrayList;
import java.util.List;

/** Turns the bytes of a .class file into a ClassInfo. It never runs any of the code. */
public final class ClassParser {
    private static final int VERSION_OF_JAVA_1 = 44;

    private ClassParser() {}

    public static ClassInfo parse(byte[] bytes) throws BadClassException {
        try {
            // Everything is read here and copied into our own types. The library reads lazily,
            // so a broken class could otherwise blow up much later, somewhere else.
            ClassModel model = ClassFile.of().parse(bytes);
            String name = dotted(model.thisClass().asInternalName());
            List<MethodInfo> methods = new ArrayList<>();
            for (MethodModel method : model.methods()) {
                methods.add(readMethod(name, method));
            }
            return new ClassInfo(
                    name,
                    model.majorVersion() - VERSION_OF_JAVA_1,
                    model.superclass().map(ClassEntry::asInternalName).map(ClassParser::dotted).orElse(""),
                    model.interfaces().stream().map(ClassEntry::asInternalName).map(ClassParser::dotted).toList(),
                    methods);
        } catch (RuntimeException e) {
            // Usually an IllegalArgumentException. But 100,000 broken classes also found a ClassCastException.
            throw new BadClassException("not a readable class", e);
        }
    }

    private static MethodInfo readMethod(String owner, MethodModel method) {
        List<MethodRef> calls = new ArrayList<>();
        method.code().ifPresent(code -> {
            for (CodeElement element : code) {
                switch (element) {
                    case InvokeInstruction call ->
                        calls.add(new MethodRef(dotted(call.owner().asInternalName()), call.name().stringValue(), call.type().stringValue()));
                    case InvokeDynamicInstruction lambda -> addHandles(lambda.bootstrapArgs(), calls);
                    default -> { }
                }
            }
        });
        MethodRef ref = new MethodRef(owner, method.methodName().stringValue(), method.methodType().stringValue());
        return new MethodInfo(ref, method.flags().has(AccessFlag.STATIC), method.flags().has(AccessFlag.NATIVE), calls);
    }

    /** A lambda or a method reference such as Runtime::exec is no call yet, but it hands the method to somebody. */
    private static void addHandles(List<ConstantDesc> arguments, List<MethodRef> calls) {
        for (ConstantDesc argument : arguments) {
            if (argument instanceof DirectMethodHandleDesc handle && handle.lookupDescriptor().startsWith("(")) {
                calls.add(new MethodRef(nameOf(handle.owner()), handle.methodName(), handle.lookupDescriptor()));
            }
        }
    }

    private static String nameOf(ClassDesc type) {
        String descriptor = type.descriptorString();
        return descriptor.startsWith("L") ? dotted(descriptor.substring(1, descriptor.length() - 1)) : descriptor;
    }

    private static String dotted(String internalName) {
        return internalName.replace('/', '.');
    }
}
```
:::

:::solution src/main/java/emberscope/core/MethodInfo.java
```java
package emberscope.core;

import java.util.List;

/** A method, and every method that its code mentions. */
public record MethodInfo(MethodRef ref, boolean isStatic, boolean isNative, List<MethodRef> calls) {
    public MethodInfo {
        calls = List.copyOf(calls);
    }
}
```
:::

:::solution src/main/java/emberscope/core/MethodRef.java
```java
package emberscope.core;

import java.util.Comparator;

/** Names one method exactly: the class it belongs to, its name, and its parameter and return types. */
public record MethodRef(String owner, String name, String type) implements Comparable<MethodRef> {
    private static final Comparator<MethodRef> ORDER =
            Comparator.comparing(MethodRef::owner).thenComparing(MethodRef::name).thenComparing(MethodRef::type);

    @Override
    public int compareTo(MethodRef other) {
        return ORDER.compare(this, other);
    }

    @Override
    public String toString() {
        return owner + "." + name;
    }
}
```
:::

:::solution src/test/java/emberscope/ClassParserTest.java
```java
package emberscope;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import emberscope.core.BadClassException;
import emberscope.core.ClassInfo;
import emberscope.core.ClassParser;
import emberscope.core.MethodRef;
import java.util.List;
import java.util.Random;
import org.junit.jupiter.api.Test;

class ClassParserTest {
    static final String TILL = """
            package shop;
            class Till extends java.util.ArrayList<String> implements Runnable {
                public void run() { add("mug"); }
                static native void beep();
                void later(java.util.List<Runnable> jobs) { jobs.add(Till::beep); }
            }
            """;

    static byte[] till() {
        return Samples.compile(TILL).get("shop.Till");
    }

    @Test
    void readsNamesAndCalls() throws BadClassException {
        ClassInfo till = ClassParser.parse(till());
        assertEquals("shop.Till", till.name());
        assertEquals(Runtime.version().feature(), till.javaVersion());
        assertEquals("java.util.ArrayList", till.superclass());
        assertEquals(List.of("java.lang.Runnable"), till.interfaces());
        assertEquals(
                List.of("java.util.ArrayList.<init>", "shop.Till.add", "shop.Till.beep", "java.util.List.add"),
                till.calls().map(MethodRef::toString).toList());
        assertTrue(till.methods().stream().anyMatch(method -> method.isNative() && method.isStatic()));
    }

    @Test
    void refusesNonsense() {
        assertThrows(BadClassException.class, () -> ClassParser.parse(new byte[0]));
        assertThrows(BadClassException.class, () -> ClassParser.parse("not a class at all".getBytes()));
    }

    @Test
    void aBrokenClassNeverFailsInAnyOtherWay() {
        byte[] good = till();
        Random random = new Random(11);
        int refused = 0;
        for (int i = 0; i < 100_000; i++) {
            byte[] broken = good.clone();
            for (int n = random.nextInt(4); n >= 0; n--) {
                broken[random.nextInt(broken.length)] = (byte) random.nextInt(256);
            }
            try {
                ClassParser.parse(broken);
            } catch (BadClassException expected) {
                refused++;
            }
        }
        assertTrue(refused > 10_000, "only " + refused + " were refused");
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

:::solution src/test/java/emberscope/Samples.java
```java
package emberscope;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.net.URI;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;
import javax.tools.FileObject;
import javax.tools.ForwardingJavaFileManager;
import javax.tools.JavaCompiler;
import javax.tools.JavaFileManager;
import javax.tools.JavaFileObject;
import javax.tools.SimpleJavaFileObject;
import javax.tools.ToolProvider;

/** Compiles small sources in memory and packs jars, so that the tests need no files from outside. */
public final class Samples {
    private Samples() {}

    /** Class files by name, such as shop.Till. */
    public static Map<String, byte[]> compile(String source) {
        JavaCompiler compiler = ToolProvider.getSystemJavaCompiler();
        Map<String, ByteArrayOutputStream> out = new TreeMap<>();
        JavaFileManager memory = new ForwardingJavaFileManager<>(compiler.getStandardFileManager(null, null, null)) {
            @Override
            public JavaFileObject getJavaFileForOutput(Location where, String name, JavaFileObject.Kind kind, FileObject from) {
                return new SimpleJavaFileObject(URI.create("mem:///" + name), kind) {
                    @Override
                    public OutputStream openOutputStream() {
                        return out.computeIfAbsent(name, key -> new ByteArrayOutputStream());
                    }
                };
            }
        };
        JavaFileObject file = new SimpleJavaFileObject(URI.create("mem:///Sample.java"), JavaFileObject.Kind.SOURCE) {
            @Override
            public CharSequence getCharContent(boolean ignoreErrors) {
                return source;
            }
        };
        if (!compiler.getTask(null, memory, null, List.of("-proc:none"), null, List.of(file)).call()) {
            throw new IllegalArgumentException("the sample doesn't compile");
        }
        Map<String, byte[]> classes = new TreeMap<>();
        out.forEach((name, bytes) -> classes.put(name, bytes.toByteArray()));
        return classes;
    }

    public static Path jar(Path file, String source) throws IOException {
        Map<String, byte[]> entries = new TreeMap<>();
        compile(source).forEach((name, bytes) -> entries.put(name.replace('.', '/') + ".class", bytes));
        return zip(file, entries);
    }

    public static Path zip(Path file, Map<String, byte[]> entries) throws IOException {
        try (ZipOutputStream zip = new ZipOutputStream(Files.newOutputStream(file))) {
            for (Map.Entry<String, byte[]> entry : entries.entrySet()) {
                zip.putNextEntry(new ZipEntry(entry.getKey()));
                zip.write(entry.getValue());
            }
        }
        return file;
    }
}
```
:::

## Self-check

**Q1.** Why does the scanner refuse a jar if a single class in it is damaged?

:::answer
Otherwise the attacker decides what we see: they damage the class that would give them away. "I couldn't read it" must never look like "there's nothing there".
:::

**Q2.** Why does `ClassParser` copy everything into records at once?

:::answer
The library reads lazily, so errors would show up later and in other places. After `parse`, the data is complete and can't change or fail any more.
:::

**Q3.** What did the test with random damage find that examples wouldn't have found?

:::answer
An exception that isn't in the documentation, from a bug in Java. You can only write examples for problems that you think of.
:::

## Checkpoint

You can look into any jar, and no jar can hurt you. Next: [what can it do?](/tracks/java-full-scale/f1-2-powers) You'll find a library that starts programs, and one that reads your scripts aloud to the computer.

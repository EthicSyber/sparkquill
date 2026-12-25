---
title: "F1.2: What can it do?"
group: "Level 1: Solid (emberscope)"
summary: Turn a list of calls into plain words - this library starts programs, that one reads files - with rules as data and calls that hide in lambdas.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

```text
$ emberscope check lab/lib/commons-text-1.9.jar lab/lib/sqlite-jdbc-3.55.0.0.jar
commons-text-1.9.jar
  SCRIPT          1  runs scripts that it gets as text
                     such as org.apache.commons.text.lookup.ScriptStringLookup.lookup
  NETWORK         2  talks to other computers
                     such as org.apache.commons.text.lookup.DnsStringLookup.lookup
  FILES           3  reads or writes files
                     such as org.apache.commons.text.lookup.FileStringLookup.lookup
  ENVIRONMENT     1  reads environment variables, where secrets often are
                     such as org.apache.commons.text.lookup.StringLookupFactory.<clinit>
sqlite-jdbc-3.55.0.0.jar
  PROCESS         3  starts other programs
                     such as org.sqlite.util.OSInfo.resolveArmArchType
  NATIVE         64  runs machine code, past all of Java's checks
                     such as org.sqlite.SQLiteJDBCLoader.loadNativeLibrary
  NETWORK         9  talks to other computers
                     such as org.sqlite.SQLiteConnection.extractResource
  FILES          20  reads or writes files
                     such as org.sqlite.util.OSInfo.isMusl
  REFLECTION      3  calls methods by name, so a scanner can't see which
                     such as org.sqlite.util.LoggerFactory.<clinit>
```

A library for texts that runs scripts and talks to other computers. That's worth a question.

## What you'll learn

- Rules in a file, checked strictly
- Finding methods that are handed over and not called
- Judging false alarms by looking at real code
- Letting the program check its own design

## Break it: just search for it

Whoever starts a program needs `Runtime.exec` or `ProcessBuilder`. The names stand in the class file. So search for them:

```java
import java.util.zip.*;

void main(String[] args) throws Exception {
    for (String jar : args) {
        int suspicious = 0;
        try (ZipFile zip = new ZipFile(jar)) {
            for (ZipEntry entry : Collections.list(zip.entries())) {
                String text = new String(zip.getInputStream(entry).readAllBytes(), StandardCharsets.ISO_8859_1);
                if (text.contains("java/lang/Runtime") || text.contains("java/lang/ProcessBuilder")) {
                    suspicious++;
                }
            }
        }
        IO.println("%-28s %d classes may start programs".formatted(Path.of(jar).getFileName(), suspicious));
    }
}
```

```text
$ java NaiveSearch.java lib/*.jar
commons-lang3-3.11.jar       15 classes may start programs
commons-text-1.9.jar         5 classes may start programs
jackson-core-3.3.1.jar       10 classes may start programs
jackson-databind-3.3.1.jar   18 classes may start programs
sqlite-jdbc-3.55.0.0.jar     3 classes may start programs
```

All five libraries may start programs, in 51 classes. The truth, as you'll see in a minute: one of them does, in 3 places. The others ask `Runtime` how many processors there are. Many don't even do that: they throw a `RuntimeException`, and that name starts with the same letters.

A tool with that many false alarms is worse than none. After a week, nobody reads it any more, and the three real ones are in there somewhere.

We don't look for names. We look for **calls**, and we have them since F1.1.

## Step 1: words for what it can do

```java
package emberscope.core;

/** Something that code can do to the computer it runs on. */
public enum Capability {
    PROCESS("starts other programs"),
    SCRIPT("runs scripts that it gets as text"),
    LOAD("loads classes that aren't in the jar"),
    NATIVE("runs machine code, past all of Java's checks"),
    DESERIALIZE("reads Java objects, which can run code"),
    NETWORK("talks to other computers"),
    FILES("reads or writes files"),
    ENVIRONMENT("reads environment variables, where secrets often are"),
    REFLECTION("calls methods by name, so a scanner can't see which");

    private final String meaning;

    Capability(String meaning) {
        this.meaning = meaning;
    }

    public String meaning() {
        return meaning;
    }
}
```

The order isn't by accident: the worst come first. An `EnumMap` keeps this order, and so the report starts with what matters most, without any sorting.

## Step 2: the rules are data

Which methods start a program? That's knowledge about Java, not about our program. It'll grow, and somebody who doesn't write Java should be able to check it. So it goes into a text file:

```text
# CAPABILITY  class.method           class.* means every method, class.new the constructor
#             class.method(Type)     only if the first parameter has this type

PROCESS       java.lang.ProcessBuilder.start
PROCESS       java.lang.ProcessBuilder.startPipeline
PROCESS       java.lang.Runtime.exec

SCRIPT        javax.script.ScriptEngine.eval
SCRIPT        javax.script.Compilable.compile
```

Reading such a file has one trap, and it's the one that matters most in this lesson. What do you do with a line that you don't understand?

```java
/** One wrong line spoils everything. A rule that is quietly skipped would look like a harmless library. */
public static Rules parse(String text) {
    Map<String, Capability> rules = new HashMap<>();
    int number = 0;
    for (String line : text.lines().toList()) {
        number++;
        if (line.isBlank() || line.startsWith("#")) {
            continue;
        }
        Matcher parts = LINE.matcher(line.strip());
        if (!parts.matches()) {
            throw new IllegalArgumentException("rules, line " + number + ": " + line);
        }
        String method = parts.group(3).equals("new") ? "<init>" : parts.group(3);
        String key = parts.group(2) + "." + method + Objects.requireNonNullElse(parts.group(4), "");
        if (rules.put(key, Capability.valueOf(parts.group(1))) != null) {
            throw new IllegalArgumentException("rules, line " + number + ": this method was there before");
        }
    }
    return new Rules(rules);
}
```

A program that skips it does so in silence. Somebody writes `PROCES java.lang.Runtime.exec`, and from then on, no library starts programs any more. So **every wrong line stops the program**, with its number.

In class files, a constructor is called `<init>`. In the rules it's `new`, because people read them.

## Step 3: ask for each call

```java
public Optional<Capability> of(MethodRef call) {
    return Stream.of(call.toString(), call + "(" + call.firstParameter() + ")", call.owner() + ".*")
            .map(byMethod::get)
            .filter(Objects::nonNull)
            .findFirst();
}
```

There are three ways to match, from exact to general: this method, this method if its first parameter has that type, or every method of the class.

The one in the middle came later. In my first version, commons-lang3 could "write files", and the example was `ExceptionUtils.getStackTrace`. That sounded wrong, so I looked. It calls `new PrintWriter(writer)`, which writes into memory. Only `new PrintWriter(File)` and `new PrintWriter(String)` open a file. **Look at every false alarm until you know why it happens.** Half of them show you a rule that is too coarse, and the other half aren't false.

The scanner itself is short now:

```java
public List<Finding> scan(Collection<ClassInfo> classes) {
    List<Finding> found = new ArrayList<>();
    for (ClassInfo type : classes) {
        for (MethodInfo method : type.methods()) {
            if (method.isNative()) {
                found.add(new Finding(Capability.NATIVE, method.ref(), method.ref()));
            }
            for (MethodRef call : method.calls()) {
                rules.of(call).ifPresent(capability -> found.add(new Finding(capability, method.ref(), call)));
            }
        }
    }
    return found;
}
```

A method that is marked `native` isn't written in Java at all. It's machine code, and nobody can look inside with our means. That's a finding by itself.

## Step 4: calls that aren't calls

This method starts a program, but there's no call to `start` in it:

```java
Callable<Process> later(ProcessBuilder builder) {
    return builder::start;
}
```

It hands the method over, and somebody else calls it. If you only look at `InvokeInstruction`, you see nothing. A lambda is similar: its code goes into a hidden method, and an `InvokeDynamicInstruction` carries a handle to it. That's what this is for:

```java
/** A lambda or a method reference such as Runtime::exec is no call yet, but it hands the method to somebody. */
private static void addHandles(List<ConstantDesc> arguments, List<MethodRef> calls) {
    for (ConstantDesc argument : arguments) {
        if (argument instanceof DirectMethodHandleDesc handle && handle.lookupDescriptor().startsWith("(")) {
            calls.add(new MethodRef(nameOf(handle.owner()), handle.methodName(), handle.lookupDescriptor()));
        }
    }
}
```

Not every handle is a method. Records use handles to their **fields** for `toString` and `equals`. Those have no types in brackets, and that's what `startsWith("(")` is for. I had forgotten that at first. The next step is how I noticed.

## Step 5: the program checks itself

In F1.1 we said that the core touches no files and no network. Everybody agrees with such a rule, and breaks it on a busy Friday. How do you make sure?

You've just written the tool for it:

```java
void ourOwnCoreTouchesNothing() throws IOException, BadClassException {
    List<ClassInfo> core = new ArrayList<>();
    try (Stream<Path> files = Files.walk(Path.of("target/classes/emberscope/core"))) {
        for (Path file : files.filter(name -> name.toString().endsWith(".class")).toList()) {
            core.add(ClassParser.parse(Files.readAllBytes(file)));
        }
    }
    assertFalse(core.isEmpty());
    assertEquals(List.of(), scanner.scan(core));
}
```

As soon as somebody opens a file in the core, this test fails and says where. It's worth having such a test in every larger program. And note the line `assertFalse(core.isEmpty())`: if the folder moves one day, the test would check nothing and be content.

> [!CHALLENGE]
> Put `System.getenv("DEBUG");` into `Rules.parse` and run the tests. Read the message. Then take it out again.

## Step 6: what a scanner can't see

Be honest about what your tool doesn't know, and say it where people read it.

- **REFLECTION** means: "this code calls methods whose names are only known when it runs". It could be anything. That's why it's on the list, as a warning about our own blind spot.
- **The rules aren't complete.** Java has thousands of methods, and we have about seventy rules. "Nothing on our list" is what the program says. It doesn't say "harmless".
- **It can do this** doesn't mean **it does this**, and it doesn't mean that it's bad. A database has to write files.

That last one is the subject of the next lesson.

```text
$ mvn test
[INFO] Tests run: 17, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** Run `emberscope check` on the libraries of one of your own projects. Take the finding that surprises you most, and find out what it's for.

:::hint
`mvn dependency:copy-dependencies -DoutputDirectory=lib` puts them all into one folder. The sources of most libraries are on GitHub, and the report names the class and the method.
:::

**2.** Add a capability `EXIT` for code that ends the whole program: `System.exit` and `Runtime.halt`. How many lines do you change?

:::solution
One line in `Capability` and two in the rules:

```text
EXIT          java.lang.Runtime.halt
EXIT          java.lang.System.exit
```

```java
EXIT("ends the whole program"),
```

Nothing else, because no other place knows the names of the capabilities. A library that ends your program on its own is a surprise that you'd rather find here than at night.
:::

**3.** Somebody wants an option `--ignore-unknown-rules`, so that old versions of emberscope can read newer files with rules. What do you say?

:::answer
That it would bring back exactly the silent hole. Better: give the file a version in its first line, and refuse a newer one with a message that says what to do: "these rules need emberscope 2".
:::

## The files

:::solution src/main/java/emberscope/app/Main.java
```java
package emberscope.app;

import emberscope.core.Capability;
import emberscope.core.ClassInfo;
import emberscope.core.Finding;
import emberscope.core.Rules;
import emberscope.core.Scanner;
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
              emberscope list JAR...    what is in the jars
              emberscope check JAR...   what the jars can do""";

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
}
```
:::

:::solution src/main/java/emberscope/core/Capability.java
```java
package emberscope.core;

/** Something that code can do to the computer it runs on. */
public enum Capability {
    PROCESS("starts other programs"),
    SCRIPT("runs scripts that it gets as text"),
    LOAD("loads classes that aren't in the jar"),
    NATIVE("runs machine code, past all of Java's checks"),
    DESERIALIZE("reads Java objects, which can run code"),
    NETWORK("talks to other computers"),
    FILES("reads or writes files"),
    ENVIRONMENT("reads environment variables, where secrets often are"),
    REFLECTION("calls methods by name, so a scanner can't see which");

    private final String meaning;

    Capability(String meaning) {
        this.meaning = meaning;
    }

    public String meaning() {
        return meaning;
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
                        calls.add(new MethodRef(dotted(call.owner().asInternalName()), call.name().stringValue(), call.typeSymbol().descriptorString()));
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

:::solution src/main/java/emberscope/core/Finding.java
```java
package emberscope.core;

/** In this place, the code can do this, by calling that. */
public record Finding(Capability capability, MethodRef where, MethodRef call) {}
```
:::

:::solution src/main/java/emberscope/core/MethodRef.java
```java
package emberscope.core;

import java.lang.constant.MethodTypeDesc;
import java.util.Comparator;

/** Names one method exactly: the class it belongs to, its name, and its parameter and return types. */
public record MethodRef(String owner, String name, String type) implements Comparable<MethodRef> {
    private static final Comparator<MethodRef> ORDER =
            Comparator.comparing(MethodRef::owner).thenComparing(MethodRef::name).thenComparing(MethodRef::type);

    /** The simple name of the first parameter's type, such as String, or an empty text. */
    public String firstParameter() {
        MethodTypeDesc types = MethodTypeDesc.ofDescriptor(type);
        return types.parameterCount() == 0 ? "" : types.parameterType(0).displayName();
    }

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

:::solution src/main/java/emberscope/core/Rules.java
```java
package emberscope.core;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Stream;

/** Which method of Java gives which capability. */
public final class Rules {
    private static final Pattern LINE = Pattern.compile("([A-Z]+) +([\\w$.]+)\\.(\\w+|\\*)(\\(\\w+\\))?");

    private final Map<String, Capability> byMethod;

    private Rules(Map<String, Capability> byMethod) {
        this.byMethod = Map.copyOf(byMethod);
    }

    public static Rules standard() {
        try (InputStream in = Rules.class.getResourceAsStream("rules.txt")) {
            return parse(new String(in.readAllBytes(), StandardCharsets.UTF_8));
        } catch (IOException e) {
            throw new IllegalStateException("the rules are part of this program", e);
        }
    }

    /** One wrong line spoils everything. A rule that is quietly skipped would look like a harmless library. */
    public static Rules parse(String text) {
        Map<String, Capability> rules = new HashMap<>();
        int number = 0;
        for (String line : text.lines().toList()) {
            number++;
            if (line.isBlank() || line.startsWith("#")) {
                continue;
            }
            Matcher parts = LINE.matcher(line.strip());
            if (!parts.matches()) {
                throw new IllegalArgumentException("rules, line " + number + ": " + line);
            }
            String method = parts.group(3).equals("new") ? "<init>" : parts.group(3);
            String key = parts.group(2) + "." + method + Objects.requireNonNullElse(parts.group(4), "");
            if (rules.put(key, Capability.valueOf(parts.group(1))) != null) {
                throw new IllegalArgumentException("rules, line " + number + ": this method was there before");
            }
        }
        return new Rules(rules);
    }

    public Optional<Capability> of(MethodRef call) {
        return Stream.of(call.toString(), call + "(" + call.firstParameter() + ")", call.owner() + ".*")
                .map(byMethod::get)
                .filter(Objects::nonNull)
                .findFirst();
    }
}
```
:::

:::solution src/main/java/emberscope/core/Scanner.java
```java
package emberscope.core;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

/** Looks for calls that give a capability. */
public final class Scanner {
    private final Rules rules;

    public Scanner(Rules rules) {
        this.rules = rules;
    }

    public List<Finding> scan(Collection<ClassInfo> classes) {
        List<Finding> found = new ArrayList<>();
        for (ClassInfo type : classes) {
            for (MethodInfo method : type.methods()) {
                if (method.isNative()) {
                    found.add(new Finding(Capability.NATIVE, method.ref(), method.ref()));
                }
                for (MethodRef call : method.calls()) {
                    rules.of(call).ifPresent(capability -> found.add(new Finding(capability, method.ref(), call)));
                }
            }
        }
        return found;
    }
}
```
:::

:::solution src/main/resources/emberscope/core/rules.txt
```text
# CAPABILITY  class.method           class.* means every method, class.new the constructor
#             class.method(Type)     only if the first parameter has this type

PROCESS       java.lang.ProcessBuilder.start
PROCESS       java.lang.ProcessBuilder.startPipeline
PROCESS       java.lang.Runtime.exec

SCRIPT        javax.script.ScriptEngine.eval
SCRIPT        javax.script.Compilable.compile
SCRIPT        javax.tools.JavaCompiler.getTask

LOAD          java.lang.ClassLoader.defineClass
LOAD          java.lang.ClassLoader.new
LOAD          java.lang.invoke.MethodHandles$Lookup.defineClass
LOAD          java.lang.invoke.MethodHandles$Lookup.defineHiddenClass
LOAD          java.net.URLClassLoader.new
LOAD          java.net.URLClassLoader.newInstance

NATIVE        java.lang.Runtime.load
NATIVE        java.lang.Runtime.loadLibrary
NATIVE        java.lang.System.load
NATIVE        java.lang.System.loadLibrary
NATIVE        java.lang.foreign.Linker.downcallHandle
NATIVE        sun.misc.Unsafe.*

DESERIALIZE   java.beans.XMLDecoder.readObject
DESERIALIZE   java.io.ObjectInputStream.readObject
DESERIALIZE   java.io.ObjectInputStream.readUnshared

NETWORK       java.net.DatagramSocket.new
NETWORK       java.net.HttpURLConnection.*
NETWORK       java.net.InetAddress.getAllByName
NETWORK       java.net.InetAddress.getByName
NETWORK       java.net.ServerSocket.new
NETWORK       java.net.Socket.new
NETWORK       java.net.URL.getContent
NETWORK       java.net.URL.openConnection
NETWORK       java.net.URL.openStream
NETWORK       java.net.URLConnection.*
NETWORK       java.net.http.HttpClient.*
NETWORK       java.nio.channels.AsynchronousSocketChannel.open
NETWORK       java.nio.channels.DatagramChannel.open
NETWORK       java.nio.channels.ServerSocketChannel.open
NETWORK       java.nio.channels.SocketChannel.open
NETWORK       javax.naming.Context.lookup
NETWORK       javax.naming.InitialContext.lookup
NETWORK       javax.net.SocketFactory.createSocket

FILES         java.io.File.createNewFile
FILES         java.io.File.createTempFile
FILES         java.io.File.delete
FILES         java.io.File.deleteOnExit
FILES         java.io.File.list
FILES         java.io.File.listFiles
FILES         java.io.File.mkdir
FILES         java.io.File.mkdirs
FILES         java.io.File.renameTo
FILES         java.io.FileInputStream.new
FILES         java.io.FileOutputStream.new
FILES         java.io.FileReader.new
FILES         java.io.FileWriter.new
FILES         java.io.PrintStream.new(File)
FILES         java.io.PrintStream.new(String)
FILES         java.io.PrintWriter.new(File)
FILES         java.io.PrintWriter.new(String)
FILES         java.io.RandomAccessFile.new
FILES         java.nio.channels.AsynchronousFileChannel.open
FILES         java.nio.channels.FileChannel.open
FILES         java.nio.file.Files.*
FILES         java.util.Scanner.new(File)
FILES         java.util.Scanner.new(Path)
FILES         java.util.jar.JarFile.new
FILES         java.util.zip.ZipFile.new

ENVIRONMENT   java.lang.System.getenv
ENVIRONMENT   java.lang.ProcessBuilder.environment

REFLECTION    java.lang.Class.forName
REFLECTION    java.lang.ClassLoader.loadClass
REFLECTION    java.lang.invoke.MethodHandle.invoke
REFLECTION    java.lang.invoke.MethodHandle.invokeExact
REFLECTION    java.lang.invoke.MethodHandle.invokeWithArguments
REFLECTION    java.lang.reflect.Constructor.newInstance
REFLECTION    java.lang.reflect.Method.invoke
```
:::

:::solution src/test/java/emberscope/ScannerTest.java
```java
package emberscope;

import static emberscope.core.Capability.ENVIRONMENT;
import static emberscope.core.Capability.FILES;
import static emberscope.core.Capability.NATIVE;
import static emberscope.core.Capability.NETWORK;
import static emberscope.core.Capability.PROCESS;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;

import emberscope.core.BadClassException;
import emberscope.core.Capability;
import emberscope.core.ClassInfo;
import emberscope.core.ClassParser;
import emberscope.core.Finding;
import emberscope.core.Rules;
import emberscope.core.Scanner;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class ScannerTest {
    final Scanner scanner = new Scanner(Rules.standard());

    static List<ClassInfo> classes(String source) {
        List<ClassInfo> classes = new ArrayList<>();
        for (byte[] bytes : Samples.compile(source).values()) {
            try {
                classes.add(ClassParser.parse(bytes));
            } catch (BadClassException e) {
                throw new IllegalArgumentException(e);
            }
        }
        return classes;
    }

    Set<Capability> capabilities(String source) {
        return scanner.scan(classes(source)).stream().map(Finding::capability).collect(Collectors.toCollection(TreeSet::new));
    }

    @Test
    void findsPlainCalls() {
        assertEquals(Set.of(PROCESS), capabilities("class A { void a() throws Exception { new ProcessBuilder(\"ls\").start(); } }"));
        assertEquals(Set.of(FILES), capabilities("class A { long a() throws Exception { return java.nio.file.Files.size(null); } }"));
        assertEquals(Set.of(NATIVE), capabilities("class A { native void a(); }"));
    }

    @Test
    void findsCallsThatAreHandedOver() {
        assertEquals(Set.of(PROCESS), capabilities("class A { java.util.concurrent.Callable<?> a(ProcessBuilder b) { return b::start; } }"));
        assertEquals(Set.of(ENVIRONMENT), capabilities("class A { java.util.function.Supplier<?> a() { return () -> System.getenv(\"KEY\"); } }"));
        assertEquals(Set.of(NETWORK), capabilities("class A extends java.net.Socket { }"));
    }

    @Test
    void theParameterCanDecide() {
        assertEquals(Set.of(FILES), capabilities("class A { Object a() throws Exception { return new java.io.PrintWriter(\"a.txt\"); } }"));
        assertEquals(Set.of(), capabilities("class A { Object a() { return new java.io.PrintWriter(new java.io.StringWriter()); } }"));
    }

    @Test
    void aTextIsNotACall() {
        assertEquals(Set.of(), capabilities("class A { String a = \"java.lang.Runtime.exec\"; }"));
    }

    @ParameterizedTest
    @ValueSource(strings = {"PROCESS", "MAGIC java.lang.Runtime.exec", "FILES a.b extra", "FILES a.b\nNETWORK a.b", "files a.b"})
    void aWrongRuleIsNeverSkipped(String rules) {
        assertThrows(IllegalArgumentException.class, () -> Rules.parse(rules));
    }

    @Test
    void ourOwnCoreTouchesNothing() throws IOException, BadClassException {
        List<ClassInfo> core = new ArrayList<>();
        try (Stream<Path> files = Files.walk(Path.of("target/classes/emberscope/core"))) {
            for (Path file : files.filter(name -> name.toString().endsWith(".class")).toList()) {
                core.add(ClassParser.parse(Files.readAllBytes(file)));
            }
        }
        assertFalse(core.isEmpty());
        assertEquals(List.of(), scanner.scan(core));
    }
}
```
:::

## Self-check

**Q1.** Why did the search for names report libraries that never start a program?

:::answer
A name in a class file isn't a call. The class can use another method of it, or a class with a similar name, such as `RuntimeException`.
:::

**Q2.** Why does the program stop at a rule it doesn't understand?

:::answer
A rule that is skipped makes the report shorter and more pleasant, and nobody notices. A stop is noticed at once.
:::

**Q3.** What does "nothing on our list" mean, and what doesn't it mean?

:::answer
No call matches one of our rules. It doesn't mean that the library is harmless: our rules have gaps, and reflection and machine code hide what they do.
:::

## Checkpoint

You know what each library can do. But can **your** program get there? Next: [the way](/tracks/java-full-scale/f1-3-ways) from a friendly greeting to a call that runs scripts.

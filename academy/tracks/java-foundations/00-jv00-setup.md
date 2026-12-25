---
title: "JV0: Set up your workshop"
group: "Part 1: First programs"
summary: Install a Java you can trust, run your first program from one file, try ideas in jshell, and learn to read the two kinds of error.
---
## What you'll build

A first program that asks for your name and answers:

```text
$ java Hello.java
What should I call you? Ada
Welcome, Ada.
Java 25 is ready.
```

## What you'll learn

- What the JDK, the compiler and the JVM do
- Install Java 25 from a source you can trust
- Run a program from a single file
- Try out one line at a time in `jshell`
- Read a compiler error and a stack trace
- Save your work with Git

You need a computer you may install software on. You don't need to have programmed before.

## What happens when Java runs

You write **source code**: text in a file that ends in `.java`. The **compiler** checks that text and turns it into **bytecode**, a compact form for machines. The **Java Virtual Machine** (JVM) then runs the bytecode.

```text
Hello.java -> compiler -> JVM -> output
```

The package with all of these tools is the **JDK**, the Java Development Kit.

Both steps protect you. The compiler refuses a program that mixes up kinds of data, before it runs at all. The JVM watches the program while it runs: one that reaches past the end of a list is stopped, instead of reading whatever lies next to it in memory. That rules out a whole family of attacks. It doesn't rule out all of them, and the rest is what this track trains you to see.

## Install Java 25

A new Java comes out every six months. Every two years, one of them is a **long-term support** (LTS) release that gets security fixes for years. Java 25 is the current LTS, and this track uses it. A newer version runs everything here too.

**macOS**, with [Homebrew](https://brew.sh):

```bash
brew install --cask temurin@25
```

**Windows**, in PowerShell:

```powershell
winget install EclipseAdoptium.Temurin.25.JDK
```

**Ubuntu**:

```bash
sudo apt update
sudo apt install openjdk-25-jdk
```

Open a **new** terminal window and check both tools:

```bash
java --version
javac --version
```

Both must say 25 or higher. If `java` shows an older number, your system still has another Java in front of the new one: on Ubuntu, `sudo update-alternatives --config java` lets you choose.

## Secure habit 1: know where your tools come from

The compiler touches every program you'll ever build. If somebody swaps it, nothing you make with it can be trusted. So:

- Install the JDK with a package manager, as above, or from [adoptium.net](https://adoptium.net). Package managers compare what they downloaded with a known checksum or signature, and refuse a file that was changed on the way.
- Never install Java from a pop-up, an advertisement or a "your Java is out of date" page.
- Update it. `brew upgrade`, `winget upgrade` and `apt upgrade` bring the security fixes that come out every three months.

> [!PITFALL]
> A `.jar` file is a program. `java -jar something.jar` runs it with all of **your** rights: it can read your files and use your network. Treat a jar from a stranger as you would any other program from a stranger.

## Your first program

Make a folder for this track, and open it in your editor:

```bash
mkdir java-from-the-ground-up
cd java-from-the-ground-up
```

[VS Code](https://code.visualstudio.com) with the **Extension Pack for Java** (by Microsoft) works well. So does IntelliJ IDEA. Create a file called `Hello.java`:

```java
void main() {
    String name = IO.readln("What should I call you? ");
    IO.println("Welcome, " + name + ".");
    IO.println("Java " + Runtime.version().feature() + " is ready.");
}
```

Run it with `java Hello.java`. The `java` command compiles the file in memory and starts it.

Line by line:

| Code | Meaning |
|---|---|
| `void main() {` | where the program starts. Everything up to the matching `}` belongs to it |
| `String name = ...` | a **variable**: a named place for a value. This one holds text |
| `IO.readln("...")` | shows a question, waits for a line, and hands it back |
| `IO.println(...)` | prints a line |
| `"Welcome, " + name` | glues two pieces of text together |
| `;` | ends an instruction |

> [!NOTE]
> Older Java code starts with `public class Hello` and `public static void main(String[] args)`, and prints with `System.out.println`. It still works, and you'll meet it everywhere. Since Java 25 a small program doesn't need it. You'll write classes of your own in JV5, when they have a job to do.

## Try things in jshell

`jshell` runs one line at a time and shows the result. Start it by typing `jshell`:

```text
|  Welcome to JShell -- Version 25.0.5.1
|  For an introduction type: /help intro

jshell> 2 + 3
$1 ==> 5

jshell> String name = "Ada"
name ==> "Ada"

jshell> name.length()
$3 ==> 3

jshell> /exit
|  Goodbye
```

Use it whenever you wonder "what would this do?". `$1` is a name jshell made up for a result you didn't name. `/exit` ends it.

## Read the errors

You will see errors every day. They are the fastest help you have, once you know the two kinds.

### The compiler refuses

Leave out the `;` after the first line:

```text
$ java Typo.java
Typo.java:2: error: ';' expected
    IO.println("One")
                     ^
1 error
error: compilation failed
```

Nothing ran, not even the lines that were fine. The message has the file, the line (`2`), what was expected, and a `^` under the spot. Always fix the **first** error and run again. The ones after it are often only echoes.

### The program stops while it runs

This one compiles, but asks for something impossible:

```text
$ java Crash.java
Before
Exception in thread "main" java.lang.ArithmeticException: / by zero
	at Crash.main(Crash.java:3)
```

"Before" was printed, so the program did start. Then an **exception** stopped it. Read it like this: *what* went wrong (`ArithmeticException: / by zero`) and *where* (`Crash.java:3`, line 3). "After" never came.

> [!TIP]
> Stopping is good. A program that notices something is wrong and stops does far less harm than one that carries on with nonsense. You'll build on that in every module.

An error message like this is for **you**. It names your files and lines, which tells an attacker how your program is built. Later, when other people use your programs, they'll get a short message and the details go into a log.

## Save your work with Git

```bash
git init
git add Hello.java
git commit -m "JV0: first program"
```

> [!PITFALL]
> Git remembers everything, including what you delete later. Never commit a password or a key, not even "for a minute". In JV9 you'll read such secrets from outside the code.

## Practice

**1.** Change `Hello.java` so it also asks for a city and prints `Welcome, Ada from Oslo.`

:::solution
```java
void main() {
    String name = "Ada"; // IO.readln("What should I call you? ")
    String city = "Oslo"; // IO.readln("Where are you? ")
    String line = "Welcome, " + name + " from " + city + ".";
}
```

In your program, use the `IO.readln` calls from the comments, and print `line`.
:::

**2.** What does jshell say to `"5" + 3`? And to `5 + 3`? Guess first.

:::answer
`"53"` and `8`. Quotes make text, and `+` glues text together. Without quotes they're numbers, and `+` adds. What a person types is always text, even when it looks like a number, so you'll need to turn it into one. That's JV1.
:::

**3.** Break `Hello.java` in three ways: remove a quote, a bracket, and the `n` from `println`. Read the first error each time.

:::answer
`unclosed string literal`, then something like `reached end of file while parsing` (or `')' or ',' expected`, for a round bracket), and `cannot find symbol` with `symbol: method printl(String)`. "Cannot find symbol" nearly always means a typing mistake in a name.
:::

## Quick reference

| Task | How |
|---|---|
| Run one file | `java Hello.java` |
| Check the version | `java --version` |
| Try a line | `jshell`, `/exit` to leave |
| Print | `IO.println("text");` |
| Ask | `String s = IO.readln("Question? ");` |
| A note in the code | `// anything after two slashes` |

## Self-check

**Q1.** What does the compiler do, and what does the JVM do?

:::answer
The compiler checks the source code and turns it into bytecode. The JVM runs the bytecode and watches over it while it runs.
:::

**Q2.** Your program printed two lines and then a message with `Exception in thread "main"`. Is this a compiler error?

:::answer
No. It printed something, so it was compiled and running. An exception stopped it at the line named in the message.
:::

**Q3.** Why is it safer to install the JDK with a package manager than from a page that says your Java is out of date?

:::answer
The package manager knows the official source and checks the download against a checksum or signature. A page can offer you anything, and what it gives you would run with your rights.
:::

## Checkpoint

You have a Java you can trust, a program that runs, and a way to read what goes wrong. Next: [numbers that don't lie](/tracks/java-foundations/jv01-numbers), and a shop that pays its customers by mistake.

---
title: "F3.1: Reading what a stranger wrote"
group: "Level 3: Engine (kilnscript)"
summary: Design a small language, turn its text into a tree, and make sure that no script can break the reader.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

Programs often let people write rules of their own: what a delivery costs, which mail goes where, when a lamp goes on. **kilnscript** is a language for such rules. At the end of this level, it runs almost as fast as Java, and a script can do exactly what you allow and nothing else.

```text
fn delivery(total: num, weight: num, member: bool) -> num {
    if member && total >= 2000 || total >= 5000 {
        return 0;
    }
    let price = 390;
    while weight > 1000 {
        price = price + 150;
        weight = weight - 1000;
    }
    return price;
}
```

In this lesson, it learns to read. And when it can't, it says where:

```text
$ java -jar target/kilnscript-1.0.0.jar half.kiln
line 3: I expected ';' here, not '}'
  }
  ^
```

## What you'll learn

- Why "just run it as Java" is a way out of your program
- Lexer, parser and tree: the first half of every compiler
- Which sign binds more strongly, solved in ten lines
- Limits for a program that calls itself

## Break it: we already have a language

Java comes with JShell, which runs a line of Java right away. So shop owners could write their rules in Java:

```java
import jdk.jshell.JShell;

// Shop owners may write their own rule. It's only one line, what could happen?
String price(String rule, int total) {
    try (JShell java = JShell.builder().executionEngine("local").build()) {
        java.eval("int total = " + total + ";");
        return java.eval(rule).getLast().value();
    }
}

void main() {
    IO.println("10 percent off:   " + price("total * 90 / 100", 2000));
    IO.println("free over 50:     " + price("total >= 5000 ? 0 : total", 6000));
    IO.println("a helpful rule:   " + price("System.getenv(\"SHOP_DB_PASSWORD\")", 2000));
}
```

```text
$ SHOP_DB_PASSWORD=correct-horse java NaiveRules.java
10 percent off:   1800
free over 50:     0
a helpful rule:   "correct-horse"
```

The third rule is one line as well, and it prints the password of the database. In place of that, it could delete your files or start a program. A rule in Java can do whatever **your program** can do.

The usual answer is to search the rule for bad words, such as `System`. Then somebody writes the word in a different way, and you add another one to the list. You don't win that. [Habit 3](/tracks/java-foundations/jv02-text) says it the other way round: list what's allowed. In a language of our own, there's no word for "read an environment variable". Nobody has to forbid it.

## The plan for level 3

```text
text -> words -> tree -> checked code
F3.1    Lexer    Parser  Checker F3.2
                            |
                  +---------+--------+
             Interpreter          Compiler
             "the judge"          F3.3
             F3.2                    |
                  +---- F3.4 -------+
                   always the same?
```

The language is small on purpose. It has whole numbers, `true` and `false`, and texts. It has functions, `let`, `if`, `while` and `return`. Each thing that you leave out is one that nobody can abuse.

## Step 1: words

```java
package kilnscript.core;

import java.util.ArrayList;
import java.util.List;

/** Turns characters into words. */
public final class Lexer {
    static final int MAX_LENGTH = 20_000;
    private static final List<String> SIGNS = List.of(
            "->", "==", "!=", "<=", ">=", "&&", "||",
            "(", ")", "{", "}", ",", ";", ":", "=", "<", ">", "+", "-", "*", "/", "%", "!");

    private final String script;
    private final List<Token> tokens = new ArrayList<>();
    private int position;
    private int line = 1;
    private int lineStart;

    private Lexer(String script) {
        this.script = script;
    }

    public static List<Token> read(String script) throws ScriptError {
        Lexer lexer = new Lexer(script);
        if (script.length() > MAX_LENGTH) {
            throw new ScriptError(lexer.token(Token.Kind.END, ""), "a script has at most " + MAX_LENGTH + " characters");
        }
        lexer.refuseInvisible();
        while (lexer.next()) {
            // each round adds one token or skips one piece of white space
        }
        return List.copyOf(lexer.tokens);
    }

    /** Some characters change the order in which an editor shows a line. What people read must be what runs. */
    private void refuseInvisible() throws ScriptError {
        for (int i = 0; i < script.length(); i++) {
            char c = script.charAt(i);
            if (c == '\n') {
                line++;
                lineStart = i + 1;
            } else if (c != '\t' && c != '\r' && (Character.isISOControl(c) || Character.getType(c) == Character.FORMAT)) {
                position = i;
                throw new ScriptError(token(Token.Kind.SIGN, ""), "there's an invisible character here (U+%04X)".formatted((int) c));
            }
        }
        line = 1;
        lineStart = 0;
    }

    private Token token(Token.Kind kind, String text) {
        return new Token(kind, text, line, position - lineStart + 1);
    }

    private boolean next() throws ScriptError {
        if (position == script.length()) {
            tokens.add(token(Token.Kind.END, ""));
            return false;
        }
        char c = script.charAt(position);
        if (c == '\n') {
            position++;
            line++;
            lineStart = position;
        } else if (c == ' ' || c == '\t' || c == '\r') {
            position++;
        } else if (c == '#') {
            int end = script.indexOf('\n', position);
            position = end < 0 ? script.length() : end;
        } else if (c >= '0' && c <= '9') {
            word(Token.Kind.NUMBER);
        } else if (isLetter(c)) {
            word(Token.Kind.NAME);
        } else if (c == '"') {
            text();
        } else {
            sign();
        }
        return true;
    }

    /** Only these. A Cyrillic а looks like a Latin a, and would be another name. */
    private static boolean isLetter(char c) {
        return c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' || c == '_';
    }

    private void word(Token.Kind kind) throws ScriptError {
        int end = position;
        while (end < script.length() && (isLetter(script.charAt(end)) || script.charAt(end) >= '0' && script.charAt(end) <= '9')) {
            end++;
        }
        Token word = token(kind, script.substring(position, end));
        if (kind == Token.Kind.NUMBER && !word.text().matches("[0-9]{1,18}")) {
            throw new ScriptError(word, "a number has 1 to 18 digits");
        }
        tokens.add(word);
        position = end;
    }

    private void text() throws ScriptError {
        Token start = token(Token.Kind.TEXT, "");
        StringBuilder text = new StringBuilder();
        for (int i = position + 1; i < script.length() && script.charAt(i) != '\n'; i++) {
            char c = script.charAt(i);
            if (c == '"') {
                tokens.add(new Token(Token.Kind.TEXT, text.toString(), start.line(), start.column()));
                position = i + 1;
                return;
            }
            if (c == '\\') {
                i++;
                c = i == script.length() ? ' ' : script.charAt(i);
                text.append(switch (c) {
                    case 'n' -> '\n';
                    case '"', '\\' -> c;
                    default -> throw new ScriptError(start, "after a backslash, only n, \" and \\ are allowed");
                });
            } else {
                text.append(c);
            }
        }
        throw new ScriptError(start, "this text has no end");
    }

    private void sign() throws ScriptError {
        for (String sign : SIGNS) {
            if (script.startsWith(sign, position)) {
                tokens.add(token(Token.Kind.SIGN, sign));
                position += sign.length();
                return;
            }
        }
        throw new ScriptError(token(Token.Kind.SIGN, ""), "I don't know this character");
    }
}
```

A lexer cuts the text into words, and remembers line and column for each. Four decisions matter:

- **A limit for the whole script**, before anything else. 20,000 characters are a lot for a rule.
- **Names only with the letters a to z.** The Cyrillic `а` looks exactly like the Latin `a`. If both were allowed, `admin` and `аdmin` would be two names, and no reviewer could tell them apart.
- **No invisible characters, not even in comments.** Some characters in Unicode turn the direction of a line around. With them, an editor shows a comment where there's really code. This attack got the name "Trojan Source" in 2021, and it worked in almost every language.
- **At most 18 digits.** So every number fits into a `long`, and there's no question what should happen with a larger one.

Signs with two characters come first in the list. Otherwise `<=` would be read as `<` and `=`.

## Step 2: a tree

```java
package kilnscript.core;

import java.util.List;

/** A script as a tree, just as it was written. Nobody has checked yet if it makes sense. */
public sealed interface Syntax {
    /** The word to point at when something is wrong. */
    Token at();

    sealed interface Expression extends Syntax {}

    record Number(Token at) implements Expression {}

    record Text(Token at) implements Expression {}

    record Truth(Token at) implements Expression {}

    record Name(Token at) implements Expression {}

    record Call(Token at, List<Expression> arguments) implements Expression {}

    record Unary(Token at, Expression value) implements Expression {}

    record Binary(Token at, Expression left, Expression right) implements Expression {}

    sealed interface Statement extends Syntax {}

    record Let(Token at, Expression value) implements Statement {}

    record Assign(Token at, Expression value) implements Statement {}

    record If(Token at, Expression condition, List<Statement> then, List<Statement> otherwise) implements Statement {}

    record While(Token at, Expression condition, List<Statement> body) implements Statement {}

    record Return(Token at, Expression value) implements Statement {}

    record Do(Token at, Expression value) implements Statement {}

    record Parameter(Token at, Token type) implements Syntax {}

    /** The depth says how many things are inside each other, at the deepest place. */
    record Function(Token at, List<Parameter> parameters, Token result, List<Statement> body, int depth) implements Syntax {}
}
```

`1 + 2 * 3` is a `Binary` with a `1` on its left and another `Binary` on its right. A `sealed` interface with records is made for that: the compiler knows all the kinds, and a `switch` over them needs no `default`.

This tree is **just what was written**. It may still contain `1 + true`. Sorting that out is the job of the next lesson, and keeping the two apart makes both of them simple.

## Step 3: from words to a tree

```java
private List<Syntax.Statement> block() throws ScriptError {
    deeper();
    expect("{");
    List<Syntax.Statement> statements = new ArrayList<>();
    while (!takeIf("}")) {
        statements.add(statement());
    }
    depth--;
    return List.copyOf(statements);
}

private Syntax.Statement statement() throws ScriptError {
    Token start = peek();
    if (takeIf("if")) {
        return conditional(start);
    }
    if (takeIf("while")) {
        return new Syntax.While(start, expression(0), block());
    }
    Syntax.Statement statement;
    if (takeIf("let")) {
        Token name = name();
        expect("=");
        statement = new Syntax.Let(name, expression(0));
    } else if (takeIf("return")) {
        statement = new Syntax.Return(start, expression(0));
    } else {
        Syntax.Expression value = expression(0);
        if (value instanceof Syntax.Name(Token name) && takeIf("=")) {
            statement = new Syntax.Assign(name, expression(0));
        } else {
            statement = new Syntax.Do(start, value);
        }
    }
    expect(";");
    return statement;
}
```

Each piece of the language gets a method, and they call each other. A block consists of statements, and a statement can contain a block. This way of doing it is called **recursive descent**, and the compilers for Java, C# and Go work like that as well.

The hard part is `1 + 2 * 3 - 4`. What belongs together?

```java
/** How strongly a sign holds its two sides together. Zero: it doesn't stand between two values. */
private static int strength(Token sign) {
    return sign.kind() != Token.Kind.SIGN ? 0 : switch (sign.text()) {
        case "||" -> 1;
        case "&&" -> 2;
        case "==", "!=", "<", "<=", ">", ">=" -> 3;
        case "+", "-" -> 4;
        case "*", "/", "%" -> 5;
        default -> 0;
    };
}

/** Reads a value, and goes on as long as the next sign holds more strongly than the one before us. */
private Syntax.Expression expression(int before) throws ScriptError {
    deeper();
    int start = depth;
    Syntax.Expression left = value();
    while (strength(peek()) > before) {
        Token sign = take();
        deeper();       // 1 + 1 + 1 + 1 becomes a tree that is deep on its left side
        left = new Syntax.Binary(sign, left, expression(strength(sign)));
        if (strength(sign) == 3 && strength(peek()) == 3) {
            throw new ScriptError(peek(), "a < b < c isn't allowed, write a < b && b < c");
        }
    }
    depth = start - 1;
    return left;
}
```

Each sign has a strength. `expression(before)` reads one value, and then goes on as long as the next sign is **stronger** than the one that stood before us. After the `+`, it's called with 4, and the `*` with its 5 pulls the `2` over to its side. The `-` with its 4 isn't stronger than 4, so it's left to the caller. That's why `10 - 3 - 2` is 5 and not 9.

Read it with a pencil once. This little loop is called a **Pratt parser**, and it has replaced a page of code in many compilers.

`a < b < c` is refused. In mathematics it means one thing, in C another, and in Java it doesn't compile. If people can misunderstand something, leave it out.

## Break it again: a hundred thousand brackets

Methods that call each other have an enemy. This is the smallest parser that there is:

```java
String text;
int position;

// expression = number | "(" expression ")"
int read() {
    if (text.charAt(position) == '(') {
        position++;
        int inner = read();
        position++;
        return inner;
    }
    return text.charAt(position++) - '0';
}

void main() {
    for (int depth : new int[] {3, 1_000, 100_000}) {
        text = "(".repeat(depth) + "7" + ")".repeat(depth);
        position = 0;
        IO.println(depth + " brackets: " + read());
    }
}
```

```text
$ java NaiveDepth.java
3 brackets: 7
1000 brackets: 7
Exception in thread "main" java.lang.StackOverflowError
	at NaiveDepth.read(NaiveDepth.java:6)
```

100,000 brackets are a file of 100 kilobytes. The `StackOverflowError` is an `Error` and not an `Exception`, so most programs don't catch it, and it can hit in the middle of anything. JSON libraries, XML parsers and database engines have all had this hole.

```java
private void deeper() throws ScriptError {
    if (++depth > MAX_DEPTH) {
        throw new ScriptError(peek(), "this is nested too deeply");
    }
    deepest = Math.max(deepest, depth);
}
```

So we count, and stop at 100. Nobody writes a rule with 100 levels by hand. The question is only: have we found **every** place where the program calls itself? Brackets are the obvious one. But there's also `- - - - 1`, `f(f(f(f(`, `if a { if a { if a {`, and a long chain of `else if`. And even `1 + 1 + 1 + 1` becomes a tree that's deep on its left side, although nothing is nested. Our parser reads it in a loop and has no problem. The next one who walks over the tree has it.

```java
void depthHasALimitInEveryDirection() {
    int much = 5_000;
    for (String deep : List.of("(".repeat(much), "-".repeat(much), "f(".repeat(much), "1" + "+1".repeat(much), "1" + "&&1".repeat(much))) {
        assertEquals("this is nested too deeply", assertThrows(ScriptError.class, () -> Parser.parse("fn f() -> num { return " + deep)).getMessage());
    }
    error("fn f() -> num { " + "if a {".repeat(3_000));
    error("fn f() -> num { if a { }" + " else if a { }".repeat(1_000));
}
```

At the same time, the parser writes down for each function how deep it was at its deepest point. We'll need that number sooner than you think.

## Step 4: errors for people

```java
package kilnscript.core;

/** Something is wrong with a script, and this is where. Whoever wrote it can fix it. */
public final class ScriptError extends Exception {
    private static final long serialVersionUID = 1;

    private final int line;
    private final int column;

    public ScriptError(Token at, String message) {
        super(message);
        this.line = at.line();
        this.column = at.column();
    }

    public int line() {
        return line;
    }

    public int column() {
        return column;
    }

    /** The message with the line and a small arrow under the right place. */
    public String explain(String script) {
        String source = script.lines().skip(line - 1L).findFirst().orElse("");
        return "line " + line + ": " + getMessage() + "\n  " + source + "\n  " + " ".repeat(column - 1) + "^";
    }
}
```

`ScriptError` is a checked exception, because a wrong script isn't a surprise. It's half of all scripts, on the way to a right one. Whoever calls the parser has to think about it.

## Step 5: a hundred thousand broken scripts

```java
/** Whatever comes in, the only thing that may come out besides a tree is a ScriptError. */
@Test
void aHundredThousandDamagedScripts() throws Exception {
    String good = Files.readString(Path.of("scripts/delivery.kiln"));
    List<String> words = Lexer.read(good).stream().map(Token::text).toList();
    Random random = new Random(1);
    int accepted = 0;
    for (int i = 0; i < 100_000; i++) {
        StringBuilder script = new StringBuilder(good);
        for (int k = 0; k <= random.nextInt(3); k++) {
            int at = random.nextInt(script.length());
            switch (random.nextInt(3)) {
                case 0 -> script.deleteCharAt(at);
                case 1 -> script.insert(at, words.get(random.nextInt(words.size())));
                default -> script.setCharAt(at, (char) random.nextInt(0x300));
            }
        }
        try {
            Parser.parse(script.toString());
            accepted++;
        } catch (ScriptError e) {
            e.explain(script.toString());
        }
    }
    System.out.println(accepted + " of 100000 damaged scripts could still be read");
}
```

You know this from [F1.1](/tracks/java-full-scale/f1-1-jars): take something good, damage it, and see what happens. The rule is that only two things may come out: a tree or a `ScriptError`.

```text
$ mvn test
24129 of 100000 damaged scripts could still be read
[INFO] Tests run: 5, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

About a quarter of the damaged ones can still be read. A number got another digit, or a name another letter. That's a good sign. If all of them were refused, the damage would be too rough, and the deeper parts of the parser would never be tested.

## Practice

**1.** What tree belongs to `!a && b == c || d`? Put in all the brackets.

:::answer
`(((!a) && (b == c)) || d)`. The `!` belongs to `value()`, so it's stronger than every sign between two values.
:::

**2.** Allow `_` between digits, as in `1_000_000`. What do you have to take care of?

:::solution
In `word`, the `_` is already part of the word, because a letter may be one. So it's the check that changes:

```java
String digits = word.text().replace("_", "");
if (kind == Token.Kind.NUMBER && !(word.text().matches("[0-9][0-9_]*[0-9]|[0-9]") && digits.length() <= 18)) {
```

And the token has to get the text without the `_`, or `Long.valueOf` will fail later. Limit the digits **after** taking the `_` out, and the limit for the whole script takes care of a million of them.
:::

**3.** Somebody wants comments of the form `/* ... */`. What could go wrong with them that can't with `#`?

:::answer
One that's never closed swallows the rest of the script, and the error would point to the end and not to where it began. Remember the start, as we do for texts. And decide what `/* /* */ */` means. In Java the first `*/` ends it, and in Rust it doesn't.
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
  <artifactId>kilnscript</artifactId>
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
              <mainClass>kilnscript.app.Main</mainClass>
            </manifest>
          </archive>
        </configuration>
      </plugin>
    </plugins>
  </build>
</project>
```
:::

:::solution scripts/delivery.kiln
```text
# What does a delivery cost, in cents?
fn delivery(total: num, weight: num, member: bool) -> num {
    if member && total >= 2000 || total >= 5000 {
        return 0;
    }
    let price = 390;
    while weight > 1000 {
        price = price + 150;
        weight = weight - 1000;
    }
    return price;
}

fn greeting(name: text, member: bool) -> text {
    if member {
        return "Welcome back, " + name + "!";
    }
    return "Hello " + name;
}
```
:::

:::solution src/main/java/kilnscript/app/Main.java
```java
package kilnscript.app;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import kilnscript.core.Parser;
import kilnscript.core.ScriptError;
import kilnscript.core.Syntax;

public class Main {
    public static void main(String[] args) throws IOException {
        if (args.length != 1) {
            System.err.println("usage: kilnscript SCRIPT");
            System.exit(2);
        }
        String script = Files.readString(Path.of(args[0]));
        try {
            List<Syntax.Function> functions = Parser.parse(script);
            functions.forEach(function -> System.out.println(function.at().text() + ": " + function.body().size() + " statements"));
        } catch (ScriptError e) {
            System.err.println(e.explain(script));
            System.exit(1);
        }
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Lexer.java
```java
package kilnscript.core;

import java.util.ArrayList;
import java.util.List;

/** Turns characters into words. */
public final class Lexer {
    static final int MAX_LENGTH = 20_000;
    private static final List<String> SIGNS = List.of(
            "->", "==", "!=", "<=", ">=", "&&", "||",
            "(", ")", "{", "}", ",", ";", ":", "=", "<", ">", "+", "-", "*", "/", "%", "!");

    private final String script;
    private final List<Token> tokens = new ArrayList<>();
    private int position;
    private int line = 1;
    private int lineStart;

    private Lexer(String script) {
        this.script = script;
    }

    public static List<Token> read(String script) throws ScriptError {
        Lexer lexer = new Lexer(script);
        if (script.length() > MAX_LENGTH) {
            throw new ScriptError(lexer.token(Token.Kind.END, ""), "a script has at most " + MAX_LENGTH + " characters");
        }
        lexer.refuseInvisible();
        while (lexer.next()) {
            // each round adds one token or skips one piece of white space
        }
        return List.copyOf(lexer.tokens);
    }

    /** Some characters change the order in which an editor shows a line. What people read must be what runs. */
    private void refuseInvisible() throws ScriptError {
        for (int i = 0; i < script.length(); i++) {
            char c = script.charAt(i);
            if (c == '\n') {
                line++;
                lineStart = i + 1;
            } else if (c != '\t' && c != '\r' && (Character.isISOControl(c) || Character.getType(c) == Character.FORMAT)) {
                position = i;
                throw new ScriptError(token(Token.Kind.SIGN, ""), "there's an invisible character here (U+%04X)".formatted((int) c));
            }
        }
        line = 1;
        lineStart = 0;
    }

    private Token token(Token.Kind kind, String text) {
        return new Token(kind, text, line, position - lineStart + 1);
    }

    private boolean next() throws ScriptError {
        if (position == script.length()) {
            tokens.add(token(Token.Kind.END, ""));
            return false;
        }
        char c = script.charAt(position);
        if (c == '\n') {
            position++;
            line++;
            lineStart = position;
        } else if (c == ' ' || c == '\t' || c == '\r') {
            position++;
        } else if (c == '#') {
            int end = script.indexOf('\n', position);
            position = end < 0 ? script.length() : end;
        } else if (c >= '0' && c <= '9') {
            word(Token.Kind.NUMBER);
        } else if (isLetter(c)) {
            word(Token.Kind.NAME);
        } else if (c == '"') {
            text();
        } else {
            sign();
        }
        return true;
    }

    /** Only these. A Cyrillic а looks like a Latin a, and would be another name. */
    private static boolean isLetter(char c) {
        return c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' || c == '_';
    }

    private void word(Token.Kind kind) throws ScriptError {
        int end = position;
        while (end < script.length() && (isLetter(script.charAt(end)) || script.charAt(end) >= '0' && script.charAt(end) <= '9')) {
            end++;
        }
        Token word = token(kind, script.substring(position, end));
        if (kind == Token.Kind.NUMBER && !word.text().matches("[0-9]{1,18}")) {
            throw new ScriptError(word, "a number has 1 to 18 digits");
        }
        tokens.add(word);
        position = end;
    }

    private void text() throws ScriptError {
        Token start = token(Token.Kind.TEXT, "");
        StringBuilder text = new StringBuilder();
        for (int i = position + 1; i < script.length() && script.charAt(i) != '\n'; i++) {
            char c = script.charAt(i);
            if (c == '"') {
                tokens.add(new Token(Token.Kind.TEXT, text.toString(), start.line(), start.column()));
                position = i + 1;
                return;
            }
            if (c == '\\') {
                i++;
                c = i == script.length() ? ' ' : script.charAt(i);
                text.append(switch (c) {
                    case 'n' -> '\n';
                    case '"', '\\' -> c;
                    default -> throw new ScriptError(start, "after a backslash, only n, \" and \\ are allowed");
                });
            } else {
                text.append(c);
            }
        }
        throw new ScriptError(start, "this text has no end");
    }

    private void sign() throws ScriptError {
        for (String sign : SIGNS) {
            if (script.startsWith(sign, position)) {
                tokens.add(token(Token.Kind.SIGN, sign));
                position += sign.length();
                return;
            }
        }
        throw new ScriptError(token(Token.Kind.SIGN, ""), "I don't know this character");
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Parser.java
```java
package kilnscript.core;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/** Turns words into a tree. */
public final class Parser {
    /** How deep things may be nested. Each level needs a piece of our own stack. */
    static final int MAX_DEPTH = 100;
    private static final Set<String> KEYWORDS = Set.of("fn", "let", "if", "else", "while", "return", "true", "false");

    private final List<Token> tokens;
    private int position;
    private int depth;
    private int deepest;

    private Parser(List<Token> tokens) {
        this.tokens = tokens;
    }

    public static List<Syntax.Function> parse(String script) throws ScriptError {
        Parser parser = new Parser(Lexer.read(script));
        List<Syntax.Function> functions = new ArrayList<>();
        do {
            functions.add(parser.function());
        } while (parser.peek().kind() != Token.Kind.END);
        return List.copyOf(functions);
    }

    private Token peek() {
        return tokens.get(position);
    }

    /** The last token is always END, and nobody gets past it. */
    private Token take() {
        Token token = peek();
        position = Math.min(position + 1, tokens.size() - 1);
        return token;
    }

    private boolean takeIf(String sign) {
        boolean isIt = peek().is(sign);
        if (isIt) {
            take();
        }
        return isIt;
    }

    private Token expect(String sign) throws ScriptError {
        if (!peek().is(sign)) {
            throw new ScriptError(peek(), "I expected '" + sign + "' here, not " + peek());
        }
        return take();
    }

    private Token name() throws ScriptError {
        if (peek().kind() != Token.Kind.NAME || KEYWORDS.contains(peek().text())) {
            throw new ScriptError(peek(), "I expected a name here, not " + peek());
        }
        return take();
    }

    private void deeper() throws ScriptError {
        if (++depth > MAX_DEPTH) {
            throw new ScriptError(peek(), "this is nested too deeply");
        }
        deepest = Math.max(deepest, depth);
    }

    private Syntax.Function function() throws ScriptError {
        deepest = 0;
        expect("fn");
        Token name = name();
        expect("(");
        List<Syntax.Parameter> parameters = new ArrayList<>();
        while (!peek().is(")")) {
            if (!parameters.isEmpty()) {
                expect(",");
            }
            Token parameter = name();
            expect(":");
            parameters.add(new Syntax.Parameter(parameter, name()));
        }
        expect(")");
        expect("->");
        Token result = name();
        List<Syntax.Statement> body = block();
        return new Syntax.Function(name, List.copyOf(parameters), result, body, deepest);
    }

    private List<Syntax.Statement> block() throws ScriptError {
        deeper();
        expect("{");
        List<Syntax.Statement> statements = new ArrayList<>();
        while (!takeIf("}")) {
            statements.add(statement());
        }
        depth--;
        return List.copyOf(statements);
    }

    private Syntax.Statement statement() throws ScriptError {
        Token start = peek();
        if (takeIf("if")) {
            return conditional(start);
        }
        if (takeIf("while")) {
            return new Syntax.While(start, expression(0), block());
        }
        Syntax.Statement statement;
        if (takeIf("let")) {
            Token name = name();
            expect("=");
            statement = new Syntax.Let(name, expression(0));
        } else if (takeIf("return")) {
            statement = new Syntax.Return(start, expression(0));
        } else {
            Syntax.Expression value = expression(0);
            if (value instanceof Syntax.Name(Token name) && takeIf("=")) {
                statement = new Syntax.Assign(name, expression(0));
            } else {
                statement = new Syntax.Do(start, value);
            }
        }
        expect(";");
        return statement;
    }

    private Syntax.Statement conditional(Token start) throws ScriptError {
        deeper();
        Syntax.Expression condition = expression(0);
        List<Syntax.Statement> then = block();
        List<Syntax.Statement> otherwise = List.of();
        if (takeIf("else")) {
            Token next = peek();
            otherwise = takeIf("if") ? List.of(conditional(next)) : block();
        }
        depth--;
        return new Syntax.If(start, condition, then, otherwise);
    }

    /** How strongly a sign holds its two sides together. Zero: it doesn't stand between two values. */
    private static int strength(Token sign) {
        return sign.kind() != Token.Kind.SIGN ? 0 : switch (sign.text()) {
            case "||" -> 1;
            case "&&" -> 2;
            case "==", "!=", "<", "<=", ">", ">=" -> 3;
            case "+", "-" -> 4;
            case "*", "/", "%" -> 5;
            default -> 0;
        };
    }

    /** Reads a value, and goes on as long as the next sign holds more strongly than the one before us. */
    private Syntax.Expression expression(int before) throws ScriptError {
        deeper();
        int start = depth;
        Syntax.Expression left = value();
        while (strength(peek()) > before) {
            Token sign = take();
            deeper();       // 1 + 1 + 1 + 1 becomes a tree that is deep on its left side
            left = new Syntax.Binary(sign, left, expression(strength(sign)));
            if (strength(sign) == 3 && strength(peek()) == 3) {
                throw new ScriptError(peek(), "a < b < c isn't allowed, write a < b && b < c");
            }
        }
        depth = start - 1;
        return left;
    }

    private Syntax.Expression value() throws ScriptError {
        Token token = peek();
        if (takeIf("(")) {
            Syntax.Expression inner = expression(0);
            expect(")");
            return inner;
        }
        if (takeIf("-") || takeIf("!")) {
            deeper();
            Syntax.Expression value = value();
            depth--;
            return new Syntax.Unary(token, value);
        }
        if (takeIf("true") || takeIf("false")) {
            return new Syntax.Truth(token);
        }
        return switch (token.kind()) {
            case NUMBER -> new Syntax.Number(take());
            case TEXT -> new Syntax.Text(take());
            default -> nameOrCall(name());
        };
    }

    private Syntax.Expression nameOrCall(Token name) throws ScriptError {
        if (!takeIf("(")) {
            return new Syntax.Name(name);
        }
        List<Syntax.Expression> arguments = new ArrayList<>();
        while (!takeIf(")")) {
            if (!arguments.isEmpty()) {
                expect(",");
            }
            arguments.add(expression(0));
        }
        return new Syntax.Call(name, List.copyOf(arguments));
    }
}
```
:::

:::solution src/main/java/kilnscript/core/ScriptError.java
```java
package kilnscript.core;

/** Something is wrong with a script, and this is where. Whoever wrote it can fix it. */
public final class ScriptError extends Exception {
    private static final long serialVersionUID = 1;

    private final int line;
    private final int column;

    public ScriptError(Token at, String message) {
        super(message);
        this.line = at.line();
        this.column = at.column();
    }

    public int line() {
        return line;
    }

    public int column() {
        return column;
    }

    /** The message with the line and a small arrow under the right place. */
    public String explain(String script) {
        String source = script.lines().skip(line - 1L).findFirst().orElse("");
        return "line " + line + ": " + getMessage() + "\n  " + source + "\n  " + " ".repeat(column - 1) + "^";
    }
}
```
:::

:::solution src/main/java/kilnscript/core/Syntax.java
```java
package kilnscript.core;

import java.util.List;

/** A script as a tree, just as it was written. Nobody has checked yet if it makes sense. */
public sealed interface Syntax {
    /** The word to point at when something is wrong. */
    Token at();

    sealed interface Expression extends Syntax {}

    record Number(Token at) implements Expression {}

    record Text(Token at) implements Expression {}

    record Truth(Token at) implements Expression {}

    record Name(Token at) implements Expression {}

    record Call(Token at, List<Expression> arguments) implements Expression {}

    record Unary(Token at, Expression value) implements Expression {}

    record Binary(Token at, Expression left, Expression right) implements Expression {}

    sealed interface Statement extends Syntax {}

    record Let(Token at, Expression value) implements Statement {}

    record Assign(Token at, Expression value) implements Statement {}

    record If(Token at, Expression condition, List<Statement> then, List<Statement> otherwise) implements Statement {}

    record While(Token at, Expression condition, List<Statement> body) implements Statement {}

    record Return(Token at, Expression value) implements Statement {}

    record Do(Token at, Expression value) implements Statement {}

    record Parameter(Token at, Token type) implements Syntax {}

    /** The depth says how many things are inside each other, at the deepest place. */
    record Function(Token at, List<Parameter> parameters, Token result, List<Statement> body, int depth) implements Syntax {}
}
```
:::

:::solution src/main/java/kilnscript/core/Token.java
```java
package kilnscript.core;

/** One word of a script. For a TEXT, the quotes and the backslashes are already gone. */
public record Token(Kind kind, String text, int line, int column) {
    public enum Kind { NAME, NUMBER, TEXT, SIGN, END }

    boolean is(String sign) {
        return (kind == Kind.SIGN || kind == Kind.NAME) && text.equals(sign);
    }

    @Override
    public String toString() {
        return kind == Kind.END ? "the end of the script" : "'" + text + "'";
    }
}
```
:::

:::solution src/test/java/kilnscript/ParserTest.java
```java
package kilnscript;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Random;
import java.util.stream.Collectors;
import kilnscript.core.Lexer;
import kilnscript.core.Parser;
import kilnscript.core.ScriptError;
import kilnscript.core.Syntax;
import kilnscript.core.Token;
import org.junit.jupiter.api.Test;

class ParserTest {
    /** Writes the tree with all its brackets, so that a test can see what belongs together. */
    static String brackets(Syntax.Expression expression) {
        return switch (expression) {
            case Syntax.Binary(Token sign, var left, var right) -> "(" + brackets(left) + " " + sign.text() + " " + brackets(right) + ")";
            case Syntax.Unary(Token sign, var value) -> "(" + sign.text() + brackets(value) + ")";
            case Syntax.Call(Token name, var arguments) ->
                name.text() + arguments.stream().map(ParserTest::brackets).collect(Collectors.joining(", ", "(", ")"));
            case Syntax.Text(Token text) -> '"' + text.text() + '"';
            default -> expression.at().text();
        };
    }

    static String tree(String expression) throws ScriptError {
        var body = Parser.parse("fn f() -> num { return " + expression + "; }").getFirst().body();
        return brackets(((Syntax.Return) body.getFirst()).value());
    }

    static String error(String script) {
        return assertThrows(ScriptError.class, () -> Parser.parse(script), script).explain(script);
    }

    @Test
    void whatBelongsTogether() throws ScriptError {
        assertEquals("(1 + (2 * 3))", tree("1 + 2 * 3"));
        assertEquals("((10 - 3) - 2)", tree("10 - 3 - 2"));
        assertEquals("((a && (b < 3)) || (!c))", tree("a && b < 3 || !c"));
        assertEquals("((-a) * b)", tree("-a * b"));
        assertEquals("f((1 + 2), \"x, y\")", tree("f(1 + 2, \"x, y\")"));
        assertEquals("((1 + 2) * 3)", tree("(1 + 2) * 3"));
    }

    @Test
    void errorsPointAtTheRightPlace() {
        assertEquals("line 2: I expected ';' here, not 'return'\n    return a; }\n    ^", error("fn f(a: num) -> num { let b = 1\n  return a; }"));
        assertEquals("line 1: this text has no end\n  fn f() -> text { return \"abc; }\n                          ^", error("fn f() -> text { return \"abc; }"));
        for (String wrong : List.of("", "fn", "fn f() -> num { return 1; } }", "fn f() -> num { return 1 < 2 < 3; }", "fn if() -> num { return 1; }",
                "fn f() -> num { return 12345678901234567890; }", "fn f() -> num { return 1a; }", "fn f() -> num { 1 = 2; }", "fn f() -> num { return $; }")) {
            error(wrong);
        }
    }

    @Test
    void whatPeopleReadIsWhatRuns() {
        error("fn f() -> num { return 1; # \u202e a comment that turns the line around\n }");
        error("fn \u0430dmin() -> num { return 1; }");        // a Cyrillic letter
        error("fn f() -> text { return \"a\u200bb\"; }");
    }

    @Test
    void depthHasALimitInEveryDirection() {
        int much = 5_000;
        for (String deep : List.of("(".repeat(much), "-".repeat(much), "f(".repeat(much), "1" + "+1".repeat(much), "1" + "&&1".repeat(much))) {
            assertEquals("this is nested too deeply", assertThrows(ScriptError.class, () -> Parser.parse("fn f() -> num { return " + deep)).getMessage());
        }
        error("fn f() -> num { " + "if a {".repeat(3_000));
        error("fn f() -> num { if a { }" + " else if a { }".repeat(1_000));
    }

    /** Whatever comes in, the only thing that may come out besides a tree is a ScriptError. */
    @Test
    void aHundredThousandDamagedScripts() throws Exception {
        String good = Files.readString(Path.of("scripts/delivery.kiln"));
        List<String> words = Lexer.read(good).stream().map(Token::text).toList();
        Random random = new Random(1);
        int accepted = 0;
        for (int i = 0; i < 100_000; i++) {
            StringBuilder script = new StringBuilder(good);
            for (int k = 0; k <= random.nextInt(3); k++) {
                int at = random.nextInt(script.length());
                switch (random.nextInt(3)) {
                    case 0 -> script.deleteCharAt(at);
                    case 1 -> script.insert(at, words.get(random.nextInt(words.size())));
                    default -> script.setCharAt(at, (char) random.nextInt(0x300));
                }
            }
            try {
                Parser.parse(script.toString());
                accepted++;
            } catch (ScriptError e) {
                e.explain(script.toString());
            }
        }
        System.out.println(accepted + " of 100000 damaged scripts could still be read");
    }
}
```
:::

## Self-check

**Q1.** Why isn't it enough to forbid the word `System` in rules written in Java?

:::answer
There are endless ways to say the same thing, and you'd have to know them all. In a language of your own, you list what exists, and everything else doesn't.
:::

**Q2.** How does the parser know that `2 * 3` belongs together in `1 + 2 * 3`?

:::answer
Each sign has a strength. After the `+`, the parser reads on as long as the next sign is stronger, and `*` is.
:::

**Q3.** Why does the parser count how deep it is?

:::answer
Its methods call each other for each level, and every call needs a piece of the stack. Without a limit, a small file with many brackets ends the program with a `StackOverflowError`.
:::

## Checkpoint

We have a tree, but `1 + true` is a tree as well. Next: [does it make sense, and when does it stop?](/tracks/java-full-scale/f3-2-judge)

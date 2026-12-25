---
title: "JV16: Data from strangers"
group: "Part 3: Facing the internet"
summary: Read JSON so strictly that nothing unexpected gets in, and see why reading Java objects from outside hands over your computer.
decks: [java]
---
## What you'll build

`signup` reads sign-ups that strangers send, and says for each line whether it's acceptable:

```json
{"name": "ada", "email": "Ada@example.com", "birthYear": 1990}
{"name": "mallory", "email": "m@example.com", "birthYear": 1990, "admin": true}
{"name": "Bobby'); --", "email": "b@example.com", "birthYear": 1990}
{"name": "bob", "email": "b@example.com", "birthYear": "1990"}
{"name": "bob", "email": "b@example.com"}
{"name": "bob", "name": "root", "email": "b@example.com", "birthYear": 1990}
[[[[[[[[[[]]]]]]]]]]
hello
```

```text
$ java -jar target/signup-1.0.0.jar < people.jsonl
ok      SignUp[name=ada, email=ada@example.com, birthYear=1990]
refused not a valid sign-up
refused name: 3 to 20 characters, a to z, 0 to 9, - and _
refused not a valid sign-up
refused birthYear: 1900 to 2100
refused not a valid sign-up
refused not a valid sign-up
refused not a valid sign-up
```

(PowerShell has no `<`. Use `Get-Content people.jsonl | java -jar target/signup-1.0.0.jar` there.)

## What you'll learn

- What JSON is, and how to read it with a library
- Why a stranger may only fill in the fields you offer
- Set limits before you read
- Never read Java objects from outside
- **Secure habit 17:** turn it into your own type, once, at the border

## JSON

Programs send each other data as **JSON**, a simple text with names and values:

| JSON | In Java |
|---|---|
| `{"name": "ada", "age": 36}` | a record or a class |
| `[1, 2, 3]` | a list |
| `"text"`, `36`, `true`, `null` | `String`, `int`, `boolean`, `null` |

Don't take it apart by hand with `split`. **Jackson** is the library that most Java programs use for it:

```xml
<dependency>
  <groupId>tools.jackson.core</groupId>
  <artifactId>jackson-databind</artifactId>
  <version>3.3.1</version>
</dependency>
```

A `JsonMapper` turns a text into an object: `mapper.readValue(json, SignUp.class)`. For a record, it matches the names in the JSON with the names of the components.

## Break it: "I'm the administrator"

Here the JSON goes straight into the class that the program uses for its users:

```java
package signup;

import tools.jackson.databind.json.JsonMapper;

/** Don't copy this one. */
class Naive {
    static class User {
        public String name;
        public String email;
        public boolean admin = false;
    }

    public static void main(String[] args) {
        User user = new JsonMapper().readValue(args[0], User.class);
        System.out.println("Welcome, " + user.name + (user.admin ? ". You are an administrator." : "."));
    }
}
```

```text
$ java -cp "target/classes:target/lib/*" signup.Naive '{"name": "mallory", "admin": true}'
Welcome, mallory. You are an administrator.
```

The form on the website has two fields, name and e-mail. But nobody has to use the form. Mallory added a third field, and the library helpfully filled it in. This is called **mass assignment**, and it once let somebody add their own key to a project on GitHub that wasn't theirs.

## Secure habit 17: turn it into your own type, once, at the border

> [!TIP]
> Make a small type that holds **only** what a stranger may say, and that can't exist with wrong values. Turn the data into it right where it comes in. Behind that border, the program works with your type and never sees the raw text again.

This is habit 6 in its most useful place. The rest of the program doesn't have to check anything, because a wrong `SignUp` can't exist:

```java
package signup;

import java.util.Locale;

/** What a stranger may tell us when they sign up. Every SignUp that exists is a valid one. */
public record SignUp(String name, String email, int birthYear) {
    public SignUp {
        if (name == null || !name.matches("[a-z][a-z0-9_-]{2,19}")) {
            throw new IllegalArgumentException("name: 3 to 20 characters, a to z, 0 to 9, - and _");
        }
        if (email == null || email.length() > 100 || !email.matches("[^@\\s\\p{Cntrl}]+@[^@\\s\\p{Cntrl}]+")) {
            throw new IllegalArgumentException("email: that isn't an address");
        }
        if (birthYear < 1900 || birthYear > 2100) {
            throw new IllegalArgumentException("birthYear: 1900 to 2100");
        }
        email = email.toLowerCase(Locale.ROOT);
    }
}
```

There's no `admin` here, so nobody can send one. Whether somebody is an administrator is decided by your code, never by their data.

## Build the strict reader

```java
package signup;

import tools.jackson.core.JacksonException;
import tools.jackson.core.StreamReadConstraints;
import tools.jackson.core.StreamReadFeature;
import tools.jackson.core.json.JsonFactory;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.MapperFeature;
import tools.jackson.databind.exc.ValueInstantiationException;
import tools.jackson.databind.json.JsonMapper;

/** Turns JSON from outside into a SignUp, or says why not. */
public class SignUpReader {
    static final int MAX_CHARS = 2_000;

    private static final JsonMapper JSON = JsonMapper.builder(JsonFactory.builder()
                    .streamReadConstraints(StreamReadConstraints.builder()
                            .maxNestingDepth(5)
                            .maxStringLength(200)
                            .maxNumberLength(20)
                            .build())
                    .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
                    .build())
            .enable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
            .enable(DeserializationFeature.FAIL_ON_NULL_FOR_PRIMITIVES)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
            .disable(MapperFeature.ALLOW_COERCION_OF_SCALARS)
            .build();

    public SignUp read(String json) {
        if (json.length() > MAX_CHARS) {
            throw new IllegalArgumentException("too long");
        }
        SignUp result;
        try {
            result = JSON.readValue(json, SignUp.class);
        } catch (ValueInstantiationException e) {
            if (e.getCause() instanceof IllegalArgumentException ours) {
                throw ours;
            }
            throw new IllegalArgumentException("not a valid sign-up", e);
        } catch (JacksonException e) {
            throw new IllegalArgumentException("not a valid sign-up", e);
        }
        if (result == null) {
            throw new IllegalArgumentException("not a valid sign-up");
        }
        return result;
    }
}
```

Most of it switches off kindness. A library wants to be helpful, and you want to be exact:

| Setting | Refuses |
|---|---|
| `maxNestingDepth(5)` and the other limits | brackets in brackets in brackets, endless texts and numbers |
| `STRICT_DUPLICATE_DETECTION` | the same name twice, where two programs could each believe another one |
| `FAIL_ON_UNKNOWN_PROPERTIES` | fields that you don't know |
| `FAIL_ON_NULL_FOR_PRIMITIVES` | a missing number that would quietly become 0 |
| `FAIL_ON_TRAILING_TOKENS` | more text after the end |
| `ALLOW_COERCION_OF_SCALARS` off | `"1990"` where a number belongs |

Some of these are already on in Jackson 3. They're written down anyway, because your safety depends on them and an update could change them.

- **The length comes first**, before any work is done (habit 12).
- **One kind of exception** leaves this class. Whoever calls it needs to know nothing about Jackson. The original is kept as the cause.
- **The message is short.** Jackson's own message shows parts of the input and of your classes. That's for your log, not for the stranger.

## A line without an end

`readLine()` waits for the end of the line. If a stranger never sends one, it collects and collects until the memory is full. So read with a limit:

```java
package signup;

import java.io.IOException;
import java.io.Reader;

/** Reads lines from a stranger. A line that is too long ends the reading, before it fills the memory. */
public final class LimitedLines {
    private final Reader in;
    private final int maxChars;

    public LimitedLines(Reader in, int maxChars) {
        this.in = in;
        this.maxChars = maxChars;
    }

    /** The next line without its end, or null when there's nothing left. */
    public String next() throws IOException {
        StringBuilder line = new StringBuilder();
        int c;
        while ((c = in.read()) != -1 && c != '\n') {
            if (line.length() == maxChars) {
                throw new IOException("a line is longer than " + maxChars + " characters");
            }
            line.append((char) c);
        }
        return c == -1 && line.isEmpty() ? null : line.toString();
    }
}
```

```java
package signup;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

public class Main {
    public static void main(String[] args) throws IOException {
        SignUpReader reader = new SignUpReader();
        LimitedLines lines = new LimitedLines(
                new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8)), SignUpReader.MAX_CHARS);
        String line;
        while ((line = lines.next()) != null) {
            try {
                System.out.println("ok      " + reader.read(line));
            } catch (IllegalArgumentException e) {
                System.out.println("refused " + e.getMessage());
            }
        }
    }
}
```

If a line is too long, the program ends with an exception. That's fail closed (habit 4): after a line like this, it isn't clear any more where the next one starts.

## Never read Java objects from outside

Java can write whole objects into a file or a network connection and read them again, with `ObjectOutputStream` and `ObjectInputStream`. It looks practical. Look at what happens when the other side sends something else than you expect:

```java
static class Order implements Serializable {
    String item = "mug";
}

static class Surprise implements Serializable {
    private void readObject(ObjectInputStream in) {
        IO.println("  (code of the sender's choice is running now)");
    }
}

void main() throws Exception {
    // the stranger's side
    ByteArrayOutputStream wire = new ByteArrayOutputStream();
    new ObjectOutputStream(wire).writeObject(new Surprise());

    // our side
    ObjectInputStream in = new ObjectInputStream(new ByteArrayInputStream(wire.toByteArray()));
    IO.println("Reading an order...");
    try {
        Order order = (Order) in.readObject();
        IO.println("Got " + order.item);
    } catch (ClassCastException e) {
        IO.println("Refused: that wasn't an order. Too late.");
    }
}
```

```text
$ java Surprise.java
Reading an order...
  (code of the sender's choice is running now)
Refused: that wasn't an order. Too late.
```

The **sender** chooses which class is created, and its code runs while it's being read. Your cast to `Order` comes too late. Here it's a harmless line of text. In real attacks, the sender combines classes from well-known libraries until one of them starts a program on your computer. Many large Java systems have been taken over in this way.

So: never use `ObjectInputStream` for anything that comes from outside. Use JSON and your own type. The same goes for a setting in JSON libraries that lets the data name the class (in Jackson, "default typing").

> [!NOTE]
> If an old program can't do without it, `ObjectInputFilter` allows only the classes on a list. That's an emergency exit, not a plan.

## Test it with nonsense

```java
package signup;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.io.IOException;
import java.io.Reader;
import java.io.StringReader;
import java.util.Random;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class SignUpTest {
    static final String GOOD = "{\"name\": \"ada\", \"email\": \"Ada@example.com\", \"birthYear\": 1990}";
    final SignUpReader reader = new SignUpReader();

    @Test
    void readsAGoodOne() {
        assertEquals(new SignUp("ada", "ada@example.com", 1990), reader.read(GOOD));
    }

    @ParameterizedTest
    @ValueSource(strings = {"", "null", "42", "[]", "{}", "{\"name\": \"ada\"}", "{\"name\": \"ada\""})
    void refusesWhatIsNotASignUp(String json) {
        assertThrows(IllegalArgumentException.class, () -> reader.read(json));
    }

    @Test
    void refusesAdditions() {
        assertThrows(IllegalArgumentException.class, () -> reader.read(GOOD.replace("}", ", \"admin\": true}")));
        assertThrows(IllegalArgumentException.class, () -> reader.read(GOOD + GOOD));
        assertThrows(IllegalArgumentException.class, () -> reader.read(GOOD.replace("1990", "\"1990\"")));
        assertThrows(IllegalArgumentException.class, () -> reader.read("[".repeat(1_000)));
        assertThrows(IllegalArgumentException.class, () -> reader.read(GOOD + " ".repeat(2_000)));
    }

    @Test
    void neverFailsInAnyOtherWay() {
        Random random = new Random(16);
        for (int i = 0; i < 50_000; i++) {
            StringBuilder broken = new StringBuilder(GOOD);
            for (int n = random.nextInt(4); n >= 0; n--) {
                broken.setCharAt(random.nextInt(broken.length()), (char) random.nextInt(32, 127));
            }
            try {
                reader.read(broken.toString());
            } catch (IllegalArgumentException expected) {
                // refused, as it should be; anything else fails the test
            }
        }
    }

    @Test
    void anEndlessLineIsCutOff() throws IOException {
        Reader endless = new Reader() {
            @Override
            public int read(char[] buffer, int from, int length) {
                java.util.Arrays.fill(buffer, from, from + length, 'x');
                return length;
            }

            @Override
            public void close() {}
        };
        assertThrows(IOException.class, () -> new LimitedLines(endless, 100).next());

        LimitedLines lines = new LimitedLines(new StringReader("one\n\ntwo"), 3);
        assertEquals("one", lines.next());
        assertEquals("", lines.next());
        assertEquals("two", lines.next());
        assertNull(lines.next());
    }
}
```

`neverFailsInAnyOtherWay` changes a few random characters in a good sign-up, 50,000 times. Whatever comes out, the reader has to accept it or refuse it with its own exception. This is called **fuzzing**. The fixed number `16` in `Random` makes it send the same nonsense each time, so a failure can be repeated.

```text
$ mvn test
[INFO] Tests run: 11, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** Write a type and a reader for an order: an item from a list of three, and a number from 1 to 20.

:::solution
```java
public enum Item { MUG, SHIRT, STICKER }

public record Order(Item item, int count) {
    public Order {
        if (item == null) {
            throw new IllegalArgumentException("item: missing");
        }
        if (count < 1 || count > 20) {
            throw new IllegalArgumentException("count: 1 to 20");
        }
    }
}
```

The reader is the same as for `SignUp`, with `Order.class` and one more setting: `.enable(EnumFeature.FAIL_ON_NUMBERS_FOR_ENUMS)`. An `enum` is an allow list by itself, so `"item": "CAR"` is refused. But without that setting, `"item": 1` is read as `SHIRT`, because it's number 1 in the list. Add a constant in front one day, and old orders mean something else. There's no price in it, and that's on purpose. If the order said what it costs, somebody would order for 1 cent.
:::

**2.** An order arrives with `"id": 1042`, and you show order 1042. Mallory changes it to 1041 and sees somebody else's. The number is a perfectly valid one. What is missing?

:::answer
The question whether **this** visitor may see **this** order: `WHERE id = ? AND owner = ?`, with the owner from the login, never from the request. A valid value and a permitted one are two different things. This mistake is at the top of every list of web attacks.
:::

**3.** A stranger sends a ZIP file. It has 40 kilobytes, so your limit lets it in. What else do you check while unpacking?

:::answer
How much comes **out**. A small ZIP can unpack to many gigabytes, a "zip bomb". Count the bytes and the files while unpacking and stop at a limit. And check every name in it as in JV9, because `../../start.sh` is a possible name too.
:::

## Quick reference

| Task | How |
|---|---|
| Read JSON | `mapper.readValue(json, SignUp.class)` |
| Write JSON | `mapper.writeValueAsString(object)` |
| Build a strict mapper | `JsonMapper.builder(factory).enable(...).build()` |
| Only certain words | an `enum` |
| Lines with a limit | your own `LimitedLines` |
| Java objects from outside | never |

## Self-check

**Q1.** Why does `SignUp` have no field `admin`, not even one that is ignored?

:::answer
What isn't there can't be filled in, today or after a change in the settings. The type itself says what a stranger may decide.
:::

**Q2.** Why is the cast `(Order) in.readObject()` no protection?

:::answer
The object is created before the cast looks at it, and code of the sender's choice may run while it's created.
:::

**Q3.** Why check at the border and not wherever a value is used?

:::answer
At the border you do it once and can't forget it. Checks that are spread over the program end up in nine places out of ten.
:::

## Checkpoint

Only what you allow gets in. Next: [passwords and encryption](/tracks/java-foundations/jv17-passwords-and-encryption), so that even a thief with your whole database can't do much with it.

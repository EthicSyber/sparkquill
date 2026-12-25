---
title: "JV13: Databases that can't be talked over"
group: "Part 3: Facing the internet"
summary: Store data with JDBC and SQLite, stop SQL injection for good, and move money completely or not at all.
decks: [java, sql]
---
## What you'll build

`bank`, a small set of accounts that remembers everything after a restart, and never loses a cent on the way:

```text
$ java -jar target/bank-1.0.0.jar
ada pays bob 1500: true
ada pays bob 9900: false
ada pays eve 100:  false
ada     3500
bob     1620
```

## What you'll learn

- Talk to a database from Java
- Send values with `?`, and what to do where `?` isn't allowed
- Transactions: all or nothing
- Let the database guard your rules too
- **Secure habit 14:** a value never becomes a command

## What a database does for you

Files are fine for notes. As soon as many things belong together, change together, and have to be found quickly, you want a database. You talk to it in a language of its own, **SQL**. This lesson explains the few commands it uses:

| Command | Does |
|---|---|
| `CREATE TABLE` | makes a table with named columns |
| `INSERT INTO ... VALUES` | adds a row |
| `SELECT ... FROM ... WHERE` | finds rows |
| `UPDATE ... SET ... WHERE` | changes rows |

**SQLite** is a database in a single file, with no server to install. **JDBC** is the part of Java that talks to databases. It works the same way with SQLite, PostgreSQL and all the others, once you add the right **driver** as a library:

```xml
<dependency>
  <groupId>org.xerial</groupId>
  <artifactId>sqlite-jdbc</artifactId>
  <version>3.55.0.0</version>
</dependency>
```

## Break it: a login without a password

This login puts the question to the database together from pieces of text:

```java
package bank;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;

/** Don't copy this one. */
class Naive {
    public static void main(String[] args) throws SQLException {
        try (Connection db = DriverManager.getConnection("jdbc:sqlite::memory:"); Statement st = db.createStatement()) {
            st.execute("CREATE TABLE account (name TEXT, pin TEXT, balance INTEGER)");
            st.execute("INSERT INTO account VALUES ('ada', '4711', 5000), ('bob', '0815', 120)");

            String sql = "SELECT name, balance FROM account WHERE name = '" + args[0] + "' AND pin = '" + args[1] + "'";
            System.out.println(sql);
            try (ResultSet row = st.executeQuery(sql)) {
                while (row.next()) {
                    System.out.println("Welcome, " + row.getString("name") + ". Balance: " + row.getLong("balance"));
                }
            }
        }
    }
}
```

```text
$ java -cp "target/classes:target/lib/*" bank.Naive ada 4711
SELECT name, balance FROM account WHERE name = 'ada' AND pin = '4711'
Welcome, ada. Balance: 5000
```

(On Windows, write `;` instead of `:` between the two paths.) Now a stranger types something else in place of the PIN:

```text
$ java -cp "target/classes:target/lib/*" bank.Naive ada "x' OR '1'='1"
SELECT name, balance FROM account WHERE name = 'ada' AND pin = 'x' OR '1'='1'
Welcome, ada. Balance: 5000
Welcome, bob. Balance: 120
```

Look at the SQL that was sent. The stranger's `'` ended the text, and the rest became part of the **question**: "... or 1 equals 1", which is always true. All accounts open up, without a single PIN. This is **SQL injection**. It's more than twenty-five years old, it's still found every week, and it has emptied the databases of very large companies.

(There's a second mistake: the PIN is stored so that anyone can read it. JV17 repairs that.)

## Secure habit 14: a value never becomes a command

> [!TIP]
> Send the command and the values **separately**. In SQL, write `?` for every value. Never glue text from outside into a command, whatever the command is for.

With a `PreparedStatement`, the database first gets the SQL with its gaps. It works out what is being asked. Only then come the values, and by then a value can only be a value:

```java
try (PreparedStatement st = db.prepareStatement("SELECT cents FROM account WHERE name = ?")) {
    st.setString(1, name);
    try (ResultSet row = st.executeQuery()) {
        ...
    }
}
```

The gaps count from **1**, not from 0. There's nothing to clean and nothing to forget, and `O'Brien` finally works too.

The same habit holds elsewhere. To start another program from Java, use `new ProcessBuilder("convert", fileName)` with each argument by itself, and never one long line for a shell.

> [!PITFALL]
> A `PreparedStatement` protects only what goes through `?`. `prepareStatement("... WHERE name = '" + name + "'")` is as open as before.

**Where `?` isn't allowed.** Names of tables and columns, and `ORDER BY`, can't be a `?`. There you use an allow list: the stranger picks a word, and **your** code picks the SQL. You'll see this in `list`.

## All or nothing

To move money, one account goes down and another goes up. What if the program ends between the two? The money is gone. A **transaction** ties the steps together: either all of them count, or none does.

```java
db.setAutoCommit(false);   // from here on, nothing is final
// ... several changes ...
db.commit();               // now all of it counts
db.rollback();             // or: forget all of it
```

If the power fails before `commit`, the database puts everything back when it starts again.

## Build bank

The class with all the SQL in it:

```java
package bank;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import java.util.OptionalLong;

/** Accounts in a database file. Money is moved completely or not at all. */
public class Bank implements AutoCloseable {
    public static final long MAX_AMOUNT = 1_000_000;

    public record Account(String name, long cents) {}

    private final Connection db;

    public Bank(String file) throws SQLException {
        db = DriverManager.getConnection("jdbc:sqlite:" + file);
        try (Statement st = db.createStatement()) {
            st.execute("""
                    CREATE TABLE IF NOT EXISTS account (
                        name  TEXT    PRIMARY KEY CHECK (length(name) BETWEEN 3 AND 20),
                        cents INTEGER NOT NULL    CHECK (cents >= 0)
                    ) STRICT
                    """);
        }
    }

    public void open(String name, long cents) throws SQLException {
        try (PreparedStatement st = db.prepareStatement("INSERT INTO account (name, cents) VALUES (?, ?)")) {
            st.setString(1, name);
            st.setLong(2, cents);
            st.executeUpdate();
        }
    }

    public OptionalLong balance(String name) throws SQLException {
        try (PreparedStatement st = db.prepareStatement("SELECT cents FROM account WHERE name = ?")) {
            st.setString(1, name);
            try (ResultSet row = st.executeQuery()) {
                return row.next() ? OptionalLong.of(row.getLong(1)) : OptionalLong.empty();
            }
        }
    }

    /** Returns false, and changes nothing, when there's too little money or no such account. */
    public boolean move(String from, String to, long cents) throws SQLException {
        if (cents < 1 || cents > MAX_AMOUNT || from.equals(to)) {
            throw new IllegalArgumentException("not a valid transfer");
        }
        db.setAutoCommit(false);
        try {
            boolean done = change("UPDATE account SET cents = cents - ? WHERE name = ? AND cents >= ?", cents, from, cents)
                    && change("UPDATE account SET cents = cents + ? WHERE name = ?", cents, to);
            if (done) {
                db.commit();
            } else {
                db.rollback();
            }
            return done;
        } catch (SQLException | RuntimeException e) {
            db.rollback();
            throw e;
        } finally {
            db.setAutoCommit(true);
        }
    }

    public List<Account> list(String sortBy) throws SQLException {
        String order = switch (sortBy) {
            case "name" -> "name";
            case "money" -> "cents DESC, name";
            default -> throw new IllegalArgumentException("sort by name or money");
        };
        List<Account> accounts = new ArrayList<>();
        try (PreparedStatement st = db.prepareStatement("SELECT name, cents FROM account ORDER BY " + order + " LIMIT 100");
                ResultSet row = st.executeQuery()) {
            while (row.next()) {
                accounts.add(new Account(row.getString("name"), row.getLong("cents")));
            }
        }
        return List.copyOf(accounts);
    }

    /** Runs one change, and says whether it touched exactly one row. */
    private boolean change(String sql, Object... values) throws SQLException {
        try (PreparedStatement st = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) {
                st.setObject(i + 1, values[i]);
            }
            return st.executeUpdate() == 1;
        }
    }

    @Override
    public void close() throws SQLException {
        db.close();
    }
}
```

- **The table has rules of its own.** `CHECK (cents >= 0)` makes the database refuse a negative balance, whoever asks, including a program that somebody writes in five years. `PRIMARY KEY` allows each name once. `STRICT` makes SQLite insist on the types.
- **`change(...)`** takes money only `WHERE ... cents >= ?`. The check and the change are **one** command, so nobody can spend the same money in between. More about that in JV15. If exactly one row changed, it worked.
- **`move`** commits only when both steps worked. An unknown receiver leads to `rollback`, and the sender has the money back.
- **`catch ... rollback ... throw e`** is habit 9: clean up, then pass the exception on.
- **`list`** has the allow list for sorting. The text that is glued into the SQL was written by you, and `default` refuses everything else. `LIMIT 100` is habit 8.

```java
package bank;

import java.sql.SQLException;

public class Main {
    public static void main(String[] args) throws SQLException {
        try (Bank bank = new Bank("bank.db")) {
            if (bank.balance("ada").isEmpty()) {
                bank.open("ada", 5_000);
                bank.open("bob", 120);
            }
            System.out.println("ada pays bob 1500: " + bank.move("ada", "bob", 1_500));
            System.out.println("ada pays bob 9900: " + bank.move("ada", "bob", 9_900));
            System.out.println("ada pays eve 100:  " + bank.move("ada", "eve", 100));
            for (Bank.Account a : bank.list("money")) {
                System.out.printf("%-5s %6d%n", a.name(), a.cents());
            }
        }
    }
}
```

The jar needs the driver next to it. Take the `pom.xml` from JV10, change the names, and make these changes. The full file is here:

:::details pom.xml for bank
```xml
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.example</groupId>
  <artifactId>bank</artifactId>
  <version>1.0.0</version>

  <properties>
    <maven.compiler.release>25</maven.compiler.release>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
  </properties>

  <dependencies>
    <dependency>
      <groupId>org.xerial</groupId>
      <artifactId>sqlite-jdbc</artifactId>
      <version>3.55.0.0</version>
    </dependency>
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
        <configuration>
          <argLine>--enable-native-access=ALL-UNNAMED</argLine>
        </configuration>
      </plugin>
      <plugin>
        <artifactId>maven-jar-plugin</artifactId>
        <version>3.5.1</version>
        <configuration>
          <archive>
            <manifest>
              <mainClass>bank.Main</mainClass>
              <addClasspath>true</addClasspath>
              <classpathPrefix>lib/</classpathPrefix>
            </manifest>
            <manifestEntries>
              <Enable-Native-Access>ALL-UNNAMED</Enable-Native-Access>
            </manifestEntries>
          </archive>
        </configuration>
      </plugin>
      <plugin>
        <artifactId>maven-dependency-plugin</artifactId>
        <version>3.11.0</version>
        <executions>
          <execution>
            <phase>package</phase>
            <goals><goal>copy-dependencies</goal></goals>
            <configuration>
              <includeScope>runtime</includeScope>
              <outputDirectory>${project.build.directory}/lib</outputDirectory>
            </configuration>
          </execution>
        </executions>
      </plugin>
    </plugins>
  </build>
</project>
```
:::

`copy-dependencies` puts the libraries into `target/lib`, and `addClasspath` tells the jar to look there. `Enable-Native-Access` allows the driver to use its built-in SQLite, which isn't written in Java. Java prints a warning without it.

## Test it

```java
package bank;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Path;
import java.sql.SQLException;
import java.util.OptionalLong;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class BankTest {
    @TempDir
    Path folder;
    Bank bank;

    @BeforeEach
    void open() throws SQLException {
        bank = new Bank(folder.resolve("test.db").toString());
        bank.open("ada", 5_000);
        bank.open("bob", 120);
    }

    @AfterEach
    void close() throws SQLException {
        bank.close();
    }

    private void assertBalances(long ada, long bob) throws SQLException {
        assertEquals(OptionalLong.of(ada), bank.balance("ada"));
        assertEquals(OptionalLong.of(bob), bank.balance("bob"));
    }

    @Test
    void movesMoney() throws SQLException {
        assertTrue(bank.move("ada", "bob", 5_000));
        assertBalances(0, 5_120);
    }

    @Test
    void tooLittleMoneyChangesNothing() throws SQLException {
        assertFalse(bank.move("ada", "bob", 5_001));
        assertBalances(5_000, 120);
    }

    @Test
    void anUnknownReceiverChangesNothing() throws SQLException {
        assertFalse(bank.move("ada", "eve", 100));
        assertBalances(5_000, 120);
    }

    @ParameterizedTest
    @ValueSource(longs = {0, -100, Bank.MAX_AMOUNT + 1})
    void refusesSillyAmounts(long cents) {
        assertThrows(IllegalArgumentException.class, () -> bank.move("ada", "bob", cents));
    }

    @ParameterizedTest
    @ValueSource(strings = {"' OR '1'='1", "ada' --", "'; DROP TABLE account; --", ""})
    void sqlInANameIsOnlyAStrangeName(String name) throws SQLException {
        assertTrue(bank.balance(name).isEmpty());
        assertFalse(bank.move("ada", name, 100));
        assertBalances(5_000, 120);
    }

    @Test
    void sortsOnlyByWhatIsOnTheList() {
        assertThrows(IllegalArgumentException.class, () -> bank.list("cents; DROP TABLE account"));
    }

    @Test
    void theDatabaseItselfRefusesNegativeMoney() {
        assertThrows(SQLException.class, () -> bank.open("eve", -1));
    }

    @Test
    void remembersAfterARestart() throws SQLException {
        bank.move("ada", "bob", 1_000);
        bank.close();
        bank = new Bank(folder.resolve("test.db").toString());
        assertBalances(4_000, 1_120);
    }
}
```

`@BeforeEach` runs before each test, so every test starts with a fresh database. `@TempDir` gives it a folder that is deleted afterwards. Look at `sqlInANameIsOnlyAStrangeName`: the attack from above is now a test, and it stays one forever.

```text
$ mvn test
[INFO] Tests run: 13, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** The PIN lock from JV3 forgot its count when it was started again. Write a table and a method that lock an account after 5 wrong tries, for 15 minutes, and remember it.

:::hint
Store the number of failures and an `Instant` as whole milliseconds. Which clock do you use, and who hands it to you?
:::

:::solution
```java
st.execute("""
        CREATE TABLE IF NOT EXISTS login_guard (
            name     TEXT PRIMARY KEY,
            failures INTEGER NOT NULL,
            last     INTEGER NOT NULL
        ) STRICT
        """);
```

```java
boolean isLocked(String name) throws SQLException {
    try (PreparedStatement st = db.prepareStatement("SELECT 1 FROM login_guard WHERE name = ? AND failures >= 5 AND last > ?")) {
        st.setString(1, name);
        st.setLong(2, clock.instant().minus(Duration.ofMinutes(15)).toEpochMilli());
        try (ResultSet row = st.executeQuery()) {
            return row.next();
        }
    }
}

void failed(String name) throws SQLException {
    try (PreparedStatement st = db.prepareStatement("""
            INSERT INTO login_guard (name, failures, last) VALUES (?, 1, ?)
            ON CONFLICT (name) DO UPDATE SET failures = failures + 1, last = excluded.last
            """)) {
        st.setString(1, name);
        st.setLong(2, clock.instant().toEpochMilli());
        st.executeUpdate();
    }
}
```

After a right PIN, delete the row. Ask `isLocked` **before** you check the PIN. And only write rows for names that have an account, or a flood of made-up names fills your disk (habit 8).
:::

**2.** A search has to find names that **start** with what somebody typed. The SQL is `WHERE name LIKE ?`, and `%` stands for "anything". What do you put into the gap, and what if somebody types `%`?

:::answer
`typed + "%"`. It's safe from injection, because it goes through the gap. But a typed `%` still means "anything", so the search would show every name. Refuse it with the allow list for names, or mark it as ordinary text with `ESCAPE`.
:::

**3.** In `move`, swap the two changes, so that the receiver gets the money first. Which tests fail? Is it still correct?

:::answer
None fail, and it's still correct, because the transaction ties both together. Without the transaction, it would be the worse order: a crash in between would make money out of nothing.
:::

## Quick reference

| Task | How |
|---|---|
| Open | `DriverManager.getConnection("jdbc:sqlite:file.db")` |
| Values | `prepareStatement("... = ?")`, `st.setString(1, x)` |
| Ask | `st.executeQuery()`, then `while (row.next())` |
| Change | `st.executeUpdate()`, returns how many rows changed |
| All or nothing | `setAutoCommit(false)`, `commit()`, `rollback()` |
| Sort by choice | a `switch` that returns your own SQL |
| Close | everything goes into `try ( ... )` |

## Self-check

**Q1.** Why does a `?` stop SQL injection?

:::answer
The database has already worked out what the command means before the value arrives. So the value can't change the meaning any more.
:::

**Q2.** Your code already checks that the balance never goes below zero. Why have the `CHECK` in the table too?

:::answer
The database outlives the program. Other programs, later versions and repairs by hand all go through the database, and it holds the rule for all of them.
:::

**Q3.** What is left in the database if the power fails right before `commit`?

:::answer
The state from before the transaction. No change of it counts.
:::

## Related

- [SQL from the ground up](/tracks/sql-foundations) if you'd like to learn SQL properly. It's optional.

## Checkpoint

Your data survives restarts, attacks and power cuts. Next: [the web](/tracks/java-foundations/jv14-web), and a guest book entry that takes over the browser.

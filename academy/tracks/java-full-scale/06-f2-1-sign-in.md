---
title: "F2.1: The door"
group: "Level 2: Running (flamewarden)"
summary: A sign-in service that keeps passwords the right way, gives nothing away through the clock, and stays awake when two hundred people arrive at once.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

emberscope ran, printed something and ended. **flamewarden** starts and then stays. Other programs ask it one question all day long: who is this? People sign up, sign in and sign out, and everything goes through it. So it's also where attackers knock first.

```text
$ java -jar target/flamewarden-1.0.0.jar &
flamewarden listens on http://localhost:8080
```

```text
$ curl -d "name=ada&password=correct horse" localhost:8080/signup
welcome
```

```text
$ curl -d "name=ada&password=wrong horse" localhost:8080/login
wrong name or password
```

## What you'll learn

- The shape of a service: a core that knows the rules, and an outside that knows HTTP and SQL
- Storing passwords and tokens so that a stolen database opens nothing
- What an attacker reads from a stopwatch
- Why virtual threads don't help with work, only with waiting

## The plan

```text
core   Passwords  Tokens  UserName
       Accounts: who may come in
         |            |
       Store       HardWork   (interfaces)
         |            |
app    SqliteStore  WorkPool  Server  Main
```

As in emberscope, `core` holds the decisions and touches nothing outside. What it needs from the world is an **interface** that it defines itself: somewhere to store things, and somewhere to do hard work. The clock comes in the same way, as an `InstantSource`. So a test can let twelve hours pass in no time.

## Break it: right, and still wrong

This server keeps the rules you know. Passwords are hashed with 600,000 rounds, every visitor gets a virtual thread, and a wrong name gets the same answer as a wrong password.

```java
import com.sun.net.httpserver.*;
import java.net.*;
import flamewarden.core.*;

final Passwords passwords = new Passwords(Passwords.NORMAL_ROUNDS);
final Map<String, String> users = new ConcurrentHashMap<>();

String signIn(String name, String password) {
    String stored = users.get(name);
    if (stored == null) {
        return "wrong name or password";
    }
    return passwords.matches(password, stored) ? "welcome" : "wrong name or password";
}

void main() throws Exception {
    users.put("ada", passwords.hash("correct horse"));
    HttpServer http = HttpServer.create(new InetSocketAddress("localhost", 8080), 0);
    http.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
    http.createContext("/", request -> {
        try (request) {
            String body = new String(request.getRequestBody().readNBytes(2_000));
            String answer = "ok";
            if (request.getRequestURI().getPath().equals("/login")) {
                String[] parts = body.split("[=&]");
                answer = signIn(parts[1], parts[3]);
            }
            request.sendResponseHeaders(200, answer.length());
            request.getResponseBody().write(answer.getBytes());
        }
    });
    http.start();
}
```

Two small programs attack it. (They're for your own server on your own computer. Pointing them at anybody else's is a crime in most countries.) The first one only measures how long an answer takes, with a password that is always wrong:

```java
import java.net.*;
import java.net.http.*;

void main(String[] names) throws Exception {
    try (HttpClient client = HttpClient.newHttpClient()) {
        for (String name : names) {
            long best = Long.MAX_VALUE;
            for (int i = 0; i < 5; i++) {
                HttpRequest request = HttpRequest.newBuilder(URI.create("http://localhost:8080/login"))
                        .POST(HttpRequest.BodyPublishers.ofString("name=" + name + "&password=just+a+guess")).build();
                long began = System.nanoTime();
                client.send(request, HttpResponse.BodyHandlers.ofString());
                best = Math.min(best, System.nanoTime() - began);
            }
            IO.println("%-8s %4d ms".formatted(name, best / 1_000_000));
        }
    }
}
```

```text
$ java WhoIsThere.java ada eve mallory
ada       134 ms
eve         2 ms
mallory     2 ms
```

The words are the same for all three, and the clock tells everything. `ada` has an account here. Eve and Mallory don't. For a shop, that's a leak. For a site about an illness, it's a disaster.

The second one lets 200 people sign in at the same moment, and meanwhile asks if the service is alive:

```java
import java.net.*;
import java.net.http.*;

// Storm N: N people sign in at the same moment. Meanwhile, somebody else only wants to know if the service is alive.
void main(String[] args) throws Exception {
    int people = Integer.parseInt(args[0]);
    try (HttpClient client = HttpClient.newHttpClient()) {
        HttpRequest login = HttpRequest.newBuilder(URI.create("http://localhost:8080/login"))
                .POST(HttpRequest.BodyPublishers.ofString("name=ada&password=correct+horse")).build();
        HttpRequest health = HttpRequest.newBuilder(URI.create("http://localhost:8080/health")).build();
        List<CompletableFuture<HttpResponse<String>>> logins = new ArrayList<>();
        long began = System.nanoTime();
        for (int i = 0; i < people; i++) {
            logins.add(client.sendAsync(login, HttpResponse.BodyHandlers.ofString()));
        }
        long worst = 0;
        while (!logins.stream().allMatch(CompletableFuture::isDone)) {
            long asked = System.nanoTime();
            client.send(health, HttpResponse.BodyHandlers.ofString());
            worst = Math.max(worst, System.nanoTime() - asked);
            Thread.sleep(20);
        }
        Map<Integer, Integer> answers = new TreeMap<>();
        logins.forEach(answer -> answers.merge(answer.join().statusCode(), 1, Integer::sum));
        IO.println("all answered after %.1f s: %s".formatted((System.nanoTime() - began) / 1e9, answers));
        IO.println("longest wait for /health: %d ms".formatted(worst / 1_000_000));
    }
}
```

```text
$ java Storm.java 200
all answered after 9.1 s: {200=200}
longest wait for /health: 7748 ms
```

For almost eight seconds, the server didn't even answer `/health`, which does nothing at all. We gave each visitor a virtual thread, and those are cheap. But they share a few real ones, one per processor. A virtual thread that **waits** makes room for others. One that **computes** doesn't. Four hashes occupied four processors, and everybody else stood in line. An attacker doesn't need a botnet for that. One laptop is enough.

## Step 1: passwords

```java
package flamewarden.core;

import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Base64;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

/** Turns passwords into something that can be stored, and checks them. Slow on purpose. */
public final class Passwords {
    /** The OWASP recommendation for PBKDF2 with HMAC-SHA256. */
    public static final int NORMAL_ROUNDS = 600_000;

    private static final int MIN_LENGTH = 10;
    private static final int MAX_LENGTH = 200;

    private final SecureRandom random = new SecureRandom();
    private final int rounds;
    private final String nobody;

    public Passwords(int rounds) {
        this.rounds = rounds;
        this.nobody = hash("the password of nobody");
    }

    /** The text to store: rounds, salt and hash. */
    public String hash(String password) {
        byte[] salt = new byte[16];
        random.nextBytes(salt);
        Base64.Encoder b64 = Base64.getEncoder();
        return rounds + ":" + b64.encodeToString(salt) + ":" + b64.encodeToString(derive(password, salt, rounds));
    }

    public boolean matches(String password, String stored) {
        String[] parts = stored.split(":");
        byte[] salt = Base64.getDecoder().decode(parts[1]);
        byte[] expected = Base64.getDecoder().decode(parts[2]);
        return MessageDigest.isEqual(expected, derive(password, salt, Integer.parseInt(parts[0])));
    }

    /** Does the same work as matches, for a name that doesn't exist. So the clock gives nothing away. */
    public boolean matchesNobody(String password) {
        matches(password, nobody);
        return false;
    }

    public static boolean isAcceptable(String password) {
        return password.length() >= MIN_LENGTH && password.length() <= MAX_LENGTH;
    }

    private static byte[] derive(String password, byte[] salt, int rounds) {
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, rounds, 256);
        try {
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("this Java can't do PBKDF2", e);
        } finally {
            spec.clearPassword();
        }
    }
}
```

You know the salt and the rounds from [JV17](/tracks/java-foundations/jv17-passwords-and-encryption). Two things are new:

- **The rounds are stored with each hash.** In five years, 600,000 will be too few. New passwords then get more, and old ones can still be checked.
- **`matchesNobody`** does all the work for a name that doesn't exist, and then says no. It checks against a hash that nobody has the password for. That's the answer to the stopwatch.

`isAcceptable` has a minimum and a maximum, and no rules such as "one digit and one special character". Those only lead to `Password1!`. Length is what helps. The maximum is there because of us: nobody may send ten megabytes that we then have to hash.

> [!NOTE]
> Argon2 is better than PBKDF2, because it also needs a lot of memory, and that makes special hardware for guessing expensive. Java doesn't come with it. As long as you can do without a library, PBKDF2 with enough rounds is a decent choice, and OWASP lists it too.

## Step 2: tokens

After signing in, people don't send their password again with each request. They get a **token**, a random text that nobody can guess:

```java
package flamewarden.core;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.util.Base64;
import java.util.HexFormat;

/** Random texts that nobody can guess, and the fingerprint under which we remember them. */
public final class Tokens {
    private final SecureRandom random = new SecureRandom();

    public String create() {
        byte[] bytes = new byte[32];
        random.nextBytes(bytes);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
    }

    /** A fast hash is right here: a token has 256 random bits, so there's nothing to guess. */
    public static String fingerprint(String token) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(token.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(hash);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("every Java has SHA-256", e);
        }
    }
}
```

The database never sees the token. It stores the fingerprint, and that's enough to recognise it. Whoever steals the database or an old backup finds fingerprints, and there's no way back from them.

Why slow hashing for passwords and a fast one for tokens? Because people choose passwords, and an attacker can go through the popular ones. With 256 random bits there's nothing to go through. All computers in the world wouldn't finish before the sun burns out.

## Step 3: the rules

```java
package flamewarden.core;

import java.time.Duration;
import java.time.InstantSource;
import java.util.Optional;

/** Who may come in. */
public final class Accounts {
    static final Duration SESSION = Duration.ofHours(12);

    public enum SignUp { WELCOME, BAD_NAME, BAD_PASSWORD, NAME_TAKEN }

    private final Store store;
    private final Passwords passwords;
    private final HardWork work;
    private final InstantSource clock;
    private final Tokens tokens = new Tokens();

    public Accounts(Store store, Passwords passwords, HardWork work, InstantSource clock) {
        this.store = store;
        this.passwords = passwords;
        this.work = work;
        this.clock = clock;
    }

    public SignUp signUp(String name, String password) throws BusyException {
        Optional<UserName> user = UserName.parse(name);
        if (user.isEmpty()) {
            return SignUp.BAD_NAME;
        }
        if (!Passwords.isAcceptable(password)) {
            return SignUp.BAD_PASSWORD;
        }
        String hash = work.run(() -> passwords.hash(password));
        return store.addUser(user.get(), hash) ? SignUp.WELCOME : SignUp.NAME_TAKEN;
    }

    /** A token for the session, or nothing. Never why. */
    public Optional<String> signIn(String name, String password) throws BusyException {
        if (!Passwords.isAcceptable(password)) {
            return Optional.empty();
        }
        Optional<UserName> user = UserName.parse(name);
        Optional<String> stored = user.flatMap(store::passwordHash);
        boolean isRight = work.run(() -> stored.map(hash -> passwords.matches(password, hash)).orElseGet(() -> passwords.matchesNobody(password)));
        if (!isRight) {
            return Optional.empty();
        }
        String token = tokens.create();
        store.addSession(Tokens.fingerprint(token), user.orElseThrow(), clock.instant().plus(SESSION));
        return Optional.of(token);
    }

    public Optional<UserName> whoIs(String token) {
        return store.sessionOwner(Tokens.fingerprint(token), clock.instant());
    }

    public void signOut(String token) {
        store.removeSession(Tokens.fingerprint(token));
    }
}
```

Read `signIn` slowly. There's no early `return` between looking up the name and hashing. Both ways do the same work, in the same place.

`signUp` does tell you that a name is taken. It can't do otherwise, or people couldn't choose one. That's an honest hole, and there are two ways to deal with it: limit how often somebody may ask (the next lesson), or use email addresses and send the answer there.

And `addUser` returns `false` if the name is taken. It doesn't ask first and insert afterwards. That would be two steps, and between them somebody else could take the name. The database does both in one: `ON CONFLICT DO NOTHING`, and then we look at the number of rows.

## Step 4: hard work gets its own room

```java
package flamewarden.app;

import flamewarden.core.BusyException;
import flamewarden.core.HardWork;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Future;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.function.Supplier;

/** A few threads of their own for passwords, and a short line in front of them. */
final class WorkPool implements HardWork, AutoCloseable {
    private final ThreadPoolExecutor threads;

    WorkPool(int size, int waiting) {
        threads = new ThreadPoolExecutor(size, size, 0, TimeUnit.SECONDS, new ArrayBlockingQueue<>(waiting));
    }

    /** Half of the processors. The other half is for everybody who doesn't sign in right now. */
    static WorkPool forThisComputer() {
        int size = Math.max(1, Runtime.getRuntime().availableProcessors() / 2);
        return new WorkPool(size, size * 10);
    }

    @Override
    public <T> T run(Supplier<T> work) throws BusyException {
        Future<T> result;
        try {
            result = threads.submit(work::get);
        } catch (RejectedExecutionException e) {
            throw new BusyException();
        }
        try {
            return result.get();
        } catch (ExecutionException e) {
            throw new IllegalStateException("the work failed", e.getCause());
        } catch (InterruptedException e) {
            result.cancel(true);
            Thread.currentThread().interrupt();
            throw new BusyException();
        }
    }

    @Override
    public void close() {
        threads.close();
    }
}
```

Three decisions are in here:

- **Real threads, and only half as many as processors.** Hashing can take up half of the computer, and never more. The rest stays free for everybody else.
- **A short line.** The queue has a fixed length. Remember [habit 8](/tracks/java-foundations/jv07-collections): limit whatever grows. `Executors.newFixedThreadPool` has a line without an end, and that's how services die at night: each waiting job needs memory, and the ones at the end belong to people who gave up long ago.
- **When the line is full, we say so at once.** `BusyException` becomes a 503 with `Retry-After`. That feels rude. But 168 quick answers of "please try again" are better than 200 people who stare at a white page.

## Step 5: the outside

```java
private void handle(HttpExchange request) throws IOException {
    try (request) {
        Answer answer;
        try {
            answer = route(request);
        } catch (IllegalArgumentException e) {
            answer = new Answer(400, "bad request");
        } catch (BusyException e) {
            request.getResponseHeaders().set("Retry-After", "5");
            answer = new Answer(503, "busy, please try again");
        } catch (RuntimeException e) {
            LOG.log(Level.ERROR, "request failed", e);
            answer = new Answer(500, "something went wrong");
        }
        byte[] bytes = (answer.text() + "\n").getBytes(StandardCharsets.UTF_8);
        request.getResponseHeaders().set("Content-Type", "text/plain; charset=utf-8");
        request.getResponseHeaders().set("Cache-Control", "no-store");
        request.sendResponseHeaders(answer.status(), bytes.length);
        request.getResponseBody().write(bytes);
    }
}
```

Every way out of this method sends an answer. What a visitor did wrong is a 400 without any details. What **we** did wrong is a 500, and the details go into our log and not to the visitor.

It listens on the loopback address, so only this computer can reach it. In front of it goes a proxy such as Caddy or nginx that speaks HTTPS. Don't write that part yourself.

```java
SqliteStore(String file) {
    try {
        db = DriverManager.getConnection("jdbc:sqlite:" + file);
        try (Statement st = db.createStatement()) {
            st.execute("PRAGMA journal_mode = WAL");
            st.execute("PRAGMA synchronous = FULL");
            st.execute("""
                    CREATE TABLE IF NOT EXISTS account (
                        name     TEXT PRIMARY KEY,
                        password TEXT NOT NULL
                    ) STRICT
                    """);
            st.execute("""
                    CREATE TABLE IF NOT EXISTS session (
```

`synchronous = FULL` makes SQLite wait until the disk says it has everything. That costs a few milliseconds for each sign-up. In exchange, "welcome" is a promise. You'll test that promise in F2.4 with `kill -9`.

## Again, with ours

```text
$ java WhoIsThere.java ada eve mallory
ada       138 ms
eve       143 ms
mallory   143 ms

$ java Storm.java 200
all answered after 2.6 s: {200=32, 503=168}
longest wait for /health: 118 ms
```

The stopwatch shows nothing useful any more. In the storm, 32 people got in, 168 were asked to come back, and `/health` never took longer than an eighth of a second.

```text
$ mvn test
[INFO] Tests run: 6, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

Look at `aStolenDatabaseOpensNothing` in the tests. It reads the files of the database like a thief, and looks for the token and the password. You can write such a test for every promise of the kind "this never ends up there".

## Practice

**1.** Set the rounds to 10 in `Main` and run `WhoIsThere` against it. Then set them back. What do you conclude?

:::answer
All names take about 2 ms, and the difference would be too small to see through a network. But guessing has become 60,000 times cheaper for somebody who steals the database. The slow hash makes the clock talk, and `matchesNobody` makes it quiet again. You need both.
:::

**2.** OWASP raises its recommendation. How do old accounts get more rounds, although you don't know their passwords?

:::hint
There's one moment when you do know the password.
:::

:::solution
Right after a successful sign-in. `Passwords` learns to ask:

```java
public boolean isOutdated(String stored) {
    return Integer.parseInt(stored.substring(0, stored.indexOf(':'))) < rounds;
}
```

And in `Accounts.signIn`, after the check, this goes to the `WorkPool` as well: hash the password again and store it. Whoever hasn't signed in for years keeps the old hash. Some services delete those one day, and send a mail with a link when the person comes back.
:::

**3.** Somebody suggests taking all processors for the hashes, so that more people get in. What do you say?

:::answer
In a storm, a few more would get in. Everything else would stand still: `/health`, `/me` and `/logout`. And if a load balancer asks `/health` and gets no answer, it takes the server away, the others get its visitors, and they fall over next. One server that says "busy" is better than none.
:::

## The files

:::solution .gitignore
```text
target/
lab/
*.db
*.db-shm
*.db-wal
```
:::

:::solution pom.xml
```xml
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.example</groupId>
  <artifactId>flamewarden</artifactId>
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
              <mainClass>flamewarden.app.Main</mainClass>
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

:::solution src/main/java/flamewarden/app/Form.java
```java
package flamewarden.app;

import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

/** The fields of a form, as browsers and curl -d send them: name=ada&password=... */
record Form(Map<String, String> fields) {
    static Form parse(String body) {
        Map<String, String> fields = new HashMap<>();
        for (String pair : body.split("&")) {
            String[] parts = pair.split("=", 2);
            if (parts.length != 2 || fields.put(decode(parts[0]), decode(parts[1])) != null) {
                throw new IllegalArgumentException("not a form");
            }
        }
        return new Form(Map.copyOf(fields));
    }

    String get(String name) {
        String value = fields.get(name);
        if (value == null) {
            throw new IllegalArgumentException("a field is missing");
        }
        return value;
    }

    private static String decode(String text) {
        return URLDecoder.decode(text, StandardCharsets.UTF_8);
    }

    /** Never the values: one of them is a password, and this could end up in a log. */
    @Override
    public String toString() {
        return "Form" + fields.keySet();
    }
}
```
:::

:::solution src/main/java/flamewarden/app/Main.java
```java
package flamewarden.app;

import flamewarden.core.Accounts;
import flamewarden.core.Passwords;
import java.io.IOException;
import java.time.InstantSource;

public class Main {
    public static void main(String[] args) throws IOException {
        SqliteStore store = new SqliteStore("flamewarden.db");
        Accounts accounts = new Accounts(store, new Passwords(Passwords.NORMAL_ROUNDS), WorkPool.forThisComputer(), InstantSource.system());
        Server server = new Server(8080, accounts);
        System.out.println("flamewarden listens on http://localhost:" + server.port());
    }
}
```
:::

:::solution src/main/java/flamewarden/app/Server.java
```java
package flamewarden.app;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import flamewarden.core.Accounts;
import flamewarden.core.BusyException;
import java.io.IOException;
import java.lang.System.Logger.Level;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** The service as others see it: a handful of addresses, and a number for every answer. */
final class Server implements AutoCloseable {
    private static final int MAX_BODY = 2_000;
    private static final System.Logger LOG = System.getLogger("flamewarden");

    private final HttpServer http;
    private final ExecutorService visitors = Executors.newVirtualThreadPerTaskExecutor();
    private final Accounts accounts;

    Server(int port, Accounts accounts) throws IOException {
        this.accounts = accounts;
        http = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), port), 0);
        http.setExecutor(visitors);
        http.createContext("/", this::handle);
        http.start();
    }

    int port() {
        return http.getAddress().getPort();
    }

    private record Answer(int status, String text) {}

    private void handle(HttpExchange request) throws IOException {
        try (request) {
            Answer answer;
            try {
                answer = route(request);
            } catch (IllegalArgumentException e) {
                answer = new Answer(400, "bad request");
            } catch (BusyException e) {
                request.getResponseHeaders().set("Retry-After", "5");
                answer = new Answer(503, "busy, please try again");
            } catch (RuntimeException e) {
                LOG.log(Level.ERROR, "request failed", e);
                answer = new Answer(500, "something went wrong");
            }
            byte[] bytes = (answer.text() + "\n").getBytes(StandardCharsets.UTF_8);
            request.getResponseHeaders().set("Content-Type", "text/plain; charset=utf-8");
            request.getResponseHeaders().set("Cache-Control", "no-store");
            request.sendResponseHeaders(answer.status(), bytes.length);
            request.getResponseBody().write(bytes);
        }
    }

    private Answer route(HttpExchange request) throws IOException, BusyException {
        return switch (request.getRequestMethod() + " " + request.getRequestURI().getPath()) {
            case "GET /health" -> new Answer(200, "ok");
            case "POST /signup" -> signUp(form(request));
            case "POST /login" -> signIn(form(request));
            case "GET /me" -> accounts.whoIs(token(request)).map(name -> new Answer(200, name.text())).orElse(new Answer(401, "please sign in"));
            case "POST /logout" -> {
                accounts.signOut(token(request));
                yield new Answer(200, "goodbye");
            }
            default -> new Answer(404, "not found");
        };
    }

    private Answer signUp(Form form) throws BusyException {
        return switch (accounts.signUp(form.get("name"), form.get("password"))) {
            case WELCOME -> new Answer(201, "welcome");
            case BAD_NAME -> new Answer(400, "a name has 3 to 30 characters: a to z, 0 to 9, _ and -");
            case BAD_PASSWORD -> new Answer(400, "a password has 10 to 200 characters");
            case NAME_TAKEN -> new Answer(409, "this name is taken");
        };
    }

    private Answer signIn(Form form) throws BusyException {
        Optional<String> token = accounts.signIn(form.get("name"), form.get("password"));
        return token.map(text -> new Answer(200, text)).orElse(new Answer(401, "wrong name or password"));
    }

    private static Form form(HttpExchange request) throws IOException {
        byte[] body = request.getRequestBody().readNBytes(MAX_BODY + 1);
        if (body.length > MAX_BODY) {
            throw new IllegalArgumentException("too large");
        }
        return Form.parse(new String(body, StandardCharsets.UTF_8));
    }

    private static String token(HttpExchange request) {
        String header = request.getRequestHeaders().getFirst("Authorization");
        return header != null && header.startsWith("Bearer ") ? header.substring("Bearer ".length()) : "";
    }

    @Override
    public void close() {
        http.stop(0);
        visitors.close();
    }
}
```
:::

:::solution src/main/java/flamewarden/app/SqliteStore.java
```java
package flamewarden.app;

import flamewarden.core.Store;
import flamewarden.core.UserName;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.time.Instant;
import java.util.Optional;
import java.util.concurrent.locks.ReentrantLock;

/** Keeps everything in one SQLite file. One thread at a time, because SQLite writes that way too. */
final class SqliteStore implements Store, AutoCloseable {
    private final Connection db;
    private final ReentrantLock lock = new ReentrantLock();

    SqliteStore(String file) {
        try {
            db = DriverManager.getConnection("jdbc:sqlite:" + file);
            try (Statement st = db.createStatement()) {
                st.execute("PRAGMA journal_mode = WAL");
                st.execute("PRAGMA synchronous = FULL");
                st.execute("""
                        CREATE TABLE IF NOT EXISTS account (
                            name     TEXT PRIMARY KEY,
                            password TEXT NOT NULL
                        ) STRICT
                        """);
                st.execute("""
                        CREATE TABLE IF NOT EXISTS session (
                            fingerprint TEXT PRIMARY KEY,
                            name        TEXT NOT NULL REFERENCES account (name),
                            expires     INTEGER NOT NULL
                        ) STRICT
                        """);
            }
        } catch (SQLException e) {
            throw new IllegalStateException("can't open the database", e);
        }
    }

    @Override
    public boolean addUser(UserName name, String passwordHash) {
        return change("INSERT INTO account (name, password) VALUES (?, ?) ON CONFLICT DO NOTHING", name.text(), passwordHash) == 1;
    }

    @Override
    public Optional<String> passwordHash(UserName name) {
        return ask("SELECT password FROM account WHERE name = ?", name.text());
    }

    @Override
    public void addSession(String fingerprint, UserName name, Instant expires) {
        change("INSERT INTO session (fingerprint, name, expires) VALUES (?, ?, ?)", fingerprint, name.text(), expires.toEpochMilli());
    }

    @Override
    public Optional<UserName> sessionOwner(String fingerprint, Instant now) {
        return ask("SELECT name FROM session WHERE fingerprint = ? AND expires > ?", fingerprint, now.toEpochMilli()).map(UserName::new);
    }

    @Override
    public void removeSession(String fingerprint) {
        change("DELETE FROM session WHERE fingerprint = ?", fingerprint);
    }

    private int change(String sql, Object... values) {
        lock.lock();
        try (PreparedStatement st = prepare(sql, values)) {
            return st.executeUpdate();
        } catch (SQLException e) {
            throw new IllegalStateException("the database failed", e);
        } finally {
            lock.unlock();
        }
    }

    private Optional<String> ask(String sql, Object... values) {
        lock.lock();
        try (PreparedStatement st = prepare(sql, values); ResultSet row = st.executeQuery()) {
            return row.next() ? Optional.of(row.getString(1)) : Optional.empty();
        } catch (SQLException e) {
            throw new IllegalStateException("the database failed", e);
        } finally {
            lock.unlock();
        }
    }

    private PreparedStatement prepare(String sql, Object... values) throws SQLException {
        PreparedStatement st = db.prepareStatement(sql);
        for (int i = 0; i < values.length; i++) {
            st.setObject(i + 1, values[i]);
        }
        return st;
    }

    @Override
    public void close() {
        lock.lock();
        try {
            db.close();
        } catch (SQLException e) {
            throw new IllegalStateException("can't close the database", e);
        } finally {
            lock.unlock();
        }
    }
}
```
:::

:::solution src/main/java/flamewarden/app/WorkPool.java
```java
package flamewarden.app;

import flamewarden.core.BusyException;
import flamewarden.core.HardWork;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Future;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.function.Supplier;

/** A few threads of their own for passwords, and a short line in front of them. */
final class WorkPool implements HardWork, AutoCloseable {
    private final ThreadPoolExecutor threads;

    WorkPool(int size, int waiting) {
        threads = new ThreadPoolExecutor(size, size, 0, TimeUnit.SECONDS, new ArrayBlockingQueue<>(waiting));
    }

    /** Half of the processors. The other half is for everybody who doesn't sign in right now. */
    static WorkPool forThisComputer() {
        int size = Math.max(1, Runtime.getRuntime().availableProcessors() / 2);
        return new WorkPool(size, size * 10);
    }

    @Override
    public <T> T run(Supplier<T> work) throws BusyException {
        Future<T> result;
        try {
            result = threads.submit(work::get);
        } catch (RejectedExecutionException e) {
            throw new BusyException();
        }
        try {
            return result.get();
        } catch (ExecutionException e) {
            throw new IllegalStateException("the work failed", e.getCause());
        } catch (InterruptedException e) {
            result.cancel(true);
            Thread.currentThread().interrupt();
            throw new BusyException();
        }
    }

    @Override
    public void close() {
        threads.close();
    }
}
```
:::

:::solution src/main/java/flamewarden/core/Accounts.java
```java
package flamewarden.core;

import java.time.Duration;
import java.time.InstantSource;
import java.util.Optional;

/** Who may come in. */
public final class Accounts {
    static final Duration SESSION = Duration.ofHours(12);

    public enum SignUp { WELCOME, BAD_NAME, BAD_PASSWORD, NAME_TAKEN }

    private final Store store;
    private final Passwords passwords;
    private final HardWork work;
    private final InstantSource clock;
    private final Tokens tokens = new Tokens();

    public Accounts(Store store, Passwords passwords, HardWork work, InstantSource clock) {
        this.store = store;
        this.passwords = passwords;
        this.work = work;
        this.clock = clock;
    }

    public SignUp signUp(String name, String password) throws BusyException {
        Optional<UserName> user = UserName.parse(name);
        if (user.isEmpty()) {
            return SignUp.BAD_NAME;
        }
        if (!Passwords.isAcceptable(password)) {
            return SignUp.BAD_PASSWORD;
        }
        String hash = work.run(() -> passwords.hash(password));
        return store.addUser(user.get(), hash) ? SignUp.WELCOME : SignUp.NAME_TAKEN;
    }

    /** A token for the session, or nothing. Never why. */
    public Optional<String> signIn(String name, String password) throws BusyException {
        if (!Passwords.isAcceptable(password)) {
            return Optional.empty();
        }
        Optional<UserName> user = UserName.parse(name);
        Optional<String> stored = user.flatMap(store::passwordHash);
        boolean isRight = work.run(() -> stored.map(hash -> passwords.matches(password, hash)).orElseGet(() -> passwords.matchesNobody(password)));
        if (!isRight) {
            return Optional.empty();
        }
        String token = tokens.create();
        store.addSession(Tokens.fingerprint(token), user.orElseThrow(), clock.instant().plus(SESSION));
        return Optional.of(token);
    }

    public Optional<UserName> whoIs(String token) {
        return store.sessionOwner(Tokens.fingerprint(token), clock.instant());
    }

    public void signOut(String token) {
        store.removeSession(Tokens.fingerprint(token));
    }
}
```
:::

:::solution src/main/java/flamewarden/core/BusyException.java
```java
package flamewarden.core;

/** There's more to do than we can manage. Come back later. */
public class BusyException extends Exception {
    private static final long serialVersionUID = 1;

    public BusyException() {
        super("too busy");
    }
}
```
:::

:::solution src/main/java/flamewarden/core/HardWork.java
```java
package flamewarden.core;

import java.util.function.Supplier;

/** Runs work that keeps a processor busy, and never more of it than the computer can take. */
public interface HardWork {
    <T> T run(Supplier<T> work) throws BusyException;
}
```
:::

:::solution src/main/java/flamewarden/core/Passwords.java
```java
package flamewarden.core;

import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Base64;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

/** Turns passwords into something that can be stored, and checks them. Slow on purpose. */
public final class Passwords {
    /** The OWASP recommendation for PBKDF2 with HMAC-SHA256. */
    public static final int NORMAL_ROUNDS = 600_000;

    private static final int MIN_LENGTH = 10;
    private static final int MAX_LENGTH = 200;

    private final SecureRandom random = new SecureRandom();
    private final int rounds;
    private final String nobody;

    public Passwords(int rounds) {
        this.rounds = rounds;
        this.nobody = hash("the password of nobody");
    }

    /** The text to store: rounds, salt and hash. */
    public String hash(String password) {
        byte[] salt = new byte[16];
        random.nextBytes(salt);
        Base64.Encoder b64 = Base64.getEncoder();
        return rounds + ":" + b64.encodeToString(salt) + ":" + b64.encodeToString(derive(password, salt, rounds));
    }

    public boolean matches(String password, String stored) {
        String[] parts = stored.split(":");
        byte[] salt = Base64.getDecoder().decode(parts[1]);
        byte[] expected = Base64.getDecoder().decode(parts[2]);
        return MessageDigest.isEqual(expected, derive(password, salt, Integer.parseInt(parts[0])));
    }

    /** Does the same work as matches, for a name that doesn't exist. So the clock gives nothing away. */
    public boolean matchesNobody(String password) {
        matches(password, nobody);
        return false;
    }

    public static boolean isAcceptable(String password) {
        return password.length() >= MIN_LENGTH && password.length() <= MAX_LENGTH;
    }

    private static byte[] derive(String password, byte[] salt, int rounds) {
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, rounds, 256);
        try {
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("this Java can't do PBKDF2", e);
        } finally {
            spec.clearPassword();
        }
    }
}
```
:::

:::solution src/main/java/flamewarden/core/Store.java
```java
package flamewarden.core;

import java.time.Instant;
import java.util.Optional;

/** What the service has to remember. When a method returns, it's safely stored. */
public interface Store {
    /** False if the name is taken. */
    boolean addUser(UserName name, String passwordHash);

    Optional<String> passwordHash(UserName name);

    void addSession(String fingerprint, UserName name, Instant expires);

    Optional<UserName> sessionOwner(String fingerprint, Instant now);

    void removeSession(String fingerprint);
}
```
:::

:::solution src/main/java/flamewarden/core/Tokens.java
```java
package flamewarden.core;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.util.Base64;
import java.util.HexFormat;

/** Random texts that nobody can guess, and the fingerprint under which we remember them. */
public final class Tokens {
    private final SecureRandom random = new SecureRandom();

    public String create() {
        byte[] bytes = new byte[32];
        random.nextBytes(bytes);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
    }

    /** A fast hash is right here: a token has 256 random bits, so there's nothing to guess. */
    public static String fingerprint(String token) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(token.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(hash);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("every Java has SHA-256", e);
        }
    }
}
```
:::

:::solution src/main/java/flamewarden/core/UserName.java
```java
package flamewarden.core;

import java.util.Optional;
import java.util.regex.Pattern;

/** A name that is allowed. There's no other kind. */
public record UserName(String text) {
    private static final Pattern ALLOWED = Pattern.compile("[a-z][a-z0-9_-]{2,29}");

    public UserName {
        if (!ALLOWED.matcher(text).matches()) {
            throw new IllegalArgumentException("not a user name");
        }
    }

    public static Optional<UserName> parse(String text) {
        return ALLOWED.matcher(text).matches() ? Optional.of(new UserName(text)) : Optional.empty();
    }

    @Override
    public String toString() {
        return text;
    }
}
```
:::

:::solution src/test/java/flamewarden/app/ServerTest.java
```java
package flamewarden.app;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import flamewarden.core.Accounts;
import flamewarden.core.Passwords;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/** The whole service, seen from outside. Only the clock and the number of rounds are ours. */
class ServerTest {
    static final String ADA = "name=ada&password=correct+horse";

    @TempDir
    Path folder;

    Instant now = Instant.parse("2026-12-25T12:00:00Z");
    WorkPool pool;
    SqliteStore store;
    Server server;
    final HttpClient client = HttpClient.newHttpClient();

    @BeforeEach
    void start() throws IOException {
        pool = new WorkPool(2, 4);
        store = new SqliteStore(folder.resolve("test.db").toString());
        server = new Server(0, new Accounts(store, new Passwords(1_000), pool, () -> now));
    }

    @AfterEach
    void stop() {
        server.close();
        pool.close();
        store.close();
        client.close();
    }

    HttpResponse<String> send(HttpRequest.Builder request) {
        try {
            return client.send(request.build(), BodyHandlers.ofString());
        } catch (IOException | InterruptedException e) {
            throw new IllegalStateException(e);
        }
    }

    HttpRequest.Builder to(String path) {
        return HttpRequest.newBuilder(URI.create("http://localhost:" + server.port() + path)).timeout(Duration.ofSeconds(10));
    }

    int post(String path, String body) {
        return send(to(path).POST(BodyPublishers.ofString(body))).statusCode();
    }

    String signIn(String body) {
        return send(to("/login").POST(BodyPublishers.ofString(body))).body().strip();
    }

    HttpResponse<String> me(String token) {
        return send(to("/me").header("Authorization", "Bearer " + token));
    }

    @Test
    void fromSignUpToSignOut() {
        assertEquals(201, post("/signup", ADA));
        String token = signIn(ADA);
        assertEquals("ada\n", me(token).body());
        assertNotEquals(token, signIn(ADA));

        send(to("/logout").header("Authorization", "Bearer " + token).POST(BodyPublishers.noBody()));
        assertEquals(401, me(token).statusCode());
    }

    @Test
    void wrongIsWrongAndNobodyLearnsWhy() {
        post("/signup", ADA);
        HttpResponse<String> badPassword = send(to("/login").POST(BodyPublishers.ofString("name=ada&password=wrong+horse")));
        HttpResponse<String> noSuchName = send(to("/login").POST(BodyPublishers.ofString("name=eve&password=wrong+horse")));
        assertEquals(401, badPassword.statusCode());
        assertEquals(401, noSuchName.statusCode());
        assertEquals(badPassword.body(), noSuchName.body());
        assertEquals(401, me("").statusCode());
        assertEquals(401, me("x' OR '1'='1").statusCode());
    }

    @Test
    void aSessionEnds() {
        post("/signup", ADA);
        String token = signIn(ADA);
        now = now.plus(Duration.ofHours(12)).minusMillis(1);
        assertEquals(200, me(token).statusCode());
        now = now.plusMillis(1);
        assertEquals(401, me(token).statusCode());
    }

    @Test
    void refusesBadRequests() {
        for (String body : List.of("", "name=ada", "name=ada&name=eve&password=correct+horse", "name=%zz&password=x", "x".repeat(5_000))) {
            assertEquals(400, post("/signup", body), body);
        }
        assertEquals(400, post("/signup", "name=Ada&password=correct+horse"));
        assertEquals(400, post("/signup", "name=ada&password=short"));
        assertEquals(201, post("/signup", ADA));
        assertEquals(409, post("/signup", ADA));
        assertEquals(404, post("/admin", ""));
    }

    @Test
    void aStolenDatabaseOpensNothing() throws IOException {
        post("/signup", ADA);
        String token = signIn(ADA);
        store.close();
        StringBuilder everything = new StringBuilder();
        try (var files = Files.list(folder)) {
            for (Path file : files.toList()) {
                everything.append(Files.readString(file, StandardCharsets.ISO_8859_1));
            }
        }
        assertTrue(everything.toString().contains("ada"));
        assertFalse(everything.toString().contains(token));
        assertFalse(everything.toString().contains("correct horse"));
    }

    @Test
    void tooManyAtOnceAreSentAwayAndNobodyIsForgotten() {
        post("/signup", ADA);
        List<CompletableFuture<Integer>> all = new ArrayList<>();
        for (int i = 0; i < 300; i++) {
            all.add(client.sendAsync(to("/login").POST(BodyPublishers.ofString(ADA)).build(), BodyHandlers.ofString()).thenApply(HttpResponse::statusCode));
        }
        List<Integer> answers = all.stream().map(CompletableFuture::join).toList();
        assertEquals(List.of(), answers.stream().filter(status -> status != 200 && status != 503).toList());
        assertTrue(answers.contains(200));
        assertEquals(200, post("/login", ADA));
    }
}
```
:::

## Self-check

**Q1.** The answer for a wrong name and for a wrong password was the same, word for word. How did the attacker still tell them apart?

:::answer
By the time it took. For a name that didn't exist, nothing was hashed, and the answer came after 2 ms and not after 134.
:::

**Q2.** Why do passwords need a slow hash, and tokens don't?

:::answer
People choose passwords, so an attacker can try the likely ones. A token has 256 random bits, and nobody can try them all, however fast the hash is.
:::

**Q3.** Each visitor had a virtual thread of their own. Why did the server still stop answering?

:::answer
Virtual threads take turns on a few real ones, and make room only while they wait. Hashing doesn't wait. A few hashes occupied all the processors.
:::

## Checkpoint

The door has a lock now. But anybody may try as often as they like. Next: [the guessers](/tracks/java-full-scale/f2-2-guessers), who know the hundred most popular passwords.

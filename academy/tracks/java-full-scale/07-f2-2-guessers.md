---
title: "F2.2: The guessers"
group: "Level 2: Running (flamewarden)"
summary: Stop people who guess passwords, without giving them a button that locks everybody else out, and without a counter that eats your memory.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

A service that slows down whoever guesses, and lets Ada in all the same:

```text
One password for everybody: 1 accounts opened, 9990 tries refused
Ada, on a laptop known to us: got in 168 of 168 times
Guesses against Ada in a week, from anywhere: 1017
```

## What you'll learn

- Why the lock from every textbook is a weapon
- A counter that needs one number per person, and never grows without limit
- Paying before trying, so that a thousand guesses at once are no trick
- Whom to believe when a request says where it comes from

## Break it: five wrong passwords, and you're locked

Everybody knows this lock from somewhere, and you could write it in ten minutes:

```java
// The lock from every textbook: five wrong passwords, and the name is locked for 15 minutes.
final Map<String, Integer> failures = new ConcurrentHashMap<>();
final Map<String, Instant> lockedUntil = new ConcurrentHashMap<>();
Instant now = Instant.parse("2026-12-25T00:00:00Z");

boolean mayTry(String name) {
    return !lockedUntil.getOrDefault(name, Instant.MIN).isAfter(now);
}

void wrong(String name) {
    if (failures.merge(name, 1, Integer::sum) >= 5) {
        lockedUntil.put(name, now.plus(Duration.ofMinutes(15)));
        failures.remove(name);
    }
}

void main() {
    // 1. One popular password, tried once on each of 10,000 names. Every hundredth person really uses it.
    int opened = 0;
    int refused = 0;
    for (int person = 0; person < 10_000; person++) {
        if (!mayTry("person" + person)) {
            refused++;
        } else if (person % 100 == 0) {
            opened++;
        } else {
            wrong("person" + person);
        }
    }
    IO.println("One password for everybody: %d accounts opened, %d tries refused".formatted(opened, refused));

    // 2. Mallory doesn't want to get in. They only want to keep Ada out. Ada tries every hour for a week.
    int adaGotIn = 0;
    for (int minute = 0; minute < 7 * 24 * 60; minute++) {
        if (minute % 60 == 37 && mayTry("ada")) {
            adaGotIn++;
        }
        while (mayTry("ada")) {
            wrong("ada");
        }
        now = now.plus(Duration.ofMinutes(1));
    }
    IO.println("Ada, with the right password: got in %d of 168 times".formatted(adaGotIn));

    // 3. A thousand guesses at the same moment. Checking a password takes a while, here 50 ms.
    AtomicInteger checked = new AtomicInteger();
    try (ExecutorService threads = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 1_000; i++) {
            threads.submit(() -> {
                if (mayTry("bob")) {
                    checked.incrementAndGet();
                    Thread.sleep(50);
                    wrong("bob");
                }
                return null;
            });
        }
    }
    IO.println("A thousand guesses at once: %d were checked, not 5".formatted(checked.get()));
}
```

```text
$ java NaiveLock.java
One password for everybody: 100 accounts opened, 0 tries refused
Ada, with the right password: got in 0 of 168 times
A thousand guesses at once: 1000 were checked, not 5
```

It fails three times:

1. **Guessing the other way round.** The attacker doesn't try many passwords for one name. They try **one** password for many names. Nobody gets five wrong tries, so nobody is ever locked. This is called password spraying, and a hundred doors opened.
2. **The lock works for the attacker.** Mallory doesn't want to get in. Five wrong passwords every 15 minutes are enough, and Ada stays out for a week. With the right password! We've built a button that locks out anybody you like.
3. **Check, then count.** A thousand guesses arrive in the same moment. Each one looks at the counter, sees zero, and starts checking. The counter is right, only too late.

## Step 1: a counter with one number

The usual idea is a list of the last tries for each name. That list belongs to the attacker, and they can make it as long as they like. We need something small.

Think of a jar with ten coins. A try costs one, and every ten minutes a new coin falls in, until the jar is full. This is called a **token bucket**. You don't have to count coins, though. It's enough to know **when the jar will be full again**:

```java
package flamewarden.core;

import java.time.Duration;
import java.time.InstantSource;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.locks.ReentrantLock;

/**
 * Gives every key a number of tries at once, and then one more after each interval.
 * For each key it remembers a single number: the moment when all its tries are back.
 */
public final class Throttle {
    private static final String EVERYBODY_ELSE = "";

    private final long interval;
    private final long atMost;
    private final int maxKeys;
    private final InstantSource clock;
    private final Map<String, Long> fullAgain = new HashMap<>();
    private final ReentrantLock lock = new ReentrantLock();
    private long nextCleaning;

    public Throttle(int tries, Duration interval, int maxKeys, InstantSource clock) {
        this.interval = interval.toMillis();
        this.atMost = tries * this.interval;
        this.maxKeys = maxKeys;
        this.clock = clock;
    }

    /** Uses up one try, if there is one. The check and the change are one step. */
    public boolean take(String key) {
        lock.lock();
        try {
            long now = clock.millis();
            String place = placeFor(key, now);
            // Never more than a whole set of tries away, even if somebody sets the clock back by a year.
            long before = Math.clamp(fullAgain.getOrDefault(place, 0L), now, now + atMost);
            boolean isAllowed = before + interval <= now + atMost;
            fullAgain.put(place, isAllowed ? before + interval : before);
            return isAllowed;
        } finally {
            lock.unlock();
        }
    }

    /** For somebody who turned out to be honest. */
    public void giveBack(String key) {
        lock.lock();
        try {
            fullAgain.computeIfPresent(key, (same, full) -> full - interval);
        } finally {
            lock.unlock();
        }
    }

    public int size() {
        lock.lock();
        try {
            return fullAgain.size();
        } finally {
            lock.unlock();
        }
    }

    /** When there's no room for another key, all new ones share a single place. Nobody gets in for free. */
    private String placeFor(String key, long now) {
        if (fullAgain.containsKey(key) || fullAgain.size() < maxKeys) {
            return key;
        }
        if (now >= nextCleaning) {      // looking through all of them takes time, so not for every visitor
            nextCleaning = now + interval;
            fullAgain.values().removeIf(full -> full <= now);
        }
        return fullAgain.size() < maxKeys ? key : EVERYBODY_ELSE;
    }
}
```

One `long` per key. Each try moves that moment one interval into the future. If it's more than a whole jar away, the answer is no.

**The clock.** Computers correct their clocks, and sometimes by a lot. If somebody sets it back by a year, all the stored moments are a year away, and everybody is locked out until next Christmas. That's what `Math.clamp` is for: never further away than one whole jar.

I had that line in my first version, and the test still failed. When the answer was no, I returned `false` without storing the corrected number. So Ada was refused, and the wrong number stayed. After half an hour it was still a year away. Now the number is stored in both cases. I'd never have found that by looking at it, because the line that fixes the problem **was there**.

**The memory.** Mallory makes up a new name for each try, and each one gets an entry. So there's a limit for the number of keys. And then? If we threw away the oldest, a flood of names would wash Ada's counter away, and the guessing could start again. So all new ones share a single jar: `EVERYBODY_ELSE`. Under a flood, new visitors have a hard time, and nobody gets more tries than before.

```java
void aFloodOfKeysFillsNothingAndHelpsNobody() {
    assertTrue(throttle.take("ada") && throttle.take("ada") && throttle.take("ada"));
    int allowed = 0;
    for (int i = 0; i < 1_000_000; i++) {
        allowed += throttle.take("made-up-" + i) ? 1 : 0;
    }
    assertEquals(99 + 3, allowed);
    assertEquals(101, throttle.size());
    assertFalse(throttle.take("ada"), "the flood washed Ada's counter away");

    now = now.plus(Duration.ofHours(1));
    assertTrue(throttle.take("new"));
    assertTrue(throttle.size() < 5);
}
```

A million made-up names, and 101 entries. Cleaning up runs at most once per interval, since looking at 100,000 entries for each visitor would be the next gift to the attacker.

## Step 2: pay first

```java
public SignIn signIn(String name, String password, Visitor visitor) throws BusyException {
    Optional<UserName> parsed = UserName.parse(name);
    if (parsed.isEmpty() || !Passwords.isAcceptable(password)) {
        return new SignIn.Refused();
    }
    UserName user = parsed.get();
    // A device that signed in as this person before has tries of its own. Strangers can't use them up.
    String device = Tokens.fingerprint(visitor.device());
    boolean isKnown = store.isDeviceOf(device, user);
    Throttle limit = isKnown ? limits.byDevice() : limits.byName();
    String key = isKnown ? device : user.text();

    // Pay first. Whoever checks now and counts later can be asked a thousand times in between.
    if (!limits.byPlace().take(visitor.place())) {
        return new SignIn.TooManyTries();
    }
    if (!limit.take(key)) {
        return new SignIn.TooManyTries();
    }
    Optional<String> stored = store.passwordHash(user);
    boolean isRight = work.run(() -> stored.map(hash -> passwords.matches(password, hash)).orElseGet(() -> passwords.matchesNobody(password)));
    if (!isRight) {
        return new SignIn.Refused();
    }
    limits.byPlace().giveBack(visitor.place());
    limit.giveBack(key);

    String token = tokens.create();
    store.addSession(Tokens.fingerprint(token), user, clock.instant().plus(SESSION));
    if (isKnown) {
        return new SignIn.Welcome(token, visitor.device());
    }
    String newDevice = tokens.create();
    store.addDevice(Tokens.fingerprint(newDevice), user);
    return new SignIn.Welcome(token, newDevice);
}
```

Every try is paid **before** the password is checked, and those who were right get their coin back. So it doesn't matter how many arrive at once: `take` checks and changes in one step, under a lock, and the eleventh finds the jar empty. That's [habit 16](/tracks/java-foundations/jv15-many-at-once) from the first track.

## Step 3: who gets counted?

```java
package flamewarden.core;

import java.time.Duration;
import java.time.InstantSource;

/** How often somebody may try. */
public record Limits(Throttle byPlace, Throttle byName, Throttle byDevice, Throttle signUps) {
    public static Limits normal(InstantSource clock) {
        return new Limits(
                new Throttle(10, Duration.ofMinutes(1), 100_000, clock),
                new Throttle(10, Duration.ofMinutes(10), 100_000, clock),
                new Throttle(10, Duration.ofMinutes(1), 100_000, clock),
                new Throttle(5, Duration.ofMinutes(10), 100_000, clock));
    }
}
```

- **By place**, that is, by network address. This stops the spraying: after ten names, Mallory's address is empty.
- **By name**, wherever the tries come from. This stops a guesser who has thousands of addresses. One try every ten minutes makes about 1,000 in a week. With a password that isn't on a list of the most popular ones, Ada can live with that.
- **By device.** And this is what keeps Ada's door open.

After the first sign-in, Ada's laptop gets a second token that says: somebody signed in as Ada from here before. It opens nothing by itself. But whoever shows it has a jar of their own. Mallory can empty the one for strangers as often as they like, and Ada won't even notice:

```text
$ java Siege.java
One password for everybody: 1 accounts opened, 9990 tries refused
Ada, on a laptop known to us: got in 168 of 168 times
Guesses against Ada in a week, from anywhere: 1017
```

What if Ada buys a new laptop in the middle of the siege? Then they have to wait for a coin and be faster than Mallory. That's the honest price. Large services send a link by mail for this case.

## Step 4: where does it come from?

Behind a proxy, all requests come from the proxy. The real address is in a header called `X-Forwarded-For`. And headers are written by... whoever sends the request:

```java
/** The service as others see it: a handful of addresses, and a number for every answer. */
final class Server implements AutoCloseable {
    private static final int MAX_BODY = 2_000;
    private static final System.Logger LOG = System.getLogger("flamewarden");

    private final HttpServer http;
    private final ExecutorService visitors = Executors.newVirtualThreadPerTaskExecutor();
    private final Accounts accounts;
    private final boolean behindProxy;

    Server(int port, boolean behindProxy, Accounts accounts) throws IOException {
        this.accounts = accounts;
        this.behindProxy = behindProxy;
        http = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), port), 0);
        http.setExecutor(visitors);
        http.createContext("/", this::handle);
        http.start();
    }

    int port() {
        return http.getAddress().getPort();
    }

    private record Answer(int status, String text) {}

    private static final Answer TOO_MANY = new Answer(429, "too many tries, please wait");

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
            case "POST /signup" -> signUp(form(request), visitor(request));
            case "POST /login" -> signIn(form(request), visitor(request));
            case "GET /me" -> accounts.whoIs(token(request)).map(name -> new Answer(200, name.text())).orElse(new Answer(401, "please sign in"));
            case "POST /logout" -> {
                accounts.signOut(token(request));
                yield new Answer(200, "goodbye");
            }
            default -> new Answer(404, "not found");
        };
    }

    private Answer signUp(Form form, Visitor visitor) throws BusyException {
        return switch (accounts.signUp(form.get("name"), form.get("password"), visitor)) {
            case WELCOME -> new Answer(201, "welcome");
            case BAD_NAME -> new Answer(400, "a name has 3 to 30 characters: a to z, 0 to 9, _ and -");
            case BAD_PASSWORD -> new Answer(400, "a password has 10 to 200 characters");
            case NAME_TAKEN -> new Answer(409, "this name is taken");
            case TOO_MANY_TRIES -> TOO_MANY;
        };
    }

    private Answer signIn(Form form, Visitor visitor) throws BusyException {
        return switch (accounts.signIn(form.get("name"), form.get("password"), visitor)) {
            case SignIn.Welcome(String token, String device) -> new Answer(200, "session " + token + "\ndevice " + device);
            case SignIn.Refused() -> new Answer(401, "wrong name or password");
            case SignIn.TooManyTries() -> TOO_MANY;
        };
    }

    /**
     * Behind a proxy, every request comes from the proxy, and it adds the real address at the END of X-Forwarded-For.
     * Everything before that was sent by the visitor, who can write what they like.
     */
    private Visitor visitor(HttpExchange request) {
        InetAddress address = request.getRemoteAddress().getAddress();
        List<String> forwarded = request.getRequestHeaders().get("X-Forwarded-For");
        if (behindProxy) {
            if (forwarded == null) {
                throw new IllegalArgumentException("this didn't come through the proxy");
            }
            String all = forwarded.getLast();
            address = InetAddress.ofLiteral(all.substring(all.lastIndexOf(',') + 1).strip());
        }
        String device = request.getRequestHeaders().getFirst("Device");
        return new Visitor(Visitor.placeOf(address), device == null ? "" : device);
    }

    private static Form form(HttpExchange request) throws IOException {
```

If Mallory sends `X-Forwarded-For: 192.0.2.99`, the proxy adds the true address at the **end**: `192.0.2.99, 203.0.113.7`. Many programs read the first one, and then every request comes from a new place. We read the last one, and only if we were started with `--behind-proxy`. Without a proxy, nobody added anything, and the whole header is made up.

And if we've been told that there's a proxy and the header is missing? Then somebody found a way around the proxy. That's a 400.

```java
/** One household gets a whole /64 of IPv6, that is, billions of billions of addresses. So it counts as one. */
public static String placeOf(InetAddress address) {
    if (!(address instanceof Inet6Address)) {
        return address.getHostAddress();
    }
    byte[] bytes = address.getAddress();
    Arrays.fill(bytes, 8, 16, (byte) 0);
    try {
        return InetAddress.getByAddress(bytes).getHostAddress() + "/64";
    } catch (UnknownHostException e) {
        throw new IllegalStateException("16 bytes are always an address", e);
    }
}
```

With IPv6, an ordinary home connection has 18 billion billion addresses. If you count each one, you count nothing.

## Again

| Attack | the lock from the textbook | ours |
|---|---|---|
| one password on 10,000 names | 100 accounts opened | 1 opened, 9,990 tries refused |
| keep Ada out for a week | got in 0 of 168 times | 168 of 168 |
| 1,000 guesses at once | 1,000 checked | 10 |

One account did open. Whoever uses one of the ten most popular passwords can't be saved by any limit. That's what the check against a list of known passwords is for. See the practice.

```text
$ mvn test
[INFO] Tests run: 14, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

> [!NOTE]
> The counters live in memory. After a restart, all jars are full again. An attacker who could restart our service would have an advantage, but then we'd have other problems. If you run several copies behind one address, each has its own jars, and an attacker gets the sum of them. Then it's time for a store that all of them share, such as Redis.

## Practice

**1.** Refuse passwords that everybody knows. Where does the check go: to signing up or to signing in?

:::solution
To signing up, and to changing a password. The file with the most popular 100,000 passwords is easy to find, for example in the SecLists project on GitHub. Read it once at the start:

```java
Set<String> known = Set.copyOf(Files.readAllLines(Path.of("known-passwords.txt")));
```

Compare in lower case, and answer "this password is on every list" and not "too weak". People then know what to do. At sign-in it would be too late: the account exists, and the answer would tell an attacker which password to try elsewhere.
:::

**2.** The answer 429 should say when it's worth trying again. What does `Throttle` need?

:::hint
`fullAgain` already knows it. When is `before + interval <= now + atMost` true?
:::

:::solution
```java
/** How long until the next try. */
public Duration nextTryIn(String key) {
    lock.lock();
    try {
        long now = clock.millis();
        return Duration.ofMillis(Math.max(0, fullAgain.getOrDefault(key, 0L) + interval - atMost - now));
    } finally {
        lock.unlock();
    }
}
```

But think about what it tells. For the place it's harmless. For a **name**, a waiting time says that somebody is trying to get into this account right now. I'd only send it for the place.
:::

**3.** Mallory has an idea: sign in to an account of their own after every nine guesses, to get coins back. Does it work?

:::answer
No. A right password gives back **the one coin** that this try has cost. The nine others stay spent. In a version that empties the whole counter after a success, it would work, and there are many of those.
:::

## The files

:::solution src/main/java/flamewarden/app/Main.java
```java
package flamewarden.app;

import flamewarden.core.Accounts;
import flamewarden.core.Limits;
import flamewarden.core.Passwords;
import java.io.IOException;
import java.time.InstantSource;
import java.util.List;

public class Main {
    public static void main(String[] args) throws IOException {
        SqliteStore store = new SqliteStore("flamewarden.db");
        InstantSource clock = InstantSource.system();
        Passwords passwords = new Passwords(Passwords.NORMAL_ROUNDS);
        Accounts accounts = new Accounts(store, passwords, WorkPool.forThisComputer(), Limits.normal(clock), clock);
        boolean behindProxy = List.of(args).contains("--behind-proxy");
        Server server = new Server(8080, behindProxy, accounts);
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
import flamewarden.core.SignIn;
import flamewarden.core.Visitor;
import java.io.IOException;
import java.lang.System.Logger.Level;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** The service as others see it: a handful of addresses, and a number for every answer. */
final class Server implements AutoCloseable {
    private static final int MAX_BODY = 2_000;
    private static final System.Logger LOG = System.getLogger("flamewarden");

    private final HttpServer http;
    private final ExecutorService visitors = Executors.newVirtualThreadPerTaskExecutor();
    private final Accounts accounts;
    private final boolean behindProxy;

    Server(int port, boolean behindProxy, Accounts accounts) throws IOException {
        this.accounts = accounts;
        this.behindProxy = behindProxy;
        http = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), port), 0);
        http.setExecutor(visitors);
        http.createContext("/", this::handle);
        http.start();
    }

    int port() {
        return http.getAddress().getPort();
    }

    private record Answer(int status, String text) {}

    private static final Answer TOO_MANY = new Answer(429, "too many tries, please wait");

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
            case "POST /signup" -> signUp(form(request), visitor(request));
            case "POST /login" -> signIn(form(request), visitor(request));
            case "GET /me" -> accounts.whoIs(token(request)).map(name -> new Answer(200, name.text())).orElse(new Answer(401, "please sign in"));
            case "POST /logout" -> {
                accounts.signOut(token(request));
                yield new Answer(200, "goodbye");
            }
            default -> new Answer(404, "not found");
        };
    }

    private Answer signUp(Form form, Visitor visitor) throws BusyException {
        return switch (accounts.signUp(form.get("name"), form.get("password"), visitor)) {
            case WELCOME -> new Answer(201, "welcome");
            case BAD_NAME -> new Answer(400, "a name has 3 to 30 characters: a to z, 0 to 9, _ and -");
            case BAD_PASSWORD -> new Answer(400, "a password has 10 to 200 characters");
            case NAME_TAKEN -> new Answer(409, "this name is taken");
            case TOO_MANY_TRIES -> TOO_MANY;
        };
    }

    private Answer signIn(Form form, Visitor visitor) throws BusyException {
        return switch (accounts.signIn(form.get("name"), form.get("password"), visitor)) {
            case SignIn.Welcome(String token, String device) -> new Answer(200, "session " + token + "\ndevice " + device);
            case SignIn.Refused() -> new Answer(401, "wrong name or password");
            case SignIn.TooManyTries() -> TOO_MANY;
        };
    }

    /**
     * Behind a proxy, every request comes from the proxy, and it adds the real address at the END of X-Forwarded-For.
     * Everything before that was sent by the visitor, who can write what they like.
     */
    private Visitor visitor(HttpExchange request) {
        InetAddress address = request.getRemoteAddress().getAddress();
        List<String> forwarded = request.getRequestHeaders().get("X-Forwarded-For");
        if (behindProxy) {
            if (forwarded == null) {
                throw new IllegalArgumentException("this didn't come through the proxy");
            }
            String all = forwarded.getLast();
            address = InetAddress.ofLiteral(all.substring(all.lastIndexOf(',') + 1).strip());
        }
        String device = request.getRequestHeaders().getFirst("Device");
        return new Visitor(Visitor.placeOf(address), device == null ? "" : device);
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
                st.execute("""
                        CREATE TABLE IF NOT EXISTS device (
                            fingerprint TEXT PRIMARY KEY,
                            name        TEXT NOT NULL REFERENCES account (name)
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

    @Override
    public void addDevice(String fingerprint, UserName name) {
        change("INSERT INTO device (fingerprint, name) VALUES (?, ?)", fingerprint, name.text());
    }

    @Override
    public boolean isDeviceOf(String fingerprint, UserName name) {
        return ask("SELECT name FROM device WHERE fingerprint = ? AND name = ?", fingerprint, name.text()).isPresent();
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

:::solution src/main/java/flamewarden/core/Accounts.java
```java
package flamewarden.core;

import java.time.Duration;
import java.time.InstantSource;
import java.util.Optional;

/** Who may come in. */
public final class Accounts {
    static final Duration SESSION = Duration.ofHours(12);

    public enum SignUp { WELCOME, BAD_NAME, BAD_PASSWORD, NAME_TAKEN, TOO_MANY_TRIES }

    private final Store store;
    private final Passwords passwords;
    private final HardWork work;
    private final Limits limits;
    private final InstantSource clock;
    private final Tokens tokens = new Tokens();

    public Accounts(Store store, Passwords passwords, HardWork work, Limits limits, InstantSource clock) {
        this.store = store;
        this.passwords = passwords;
        this.work = work;
        this.limits = limits;
        this.clock = clock;
    }

    public SignUp signUp(String name, String password, Visitor visitor) throws BusyException {
        Optional<UserName> user = UserName.parse(name);
        if (user.isEmpty()) {
            return SignUp.BAD_NAME;
        }
        if (!Passwords.isAcceptable(password)) {
            return SignUp.BAD_PASSWORD;
        }
        if (!limits.signUps().take(visitor.place())) {
            return SignUp.TOO_MANY_TRIES;
        }
        String hash = work.run(() -> passwords.hash(password));
        return store.addUser(user.get(), hash) ? SignUp.WELCOME : SignUp.NAME_TAKEN;
    }

    public SignIn signIn(String name, String password, Visitor visitor) throws BusyException {
        Optional<UserName> parsed = UserName.parse(name);
        if (parsed.isEmpty() || !Passwords.isAcceptable(password)) {
            return new SignIn.Refused();
        }
        UserName user = parsed.get();
        // A device that signed in as this person before has tries of its own. Strangers can't use them up.
        String device = Tokens.fingerprint(visitor.device());
        boolean isKnown = store.isDeviceOf(device, user);
        Throttle limit = isKnown ? limits.byDevice() : limits.byName();
        String key = isKnown ? device : user.text();

        // Pay first. Whoever checks now and counts later can be asked a thousand times in between.
        if (!limits.byPlace().take(visitor.place())) {
            return new SignIn.TooManyTries();
        }
        if (!limit.take(key)) {
            return new SignIn.TooManyTries();
        }
        Optional<String> stored = store.passwordHash(user);
        boolean isRight = work.run(() -> stored.map(hash -> passwords.matches(password, hash)).orElseGet(() -> passwords.matchesNobody(password)));
        if (!isRight) {
            return new SignIn.Refused();
        }
        limits.byPlace().giveBack(visitor.place());
        limit.giveBack(key);

        String token = tokens.create();
        store.addSession(Tokens.fingerprint(token), user, clock.instant().plus(SESSION));
        if (isKnown) {
            return new SignIn.Welcome(token, visitor.device());
        }
        String newDevice = tokens.create();
        store.addDevice(Tokens.fingerprint(newDevice), user);
        return new SignIn.Welcome(token, newDevice);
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

:::solution src/main/java/flamewarden/core/Limits.java
```java
package flamewarden.core;

import java.time.Duration;
import java.time.InstantSource;

/** How often somebody may try. */
public record Limits(Throttle byPlace, Throttle byName, Throttle byDevice, Throttle signUps) {
    public static Limits normal(InstantSource clock) {
        return new Limits(
                new Throttle(10, Duration.ofMinutes(1), 100_000, clock),
                new Throttle(10, Duration.ofMinutes(10), 100_000, clock),
                new Throttle(10, Duration.ofMinutes(1), 100_000, clock),
                new Throttle(5, Duration.ofMinutes(10), 100_000, clock));
    }
}
```
:::

:::solution src/main/java/flamewarden/core/SignIn.java
```java
package flamewarden.core;

/** How a try to sign in can end. */
public sealed interface SignIn {
    record Welcome(String token, String device) implements SignIn {}

    record Refused() implements SignIn {}

    record TooManyTries() implements SignIn {}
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

    void addDevice(String fingerprint, UserName name);

    boolean isDeviceOf(String fingerprint, UserName name);
}
```
:::

:::solution src/main/java/flamewarden/core/Throttle.java
```java
package flamewarden.core;

import java.time.Duration;
import java.time.InstantSource;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.locks.ReentrantLock;

/**
 * Gives every key a number of tries at once, and then one more after each interval.
 * For each key it remembers a single number: the moment when all its tries are back.
 */
public final class Throttle {
    private static final String EVERYBODY_ELSE = "";

    private final long interval;
    private final long atMost;
    private final int maxKeys;
    private final InstantSource clock;
    private final Map<String, Long> fullAgain = new HashMap<>();
    private final ReentrantLock lock = new ReentrantLock();
    private long nextCleaning;

    public Throttle(int tries, Duration interval, int maxKeys, InstantSource clock) {
        this.interval = interval.toMillis();
        this.atMost = tries * this.interval;
        this.maxKeys = maxKeys;
        this.clock = clock;
    }

    /** Uses up one try, if there is one. The check and the change are one step. */
    public boolean take(String key) {
        lock.lock();
        try {
            long now = clock.millis();
            String place = placeFor(key, now);
            // Never more than a whole set of tries away, even if somebody sets the clock back by a year.
            long before = Math.clamp(fullAgain.getOrDefault(place, 0L), now, now + atMost);
            boolean isAllowed = before + interval <= now + atMost;
            fullAgain.put(place, isAllowed ? before + interval : before);
            return isAllowed;
        } finally {
            lock.unlock();
        }
    }

    /** For somebody who turned out to be honest. */
    public void giveBack(String key) {
        lock.lock();
        try {
            fullAgain.computeIfPresent(key, (same, full) -> full - interval);
        } finally {
            lock.unlock();
        }
    }

    public int size() {
        lock.lock();
        try {
            return fullAgain.size();
        } finally {
            lock.unlock();
        }
    }

    /** When there's no room for another key, all new ones share a single place. Nobody gets in for free. */
    private String placeFor(String key, long now) {
        if (fullAgain.containsKey(key) || fullAgain.size() < maxKeys) {
            return key;
        }
        if (now >= nextCleaning) {      // looking through all of them takes time, so not for every visitor
            nextCleaning = now + interval;
            fullAgain.values().removeIf(full -> full <= now);
        }
        return fullAgain.size() < maxKeys ? key : EVERYBODY_ELSE;
    }
}
```
:::

:::solution src/main/java/flamewarden/core/Visitor.java
```java
package flamewarden.core;

import java.net.Inet6Address;
import java.net.InetAddress;
import java.net.UnknownHostException;
import java.util.Arrays;

/** Who is asking: where from, and the token of a device that signed in before, or an empty text. */
public record Visitor(String place, String device) {
    /** One household gets a whole /64 of IPv6, that is, billions of billions of addresses. So it counts as one. */
    public static String placeOf(InetAddress address) {
        if (!(address instanceof Inet6Address)) {
            return address.getHostAddress();
        }
        byte[] bytes = address.getAddress();
        Arrays.fill(bytes, 8, 16, (byte) 0);
        try {
            return InetAddress.getByAddress(bytes).getHostAddress() + "/64";
        } catch (UnknownHostException e) {
            throw new IllegalStateException("16 bytes are always an address", e);
        }
    }
}
```
:::

:::solution src/test/java/flamewarden/ThrottleTest.java
```java
package flamewarden;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import flamewarden.core.Throttle;
import flamewarden.core.Visitor;
import java.net.InetAddress;
import java.time.Duration;
import java.time.Instant;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;

class ThrottleTest {
    Instant now = Instant.parse("2026-12-25T12:00:00Z");
    final Throttle throttle = new Throttle(3, Duration.ofMinutes(10), 100, () -> now);

    @Test
    void threeAtOnceAndThenOneEveryTenMinutes() {
        assertTrue(throttle.take("ada") && throttle.take("ada") && throttle.take("ada"));
        assertFalse(throttle.take("ada"));
        assertTrue(throttle.take("bob"));

        now = now.plus(Duration.ofMinutes(10)).minusMillis(1);
        assertFalse(throttle.take("ada"));
        now = now.plusMillis(1);
        assertTrue(throttle.take("ada"));
        assertFalse(throttle.take("ada"));
    }

    @Test
    void aWeekOfGuessing() {
        int checked = 0;
        for (int second = 0; second < 7 * 24 * 3600; second++) {
            checked += throttle.take("ada") ? 1 : 0;
            now = now.plusSeconds(1);
        }
        assertEquals(3 + 7 * 24 * 6 - 1, checked);
    }

    @Test
    void honestPeopleGetTheirTryBack() {
        for (int i = 0; i < 1_000; i++) {
            assertTrue(throttle.take("ada"));
            throttle.giveBack("ada");
        }
    }

    @Test
    void aFloodOfKeysFillsNothingAndHelpsNobody() {
        assertTrue(throttle.take("ada") && throttle.take("ada") && throttle.take("ada"));
        int allowed = 0;
        for (int i = 0; i < 1_000_000; i++) {
            allowed += throttle.take("made-up-" + i) ? 1 : 0;
        }
        assertEquals(99 + 3, allowed);
        assertEquals(101, throttle.size());
        assertFalse(throttle.take("ada"), "the flood washed Ada's counter away");

        now = now.plus(Duration.ofHours(1));
        assertTrue(throttle.take("new"));
        assertTrue(throttle.size() < 5);
    }

    @Test
    void aClockThatIsSetBackLocksNobodyOutForever() {
        throttle.take("ada");
        now = now.minus(Duration.ofDays(365));
        assertFalse(throttle.take("ada"));
        fullAgainAfter(Duration.ofMinutes(30));
    }

    private void fullAgainAfter(Duration time) {
        now = now.plus(time);
        assertTrue(throttle.take("ada") && throttle.take("ada") && throttle.take("ada"));
    }

    @Test
    void manyAtOnceGetNoMoreThanOne() {
        AtomicInteger allowed = new AtomicInteger();
        try (ExecutorService threads = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 10_000; i++) {
                threads.submit(() -> throttle.take("ada") ? allowed.incrementAndGet() : 0);
            }
        }
        assertEquals(3, allowed.get());
    }

    @Test
    void aHouseholdIsOnePlace() {
        assertEquals(place("2001:db8:1:2::1"), place("2001:db8:1:2:ffff::9"));
        assertFalse(place("2001:db8:1:2::1").equals(place("2001:db8:1:3::1")));
        assertFalse(place("192.0.2.1").equals(place("192.0.2.2")));
    }

    static String place(String address) {
        return Visitor.placeOf(InetAddress.ofLiteral(address));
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
import flamewarden.core.Limits;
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
    String place = "203.0.113.7";
    final HttpClient client = HttpClient.newHttpClient();

    @BeforeEach
    void start() throws IOException {
        pool = new WorkPool(2, 4);
        store = new SqliteStore(folder.resolve("test.db").toString());
        server = new Server(0, true, new Accounts(store, new Passwords(1_000), pool, Limits.normal(() -> now), () -> now));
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
        return HttpRequest.newBuilder(URI.create("http://localhost:" + server.port() + path))
                .timeout(Duration.ofSeconds(10))
                .header("X-Forwarded-For", "198.51.100.1, " + place);
    }

    int post(String path, String body) {
        return send(to(path).POST(BodyPublishers.ofString(body))).statusCode();
    }

    String signIn(String body) {
        return field("session", send(to("/login").POST(BodyPublishers.ofString(body))));
    }

    static String field(String name, HttpResponse<String> answer) {
        return answer.body().lines().filter(line -> line.startsWith(name + " ")).findFirst().orElseThrow().substring(name.length() + 1);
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
        place = "203.0.113.8";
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
    void guessingManyAtOnceDoesNotHelp() {
        post("/signup", ADA);
        List<CompletableFuture<Integer>> all = new ArrayList<>();
        for (int i = 0; i < 300; i++) {
            all.add(client.sendAsync(to("/login").POST(BodyPublishers.ofString("name=ada&password=wrong+horse")).build(), BodyHandlers.ofString()).thenApply(HttpResponse::statusCode));
        }
        List<Integer> answers = all.stream().map(CompletableFuture::join).toList();
        assertEquals(List.of(), answers.stream().filter(status -> status != 401 && status != 429 && status != 503).toList());
        long looked = answers.stream().filter(status -> status == 401).count();
        assertTrue(looked >= 1 && looked <= 10, looked + " guesses were checked");
    }

    @Test
    void strangersCannotLockAdaOut() {
        post("/signup", ADA);
        String device = field("device", send(to("/login").POST(BodyPublishers.ofString(ADA))));
        for (int i = 1; i <= 20; i++) {
            place = "192.0.2." + i;
            post("/login", "name=ada&password=wrong+horse");
        }
        assertEquals(429, post("/login", ADA));
        assertEquals(200, send(to("/login").header("Device", device).POST(BodyPublishers.ofString(ADA))).statusCode());

        post("/signup", "name=eve&password=correct+horse");
        assertEquals(200, send(to("/login").header("Device", device).POST(BodyPublishers.ofString("name=eve&password=correct+horse"))).statusCode());
        now = now.plus(Duration.ofMinutes(10));
        assertEquals(200, post("/login", ADA));
    }
}
```
:::

## Self-check

**Q1.** What's password spraying, and why doesn't a lock per account help against it?

:::answer
Trying one popular password on many names. Each account sees only one wrong try, so no lock ever closes.
:::

**Q2.** Why is it dangerous to lock an account after a few wrong passwords?

:::answer
Anybody can enter wrong passwords. So anybody can lock out anybody else, for as long as they like.
:::

**Q3.** Why does each try pay before the password is checked?

:::answer
Checking takes time. If you count afterwards, a thousand tries at the same moment all see an empty counter, and all are checked.
:::

## Checkpoint

Guessing doesn't pay any more. So Mallory changes the plan and steals a token from somebody who's already inside. Next: [sessions that end](/tracks/java-full-scale/f2-3-sessions).

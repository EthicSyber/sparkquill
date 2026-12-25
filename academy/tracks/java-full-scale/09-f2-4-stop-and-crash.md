---
title: "F2.4: Stop, crash and flood"
group: "Level 2: Running (flamewarden)"
summary: Stop a service without dropping anybody, kill it in the middle of its work and count what's lost, and survive visitors who are slow on purpose.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

A service that you can stop at any moment, politely or not:

```text
$ java StopNow.java flamewarden-1.0.0.jar
flamewarden has stopped
{answer 201=16}

$ java Crash.java flamewarden-1.0.0.jar 25
killed 25 times; welcomed 373, without an answer 200
welcomed, but not able to sign in: 0
```

## What you'll learn

- What happens between "please stop" and the end
- Testing a promise with `kill -9`
- Why a hundred slow visitors are worse than a thousand fast ones
- How a short attack can break a Java program for good

## Break it, part 1: "please stop"

Services are stopped all the time: for each update, and whenever somebody moves things around. systemd and Docker send a signal called SIGTERM, wait a while, and then use force. This program starts our server from the last lesson, sends 16 people to sign up, and stops it half a second later:

```java
import java.io.File;
import java.io.IOException;
import java.net.URI;
import java.net.http.*;
import java.util.*;
import java.util.concurrent.*;

// Starts the server, sends 16 people to sign up, and stops it politely (SIGTERM) while they wait.
void main(String[] args) throws Exception {
    File folder = java.nio.file.Files.createTempDirectory("stop").toFile();
    Process server = new ProcessBuilder("java", "-jar", args[0], "--behind-proxy").directory(folder).inheritIO().start();
    Thread.sleep(2000);
    Map<String, Integer> answers = new ConcurrentSkipListMap<>();
    try (HttpClient client = HttpClient.newHttpClient(); var people = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 16; i++) {
            HttpRequest request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:8080/signup")).header("X-Forwarded-For", "192.0.2." + i)
                    .POST(HttpRequest.BodyPublishers.ofString("name=person" + i + "&password=correct-horse-" + i)).build();
            people.submit(() -> {
                String answer;
                try {
                    answer = "answer " + client.send(request, HttpResponse.BodyHandlers.ofString()).statusCode();
                } catch (IOException e) {
                    answer = "no answer: " + e.getMessage();
                }
                return answers.merge(answer, 1, Integer::sum);
            });
        }
        Thread.sleep(500);
        server.destroy();                    // SIGTERM, like systemd or Docker
    }
    server.waitFor();
    IO.println(answers);
}
```

```text
$ java StopNow.java flamewarden-1.0.0.jar
{no answer: HTTP/1.1 header parser received no bytes=16}
```

All 16 were cut off. That's bad, and the worse part is invisible: some of them **do** have an account now. They try again and read "this name is taken".

## Step 1: from the outside to the inside

```java
Runtime.getRuntime().addShutdownHook(new Thread(() -> {
    // From the outside to the inside: whoever still works needs everything that comes after.
    server.close();
    pool.close();
    store.close();
    System.out.println("flamewarden has stopped");
}));
```

Java runs this when SIGTERM arrives. The order is the whole trick. First the server takes no new visitors and lets everybody inside finish. They still need the thread pool, so that's closed second. The pool's last work still needs the database, so that comes last. If you close the database first, the last visitors get errors that nobody can explain.

```java
/** No new visitors, but everybody who's already here gets an answer. */
@Override
public void close() {
    http.stop(LAST_ANSWERS_SECONDS);
    visitors.close();
}
```

`stop(10)` waits **at most** ten seconds, and less if everybody is done. systemd waits 90 seconds by default and Docker only ten, before they use force. Your limit has to be shorter than theirs. For Docker, that means `--stop-timeout 30`.

## Break it, part 2: kill -9

Now without a "please". A crash, an empty battery or `kill -9` gives no program a chance to clean up. Many first programs store their data like this:

```java
import java.io.IOException;
import java.nio.file.*;
import java.util.Random;

// Started with "write", it saves all accounts again and again, the way many first programs do it.
// Started without, it starts itself 100 times, kills it at a random moment, and looks at the file.
static final Path FILE = Path.of("accounts.txt");
static final int ACCOUNTS = 20_000;

void write() throws IOException {
    StringBuilder all = new StringBuilder();
    for (int i = 0; i < ACCOUNTS; i++) {
        all.append("person").append(i).append(" a-hash-of-a-password-with-some-length-").append(i).append('\n');
    }
    while (true) {
        Files.writeString(FILE, all);
    }
}

void main(String[] args) throws Exception {
    if (args.length > 0) {
        write();
    }
    Random random = new Random(1);
    int broken = 0;
    int empty = 0;
    for (int round = 0; round < 100; round++) {
        Files.deleteIfExists(FILE);
        Process program = new ProcessBuilder("java", "NaiveSave.java", "write").start();
        while (!Files.exists(FILE) || Files.size(FILE) == 0) {
            Thread.sleep(5);
        }
        Thread.sleep(50 + random.nextInt(100));
        program.destroyForcibly().waitFor();         // kill -9
        long left = Files.readAllLines(FILE).size();
        if (left == 0) {
            empty++;
        } else if (left < ACCOUNTS) {
            broken++;
        }
    }
    IO.println("killed 100 times: " + empty + " times every account was gone, " + broken + " times some of them");
}
```

```text
$ java NaiveSave.java
killed 100 times: 45 times every account was gone, 22 times some of them
```

`Files.writeString` first empties the file, and then writes. In between, there's nothing. This program does nothing but save, so it's hit more often than a real one would be. But a real one runs for years.

## Step 2: test the promise

In F2.1, we said that "welcome" is a promise. A promise that's never tested is a wish. So this program kills our server, again and again, in the middle of sign-ups, and remembers who was welcomed:

```java
import java.io.File;
import java.io.IOException;
import java.net.URI;
import java.net.http.*;
import java.nio.file.Files;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

// Kills the server in the middle of sign-ups, again and again. Whoever was told "welcome" must be able to sign in.
static final AtomicInteger PLACE = new AtomicInteger();

int post(HttpClient client, String path, String name) {
    int place = PLACE.incrementAndGet();              // from another address each time, or our own limits stop us
    HttpRequest request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:8080" + path))
            .header("X-Forwarded-For", "10." + (place >> 16) + "." + (place >> 8 & 255) + "." + (place & 255))
            .timeout(java.time.Duration.ofSeconds(20))
            .POST(HttpRequest.BodyPublishers.ofString("name=" + name + "&password=correct-horse")).build();
    try {
        return client.send(request, HttpResponse.BodyHandlers.ofString()).statusCode();
    } catch (IOException e) {
        return 0;
    } catch (InterruptedException e) {
        throw new IllegalStateException(e);
    }
}

void main(String[] args) throws Exception {
    File folder = Files.createTempDirectory("crash").toFile();
    int rounds = Integer.parseInt(args[1]);
    Random random = new Random(7);
    Set<String> welcomed = ConcurrentHashMap.newKeySet();
    AtomicInteger unsure = new AtomicInteger();
    for (int round = 0; round <= rounds; round++) {
        Process server = new ProcessBuilder("java", "-jar", args[0], "--behind-proxy").directory(folder).start();
        server.inputReader().readLine();
        try (HttpClient client = HttpClient.newHttpClient(); var people = Executors.newVirtualThreadPerTaskExecutor()) {
            if (round < rounds) {
                for (int p = 0; p < 8; p++) {
                    String who = "r" + round + "-p" + p + "-";
                    people.submit(() -> {
                        for (int i = 0; ; i++) {
                            switch (post(client, "/signup", who + i)) {
                                case 201 -> welcomed.add(who + i);
                                case 0 -> { return unsure.incrementAndGet(); }
                                default -> throw new IllegalStateException("not expected");
                            }
                        }
                    });
                }
                Thread.sleep(500 + random.nextInt(1500));
                server.destroyForcibly();             // kill -9
            } else {
                IO.println("killed " + rounds + " times; welcomed " + welcomed.size() + ", without an answer " + unsure);
                List<Future<Boolean>> all = new ArrayList<>();
                Semaphore few = new Semaphore(8);
                for (String name : welcomed) {
                    all.add(people.submit(() -> {
                        few.acquire();
                        try {
                            return post(client, "/login", name) == 200;
                        } finally {
                            few.release();
                        }
                    }));
                }
                int lost = 0;
                for (Future<Boolean> one : all) {
                    lost += one.get() ? 0 : 1;
                }
                IO.println("welcomed, but not able to sign in: " + lost);
                server.destroy();
            }
        }
        server.waitFor();
    }
}
```

```text
killed 25 times; welcomed 373, without an answer 200
welcomed, but not able to sign in: 0
```

Nobody was lost. SQLite writes into its log first, waits for the disk, and only then do we answer.

What about the 200 without an answer? Some have an account and some don't, and **both are allowed**. They never got a "welcome". A client that gets no answer knows nothing, and the network can do that to you at any time, even without a crash. That's why it's good if a request can be sent twice without harm.

> [!NOTE]
> `kill -9` ends the program, but not the operating system. What was handed over to Linux still gets to the disk. A power cut is harder, and this test says nothing about it. `synchronous = FULL` is there for that, and SQLite's authors test it with simulated power cuts. In level 4 we'll build such a simulator ourselves.

## Break it, part 3: the slow ones

This program opens connections and starts a request on each one. Then it does nothing any more:

```java
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

// Opens many connections to OUR OWN server, starts a request on each, and never finishes it.
void main(String[] args) throws Exception {
    int count = Integer.parseInt(args[0]);
    List<Socket> slow = new ArrayList<>();
    for (int i = 0; i < count; i++) {
        Socket socket = new Socket();
        try {
            socket.connect(new InetSocketAddress("127.0.0.1", 8080), 500);
            socket.getOutputStream().write("POST /login HTTP/1.1\r\nHost: localhost\r\nX".getBytes());
            slow.add(socket);
        } catch (IOException e) {
            socket.close();
        }
    }
    IO.println(slow.size() + " slow clients are connected");
    long start = System.nanoTime();
    for (int i = 0; i < 9; i++) {
        String health;
        try (HttpClient client = HttpClient.newHttpClient()) {
            HttpRequest request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:8080/health")).timeout(Duration.ofSeconds(2)).build();
            health = client.send(request, HttpResponse.BodyHandlers.ofString()).body().strip();
        } catch (IOException e) {
            health = "no answer (" + e.getClass().getSimpleName() + ")";
        }
        IO.println("after " + (System.nanoTime() - start) / 1_000_000_000 + " s: " + health);
        Thread.sleep(3000);
    }
}
```

It needs almost no bandwidth and no computing power. A phone could do it. Here's the server from the last lesson. It may open 300 files at the same time (`ulimit -n 300`), so that we don't need thousands of connections. Every connection is a file for Linux.

```text
$ java SlowClients.java 400
330 slow clients are connected
after 2 s: no answer (HttpConnectTimeoutException)
after 7 s: no answer (HttpConnectTimeoutException)
after 12 s: no answer (HttpConnectTimeoutException)
after 17 s: no answer (HttpConnectTimeoutException)
after 22 s: no answer (HttpConnectTimeoutException)
```

The server isn't busy. It has nothing to do at all. It's waiting for 300 people to finish their sentence, and by default Java's HTTP server waits **for ever**. The log is empty, too.

## Step 3: time limits, and a surprise

The settings for this exist. They aren't in the normal documentation of the class, but in that of the module `jdk.httpserver`:

```java
System.setProperty("sun.net.httpserver.maxReqTime", "5");
System.setProperty("sun.net.httpserver.maxRspTime", "20");
System.setProperty("jdk.httpserver.maxConnections", "1000");
```

Whoever hasn't finished their request after five seconds loses the connection. I tried it, and it worked. I tried it again with other numbers, and got this:

```text
$ java SlowClients.java 280
278 slow clients are connected
after 0 s: no answer (IOException)
after 3 s: no answer (IOException)
...
after 21 s: no answer (IOException)
after 24 s: no answer (IOException)
```

After five seconds, all slow ones were gone. The server was free, and it didn't answer. Not then, not later, never again. The log said why:

```text
NoClassDefFoundError: Could not initialize class java.time.zone.ZoneRulesProvider
Caused by: java.io.FileNotFoundException: …/lib/tzdb.dat (Too many open files)
```

What do time zones have to do with it? Every HTTP answer has a date in its header. For the first one, Java loads its list of time zones from a file. At that very moment, all 300 files were in use. The loading failed. And **when the start of a class fails, Java never tries again**. From then on, the class counts as broken for as long as the program runs, and with it every single answer.

Think about what that means. The attack lasted for five seconds. The damage stays until somebody restarts the server. And it only happens if the attack comes right after the start, before the first normal visitor. No code review finds that. I found it because I ran the same test twice.

## Step 4: never use the last file

There are two answers, and we need both. First: connections may never take **all** the files:

```java
/** A visitor who's slower than this loses the connection. Java's server reads these once, before it starts. */
static {
    System.setProperty("sun.net.httpserver.maxReqTime", "5");
    System.setProperty("sun.net.httpserver.maxRspTime", "20");
    System.setProperty("jdk.httpserver.maxConnections", Long.toString(maxConnections()));
}

/** Every connection is an open file. Half of what we may open stays free for the database and for Java itself. */
private static long maxConnections() {
    boolean isUnix = ManagementFactory.getOperatingSystemMXBean() instanceof UnixOperatingSystemMXBean;
    long files = isUnix ? ManagementFactory.getPlatformMXBean(UnixOperatingSystemMXBean.class).getMaxFileDescriptorCount() : 2_000;
    return Math.clamp(files / 2, 10, 1_000);
}

/** Longer than any answer takes. */
```

And second: whatever Java wants to load should be loaded before the first stranger comes. So the server asks itself for its health once, and only then says that it's ready:

```java
/** Java loads what it needs when it needs it first. That should be now, and not in the middle of an attack. */
private void askOurselves() throws IOException {
    URI health = URI.create("http://" + InetAddress.getLoopbackAddress().getHostAddress() + ":" + port() + "/health");
    try (InputStream answer = health.toURL().openStream()) {
        answer.readAllBytes();
    }
}
```

```text
$ java SlowClients.java 1000
997 slow clients are connected
after 0 s: no answer (IOException)
after 3 s: no answer (IOException)
after 6 s: ok
after 9 s: ok
...
```

Under attack, there are still a few seconds without an answer. If Mallory keeps on opening new connections, those seconds don't end. Be honest about that: our server alone can't win this. A limit per address belongs into the proxy in front of it, which was made for it and can hold tens of thousands of connections. What **we** promise is that everything is fine again as soon as the attack is over. That's now true.

## Step 5: keep it that way

```java
void slowClientsLoseTheConnection() throws Exception {
    String head = "POST /login HTTP/1.1\r\nHost: localhost\r\nContent-Length: 50\r\n";
    try (Socket noHead = new Socket("127.0.0.1", server.port()); Socket noBody = new Socket("127.0.0.1", server.port())) {
        noHead.getOutputStream().write(head.getBytes(StandardCharsets.US_ASCII));
        noBody.getOutputStream().write((head + "\r\nname=a").getBytes(StandardCharsets.US_ASCII));
        for (Socket slow : List.of(noHead, noBody)) {
            slow.setSoTimeout(20_000);
            assertEquals(-1, slow.getInputStream().read(), "the server hangs up");
        }
    }
}
```

```java
void whoIsAlreadyHereGetsAnAnswerWhenWeStop() throws Exception {
    CountDownLatch go = new CountDownLatch(1);
    try (var people = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 2; i++) {
            people.submit(() -> pool.run(() -> await(go)));     // both threads for passwords are busy
        }
        Future<Integer> ada = people.submit(() -> post("/signup", ADA));
        while (pool.waiting() == 0) {
            Thread.sleep(1);
        }
        Future<?> stop = people.submit(server::close);
        Thread.sleep(50);
        go.countDown();
        assertEquals(201, ada.get());
        stop.get();
    }
}
```

Look at how the second one makes sure that Ada is really waiting at the moment of the stop. It fills both threads of the pool with work that ends when **we** say so, and then waits until somebody stands in line. My first version had `Thread.sleep(20)` instead. That's a bet that 20 ms are enough on every computer, on every day. A test with a guessed time is a test that people learn to ignore.

```text
$ mvn test
[INFO] Tests run: 23, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** Change `synchronous` to `OFF`, build, and run `Crash` again. What do you expect?

:::answer
Probably still 0 lost. The setting only decides whether SQLite waits for the **disk**. After `kill -9`, Linux is alive and writes everything. So this test can't tell the two apart. Know what your test can't see, and write it down. Otherwise somebody will "prove" with it that `OFF` is just as good, and faster.
:::

**2.** Swap the order in the shutdown hook, so that the store is closed first. Run `StopNow`.

:::answer
The answers turn from 201 into 500: the passwords are hashed, and then there's no database any more. The log says "the database failed".
:::

**3.** The program that saves its accounts in a text file wants to survive `kill -9`. How, without a database?

:::solution
As in [F1.4](/tracks/java-full-scale/f1-4-lock): write everything into a new file beside the old one, and then move it over the old one in one step.

```java
Path fresh = Files.createTempFile(FILE.toAbsolutePath().getParent(), "accounts", ".new");
Files.writeString(fresh, all);
Files.move(fresh, FILE, StandardCopyOption.ATOMIC_MOVE);
```

Whoever looks finds the whole old file or the whole new one. For a power cut, the new file also has to reach the disk before the move, with `FileChannel.force(true)`. That's the point where most people take a database.
:::

## The files

:::solution src/main/java/flamewarden/app/Main.java
```java
package flamewarden.app;

import flamewarden.core.Accounts;
import flamewarden.core.Limits;
import flamewarden.core.Passes;
import flamewarden.core.Passwords;
import java.io.IOException;
import java.time.InstantSource;
import java.util.List;

public class Main {
    public static void main(String[] args) throws IOException {
        SqliteStore store = new SqliteStore("flamewarden.db");
        InstantSource clock = InstantSource.system();
        Passwords passwords = new Passwords(Passwords.NORMAL_ROUNDS);
        WorkPool pool = WorkPool.forThisComputer();
        Accounts accounts = new Accounts(store, passwords, pool, Limits.normal(clock), clock);
        boolean behindProxy = List.of(args).contains("--behind-proxy");
        Server server = new Server(8080, behindProxy, accounts, new Passes(store, clock));
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            // From the outside to the inside: whoever still works needs everything that comes after.
            server.close();
            pool.close();
            store.close();
            System.out.println("flamewarden has stopped");
        }));
        System.out.println("flamewarden listens on http://localhost:" + server.port());
    }
}
```
:::

:::solution src/main/java/flamewarden/app/Server.java
```java
package flamewarden.app;

import com.sun.management.UnixOperatingSystemMXBean;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import flamewarden.core.Accounts;
import flamewarden.core.BusyException;
import flamewarden.core.Passes;
import flamewarden.core.Renewal;
import flamewarden.core.SignIn;
import flamewarden.core.UserName;
import flamewarden.core.Visitor;
import java.io.IOException;
import java.io.InputStream;
import java.lang.System.Logger.Level;
import java.lang.management.ManagementFactory;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.stream.Collectors;

/** The service as others see it: a handful of addresses, and a number for every answer. */
final class Server implements AutoCloseable {
    private static final int MAX_BODY = 2_000;
    private static final System.Logger LOG = System.getLogger("flamewarden");

    /** A visitor who's slower than this loses the connection. Java's server reads these once, before it starts. */
    static {
        System.setProperty("sun.net.httpserver.maxReqTime", "5");
        System.setProperty("sun.net.httpserver.maxRspTime", "20");
        System.setProperty("jdk.httpserver.maxConnections", Long.toString(maxConnections()));
    }

    /** Every connection is an open file. Half of what we may open stays free for the database and for Java itself. */
    private static long maxConnections() {
        boolean isUnix = ManagementFactory.getOperatingSystemMXBean() instanceof UnixOperatingSystemMXBean;
        long files = isUnix ? ManagementFactory.getPlatformMXBean(UnixOperatingSystemMXBean.class).getMaxFileDescriptorCount() : 2_000;
        return Math.clamp(files / 2, 10, 1_000);
    }

    /** Longer than any answer takes. */
    private static final int LAST_ANSWERS_SECONDS = 10;

    private final HttpServer http;
    private final ExecutorService visitors = Executors.newVirtualThreadPerTaskExecutor();
    private final Accounts accounts;
    private final boolean behindProxy;
    private final Passes passes;

    Server(int port, boolean behindProxy, Accounts accounts, Passes passes) throws IOException {
        this.accounts = accounts;
        this.behindProxy = behindProxy;
        this.passes = passes;
        http = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), port), 0);
        http.setExecutor(visitors);
        http.createContext("/", this::handle);
        http.start();
        askOurselves();
    }

    /** Java loads what it needs when it needs it first. That should be now, and not in the middle of an attack. */
    private void askOurselves() throws IOException {
        URI health = URI.create("http://" + InetAddress.getLoopbackAddress().getHostAddress() + ":" + port() + "/health");
        try (InputStream answer = health.toURL().openStream()) {
            answer.readAllBytes();
        }
    }

    int port() {
        return http.getAddress().getPort();
    }

    private record Answer(int status, String text) {}

    private static final Answer SIGN_IN = new Answer(401, "please sign in");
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
            case "GET /me" -> accounts.whoIs(token(request)).map(name -> new Answer(200, name.text())).orElse(SIGN_IN);
            case "POST /renew" -> renew(token(request));
            case "POST /pass" -> pass(token(request), form(request).get("for"));
            case "GET /keys" -> new Answer(200, passes.publicKeys().stream().map(key -> key.id() + " " + key.key()).collect(Collectors.joining("\n")));
            case "POST /logout-everywhere" -> {
                accounts.signOutEverywhere(token(request));
                yield new Answer(200, "goodbye, everywhere");
            }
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

    private Answer renew(String token) {
        return switch (accounts.renew(token)) {
            case Renewal.Renewed(String fresh) -> new Answer(200, "session " + fresh);
            case Renewal.Refused() -> SIGN_IN;
            case Renewal.Stolen(UserName name) -> {
                LOG.log(Level.WARNING, "a session token of " + name + " was used twice, so the session has ended");
                yield SIGN_IN;
            }
        };
    }

    private Answer pass(String token, String service) {
        return accounts.whoIs(token).map(name -> new Answer(200, "pass " + passes.create(name, service))).orElse(SIGN_IN);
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

    /** No new visitors, but everybody who's already here gets an answer. */
    @Override
    public void close() {
        http.stop(LAST_ANSWERS_SECONDS);
        visitors.close();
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

    /** How many people stand in line. */
    int waiting() {
        return threads.getQueue().size();
    }

    @Override
    public void close() {
        threads.close();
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
import flamewarden.core.PassChecker;
import flamewarden.core.Passes;
import flamewarden.core.Passwords;
import flamewarden.core.PublicKeyEntry;
import flamewarden.core.UserName;
import java.io.IOException;
import java.net.Socket;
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
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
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
        server = new Server(0, true, new Accounts(store, new Passwords(1_000), pool, Limits.normal(() -> now), () -> now),
                new Passes(store, () -> now));
    }

    @AfterEach
    void stop() {
        server.close();
        pool.close();
        store.close();
        client.close();
    }

    static boolean await(CountDownLatch latch) {
        try {
            return latch.await(10, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            throw new IllegalStateException(e);
        }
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

    HttpResponse<String> renew(String token) {
        return send(to("/renew").header("Authorization", "Bearer " + token).POST(BodyPublishers.noBody()));
    }

    String passFor(String service, String token) {
        return field("pass", send(to("/pass").header("Authorization", "Bearer " + token).POST(BodyPublishers.ofString("for=" + service))));
    }

    List<PublicKeyEntry> keys() {
        return send(to("/keys")).body().lines().map(line -> line.split(" ")).map(parts -> new PublicKeyEntry(parts[0], parts[1])).toList();
    }

    @Test
    void aThiefAndTheOwnerCannotBothKeepTheSession() {
        post("/signup", ADA);
        String stolen = signIn(ADA);
        String thief = field("session", renew(stolen));
        assertEquals("ada\n", me(thief).body());

        now = now.plus(Duration.ofMinutes(1));
        assertEquals(401, renew(stolen).statusCode());      // Ada comes, and now we know
        assertEquals(401, me(thief).statusCode());
        assertEquals(401, renew(thief).statusCode());
    }

    @Test
    void signingOutEverywhereEndsEverySession() {
        post("/signup", ADA);
        String laptop = signIn(ADA);
        String phone = signIn(ADA);
        send(to("/logout-everywhere").header("Authorization", "Bearer " + phone).POST(BodyPublishers.noBody()));
        assertEquals(401, me(laptop).statusCode());
        assertEquals(401, me(phone).statusCode());
    }

    @Test
    void aLostAnswerIsForgiven() {
        post("/signup", ADA);
        String token = signIn(ADA);
        String lost = field("session", renew(token));
        now = now.plusSeconds(30);
        String second = field("session", renew(token));
        assertEquals("ada\n", me(second).body());
        assertEquals(401, me(lost).statusCode());
    }

    @Test
    void otherServicesCheckPassesByThemselves() {
        post("/signup", ADA);
        String token = signIn(ADA);
        PassChecker shop = new PassChecker("shop", this::keys, () -> now);
        String pass = passFor("shop", token);
        assertEquals("ada", shop.check(pass).map(UserName::text).orElseThrow());
        assertTrue(shop.check(passFor("bank", token)).isEmpty(), "a pass for somebody else");

        now = now.plus(Duration.ofMinutes(5));
        assertTrue(shop.check(pass).isEmpty(), "too old");
        assertEquals(400, send(to("/pass").header("Authorization", "Bearer " + token).POST(BodyPublishers.ofString("for=a%0Ab"))).statusCode());
    }

    @Test
    void slowClientsLoseTheConnection() throws Exception {
        String head = "POST /login HTTP/1.1\r\nHost: localhost\r\nContent-Length: 50\r\n";
        try (Socket noHead = new Socket("127.0.0.1", server.port()); Socket noBody = new Socket("127.0.0.1", server.port())) {
            noHead.getOutputStream().write(head.getBytes(StandardCharsets.US_ASCII));
            noBody.getOutputStream().write((head + "\r\nname=a").getBytes(StandardCharsets.US_ASCII));
            for (Socket slow : List.of(noHead, noBody)) {
                slow.setSoTimeout(20_000);
                assertEquals(-1, slow.getInputStream().read(), "the server hangs up");
            }
        }
    }

    @Test
    void whoIsAlreadyHereGetsAnAnswerWhenWeStop() throws Exception {
        CountDownLatch go = new CountDownLatch(1);
        try (var people = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 2; i++) {
                people.submit(() -> pool.run(() -> await(go)));     // both threads for passwords are busy
            }
            Future<Integer> ada = people.submit(() -> post("/signup", ADA));
            while (pool.waiting() == 0) {
                Thread.sleep(1);
            }
            Future<?> stop = people.submit(server::close);
            Thread.sleep(50);
            go.countDown();
            assertEquals(201, ada.get());
            stop.get();
        }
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

**Q1.** In which order does a service close its parts, and why?

:::answer
From the outside to the inside: first the server, then the thread pool, then the database. Whoever is still working needs everything that comes after.
:::

**Q2.** A client got no answer to its sign-up. What does it know?

:::answer
Nothing. The account may exist or not. Only an answer is a promise.
:::

**Q3.** The slow visitors were gone after five seconds, and still the server never answered again. Why?

:::answer
While all files were in use, Java tried to load its time zones for the first time, and failed. Java never repeats the start of a class that failed. Every later answer needed that class.
:::

## Checkpoint

It survives a bad minute. What about a good year? Next: [for weeks](/tracks/java-full-scale/f2-5-for-weeks), about things that go wrong so slowly that nobody notices.

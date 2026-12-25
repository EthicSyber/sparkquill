---
title: "F2.5: For weeks"
group: "Level 2: Running (flamewarden)"
summary: Clean up without making anybody wait, keep a journal that can't be forged, notice an attack, back up a running database, and give the service as few rights as possible.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

A service that you can leave alone, and that tells you what you need to know. This is its journal while somebody guesses:

```text
$ java -jar target/flamewarden-1.0.0.jar --behind-proxy
2026-12-25T21:23:49Z flamewarden listens on http://localhost:8080
2026-12-25T21:23:49Z SIGNED_UP name=ada place=198.51.100.7
2026-12-25T21:23:49Z SIGNED_IN name=ada place=198.51.100.7
2026-12-25T21:23:49Z WRONG_PASSWORD name=ada place=203.0.113.9
2026-12-25T21:23:49Z WRONG_PASSWORD name=correct-horse-battery place=203.0.113.9
```

And the numbers, for you alone:

```text
$ curl localhost:8081/metrics
flamewarden_signed_up_total 1
flamewarden_signed_in_total 1
flamewarden_wrong_password_total 2
flamewarden_too_many_tries_total 0
flamewarden_too_busy_total 0
flamewarden_renewed_total 0
flamewarden_stolen_session_total 0
flamewarden_signed_out_total 0
flamewarden_cleaned_up_total 0
flamewarden_failed_total 0
flamewarden_waiting 0
flamewarden_memory_bytes 37000448
```

## What you'll learn

- Background work that doesn't die in silence
- Why a big cleaning job stops a service, and small bites don't
- A journal without forged lines and without passwords
- Backups that are really complete
- Running with as few rights as possible, on a real systemd

## Break it: four quiet ways to fail

Nothing here crashes. That's what makes it bad.

**1. The cleaner that stops.** Old sessions have to go. So something runs once a minute:

```java
import java.util.concurrent.*;

int runs;

// A cleaner that runs every 100 ms. The third time, the database is busy for a moment.
void clean() {
    runs++;
    IO.println("cleaning, run " + runs);
    if (runs == 3) {
        throw new IllegalStateException("the database is busy");
    }
}

void main() throws InterruptedException {
    try (ScheduledExecutorService timer = Executors.newSingleThreadScheduledExecutor()) {
        timer.scheduleWithFixedDelay(this::clean, 0, 100, TimeUnit.MILLISECONDS);
        Thread.sleep(2_000);
        IO.println("after 2 seconds: " + runs + " runs, and nobody has said a word");
        timer.shutdownNow();
    }
}
```

```text
$ java QuietDeath.java
cleaning, run 1
cleaning, run 2
cleaning, run 3
after 2 seconds: 3 runs, and nobody has said a word
```

If a scheduled task throws an exception **once**, Java never runs it again. That's in the documentation, in half a sentence, and there's no message. The database grows for months, and one day the disk is full.

**2. The big cleaning.** So the cleaner was dead for a while. You fix it, and it finds a million old sessions. I measured how long somebody waits who wants to sign in at that moment:

```text
one DELETE for everything    cleaned up in  6.2 s   longest wait 6153 ms
bites of 500 with a pause    cleaned up in 76.0 s   longest wait  507 ms
```

**3. The journal that lies.** A line for each wrong password, with the name that was typed:

```java
void log(String text) {
    IO.println("2026-12-25T12:00:00Z " + text);
}

void main() {
    log("WRONG_PASSWORD name=ada");
    log("WRONG_PASSWORD name=" + "correct-horse-battery");                                   // the wrong field
    log("WRONG_PASSWORD name=" + "eve\n2026-12-25T12:00:01Z SIGNED_IN name=admin");         // a line of Mallory's own
}
```

```text
$ java NaiveLog.java
2026-12-25T12:00:00Z WRONG_PASSWORD name=ada
2026-12-25T12:00:00Z WRONG_PASSWORD name=correct-horse-battery
2026-12-25T12:00:00Z WRONG_PASSWORD name=eve
2026-12-25T12:00:01Z SIGNED_IN name=admin
```

The second line contains a password, because Ada typed it into the wrong field. It happens every day. Now it's in the log, in the backup of the log, and in the tool that searches the logs. And the admin never signed in: Mallory put a line break into the name and wrote the last line by themselves.

**4. The backup with nothing in it.** Copying the file of the database, what else?

```text
$ cp flamewarden.db copy.db && sqlite3 copy.db "SELECT count(*) FROM account"
Error: no such table: account
```

Five people had signed up. The copy doesn't even have a table. In WAL mode, everything new goes into a second file, `flamewarden.db-wal`, and moves over later. You'd notice on the day when you need the backup.

## Step 1: small bites, and never silent

```java
package flamewarden.app;

import flamewarden.core.Counters.Event;
import flamewarden.core.Store;
import java.time.InstantSource;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/** Once a minute, throws away what nobody needs any more. */
final class Housekeeping implements AutoCloseable {
    /** So few that nobody who signs in at this moment notices. */
    private static final int BITE = 500;
    private static final int PAUSE_MILLIS = 20;

    private final ScheduledExecutorService thread = Executors.newSingleThreadScheduledExecutor();
    private final Store store;
    private final Journal journal;
    private final InstantSource clock;

    Housekeeping(Store store, Journal journal, InstantSource clock) {
        this.store = store;
        this.journal = journal;
        this.clock = clock;
    }

    void start() {
        thread.scheduleWithFixedDelay(this::clean, 1, 60, TimeUnit.SECONDS);
    }

    /** Never throws: Java would never call it again, and wouldn't say so. */
    void clean() {
        try {
            int gone;
            do {
                gone = store.removeExpired(clock.instant(), BITE);
                journal.counters().add(Event.CLEANED_UP, gone);
                Thread.sleep(gone == 0 ? 0 : PAUSE_MILLIS);
            } while (gone > 0);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();     // we're closing
        } catch (RuntimeException e) {
            journal.failed("cleaning up", e);
        }
    }

    @Override
    public void close() {
        thread.shutdownNow();
        thread.close();
    }
}
```

`clean` catches every `RuntimeException`, writes it down, and comes back in a minute. This is one of the few places where catching so much is right: there's nobody above us who could do it. And it isn't swallowed, because the journal counts it.

```java
public int removeExpired(Instant now, int atMost) {
    long time = now.toEpochMilli();
    return change("DELETE FROM session WHERE rowid IN (SELECT rowid FROM session WHERE expires <= ? LIMIT ?)", time, atMost)
            + change("DELETE FROM device WHERE rowid IN (SELECT rowid FROM device WHERE expires <= ? LIMIT ?)", time, atMost)
            + change("DELETE FROM public_key WHERE needed <= ?", time);
}

/** A complete copy as of this moment, while everybody else goes on working. */
```

SQLite has no `LIMIT` for `DELETE` in its normal build, so an inner `SELECT` picks the rows. An index on `expires` finds them without reading the whole table. Between two bites, there's a pause of 20 ms, and whoever waits gets their turn.

It isn't perfect. Half a second is still long, and smaller bites didn't make it shorter. I suspect the moments when SQLite moves its log into the main file, but I haven't proved it.

Known devices expire as well now, after 180 days. Go through all your tables and ask: **who deletes from this one?** If the answer is "nobody", you've found next year's problem.

```java
void nothingGrowsForever() throws Exception {
    try (SqliteStore store = new SqliteStore(folder.resolve("test.db").toString()); WorkPool pool = new WorkPool(1, 1);
            Housekeeping housekeeping = new Housekeeping(store, journal, () -> now)) {
        Accounts accounts = new Accounts(store, new Passwords(1), pool, Limits.normal(() -> now), () -> now);
        Passes passes = new Passes(store, () -> now);
        Visitor home = new Visitor("192.0.2.1", "");
        accounts.signUp("ada", "correct horse", home);
        for (int day = 0; day < 400; day++) {
            for (int i = 0; i < 5; i++) {
                assertTrue(accounts.signIn("ada", "correct horse", home) instanceof SignIn.Welcome);
            }
            passes.create(new UserName("ada"), "shop");
            now = now.plus(Duration.ofDays(1));
            housekeeping.clean();
        }
        assertEquals(0, rows("session"));
        assertEquals(180 * 5 - 5, rows("device"));
        assertEquals(1, rows("public_key"));
    }
}
```

400 days in a few seconds, because the clock belongs to us. At the end, the test counts the rows in each table.

## Step 2: a journal you can believe

```java
package flamewarden.app;

import flamewarden.core.Alarm;
import flamewarden.core.Counters;
import flamewarden.core.Counters.Event;
import flamewarden.core.UserName;
import java.io.PrintStream;
import java.time.Duration;
import java.time.InstantSource;
import java.time.temporal.ChronoUnit;
import java.util.Optional;

/** Counts what happens, and writes one line for each thing that somebody may ask about later. */
final class Journal {
    private final Counters counters = new Counters();
    private final PrintStream out;
    private final InstantSource clock;
    private final Alarm guessing;

    Journal(PrintStream out, InstantSource clock) {
        this.out = out;
        this.clock = clock;
        guessing = new Alarm(100, Duration.ofMinutes(10), clock);
    }

    Counters counters() {
        return counters;
    }

    /** What a visitor typed gets in here only if it could be a name. People type passwords into the wrong field. */
    void write(Event event, String name, String place) {
        counters.add(event, 1);
        String who = UserName.parse(name).map(UserName::text).orElse("(not a name)");
        line(event + " name=" + who + " place=" + place);
        if (event == Event.WRONG_PASSWORD && guessing.ringsNow()) {
            line("ALARM more than 100 wrong passwords in 10 minutes. Somebody is guessing.");
        }
    }

    /** For everything that isn't about one person. */
    void line(String text) {
        out.println(clock.instant().truncatedTo(ChronoUnit.SECONDS) + " " + text);
    }

    void failed(String what, Exception e) {
        counters.add(Event.FAILED, 1);
        line("FAILED " + what + ": " + Optional.ofNullable(e.getMessage()).orElse("").lines().findFirst().orElse("") + " (" + e.getClass().getSimpleName() + ")");
        e.printStackTrace(out);
    }
}
```

- **A name gets in only if it could be one.** `UserName.parse` knows the rule since F2.1, and it allows neither a line break nor most passwords. Everything else becomes `(not a name)`. A password made of small letters and digits still gets through. The rule makes it rare, and not impossible.
- **It says who, what, when and from where.** Those are the questions somebody asks after a break-in.
- **It goes to standard output.** systemd and Docker collect it, turn the pages and delete old ones. A program that manages its own log files has one more way to fill the disk.
- **What isn't in it matters, too.** No tokens, no passwords, no whole requests.

Network addresses are personal data in many countries. Decide how long you keep them, and write it down. For most, a few weeks are enough.

## Step 3: numbers, and one alarm

```java
package flamewarden.app;

import com.sun.net.httpserver.HttpServer;
import flamewarden.core.Counters;
import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/** The numbers, on a port of their own that the proxy never hands out. They'd tell an attacker how it's going. */
final class Inside implements AutoCloseable {
    private final HttpServer http;
    private final Counters counters;
    private final WorkPool pool;

    Inside(int port, Counters counters, WorkPool pool) throws IOException {
        this.counters = counters;
        this.pool = pool;
        http = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), port), 0);
        http.createContext("/metrics", request -> {
            try (request) {
                byte[] text = numbers().getBytes(StandardCharsets.UTF_8);
                request.getResponseHeaders().set("Content-Type", "text/plain; version=0.0.4; charset=utf-8");
                request.sendResponseHeaders(200, text.length);
                request.getResponseBody().write(text);
            }
        });
        http.start();
    }

    int port() {
        return http.getAddress().getPort();
    }

    /** One number per line, the way Prometheus and others read it. */
    private String numbers() {
        StringBuilder text = new StringBuilder();
        for (Counters.Event event : Counters.Event.values()) {
            text.append("flamewarden_").append(event.name().toLowerCase(Locale.ROOT)).append("_total ").append(counters.of(event)).append('\n');
        }
        Runtime java = Runtime.getRuntime();
        text.append("flamewarden_waiting ").append(pool.waiting()).append('\n');
        text.append("flamewarden_memory_bytes ").append(java.totalMemory() - java.freeMemory()).append('\n');
        return text.toString();
    }

    @Override
    public void close() {
        http.stop(0);
    }
}
```

The numbers have a port of their own, 8081, and the proxy doesn't know it. An attacker would love to read how many of the guesses were right.

You don't need to look at them every day. But when something is strange, you want to know since when. Prometheus collects such pages every few seconds and draws curves from them.

One thing shouldn't wait until somebody looks:

```java
package flamewarden.core;

import java.time.Duration;
import java.time.InstantSource;

/** Rings when something happens too often, and then only once per window. An alarm that never stops gets switched off. */
public final class Alarm {
    private final int limit;
    private final long window;
    private final InstantSource clock;
    private long current;
    private int count;

    public Alarm(int limit, Duration window, InstantSource clock) {
        this.limit = limit;
        this.window = window.toMillis();
        this.clock = clock;
    }

    /** True for exactly one event in a window: the one that goes over the limit. */
    public synchronized boolean ringsNow() {
        long now = clock.millis() / window;
        if (now != current) {
            current = now;
            count = 0;
        }
        count = Math.min(count, limit + 1) + 1;
        return count == limit + 1;
    }
}
```

More than 100 wrong passwords in ten minutes: somebody is guessing, from however many addresses. The alarm rings **once** per window. During an attack there may be a hundred thousand of them, and a hundred thousand messages are the same as none.

## Step 4: a real backup

```text
$ java -jar target/flamewarden-1.0.0.jar backup . saved.db && sqlite3 saved.db "SELECT count(*) FROM account"
saved saved.db
5
```

`VACUUM INTO` is a command of SQLite that writes a complete copy as of one moment, while everybody goes on working. The command refuses to write over a file that's there. A backup that replaces the last good one with a bad one isn't a backup.

And read one back from time to time. The test does that with each build. Do it with a real one, too, every few months, on another computer.

## Step 5: as few rights as possible

Assume that somebody finds a hole that we didn't. What can they do from inside our program? By default: whatever your user can. This file for systemd takes it all away:

```ini
[Unit]
Description=flamewarden signs people in
After=network.target
# Doesn't come up 5 times in a minute? Then stop trying, and let somebody look.
StartLimitIntervalSec=60
StartLimitBurst=5

[Service]
ExecStart=/usr/bin/java -Xmx256m -XX:+ExitOnOutOfMemoryError -jar /opt/flamewarden/flamewarden-1.0.0.jar --behind-proxy --data /var/lib/flamewarden
Restart=on-failure
RestartSec=1
TimeoutStopSec=30
# Java answers a polite stop with this number. It isn't a failure.
SuccessExitStatus=143
LimitNOFILE=4096
MemoryMax=512M

# A user of its own, with one folder of its own, that nobody else may read.
DynamicUser=yes
StateDirectory=flamewarden
StateDirectoryMode=0700
UMask=0077

# Everything it doesn't need.
NoNewPrivileges=yes
CapabilityBoundingSet=
PrivateDevices=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
ProtectProc=invisible
ProcSubset=pid
RestrictAddressFamilies=AF_INET AF_INET6
RestrictNamespaces=yes
RestrictRealtime=yes
RestrictSUIDSGID=yes
LockPersonality=yes
SystemCallArchitectures=native
SystemCallFilter=@system-service
SystemCallErrorNumber=EPERM
IPAddressDeny=any
IPAddressAllow=localhost

[Install]
WantedBy=multi-user.target
```

systemd can judge such a file. First one with only the line that starts the program, and then ours. The scale goes from 0, locked up, to 10, wide open:

```text
$ systemd-analyze security --offline=true naive.service
Overall exposure level for naive.service: 9.4 UNSAFE

$ systemd-analyze security --offline=true deploy/flamewarden.service
Overall exposure level for flamewarden.service: 1.3 OK
```

The program has a user of its own that exists only while it runs (`DynamicUser`). It can write into one folder, and nobody else can read that. It can't see your home folder, can't get more rights, and talks only to its own computer. If somebody gets in, there's not much there.

> [!PITFALL]
> `MemoryDenyWriteExecute=yes` is on many lists of good settings, and Java doesn't start with it: "Failed to mark memory page as executable". Java turns your code into machine code while it runs, and for that it needs memory that it can write and then execute. That line isn't in our file on purpose.

I ran it under a real systemd, killed it, and stopped it:

```text
Main process exited, code=killed, status=9/KILL
Scheduled restart job, restart counter is at 1.
Started flamewarden.service - flamewarden signs people in.
2026-12-25T21:20:04Z flamewarden listens on http://localhost:8080
2026-12-25T21:20:06Z SIGNED_IN name=ada place=198.51.100.7
Stopping flamewarden.service - flamewarden signs people in...
2026-12-25T21:20:06Z flamewarden has stopped
flamewarden.service: Failed with result 'exit-code'.
```

One second after the crash it was back, and Ada could sign in. But look at the last line. I had stopped it politely, everything was closed in order, and systemd called it a failure. After SIGTERM, Java always ends with the code 143, and systemd expects 0. Whoever gets an alarm for each failed service would get one for each update. `SuccessExitStatus=143` is the answer, and it's in the file above.

## Step 6: settings that don't guess

```java
package flamewarden.app;

import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.List;

/** What can be chosen from outside. A word that we don't know stops the start: a typing mistake must not be ignored. */
record Settings(int port, int insidePort, Path data, boolean behindProxy) {
    static Settings parse(List<String> args) {
        int port = 8080;
        int insidePort = 8081;
        Path data = Path.of(".");
        boolean behindProxy = false;
        Deque<String> left = new ArrayDeque<>(args);
        while (!left.isEmpty()) {
            String option = left.pop();
            switch (option) {
                case "--behind-proxy" -> behindProxy = true;
                case "--port" -> port = port(value(option, left));
                case "--inside-port" -> insidePort = port(value(option, left));
                case "--data" -> data = Path.of(value(option, left));
                default -> throw new IllegalArgumentException("I don't know " + option);
            }
        }
        return new Settings(port, insidePort, data, behindProxy);
    }

    private static String value(String option, Deque<String> left) {
        if (left.isEmpty()) {
            throw new IllegalArgumentException(option + " needs a value");
        }
        return left.pop();
    }

    private static int port(String text) {
        int port = text.matches("[0-9]{1,5}") ? Integer.parseInt(text) : -1;
        if (port < 0 || port > 65_535) {
            throw new IllegalArgumentException("not a port: " + text);
        }
        return port;
    }

    Path database() {
        return data.resolve("flamewarden.db");
    }
}
```

`--behind-porxy` with a typo isn't ignored. The program stops and says that it doesn't know that word. Otherwise it would run without the option, count all visitors as one, and lock them all out together. A service that doesn't start gets fixed in a minute. One that starts with the wrong settings gets found in a month.

```text
$ mvn test
[INFO] Tests run: 29, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## What you have now

| Attack or accident | What it did to the obvious version | flamewarden |
|---|---|---|
| a stopwatch | shows who has an account | the same time for all |
| 200 people at once | 7.7 s of silence | an answer at once, for some "try again" |
| one password for everybody | opens 100 accounts | stops after 10 tries |
| locking out Ada | works for ever | Ada's laptop has its own counter |
| a stolen token | good for 12 hours, even after signing out | ends when both have used it |
| `kill -9` | all accounts gone | nobody lost who was welcomed |
| 300 slow visitors | silence for ever | fine again after 5 seconds |
| a year | a full disk | the same size as after 180 days |

Not one of these is a clever trick. In each case, somebody asked "and what if...?" and then **ran** it.

## Practice

**1.** What happens if the disk is full? Try it before you read on. A small disk is quickly made: `sudo mount -t tmpfs -o size=300k tmpfs /mnt/small`, and then `--data /mnt/small`.

:::answer
Sooner or later, signing up gives a 500, and the journal says that the database is full. Nobody is told "welcome" by mistake, and that's what counts. Signing in fails as well, because it stores a session. So the free space on the disk belongs to the numbers that you watch.
:::

**2.** Add how long an answer takes to the metrics. Why isn't the average enough?

:::solution
Count the answers in buckets: up to 10 ms, 100 ms, 1 s, and more.

```java
private final long[] limits = {10, 100, 1_000, Long.MAX_VALUE};
private final LongAdder[] buckets = Stream.generate(LongAdder::new).limit(4).toArray(LongAdder[]::new);

void took(long millis) {
    int i = 0;
    while (millis > limits[i]) {
        i++;
    }
    buckets[i].increment();
}
```

If 99 answers take 5 ms and one takes 8 seconds, the average is 85 ms. That looks fine, and describes nobody.
:::

**3.** Write down, on one page, what you do when the alarm rings at three in the morning.

:::answer
There's no single right page, but good ones answer: Where are the journal and the numbers? Is somebody guessing, or did an app of ours get a wrong setting? Did any guess succeed, that is, is there a `SIGNED_IN` from the same place? How do I end somebody's sessions? Who else has to know, and by when? And what do I **not** do? For example, restart at once, because then the counters start from zero.
:::

## The files

:::solution deploy/flamewarden.service
```text
[Unit]
Description=flamewarden signs people in
After=network.target
# Doesn't come up 5 times in a minute? Then stop trying, and let somebody look.
StartLimitIntervalSec=60
StartLimitBurst=5

[Service]
ExecStart=/usr/bin/java -Xmx256m -XX:+ExitOnOutOfMemoryError -jar /opt/flamewarden/flamewarden-1.0.0.jar --behind-proxy --data /var/lib/flamewarden
Restart=on-failure
RestartSec=1
TimeoutStopSec=30
# Java answers a polite stop with this number. It isn't a failure.
SuccessExitStatus=143
LimitNOFILE=4096
MemoryMax=512M

# A user of its own, with one folder of its own, that nobody else may read.
DynamicUser=yes
StateDirectory=flamewarden
StateDirectoryMode=0700
UMask=0077

# Everything it doesn't need.
NoNewPrivileges=yes
CapabilityBoundingSet=
PrivateDevices=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
ProtectProc=invisible
ProcSubset=pid
RestrictAddressFamilies=AF_INET AF_INET6
RestrictNamespaces=yes
RestrictRealtime=yes
RestrictSUIDSGID=yes
LockPersonality=yes
SystemCallArchitectures=native
SystemCallFilter=@system-service
SystemCallErrorNumber=EPERM
IPAddressDeny=any
IPAddressAllow=localhost

[Install]
WantedBy=multi-user.target
```
:::

:::solution src/main/java/flamewarden/app/Housekeeping.java
```java
package flamewarden.app;

import flamewarden.core.Counters.Event;
import flamewarden.core.Store;
import java.time.InstantSource;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/** Once a minute, throws away what nobody needs any more. */
final class Housekeeping implements AutoCloseable {
    /** So few that nobody who signs in at this moment notices. */
    private static final int BITE = 500;
    private static final int PAUSE_MILLIS = 20;

    private final ScheduledExecutorService thread = Executors.newSingleThreadScheduledExecutor();
    private final Store store;
    private final Journal journal;
    private final InstantSource clock;

    Housekeeping(Store store, Journal journal, InstantSource clock) {
        this.store = store;
        this.journal = journal;
        this.clock = clock;
    }

    void start() {
        thread.scheduleWithFixedDelay(this::clean, 1, 60, TimeUnit.SECONDS);
    }

    /** Never throws: Java would never call it again, and wouldn't say so. */
    void clean() {
        try {
            int gone;
            do {
                gone = store.removeExpired(clock.instant(), BITE);
                journal.counters().add(Event.CLEANED_UP, gone);
                Thread.sleep(gone == 0 ? 0 : PAUSE_MILLIS);
            } while (gone > 0);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();     // we're closing
        } catch (RuntimeException e) {
            journal.failed("cleaning up", e);
        }
    }

    @Override
    public void close() {
        thread.shutdownNow();
        thread.close();
    }
}
```
:::

:::solution src/main/java/flamewarden/app/Inside.java
```java
package flamewarden.app;

import com.sun.net.httpserver.HttpServer;
import flamewarden.core.Counters;
import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/** The numbers, on a port of their own that the proxy never hands out. They'd tell an attacker how it's going. */
final class Inside implements AutoCloseable {
    private final HttpServer http;
    private final Counters counters;
    private final WorkPool pool;

    Inside(int port, Counters counters, WorkPool pool) throws IOException {
        this.counters = counters;
        this.pool = pool;
        http = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), port), 0);
        http.createContext("/metrics", request -> {
            try (request) {
                byte[] text = numbers().getBytes(StandardCharsets.UTF_8);
                request.getResponseHeaders().set("Content-Type", "text/plain; version=0.0.4; charset=utf-8");
                request.sendResponseHeaders(200, text.length);
                request.getResponseBody().write(text);
            }
        });
        http.start();
    }

    int port() {
        return http.getAddress().getPort();
    }

    /** One number per line, the way Prometheus and others read it. */
    private String numbers() {
        StringBuilder text = new StringBuilder();
        for (Counters.Event event : Counters.Event.values()) {
            text.append("flamewarden_").append(event.name().toLowerCase(Locale.ROOT)).append("_total ").append(counters.of(event)).append('\n');
        }
        Runtime java = Runtime.getRuntime();
        text.append("flamewarden_waiting ").append(pool.waiting()).append('\n');
        text.append("flamewarden_memory_bytes ").append(java.totalMemory() - java.freeMemory()).append('\n');
        return text.toString();
    }

    @Override
    public void close() {
        http.stop(0);
    }
}
```
:::

:::solution src/main/java/flamewarden/app/Journal.java
```java
package flamewarden.app;

import flamewarden.core.Alarm;
import flamewarden.core.Counters;
import flamewarden.core.Counters.Event;
import flamewarden.core.UserName;
import java.io.PrintStream;
import java.time.Duration;
import java.time.InstantSource;
import java.time.temporal.ChronoUnit;
import java.util.Optional;

/** Counts what happens, and writes one line for each thing that somebody may ask about later. */
final class Journal {
    private final Counters counters = new Counters();
    private final PrintStream out;
    private final InstantSource clock;
    private final Alarm guessing;

    Journal(PrintStream out, InstantSource clock) {
        this.out = out;
        this.clock = clock;
        guessing = new Alarm(100, Duration.ofMinutes(10), clock);
    }

    Counters counters() {
        return counters;
    }

    /** What a visitor typed gets in here only if it could be a name. People type passwords into the wrong field. */
    void write(Event event, String name, String place) {
        counters.add(event, 1);
        String who = UserName.parse(name).map(UserName::text).orElse("(not a name)");
        line(event + " name=" + who + " place=" + place);
        if (event == Event.WRONG_PASSWORD && guessing.ringsNow()) {
            line("ALARM more than 100 wrong passwords in 10 minutes. Somebody is guessing.");
        }
    }

    /** For everything that isn't about one person. */
    void line(String text) {
        out.println(clock.instant().truncatedTo(ChronoUnit.SECONDS) + " " + text);
    }

    void failed(String what, Exception e) {
        counters.add(Event.FAILED, 1);
        line("FAILED " + what + ": " + Optional.ofNullable(e.getMessage()).orElse("").lines().findFirst().orElse("") + " (" + e.getClass().getSimpleName() + ")");
        e.printStackTrace(out);
    }
}
```
:::

:::solution src/main/java/flamewarden/app/Main.java
```java
package flamewarden.app;

import flamewarden.core.Accounts;
import flamewarden.core.Limits;
import flamewarden.core.Passes;
import flamewarden.core.Passwords;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.InstantSource;
import java.util.List;

public class Main {
    public static void main(String[] args) throws IOException {
        try {
            List<String> words = List.of(args);
            if (words.size() == 3 && words.getFirst().equals("backup")) {
                backup(Path.of(words.get(1)), Path.of(words.get(2)));
            } else {
                serve(Settings.parse(words));
            }
        } catch (IllegalArgumentException e) {
            System.err.println("flamewarden: " + e.getMessage());
            System.exit(2);
        }
    }

    private static void serve(Settings settings) throws IOException {
        InstantSource clock = InstantSource.system();
        Journal journal = new Journal(System.out, clock);
        SqliteStore store = new SqliteStore(settings.database().toString());
        WorkPool pool = WorkPool.forThisComputer();
        Accounts accounts = new Accounts(store, new Passwords(Passwords.NORMAL_ROUNDS), pool, Limits.normal(clock), clock);
        Housekeeping housekeeping = new Housekeeping(store, journal, clock);
        housekeeping.start();
        Inside inside = new Inside(settings.insidePort(), journal.counters(), pool);
        Server server = new Server(settings.port(), settings.behindProxy(), accounts, new Passes(store, clock), journal);
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            // From the outside to the inside: whoever still works needs everything that comes after.
            server.close();
            inside.close();
            housekeeping.close();
            pool.close();
            store.close();
            journal.line("flamewarden has stopped");
        }));
        journal.line("flamewarden listens on http://localhost:" + server.port());
    }

    private static void backup(Path data, Path target) {
        Path database = data.resolve("flamewarden.db");
        if (!Files.exists(database)) {
            throw new IllegalArgumentException("there's no database in " + data);
        }
        if (Files.exists(target)) {
            throw new IllegalArgumentException(target + " is already there");
        }
        try (SqliteStore store = new SqliteStore(database.toString())) {
            store.backup(target);
        }
        System.out.println("saved " + target);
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
import flamewarden.core.Counters.Event;
import flamewarden.core.Passes;
import flamewarden.core.Renewal;
import flamewarden.core.SignIn;
import flamewarden.core.UserName;
import flamewarden.core.Visitor;
import java.io.IOException;
import java.io.InputStream;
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
    private final Journal journal;

    Server(int port, boolean behindProxy, Accounts accounts, Passes passes, Journal journal) throws IOException {
        this.accounts = accounts;
        this.behindProxy = behindProxy;
        this.passes = passes;
        this.journal = journal;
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
                journal.counters().add(Event.TOO_BUSY, 1);
                request.getResponseHeaders().set("Retry-After", "5");
                answer = new Answer(503, "busy, please try again");
            } catch (RuntimeException e) {
                journal.failed("a request", e);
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
            case "POST /renew" -> renew(token(request), visitor(request).place());
            case "POST /pass" -> pass(token(request), form(request).get("for"));
            case "GET /keys" -> new Answer(200, passes.publicKeys().stream().map(key -> key.id() + " " + key.key()).collect(Collectors.joining("\n")));
            case "POST /logout-everywhere" -> {
                accounts.signOutEverywhere(token(request));
                yield new Answer(200, "goodbye, everywhere");
            }
            case "POST /logout" -> {
                accounts.signOut(token(request));
                journal.counters().add(Event.SIGNED_OUT, 1);
                yield new Answer(200, "goodbye");
            }
            default -> new Answer(404, "not found");
        };
    }

    private Answer signUp(Form form, Visitor visitor) throws BusyException {
        String name = form.get("name");
        return switch (accounts.signUp(name, form.get("password"), visitor)) {
            case WELCOME -> {
                journal.write(Event.SIGNED_UP, name, visitor.place());
                yield new Answer(201, "welcome");
            }
            case BAD_NAME -> new Answer(400, "a name has 3 to 30 characters: a to z, 0 to 9, _ and -");
            case BAD_PASSWORD -> new Answer(400, "a password has 10 to 200 characters");
            case NAME_TAKEN -> new Answer(409, "this name is taken");
            case TOO_MANY_TRIES -> TOO_MANY;
        };
    }

    private Answer renew(String token, String place) {
        return switch (accounts.renew(token)) {
            case Renewal.Renewed(String fresh) -> {
                journal.counters().add(Event.RENEWED, 1);
                yield new Answer(200, "session " + fresh);
            }
            case Renewal.Refused() -> SIGN_IN;
            case Renewal.Stolen(UserName name) -> {
                journal.write(Event.STOLEN_SESSION, name.text(), place);
                yield SIGN_IN;
            }
        };
    }

    private Answer pass(String token, String service) {
        return accounts.whoIs(token).map(name -> new Answer(200, "pass " + passes.create(name, service))).orElse(SIGN_IN);
    }

    private Answer signIn(Form form, Visitor visitor) throws BusyException {
        String name = form.get("name");
        return switch (accounts.signIn(name, form.get("password"), visitor)) {
            case SignIn.Welcome(String token, String device) -> {
                journal.write(Event.SIGNED_IN, name, visitor.place());
                yield new Answer(200, "session " + token + "\ndevice " + device);
            }
            case SignIn.Refused() -> {
                journal.write(Event.WRONG_PASSWORD, name, visitor.place());
                yield new Answer(401, "wrong name or password");
            }
            case SignIn.TooManyTries() -> {
                journal.counters().add(Event.TOO_MANY_TRIES, 1);
                yield TOO_MANY;
            }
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

:::solution src/main/java/flamewarden/app/Settings.java
```java
package flamewarden.app;

import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.List;

/** What can be chosen from outside. A word that we don't know stops the start: a typing mistake must not be ignored. */
record Settings(int port, int insidePort, Path data, boolean behindProxy) {
    static Settings parse(List<String> args) {
        int port = 8080;
        int insidePort = 8081;
        Path data = Path.of(".");
        boolean behindProxy = false;
        Deque<String> left = new ArrayDeque<>(args);
        while (!left.isEmpty()) {
            String option = left.pop();
            switch (option) {
                case "--behind-proxy" -> behindProxy = true;
                case "--port" -> port = port(value(option, left));
                case "--inside-port" -> insidePort = port(value(option, left));
                case "--data" -> data = Path.of(value(option, left));
                default -> throw new IllegalArgumentException("I don't know " + option);
            }
        }
        return new Settings(port, insidePort, data, behindProxy);
    }

    private static String value(String option, Deque<String> left) {
        if (left.isEmpty()) {
            throw new IllegalArgumentException(option + " needs a value");
        }
        return left.pop();
    }

    private static int port(String text) {
        int port = text.matches("[0-9]{1,5}") ? Integer.parseInt(text) : -1;
        if (port < 0 || port > 65_535) {
            throw new IllegalArgumentException("not a port: " + text);
        }
        return port;
    }

    Path database() {
        return data.resolve("flamewarden.db");
    }
}
```
:::

:::solution src/main/java/flamewarden/app/SqliteStore.java
```java
package flamewarden.app;

import flamewarden.core.PublicKeyEntry;
import flamewarden.core.Store;
import flamewarden.core.UserName;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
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
                            previous    TEXT UNIQUE,
                            traded      INTEGER,
                            name        TEXT NOT NULL REFERENCES account (name),
                            expires     INTEGER NOT NULL
                        ) STRICT
                        """);
                st.execute("""
                        CREATE TABLE IF NOT EXISTS public_key (
                            id     TEXT PRIMARY KEY,
                            key    TEXT NOT NULL,
                            needed INTEGER NOT NULL
                        ) STRICT
                        """);
                st.execute("""
                        CREATE TABLE IF NOT EXISTS device (
                            fingerprint TEXT PRIMARY KEY,
                            name        TEXT NOT NULL REFERENCES account (name),
                            expires     INTEGER NOT NULL
                        ) STRICT
                        """);
                st.execute("CREATE INDEX IF NOT EXISTS session_end ON session (expires)");
                st.execute("CREATE INDEX IF NOT EXISTS device_end ON device (expires)");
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
    public void removeSessions(UserName name) {
        change("DELETE FROM session WHERE name = ?", name.text());
    }

    /** Each command checks and changes in one step, so two at once can't both win. */
    @Override
    public boolean tradeSession(String oldFingerprint, String newFingerprint, Instant now, Instant forgiveSince) {
        long time = now.toEpochMilli();
        return change("UPDATE session SET fingerprint = ?, previous = fingerprint, traded = ? WHERE fingerprint = ? AND expires > ?",
                newFingerprint, time, oldFingerprint, time) == 1
                || change("UPDATE session SET fingerprint = ? WHERE previous = ? AND traded >= ? AND expires > ?",
                newFingerprint, oldFingerprint, forgiveSince.toEpochMilli(), time) == 1;
    }

    @Override
    public Optional<UserName> endSessionTradedFrom(String oldFingerprint) {
        return ask("DELETE FROM session WHERE previous = ? RETURNING name", oldFingerprint).map(UserName::new);
    }

    @Override
    public void addPublicKey(PublicKeyEntry key, Instant neededUntil) {
        change("INSERT INTO public_key (id, key, needed) VALUES (?, ?, ?)", key.id(), key.key(), neededUntil.toEpochMilli());
    }

    @Override
    public List<PublicKeyEntry> publicKeys(Instant now) {
        return askAll("SELECT id || ' ' || key FROM public_key WHERE needed > ? ORDER BY needed", now.toEpochMilli()).stream()
                .map(line -> line.split(" "))
                .map(parts -> new PublicKeyEntry(parts[0], parts[1]))
                .toList();
    }

    @Override
    public void addDevice(String fingerprint, UserName name, Instant expires) {
        change("INSERT INTO device (fingerprint, name, expires) VALUES (?, ?, ?)", fingerprint, name.text(), expires.toEpochMilli());
    }

    @Override
    public boolean isDeviceOf(String fingerprint, UserName name, Instant now) {
        return ask("SELECT name FROM device WHERE fingerprint = ? AND name = ? AND expires > ?",
                fingerprint, name.text(), now.toEpochMilli()).isPresent();
    }

    @Override
    public int removeExpired(Instant now, int atMost) {
        long time = now.toEpochMilli();
        return change("DELETE FROM session WHERE rowid IN (SELECT rowid FROM session WHERE expires <= ? LIMIT ?)", time, atMost)
                + change("DELETE FROM device WHERE rowid IN (SELECT rowid FROM device WHERE expires <= ? LIMIT ?)", time, atMost)
                + change("DELETE FROM public_key WHERE needed <= ?", time);
    }

    /** A complete copy as of this moment, while everybody else goes on working. */
    void backup(Path target) {
        change("VACUUM INTO ?", target.toString());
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
        return askAll(sql, values).stream().findFirst();
    }

    /** The first column of every row. */
    private List<String> askAll(String sql, Object... values) {
        lock.lock();
        try (PreparedStatement st = prepare(sql, values); ResultSet row = st.executeQuery()) {
            List<String> found = new ArrayList<>();
            while (row.next()) {
                found.add(row.getString(1));
            }
            return found;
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
import java.time.Instant;
import java.time.InstantSource;
import java.util.Optional;

/** Who may come in. */
public final class Accounts {
    static final Duration SESSION = Duration.ofHours(12);
    static final Duration DEVICE = Duration.ofDays(180);

    /** Answers get lost on the way. For this long, a client may come back with the old token. */
    static final Duration FORGIVE = Duration.ofSeconds(30);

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
        boolean isKnown = store.isDeviceOf(device, user, clock.instant());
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
        store.addDevice(Tokens.fingerprint(newDevice), user, clock.instant().plus(DEVICE));
        return new SignIn.Welcome(token, newDevice);
    }

    public Optional<UserName> whoIs(String token) {
        return store.sessionOwner(Tokens.fingerprint(token), clock.instant());
    }

    /** Trades a session token for a new one. Each token works once, so a stolen one is noticed. */
    public Renewal renew(String token) {
        String fresh = tokens.create();
        Instant now = clock.instant();
        String old = Tokens.fingerprint(token);
        if (store.tradeSession(old, Tokens.fingerprint(fresh), now, now.minus(FORGIVE))) {
            return new Renewal.Renewed(fresh);
        }
        return store.endSessionTradedFrom(old).<Renewal>map(Renewal.Stolen::new).orElseGet(Renewal.Refused::new);
    }

    /** For the day a laptop gets lost. */
    public void signOutEverywhere(String token) {
        whoIs(token).ifPresent(store::removeSessions);
    }

    public void signOut(String token) {
        store.removeSession(Tokens.fingerprint(token));
    }
}
```
:::

:::solution src/main/java/flamewarden/core/Alarm.java
```java
package flamewarden.core;

import java.time.Duration;
import java.time.InstantSource;

/** Rings when something happens too often, and then only once per window. An alarm that never stops gets switched off. */
public final class Alarm {
    private final int limit;
    private final long window;
    private final InstantSource clock;
    private long current;
    private int count;

    public Alarm(int limit, Duration window, InstantSource clock) {
        this.limit = limit;
        this.window = window.toMillis();
        this.clock = clock;
    }

    /** True for exactly one event in a window: the one that goes over the limit. */
    public synchronized boolean ringsNow() {
        long now = clock.millis() / window;
        if (now != current) {
            current = now;
            count = 0;
        }
        count = Math.min(count, limit + 1) + 1;
        return count == limit + 1;
    }
}
```
:::

:::solution src/main/java/flamewarden/core/Counters.java
```java
package flamewarden.core;

import java.util.EnumMap;
import java.util.Map;
import java.util.concurrent.atomic.LongAdder;

/** How often each thing happened since the start. */
public final class Counters {
    public enum Event { SIGNED_UP, SIGNED_IN, WRONG_PASSWORD, TOO_MANY_TRIES, TOO_BUSY, RENEWED, STOLEN_SESSION, SIGNED_OUT, CLEANED_UP, FAILED }

    private final Map<Event, LongAdder> counts = new EnumMap<>(Event.class);

    public Counters() {
        for (Event event : Event.values()) {
            counts.put(event, new LongAdder());
        }
    }

    public void add(Event event, long howMany) {
        counts.get(event).add(howMany);
    }

    public long of(Event event) {
        return counts.get(event).sum();
    }
}
```
:::

:::solution src/main/java/flamewarden/core/Store.java
```java
package flamewarden.core;

import java.time.Instant;
import java.util.List;
import java.util.Optional;

/** What the service has to remember. When a method returns, it's safely stored. */
public interface Store {
    /** False if the name is taken. */
    boolean addUser(UserName name, String passwordHash);

    Optional<String> passwordHash(UserName name);

    void addSession(String fingerprint, UserName name, Instant expires);

    Optional<UserName> sessionOwner(String fingerprint, Instant now);

    void removeSession(String fingerprint);

    void removeSessions(UserName name);

    /** Puts a new token in place of an old one. False if the old one isn't good any more. */
    boolean tradeSession(String oldFingerprint, String newFingerprint, Instant now, Instant forgiveSince);

    /** Ends the session in which this token was traded before, and says whose it was. */
    Optional<UserName> endSessionTradedFrom(String oldFingerprint);

    void addPublicKey(PublicKeyEntry key, Instant neededUntil);

    List<PublicKeyEntry> publicKeys(Instant now);

    void addDevice(String fingerprint, UserName name, Instant expires);

    boolean isDeviceOf(String fingerprint, UserName name, Instant now);

    /** Forgets a few things that are over, and says how many it were. */
    int removeExpired(Instant now, int atMost);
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
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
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
    final ByteArrayOutputStream written = new ByteArrayOutputStream();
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
                new Passes(store, () -> now), new Journal(new PrintStream(written, true, StandardCharsets.UTF_8), () -> now));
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
    void theJournalTellsWhatHappenedAndKeepsSecrets() {
        post("/signup", ADA);
        signIn(ADA);
        post("/login", "name=ada&password=wrong+password");
        post("/login", "name=MySecretPassword1&password=correct+horse");
        post("/login", "name=eve%0A2026-12-25T12:00:00Z+SIGNED_IN+name%3Dadmin&password=correct+horse");
        assertEquals("""
                2026-12-25T12:00:00Z SIGNED_UP name=ada place=203.0.113.7
                2026-12-25T12:00:00Z SIGNED_IN name=ada place=203.0.113.7
                2026-12-25T12:00:00Z WRONG_PASSWORD name=ada place=203.0.113.7
                2026-12-25T12:00:00Z WRONG_PASSWORD name=(not a name) place=203.0.113.7
                2026-12-25T12:00:00Z WRONG_PASSWORD name=(not a name) place=203.0.113.7
                """, written.toString(StandardCharsets.UTF_8));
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

:::solution src/test/java/flamewarden/app/WeeksTest.java
```java
package flamewarden.app;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import flamewarden.core.Accounts;
import flamewarden.core.Alarm;
import flamewarden.core.Counters.Event;
import flamewarden.core.Limits;
import flamewarden.core.Passes;
import flamewarden.core.Passwords;
import flamewarden.core.SignIn;
import flamewarden.core.UserName;
import flamewarden.core.Visitor;
import java.io.OutputStream;
import java.io.PrintStream;
import java.nio.file.Path;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.stream.IntStream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/** What only shows after weeks. The clock is ours, so weeks take seconds. */
class WeeksTest {
    @TempDir
    Path folder;

    Instant now = Instant.parse("2026-12-25T12:00:00Z");
    final Journal journal = new Journal(new PrintStream(OutputStream.nullOutputStream()), () -> now);

    long rows(String table) throws Exception {
        try (var db = DriverManager.getConnection("jdbc:sqlite:" + folder.resolve("test.db")); var st = db.createStatement();
                ResultSet row = st.executeQuery("SELECT count(*) FROM " + table)) {
            return row.getLong(1);
        }
    }

    @Test
    void nothingGrowsForever() throws Exception {
        try (SqliteStore store = new SqliteStore(folder.resolve("test.db").toString()); WorkPool pool = new WorkPool(1, 1);
                Housekeeping housekeeping = new Housekeeping(store, journal, () -> now)) {
            Accounts accounts = new Accounts(store, new Passwords(1), pool, Limits.normal(() -> now), () -> now);
            Passes passes = new Passes(store, () -> now);
            Visitor home = new Visitor("192.0.2.1", "");
            accounts.signUp("ada", "correct horse", home);
            for (int day = 0; day < 400; day++) {
                for (int i = 0; i < 5; i++) {
                    assertTrue(accounts.signIn("ada", "correct horse", home) instanceof SignIn.Welcome);
                }
                passes.create(new UserName("ada"), "shop");
                now = now.plus(Duration.ofDays(1));
                housekeeping.clean();
            }
            assertEquals(0, rows("session"));
            assertEquals(180 * 5 - 5, rows("device"));
            assertEquals(1, rows("public_key"));
        }
    }

    @Test
    void aBackupIsCompleteWhileWeWork() {
        Path copy = folder.resolve("copy.db");
        try (SqliteStore store = new SqliteStore(folder.resolve("test.db").toString())) {
            store.addUser(new UserName("ada"), "hash");
            store.backup(copy);
            store.addUser(new UserName("eve"), "hash");
        }
        try (SqliteStore saved = new SqliteStore(copy.toString())) {
            assertTrue(saved.passwordHash(new UserName("ada")).isPresent());
            assertTrue(saved.passwordHash(new UserName("eve")).isEmpty());
        }
    }

    @Test
    void aBrokenDatabaseDoesNotEndTheHousekeeping() {
        SqliteStore store = new SqliteStore(folder.resolve("test.db").toString());
        store.close();
        try (Housekeeping housekeeping = new Housekeeping(store, journal, () -> now)) {
            housekeeping.clean();       // doesn't throw
        }
        assertEquals(1, journal.counters().of(Event.FAILED));
    }

    @Test
    void theAlarmRingsOncePerWindow() {
        Alarm alarm = new Alarm(3, Duration.ofMinutes(10), () -> now);
        List<Boolean> rings = IntStream.range(0, 6).mapToObj(i -> alarm.ringsNow()).toList();
        assertEquals(List.of(false, false, false, true, false, false), rings);
        now = now.plus(Duration.ofMinutes(10));
        assertFalse(alarm.ringsNow());
    }

    @Test
    void typingMistakesStopTheStart() {
        assertEquals(9000, Settings.parse(List.of("--port", "9000", "--behind-proxy")).port());
        for (List<String> wrong : List.of(List.of("--behind-porxy"), List.of("--port"), List.of("--port", "99999"), List.of("--port", "-1"))) {
            assertThrows(IllegalArgumentException.class, () -> Settings.parse(wrong));
        }
    }
}
```
:::

## Self-check

**Q1.** What happens to a task from `scheduleWithFixedDelay` that throws an exception?

:::answer
It's never run again, and nobody is told. So it has to catch everything itself and report it.
:::

**Q2.** Why isn't it enough to copy the file `flamewarden.db`?

:::answer
What's new is in a second file at first. And while you copy, somebody may write. `VACUUM INTO` gives you a complete copy of one moment.
:::

**Q3.** A visitor typed a name that isn't allowed. Why doesn't the journal write down what it was?

:::answer
It could be a password in the wrong field, or a text with a line break that forges a line of the journal.
:::

## Checkpoint

flamewarden runs, and level 2 is done. You've kept a program alive among people who mean harm. In level 3 you'll build something that others usually import: a language. **kilnscript** turns small scripts into real Java classes, and can't do more than you allow, whoever wrote the script. It follows in one of the next versions.

Until then: put flamewarden in front of something of your own.

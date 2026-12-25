---
title: "F2.3: Sessions that end"
group: "Level 2: Running (flamewarden)"
summary: Notice a stolen session by itself, sign out everywhere, and give other services signed passes that they can check without asking you.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

Mallory has copied Ada's token from a lost laptop. Both of them have the same text now, and no password helps. This is what flamewarden does with it:

```text
Mallory  trades the token for a new one       it works
Ada      trades the same token, a minute on   401 please sign in
Mallory  uses the new token                   401 please sign in
journal  a session token of ada was used twice, so the session has ended
```

And other services, a shop for example, will be able to check who somebody is without asking flamewarden each time.

## What you'll learn

- What's wrong with a token that carries everything in itself
- Tokens that work once, and what a second use tells you
- Signatures with Ed25519, and a new key every day
- A format with nothing in it to choose from

## Break it: the token that knows everything

There's a popular idea that saves you the database. The token itself says who you are and until when, and the server signs it. Then it only has to check the signature. The usual format for that is called JWT, and this is a small version of it:

```java
import java.util.Base64;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

// The token says everything about itself, even how it wants to be checked.
static final byte[] KEY = "a long and secret key, only on our server".getBytes();

String b64(byte[] bytes) {
    return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
}

String plain(String text) {
    return new String(Base64.getUrlDecoder().decode(text));
}

String sign(String text) throws Exception {
    Mac mac = Mac.getInstance("HmacSHA256");
    mac.init(new SecretKeySpec(KEY, "HmacSHA256"));
    return b64(mac.doFinal(text.getBytes()));
}

String create(String name) throws Exception {
    long expires = System.currentTimeMillis() / 1000 + 12 * 60 * 60;
    String text = b64("{\"alg\":\"HS256\"}".getBytes()) + "." + b64(("{\"sub\":\"" + name + "\",\"exp\":" + expires + "}").getBytes());
    return text + "." + sign(text);
}

String field(String json, String key) {
    return json.replaceAll(".*\"" + key + "\":\"?([^\",}]*).*", "$1");
}

String whoIs(String token) throws Exception {
    String[] parts = token.split("\\.", -1);
    boolean genuine = switch (field(plain(parts[0]), "alg")) {
        case "HS256" -> sign(parts[0] + "." + parts[1]).equals(parts[2]);
        case "none" -> true;                              // "somebody else has checked it already"
        default -> false;
    };
    String body = plain(parts[1]);
    boolean fresh = Long.parseLong(field(body, "exp")) > System.currentTimeMillis() / 1000;
    return genuine && fresh ? field(body, "sub") : "nobody";
}

void main() throws Exception {
    String ada = create("ada");
    IO.println("Ada's token:            " + whoIs(ada));
    IO.println("One letter changed:     " + whoIs(ada.replace(ada.substring(ada.length() - 9, ada.length() - 4), "AAAAA")));

    String forged = b64("{\"alg\":\"none\"}".getBytes()) + "." + b64("{\"sub\":\"admin\",\"exp\":99999999999}".getBytes()) + ".";
    IO.println("Made without the key:   " + whoIs(forged));

    IO.println("Ada signs out. (What should the server do? It stores nothing.)");
    IO.println("The copy that Eve has:  " + whoIs(ada) + ", for another 12 hours");
}
```

```text
$ java NaiveToken.java
Ada's token:            ada
One letter changed:     nobody
Made without the key:   admin
Ada signs out. (What should the server do? It stores nothing.)
The copy that Eve has:  ada, for another 12 hours
```

Two holes, and they're of a different kind.

**The first is a mistake.** The token says in its first part how it wants to be checked: `alg` is the algorithm. An attacker writes `none` there and gets what they asked for. Never let a message choose how strictly it's examined! Real libraries had this hole in 2015, and new ones appear to this day. The `case "none"` looks silly here. In a library, it's hidden behind three layers and an option.

**The second isn't a mistake, and it's harder.** Ada signs out, and the copy goes on working. The server has nothing it could delete. That's the price of not storing anything, and no signature in the world changes it.

So we use both kinds, each for what it's good at:

| | session token | pass |
|---|---|---|
| for | flamewarden itself | other services |
| what it is | random text | a signed message |
| lives | up to 12 hours | 5 minutes |
| can be taken back | at once | no, but it's over soon |
| who can check it | we, with the database | everybody, with a public key |

## Step 1: tokens that work once

A thief with a copy is hard to notice, because the copy is exactly as good as the original. Unless each one works **only once**. Every few minutes, the client trades its token for a new one with `POST /renew`. If there are two of them, both will come sooner or later with the same old one. Then we know.

```java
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
```

```java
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
```

Who's the thief, Ada or Mallory? We can't know. Maybe Mallory came first, maybe Ada. So the session ends for both. Ada signs in again with the password, and Mallory can't.

I called the third result `Stolen` and not `Refused`, although the visitor gets the same answer. Inside, it's the most interesting line of the day, and it goes into the log.

**And if the answer gets lost?** Ada's phone sends the old token, we store the new one, and the train goes into a tunnel. The phone never hears of the new token and tries again with the old one. Without any mercy, everybody who rides trains would be thrown out all the time. So the old one is good for another 30 seconds after its first use. In that time, a thief with the old token isn't noticed. That's a real hole, and we chose it. Thirty seconds are much less than 12 hours.

Look at the SQL again: each `UPDATE` has all its conditions in its `WHERE`. We never read first and then write. If two people come in the same millisecond, one of them changes the row, and the other one finds that the condition isn't true any more.

## Step 2: out, everywhere

```java
/** For the day a laptop gets lost. */
public void signOutEverywhere(String token) {
    whoIs(token).ifPresent(store::removeSessions);
}

public void signOut(String token) {
```

For the lost laptop, that's the button people look for. It's one line, because the sessions are in a table. With tokens that know everything, it would be a project.

## Step 3: a pass for others

```java
package flamewarden.core;

import java.time.Instant;

/** "The bearer is this person", said to one service, and only for a few minutes. */
public record Pass(UserName name, String service, Instant expires) {
    static final String SERVICE = "[a-z][a-z0-9-]{1,29}";

    public Pass {
        if (!service.matches(SERVICE)) {
            throw new IllegalArgumentException("not a name for a service");
        }
    }

    String payload() {
        return name + "\n" + service + "\n" + expires.toEpochMilli();
    }

    static Pass parse(String payload) {
        String[] parts = payload.split("\n", -1);
        if (parts.length != 3) {
            throw new IllegalArgumentException("not a pass");
        }
        return new Pass(new UserName(parts[0]), parts[1], Instant.ofEpochMilli(Long.parseLong(parts[2])));
    }
}
```

A pass says three things: who, for which service, and until when. The service matters. Without it, a shady shop could take the pass that you showed there and use it at your bank.

```java
package flamewarden.core;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.Signature;
import java.util.Base64;

/** Signs passes. The private key is made here, and it never leaves this object, not even for the disk. */
public final class PassSigner {
    static final String VERSION = "fw1";
    static final String METHOD = "Ed25519";

    private final KeyPair keys;
    private final PublicKeyEntry entry;

    public PassSigner() {
        try {
            keys = KeyPairGenerator.getInstance(METHOD).generateKeyPair();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("every Java has " + METHOD, e);
        }
        String key = Base64.getEncoder().encodeToString(keys.getPublic().getEncoded());
        entry = new PublicKeyEntry(Tokens.fingerprint(key).substring(0, 16), key);
    }

    /** What everybody may know, and needs in order to check our passes. */
    public PublicKeyEntry publicKey() {
        return entry;
    }

    public String sign(Pass pass) {
        Base64.Encoder b64 = Base64.getUrlEncoder().withoutPadding();
        String text = VERSION + "." + entry.id() + "." + b64.encodeToString(pass.payload().getBytes(StandardCharsets.UTF_8));
        try {
            Signature signature = Signature.getInstance(METHOD);
            signature.initSign(keys.getPrivate());
            signature.update(text.getBytes(StandardCharsets.UTF_8));
            return text + "." + b64.encodeToString(signature.sign());
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("signing failed", e);
        }
    }
}
```

Ed25519 works with **two** keys. The private one signs, and the public one only checks. So the shop gets something that lets it check passes and never make any. With `HS256` from above, both are the same key. Then every service that can check can also forge, and the weakest of them decides how safe all the others are.

Compare the format with a JWT:

```text
fw1.2f1c9a0be37d5a16.YWRhCnNob3AK….kR3v…
 |         |              |          |
 |         key's name     content    signature
 the version
```

`fw1` means Ed25519, with exactly this content. There's no `alg`, and so nobody can choose. If Ed25519 is broken one day, there'll be an `fw2`, and we'll stop accepting `fw1`. The version decides everything, and **we** decide which versions are good.

> [!NOTE]
> Should you invent your own format at work? Usually not. Use JWT with a well-kept library, tell it the **one** algorithm you accept, and check the audience and the time. PASETO is a format that has no such choices, like ours. But whoever has built one knows what to look for in the settings.

## Step 4: check it, in the right order

```java
package flamewarden.core;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyFactory;
import java.security.PublicKey;
import java.security.Signature;
import java.security.spec.X509EncodedKeySpec;
import java.time.Duration;
import java.time.Instant;
import java.time.InstantSource;
import java.util.Base64;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.Supplier;
import java.util.stream.Collectors;

/** For the other services: checks passes without asking flamewarden each time. */
public final class PassChecker {
    private static final Duration BETWEEN_QUESTIONS = Duration.ofSeconds(10);

    private final String service;
    private final Supplier<List<PublicKeyEntry>> source;
    private final InstantSource clock;
    private Map<String, String> keys = Map.of();
    private Instant mayAskAgain = Instant.MIN;

    /** The source fetches the list of keys from flamewarden. */
    public PassChecker(String service, Supplier<List<PublicKeyEntry>> source, InstantSource clock) {
        this.service = service;
        this.source = source;
        this.clock = clock;
    }

    /** The name in the pass, if it's genuine, meant for us, and still valid. */
    public Optional<UserName> check(String text) {
        String[] parts = text.split("\\.", -1);
        if (text.length() > 500 || parts.length != 4 || !parts[0].equals(PassSigner.VERSION)) {
            return Optional.empty();
        }
        String key = keyFor(parts[1]);
        if (key == null) {
            return Optional.empty();
        }
        try {
            Signature signature = Signature.getInstance(PassSigner.METHOD);
            signature.initVerify(read(key));
            signature.update(text.substring(0, text.lastIndexOf('.')).getBytes(StandardCharsets.UTF_8));
            if (!signature.verify(Base64.getUrlDecoder().decode(parts[3]))) {
                return Optional.empty();
            }
            // Only now do we look at what it says.
            Pass pass = Pass.parse(new String(Base64.getUrlDecoder().decode(parts[2]), StandardCharsets.UTF_8));
            boolean isForUs = pass.service().equals(service) && clock.instant().isBefore(pass.expires());
            return isForUs ? Optional.of(pass.name()) : Optional.empty();
        } catch (GeneralSecurityException | IllegalArgumentException e) {
            return Optional.empty();
        }
    }

    /** An unknown key can be a new one, so we ask. But not each time, because anybody can make up names of keys. */
    private synchronized String keyFor(String id) {
        if (!keys.containsKey(id) && !clock.instant().isBefore(mayAskAgain)) {
            mayAskAgain = clock.instant().plus(BETWEEN_QUESTIONS);
            keys = source.get().stream().collect(Collectors.toMap(PublicKeyEntry::id, PublicKeyEntry::key));
        }
        return keys.get(id);
    }

    private static PublicKey read(String key) throws GeneralSecurityException {
        return KeyFactory.getInstance(PassSigner.METHOD).generatePublic(new X509EncodedKeySpec(Base64.getDecoder().decode(key)));
    }
}
```

- **First the signature, then the content.** Before the signature is checked, those are words from a stranger. We don't even take them apart.
- **Every doubt has the same end**: an empty `Optional`. What was wrong is of no interest to the visitor.
- **A name of a key that we don't know** may be a new one, so we ask flamewarden for the list. But anybody can make up names. If each one led to a question, Mallory could use the shop to flood flamewarden. So: once every ten seconds, at most.

The test for it changes every single character of a pass, one after the other, and none of them gets through. One more test makes a thousand passes with a thousand keys, and the shop doesn't ask once.

```java
void everyChangedCharacterIsNoticed() {
    published.add(signer.publicKey());
    String good = signer.sign(ada);
    assertEquals("ada", shop.check(good).orElseThrow().text());
    for (int i = 0; i < good.length() - 1; i++) {
        char other = good.charAt(i) == 'A' ? 'B' : 'A';
        assertTrue(shop.check(good.substring(0, i) + other + good.substring(i + 1)).isEmpty(), "at " + i);
    }
}
```

The loop leaves out the very last character. Why? 64 bytes in Base64 need 86 characters, and the last one carries only two bits that count. The others are ignored when it's read. So there are several texts for the same signature. That's no forgery, because the content is the same. But if you ever use a signed text as a key in a map ("this pass was used already"), use what's **in** it and not the text.

## Step 5: a new key every day

```java
package flamewarden.core;

import java.time.Duration;
import java.time.Instant;
import java.time.InstantSource;
import java.util.List;

/** Hands out passes, with a new key every day. */
public final class Passes {
    static final Duration VALID = Duration.ofMinutes(5);
    static final Duration KEY = Duration.ofDays(1);

    private final Store store;
    private final InstantSource clock;
    private PassSigner signer;
    private Instant nextKey = Instant.MIN;

    public Passes(Store store, InstantSource clock) {
        this.store = store;
        this.clock = clock;
    }

    public synchronized String create(UserName name, String service) {
        Instant now = clock.instant();
        if (!now.isBefore(nextKey)) {
            PassSigner fresh = new PassSigner();
            // Everybody must be able to find the key before the first pass uses it, and as long as the last one is valid.
            store.addPublicKey(fresh.publicKey(), now.plus(KEY).plus(VALID));
            signer = fresh;
            nextKey = now.plus(KEY);
        }
        return signer.sign(new Pass(name, service, now.plus(VALID)));
    }

    public List<PublicKeyEntry> publicKeys() {
        return store.publicKeys(clock.instant());
    }
}
```

The private key is only in memory. It's in no file, no backup and no Git repository, so nobody can find it there. After a restart, we simply make a new one. That's possible because passes live for five minutes and the public keys are in the database.

The order in `create` matters: **first** everybody can find the public key, **then** the first pass is signed with it. The other way round, a few passes a day would be refused, always around the same time, and somebody would search for weeks.

```text
$ mvn test
[INFO] Tests run: 21, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** A session now lives for 12 hours after signing in, whether somebody uses it or not. Let it end after an hour without a renewal.

:::hint
You need two moments: when the session ends in any case, and when it ends if nobody comes.
:::

:::solution
The table gets a column `ends`, which is set once at sign-in and never changes. `expires` starts at one hour, and each renewal moves it:

```sql
UPDATE session SET fingerprint = ?, previous = fingerprint, traded = ?, expires = min(ends, ?)
WHERE fingerprint = ? AND expires > ?
```

The new value is an hour from now, and `min` makes sure that nobody stays for ever by renewing.
:::

**2.** After signing out everywhere, Mallory still has a pass for the shop that is three minutes old. What happens?

:::answer
The shop accepts it for two more minutes, because it doesn't ask us. That's the deal with passes. For things that can't wait, such as paying, the shop should ask flamewarden, or ask for the password again.
:::

**3.** Ada changes the password. What should happen to the sessions?

:::answer
All of them should end, and the known devices should be forgotten. Most people change their password because they think that somebody else is inside. If the thief's session went on, the change would be useless, and Ada would feel safe.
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
        Accounts accounts = new Accounts(store, passwords, WorkPool.forThisComputer(), Limits.normal(clock), clock);
        boolean behindProxy = List.of(args).contains("--behind-proxy");
        Server server = new Server(8080, behindProxy, accounts, new Passes(store, clock));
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
import flamewarden.core.Passes;
import flamewarden.core.Renewal;
import flamewarden.core.SignIn;
import flamewarden.core.UserName;
import flamewarden.core.Visitor;
import java.io.IOException;
import java.lang.System.Logger.Level;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.stream.Collectors;

/** The service as others see it: a handful of addresses, and a number for every answer. */
final class Server implements AutoCloseable {
    private static final int MAX_BODY = 2_000;
    private static final System.Logger LOG = System.getLogger("flamewarden");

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

import flamewarden.core.PublicKeyEntry;
import flamewarden.core.Store;
import flamewarden.core.UserName;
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

:::solution src/main/java/flamewarden/core/Pass.java
```java
package flamewarden.core;

import java.time.Instant;

/** "The bearer is this person", said to one service, and only for a few minutes. */
public record Pass(UserName name, String service, Instant expires) {
    static final String SERVICE = "[a-z][a-z0-9-]{1,29}";

    public Pass {
        if (!service.matches(SERVICE)) {
            throw new IllegalArgumentException("not a name for a service");
        }
    }

    String payload() {
        return name + "\n" + service + "\n" + expires.toEpochMilli();
    }

    static Pass parse(String payload) {
        String[] parts = payload.split("\n", -1);
        if (parts.length != 3) {
            throw new IllegalArgumentException("not a pass");
        }
        return new Pass(new UserName(parts[0]), parts[1], Instant.ofEpochMilli(Long.parseLong(parts[2])));
    }
}
```
:::

:::solution src/main/java/flamewarden/core/PassChecker.java
```java
package flamewarden.core;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyFactory;
import java.security.PublicKey;
import java.security.Signature;
import java.security.spec.X509EncodedKeySpec;
import java.time.Duration;
import java.time.Instant;
import java.time.InstantSource;
import java.util.Base64;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.Supplier;
import java.util.stream.Collectors;

/** For the other services: checks passes without asking flamewarden each time. */
public final class PassChecker {
    private static final Duration BETWEEN_QUESTIONS = Duration.ofSeconds(10);

    private final String service;
    private final Supplier<List<PublicKeyEntry>> source;
    private final InstantSource clock;
    private Map<String, String> keys = Map.of();
    private Instant mayAskAgain = Instant.MIN;

    /** The source fetches the list of keys from flamewarden. */
    public PassChecker(String service, Supplier<List<PublicKeyEntry>> source, InstantSource clock) {
        this.service = service;
        this.source = source;
        this.clock = clock;
    }

    /** The name in the pass, if it's genuine, meant for us, and still valid. */
    public Optional<UserName> check(String text) {
        String[] parts = text.split("\\.", -1);
        if (text.length() > 500 || parts.length != 4 || !parts[0].equals(PassSigner.VERSION)) {
            return Optional.empty();
        }
        String key = keyFor(parts[1]);
        if (key == null) {
            return Optional.empty();
        }
        try {
            Signature signature = Signature.getInstance(PassSigner.METHOD);
            signature.initVerify(read(key));
            signature.update(text.substring(0, text.lastIndexOf('.')).getBytes(StandardCharsets.UTF_8));
            if (!signature.verify(Base64.getUrlDecoder().decode(parts[3]))) {
                return Optional.empty();
            }
            // Only now do we look at what it says.
            Pass pass = Pass.parse(new String(Base64.getUrlDecoder().decode(parts[2]), StandardCharsets.UTF_8));
            boolean isForUs = pass.service().equals(service) && clock.instant().isBefore(pass.expires());
            return isForUs ? Optional.of(pass.name()) : Optional.empty();
        } catch (GeneralSecurityException | IllegalArgumentException e) {
            return Optional.empty();
        }
    }

    /** An unknown key can be a new one, so we ask. But not each time, because anybody can make up names of keys. */
    private synchronized String keyFor(String id) {
        if (!keys.containsKey(id) && !clock.instant().isBefore(mayAskAgain)) {
            mayAskAgain = clock.instant().plus(BETWEEN_QUESTIONS);
            keys = source.get().stream().collect(Collectors.toMap(PublicKeyEntry::id, PublicKeyEntry::key));
        }
        return keys.get(id);
    }

    private static PublicKey read(String key) throws GeneralSecurityException {
        return KeyFactory.getInstance(PassSigner.METHOD).generatePublic(new X509EncodedKeySpec(Base64.getDecoder().decode(key)));
    }
}
```
:::

:::solution src/main/java/flamewarden/core/PassSigner.java
```java
package flamewarden.core;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.Signature;
import java.util.Base64;

/** Signs passes. The private key is made here, and it never leaves this object, not even for the disk. */
public final class PassSigner {
    static final String VERSION = "fw1";
    static final String METHOD = "Ed25519";

    private final KeyPair keys;
    private final PublicKeyEntry entry;

    public PassSigner() {
        try {
            keys = KeyPairGenerator.getInstance(METHOD).generateKeyPair();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("every Java has " + METHOD, e);
        }
        String key = Base64.getEncoder().encodeToString(keys.getPublic().getEncoded());
        entry = new PublicKeyEntry(Tokens.fingerprint(key).substring(0, 16), key);
    }

    /** What everybody may know, and needs in order to check our passes. */
    public PublicKeyEntry publicKey() {
        return entry;
    }

    public String sign(Pass pass) {
        Base64.Encoder b64 = Base64.getUrlEncoder().withoutPadding();
        String text = VERSION + "." + entry.id() + "." + b64.encodeToString(pass.payload().getBytes(StandardCharsets.UTF_8));
        try {
            Signature signature = Signature.getInstance(METHOD);
            signature.initSign(keys.getPrivate());
            signature.update(text.getBytes(StandardCharsets.UTF_8));
            return text + "." + b64.encodeToString(signature.sign());
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("signing failed", e);
        }
    }
}
```
:::

:::solution src/main/java/flamewarden/core/Passes.java
```java
package flamewarden.core;

import java.time.Duration;
import java.time.Instant;
import java.time.InstantSource;
import java.util.List;

/** Hands out passes, with a new key every day. */
public final class Passes {
    static final Duration VALID = Duration.ofMinutes(5);
    static final Duration KEY = Duration.ofDays(1);

    private final Store store;
    private final InstantSource clock;
    private PassSigner signer;
    private Instant nextKey = Instant.MIN;

    public Passes(Store store, InstantSource clock) {
        this.store = store;
        this.clock = clock;
    }

    public synchronized String create(UserName name, String service) {
        Instant now = clock.instant();
        if (!now.isBefore(nextKey)) {
            PassSigner fresh = new PassSigner();
            // Everybody must be able to find the key before the first pass uses it, and as long as the last one is valid.
            store.addPublicKey(fresh.publicKey(), now.plus(KEY).plus(VALID));
            signer = fresh;
            nextKey = now.plus(KEY);
        }
        return signer.sign(new Pass(name, service, now.plus(VALID)));
    }

    public List<PublicKeyEntry> publicKeys() {
        return store.publicKeys(clock.instant());
    }
}
```
:::

:::solution src/main/java/flamewarden/core/PublicKeyEntry.java
```java
package flamewarden.core;

/** A key for checking passes, and the short name that the passes use for it. */
public record PublicKeyEntry(String id, String key) {
    public PublicKeyEntry {
        if (!id.matches("[0-9a-f]{16}") || !key.matches("[A-Za-z0-9+/=]{1,200}")) {
            throw new IllegalArgumentException("not a public key");
        }
    }
}
```
:::

:::solution src/main/java/flamewarden/core/Renewal.java
```java
package flamewarden.core;

/** What happens when somebody trades an old session token for a new one. */
public sealed interface Renewal {
    record Renewed(String token) implements Renewal {}

    record Refused() implements Renewal {}

    /** Two people have the same token. We can't know which one is honest, so the session ends for both. */
    record Stolen(UserName name) implements Renewal {}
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

    void addDevice(String fingerprint, UserName name);

    boolean isDeviceOf(String fingerprint, UserName name);
}
```
:::

:::solution src/test/java/flamewarden/PassTest.java
```java
package flamewarden;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import flamewarden.core.Pass;
import flamewarden.core.PassChecker;
import flamewarden.core.PassSigner;
import flamewarden.core.PublicKeyEntry;
import flamewarden.core.UserName;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import org.junit.jupiter.api.Test;

class PassTest {
    Instant now = Instant.parse("2026-12-25T12:00:00Z");
    int questions;
    final List<PublicKeyEntry> published = new ArrayList<>();
    final PassSigner signer = new PassSigner();
    final PassChecker shop = new PassChecker("shop", () -> {
        questions++;
        return List.copyOf(published);
    }, () -> now);
    final Pass ada = new Pass(new UserName("ada"), "shop", now.plusSeconds(300));

    @Test
    void everyChangedCharacterIsNoticed() {
        published.add(signer.publicKey());
        String good = signer.sign(ada);
        assertEquals("ada", shop.check(good).orElseThrow().text());
        for (int i = 0; i < good.length() - 1; i++) {
            char other = good.charAt(i) == 'A' ? 'B' : 'A';
            assertTrue(shop.check(good.substring(0, i) + other + good.substring(i + 1)).isEmpty(), "at " + i);
        }
    }

    @Test
    void nobodyCanSignForUs() {
        published.add(signer.publicKey());
        String id = signer.publicKey().id();
        String payload = signer.sign(ada).split("\\.")[2].replace("YWRh", "ZXZl");
        PassSigner mallory = new PassSigner();
        String[] own = mallory.sign(ada).split("\\.");
        for (String forged : List.of(
                "", "...", "fw1." + id + "." + payload + ".", "none." + id + "." + payload + ".",
                String.join(".", own), "fw1." + id + "." + own[2] + "." + own[3],
                "fw1." + id + "." + payload + "." + Base64.getUrlEncoder().encodeToString(new byte[64]),
                "fw1." + id + "." + payload + "." + Base64.getUrlEncoder().encodeToString("x".repeat(64).getBytes(StandardCharsets.UTF_8)))) {
            assertTrue(shop.check(forged).isEmpty(), forged);
        }
    }

    @Test
    void aNewKeyIsFoundAndMadeUpKeysCostNothing() {
        published.add(signer.publicKey());
        shop.check(signer.sign(ada));
        PassSigner next = new PassSigner();
        published.add(next.publicKey());
        now = now.plusSeconds(10);
        assertTrue(shop.check(next.sign(ada)).isPresent());
        assertEquals(2, questions);

        for (int i = 0; i < 1_000; i++) {
            shop.check(new PassSigner().sign(ada));
        }
        assertEquals(2, questions);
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

**Q1.** Why is it dangerous when a token says itself how it should be checked?

:::answer
The attacker writes the token. They'll choose the weakest way, or none at all.
:::

**Q2.** How does flamewarden notice that a token was stolen?

:::answer
Each token can be traded once. If it's used again later, two people have it. Then the session ends for both.
:::

**Q3.** Why does the shop get a public key and not the key that signs?

:::answer
With the public key it can check passes, but not make any. If somebody breaks into the shop, they still can't sign for others.
:::

## Checkpoint

Sessions end when they should. What about the service itself? Next: [stop, crash and flood](/tracks/java-full-scale/f2-4-stop-and-crash). We'll kill it 25 times.

---
title: "JV17: Passwords and encryption"
group: "Part 3: Facing the internet"
summary: Store passwords so that a stolen database is nearly worthless, and lock up data so that nobody can read or change it.
decks: [java]
---
## What you'll build

`safebox`, two small classes that you can use in every later project: `Passwords` stores and checks passwords, and `SafeBox` encrypts texts.

```text
$ java -jar target/safebox-1.0.0.jar
600000:J2yKKXPhMbt1Owj/xuBLBw==:bhRufpu+UvaCJvrm3Oy2+5EOatdde39w2bsLzXWJgnM=
right password: true
one check: 389 ms
wrong password: false
ada: salary 5000
eve: this box can't be opened
ada: this box can't be opened
```

## What you'll learn

- The difference between hashing and encrypting
- Why a fast hash is wrong for passwords
- Salt and rounds
- Encrypt with AES-GCM, and notice every change
- **Secure habit 18:** use what experts built, the way it's meant to be used

## Two different things

| | Hashing | Encrypting |
|---|---|---|
| Way back | none | with the key |
| Good for | passwords, comparing files | data that you need to read again |
| Example | SHA-256, PBKDF2 | AES-GCM |

To check a password, you don't need to know it. You hash what somebody types and compare it with the stored hash. So passwords are **hashed**. If your program can show somebody their old password, it's doing it wrong.

## Break it: the fast hash

Somebody stored passwords as SHA-256 hashes, and the list was stolen. There's no way back from a hash. But one can **guess**:

```java
import java.security.MessageDigest;

String sha256(String text) throws Exception {
    byte[] hash = MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8));
    return HexFormat.of().formatHex(hash);
}

void main() throws Exception {
    String stolen = sha256("ember2019");       // all the attacker has is this hash

    List<String> words = List.of("password", "dragon", "summer", "spark", "ember", "winter", "football", "monkey");
    long began = System.nanoTime();
    long guesses = 0;
    for (String word : words) {
        for (int n = 0; n < 1_000_000; n++) {
            guesses++;
            if (sha256(word + n).equals(stolen)) {
                double seconds = (System.nanoTime() - began) / 1e9;
                IO.println("Found: " + word + n);
                IO.println("%,d guesses in %.1f seconds".formatted(guesses, seconds));
                return;
            }
        }
    }
}
```

```text
$ java Crack.java
Found: ember2019
4,002,020 guesses in 1.9 seconds
```

That's a few seconds at most, on one core of an ordinary computer. A graphics card does billions of guesses a second. SHA-256 isn't broken. It's made to be **fast**, and that's exactly what you don't want here.

And if two people have the same password, they have the same hash. So one guess tries all accounts at once.

## Secure habit 18: use what experts built, the way it's meant to be used

> [!TIP]
> Never invent your own encryption or your own way to store passwords. Take a known method, name it completely, and take the settings from a current recommendation. If something here seems to work, that says nothing about whether it's safe.

Everybody can build a lock that they can't open themselves. That's why these methods are published and attacked by experts for years before anyone relies on them.

## Store passwords

```java
package safebox;

import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Base64;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

/** Turns passwords into something that can be stored, and checks them. */
public final class Passwords {
    static final int ROUNDS = 600_000;
    static final int MAX_LENGTH = 200;
    private static final SecureRandom RANDOM = new SecureRandom();

    private Passwords() {}

    /** The text to store: rounds, salt and hash. */
    public static String hash(char[] password) {
        byte[] salt = new byte[16];
        RANDOM.nextBytes(salt);
        Base64.Encoder b64 = Base64.getEncoder();
        return ROUNDS + ":" + b64.encodeToString(salt) + ":" + b64.encodeToString(derive(password, salt, ROUNDS));
    }

    public static boolean matches(char[] password, String stored) {
        String[] parts = stored.split(":");
        byte[] salt = Base64.getDecoder().decode(parts[1]);
        byte[] expected = Base64.getDecoder().decode(parts[2]);
        return MessageDigest.isEqual(expected, derive(password, salt, Integer.parseInt(parts[0])));
    }

    private static byte[] derive(char[] password, byte[] salt, int rounds) {
        if (password.length == 0 || password.length > MAX_LENGTH) {
            throw new IllegalArgumentException("a password has 1 to " + MAX_LENGTH + " characters");
        }
        PBEKeySpec spec = new PBEKeySpec(password, salt, rounds, 256);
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

- **PBKDF2** hashes again and again, 600,000 times. For you, that's a fraction of a second for each login. For the attacker, every single guess costs 600,000 times as much. The number is from the [OWASP recommendation](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) for this method. It grows as computers get faster.
- **The salt** is a random value for each password. It isn't secret and is stored next to the hash. Equal passwords now look different, and each account has to be attacked by itself.
- **The rounds are stored too.** When you raise the number one day, the old hashes still work. Hash again when somebody next logs in.
- **`MessageDigest.isEqual`** always takes the same time. `Arrays.equals` stops at the first difference, and with many tries that can be measured.
- **The limit of 200 characters** is habit 12: this method is slow on purpose, so a stranger shouldn't make it any slower.

> [!NOTE]
> OWASP's first choice is **Argon2id**, which also needs a lot of memory and so slows down graphics cards. Java doesn't have it built in, so you'd add a library. PBKDF2 is a sound choice with what Java brings along.

Each check costs you time as well. So a login needs the lock from JV13, or strangers keep your server busy with guessing.

## Break it again: encryption that shows patterns

Now for data that you need to read again. **AES** is the method for it, and this looks right:

```java
import javax.crypto.Cipher;
import javax.crypto.spec.SecretKeySpec;

void main() throws Exception {
    byte[] key = new byte[32];
    new java.security.SecureRandom().nextBytes(key);

    Cipher cipher = Cipher.getInstance("AES");       // looks fine
    cipher.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(key, "AES"));
    byte[] secret = cipher.doFinal("ada: salary 5000bob: salary 9000eve: salary 5000ada: salary 5000".getBytes());
    for (int i = 0; i < 64; i += 16) {
        IO.println(HexFormat.of().formatHex(secret, i, i + 16));
    }
}
```

```text
$ java Blocks.java
4a77c9b192ef72fe67413117f758ea43
95680c2607fad18269f6f9b07e0f788f
2e01cf5602ee87b82ef55b45c3e856f5
4a77c9b192ef72fe67413117f758ea43
```

Look at the first line and the last one: they're the same. AES works in blocks of 16 bytes, and with `"AES"` alone, Java encrypts each block by itself. Equal blocks give equal results. Whoever sees this knows that these two texts are the same, without any key. In a picture, you could still see the outline. This way is called **ECB**, and you get it when you don't say which one you want.

There's a second problem: nobody notices when a block is swapped or changed.

## Encrypt it properly

```java
package safebox;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.Arrays;
import javax.crypto.AEADBadTagException;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/** Encrypts texts so that nobody without the key can read or change them. */
public final class SafeBox {
    private static final int NONCE_BYTES = 12;
    private static final int TAG_BITS = 128;

    private final SecretKeySpec key;
    private final SecureRandom random = new SecureRandom();

    public SafeBox(byte[] key) {
        if (key.length != 32) {
            throw new IllegalArgumentException("the key has 32 bytes");
        }
        this.key = new SecretKeySpec(key, "AES");
    }

    /** The label isn't secret. It says what this box is for, and has to be the same when it's opened. */
    public byte[] close(String text, String label) {
        byte[] nonce = new byte[NONCE_BYTES];
        random.nextBytes(nonce);
        try {
            byte[] sealed = cipher(Cipher.ENCRYPT_MODE, nonce, label).doFinal(text.getBytes(StandardCharsets.UTF_8));
            byte[] box = Arrays.copyOf(nonce, NONCE_BYTES + sealed.length);
            System.arraycopy(sealed, 0, box, NONCE_BYTES, sealed.length);
            return box;
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("encryption failed", e);
        }
    }

    public String open(byte[] box, String label) throws TamperedException {
        if (box.length < NONCE_BYTES + TAG_BITS / 8) {
            throw new TamperedException();
        }
        try {
            Cipher cipher = cipher(Cipher.DECRYPT_MODE, Arrays.copyOf(box, NONCE_BYTES), label);
            return new String(cipher.doFinal(box, NONCE_BYTES, box.length - NONCE_BYTES), StandardCharsets.UTF_8);
        } catch (AEADBadTagException e) {
            throw new TamperedException();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("decryption failed", e);
        }
    }

    private Cipher cipher(int mode, byte[] nonce, String label) throws GeneralSecurityException {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(mode, key, new GCMParameterSpec(TAG_BITS, nonce));
        cipher.updateAAD(label.getBytes(StandardCharsets.UTF_8));
        return cipher;
    }

    /** The box was changed, or the key or the label is wrong. Nobody can tell which. */
    public static class TamperedException extends Exception {
        private static final long serialVersionUID = 1;

        TamperedException() {
            super("this box can't be opened");
        }
    }
}
```

- **`AES/GCM/NoPadding`** names everything: the method, the mode and the padding. GCM encrypts **and** adds a tag, a kind of seal. If a single bit is changed, `open` refuses.
- **The nonce** is a random value for each box, 12 bytes long. It isn't secret and is stored in front. It must **never** be used twice with the same key, or GCM falls apart. That's why it's made inside `close`, where nobody can get it wrong.
- **The label** is sealed along with it, but isn't encrypted. If somebody copies Ada's box into Eve's row of the database, it doesn't open there.
- **One message for everything** that goes wrong. Telling an attacker what exactly didn't fit would help only them.

With random nonces, one key is good for about four billion boxes. Take a new key long before that.

```java
package safebox;

import java.security.SecureRandom;

public class Main {
    public static void main(String[] args) {
        String stored = Passwords.hash("ember2019".toCharArray());
        System.out.println(stored);
        long began = System.nanoTime();
        System.out.println("right password: " + Passwords.matches("ember2019".toCharArray(), stored));
        System.out.println("one check: " + (System.nanoTime() - began) / 1_000_000 + " ms");
        System.out.println("wrong password: " + Passwords.matches("Ember2019".toCharArray(), stored));

        byte[] key = new byte[32];
        new SecureRandom().nextBytes(key);
        SafeBox safe = new SafeBox(key);
        byte[] box = safe.close("salary 5000", "ada");
        open(safe, box, "ada");
        open(safe, box, "eve");
        box[15] ^= 1;
        open(safe, box, "ada");
    }

    private static void open(SafeBox safe, byte[] box, String label) {
        try {
            System.out.println(label + ": " + safe.open(box, label));
        } catch (SafeBox.TamperedException e) {
            System.out.println(label + ": " + e.getMessage());
        }
    }
}
```

## Where does the key live?

Encryption turns the question "who can read the data?" into "who can read the key?". So:

- **Never in the code**, and never in Git. Robots search public projects for keys day and night, and Git remembers what you deleted.
- **Not in the same place as the data.** A key in the same database is a key under the doormat.
- For a small program, use an environment variable or a file that only this program may read. In a company, use a **secret manager**.
- If a key got out, make a new one. Deleting the old one from the page isn't enough.

```java
String text = System.getenv("SAFEBOX_KEY");
if (text == null) {
    throw new IllegalStateException("SAFEBOX_KEY isn't set");
}
SafeBox safe = new SafeBox(Base64.getDecoder().decode(text));
```

That's fail closed again: without a key, the program doesn't start. It doesn't make up one of its own.

For data on its way through the network, you don't need any of this. Use HTTPS. `HttpClient` checks the other side's certificate by itself. Never switch this check off, even if an answer on the internet says that it "solves the problem".

## Test it

```java
package safebox;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Arrays;
import java.util.HexFormat;
import org.junit.jupiter.api.Test;

class SafeBoxTest {
    final SafeBox safe = new SafeBox(new byte[32]);

    @Test
    void onlyTheRightPasswordFits() {
        String stored = Passwords.hash("correct horse".toCharArray());
        assertTrue(Passwords.matches("correct horse".toCharArray(), stored));
        assertFalse(Passwords.matches("correct horsf".toCharArray(), stored));
        assertFalse(stored.contains("horse"));
    }

    @Test
    void theSamePasswordNeverLooksTheSame() {
        assertNotEquals(Passwords.hash("ember".toCharArray()), Passwords.hash("ember".toCharArray()));
    }

    @Test
    void refusesEmptyAndEndlessPasswords() {
        assertThrows(IllegalArgumentException.class, () -> Passwords.hash(new char[0]));
        assertThrows(IllegalArgumentException.class, () -> Passwords.hash(new char[201]));
    }

    @Test
    void opensWhatItClosed() throws Exception {
        assertEquals("Zoë, 5000 €", safe.open(safe.close("Zoë, 5000 €", "ada"), "ada"));
    }

    @Test
    void everyChangedBitIsNoticed() {
        byte[] box = safe.close("salary 5000", "ada");
        for (int bit = 0; bit < box.length * 8; bit++) {
            byte[] changed = box.clone();
            changed[bit / 8] ^= (byte) (1 << bit % 8);
            assertThrows(SafeBox.TamperedException.class, () -> safe.open(changed, "ada"));
        }
    }

    @Test
    void refusesTheWrongLabelKeyOrLength() {
        byte[] box = safe.close("salary 5000", "ada");
        byte[] otherKey = new byte[32];
        otherKey[0] = 1;
        assertThrows(SafeBox.TamperedException.class, () -> safe.open(box, "eve"));
        assertThrows(SafeBox.TamperedException.class, () -> new SafeBox(otherKey).open(box, "ada"));
        assertThrows(SafeBox.TamperedException.class, () -> safe.open(new byte[5], "ada"));
    }

    @Test
    void equalTextsGiveDifferentBoxes() {
        HexFormat hex = HexFormat.of();
        assertNotEquals(hex.formatHex(safe.close("same", "ada")), hex.formatHex(safe.close("same", "ada")));
        assertFalse(Arrays.equals(safe.close("same", "ada"), safe.close("same", "ada")));
    }
}
```

`everyChangedBitIsNoticed` flips each bit of the box, one after another. Not one of them may get through.

```text
$ mvn test
[INFO] Tests run: 7, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Practice

**1.** Somebody logs in with a name that doesn't exist. The program answers at once, while a wrong password takes a fraction of a second. What does that tell an attacker, and how do you change it?

:::answer
Which names have an account. Always do the work: if the name doesn't exist, check the password against a made-up hash that you prepared once, and give the same answer as for a wrong password.
:::

**2.** Write `needsUpdate(String stored)`, which says whether a stored hash was made with fewer rounds than you use today. When do you call it?

:::solution
```java
public static boolean needsUpdate(String stored) {
    return Integer.parseInt(stored.split(":")[0]) < ROUNDS;
}
```

Right after a login that worked. That's the only moment when you have the password, so you can store a new hash then.
:::

**3.** Somebody suggests hashing the four-digit PIN from JV13 with `Passwords`. Does that help if the database is stolen?

:::answer
Only a little. There are just 10,000 PINs, so even at a fifth of a second each, all of them are tried in about half an hour. A slow hash can't save a secret that is easy to guess. PINs are only safe together with a lock after a few tries, and with something else that the thief doesn't have, such as a key outside the database or the bank card itself.
:::

## Quick reference

| Task | How |
|---|---|
| Store a password | PBKDF2 with salt and many rounds, or Argon2id |
| Compare secrets | `MessageDigest.isEqual(a, b)` |
| Encrypt | `Cipher.getInstance("AES/GCM/NoPadding")` |
| Nonce | 12 new bytes from `SecureRandom`, each time |
| Checksum of a file | `MessageDigest.getInstance("SHA-256")` |
| On the network | HTTPS |
| Never | MD5, SHA-1, `"AES"` alone, a key in the code |

## Self-check

**Q1.** The salt is stored next to the hash, where the thief finds it. What is it good for then?

:::answer
Each password has to be guessed by itself. Without salt, one guess checks all accounts at once, and finished tables of hashes exist for common passwords.
:::

**Q2.** Why isn't it enough to encrypt data so that nobody can read it?

:::answer
Somebody could still change it without being able to read it. The tag of GCM makes every change visible.
:::

**Q3.** `new SafeBox(key)` works in your test with a key of 32 zeros. Why isn't that a problem there, and why would it be one in the program?

:::answer
In the test, nothing secret is in the box. In the program, everybody could guess this key. A key has to come from `SecureRandom`.
:::

## Checkpoint

Even a stolen database tells little now. Next, the last lesson: [ship it](/tracks/java-foundations/jv18-ship-it), and a library that reads your files for a stranger.

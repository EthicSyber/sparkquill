---
title: "F4.5: Four real servers"
group: "Level 4: Expert (forgequorum)"
summary: Keys, a disk, a network and a customer who believes nobody. You kill one server, take another one over, and the book stays right.
decks: [java]
tags: [java, secure-coding]
---
## What you'll build

Four programs that talk to each other, and one that pays:

```text
$ java -jar target/forgequorum-1.0.0.jar setup g 4 7100 100 ada bob cleo mallory; ls g
ada.key
bob.key
cleo.key
group.txt
machine-0.key
machine-1.key
machine-2.key
machine-3.key
mallory.key
```

In four terminals: `java -jar target/forgequorum-1.0.0.jar serve g 0`, and the same with 1, 2 and 3. Below, `forgequorum` stands for `java -jar target/forgequorum-1.0.0.jar`.

```text
$ forgequorum pay g ada bob 30; forgequorum audit g 2
ada paid 30 to bob. It's in block 1 or before, proved after 356 ms
up to block 1, every signature and every sum is right:
  ada          70
  bob         130
  cleo        100
  mallory     100
  together    400
```

And at the end, machine 3 gets into the wrong hands.

## What you'll learn

- A journal that survives a power cut at every single byte
- Bytes from strangers: read exactly, or not at all
- Proving who you are on a new connection
- A customer who checks everything themselves

## The parts

`core` stays exactly as the simulator has tested it, except for one new method that shows the history. That's what all the effort was for. The dangerous part is done, and now it gets hands and feet:

| Class | What it does |
|---|---|
| `Setup` | who belongs to the group, their keys, the coins at the start |
| `Journal` | what a machine must never forget |
| `Wire` | messages as bytes and back |
| `Hello` | who is there? |
| `Server` | puts it all together around one `Node` |
| `Client` | somebody with coins |

## Break it: believing the first answer

My first `Client` took over each block that passed all the checks of `History`. Signatures, sums, hashes: all fine. At the end, it looked for the proof.

Then I thought about machine 3 again. It can make up an **empty** block. No transfers, so no signature can be missing. It builds on the last block that the customer knows, so the hash is right as well. The customer accepts it. And from now on, every honest machine seems to lie to them: "block 2 doesn't continue block 1". One wrong answer, and they were lost for good.

The checks were right, but the order was wrong. Blocks without a proof are only a **claim**. So `Client` now works on a trial copy, and keeps it when the proof is there:

```java
public boolean update(int machine) throws IOException {
    long start = System.nanoTime();
    History trial = history;
    Set<Transfer> found = new HashSet<>();
    try {
        Line line = line(machine);
        while (System.nanoTime() - start < MAX_NANOS) {
            Wire.send(line.out(), new Message.Status(Hello.STRANGER, 0, trial.last().height(), ""));
            Block before = trial.last();
            for (int size = line.in().readByte(); size > 0; size--) {
                Message answer = Wire.receive(line.in());
                if (answer instanceof Message.Blocks(List<Block> blocks)) {
                    for (Block block : blocks) {
                        trial = trial.with(block, keys);
                        found.addAll(block.transfers());
                    }
                } else if (answer instanceof Message.Show(Proof proof, _) && isEnd(proof, trial.last())) {
                    boolean isNew = !trial.equals(history);
                    history = trial;
                    proved.addAll(found);
                    return isNew;
                }
            }
            if (trial.last().equals(before)) {
                return false;
            }
        }
        throw new IOException("machine " + machine + " has shown blocks for a minute, and no proof");
    } catch (IOException e) {
        hangUp(machine);
        throw e;
    } catch (IllegalArgumentException e) {
        hangUp(machine);
        throw new IOException("machine " + machine + " lies: " + e.getMessage(), e);
    }
}
```

Here it pays off once more that `History` never changes. The trial copy costs nothing. And if a liar keeps showing blocks without ever showing a proof, it's over after a minute.

The test `aMadeUpHistoryIsNotBelieved` plays this liar. What's left to it? It can say "there's nothing new". So `pay` asks all the machines.

## Step 1: a journal

In F4.4, `Node` said what to remember. Now it has to get to the disk, **before** anything is sent:

```java
package forgequorum.real;

import forgequorum.core.Message;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.List;
import java.util.zip.CRC32C;

/** What this machine must never forget. A machine that forgets what it has said may say the opposite, and that's a lie. */
final class Journal implements AutoCloseable {
    private static final int HEADER = 8;

    private final FileChannel file;
    private final List<Message> before = new ArrayList<>();

    Journal(Path path) throws IOException {
        file = FileChannel.open(path, StandardOpenOption.CREATE, StandardOpenOption.READ, StandardOpenOption.WRITE);
        try {
            load(path);
        } catch (IOException | RuntimeException e) {
            file.close();
            throw e;
        }
    }

    private void load(Path path) throws IOException {
        if (file.tryLock() == null) {
            throw new IOException(path + " is in use: this machine is already running");
        }
        long good = 0;
        for (byte[] batch = batch(good); batch != null; batch = batch(good)) {
            DataInputStream in = new DataInputStream(new ByteArrayInputStream(batch));
            while (in.available() > 0) {
                before.add(Wire.receive(in));
            }
            good += HEADER + batch.length;
        }
        for (long at = good + 1; at < file.size(); at++) {
            if (batch(at) != null) {
                throw new IOException(path + " is damaged at byte " + good + ", and it goes on after that. Don't cut it off: this machine would forget");
            }
        }
        // The last write may have been cut off by a power cut. Nothing of it was ever sent, so it may go.
        file.truncate(good);
        file.position(good);
    }

    List<Message> before() {
        return List.copyOf(before);
    }

    private static int sum(byte[] bytes) {
        CRC32C sum = new CRC32C();
        sum.update(bytes);
        return (int) sum.getValue();
    }

    private byte[] read(long from, int length) throws IOException {
        ByteBuffer buffer = ByteBuffer.allocate(length);
        file.position(from);
        while (buffer.hasRemaining() && file.read(buffer) >= 0) {
            // go on
        }
        return buffer.array();
    }

    /** What was written in one go at this place, or null if it isn't complete and correct. */
    private byte[] batch(long at) throws IOException {
        long left = file.size() - at - HEADER;
        if (left <= 0) {
            return null;
        }
        ByteBuffer header = ByteBuffer.wrap(read(at, HEADER));
        int length = header.getInt();
        int sum = header.getInt();
        if (length <= 0 || length > left) {
            return null;
        }
        byte[] bytes = read(at + HEADER, length);
        return sum(bytes) == sum ? bytes : null;
    }

    /** Comes back only when everything is safely on the disk. */
    void write(List<Message> messages) throws IOException {
        if (messages.isEmpty()) {
            return;
        }
        ByteArrayOutputStream all = new ByteArrayOutputStream();
        for (Message message : messages) {
            Wire.send(new DataOutputStream(all), message);
        }
        ByteBuffer buffer = ByteBuffer.allocate(HEADER + all.size()).putInt(all.size()).putInt(sum(all.toByteArray())).put(all.toByteArray());
        buffer.flip();
        while (buffer.hasRemaining()) {
            file.write(buffer);
        }
        file.force(false);
    }

    @Override
    public void close() throws IOException {
        file.close();
    }
}
```

- **`force`** waits until the data is really on the disk. Without it, it's in the memory of the operating system, and a power cut takes it away.
- **A torn end is normal.** If the power goes during a write, half of it is there. Nothing of it has ever been sent, so it can be cut off.
- **Damage in the middle isn't.** If something is broken and good data follows, this machine would forget a promise. So it doesn't start. Better one machine less than one more liar.
- **A lock** on the file. The same machine started twice would be a liar with the best of intentions, just like `TwoFaces`.

`JournalTest` cuts the file at **every** byte and flips a bit in **every** byte of the first half. It found something as well: when the constructor threw an exception, the file stayed open and locked. An object that was never finished can't be closed by anybody, so the constructor has to do it.

## Step 2: bytes from strangers

```java
package forgequorum.real;

import forgequorum.core.Ballot;
import forgequorum.core.Block;
import forgequorum.core.Message;
import forgequorum.core.Proof;
import forgequorum.core.Transfer;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/** Messages as bytes and back. Whatever isn't exactly a message ends in an IOException, and nothing else. */
final class Wire {
    static final int MAX_BYTES = 1 << 20;
    private static final int MAX_TEXT = 200;
    private static final int MAX_LIST = 1_100;

    private Wire() {}

    private interface Reader<T> {
        T read(DataInputStream in) throws IOException;
    }

    private interface Writer<T> {
        void write(DataOutputStream out, T thing) throws IOException;
    }

    static byte[] bytes(Message message) {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try {
            write(new DataOutputStream(bytes), message);
        } catch (IOException e) {
            throw new UncheckedIOException("memory doesn't fail", e);
        }
        return bytes.toByteArray();
    }

    static Message message(byte[] bytes) throws IOException {
        DataInputStream in = new DataInputStream(new ByteArrayInputStream(bytes));
        try {
            Message message = read(in);
            if (in.available() > 0) {
                throw new IOException("something follows the message");
            }
            return message;
        } catch (IllegalArgumentException e) {
            throw new IOException("not a message", e);
        }
    }

    private static void write(DataOutputStream out, Message message) throws IOException {
        switch (message) {
            case Message.Submit(Transfer transfer) -> {
                out.writeByte(1);
                write(out, transfer);
            }
            case Message.Propose(Block block, String signature, List<Proof> reasons) -> {
                out.writeByte(2);
                write(out, block);
                out.writeUTF(signature);
                writeAll(out, reasons, Wire::write);
            }
            case Message.Cast(Ballot ballot) -> {
                out.writeByte(3);
                write(out, ballot);
            }
            case Message.Show(Proof proof, Optional<Block> block) -> {
                out.writeByte(4);
                write(out, proof);
                writeAll(out, block.stream().toList(), Wire::write);
            }
            case Message.Blocks(List<Block> blocks) -> {
                out.writeByte(5);
                writeAll(out, blocks, Wire::write);
            }
            case Message.Status(int node, int height, int finished, String wanted) -> {
                out.writeByte(6);
                out.writeInt(node);
                out.writeInt(height);
                out.writeInt(finished);
                out.writeUTF(wanted);
            }
        }
    }

    private static Message read(DataInputStream in) throws IOException {
        return switch (in.readByte()) {
            case 1 -> new Message.Submit(transfer(in));
            case 2 -> new Message.Propose(block(in), text(in), readAll(in, MAX_LIST, Wire::proof));
            case 3 -> new Message.Cast(ballot(in));
            case 4 -> new Message.Show(proof(in), readAll(in, 1, Wire::block).stream().findFirst());
            case 5 -> new Message.Blocks(readAll(in, MAX_LIST, Wire::block));
            case 6 -> new Message.Status(in.readInt(), in.readInt(), in.readInt(), text(in));
            default -> throw new IOException("unknown kind of message");
        };
    }

    private static <T> void writeAll(DataOutputStream out, List<T> things, Writer<T> writer) throws IOException {
        out.writeShort(things.size());
        for (T thing : things) {
            writer.write(out, thing);
        }
    }

    /** The list grows with what's really there, and not with what somebody announces. */
    private static <T> List<T> readAll(DataInputStream in, int max, Reader<T> reader) throws IOException {
        int size = in.readUnsignedShort();
        if (size > max) {
            throw new IOException("too many");
        }
        List<T> things = new ArrayList<>();
        for (int i = 0; i < size; i++) {
            things.add(reader.read(in));
        }
        return things;
    }

    private static String text(DataInputStream in) throws IOException {
        String text = in.readUTF();
        if (text.length() > MAX_TEXT) {
            throw new IOException("too long");
        }
        return text;
    }

    private static void write(DataOutputStream out, Transfer transfer) throws IOException {
        out.writeUTF(transfer.from());
        out.writeUTF(transfer.to());
        out.writeLong(transfer.amount());
        out.writeInt(transfer.number());
        out.writeUTF(transfer.signature());
    }

    private static Transfer transfer(DataInputStream in) throws IOException {
        return new Transfer(text(in), text(in), in.readLong(), in.readInt(), text(in));
    }

    /** Without the hash: whoever reads the block computes it. What isn't sent can't be a lie. */
    private static void write(DataOutputStream out, Block block) throws IOException {
        out.writeInt(block.height());
        out.writeUTF(block.parent());
        writeAll(out, block.transfers(), Wire::write);
    }

    private static Block block(DataInputStream in) throws IOException {
        return Block.of(in.readInt(), text(in), readAll(in, MAX_LIST, Wire::transfer));
    }

    private static void write(DataOutputStream out, Ballot ballot) throws IOException {
        out.writeBoolean(ballot.kind() == Ballot.Kind.FINISH);
        out.writeInt(ballot.height());
        out.writeUTF(ballot.hash());
        out.writeInt(ballot.node());
        out.writeUTF(ballot.signature());
    }

    private static Ballot ballot(DataInputStream in) throws IOException {
        Ballot.Kind kind = in.readBoolean() ? Ballot.Kind.FINISH : Ballot.Kind.VOTE;
        return new Ballot(kind, in.readInt(), text(in), in.readInt(), text(in));
    }

    private static void write(DataOutputStream out, Proof proof) throws IOException {
        out.writeBoolean(proof.kind() == Ballot.Kind.FINISH);
        out.writeInt(proof.height());
        out.writeUTF(proof.hash());
        writeAll(out, proof.ballots(), Wire::write);
    }

    private static Proof proof(DataInputStream in) throws IOException {
        Ballot.Kind kind = in.readBoolean() ? Ballot.Kind.FINISH : Ballot.Kind.VOTE;
        return new Proof(kind, in.readInt(), text(in), readAll(in, MAX_LIST, Wire::ballot));
    }

    /** One message on a stream: its length, then its bytes. */
    static void send(DataOutputStream out, Message message) throws IOException {
        byte[] bytes = bytes(message);
        out.writeInt(bytes.length);
        out.write(bytes);
    }

    static Message receive(DataInputStream in) throws IOException {
        int length = in.readInt();
        if (length < 1 || length > MAX_BYTES) {
            throw new IOException("too long");
        }
        return message(in.readNBytes(length));
    }
}
```

You know the rules from emberscope and kilnscript: limits for everything, and only one kind of exception. Two things are new:

- **The hash of a block isn't sent.** The receiver computes it anyway. What isn't sent can't be a lie.
- **Nothing may follow the message.** Otherwise there would be a second message in it that only some programs see.

Why not Java's own `ObjectOutputStream`? Because it builds any class that the sender names. Many break-ins into Java servers started exactly there. Here, there are six kinds of messages, and nothing else can come out.

`WireTest` damages a million messages. Each one is either refused with an `IOException` or read, and then it's written again in the same way.

## Step 3: who is there?

Votes and transfers are signed, so it doesn't matter over which line they come. But "I'm at height 5, what have I missed?" isn't signed, and the answer is much longer than the question. Whoever may ask that in the name of others can bury them in data. So each line begins like this:

```java
package forgequorum.real;

import forgequorum.core.Group;
import forgequorum.core.Keys;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.Socket;
import java.security.SecureRandom;
import java.util.HexFormat;

/** The first words on a new connection: whoever wants to be a machine of the group has to prove it with a signature. */
final class Hello {
    static final int STRANGER = -1;
    private static final SecureRandom RANDOM = new SecureRandom();

    private Hello() {}

    private static String text(String number, int to) {
        return "hello " + number + " to " + Group.name(to);
    }

    /** The one who was called sends a number that was never used before. An old answer is worth nothing. Gives back who's there. */
    static int ask(Socket socket, int me, Group group, Keys keys) throws IOException {
        byte[] bytes = new byte[16];
        RANDOM.nextBytes(bytes);
        String number = HexFormat.of().formatHex(bytes);
        DataOutputStream out = new DataOutputStream(socket.getOutputStream());
        out.writeUTF(number);
        out.flush();
        DataInputStream in = new DataInputStream(socket.getInputStream());
        int who = in.readInt();
        String signature = in.readUTF();
        if (who == STRANGER) {
            return STRANGER;
        }
        if (who < 0 || who >= group.size() || who == me || !keys.isFrom(Group.name(who), text(number, me), signature)) {
            throw new IOException("that isn't one of us");
        }
        return who;
    }

    static void answer(Socket socket, int who, int to, Keys keys) throws IOException {
        String number = new DataInputStream(socket.getInputStream()).readUTF();
        if (!number.matches("[0-9a-f]{32}")) {
            throw new IOException("I don't sign that");
        }
        DataOutputStream out = new DataOutputStream(socket.getOutputStream());
        out.writeInt(who);
        out.writeUTF(who == STRANGER ? "" : keys.sign(text(number, to)));
        out.flush();
    }
}
```

The one who's called sends a random number, and the caller signs it. A recorded answer is worthless the next time, since the number is a new one. And in the signed text is also **for whom** it's meant. Without that, machine 3 could wait until machine 1 calls it, pass on a question that it got from machine 0, and use the answer to introduce itself there as machine 1.

`answer` looks at the number before it signs. You should never sign just anything that a stranger puts in front of you.

What it doesn't do: nothing here is encrypted. Everybody on the way can read who pays whom. In this book, that's public anyway. If it's not for you, lead the lines through TLS or WireGuard.

## Step 4: the server

```java
package forgequorum.real;

import forgequorum.core.Ballot;
import forgequorum.core.Group;
import forgequorum.core.Message;
import forgequorum.core.Node;
import forgequorum.core.Node.Send;
import forgequorum.core.Node.Todo;
import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.file.Path;
import java.security.PrivateKey;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;

/** One machine of the group as a real program. One thread owns the node, and everybody else only leaves messages for it. */
public final class Server implements AutoCloseable {
    private static final long PATIENCE = 500;
    private static final int MAX_STRANGERS = 100;
    private static final int MAX_UNREAD = 200;
    private static final int MAX_BATCH = 1_000;
    private static final int MAX_UNSENT = 2_000;
    private static final int HELLO_MILLIS = 2_000;
    private static final int STRANGER_MILLIS = 30_000;
    private static final int HISTORY = 20;

    /** Everybody may have only so many unread messages here. Whoever sends more has to wait, and nobody else does. */
    private record Letter(int from, Message message, BlockingQueue<List<Message>> answers, Semaphore unread) {}

    private final int me;
    private final Setup setup;
    private final RealKeys keys;
    private final Node node;
    private final Journal journal;
    private final ServerSocket door;
    private final Thread doorkeeper;
    private final BlockingQueue<Letter> inbox = new LinkedBlockingQueue<>();
    private final Map<Integer, BlockingQueue<Message>> outboxes = new HashMap<>();
    private final Map<Integer, Socket> lines = new ConcurrentHashMap<>();
    private final Semaphore strangers = new Semaphore(MAX_STRANGERS);
    private final long start = System.nanoTime();
    private volatile boolean isOpen = true;
    private int told;

    public Server(Setup setup, int me, PrivateKey secret, Path journal) throws IOException {
        this.me = me;
        this.setup = setup;
        this.keys = new RealKeys(setup.id(), secret, setup.keys());
        if (!keys.isFrom(Group.name(me), "me", keys.sign("me"))) {
            throw new IOException("this key doesn't belong to machine " + me);
        }
        this.node = new Node(me, setup.group(), setup.start(), keys, PATIENCE);
        this.journal = new Journal(journal);
        this.door = new ServerSocket();
        this.door.setReuseAddress(true);
        this.door.bind(setup.machines().get(me));
        for (int to = 0; to < setup.machines().size(); to++) {
            if (to != me) {
                int other = to;
                outboxes.put(to, new ArrayBlockingQueue<>(MAX_UNSENT));
                Thread.ofVirtual().start(() -> talkTo(other));
            }
        }
        doorkeeper = Thread.ofVirtual().start(this::letIn);
    }

    /** Runs until it's closed. If the disk fails, it ends with an exception: a machine that can't remember must not speak. */
    public void run() throws IOException, InterruptedException {
        carryOut(node.recall(now(), journal.before()));
        List<Letter> letters = new ArrayList<>();
        while (isOpen) {
            Letter first = inbox.poll(10, TimeUnit.MILLISECONDS);
            letters.clear();
            if (first != null) {
                letters.add(first);
                inbox.drainTo(letters, MAX_BATCH);
            }
            List<Message> remember = new ArrayList<>();
            List<Send> send = new ArrayList<>();
            for (Letter letter : letters) {
                if (letter.from() == Hello.STRANGER && letter.message() instanceof Message.Status status) {
                    letter.answers().offer(node.history(status.finished(), HISTORY));
                } else {
                    Todo todo = node.receive(now(), letter.message());
                    remember.addAll(todo.remember());
                    send.addAll(todo.send());
                }
                letter.unread().release();
            }
            Todo todo = node.tick(now());
            remember.addAll(todo.remember());
            send.addAll(todo.send());
            carryOut(new Todo(remember, send));     // a whole batch with only one wait for the disk
            tell();
        }
        journal.close();
    }

    private long now() {
        return (System.nanoTime() - start) / 1_000_000;
    }

    private void carryOut(Todo todo) throws IOException {
        journal.write(todo.remember());
        for (Send send : todo.send()) {
            // If the other one doesn't read, the message is lost. The node can live with that.
            outboxes.forEach((to, outbox) -> {
                if (send.to() < 0 || send.to() == to) {
                    outbox.offer(send.message());
                }
            });
        }
    }

    private void tell() {
        for (Map.Entry<Integer, List<Ballot>> liar : node.liars().entrySet()) {
            if ((told >> liar.getKey() & 1) == 0) {
                told |= 1 << liar.getKey();
                Ballot one = liar.getValue().getFirst();
                Ballot other = liar.getValue().getLast();
                IO.println("LIAR: " + Group.name(liar.getKey()) + " signed two things about height " + one.height() + ": "
                        + one.kind() + " " + shortly(one.hash()) + " and " + other.kind() + " " + shortly(other.hash()));
            }
        }
    }

    private static String shortly(String hash) {
        return hash.substring(0, Math.min(8, hash.length()));
    }

    private void talkTo(int to) {
        BlockingQueue<Message> outbox = outboxes.get(to);
        while (isOpen) {
            try (Socket socket = new Socket()) {
                socket.connect(setup.machines().get(to), HELLO_MILLIS);
                socket.setTcpNoDelay(true);
                socket.setSoTimeout(HELLO_MILLIS);
                Hello.answer(socket, me, to, keys);
                DataOutputStream out = new DataOutputStream(new BufferedOutputStream(socket.getOutputStream(), 1 << 16));
                while (isOpen) {
                    Message message = outbox.poll(1, TimeUnit.SECONDS);
                    while (message != null) {
                        Wire.send(out, message);
                        message = outbox.poll();
                    }
                    out.flush();
                }
            } catch (IOException e) {
                pause();
            } catch (InterruptedException e) {
                return;
            }
        }
    }

    private static void pause() {
        try {
            Thread.sleep(200);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    private void letIn() {
        while (isOpen) {
            try {
                Socket socket = door.accept();
                Thread.ofVirtual().start(() -> listen(socket));
            } catch (IOException e) {
                pause();
            }
        }
    }

    /** Until it has proved who it is, everybody is a stranger, and there's room for only so many of them. */
    private void listen(Socket socket) {
        boolean isStranger = strangers.tryAcquire();
        try (socket) {
            if (!isStranger) {
                return;
            }
            socket.setSoTimeout(HELLO_MILLIS);
            int from = Hello.ask(socket, me, setup.group(), keys);
            if (from != Hello.STRANGER) {
                strangers.release();
                isStranger = false;
                Socket old = lines.put(from, socket);       // one line for each machine, and the newest counts
                if (old != null) {
                    old.close();
                }
            }
            socket.setSoTimeout(isStranger ? STRANGER_MILLIS : 0);
            readAll(socket, from);
        } catch (IOException e) {
            // They're gone, or they talk nonsense. Either way, that's the end of this connection.
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } finally {
            if (isStranger) {
                strangers.release();
            }
        }
    }

    private void readAll(Socket socket, int from) throws IOException, InterruptedException {
        DataInputStream in = new DataInputStream(new BufferedInputStream(socket.getInputStream(), 1 << 16));
        DataOutputStream out = new DataOutputStream(new BufferedOutputStream(socket.getOutputStream(), 1 << 16));
        Semaphore unread = new Semaphore(MAX_UNREAD);
        BlockingQueue<List<Message>> answers = new ArrayBlockingQueue<>(1);
        while (isOpen) {
            Message message = Wire.receive(in);
            if (!mayAsk(from, message)) {
                throw new IOException("that's not for you to say");
            }
            unread.acquire();
            inbox.add(new Letter(from, message, answers, unread));
            if (from == Hello.STRANGER && message instanceof Message.Status) {
                List<Message> history = answers.take();
                out.writeByte(history.size());
                for (Message each : history) {
                    Wire.send(out, each);
                }
                out.flush();
            }
        }
    }

    /** Strangers may hand in transfers and ask for the history. A machine speaks for itself. */
    private static boolean mayAsk(int from, Message message) {
        return switch (message) {
            case Message.Submit _ -> true;
            case Message.Status status -> status.node() == from;
            default -> from != Hello.STRANGER;
        };
    }

    @Override
    public void close() throws IOException {
        isOpen = false;
        door.close();
        for (Socket line : lines.values()) {
            line.close();
        }
        try {
            doorkeeper.join();      // as long as somebody waits at the door, the port isn't free yet
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
```

- **One thread owns the `Node`.** All others only put letters into its inbox. So there's no lock around the most difficult class, and nothing in it can happen at the same time.
- **First remember, then send.** `carryOut` has two parts, and their order is the most important thing in this file. A whole batch of letters needs only one `force`.
- **When the disk fails, the program ends.** `run` throws the exception on. A machine that can't remember must not speak.
- **Everybody has their own limit.** Each line may have 200 unread letters, and then it has to wait. A chatty stranger only slows down themselves. If another machine doesn't read, its letters are thrown away. The protocol can live with lost messages, that's been tested in thousands of worlds.
- **There's room for only 100 strangers**, and a line counts as a stranger until it has proved something. 150 silent ones are no problem for the group, says the test.

## Step 5: the storm

`storm` lets everybody pay at the same time, wait for the proof, and pay again. All five programs share one computer with four processors:

```text
$ forgequorum storm g 5
277 transfers in 5 s, 55 per second. Half of them took less than 121 ms, 99 of 100 less than 231 ms, the longest 451 ms
```

Now with machine 3 killed:

```text
$ forgequorum storm g 5
89 transfers in 5 s, 17 per second. Half of them took less than 539 ms, 99 of 100 less than 742 ms, the longest 742 ms
```

It gets slower, but it never stops. Every fourth height belongs to the dead machine, and there the others wait for 500 milliseconds until they skip it. That's the price of patience. The three others work as fast as before.

You see that a book kept by four that don't trust each other isn't fast. A single database does thousands of transfers per second. **If you trust whoever runs the database, take the database.** This here is for the case that you can't.

My storm had a mistake at first, too. When I started it twice in a row, some customers hung for ever. At the end of the first storm, a few transfers were still on their way. In the second one, the same people used the same numbers again, and the old transfer was faster. The new one could never go through, and they waited for it. Now `isLost` tells them. Whoever waits for something needs to notice when it can't come any more.

## Step 6: machine 3 changes sides

Now the real thing. Somebody has got into machine 3 and has its key. `Cheat`, from the tests, signs two different votes for each height that's coming:

```text
$ java -cp target/classes:target/test-classes forgequorum.real.Cheat g; forgequorum pay g ada bob 5; forgequorum audit g 0
node 3 has told everybody two stories
ada paid 5 to bob. It's in block 5 or before, proved after 129 ms
up to block 6, every signature and every sum is right:
  ada          95
  bob         105
  cleo        100
  mallory     100
  together    400
```

The payment goes through, and the sum is right. And on the screen of machine 0:

```text
$ java -jar target/forgequorum-1.0.0.jar serve g 0
machine 0 listens on port 7100
LIAR: node 3 signed two things about height 1: VOTE dbc75e57 and VOTE a906b705
```

It has been caught, with two signatures of its own. Nobody else could have made them, so there's no arguing. Now people can take over: shut machine 3 down, and find out how it happened.

```text
$ mvn test
[INFO] Tests run: 6, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 6.789 s -- in forgequorum.real.ServerTest
[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 6.573 s -- in forgequorum.real.WireTest
[INFO] Tests run: 4, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.073 s -- in forgequorum.real.JournalTest
[INFO] Tests run: 8, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.047 s -- in forgequorum.NodeTest
[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.016 s -- in forgequorum.RealKeysTest
[INFO] Tests run: 4, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.009 s -- in forgequorum.HistoryTest
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 4.727 s -- in forgequorum.SimulationTest
[INFO] Tests run: 5, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.052 s -- in forgequorum.LedgerTest
[INFO] Tests run: 34, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## What it promises, and what it doesn't

You now know this program well enough to say exactly what it can do. That belongs into the README of every program of this kind:

- **It's right** as long as at most one of four machines lies, whatever the network does. With two liars, all promises are off.
- **It goes on** as long as three of four work and messages arrive within half a second. A group that's spread over the whole world needs more patience.
- **It doesn't protect keys.** Whoever has Ada's key is Ada.
- **It never forgets.** The journal and the memory only grow. For years, you'd need a snapshot: the coins at one height, signed by three.
- **The group is fixed.** Replacing a machine takes a new `group.txt`, and everybody has to stop for that.

And it's a program for learning, that nobody except us has checked. For other people's money, have experts look at it first.

## Practice

**1.** Kill all four servers with `kill -9` in the middle of a storm, and start them again. What does `audit` say?

:::answer
The sum is right, and all four have the same book after a moment. What was proved to a customer is still there, since three journals contained it before the proof existed.
:::

**2.** Delete the journal of machine 3 and start it. What happens, and why is it dangerous all the same?

:::solution
It gets everything from the others and works along again. But it has forgotten what it promised. If it had just voted at the current height, it can now vote for something else. That's the amnesia from F4.4, and it counts as your one liar. The safe way is to give it a new key, as a new machine in a new `group.txt`.
:::

**3.** A dead leader costs 500 milliseconds every fourth height. How would you save them?

:::solution
For example, wait only 100 milliseconds for a leader who missed its last turn, and 500 again as soon as a block of it has won. That's allowed, because patience only decides **when** somebody skips. The proof in F4.2 says nothing about time, so whatever you do here, the book stays right. Change it, and let the simulator run through ten thousand worlds.
:::

## The files

:::solution src/main/java/forgequorum/app/Main.java
```java
package forgequorum.app;

import forgequorum.core.Transfer;
import forgequorum.real.Client;
import forgequorum.real.Server;
import forgequorum.real.Setup;
import java.io.IOException;
import java.nio.file.Path;
import java.security.GeneralSecurityException;
import java.util.ArrayList;
import java.util.List;
import java.util.TreeMap;

/** The command line. */
public final class Main {
    private static final String HELP = """
            forgequorum setup FOLDER MACHINES PORT COINS NAME...    make the keys and group.txt
            forgequorum serve FOLDER NUMBER                         run one machine
            forgequorum pay FOLDER FROM TO AMOUNT                   give coins to somebody
            forgequorum audit FOLDER MACHINE                        check the whole history of one machine yourself
            forgequorum storm FOLDER SECONDS                        everybody pays everybody, as fast as possible""";

    private Main() {}

    public static void main(String[] args) throws Exception {
        try {
            System.exit(run(args));
        } catch (IOException | GeneralSecurityException | IllegalArgumentException e) {
            System.err.println("forgequorum: " + e.getMessage());
            System.exit(1);
        }
    }

    private static int run(String[] args) throws IOException, GeneralSecurityException, InterruptedException {
        String command = args.length == 0 ? "" : args[0];
        int size = args.length;
        if (command.equals("setup") && size >= 6) {
            List<String> people = List.of(args).subList(5, size);
            Setup.create(Path.of(args[1]), Integer.parseInt(args[2]), Integer.parseInt(args[3]), people, Long.parseLong(args[4]));
            return 0;
        }
        if (command.equals("serve") && size == 3) {
            serve(Path.of(args[1]), Integer.parseInt(args[2]));
            return 0;
        }
        if (command.equals("pay") && size == 5) {
            return pay(Path.of(args[1]), args[2], args[3], Long.parseLong(args[4]));
        }
        if (command.equals("audit") && size == 3) {
            audit(Path.of(args[1]), Integer.parseInt(args[2]));
            return 0;
        }
        if (command.equals("storm") && size == 3) {
            return Storm.run(Path.of(args[1]), Integer.parseInt(args[2]));
        }
        System.err.println(HELP);
        return 2;
    }

    private static void serve(Path folder, int me) throws IOException, GeneralSecurityException, InterruptedException {
        Setup setup = Setup.read(folder);
        if (me < 0 || me >= setup.machines().size()) {
            throw new IOException("there's no machine " + me);
        }
        Path mine = folder.resolve("machine-" + me);
        try (Server server = new Server(setup, me, Setup.secret(Path.of(mine + ".key")), Path.of(mine + ".journal"))) {
            IO.println("machine " + me + " listens on port " + setup.machines().get(me).getPort());
            server.run();
        }
    }

    private static int pay(Path folder, String from, String to, long amount) throws IOException, GeneralSecurityException, InterruptedException {
        Setup setup = Setup.read(folder);
        try (Client client = new Client(setup, Setup.secret(folder.resolve(from + ".key")))) {
            updateAll(client, setup);
            Transfer transfer = client.transfer(from, to, amount);
            if (client.history().ledger().with(transfer).isEmpty()) {
                System.err.println(from + " can't pay " + amount + " to " + to);
                return 1;
            }
            long start = System.nanoTime();
            for (int round = 0; round < 200; round++) {
                if (round % 40 == 0) {
                    client.submit(transfer);
                }
                Thread.sleep(50);
                updateAll(client, setup);
                if (client.isProved(transfer)) {
                    IO.println(from + " paid " + amount + " to " + to + ". It's in block " + client.history().last().height()
                            + " or before, proved after " + (System.nanoTime() - start) / 1_000_000 + " ms");
                    return 0;
                }
                if (client.isLost(transfer)) {
                    System.err.println("another transfer of " + from + " was faster. Look at the history, and then try again");
                    return 1;
                }
            }
        }
        System.err.println("no proof yet. The transfer may still go through: look at the history before you pay again");
        return 3;
    }

    private static void updateAll(Client client, Setup setup) {
        List<String> problems = new ArrayList<>();
        for (int machine = 0; machine < setup.machines().size(); machine++) {
            try {
                client.update(machine);
            } catch (IOException e) {
                problems.add("machine " + machine + ": " + e.getMessage());
            }
        }
        if (problems.size() == setup.machines().size()) {
            System.err.println(problems);
        }
    }

    private static void audit(Path folder, int machine) throws IOException, GeneralSecurityException {
        Setup setup = Setup.read(folder);
        try (Client client = new Client(setup, null)) {
            client.update(machine);
            IO.println("up to block " + client.history().last().height() + ", every signature and every sum is right:");
            new TreeMap<>(client.history().ledger().coins()).forEach((name, coins) -> IO.println("  %-8s %6d".formatted(name, coins)));
            IO.println("  %-8s %6d".formatted("together", client.history().ledger().total()));
        }
    }
}
```
:::

:::solution src/main/java/forgequorum/app/Storm.java
```java
package forgequorum.app;

import forgequorum.core.Transfer;
import forgequorum.real.Client;
import forgequorum.real.Setup;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.GeneralSecurityException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.ThreadLocalRandom;

/** Everybody whose key is in the folder pays somebody one coin, waits for the proof, and pays again. */
final class Storm {
    private Storm() {}

    static int run(Path folder, int seconds) throws IOException, GeneralSecurityException, InterruptedException {
        Setup setup = Setup.read(folder);
        List<String> people = setup.start().coins().keySet().stream().filter(name -> Files.exists(folder.resolve(name + ".key"))).sorted().toList();
        ConcurrentLinkedQueue<Long> times = new ConcurrentLinkedQueue<>();
        ConcurrentLinkedQueue<String> trouble = new ConcurrentLinkedQueue<>();
        long end = System.nanoTime() + seconds * 1_000_000_000L;
        List<Thread> threads = new ArrayList<>();
        for (String me : people) {
            threads.add(Thread.ofVirtual().start(() -> {
                try (Client client = new Client(setup, Setup.secret(folder.resolve(me + ".key")))) {
                    payOnAndOn(client, setup, me, people, end, times);
                } catch (IOException | GeneralSecurityException e) {
                    trouble.add(me + ": " + e.getMessage());
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
            }));
        }
        for (Thread thread : threads) {
            thread.join();
        }
        List<Long> sorted = times.stream().sorted().toList();
        if (sorted.isEmpty()) {
            System.err.println("nothing went through: " + trouble);
            return 1;
        }
        IO.println(sorted.size() + " transfers in " + seconds + " s, " + sorted.size() / seconds + " per second. Half of them took less than "
                + sorted.get(sorted.size() / 2) + " ms, 99 of 100 less than " + sorted.get(sorted.size() * 99 / 100) + " ms, the longest " + sorted.getLast() + " ms");
        trouble.forEach(IO::println);
        return 0;
    }

    private static void payOnAndOn(Client client, Setup setup, String me, List<String> people, long end, ConcurrentLinkedQueue<Long> times)
            throws InterruptedException {
        int machine = ThreadLocalRandom.current().nextInt(setup.machines().size());
        while (System.nanoTime() < end) {
            String to = people.get(ThreadLocalRandom.current().nextInt(people.size()));
            Transfer transfer = client.transfer(me, to, 1);
            if (client.history().ledger().with(transfer).isEmpty()) {
                Thread.sleep(1);        // to myself, or I have nothing: somebody will pay me
                update(client, machine);
                continue;
            }
            long start = System.nanoTime();
            for (int round = 0; !client.isProved(transfer) && !client.isLost(transfer) && System.nanoTime() < end; round++) {
                if (round % 100 == 0) {
                    client.submit(transfer);
                }
                Thread.sleep(10);
                if (!update(client, machine)) {
                    machine = (machine + 1) % setup.machines().size();      // nothing new, so ask somebody else
                }
            }
            if (client.isProved(transfer)) {
                times.add((System.nanoTime() - start) / 1_000_000);
            }
        }
    }

    private static boolean update(Client client, int machine) {
        try {
            return client.update(machine);
        } catch (IOException e) {
            return false;
        }
    }
}
```
:::

:::solution src/main/java/forgequorum/core/Node.java
```java
package forgequorum.core;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;

/**
 * One machine of the group. It has no clock, no network and no disk: it's told what happens, and it answers with what to send.
 * That's why a simulator can run it a million times, and why the same input always gives the same output.
 */
public final class Node {
    /** For whom, or for everybody if it's -1. */
    public record Send(int to, Message message) {}

    /** What to do now, in this order: first write down safely what we must never forget, and only then send. */
    public record Todo(List<Message> remember, List<Send> send) {}

    private static final int EVERYBODY = -1;
    private static final int MAX_WAITING_EACH = 100;
    private static final int MAX_AHEAD = 50;
    private static final int MAX_SHOWN = 20;
    private static final int MAX_REASONS = 1_000;

    private final int me;
    private final Group group;
    private final Keys keys;
    private final long patience;

    /** What everybody agrees on, for ever. */
    private final List<Block> finished = new ArrayList<>(List.of(Block.FIRST));
    private Ledger ledger;

    /** Blocks that were suggested or won, by their hash. */
    private final Map<String, Block> blocks = new HashMap<>(Map.of(Block.FIRST.hash(), Block.FIRST));
    /** For each height: the proof that a block won, and the proof that it may be skipped. */
    private final TreeMap<Integer, Proof> won = new TreeMap<>();
    private final TreeMap<Integer, Proof> skipped = new TreeMap<>();
    private Optional<Proof> lastFinish = Optional.empty();

    /** The first statement of each machine per height and kind. A second one that's different is a lie. */
    private final TreeMap<Integer, Map<String, Ballot>> ballots = new TreeMap<>();
    private final TreeMap<Integer, Message.Propose> proposals = new TreeMap<>();
    private final Map<String, Transfer> waiting = new LinkedHashMap<>();

    private int height = 1;
    private long since;
    private long nextReminder;
    private boolean hasProposed;
    private boolean hasVoted;
    private boolean hasSkipped;

    /** For each machine that has said two things that don't go together: both of them, signed by itself. */
    private final Map<Integer, List<Ballot>> liars = new TreeMap<>();

    private long now;
    private List<Send> out = new ArrayList<>();
    private List<Message> memory = new ArrayList<>();

    /** The patience is how long to wait for a block when there's work to do. */
    public Node(int me, Group group, Ledger start, Keys keys, long patience) {
        this.me = me;
        this.group = group;
        this.ledger = start;
        this.keys = keys;
        this.patience = patience;
        this.nextReminder = patience;
    }

    public List<Block> finished() {
        return List.copyOf(finished);
    }

    public Ledger ledger() {
        return ledger;
    }

    public int height() {
        return height;
    }

    public Map<Integer, List<Ballot>> liars() {
        return Map.copyOf(liars);
    }

    /** For whoever wants to check everything themselves: the finished blocks after this height, and the proof for the last one of all. */
    public List<Message> history(int after, int max) {
        int from = finished.size();
        while (from > 0 && finished.get(from - 1).height() > after) {
            from--;
        }
        List<Message> history = new ArrayList<>(List.of(new Message.Blocks(finished.subList(from, Math.min(finished.size(), from + max)))));
        lastFinish.filter(proof -> proof.hash().equals(finished.getLast().hash()))
                .ifPresent(proof -> history.add(new Message.Show(proof, Optional.empty())));
        return history;
    }

    /** Time goes by. Has to be called often, whether something happens or not. */
    public Todo tick(long time) {
        return act(time, () -> { });
    }

    public Todo receive(long time, Message message) {
        return act(time, () -> {
            switch (message) {
                case Message.Submit(Transfer transfer) -> submit(transfer);
                case Message.Propose propose -> propose(propose);
                case Message.Cast(Ballot ballot) -> count(ballot);
                case Message.Show(Proof proof, var block) -> shown(proof, block);
                case Message.Blocks(List<Block> found) -> found.forEach(this::found);
                case Message.Status status -> help(status);
            }
        });
    }

    /** After a crash: everything that we've ever written down. */
    public Todo recall(long time, List<Message> memories) {
        return act(time, () -> {
            for (Message message : memories) {
                switch (message) {
                    case Message.Cast(Ballot mine) -> ballots.computeIfAbsent(mine.height(), _ -> new HashMap<>()).put(slot(mine), mine);
                    case Message.Propose propose -> {
                        proposals.put(propose.block().height(), propose);
                        blocks.put(propose.block().hash(), propose.block());
                    }
                    case Message.Show(Proof proof, var block) -> shown(proof, block);
                    case Message.Blocks(List<Block> known) -> known.forEach(block -> blocks.put(block.hash(), block));
                    default -> throw new IllegalArgumentException("nobody writes this down");
                }
            }
            enter(height);
        });
    }

    private Todo act(long time, Runnable what) {
        now = time;
        out = new ArrayList<>();
        memory = new ArrayList<>();
        what.run();
        goOn();
        return new Todo(memory, out);
    }

    private void tellAll(Message message) {
        out.add(new Send(EVERYBODY, message));
    }

    private void submit(Transfer transfer) {
        String key = transfer.from() + " " + transfer.number();
        int done = ledger.numbers().getOrDefault(transfer.from(), 0);
        boolean isInReach = transfer.number() > done && transfer.number() <= done + MAX_WAITING_EACH;
        if (isInReach && ledger.coins().containsKey(transfer.from()) && !waiting.containsKey(key) && transfer.isGenuine(keys)) {
            waiting.put(key, transfer);
        }
    }

    private boolean isInteresting(int about) {
        return about > finished.getLast().height() && about < height + MAX_AHEAD;
    }

    private void propose(Message.Propose propose) {
        Block block = propose.block();
        propose.reasons().forEach(reason -> shown(reason, Optional.empty()));
        if (isInteresting(block.height()) && !proposals.containsKey(block.height())
                && keys.isFrom(Group.name(group.leader(block.height())), "propose " + block.hash(), propose.signature())) {
            proposals.put(block.height(), propose);
        }
    }

    private static String slot(Ballot ballot) {
        return ballot.kind() + (ballot.hash().equals(Ballot.SKIP) ? " skip " : " block ") + ballot.node();
    }

    private void count(Ballot ballot) {
        if (!isInteresting(ballot.height()) || ballot.node() < 0 || ballot.node() >= group.size() || !ballot.isGenuine(keys)) {
            return;
        }
        // One vote for a block, one for skipping, and one to finish. An honest machine never needs more.
        Map<String, Ballot> here = ballots.computeIfAbsent(ballot.height(), _ -> new HashMap<>());
        Ballot before = here.putIfAbsent(slot(ballot), ballot);
        if (before != null && !before.hash().equals(ballot.hash())) {
            liars.putIfAbsent(ballot.node(), List.of(before, ballot));
        }
        Ballot skip = here.get("VOTE skip " + ballot.node());
        Ballot finish = here.get("FINISH block " + ballot.node());
        if (skip != null && finish != null) {
            liars.putIfAbsent(ballot.node(), List.of(skip, finish));
        }
        List<Ballot> same = here.values().stream().filter(each -> each.kind() == ballot.kind() && each.hash().equals(ballot.hash())).toList();
        if (same.size() >= group.majority()) {
            accept(new Proof(ballot.kind(), ballot.height(), ballot.hash(), same));
        }
    }

    private void shown(Proof proof, Optional<Block> block) {
        if (proof.height() > finished.getLast().height() && proof.isValid(group, keys)) {
            block.filter(it -> it.hash().equals(proof.hash())).ifPresent(it -> blocks.put(it.hash(), it));
            accept(proof);
        }
    }

    /** Only what we've asked for. Then we know at once what to ask for next: the one before it. */
    private void found(Block block) {
        if (block.hash().equals(wanted())) {
            blocks.put(block.hash(), block);
            memory.add(new Message.Blocks(List.of(block)));
        }
    }

    private void accept(Proof proof) {
        if (proof.kind() == Ballot.Kind.FINISH) {
            if (lastFinish.isEmpty() || lastFinish.get().height() < proof.height()) {
                lastFinish = Optional.of(proof);
            }
        } else if (proof.hash().equals(Ballot.SKIP)) {
            skipped.putIfAbsent(proof.height(), proof);
        } else {
            won.putIfAbsent(proof.height(), proof);
        }
    }

    /** Does whatever is possible now, until nothing changes any more. */
    private void goOn() {
        do {
            finish();
            suggest();
            vote();
        } while (nextHeight());
        if (!hasWork()) {
            since = now;
        }
        if (now >= since + patience && !hasSkipped) {
            hasSkipped = true;
            cast(Ballot.Kind.VOTE, Ballot.SKIP);
        }
        if (now >= nextReminder) {
            nextReminder = now + patience;
            remind();
        }
    }

    /** Something to add, something that isn't finished yet, or somebody else who has begun. Without work, nobody gets impatient. */
    private boolean hasWork() {
        return waiting.values().stream().anyMatch(transfer -> ledger.with(transfer).isPresent())
                || !won.isEmpty() && won.lastKey() > finished.getLast().height() || ballots.containsKey(height);
    }

    private void cast(Ballot.Kind kind, String hash) {
        Ballot ballot = Ballot.signed(kind, height, hash, me, keys);
        memory.add(new Message.Cast(ballot));
        tellAll(new Message.Cast(ballot));
        count(ballot);
    }

    /** With a decision about this height, we go to the next one. */
    private boolean nextHeight() {
        Proof block = won.get(height);
        Proof decided = block != null && blocks.containsKey(block.hash()) ? block : skipped.get(height);
        if (decided == null) {
            return false;
        }
        show(EVERYBODY, decided);
        memory.add(new Message.Show(decided, Optional.ofNullable(blocks.get(decided.hash()))));
        if (decided == block && !hasSkipped) {
            cast(Ballot.Kind.FINISH, block.hash());
        }
        enter(height + 1);
        return true;
    }

    private void enter(int next) {
        height = next;
        since = now;
        // After a crash, we may have said something about this height before.
        hasProposed = proposals.containsKey(next) && group.leader(next) == me;
        Map<String, Ballot> said = ballots.getOrDefault(next, Map.of());
        hasVoted = said.containsKey("VOTE block " + me);
        hasSkipped = said.containsKey("VOTE skip " + me);
    }

    private void show(int to, Proof proof) {
        out.add(new Send(to, new Message.Show(proof, Optional.ofNullable(blocks.get(proof.hash())))));
    }

    /** The newest block that has won, below this height. Everything between it and us has been skipped. */
    private Block parent() {
        for (int below = height - 1; below > finished.getLast().height(); below--) {
            Proof proof = won.get(below);
            if (proof != null && blocks.containsKey(proof.hash())) {
                return blocks.get(proof.hash());
            }
        }
        return finished.getLast();
    }

    /** What everybody would have after this block. Empty if it doesn't lead back to what's finished. */
    private Optional<Ledger> ledgerAfter(Block block) {
        if (block.height() <= finished.getLast().height()) {
            return block.equals(finished.getLast()) ? Optional.of(ledger) : Optional.empty();
        }
        return Optional.ofNullable(blocks.get(block.parent())).flatMap(this::ledgerAfter).flatMap(before -> before.withAll(block.transfers()));
    }

    private void suggest() {
        if (hasProposed || group.leader(height) != me || !hasWork()) {
            return;
        }
        Block parent = parent();
        Optional<Ledger> known = ledgerAfter(parent);
        if (known.isEmpty()) {
            return;         // a block has won, but we've never seen one of those before it
        }
        Ledger after = known.get();
        List<Transfer> chosen = new ArrayList<>();
        for (Transfer transfer : waiting.values()) {
            Optional<Ledger> next = after.with(transfer);
            if (next.isPresent() && chosen.size() < Block.MAX_TRANSFERS) {
                chosen.add(transfer);
                after = next.get();
            }
        }
        if (chosen.isEmpty() && now < since + patience / 4) {
            return;         // an empty block only helps to finish the one before it, and mostly that happens by itself
        }
        hasProposed = true;
        Block block = Block.of(height, parent.hash(), chosen);
        Message.Propose propose = new Message.Propose(block, keys.sign("propose " + block.hash()), reasons(parent));
        proposals.putIfAbsent(height, propose);
        memory.add(propose);
        tellAll(propose);
    }

    private List<Proof> reasons(Block parent) {
        List<Proof> reasons = new ArrayList<>(skipped.subMap(Math.max(parent.height() + 1, height - MAX_REASONS), height).values());
        Optional.ofNullable(won.get(parent.height())).ifPresent(reasons::add);
        return reasons;
    }

    /** One vote per height, and only for a block that we'd have accepted as our own. */
    private void vote() {
        Message.Propose propose = proposals.get(height);
        if (hasVoted || propose == null || !isGood(propose.block())) {
            return;
        }
        hasVoted = true;
        blocks.put(propose.block().hash(), propose.block());
        memory.add(propose);
        cast(Ballot.Kind.VOTE, propose.block().hash());
    }

    private boolean isGood(Block block) {
        Block parent = blocks.get(block.parent());
        if (parent == null || !hasWon(parent) || parent.height() >= block.height()) {
            return false;
        }
        for (int between = parent.height() + 1; between < block.height(); between++) {
            if (!skipped.containsKey(between)) {
                return false;
            }
        }
        return block.transfers().stream().allMatch(transfer -> transfer.isGenuine(keys))
                && ledgerAfter(parent).flatMap(before -> before.withAll(block.transfers())).isPresent();
    }

    private boolean hasWon(Block block) {
        Proof proof = won.get(block.height());
        return block.equals(finished.getLast()) || proof != null && proof.hash().equals(block.hash());
    }

    /** A finished block finishes all the blocks before it. */
    private void finish() {
        if (lastFinish.isEmpty() || lastFinish.get().height() <= finished.getLast().height()) {
            return;
        }
        List<Block> path = new ArrayList<>();
        Block block = blocks.get(lastFinish.get().hash());
        while (block != null && block.height() > finished.getLast().height()) {
            path.addFirst(block);
            block = blocks.get(block.parent());
        }
        if (block == null) {
            return;         // we don't know all of them yet
        }
        if (!block.equals(finished.getLast())) {
            throw new IllegalStateException("two different blocks are finished at height " + finished.getLast().height());
        }
        memory.add(new Message.Show(lastFinish.get(), Optional.ofNullable(blocks.get(lastFinish.get().hash()))));
        for (Block next : path) {
            ledger = ledger.withAll(next.transfers()).orElseThrow();
            finished.add(next);
            next.transfers().forEach(transfer -> waiting.remove(transfer.from() + " " + transfer.number()));
        }
        if (height <= finished.getLast().height()) {
            enter(finished.getLast().height() + 1);     // the others were faster
        }
        forget(finished.getLast().height());
    }

    private void forget(int upTo) {
        waiting.values().removeIf(transfer -> ledger.numbers().getOrDefault(transfer.from(), 0) >= transfer.number());
        ballots.headMap(upTo, true).clear();
        proposals.headMap(upTo, true).clear();
    }

    /** Messages get lost. So from time to time, we repeat what we've said about this height, and ask what we've missed. */
    private void remind() {
        tellAll(new Message.Status(me, height, finished.getLast().height(), wanted()));
        Message.Propose propose = proposals.get(height);
        if (propose != null) {
            tellAll(propose);
        }
        ballots.tailMap(finished.getLast().height(), false).values().stream().flatMap(here -> here.values().stream())
                .filter(ballot -> ballot.node() == me).sorted(Comparator.comparingInt(Ballot::height))
                .forEach(ballot -> tellAll(new Message.Cast(ballot)));
    }

    /** A block that we need and don't know: the finished one, or the one that our leader builds on, and then back from parent to parent, until there's one that we don't know. */
    private String wanted() {
        List<String> needed = new ArrayList<>(List.of(parent().hash()));
        Optional.ofNullable(proposals.get(height)).ifPresent(propose -> needed.addFirst(propose.block().parent()));
        lastFinish.ifPresent(proof -> needed.addFirst(proof.hash()));
        for (String hash : needed) {
            while (blocks.containsKey(hash) && blocks.get(hash).height() > finished.getLast().height()) {
                hash = blocks.get(hash).parent();
            }
            if (!blocks.containsKey(hash)) {
                return hash;
            }
        }
        return "";
    }

    /** What the other one asked for, with some of the blocks before it, and what was decided since. */
    private void help(Message.Status status) {
        int to = status.node();
        if (to < 0 || to >= group.size() || to == me) {
            return;
        }
        Block block = blocks.get(status.wanted());
        List<Block> path = new ArrayList<>();
        while (path.size() < MAX_SHOWN && block != null && block.height() > status.finished()) {
            path.add(block);
            block = blocks.get(block.parent());
        }
        if (!path.isEmpty()) {
            out.add(new Send(to, new Message.Blocks(path)));
        }
        for (int each = Math.max(1, status.height()); each < height && each < status.height() + MAX_SHOWN; each++) {
            if (won.containsKey(each)) {
                show(to, won.get(each));
            }
            if (skipped.containsKey(each)) {
                show(to, skipped.get(each));
            }
        }
        lastFinish.filter(proof -> proof.height() > status.finished()).ifPresent(proof -> show(to, proof));
    }
}
```
:::

:::solution src/main/java/forgequorum/real/Client.java
```java
package forgequorum.real;

import forgequorum.core.Ballot;
import forgequorum.core.Block;
import forgequorum.core.History;
import forgequorum.core.Message;
import forgequorum.core.Proof;
import forgequorum.core.Transfer;
import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.Socket;
import java.security.PrivateKey;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Somebody with coins. It believes no single machine: it checks the whole history itself, and the proof at its end. */
public final class Client implements AutoCloseable {
    private static final int MILLIS = 2_000;
    private static final long MAX_NANOS = 60_000_000_000L;

    private record Line(Socket socket, DataInputStream in, DataOutputStream out) {}

    private final Setup setup;
    private final RealKeys keys;
    private History history;
    private final Map<Integer, Line> lines = new HashMap<>();
    private final Set<Transfer> proved = new HashSet<>();

    public Client(Setup setup, PrivateKey secret) {
        this.setup = setup;
        this.keys = new RealKeys(setup.id(), secret, setup.keys());
        this.history = History.start(setup.start());
    }

    public History history() {
        return history;
    }

    private Line line(int machine) throws IOException {
        Line line = lines.get(machine);
        if (line == null) {
            Socket socket = new Socket();
            try {
                socket.connect(setup.machines().get(machine), MILLIS);
                socket.setSoTimeout(MILLIS);
                socket.setTcpNoDelay(true);
                Hello.answer(socket, Hello.STRANGER, machine, keys);
            } catch (IOException e) {
                socket.close();
                throw e;
            }
            line = new Line(socket, new DataInputStream(new BufferedInputStream(socket.getInputStream())), new DataOutputStream(socket.getOutputStream()));
            lines.put(machine, line);
        }
        return line;
    }

    private void hangUp(int machine) {
        Line line = lines.remove(machine);
        if (line != null) {
            try {
                line.socket().close();
            } catch (IOException e) {
                // it's gone anyway
            }
        }
    }

    /** Tells every machine. The ones that lie or sleep don't matter, as long as there aren't too many. */
    public void submit(Transfer transfer) {
        for (int machine = 0; machine < setup.machines().size(); machine++) {
            try {
                Wire.send(line(machine).out(), new Message.Submit(transfer));
            } catch (IOException e) {
                hangUp(machine);
            }
        }
    }

    public Transfer transfer(String from, String to, long amount) {
        int number = history.ledger().numbers().getOrDefault(from, 0) + 1;
        return Transfer.signed(from, to, amount, number, keys);
    }

    public boolean isProved(Transfer transfer) {
        return proved.contains(transfer);
    }

    /** True if another transfer took this number, for example one that we sent before a crash. This one never goes through then. */
    public boolean isLost(Transfer transfer) {
        return !isProved(transfer) && history.ledger().numbers().getOrDefault(transfer.from(), 0) >= transfer.number();
    }

    /**
     * Asks one machine for everything that's new, and checks it. We keep it only if there's a proof for its end.
     * So a liar can do one thing: hide what's newest. False if we've learned nothing. Throws if something was wrong.
     */
    public boolean update(int machine) throws IOException {
        long start = System.nanoTime();
        History trial = history;
        Set<Transfer> found = new HashSet<>();
        try {
            Line line = line(machine);
            while (System.nanoTime() - start < MAX_NANOS) {
                Wire.send(line.out(), new Message.Status(Hello.STRANGER, 0, trial.last().height(), ""));
                Block before = trial.last();
                for (int size = line.in().readByte(); size > 0; size--) {
                    Message answer = Wire.receive(line.in());
                    if (answer instanceof Message.Blocks(List<Block> blocks)) {
                        for (Block block : blocks) {
                            trial = trial.with(block, keys);
                            found.addAll(block.transfers());
                        }
                    } else if (answer instanceof Message.Show(Proof proof, _) && isEnd(proof, trial.last())) {
                        boolean isNew = !trial.equals(history);
                        history = trial;
                        proved.addAll(found);
                        return isNew;
                    }
                }
                if (trial.last().equals(before)) {
                    return false;
                }
            }
            throw new IOException("machine " + machine + " has shown blocks for a minute, and no proof");
        } catch (IOException e) {
            hangUp(machine);
            throw e;
        } catch (IllegalArgumentException e) {
            hangUp(machine);
            throw new IOException("machine " + machine + " lies: " + e.getMessage(), e);
        }
    }

    /** The answer may be shorter than the history, so a proof for a later block is fine. It's just not the one that we need yet. */
    private boolean isEnd(Proof proof, Block last) {
        if (proof.kind() != Ballot.Kind.FINISH || !proof.hash().equals(last.hash())) {
            return false;
        }
        if (!proof.isValid(setup.group(), keys)) {
            throw new IllegalArgumentException("the proof for block " + proof.height() + " isn't one");
        }
        return true;
    }

    @Override
    public void close() {
        List.copyOf(lines.keySet()).forEach(this::hangUp);
    }
}
```
:::

:::solution src/main/java/forgequorum/real/Hello.java
```java
package forgequorum.real;

import forgequorum.core.Group;
import forgequorum.core.Keys;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.Socket;
import java.security.SecureRandom;
import java.util.HexFormat;

/** The first words on a new connection: whoever wants to be a machine of the group has to prove it with a signature. */
final class Hello {
    static final int STRANGER = -1;
    private static final SecureRandom RANDOM = new SecureRandom();

    private Hello() {}

    private static String text(String number, int to) {
        return "hello " + number + " to " + Group.name(to);
    }

    /** The one who was called sends a number that was never used before. An old answer is worth nothing. Gives back who's there. */
    static int ask(Socket socket, int me, Group group, Keys keys) throws IOException {
        byte[] bytes = new byte[16];
        RANDOM.nextBytes(bytes);
        String number = HexFormat.of().formatHex(bytes);
        DataOutputStream out = new DataOutputStream(socket.getOutputStream());
        out.writeUTF(number);
        out.flush();
        DataInputStream in = new DataInputStream(socket.getInputStream());
        int who = in.readInt();
        String signature = in.readUTF();
        if (who == STRANGER) {
            return STRANGER;
        }
        if (who < 0 || who >= group.size() || who == me || !keys.isFrom(Group.name(who), text(number, me), signature)) {
            throw new IOException("that isn't one of us");
        }
        return who;
    }

    static void answer(Socket socket, int who, int to, Keys keys) throws IOException {
        String number = new DataInputStream(socket.getInputStream()).readUTF();
        if (!number.matches("[0-9a-f]{32}")) {
            throw new IOException("I don't sign that");
        }
        DataOutputStream out = new DataOutputStream(socket.getOutputStream());
        out.writeInt(who);
        out.writeUTF(who == STRANGER ? "" : keys.sign(text(number, to)));
        out.flush();
    }
}
```
:::

:::solution src/main/java/forgequorum/real/Journal.java
```java
package forgequorum.real;

import forgequorum.core.Message;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.List;
import java.util.zip.CRC32C;

/** What this machine must never forget. A machine that forgets what it has said may say the opposite, and that's a lie. */
final class Journal implements AutoCloseable {
    private static final int HEADER = 8;

    private final FileChannel file;
    private final List<Message> before = new ArrayList<>();

    Journal(Path path) throws IOException {
        file = FileChannel.open(path, StandardOpenOption.CREATE, StandardOpenOption.READ, StandardOpenOption.WRITE);
        try {
            load(path);
        } catch (IOException | RuntimeException e) {
            file.close();
            throw e;
        }
    }

    private void load(Path path) throws IOException {
        if (file.tryLock() == null) {
            throw new IOException(path + " is in use: this machine is already running");
        }
        long good = 0;
        for (byte[] batch = batch(good); batch != null; batch = batch(good)) {
            DataInputStream in = new DataInputStream(new ByteArrayInputStream(batch));
            while (in.available() > 0) {
                before.add(Wire.receive(in));
            }
            good += HEADER + batch.length;
        }
        for (long at = good + 1; at < file.size(); at++) {
            if (batch(at) != null) {
                throw new IOException(path + " is damaged at byte " + good + ", and it goes on after that. Don't cut it off: this machine would forget");
            }
        }
        // The last write may have been cut off by a power cut. Nothing of it was ever sent, so it may go.
        file.truncate(good);
        file.position(good);
    }

    List<Message> before() {
        return List.copyOf(before);
    }

    private static int sum(byte[] bytes) {
        CRC32C sum = new CRC32C();
        sum.update(bytes);
        return (int) sum.getValue();
    }

    private byte[] read(long from, int length) throws IOException {
        ByteBuffer buffer = ByteBuffer.allocate(length);
        file.position(from);
        while (buffer.hasRemaining() && file.read(buffer) >= 0) {
            // go on
        }
        return buffer.array();
    }

    /** What was written in one go at this place, or null if it isn't complete and correct. */
    private byte[] batch(long at) throws IOException {
        long left = file.size() - at - HEADER;
        if (left <= 0) {
            return null;
        }
        ByteBuffer header = ByteBuffer.wrap(read(at, HEADER));
        int length = header.getInt();
        int sum = header.getInt();
        if (length <= 0 || length > left) {
            return null;
        }
        byte[] bytes = read(at + HEADER, length);
        return sum(bytes) == sum ? bytes : null;
    }

    /** Comes back only when everything is safely on the disk. */
    void write(List<Message> messages) throws IOException {
        if (messages.isEmpty()) {
            return;
        }
        ByteArrayOutputStream all = new ByteArrayOutputStream();
        for (Message message : messages) {
            Wire.send(new DataOutputStream(all), message);
        }
        ByteBuffer buffer = ByteBuffer.allocate(HEADER + all.size()).putInt(all.size()).putInt(sum(all.toByteArray())).put(all.toByteArray());
        buffer.flip();
        while (buffer.hasRemaining()) {
            file.write(buffer);
        }
        file.force(false);
    }

    @Override
    public void close() throws IOException {
        file.close();
    }
}
```
:::

:::solution src/main/java/forgequorum/real/Server.java
```java
package forgequorum.real;

import forgequorum.core.Ballot;
import forgequorum.core.Group;
import forgequorum.core.Message;
import forgequorum.core.Node;
import forgequorum.core.Node.Send;
import forgequorum.core.Node.Todo;
import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.file.Path;
import java.security.PrivateKey;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;

/** One machine of the group as a real program. One thread owns the node, and everybody else only leaves messages for it. */
public final class Server implements AutoCloseable {
    private static final long PATIENCE = 500;
    private static final int MAX_STRANGERS = 100;
    private static final int MAX_UNREAD = 200;
    private static final int MAX_BATCH = 1_000;
    private static final int MAX_UNSENT = 2_000;
    private static final int HELLO_MILLIS = 2_000;
    private static final int STRANGER_MILLIS = 30_000;
    private static final int HISTORY = 20;

    /** Everybody may have only so many unread messages here. Whoever sends more has to wait, and nobody else does. */
    private record Letter(int from, Message message, BlockingQueue<List<Message>> answers, Semaphore unread) {}

    private final int me;
    private final Setup setup;
    private final RealKeys keys;
    private final Node node;
    private final Journal journal;
    private final ServerSocket door;
    private final Thread doorkeeper;
    private final BlockingQueue<Letter> inbox = new LinkedBlockingQueue<>();
    private final Map<Integer, BlockingQueue<Message>> outboxes = new HashMap<>();
    private final Map<Integer, Socket> lines = new ConcurrentHashMap<>();
    private final Semaphore strangers = new Semaphore(MAX_STRANGERS);
    private final long start = System.nanoTime();
    private volatile boolean isOpen = true;
    private int told;

    public Server(Setup setup, int me, PrivateKey secret, Path journal) throws IOException {
        this.me = me;
        this.setup = setup;
        this.keys = new RealKeys(setup.id(), secret, setup.keys());
        if (!keys.isFrom(Group.name(me), "me", keys.sign("me"))) {
            throw new IOException("this key doesn't belong to machine " + me);
        }
        this.node = new Node(me, setup.group(), setup.start(), keys, PATIENCE);
        this.journal = new Journal(journal);
        this.door = new ServerSocket();
        this.door.setReuseAddress(true);
        this.door.bind(setup.machines().get(me));
        for (int to = 0; to < setup.machines().size(); to++) {
            if (to != me) {
                int other = to;
                outboxes.put(to, new ArrayBlockingQueue<>(MAX_UNSENT));
                Thread.ofVirtual().start(() -> talkTo(other));
            }
        }
        doorkeeper = Thread.ofVirtual().start(this::letIn);
    }

    /** Runs until it's closed. If the disk fails, it ends with an exception: a machine that can't remember must not speak. */
    public void run() throws IOException, InterruptedException {
        carryOut(node.recall(now(), journal.before()));
        List<Letter> letters = new ArrayList<>();
        while (isOpen) {
            Letter first = inbox.poll(10, TimeUnit.MILLISECONDS);
            letters.clear();
            if (first != null) {
                letters.add(first);
                inbox.drainTo(letters, MAX_BATCH);
            }
            List<Message> remember = new ArrayList<>();
            List<Send> send = new ArrayList<>();
            for (Letter letter : letters) {
                if (letter.from() == Hello.STRANGER && letter.message() instanceof Message.Status status) {
                    letter.answers().offer(node.history(status.finished(), HISTORY));
                } else {
                    Todo todo = node.receive(now(), letter.message());
                    remember.addAll(todo.remember());
                    send.addAll(todo.send());
                }
                letter.unread().release();
            }
            Todo todo = node.tick(now());
            remember.addAll(todo.remember());
            send.addAll(todo.send());
            carryOut(new Todo(remember, send));     // a whole batch with only one wait for the disk
            tell();
        }
        journal.close();
    }

    private long now() {
        return (System.nanoTime() - start) / 1_000_000;
    }

    private void carryOut(Todo todo) throws IOException {
        journal.write(todo.remember());
        for (Send send : todo.send()) {
            // If the other one doesn't read, the message is lost. The node can live with that.
            outboxes.forEach((to, outbox) -> {
                if (send.to() < 0 || send.to() == to) {
                    outbox.offer(send.message());
                }
            });
        }
    }

    private void tell() {
        for (Map.Entry<Integer, List<Ballot>> liar : node.liars().entrySet()) {
            if ((told >> liar.getKey() & 1) == 0) {
                told |= 1 << liar.getKey();
                Ballot one = liar.getValue().getFirst();
                Ballot other = liar.getValue().getLast();
                IO.println("LIAR: " + Group.name(liar.getKey()) + " signed two things about height " + one.height() + ": "
                        + one.kind() + " " + shortly(one.hash()) + " and " + other.kind() + " " + shortly(other.hash()));
            }
        }
    }

    private static String shortly(String hash) {
        return hash.substring(0, Math.min(8, hash.length()));
    }

    private void talkTo(int to) {
        BlockingQueue<Message> outbox = outboxes.get(to);
        while (isOpen) {
            try (Socket socket = new Socket()) {
                socket.connect(setup.machines().get(to), HELLO_MILLIS);
                socket.setTcpNoDelay(true);
                socket.setSoTimeout(HELLO_MILLIS);
                Hello.answer(socket, me, to, keys);
                DataOutputStream out = new DataOutputStream(new BufferedOutputStream(socket.getOutputStream(), 1 << 16));
                while (isOpen) {
                    Message message = outbox.poll(1, TimeUnit.SECONDS);
                    while (message != null) {
                        Wire.send(out, message);
                        message = outbox.poll();
                    }
                    out.flush();
                }
            } catch (IOException e) {
                pause();
            } catch (InterruptedException e) {
                return;
            }
        }
    }

    private static void pause() {
        try {
            Thread.sleep(200);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    private void letIn() {
        while (isOpen) {
            try {
                Socket socket = door.accept();
                Thread.ofVirtual().start(() -> listen(socket));
            } catch (IOException e) {
                pause();
            }
        }
    }

    /** Until it has proved who it is, everybody is a stranger, and there's room for only so many of them. */
    private void listen(Socket socket) {
        boolean isStranger = strangers.tryAcquire();
        try (socket) {
            if (!isStranger) {
                return;
            }
            socket.setSoTimeout(HELLO_MILLIS);
            int from = Hello.ask(socket, me, setup.group(), keys);
            if (from != Hello.STRANGER) {
                strangers.release();
                isStranger = false;
                Socket old = lines.put(from, socket);       // one line for each machine, and the newest counts
                if (old != null) {
                    old.close();
                }
            }
            socket.setSoTimeout(isStranger ? STRANGER_MILLIS : 0);
            readAll(socket, from);
        } catch (IOException e) {
            // They're gone, or they talk nonsense. Either way, that's the end of this connection.
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } finally {
            if (isStranger) {
                strangers.release();
            }
        }
    }

    private void readAll(Socket socket, int from) throws IOException, InterruptedException {
        DataInputStream in = new DataInputStream(new BufferedInputStream(socket.getInputStream(), 1 << 16));
        DataOutputStream out = new DataOutputStream(new BufferedOutputStream(socket.getOutputStream(), 1 << 16));
        Semaphore unread = new Semaphore(MAX_UNREAD);
        BlockingQueue<List<Message>> answers = new ArrayBlockingQueue<>(1);
        while (isOpen) {
            Message message = Wire.receive(in);
            if (!mayAsk(from, message)) {
                throw new IOException("that's not for you to say");
            }
            unread.acquire();
            inbox.add(new Letter(from, message, answers, unread));
            if (from == Hello.STRANGER && message instanceof Message.Status) {
                List<Message> history = answers.take();
                out.writeByte(history.size());
                for (Message each : history) {
                    Wire.send(out, each);
                }
                out.flush();
            }
        }
    }

    /** Strangers may hand in transfers and ask for the history. A machine speaks for itself. */
    private static boolean mayAsk(int from, Message message) {
        return switch (message) {
            case Message.Submit _ -> true;
            case Message.Status status -> status.node() == from;
            default -> from != Hello.STRANGER;
        };
    }

    @Override
    public void close() throws IOException {
        isOpen = false;
        door.close();
        for (Socket line : lines.values()) {
            line.close();
        }
        try {
            doorkeeper.join();      // as long as somebody waits at the door, the port isn't free yet
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
```
:::

:::solution src/main/java/forgequorum/real/Setup.java
```java
package forgequorum.real;

import forgequorum.core.Group;
import forgequorum.core.Ledger;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.PosixFilePermissions;
import java.security.GeneralSecurityException;
import java.security.KeyFactory;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.spec.PKCS8EncodedKeySpec;
import java.security.spec.X509EncodedKeySpec;
import java.util.ArrayList;
import java.util.Base64;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/** What everybody has to know before the start: who belongs to the group, their public keys, and who has how much. */
public record Setup(String id, List<InetSocketAddress> machines, Ledger start, Map<String, PublicKey> keys) {
    public Group group() {
        return new Group(machines.size());
    }

    /** Writes group.txt, which everybody may read, and one secret file for each machine and person. */
    public static void create(Path folder, int machines, int port, List<String> people, long coins) throws IOException, GeneralSecurityException {
        Files.createDirectories(folder);
        List<String> lines = new ArrayList<>(List.of("group " + UUID.randomUUID()));
        for (int i = 0; i < machines; i++) {
            lines.add("machine 127.0.0.1 " + (port + i) + " " + newKey(folder.resolve("machine-" + i + ".key")));
        }
        for (String person : people) {
            lines.add("person " + person + " " + coins + " " + newKey(folder.resolve(person + ".key")));
        }
        Files.write(folder.resolve("group.txt"), lines, StandardOpenOption.CREATE_NEW);
    }

    private static String newKey(Path file) throws IOException, GeneralSecurityException {
        KeyPair pair = KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
        // The file is born secret. First writing it and then locking it would leave a moment for others.
        Files.createFile(file, PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------")));
        Files.writeString(file, Base64.getEncoder().encodeToString(pair.getPrivate().getEncoded()));
        return Base64.getEncoder().encodeToString(pair.getPublic().getEncoded());
    }

    public static Setup read(Path folder) throws IOException, GeneralSecurityException {
        String id = "";
        List<InetSocketAddress> machines = new ArrayList<>();
        Map<String, Long> coins = new HashMap<>();
        Map<String, PublicKey> keys = new HashMap<>();
        KeyFactory factory = KeyFactory.getInstance("Ed25519");
        for (String line : Files.readAllLines(folder.resolve("group.txt"))) {
            String[] parts = line.split(" ");
            if (parts.length == 2 && parts[0].equals("group")) {
                id = parts[1];
            } else if (parts.length == 4 && Set.of("machine", "person").contains(parts[0])) {
                PublicKey key = factory.generatePublic(new X509EncodedKeySpec(Base64.getDecoder().decode(parts[3])));
                if (parts[0].equals("machine")) {
                    keys.put(Group.name(machines.size()), key);
                    machines.add(new InetSocketAddress(parts[1], Integer.parseInt(parts[2])));
                } else {
                    keys.put(parts[1], key);
                    coins.put(parts[1], Long.parseLong(parts[2]));
                }
            } else {
                throw new IOException("group.txt: I don't understand this line: " + line);
            }
        }
        if (id.isEmpty() || machines.isEmpty() || Set.copyOf(keys.values()).size() < machines.size() + coins.size()) {
            throw new IOException("group.txt: the group has no name, no machine, or two members with one name or key");
        }
        return new Setup(id, List.copyOf(machines), Ledger.start(coins), Map.copyOf(keys));
    }

    public static PrivateKey secret(Path file) throws IOException, GeneralSecurityException {
        if (Files.getPosixFilePermissions(file).size() > 2) {
            throw new IOException(file + ": others can read this key. Make a new one, and use chmod 600");
        }
        byte[] bytes = Base64.getDecoder().decode(Files.readString(file).strip());
        return KeyFactory.getInstance("Ed25519").generatePrivate(new PKCS8EncodedKeySpec(bytes));
    }
}
```
:::

:::solution src/main/java/forgequorum/real/Wire.java
```java
package forgequorum.real;

import forgequorum.core.Ballot;
import forgequorum.core.Block;
import forgequorum.core.Message;
import forgequorum.core.Proof;
import forgequorum.core.Transfer;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/** Messages as bytes and back. Whatever isn't exactly a message ends in an IOException, and nothing else. */
final class Wire {
    static final int MAX_BYTES = 1 << 20;
    private static final int MAX_TEXT = 200;
    private static final int MAX_LIST = 1_100;

    private Wire() {}

    private interface Reader<T> {
        T read(DataInputStream in) throws IOException;
    }

    private interface Writer<T> {
        void write(DataOutputStream out, T thing) throws IOException;
    }

    static byte[] bytes(Message message) {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try {
            write(new DataOutputStream(bytes), message);
        } catch (IOException e) {
            throw new UncheckedIOException("memory doesn't fail", e);
        }
        return bytes.toByteArray();
    }

    static Message message(byte[] bytes) throws IOException {
        DataInputStream in = new DataInputStream(new ByteArrayInputStream(bytes));
        try {
            Message message = read(in);
            if (in.available() > 0) {
                throw new IOException("something follows the message");
            }
            return message;
        } catch (IllegalArgumentException e) {
            throw new IOException("not a message", e);
        }
    }

    private static void write(DataOutputStream out, Message message) throws IOException {
        switch (message) {
            case Message.Submit(Transfer transfer) -> {
                out.writeByte(1);
                write(out, transfer);
            }
            case Message.Propose(Block block, String signature, List<Proof> reasons) -> {
                out.writeByte(2);
                write(out, block);
                out.writeUTF(signature);
                writeAll(out, reasons, Wire::write);
            }
            case Message.Cast(Ballot ballot) -> {
                out.writeByte(3);
                write(out, ballot);
            }
            case Message.Show(Proof proof, Optional<Block> block) -> {
                out.writeByte(4);
                write(out, proof);
                writeAll(out, block.stream().toList(), Wire::write);
            }
            case Message.Blocks(List<Block> blocks) -> {
                out.writeByte(5);
                writeAll(out, blocks, Wire::write);
            }
            case Message.Status(int node, int height, int finished, String wanted) -> {
                out.writeByte(6);
                out.writeInt(node);
                out.writeInt(height);
                out.writeInt(finished);
                out.writeUTF(wanted);
            }
        }
    }

    private static Message read(DataInputStream in) throws IOException {
        return switch (in.readByte()) {
            case 1 -> new Message.Submit(transfer(in));
            case 2 -> new Message.Propose(block(in), text(in), readAll(in, MAX_LIST, Wire::proof));
            case 3 -> new Message.Cast(ballot(in));
            case 4 -> new Message.Show(proof(in), readAll(in, 1, Wire::block).stream().findFirst());
            case 5 -> new Message.Blocks(readAll(in, MAX_LIST, Wire::block));
            case 6 -> new Message.Status(in.readInt(), in.readInt(), in.readInt(), text(in));
            default -> throw new IOException("unknown kind of message");
        };
    }

    private static <T> void writeAll(DataOutputStream out, List<T> things, Writer<T> writer) throws IOException {
        out.writeShort(things.size());
        for (T thing : things) {
            writer.write(out, thing);
        }
    }

    /** The list grows with what's really there, and not with what somebody announces. */
    private static <T> List<T> readAll(DataInputStream in, int max, Reader<T> reader) throws IOException {
        int size = in.readUnsignedShort();
        if (size > max) {
            throw new IOException("too many");
        }
        List<T> things = new ArrayList<>();
        for (int i = 0; i < size; i++) {
            things.add(reader.read(in));
        }
        return things;
    }

    private static String text(DataInputStream in) throws IOException {
        String text = in.readUTF();
        if (text.length() > MAX_TEXT) {
            throw new IOException("too long");
        }
        return text;
    }

    private static void write(DataOutputStream out, Transfer transfer) throws IOException {
        out.writeUTF(transfer.from());
        out.writeUTF(transfer.to());
        out.writeLong(transfer.amount());
        out.writeInt(transfer.number());
        out.writeUTF(transfer.signature());
    }

    private static Transfer transfer(DataInputStream in) throws IOException {
        return new Transfer(text(in), text(in), in.readLong(), in.readInt(), text(in));
    }

    /** Without the hash: whoever reads the block computes it. What isn't sent can't be a lie. */
    private static void write(DataOutputStream out, Block block) throws IOException {
        out.writeInt(block.height());
        out.writeUTF(block.parent());
        writeAll(out, block.transfers(), Wire::write);
    }

    private static Block block(DataInputStream in) throws IOException {
        return Block.of(in.readInt(), text(in), readAll(in, MAX_LIST, Wire::transfer));
    }

    private static void write(DataOutputStream out, Ballot ballot) throws IOException {
        out.writeBoolean(ballot.kind() == Ballot.Kind.FINISH);
        out.writeInt(ballot.height());
        out.writeUTF(ballot.hash());
        out.writeInt(ballot.node());
        out.writeUTF(ballot.signature());
    }

    private static Ballot ballot(DataInputStream in) throws IOException {
        Ballot.Kind kind = in.readBoolean() ? Ballot.Kind.FINISH : Ballot.Kind.VOTE;
        return new Ballot(kind, in.readInt(), text(in), in.readInt(), text(in));
    }

    private static void write(DataOutputStream out, Proof proof) throws IOException {
        out.writeBoolean(proof.kind() == Ballot.Kind.FINISH);
        out.writeInt(proof.height());
        out.writeUTF(proof.hash());
        writeAll(out, proof.ballots(), Wire::write);
    }

    private static Proof proof(DataInputStream in) throws IOException {
        Ballot.Kind kind = in.readBoolean() ? Ballot.Kind.FINISH : Ballot.Kind.VOTE;
        return new Proof(kind, in.readInt(), text(in), readAll(in, MAX_LIST, Wire::ballot));
    }

    /** One message on a stream: its length, then its bytes. */
    static void send(DataOutputStream out, Message message) throws IOException {
        byte[] bytes = bytes(message);
        out.writeInt(bytes.length);
        out.write(bytes);
    }

    static Message receive(DataInputStream in) throws IOException {
        int length = in.readInt();
        if (length < 1 || length > MAX_BYTES) {
            throw new IOException("too long");
        }
        return message(in.readNBytes(length));
    }
}
```
:::

:::solution src/test/java/forgequorum/real/Cheat.java
```java
package forgequorum.real;

import forgequorum.core.Ballot;
import forgequorum.core.Block;
import forgequorum.core.Group;
import forgequorum.core.Message;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.Socket;
import java.nio.file.Path;
import java.security.GeneralSecurityException;
import java.util.List;

/** Machine 3 has been taken over. It has the real key, and signs two different votes for each height that's coming. */
final class Cheat {
    private Cheat() {}

    static void main(String[] args) throws IOException, GeneralSecurityException, InterruptedException {
        Path folder = Path.of(args[0]);
        Setup setup = Setup.read(folder);
        RealKeys keys = new RealKeys(setup.id(), Setup.secret(folder.resolve("machine-3.key")), setup.keys());
        for (int to = 0; to < 3; to++) {
            try (Socket socket = new Socket()) {
                socket.connect(setup.machines().get(to));
                Hello.answer(socket, 3, to, keys);
                DataOutputStream out = new DataOutputStream(socket.getOutputStream());
                for (int height = 1; height <= 40; height++) {
                    for (String hash : List.of(Block.of(height, "one", List.of()).hash(), Block.of(height, "other", List.of()).hash())) {
                        String signature = keys.sign("VOTE " + height + " " + hash);
                        Wire.send(out, new Message.Cast(new Ballot(Ballot.Kind.VOTE, height, hash, 3, signature)));
                    }
                }
                Thread.sleep(300);
            }
        }
        IO.println(Group.name(3) + " has told everybody two stories");
    }
}
```
:::

:::solution src/test/java/forgequorum/real/JournalTest.java
```java
package forgequorum.real;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import forgequorum.core.Ballot;
import forgequorum.core.Message;
import java.io.IOException;
import java.nio.channels.OverlappingFileLockException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class JournalTest {
    private static final Message ONE = vote(1);
    private static final Message TWO = vote(2);
    private static final Message THREE = vote(3);

    @TempDir
    private Path folder;

    private static Message vote(int height) {
        return new Message.Cast(new Ballot(Ballot.Kind.VOTE, height, "hash", 0, "sig"));
    }

    private byte[] written() throws IOException {
        Path file = folder.resolve("whole");
        try (Journal journal = new Journal(file)) {
            journal.write(List.of(ONE, TWO));
            journal.write(List.of());
            journal.write(List.of(THREE));
        }
        return Files.readAllBytes(file);
    }

    private List<Message> before(byte[] bytes) throws IOException {
        Path file = folder.resolve("part");
        Files.write(file, bytes);
        try (Journal journal = new Journal(file)) {
            return journal.before();
        }
    }

    @Test
    void aPowerCutAtAnyByteLosesOnlyWhatWasNeverPromised() throws IOException {
        byte[] whole = written();
        int first = whole.length - (whole.length - 8 - 8) / 3 - 8;
        for (int cut = 0; cut <= whole.length; cut++) {
            List<Message> expected = cut == whole.length ? List.of(ONE, TWO, THREE) : cut >= first ? List.of(ONE, TWO) : List.of();
            assertEquals(expected, before(Arrays.copyOf(whole, cut)), "cut at " + cut);
        }
    }

    @Test
    void afterATornEndItGoesOn() throws IOException {
        byte[] whole = written();
        Path file = folder.resolve("torn");
        Files.write(file, Arrays.copyOf(whole, whole.length - 1));
        for (List<Message> expected : List.of(List.of(ONE, TWO), List.of(ONE, TWO, ONE))) {
            try (Journal journal = new Journal(file)) {
                assertEquals(expected, journal.before());
                journal.write(List.of(ONE));
            }
        }
    }

    @Test
    void damageInTheMiddleIsNotATornEnd() throws IOException {
        byte[] whole = written();
        for (int at = 0; at < whole.length / 2; at++) {
            byte[] damaged = whole.clone();
            damaged[at] ^= 1;
            assertThrows(IOException.class, () -> before(damaged), "byte " + at);
        }
    }

    @Test
    void nobodyStartsTheSameMachineTwice() throws IOException {
        Path file = folder.resolve("lock");
        try (Journal journal = new Journal(file)) {
            // In one program, Java itself notices. In two programs, tryLock() gives back null.
            assertThrows(OverlappingFileLockException.class, () -> new Journal(file));
            assertEquals(List.of(), journal.before());
        }
    }
}
```
:::

:::solution src/test/java/forgequorum/real/ServerTest.java
```java
package forgequorum.real;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import forgequorum.core.Ballot;
import forgequorum.core.Block;
import forgequorum.core.Message;
import forgequorum.core.Transfer;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.PosixFilePermissions;
import java.security.GeneralSecurityException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/** Four real servers with real keys, real sockets and real files. */
class ServerTest {
    @TempDir
    private Path folder;
    private Setup setup;
    private final Map<Integer, Server> servers = new HashMap<>();
    private final Map<Integer, Thread> threads = new HashMap<>();

    @BeforeEach
    void startFour() throws IOException, GeneralSecurityException {
        Setup.create(folder, 4, 7300, List.of("ada", "bob"), 100);
        setup = Setup.read(folder);
        for (int i = 0; i < 4; i++) {
            start(i);
        }
    }

    @AfterEach
    void stopAll() throws IOException, InterruptedException {
        for (int i : List.copyOf(servers.keySet())) {
            stop(i);
        }
    }

    private void start(int i) throws IOException, GeneralSecurityException {
        Server server = new Server(setup, i, Setup.secret(folder.resolve("machine-" + i + ".key")), folder.resolve("machine-" + i + ".journal"));
        servers.put(i, server);
        threads.put(i, Thread.ofPlatform().start(() -> {
            try {
                server.run();
            } catch (IOException | InterruptedException e) {
                throw new IllegalStateException(e);
            }
        }));
    }

    private void stop(int i) throws IOException, InterruptedException {
        servers.remove(i).close();
        threads.remove(i).join();
    }

    private Client client(String name) throws IOException, GeneralSecurityException {
        return new Client(setup, Setup.secret(folder.resolve(name + ".key")));
    }

    private static boolean waitFor(Client client, Transfer transfer, int machine) throws InterruptedException {
        for (int i = 0; i < 200 && !client.isProved(transfer); i++) {
            Thread.sleep(50);
            try {
                client.update(machine);
            } catch (IOException e) {
                // it may still be starting
            }
        }
        return client.isProved(transfer);
    }

    private static Transfer pay(Client client, String from, String to, long amount) throws InterruptedException {
        Transfer transfer = client.transfer(from, to, amount);
        client.submit(transfer);
        assertTrue(waitFor(client, transfer, 0));
        return transfer;
    }

    @Test
    void payingWorksWithOneMachineMissingAndItCatchesUpLater() throws Exception {
        try (Client ada = client("ada"); Client late = client("bob")) {
            pay(ada, "ada", "bob", 10);
            stop(3);
            Transfer second = pay(ada, "ada", "bob", 20);
            start(3);
            assertTrue(waitFor(late, second, 3), "machine 3 has everything");
            assertEquals(130, late.history().ledger().coins().get("bob"));
        }
    }

    @Test
    void theSameNumberTwiceOnlyCountsOnce() throws Exception {
        try (Client ada = client("ada")) {
            Transfer one = ada.transfer("ada", "bob", 100);
            Transfer other = ada.transfer("ada", "bob", 99);
            ada.submit(one);
            ada.submit(other);
            for (int i = 0; i < 100 && !ada.isProved(one) && !ada.isProved(other); i++) {
                Thread.sleep(50);
                ada.update(0);
            }
            assertTrue(ada.isProved(one) ^ ada.isProved(other));
            assertTrue(ada.isLost(one) ^ ada.isLost(other));
        }
    }

    private static boolean isClosed(Socket socket) throws IOException {
        socket.setSoTimeout(5_000);
        return socket.getInputStream().read() < 0;
    }

    @Test
    void strangersMayNotVoteAndNobodyMaySpeakForAMachine() throws Exception {
        Message vote = new Message.Cast(new Ballot(Ballot.Kind.VOTE, 1, "hash", 1, "sig"));
        for (Message message : List.of(vote, new Message.Status(1, 1, 0, ""), new Message.Blocks(List.of()))) {
            try (Socket socket = new Socket("127.0.0.1", 7300)) {
                Hello.answer(socket, Hello.STRANGER, 0, null);
                Wire.send(new DataOutputStream(socket.getOutputStream()), message);
                assertTrue(isClosed(socket), message::toString);
            }
        }
        RealKeys ada = new RealKeys(setup.id(), Setup.secret(folder.resolve("ada.key")), setup.keys());
        try (Socket socket = new Socket("127.0.0.1", 7300)) {
            Hello.answer(socket, 1, 0, ada);
            assertTrue(isClosed(socket), "ada isn't machine 1");
        }
    }

    @Test
    void aFullHouseOfSilentStrangersDoesNotStopTheGroup() throws Exception {
        try (Client ada = client("ada")) {
            pay(ada, "ada", "bob", 1);          // her line is open before they come
            Socket[] silent = new Socket[150];
            for (int i = 0; i < silent.length; i++) {
                silent[i] = new Socket("127.0.0.1", 7300);
            }
            pay(ada, "ada", "bob", 1);
            for (Socket socket : silent) {
                socket.close();
            }
        }
    }

    /** A machine that says yes to everything and shows a block that nobody has ever voted for. */
    @Test
    void aMadeUpHistoryIsNotBelieved() throws Exception {
        stop(3);
        Block madeUp = Block.of(1, Block.FIRST.hash(), List.of());
        try (ServerSocket fake = new ServerSocket(7303); Client ada = client("ada")) {
            Thread.ofVirtual().start(() -> {
                try (Socket socket = fake.accept()) {
                    Hello.ask(socket, 3, setup.group(), new RealKeys(setup.id(), null, setup.keys()));
                    DataInputStream in = new DataInputStream(socket.getInputStream());
                    DataOutputStream out = new DataOutputStream(socket.getOutputStream());
                    for (int i = 0; i < 2; i++) {
                        Wire.receive(in);
                        out.writeByte(1);
                        Wire.send(out, new Message.Blocks(i == 0 ? List.of(madeUp) : List.of()));
                    }
                } catch (IOException e) {
                    throw new IllegalStateException(e);
                }
            });
            assertFalse(ada.update(3));
            assertEquals(Block.FIRST, ada.history().last(), "nothing stays without a proof");
            pay(ada, "ada", "bob", 1);
        }
    }

    @Test
    void aKeyThatOthersCanReadIsRefused() throws IOException {
        Path key = folder.resolve("ada.key");
        assertEquals("rw-------", PosixFilePermissions.toString(Files.getPosixFilePermissions(key)));
        Files.setPosixFilePermissions(key, PosixFilePermissions.fromString("rw-r--r--"));
        assertThrows(IOException.class, () -> Setup.secret(key));
    }
}
```
:::

:::solution src/test/java/forgequorum/real/WireTest.java
```java
package forgequorum.real;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import forgequorum.core.Ballot;
import forgequorum.core.Block;
import forgequorum.core.Message;
import forgequorum.core.Proof;
import forgequorum.core.Transfer;
import java.io.ByteArrayInputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;
import java.util.Random;
import org.junit.jupiter.api.Test;

class WireTest {
    private static final Transfer TRANSFER = new Transfer("ada", "bob", 7, 3, "abc");
    private static final Block BLOCK = Block.of(4, Block.FIRST.hash(), List.of(TRANSFER, TRANSFER));
    private static final Ballot BALLOT = new Ballot(Ballot.Kind.FINISH, 4, BLOCK.hash(), 2, "sig");
    private static final Proof PROOF = new Proof(Ballot.Kind.FINISH, 4, BLOCK.hash(), List.of(BALLOT, BALLOT));
    private static final List<Message> ALL = List.of(new Message.Submit(TRANSFER), new Message.Propose(BLOCK, "sig", List.of(PROOF)),
            new Message.Cast(BALLOT), new Message.Show(PROOF, Optional.empty()), new Message.Show(PROOF, Optional.of(BLOCK)),
            new Message.Blocks(List.of(BLOCK, Block.FIRST)), new Message.Status(1, 2, 3, "abc"));

    @Test
    void everyMessageComesBackAsItWas() throws IOException {
        for (Message message : ALL) {
            assertEquals(message, Wire.message(Wire.bytes(message)));
        }
        assertTrue(ALL.stream().map(Message::getClass).distinct().count() == Message.class.getPermittedSubclasses().length, "a kind is missing");
    }

    /** Whatever arrives: it's a message that would be written in exactly the same way, or an IOException. Nothing else. */
    @Test
    void aMillionBrokenMessages() {
        Random random = new Random(1);
        int read = 0;
        for (int i = 0; i < 1_000_000; i++) {
            byte[] bytes = Wire.bytes(ALL.get(i % ALL.size()));
            for (int j = random.nextInt(3); j >= 0; j--) {
                bytes[random.nextInt(bytes.length)] = (byte) random.nextInt(256);
            }
            if (random.nextInt(4) == 0) {
                bytes = Arrays.copyOf(bytes, random.nextInt(bytes.length + 10));
            }
            try {
                Message message = Wire.message(bytes);
                assertEquals(message, Wire.message(Wire.bytes(message)));
                read++;
            } catch (IOException e) {
                // fine
            }
        }
        assertTrue(read > 1_000 && read < 999_000, "read " + read);
    }

    @Test
    void anAnnouncedGigabyteIsNotBelieved() {
        byte[] bytes = {0x40, 0, 0, 0, 1};
        assertThrows(IOException.class, () -> Wire.receive(new DataInputStream(new ByteArrayInputStream(bytes))));
        assertArrayEquals(new byte[] {0x40, 0, 0, 0, 1}, bytes);
    }
}
```
:::

## Self-check

**Q1.** Why does a machine write its vote to the disk before it sends it?

:::answer
After a crash, it has to know what it has said. If it had been sent but not written down, it could vote for something else, and that's a lie.
:::

**Q2.** How can a customer trust the answer of a single machine?

:::answer
They don't. They check every signature, every sum and every hash, and at the end the proof with the signatures of three machines. A liar can only hide what's newest.
:::

**Q3.** Why does the signed hello contain who it's meant for?

:::answer
Otherwise a lying machine could pass on somebody's question to another machine, and use the answer to pretend to be that one.
:::

## Checkpoint

That was the track. Four programs, twenty lessons. You've looked into jars that wanted to harm you, kept a door shut for weeks, built a language that can do only what you allow, and made four machines agree although one of them lies.

Look back at what stayed the same. You wrote the obvious version and broke it. You said what must never happen, and let a machine search for the case where it does. And you made sure that the search was any good. The languages will change, and so will the attacks. This way of working stays.

Now build something of your own with it. And when it's running, ask yourself: **who would like this to go wrong, and what would they do first?**

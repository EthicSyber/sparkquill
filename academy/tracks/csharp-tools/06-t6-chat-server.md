---
title: "T6: A chat server"
group: "Part 2: Tools that keep and connect"
summary: Several people talking at once over TCP, where lines arrive in pieces and one sleeping guest mustn't hold up the rest.
---
## Why

Web servers, databases and games all do the same thing at the bottom: they wait for connections, and look after many of them at once. A chat is the smallest program that has every one of those problems.

```text
What's your name?
* ana is here
* ben is here
ben: hi ana
```

## First, the obvious way

When someone says something, send it to everyone, one after the other:

```csharp
foreach (NetworkStream guest in guests)
    await guest.WriteAsync(line);
```

It's correct, and it works in every test you'd do by hand. Now one of three guests closes the laptop lid. The connection is still there, but nobody reads from it. Here's a program that sends lines of 900 characters as fast as it can to three guests, one of them asleep:

```text
lines before everything stopped: 4178, a second later: 4178
```

For a while, the buffers of the operating system take the lines in. When they're full, `WriteAsync` waits. It waits for the sleeper, and **everybody else waits with it**. One guest has stopped the whole chat.

## Pseudocode

The server:

- For ever: wait for a guest, and start looking after them. Don't wait until they leave.
- For each guest: ask for a name, tell the others, then pass on each line until they hang up.

Each guest has:

- a **reader** that puts lines together from the bytes that arrive
- a **queue** of lines to send, and a task that sends them. If the queue is full, the guest is gone.

## Walkthrough

### Step 1: the projects

```console
$ mkdir Chat && cd Chat
$ dotnet new sln -n Chat
$ dotnet new console -n Chat
$ dotnet new xunit -n Chat.Tests
$ dotnet sln add Chat Chat.Tests
$ dotnet add Chat.Tests reference Chat
```

In `Chat/Chat.csproj`, give the program a short name, inside `<PropertyGroup>`:

```xml
<AssemblyName>chat</AssemblyName>
```

Delete `UnitTest1.cs`.

### Step 2: `Chat/Client.cs`

This is the server's side of one guest.

```csharp
using System.Buffers;
using System.IO.Pipelines;
using System.Net.Sockets;
using System.Text;
using System.Threading.Channels;

namespace Chat;

// One guest: lines come in, lines go out, and a slow guest only slows itself down.
public sealed class Client : IAsyncDisposable
{
    private const int MaxLine = 1_000;    // bytes
    private const int MaxWaiting = 100;   // lines

    private readonly TcpClient _connection;
    private readonly PipeReader _input;
    private readonly Channel<string> _output = Channel.CreateBounded<string>(MaxWaiting);
    private readonly Task _sending;

    public Client(TcpClient connection)
    {
        _connection = connection;
        _connection.NoDelay = true;    // short lines should leave at once
        _input = PipeReader.Create(connection.GetStream());
        _sending = SendAllAsync();
    }

    public string Name { get; set; } = "";

    // Doesn't wait. If a hundred lines are waiting already, this guest has stopped reading: goodbye.
    public void Send(string line)
    {
        if (!_output.Writer.TryWrite(line)) Close();
    }

    public void Close()
    {
        _output.Writer.TryComplete();
        _connection.Close();
    }

    private async Task SendAllAsync()
    {
        try
        {
            NetworkStream stream = _connection.GetStream();
            await foreach (string line in _output.Reader.ReadAllAsync()) await stream.WriteAsync(Encoding.UTF8.GetBytes(line + "\n"));
        }
        catch (Exception problem) when (problem is IOException or ObjectDisposedException or InvalidOperationException)
        {
            Close();
        }
    }

    // The next line, or null when the guest has hung up.
    public async Task<string?> ReadLineAsync(CancellationToken stop)
    {
        while (true)
        {
            ReadResult result = await _input.ReadAsync(stop);
            ReadOnlySequence<byte> buffer = result.Buffer;
            if (buffer.PositionOf((byte)'\n') is { } end)
            {
                ReadOnlySequence<byte> line = buffer.Slice(0, end);
                string? text = line.Length <= MaxLine ? Clean(Encoding.UTF8.GetString(line)) : null;
                _input.AdvanceTo(buffer.GetPosition(1, end));    // used up, including the \n
                return text;
            }
            if (result.IsCompleted || buffer.Length > MaxLine) return null;    // half a line, or one without an end
            _input.AdvanceTo(buffer.Start, buffer.End);    // nothing used, all of it seen: wait for more
        }
    }

    // Without control characters. Otherwise a guest could send escape codes and repaint everyone's screen.
    private static string Clean(string text) => string.Concat(text.Where(character => !char.IsControl(character)));

    public async ValueTask DisposeAsync()
    {
        _output.Writer.TryComplete();
        await Task.WhenAny(_sending, Task.Delay(TimeSpan.FromSeconds(1)));    // a moment for the last lines
        _connection.Close();
        await _input.CompleteAsync();
    }
}
```

### Step 3: `Chat/ChatServer.cs`

```csharp
using System.Collections.Concurrent;
using System.Net;
using System.Net.Sockets;

namespace Chat;

public sealed class ChatServer(IPEndPoint address)
{
    private const int MaxClients = 100;

    private readonly TcpListener _listener = new(address);
    private readonly ConcurrentDictionary<string, Client> _clients = new(StringComparer.OrdinalIgnoreCase);
    private int _connections;

    // Port 0 means "any free port". Here you see which one it became.
    public IPEndPoint Address => (IPEndPoint)_listener.LocalEndpoint;

    public void Start() => _listener.Start();

    public async Task RunAsync(CancellationToken stop)
    {
        try
        {
            while (true)
            {
                TcpClient connection = await _listener.AcceptTcpClientAsync(stop);
                _ = ServeAsync(connection, stop);    // not awaited: the next guest shouldn't have to wait for this one
            }
        }
        catch (OperationCanceledException)
        {
            // Asked to stop.
        }
        finally
        {
            _listener.Stop();
            foreach (Client client in _clients.Values) client.Close();
        }
    }

    private async Task ServeAsync(TcpClient connection, CancellationToken stop)
    {
        await using var client = new Client(connection);
        try
        {
            if (Interlocked.Increment(ref _connections) > MaxClients)
            {
                client.Send("The room is full. Try again later.");
                return;
            }
            client.Send("What's your name?");
            if (!await JoinAsync(client, stop)) return;
            try
            {
                Tell($"* {client.Name} is here", except: null);
                await ListenAsync(client, stop);
            }
            finally
            {
                _clients.TryRemove(client.Name, out _);
                Tell($"* {client.Name} left", except: null);
            }
        }
        catch (Exception problem) when (problem is IOException or SocketException or OperationCanceledException or ObjectDisposedException)
        {
            // This guest is gone. The others don't notice more than that.
        }
        finally
        {
            Interlocked.Decrement(ref _connections);
        }
    }

    // Three chances to give a good name.
    private async Task<bool> JoinAsync(Client client, CancellationToken stop)
    {
        for (int attempt = 0; attempt < 3; attempt++)
        {
            if (await client.ReadLineAsync(stop) is not { } line) return false;
            string name = line.Trim();
            if (name.Length is < 1 or > 20 || !name.All(char.IsAsciiLetterOrDigit)) client.Send("1 to 20 letters and digits, please.");
            else
            {
                client.Name = name;
                if (_clients.TryAdd(name, client)) return true;
                client.Send("Someone has that name already.");
            }
        }
        return false;
    }

    private async Task ListenAsync(Client client, CancellationToken stop)
    {
        while (await client.ReadLineAsync(stop) is { } line)
        {
            switch (line.Trim())
            {
                case "":
                    break;
                case "/quit":
                    return;
                case "/who":
                    client.Send($"* {string.Join(", ", _clients.Keys.Order(StringComparer.OrdinalIgnoreCase))}");
                    break;
                default:
                    Tell($"{client.Name}: {line}", except: client);
                    break;
            }
        }
    }

    // Puts the line in everyone's queue. It never waits for anybody.
    private void Tell(string line, Client? except)
    {
        foreach (Client client in _clients.Values)
            if (client != except) client.Send(line);
    }
}
```

### Step 4: `Chat/Program.cs`

One program for both sides:

```csharp
using System.Net;
using System.Net.Sockets;
using System.Text;
using Chat;

using var stop = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true;
    stop.Cancel();
};

switch (args)
{
    case ["serve", string port] when ushort.TryParse(port, out ushort number):
        // Loopback: only programs on this computer can connect.
        var server = new ChatServer(new IPEndPoint(IPAddress.Loopback, number));
        try
        {
            server.Start();
        }
        catch (SocketException problem)
        {
            Console.Error.WriteLine($"Can't listen on port {number}: {problem.Message}");
            return 1;
        }
        Console.WriteLine($"Listening on {server.Address}. Ctrl+C stops.");
        await server.RunAsync(stop.Token);
        return 0;

    case ["join", string port] when ushort.TryParse(port, out ushort number):
        try
        {
            using var connection = new TcpClient();
            await connection.ConnectAsync(IPAddress.Loopback, number, stop.Token);
            using var reader = new StreamReader(connection.GetStream(), Encoding.UTF8);
            await using var writer = new StreamWriter(connection.GetStream(), new UTF8Encoding(false)) { AutoFlush = true, NewLine = "\n" };
            Task typing = Task.Run(async () =>
            {
                while (Console.ReadLine() is { } line) await writer.WriteLineAsync(line);
                connection.Client.Shutdown(SocketShutdown.Send);
            });
            while (await reader.ReadLineAsync(stop.Token) is { } line) Console.WriteLine(line);
            Console.WriteLine("The connection is closed.");
            return 0;
        }
        catch (Exception problem) when (problem is SocketException or IOException or OperationCanceledException)
        {
            Console.Error.WriteLine($"Not connected: {problem.Message}");
            return 1;
        }

    default:
        Console.Error.WriteLine("Usage: chat serve PORT, or chat join PORT");
        return 2;
}
```

### Step 5: `Chat.Tests/ChatServerTests.cs`

The tests use real connections, on this computer only. Port 0 means "any port that's free", so two test runs never get in each other's way.

```csharp
using System.Net;
using System.Net.Sockets;
using System.Text;

namespace Chat.Tests;

public sealed class ChatServerTests : IAsyncLifetime
{
    private static readonly TimeSpan s_patience = TimeSpan.FromSeconds(10);

    private readonly ChatServer _server = new(new IPEndPoint(IPAddress.Loopback, 0));
    private readonly CancellationTokenSource _stop = new();
    private Task _running = Task.CompletedTask;

    public Task InitializeAsync()
    {
        _server.Start();
        _running = _server.RunAsync(_stop.Token);
        return Task.CompletedTask;
    }

    public async Task DisposeAsync()
    {
        await _stop.CancelAsync();
        await _running.WaitAsync(s_patience);
    }

    private sealed class Guest(TcpClient connection) : IDisposable
    {
        private readonly StreamReader _reader = new(connection.GetStream(), Encoding.UTF8);

        public async Task SayAsync(string text) => await connection.GetStream().WriteAsync(Encoding.UTF8.GetBytes(text));

        // The next line, or null when the server has hung up.
        public async Task<string?> HearAsync()
        {
            try
            {
                return await _reader.ReadLineAsync().WaitAsync(s_patience);
            }
            catch (IOException)
            {
                return null;
            }
        }

        public void Dispose() => connection.Dispose();
    }

    private async Task<Guest> ConnectAsync()
    {
        var connection = new TcpClient();
        await connection.ConnectAsync(_server.Address);
        var guest = new Guest(connection);
        Assert.Equal("What's your name?", await guest.HearAsync());
        return guest;
    }

    private async Task<Guest> JoinAsync(string name)
    {
        Guest guest = await ConnectAsync();
        await guest.SayAsync($"{name}\n");
        Assert.Equal($"* {name} is here", await guest.HearAsync());
        return guest;
    }

    [Fact]
    public async Task A_line_reaches_everyone_else()
    {
        using Guest ana = await JoinAsync("ana"), ben = await JoinAsync("ben");
        Assert.Equal("* ben is here", await ana.HearAsync());

        await ana.SayAsync("hello\n");
        await ben.SayAsync("hi ana\n");

        Assert.Equal("ana: hello", await ben.HearAsync());
        Assert.Equal("ben: hi ana", await ana.HearAsync());
    }

    [Fact]
    public async Task A_line_may_arrive_in_pieces_and_two_may_arrive_at_once()
    {
        using Guest ana = await JoinAsync("ana"), ben = await JoinAsync("ben");

        await ana.SayAsync("caf");
        await Task.Delay(50);
        await ana.SayAsync("é\r\nsecond\n");

        Assert.Equal("ana: café", await ben.HearAsync());
        Assert.Equal("ana: second", await ben.HearAsync());
    }

    [Fact]
    public async Task Names_are_unique_and_plain()
    {
        using Guest ana = await JoinAsync("ana"), other = await ConnectAsync();

        await other.SayAsync("a b\n");
        Assert.Equal("1 to 20 letters and digits, please.", await other.HearAsync());
        await other.SayAsync("ANA\n");
        Assert.Equal("Someone has that name already.", await other.HearAsync());
        await other.SayAsync("ben\n");
        Assert.Equal("* ben is here", await other.HearAsync());
    }

    [Fact]
    public async Task Escape_codes_do_not_get_through()
    {
        using Guest ana = await JoinAsync("ana"), ben = await JoinAsync("ben");

        await ana.SayAsync("\e[2Jboo\a\n");

        Assert.Equal("ana: [2Jboo", await ben.HearAsync());
    }

    [Fact]
    public async Task A_line_without_an_end_is_cut_off()
    {
        using Guest ana = await JoinAsync("ana");

        await ana.SayAsync(new string('x', 5_000));

        Assert.Null(await ana.HearAsync());
    }

    [Fact]
    public async Task Someone_who_stops_reading_does_not_hold_up_the_others()
    {
        using Guest ana = await JoinAsync("ana"), sleeper = await JoinAsync("sleeper"), ben = await JoinAsync("ben");
        string line = new('x', 900);

        // Far more than all the buffers on the way can hold.
        List<string?> other = [];
        for (int i = 0; i < 10_000; i++)
        {
            await ana.SayAsync($"{line}\n");
            string? heard = await ben.HearAsync();
            while (heard != $"ana: {line}")
            {
                Assert.True(heard is not null && other.Count == 0, $"ben heard: {heard}");
                other.Add(heard);
                heard = await ben.HearAsync();
            }
        }

        Assert.Equal(["* sleeper left"], other);
    }
}
```

```console
$ dotnet test
Passed!  - Failed:     0, Passed:     6, Skipped:     0, Total:     6
```

### Step 6: talk to yourself

Open three terminals. In the first:

```console
$ dotnet run --project Chat -- serve 5055
Listening on 127.0.0.1:5055. Ctrl+C stops.
```

In the others, `dotnet run --project Chat -- join 5055`. This is what Ben sees:

```text
What's your name?
* ben is here
ana: hello, is anyone here?
* ana, ben
* ana left
```

The line with both names is the answer to `/who`.

> [!WARNING]
> The server listens on the loopback address, so only programs on your own computer can reach it. Leave it like that. Everything is sent in the open, and anyone could use any name. A chat for the internet needs TLS and accounts first.

## How it works

### TCP doesn't know what a line is

TCP promises that all bytes arrive, in order. It promises nothing about the portions. If you send "café" and then "second", they may arrive as `caf`, then `é` and `second` together. Even the two bytes of the `é` can be split.

So the rule for where a message ends is yours to make. Here it's the byte `\n`. A `PipeReader` does the bookkeeping. `AdvanceTo` tells it two things: how much is used up, and how much we've looked at. "Nothing used, all of it seen" means: wake me when there's more.

The bytes are turned into text only when the line is complete. That's why the `é` survives.

> [!PITFALL]
> The program that reads once and takes that for one message works on your own computer nearly every time. It breaks on a slow connection, or with a longer text. The second test sends half a word on purpose.

### A queue for each guest

`Tell` only puts the line into queues, and that never waits. Each guest has a task of their own that empties the queue as fast as that guest can read. If a hundred lines are waiting, the queue is full, and the guest is disconnected.

What to do with someone who can't keep up is a decision, and there's no way around it. You can wait for them (then everyone is slow), keep everything (then the memory fills up), leave out lines, or say goodbye. For a chat, goodbye is the honest one: they can join again. The last test sends 10,000 lines past a sleeper, and expects just one other line: `* sleeper left`.

### Every guest is a stranger

- **A line without an end** would fill the memory. After 1,000 bytes the server hangs up.
- **Escape codes** could clear everybody's screen, or worse. `Clean` removes control characters.
- **Names** are letters and digits only, so nobody can be called `* ana left`.
- **Too many guests**: after 100, the room is full.

### Not awaited, on purpose

`_ = ServeAsync(...)` starts the work and goes on. Usually that's a mistake, because if it fails, nobody finds out. Here `ServeAsync` handles the errors that a lost connection can cause. The `_ =` tells the reader, and the compiler, that it's meant.

## Challenge

> [!CHALLENGE]
> Add private messages: `/msg ben hello` reaches only Ben. What should happen if there's no Ben, or if the text is missing? Write the test first.

> [!CHECK]
> 1. You send two lines with two calls. In how many portions do they arrive?
> 2. Why does each guest have a queue?
> 3. What would happen with a queue that has no limit?
> 4. Why does the server listen on the loopback address?

## Solution: private messages

In `ListenAsync`, before `default`:

```csharp
case var text when text.StartsWith("/msg ", StringComparison.Ordinal):
    if (text.Split(' ', 3) is not [_, var name, var words]) client.Send("* Like this: /msg ben hello");
    else if (!_clients.TryGetValue(name, out Client? other)) client.Send($"* There's no {name} here.");
    else other.Send($"{client.Name} (only to you): {words}");
    break;
```

`Split(' ', 3)` makes at most three parts, so the message keeps its spaces. `_clients` ignores capitals, so `/msg Ben` finds `ben`.

```csharp
[Fact]
public async Task A_private_line_reaches_one_guest()
{
    using Guest ana = await JoinAsync("ana"), ben = await JoinAsync("ben"), cleo = await JoinAsync("cleo");
    Assert.Equal("* cleo is here", await ben.HearAsync());

    await ana.SayAsync("/msg Cleo psst, over here\n/msg dora hi\nhello all\n");

    Assert.Equal("ana (only to you): psst, over here", await cleo.HearAsync());
    Assert.Equal("ana: hello all", await ben.HearAsync());
    Assert.Equal("* ben is here", await ana.HearAsync());
    Assert.Equal("* cleo is here", await ana.HearAsync());
    Assert.Equal("* There's no dora here.", await ana.HearAsync());
}
```

Ben gets "hello all" as his next line. That proves that he didn't get the private one before it.

## Self-check answers

1. You can't know. One, two, or more. TCP keeps the order, not the portions.
2. So that sending never waits, and a slow guest slows down nobody else.
3. One guest who doesn't read would fill the server's memory, line by line.
4. The chat has no encryption and no passwords, so nobody else should be able to reach it.

## Checkpoint

- [ ] `dotnet test` passes.
- [ ] Two terminals can talk to each other, and `/who` shows both names.
- [ ] You've closed one of the terminals without `/quit`, and the other one was told.
- [ ] You can explain what `AdvanceTo` does with its two positions.

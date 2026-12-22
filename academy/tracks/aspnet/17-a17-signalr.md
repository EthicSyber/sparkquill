---
title: "A17: Real-time with SignalR"
group: "Part 4: Server-rendered and interactive UI"
summary: Hubs, clients in JavaScript and .NET, groups, connection lifetime, and scaling considerations.
decks: [web-dev]
---
## What you'll learn

- What "real-time" means on the web, and how WebSockets provide it
- Hubs: server methods that clients call, and client methods the server calls
- Strongly typed hubs
- The JavaScript client, and keeping it working through dropped connections
- Groups, and sending to one connection
- Guarding a hub: validation, size limits, rate limits and safe display
- Testing a hub with the .NET client
- Running more than one server: backplanes and shared state

HTTP is a conversation where the browser always speaks first: it asks, the server answers. A chat, a live dashboard or a game needs the opposite as well, the server sending something the moment it happens. **SignalR** is ASP.NET Core's library for that: a **hub** on the server, and clients (JavaScript, .NET, Java, Swift) that keep a connection open to it. Either side can then call the other.

A16's interactive Blazor runs on SignalR underneath. This module uses it directly, to build a **chat room** with a plain JavaScript client.

## How the server talks first

| Technique | How it works | Cost |
|---|---|---|
| Polling | the browser asks "anything new?" every few seconds | slow to notice, and most requests answer "no" |
| Long polling | the request waits on the server until there's news, then the browser asks again | one waiting request at a time; works everywhere |
| Server-Sent Events | one long response the server keeps writing to | server to browser only |
| **WebSockets** | the HTTP connection is upgraded to a two-way channel that stays open | the best; needs proxies that allow it |

SignalR picks the best one both sides support, in that order: WebSockets, then Server-Sent Events, then long polling. Your code is the same whichever is used. Asking the chat server which it offers:

```text
$ curl -s -X POST "localhost:5293/chat/negotiate?negotiateVersion=1"
{"negotiateVersion":1,"connectionId":"porWpx4bJK875O9yfx7qdw","connectionToken":"Z2KbCRGZGGRQUITlCcgg-A","availableTransports":[{"transport":"WebSockets","transferFormats":["Text","Binary"]},{"transport":"ServerSentEvents","transferFormats":["Text"]},{"transport":"LongPolling","transferFormats":["Text","Binary"]}]}
```

Every open connection has a **connection id**. A tab that reconnects gets a new one.

## The project

```bash
dotnet new web -n ChatRoom
```

SignalR's server side is part of ASP.NET Core; there's nothing to add. The browser needs the JavaScript client, `@microsoft/signalr`. Copy its `dist/browser/signalr.min.js` into `wwwroot/lib/signalr/`, from npm:

```bash
npm pack @microsoft/signalr@10.0.11
tar -xzf microsoft-signalr-10.0.11.tgz
mkdir -p ChatRoom/wwwroot/lib/signalr
cp package/dist/browser/signalr.min.js ChatRoom/wwwroot/lib/signalr/
```

## The hub

A hub is a class whose public methods clients can call. Here, the methods the server can call on each client are an interface, `Chat/ChatModels.cs`:

```csharp
// ChatRoom/Chat/ChatModels.cs (generated)
namespace ChatRoom.Chat;

public sealed record ChatMessage(string Room, string From, string Text, DateTimeOffset At);

// What the server can call on each browser. The hub is typed with it, so a
// misspelled method name is a compile error instead of a message nobody receives.
public interface IChatClient
{
    Task Message(ChatMessage message);
    Task Notice(string room, string text);
    Task Members(string room, IReadOnlyList<string> names);
}
```

`Hub<IChatClient>` makes the hub **strongly typed**: `Clients.Group(room).Message(m)` is checked by the compiler. With a plain `Hub` you'd write `Clients.Group(room).SendAsync("Message", m)`, and a typo in the string would compile and silently reach nobody.

`Chat/ChatHub.cs`:

```csharp
// ChatRoom/Chat/ChatHub.cs (generated)
using Microsoft.AspNetCore.SignalR;

namespace ChatRoom.Chat;

// A new hub object is created for every call; anything that must last
// between calls lives in ChatState.
public sealed class ChatHub(ChatState state, TimeProvider time, ILogger<ChatHub> log) : Hub<IChatClient>
{
    public const int MaxLength = 500;

    // Returns the room's recent messages to the caller.
    public async Task<IReadOnlyList<ChatMessage>> Join(string room, string name)
    {
        name = name.Trim();
        if (!ChatState.Rooms.Contains(room))
            throw new HubException("There's no such room.");
        if (!ChatState.IsValidName(name))
            throw new HubException("Pick a name of 1 to 20 letters, digits, spaces, - or _.");

        ChatState.Member? before = state.Join(Context.ConnectionId, name, room, out bool taken);
        if (taken)
            throw new HubException($"Someone in {room} is already called {name}.");

        if (before is not null && before.Room != room)
        {
            await Groups.RemoveFromGroupAsync(Context.ConnectionId, before.Room);
            await Clients.Group(before.Room).Notice(before.Room, $"{before.Name} left.");
            await Clients.Group(before.Room).Members(before.Room, state.MembersOf(before.Room));
        }

        await Groups.AddToGroupAsync(Context.ConnectionId, room);
        await Clients.OthersInGroup(room).Notice(room, $"{name} joined.");
        await Clients.Group(room).Members(room, state.MembersOf(room));
        log.LogInformation("{Name} joined {Room} ({Connection})", name, room, Context.ConnectionId);
        return state.History(room);
    }

    public async Task Send(string text)
    {
        ChatState.Member me = state.Find(Context.ConnectionId)
            ?? throw new HubException("Join a room first.");
        text = text.Trim();
        if (text.Length is 0 or > MaxLength)
            throw new HubException($"Messages are 1 to {MaxLength} characters.");
        if (!state.TryCountMessage(Context.ConnectionId, time.GetUtcNow()))
            throw new HubException($"Slow down: at most {ChatState.MaxMessages} messages in {ChatState.RateWindow.TotalSeconds:0} seconds.");

        var message = new ChatMessage(me.Room, me.Name, text, time.GetUtcNow());
        state.Remember(message);
        await Clients.Group(me.Room).Message(message);
    }

    // Runs when a connection closes for any reason: tab closed, network gone,
    // or the client stopped it. Groups forget the connection on their own.
    public override async Task OnDisconnectedAsync(Exception? exception)
    {
        if (state.Leave(Context.ConnectionId) is { } me)
        {
            await Clients.Group(me.Room).Notice(me.Room, $"{me.Name} left.");
            await Clients.Group(me.Room).Members(me.Room, state.MembersOf(me.Room));
        }
        await base.OnDisconnectedAsync(exception);
    }
}
```

What a hub can send to:

| Write | Reaches |
|---|---|
| `Clients.Caller` | the connection that called this method |
| `Clients.Others` | everyone except the caller |
| `Clients.All` | every connection |
| `Clients.Group(name)`, `OthersInGroup(name)` | connections in a group |
| `Clients.Client(id)`, `Clients.Clients(id1, id2)` | particular connections |
| `Clients.User(userId)` | every connection of a signed-in user (needs authentication) |

**Groups** are named sets of connections, made by `Groups.AddToGroupAsync`. They cost nothing to create, exist only as long as they have members, and are per connection: a reconnected client is in no groups until it joins again.

**A hub object lives for one call.** A new `ChatHub` is created for every `Join` and `Send`, so a field in the hub is gone by the next call. Anything that lasts goes in a singleton service, here `Chat/ChatState.cs`:

```csharp
// ChatRoom/Chat/ChatState.cs (generated)
using System.Text.RegularExpressions;

namespace ChatRoom.Chat;

// Who is where, and each room's recent messages. One instance for the whole
// server; hub methods for different connections run at the same time, so
// every method takes the lock.
public sealed partial class ChatState
{
    public static readonly IReadOnlyList<string> Rooms = ["general", "help", "random"];
    public const int HistorySize = 20, MaxMessages = 5;
    public static readonly TimeSpan RateWindow = TimeSpan.FromSeconds(10);

    public sealed record Member(string Name, string Room);

    readonly Lock _lock = new();
    readonly Dictionary<string, Member> _members = [];                  // by connection id
    readonly Dictionary<string, Queue<ChatMessage>> _history = [];
    readonly Dictionary<string, Queue<DateTimeOffset>> _sent = [];      // by connection id

    [GeneratedRegex(@"^[\p{L}\p{N} _-]{1,20}$")]
    private static partial Regex NamePattern();

    public static bool IsValidName(string name) => NamePattern().IsMatch(name) && name.Trim() == name;

    // Returns the room the connection was in before, if any.
    public Member? Join(string connectionId, string name, string room, out bool nameTaken)
    {
        lock (_lock)
        {
            nameTaken = _members.Any(m => m.Key != connectionId && m.Value.Room == room
                                          && string.Equals(m.Value.Name, name, StringComparison.OrdinalIgnoreCase));
            if (nameTaken) return null;
            _members.TryGetValue(connectionId, out Member? before);
            _members[connectionId] = new Member(name, room);
            return before;
        }
    }

    public Member? Find(string connectionId)
    {
        lock (_lock)
            return _members.GetValueOrDefault(connectionId);
    }

    public Member? Leave(string connectionId)
    {
        lock (_lock)
        {
            _sent.Remove(connectionId);
            return _members.Remove(connectionId, out Member? m) ? m : null;
        }
    }

    public IReadOnlyList<string> MembersOf(string room)
    {
        lock (_lock)
            return [.. _members.Values.Where(m => m.Room == room).Select(m => m.Name).Order(StringComparer.OrdinalIgnoreCase)];
    }

    public IReadOnlyList<ChatMessage> History(string room)
    {
        lock (_lock)
            return _history.TryGetValue(room, out var q) ? [.. q] : [];
    }

    public void Remember(ChatMessage message)
    {
        lock (_lock)
        {
            if (!_history.TryGetValue(message.Room, out var q))
                _history[message.Room] = q = new Queue<ChatMessage>();
            q.Enqueue(message);
            while (q.Count > HistorySize) q.Dequeue();
        }
    }

    // At most MaxMessages in any RateWindow, per connection.
    public bool TryCountMessage(string connectionId, DateTimeOffset now)
    {
        lock (_lock)
        {
            if (!_sent.TryGetValue(connectionId, out var times))
                _sent[connectionId] = times = new Queue<DateTimeOffset>();
            while (times.Count > 0 && now - times.Peek() >= RateWindow) times.Dequeue();
            if (times.Count >= MaxMessages) return false;
            times.Enqueue(now);
            return true;
        }
    }
}
```

Calls from different connections run at the same time, so `ChatState` locks around every read and write.

`Program.cs`:

```csharp
// ChatRoom/Program.cs (generated)
using ChatRoom.Chat;
using StackExchange.Redis;

var builder = WebApplication.CreateBuilder(args);

var signalR = builder.Services.AddSignalR(options =>
{
    options.MaximumReceiveMessageSize = 4 * 1024;   // a message of 500 characters fits easily
});

// More than one server: each passes its group messages through Redis to the others.
if (builder.Configuration.GetConnectionString("Redis") is { Length: > 0 } redis)
    signalR.AddStackExchangeRedis(redis, o => o.Configuration.ChannelPrefix = RedisChannel.Literal("chatroom"));
builder.Services.AddSingleton<ChatState>();
builder.Services.AddSingleton(TimeProvider.System);

var app = builder.Build();

app.UseDefaultFiles();   // / serves wwwroot/index.html
app.UseStaticFiles();
app.MapHub<ChatHub>("/chat");

app.Run();

public partial class Program;   // so the tests can start the app
```

(The Redis lines are for running more than one server, later in this module.)

## Guarding a hub

A hub is an API that anyone who can open the page can call with any arguments, as often as they like. The chat hub defends itself the same way an HTTP API does:

- **Validate every argument.** Rooms come from a fixed list; names must match a pattern; messages have a length limit. A failure throws `HubException`.
- **`HubException` is the only exception clients see.** Its message is sent to the caller. Any other exception reaches the client as "An unexpected error occurred invoking 'Send' on the server.", with no details, and is logged on the server.
- **Limit the size.** `MaximumReceiveMessageSize` (default 32 KB) caps one incoming message; a client that sends more is disconnected, which a test checks.
- **Limit the rate.** Five messages per ten seconds per connection, counted in `ChatState`.
- **Display text as text.** The JavaScript client below uses `textContent`, never `innerHTML`, so a message containing HTML is shown, not run.
- **Authenticate if it matters.** `[Authorize]` on a hub or a method works as on controllers (A11, A12). Browsers don't apply CORS to WebSockets, so a hub that relies on cookies should also check the `Origin` header of incoming connections.

## The JavaScript client

`wwwroot/index.html`:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Chat room</title>
  <link rel="stylesheet" href="chat.css">
</head>
<body>
  <header>
    <h1>Chat room</h1>
    <p id="status" role="status">Connecting…</p>
  </header>

  <form id="join">
    <label>Your name <input id="name" maxlength="20" required autocomplete="nickname"></label>
    <label>Room
      <select id="room">
        <option>general</option>
        <option>help</option>
        <option>random</option>
      </select>
    </label>
    <button>Join</button>
  </form>

  <main>
    <section aria-label="Messages">
      <ol id="log" aria-live="polite"></ol>
      <form id="send" hidden>
        <input id="text" maxlength="500" autocomplete="off" aria-label="Message" required>
        <button>Send</button>
      </form>
      <p id="error" role="alert"></p>
    </section>
    <aside>
      <h2>In <span id="room-name">no room</span></h2>
      <ul id="members"></ul>
    </aside>
  </main>

  <script src="lib/signalr/signalr.min.js"></script>
  <script type="module" src="chat.js"></script>
</body>
</html>
```

`wwwroot/chat.js`:

```js
// The browser side of the chat. signalr.min.js has put `signalR` on window.
const $ = (id) => document.getElementById(id);
let joined = null;   // { room, name } once we're in a room

const connection = new signalR.HubConnectionBuilder()
  .withUrl("/chat")
  .withAutomaticReconnect()   // retries after 0, 2, 10 and 30 seconds
  .build();

// Calls from the server. The names match IChatClient's methods.
connection.on("Message", (m) => addLine(`${clock(m.at)} ${m.from}: ${m.text}`, "message"));
connection.on("Notice", (room, text) => addLine(text, "notice"));
connection.on("Members", (room, names) => {
  $("members").replaceChildren(...names.map((n) => {
    const li = document.createElement("li");
    li.textContent = n;
    return li;
  }));
});

connection.onreconnecting(() => setStatus("Reconnecting…"));
connection.onreconnected(async () => {
  setStatus("Connected");
  if (joined) await join(joined.room, joined.name);   // a new connection is in no groups
});
connection.onclose(() => setStatus("Disconnected. Reload the page to try again."));

// textContent, never innerHTML: messages are text other people typed.
function addLine(text, kind) {
  const li = document.createElement("li");
  li.className = kind;
  li.textContent = text;
  $("log").append(li);
  li.scrollIntoView({ block: "end" });
}

function clock(iso) {
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
}

function setStatus(text) {
  $("status").textContent = text;
}

// A HubException's message arrives inside a longer one; show only the reason.
function showError(err) {
  const text = String(err?.message ?? err);
  $("error").textContent = text.includes("HubException: ") ? text.split("HubException: ").pop() : "Something went wrong. Try again.";
}

async function join(room, name) {
  const history = await connection.invoke("Join", room, name);
  joined = { room, name };
  $("log").replaceChildren();
  for (const m of history) addLine(`${clock(m.at)} ${m.from}: ${m.text}`, "message");
  addLine(`You joined ${room} as ${name}.`, "notice");
  $("room-name").textContent = room;
  $("send").hidden = false;
  $("text").focus();
}

$("join").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("error").textContent = "";
  try {
    await join($("room").value, $("name").value);
  } catch (err) {
    showError(err);
  }
});

$("send").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("error").textContent = "";
  try {
    await connection.invoke("Send", $("text").value);
    $("text").value = "";
  } catch (err) {
    showError(err);
  }
});

try {
  await connection.start();
  setStatus("Connected");
} catch {
  setStatus("Can't reach the chat server. Reload the page to try again.");
}
```

- `connection.on("Message", ...)` registers what to do when the server calls `Message`. The name must match the interface method.
- `connection.invoke("Join", room, name)` calls a hub method and waits for its result (here the room's history) or its `HubException`. `connection.send(...)` calls without waiting for anything.
- `withAutomaticReconnect()` retries after 0, 2, 10 and 30 seconds when the connection drops, then gives up and raises `onclose`. After reconnecting, the client has a **new connection id in no groups**, so `onreconnected` joins the room again.

`wwwroot/chat.css`:

```css
body { font-family: system-ui, sans-serif; margin: 0 auto; max-width: 48rem; padding: 1rem; color: #1d2433; }
header { display: flex; justify-content: space-between; align-items: baseline; }
#status { color: #5a6478; }
form { display: flex; gap: .75rem; align-items: end; flex-wrap: wrap; margin: 1rem 0; }
label { display: flex; flex-direction: column; gap: .2rem; }
main { display: grid; grid-template-columns: 1fr 12rem; gap: 1.5rem; }
#log { list-style: none; padding: .5rem; margin: 0; height: 20rem; overflow-y: auto; border: 1px solid #dde2ec; border-radius: 4px; }
#log li { padding: .15rem 0; overflow-wrap: anywhere; }
#log li.notice { color: #5a6478; font-style: italic; }
#send input { flex: 1; }
#error { color: #b42318; min-height: 1.5em; }
aside h2 { font-size: 1rem; margin-top: 0; }
```

## Trying it

`dotnet run`, then open `http://localhost:5293` in several tabs. Driven in Chrome by a script, three people, including a message with HTML in it, a burst of messages, a closed tab and the server being restarted:

```text
transport: ws://…/chat
blank name: Pick a name of 1 to 20 letters, digits, spaces, - or _.
name taken: Someone in general is already called ana.
general members (Ana sees): Ana, Ben; help members (Cara sees): Cara
Ana's log: You joined general as Ana. | Ben joined. | Ana: Morning! Anyone tried the new build? | Ben: Yes, it works <img src=x onerror=alert(1)>
Cara's log (help): You joined help as Cara.
img elements in Ana's log: 0
Ben sends 6 fast: Slow down: at most 5 messages in 10 seconds.; Ana got 4 of them
Cara moves to general, sees history: Ana: Morning! Anyone tried the new build? | Ben: Yes, it works <img src=x onerror=alert(1)> | Ben: spam 1 …
general members now: Ana, Ben, Cara
Cara closes her tab, Ana sees: Cara left.; members: Ana, Ben
server stopped, Ana's status: Reconnecting…
server back, Ana's status: Connected; members: Ana, Ben
Ana's last line: Ben: Still here?
```

- The connection used WebSockets.
- Cara, in another room, saw none of the general room's messages until she moved there, and then got its history.
- The `<img onerror>` message was shown as text: no image element was created, so no script ran.
- Ben's burst stopped at four, because his earlier message was in the same ten seconds.
- When the server stopped, both tabs showed "Reconnecting…"; when it came back, they reconnected, joined again and carried on. The history was gone: it lived in the server's memory.

## Testing a hub

The .NET client, `Microsoft.AspNetCore.SignalR.Client`, connects to a hub the way the browser does, so tests can play several people at once against the app in memory. `ChatRoom.Tests/ChatRoom.Tests.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <OutputType>Exe</OutputType>
  </PropertyGroup>

  <ItemGroup>
    <Using Include="Xunit" />
    <PackageReference Include="xunit.v3.mtp-v2" Version="4.0.4" />
    <PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="10.0.16" />
    <PackageReference Include="Microsoft.AspNetCore.SignalR.Client" Version="10.0.16" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.11.1" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\ChatRoom\ChatRoom.csproj" />
  </ItemGroup>

</Project>
```

```csharp
// ChatRoom.Tests/ChatTests.cs (generated)
using System.Threading.Channels;
using ChatRoom.Chat;
using Microsoft.AspNetCore.Http.Connections;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.SignalR;
using Microsoft.AspNetCore.SignalR.Client;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Time.Testing;

namespace ChatRoom.Tests;

// Real hub connections to the app running in memory, using the .NET client.
public sealed class ChatTests : IAsyncLifetime
{
    readonly WebApplicationFactory<Program> _app;
    readonly FakeTimeProvider _time = new(new DateTimeOffset(2026, 12, 22, 9, 0, 0, TimeSpan.Zero));
    readonly List<Person> _people = [];
    static CancellationToken Ct => TestContext.Current.CancellationToken;

    public ChatTests() =>
        _app = new WebApplicationFactory<Program>().WithWebHostBuilder(b =>
            b.ConfigureTestServices(s => s.AddSingleton<TimeProvider>(_time)));

    // One browser tab: a connection, and everything the server has sent it.
    sealed class Person(HubConnection connection) : IAsyncDisposable
    {
        public HubConnection Connection { get; } = connection;
        public Channel<string> Received { get; } = Channel.CreateUnbounded<string>();

        public async Task<string> NextAsync()
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(Ct);
            timeout.CancelAfter(TimeSpan.FromSeconds(5));
            return await Received.Reader.ReadAsync(timeout.Token);
        }

        public async Task<string> NextMessageAsync()
        {
            while (true)
                if (await NextAsync() is var s && s.StartsWith("message ")) return s;
        }

        public bool HasNothingMore() => !Received.Reader.TryRead(out _);

        public ValueTask DisposeAsync() => Connection.DisposeAsync();
    }

    async Task<Person> ConnectAsync()
    {
        TestServer server = _app.Server;
        HubConnection connection = new HubConnectionBuilder()
            .WithUrl(new Uri(server.BaseAddress, "chat"), o =>
            {
                o.Transports = HttpTransportType.LongPolling;   // the in-memory server has no real sockets
                o.HttpMessageHandlerFactory = _ => server.CreateHandler();
            })
            .Build();
        var person = new Person(connection);
        connection.On<ChatMessage>("Message", m => person.Received.Writer.TryWrite($"message {m.Room} {m.From}: {m.Text}"));
        connection.On<string, string>("Notice", (room, text) => person.Received.Writer.TryWrite($"notice {room} {text}"));
        connection.On<string, IReadOnlyList<string>>("Members", (room, names) => person.Received.Writer.TryWrite($"members {room} {string.Join(",", names)}"));
        await connection.StartAsync(Ct);
        _people.Add(person);
        return person;
    }

    static Task<IReadOnlyList<ChatMessage>> JoinAsync(Person p, string room, string name) =>
        p.Connection.InvokeAsync<IReadOnlyList<ChatMessage>>("Join", room, name, Ct);

    static Task SendAsync(Person p, string text) => p.Connection.InvokeAsync("Send", text, Ct);

    [Fact]
    public async Task A_message_reaches_everyone_in_the_room_and_nobody_else()
    {
        Person ana = await ConnectAsync(), ben = await ConnectAsync(), cara = await ConnectAsync();
        await JoinAsync(ana, "general", "Ana");
        await JoinAsync(ben, "general", "Ben");
        await JoinAsync(cara, "help", "Cara");

        await SendAsync(ana, "Morning!");

        Assert.Equal("message general Ana: Morning!", await ana.NextMessageAsync());
        Assert.Equal("message general Ana: Morning!", await ben.NextMessageAsync());
        await Task.Delay(200, Ct);
        Assert.DoesNotContain(await DrainAsync(cara), s => s.StartsWith("message"));
    }

    static async Task<List<string>> DrainAsync(Person p)
    {
        await Task.Delay(100, Ct);
        List<string> all = [];
        while (p.Received.Reader.TryRead(out string? s)) all.Add(s);
        return all;
    }

    [Fact]
    public async Task Joining_tells_the_room_and_returns_its_recent_messages()
    {
        Person ana = await ConnectAsync(), ben = await ConnectAsync();
        await JoinAsync(ana, "general", "Ana");
        await SendAsync(ana, "first");
        await SendAsync(ana, "second");
        await DrainAsync(ana);

        IReadOnlyList<ChatMessage> history = await JoinAsync(ben, "general", "Ben");

        Assert.Equal(["first", "second"], history.Select(m => m.Text));
        Assert.Equal(["notice general Ben joined.", "members general Ana,Ben"], await DrainAsync(ana));
    }

    [Fact]
    public async Task History_keeps_only_the_last_twenty()
    {
        Person ana = await ConnectAsync(), ben = await ConnectAsync();
        await JoinAsync(ana, "random", "Ana");
        for (int i = 1; i <= 25; i++)
        {
            await SendAsync(ana, $"m{i}");
            _time.Advance(TimeSpan.FromSeconds(3));   // stay under the rate limit
        }

        var history = await JoinAsync(ben, "random", "Ben");

        Assert.Equal(20, history.Count);
        Assert.Equal("m6", history[0].Text);
        Assert.Equal("m25", history[^1].Text);
    }

    [Theory]
    [InlineData("lobby", "Ana", "There's no such room.")]
    [InlineData("general", "", "Pick a name of 1 to 20 letters, digits, spaces, - or _.")]
    [InlineData("general", "<script>", "Pick a name of 1 to 20 letters, digits, spaces, - or _.")]
    [InlineData("general", "A name that is far too long", "Pick a name of 1 to 20 letters, digits, spaces, - or _.")]
    public async Task Bad_joins_are_refused_with_a_reason(string room, string name, string reason)
    {
        Person ana = await ConnectAsync();

        var error = await Assert.ThrowsAsync<HubException>(() => JoinAsync(ana, room, name));

        Assert.EndsWith("HubException: " + reason, error.Message);
    }

    [Fact]
    public async Task Two_people_in_a_room_cant_share_a_name()
    {
        Person ana = await ConnectAsync(), other = await ConnectAsync();
        await JoinAsync(ana, "general", "Ana");

        var error = await Assert.ThrowsAsync<HubException>(() => JoinAsync(other, "general", "ANA"));
        Assert.EndsWith("Someone in general is already called ANA.", error.Message);

        await JoinAsync(other, "help", "Ana");   // another room is fine
    }

    [Fact]
    public async Task Sending_needs_a_room_and_some_text()
    {
        Person ana = await ConnectAsync();
        var notJoined = await Assert.ThrowsAsync<HubException>(() => SendAsync(ana, "hello?"));
        Assert.EndsWith("Join a room first.", notJoined.Message);

        await JoinAsync(ana, "general", "Ana");
        var blank = await Assert.ThrowsAsync<HubException>(() => SendAsync(ana, "   "));
        Assert.EndsWith("Messages are 1 to 500 characters.", blank.Message);
        var tooLong = await Assert.ThrowsAsync<HubException>(() => SendAsync(ana, new string('x', 501)));
        Assert.EndsWith("Messages are 1 to 500 characters.", tooLong.Message);
    }

    [Fact]
    public async Task Five_messages_in_ten_seconds_then_wait()
    {
        Person ana = await ConnectAsync();
        await JoinAsync(ana, "general", "Ana");
        for (int i = 0; i < 5; i++) await SendAsync(ana, $"m{i}");

        var error = await Assert.ThrowsAsync<HubException>(() => SendAsync(ana, "one more"));
        Assert.EndsWith("Slow down: at most 5 messages in 10 seconds.", error.Message);

        _time.Advance(TimeSpan.FromSeconds(10));
        await SendAsync(ana, "after a pause");
    }

    [Fact]
    public async Task A_huge_message_closes_the_connection()
    {
        Person ana = await ConnectAsync();
        await JoinAsync(ana, "general", "Ana");
        var closed = new TaskCompletionSource();
        ana.Connection.Closed += _ => { closed.TrySetResult(); return Task.CompletedTask; };

        // 8 KB is past MaximumReceiveMessageSize (4 KB): the server drops the connection.
        await Assert.ThrowsAnyAsync<Exception>(() => SendAsync(ana, new string('x', 8 * 1024)));

        await closed.Task.WaitAsync(TimeSpan.FromSeconds(5), Ct);
        Assert.Equal(HubConnectionState.Disconnected, ana.Connection.State);
    }

    [Fact]
    public async Task Leaving_tells_the_room()
    {
        Person ana = await ConnectAsync(), ben = await ConnectAsync();
        await JoinAsync(ana, "general", "Ana");
        await JoinAsync(ben, "general", "Ben");
        await DrainAsync(ana);

        await ben.Connection.StopAsync(Ct);

        Assert.Equal("notice general Ben left.", await ana.NextAsync());
        Assert.Equal("members general Ana", await ana.NextAsync());
    }

    [Fact]
    public async Task Moving_rooms_leaves_the_old_one()
    {
        Person ana = await ConnectAsync(), ben = await ConnectAsync();
        await JoinAsync(ana, "general", "Ana");
        await JoinAsync(ben, "general", "Ben");
        await DrainAsync(ana);

        await JoinAsync(ben, "help", "Ben");
        await SendAsync(ben, "anyone in help?");

        Assert.Equal(["notice general Ben left.", "members general Ana"], await DrainAsync(ana));
    }

    public ValueTask InitializeAsync() => ValueTask.CompletedTask;

    public async ValueTask DisposeAsync()
    {
        foreach (Person p in _people) await p.DisposeAsync();
        await _app.DisposeAsync();
    }
}
```

`TestServer` has no real network, so the tests use long polling through `CreateHandler()`. Each `Person` collects what the server sends into a `Channel<string>`, and `NextAsync` waits for the next item, with a timeout so a missing message fails the test instead of hanging it. The rate limit and the history use `FakeTimeProvider`, so the tests never wait ten seconds.

```text
$ dotnet test
Running tests from /Users/you/code/ChatRoom.Tests/bin/Debug/net10.0/ChatRoom.Tests.dll (net10.0|x64)
/Users/you/code/ChatRoom.Tests/bin/Debug/net10.0/ChatRoom.Tests.dll (net10.0|x64) passed (2s 129ms)

Test run summary: Passed!
  total: 13
  failed: 0
  succeeded: 13
  skipped: 0
  duration: 2s 382ms
```

## Scaling out

On one server, `Clients.Group("general")` reaches everyone in general, because every connection is in that server's memory. With two servers behind a load balancer, each knows only its own connections. Two chat servers on ports 5301 and 5302, Ana on the first and Ben on the second, both in general, and Ana says hello:

```text
Without a backplane (two servers, no Redis):
Ben's log: You joined general as Ben.
members Ana sees: Ana; Ben sees: Ben
With the Redis backplane:
Ben's log: You joined general as Ben. | Ana: Hello from server 1
members Ana sees: Ben; Ben sees: Ben
```

Without help, Ben never got the message. A **backplane** fixes that: each server publishes its group and user messages to Redis, and every server delivers them to its own connections. That's the `AddStackExchangeRedis` line in `Program.cs`, turned on by a connection string:

```bash
dotnet add package Microsoft.AspNetCore.SignalR.StackExchangeRedis --version 10.0.16
docker run -d --name chat-redis -p 127.0.0.1:6390:6379 redis:8
ConnectionStrings__Redis=localhost:6390 ASPNETCORE_URLS=http://localhost:5301 dotnet run
```

With it, Ben got Ana's message. But look at the member lists: both now say "Ben". The backplane shares **messages**, not your **state**. Each server's `ChatState` knows only its own members, so Ben's server broadcast a list with only Ben in it, and Ana's list was replaced. Names can clash across servers, and each server keeps its own history. Anything the servers must agree on has to move to a shared store too (the challenge).

Two more things to know before running several servers:

- **Sticky sessions.** Connecting takes two requests (negotiate, then connect), and long polling uses many; all must reach the same server. Load balancers call this session affinity. A client that only uses WebSockets and skips negotiation doesn't need it.
- **Azure SignalR Service** (or another hosted service) takes the connections off your servers entirely: clients connect to the service, and your servers only send it messages. It replaces both the backplane and sticky sessions.

## Practice

**1. "Ben is typing…".** Show who in the room is typing, clearing the notice three seconds after the last keystroke. Don't let a fast typist send a message to the server on every key.

:::hint
A hub method `Typing()` that calls `Clients.OthersInGroup(room).Typing(name)`; nothing needs storing. In the browser, send at most one every two seconds, with `connection.send`, since there's no answer to wait for.
:::

:::hint
Keep a timer per name in a `Map`. Each new notice clears that name's timer and starts a new one.
:::

:::solution
Add `Task Typing(string name);` to `IChatClient`, and to the hub:

```csharp
// excerpt: Chat/ChatHub.cs
    // Practice 1: tell the others in the room. Nothing is stored, and the
    // browser decides how long "is typing" stays on screen.
    public async Task Typing()
    {
        if (state.Find(Context.ConnectionId) is { } me)
            await Clients.OthersInGroup(me.Room).Typing(me.Name);
    }
```

In the page, a `<p id="typing" aria-live="polite"></p>` above the message form, and in `chat.js`:

```js
// excerpt: chat.js
// Practice 1: "Ben is typing…", cleared 3 seconds after the last notice.
const typingTimers = new Map();
connection.on("Typing", (name) => {
  clearTimeout(typingTimers.get(name));
  typingTimers.set(name, setTimeout(() => { typingTimers.delete(name); showTyping(); }, 3000));
  showTyping();
});
function showTyping() {
  const names = [...typingTimers.keys()];
  $("typing").textContent = names.length === 0 ? "" : `${names.join(", ")} ${names.length === 1 ? "is" : "are"} typing…`;
}

// Practice 1: at most one typing notice every 2 seconds, however fast the keys.
let lastTypingSent = 0;
$("text").addEventListener("input", () => {
  if (Date.now() - lastTypingSent < 2000) return;
  lastTypingSent = Date.now();
  connection.send("Typing").catch(() => {});   // send: no reply wanted
});
```

```csharp
// excerpt: ChatRoom.Tests/PracticeTests.cs
    // Practice 1
    [Fact]
    public async Task Typing_is_shown_to_the_others_in_the_room_only()
    {
        var (ana, anaGot) = await JoinAsync("general", "Ana");
        var (_, benGot) = await JoinAsync("general", "Ben");
        var (_, caraGot) = await JoinAsync("help", "Cara");

        await ana.InvokeAsync("Typing", Ct);

        Assert.Equal(["typing Ana"], await DrainAsync(benGot));
        Assert.Empty(await DrainAsync(anaGot));
        Assert.Empty(await DrainAsync(caraGot));
    }
```

In Chrome, Ana saw "Ben is typing…" while Ben typed, and nothing three seconds later.
:::

**2. Why join again?** The `onreconnected` handler calls `Join` again. That is needed even when the server never stopped and only the network dropped for a moment. Why?

:::answer
A reconnected client is a new connection with a new connection id. Groups hold connection ids, and the old connection was removed from them when it closed (and `OnDisconnectedAsync` told the room "Ben left."). The new connection is in no groups, so it receives nothing for the room until it joins again.
:::

**3. Private messages.** Typing `/msg Ben lunch at 1?` should send a message that only the sender and Ben see, if Ben is in the same room.

:::hint
`ChatState` can find a connection id by room and name. `Clients.Clients(Context.ConnectionId, target)` reaches exactly two connections.
:::

:::solution
Add `Task Private(string from, string to, string text);` to `IChatClient`. In `ChatState`:

```csharp
// excerpt: Chat/ChatState.cs
    // Practice 3: the connection of the person with that name in that room.
    public string? ConnectionOf(string room, string name)
    {
        lock (_lock)
            return _members.FirstOrDefault(m => m.Value.Room == room
                && string.Equals(m.Value.Name, name, StringComparison.OrdinalIgnoreCase)).Key;
    }
```

In the hub:

```csharp
// excerpt: Chat/ChatHub.cs
    // Practice 3: a message only the two of them see.
    public async Task SendPrivate(string to, string text)
    {
        ChatState.Member me = state.Find(Context.ConnectionId)
            ?? throw new HubException("Join a room first.");
        text = text.Trim();
        if (text.Length is 0 or > MaxLength)
            throw new HubException($"Messages are 1 to {MaxLength} characters.");
        string target = state.ConnectionOf(me.Room, to.Trim())
            ?? throw new HubException($"Nobody in {me.Room} is called {to.Trim()}.");
        if (!state.TryCountMessage(Context.ConnectionId, time.GetUtcNow()))
            throw new HubException($"Slow down: at most {ChatState.MaxMessages} messages in {ChatState.RateWindow.TotalSeconds:0} seconds.");

        string toName = state.Find(target)!.Name;
        await Clients.Clients(Context.ConnectionId, target).Private(me.Name, toName, text);
    }
```

In `chat.js`, show them, and send `/msg` lines to `SendPrivate`:

```js
// excerpt: chat.js
// Practice 3: private messages, shown to sender and receiver only.
connection.on("Private", (from, to, text) => addLine(`${from} to ${to} (private): ${text}`, "private"));

$("send").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("error").textContent = "";
  try {
    const text = $("text").value;
    const dm = /^\/msg\s+(\S+)\s+(.+)$/s.exec(text);   // practice 3: /msg Ben hello
    if (dm) await connection.invoke("SendPrivate", dm[1], dm[2]);
    else await connection.invoke("Send", text);
    $("text").value = "";
  } catch (err) {
    showError(err);
  }
});
```

```csharp
// excerpt: ChatRoom.Tests/PracticeTests.cs
    // Practice 3
    [Fact]
    public async Task A_private_message_reaches_the_two_of_them_and_nobody_else()
    {
        var (ana, anaGot) = await JoinAsync("general", "Ana");
        var (_, benGot) = await JoinAsync("general", "Ben");
        var (_, caraGot) = await JoinAsync("general", "Cara");

        await ana.InvokeAsync("SendPrivate", "ben", "lunch at 1?", Ct);

        Assert.Equal(["private Ana>Ben: lunch at 1?"], await DrainAsync(anaGot));
        Assert.Equal(["private Ana>Ben: lunch at 1?"], await DrainAsync(benGot));
        Assert.Empty(await DrainAsync(caraGot));
    }

    [Fact]
    public async Task A_private_message_to_someone_in_another_room_is_refused()
    {
        var (ana, _) = await JoinAsync("general", "Ana");
        await JoinAsync("help", "Ben");

        var error = await Assert.ThrowsAsync<HubException>(() => ana.InvokeAsync("SendPrivate", "Ben", "hi", Ct));

        Assert.EndsWith("Nobody in general is called Ben.", error.Message);
    }
```

All 16 tests pass. In Chrome, Ana's `/msg ben lunch at 1?` appeared as "Ana to Ben (private): lunch at 1?" in Ana's and Ben's tabs, and not in Cara's.
:::

## Project: Live chat room

> [!PROJECT]
> Build a chat room with SignalR and a JavaScript client:
> 1. Rooms from a fixed list; join with a name that's valid and not taken in that room; get the room's last 20 messages on joining.
> 2. Messages go to the room only, with "joined" and "left" notices and a live member list.
> 3. The hub refuses bad input with a reason, limits message size and rate, and the page shows messages as text.
> 4. The page survives a dropped connection: it says it's reconnecting, then rejoins.
> 5. Tests with the .NET client for each rule, with several people connected at once.

:::hint
Start with `Join` and `Send` and one test, then add rules one at a time, each with its test. Open two tabs side by side while you work.
:::

:::solution Project solution
All the code is shown above: `ChatModels.cs`, `ChatState.cs`, `ChatHub.cs`, `Program.cs`, `index.html`, `chat.js`, `chat.css` and `ChatTests.cs`, with the Chrome run and the test output.
:::

> [!CHALLENGE]
> Make the chat work across servers: move members, names and history from `ChatState` into Redis (a hash per room for members, a list trimmed to 20 for history, `SET NX` to claim a name), keep the backplane, and show with two servers that both member lists agree. What should happen to a server's members if that server crashes?

## Quick reference

| You want | Write |
|---|---|
| Set up | `builder.Services.AddSignalR()`; `app.MapHub<ChatHub>("/chat")` |
| A typed hub | `class ChatHub : Hub<IChatClient>` |
| Call clients | `Clients.Caller`, `Others`, `All`, `Group(g)`, `OthersInGroup(g)`, `Client(id)`, `User(id)` |
| Groups | `Groups.AddToGroupAsync(Context.ConnectionId, g)`, `RemoveFromGroupAsync` |
| An error the client sees | `throw new HubException("reason")` |
| Connection events | `OnConnectedAsync`, `OnDisconnectedAsync(Exception?)` |
| Limit message size | `AddSignalR(o => o.MaximumReceiveMessageSize = 4096)` |
| JS: connect | `new signalR.HubConnectionBuilder().withUrl("/chat").withAutomaticReconnect().build()` |
| JS: handle and call | `connection.on("Message", fn)`; `await connection.invoke("Send", text)`; `connection.send(...)` |
| JS: reconnecting | `onreconnecting`, `onreconnected` (join groups again), `onclose` |
| .NET client in tests | `new HubConnectionBuilder().WithUrl(url, o => o.HttpMessageHandlerFactory = _ => server.CreateHandler())` |
| Several servers | `.AddStackExchangeRedis(connection)`, sticky sessions, or Azure SignalR Service |

## Self-check

**1.** Why is `ChatHub` typed with `IChatClient`?

:::answer
So calls to clients are checked by the compiler: `Clients.Group(room).Message(m)` must match the interface. With a plain `Hub` the method name is a string, and a typo compiles and reaches nobody.
:::

**2.** A hub stores the room's history in a field. What goes wrong?

:::answer
A new hub object is created for every call, so the field is empty each time. State that lasts must live in a singleton service (with locking, since calls run at the same time) or in a database.
:::

**3.** What does a client see when a hub method throws `InvalidOperationException("db password wrong")`?

:::answer
Only "An unexpected error occurred invoking '...' on the server." The details are logged on the server and never sent. Only `HubException` messages reach the client, which is why the hub uses it for reasons the user should see.
:::

**4.** With the Redis backplane, why did both member lists show only "Ben"?

:::answer
The backplane delivers messages to every server, but each server's `ChatState` only knows its own connections. Ben's server sent a member list containing just Ben, and it reached Ana too. Shared state has to live in a shared store, not in each server's memory.
:::

**5.** Why does the client use `textContent` for messages?

:::answer
Messages are text that other people typed. `innerHTML` would turn `<img src=x onerror=...>` into an element and run its script in everyone's browser (stored XSS). `textContent` shows it as text.
:::

---
title: "T3: Find the broken links on a website"
group: "Part 1: Tools that look things over"
summary: A crawler with a team of workers that reads a whole site, checks every link once, and stays polite.
---
## Why

You rename a page, and somewhere on the site five links now go nowhere. Nobody tells you. Visitors just leave.

`linkcheck` starts at one page and follows the links, like a very patient visitor, until it has seen the whole site.

## First, the obvious way

Get the page, look for links, do the same with each of them:

```csharp
async Task CheckAsync(string address)
{
    string html = await http.GetStringAsync(address);
    foreach (Match link in Regex.Matches(html, "href=\"(.*?)\""))
        await CheckAsync(link.Groups[1].Value);
}
```

This has at least five problems:

- Page A links to B, and B links to A. It never ends.
- `about.html` and `../news` aren't complete addresses.
- `href='x'` and `<A HREF=x>` are links too, and `href="..."` in a comment isn't one.
- The first broken link throws an exception, and that's the end.
- It asks for one page at a time, and spends nearly all its time waiting.

The last one is easy to measure. This is the finished tool on a small test site with 201 pages and a slow server, with different numbers of workers:

```text
1 workers: 201 pages, 2 broken, 18.7 s
4 workers: 201 pages, 2 broken, 4.7 s
16 workers: 201 pages, 2 broken, 1.3 s
```

## Pseudocode

- Keep a queue of addresses to visit, and a list of what's known about each one.
- Start a few workers. Each one repeats:
  - take an address from the queue; skip it if somebody has taken care of it
  - ask for it, and note whether it's there
  - if it's a page of our own site: read its links, and put the new ones in the queue
- When the queue is empty **and** no worker is busy, everything is done.
- For every link that was found, look up what's known about its target.

## Walkthrough

### Step 1: the projects

```console
$ mkdir Linkcheck && cd Linkcheck
$ dotnet new sln -n Linkcheck
$ dotnet new console -n Linkcheck
$ dotnet new xunit -n Linkcheck.Tests
$ dotnet sln add Linkcheck Linkcheck.Tests
$ dotnet add Linkcheck.Tests reference Linkcheck
$ dotnet add Linkcheck package AngleSharp
```

In `Linkcheck/Linkcheck.csproj`, give the program a short name, inside `<PropertyGroup>`:

```xml
<AssemblyName>linkcheck</AssemblyName>
```

Delete `UnitTest1.cs`.

AngleSharp reads HTML by the same rules as a browser, including all the mistakes a browser forgives.

### Step 2: `Linkcheck/PageLinks.cs`

```csharp
using AngleSharp.Dom;
using AngleSharp.Html.Parser;

namespace Linkcheck;

// What a page points to, and the places in it that others can point to.
public sealed record PageLinks(IReadOnlyList<Uri> Links, IReadOnlySet<string> Anchors)
{
    public static PageLinks Read(string html, Uri page)
    {
        using IDocument document = new HtmlParser().ParseDocument(html);
        // <base href> changes what relative links start from.
        Uri start = Uri.TryCreate(page, document.QuerySelector("base[href]")?.GetAttribute("href") ?? "", out Uri? given) ? given : page;

        List<Uri> links = [];
        foreach (IElement element in document.QuerySelectorAll("a[href], link[href], img[src], script[src]"))
        {
            string target = (element.GetAttribute("href") ?? element.GetAttribute("src") ?? "").Trim();
            if (Uri.TryCreate(start, target, out Uri? link) && link.Scheme is ("http" or "https")) links.Add(link);    // not mailto: or tel:
        }
        HashSet<string> anchors = [.. document.QuerySelectorAll("[id]").Select(element => element.Id!), .. document.QuerySelectorAll("a[name]").Select(element => element.GetAttribute("name")!)];
        // Not Distinct(): two Uris that differ only after the # count as equal.
        return new PageLinks(links.DistinctBy(link => link.AbsoluteUri).ToList(), anchors);
    }
}
```

### Step 3: `Linkcheck/LinkChecker.cs`

```csharp
using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Headers;
using System.Threading.Channels;

namespace Linkcheck;

public sealed record BrokenLink(Uri Page, Uri Link, string Reason);

public sealed record Report(IReadOnlyList<BrokenLink> Broken, int PagesRead, int LinksChecked);

// Reads every page of one site, and checks each link on it once.
public sealed class LinkChecker(HttpClient http, int workers = 4)
{
    private const int MaxPages = 5_000;
    private const int MaxTries = 3;
    private const long MaxPageSize = 5_000_000;

    private sealed record Target(string? Problem, IReadOnlySet<string>? Anchors);    // Anchors only for pages we've read

    private readonly ConcurrentDictionary<Uri, Task<Target>> _targets = new();
    private readonly ConcurrentQueue<(Uri Page, Uri Link)> _found = new();
    private readonly Channel<Uri> _waiting = Channel.CreateUnbounded<Uri>();
    private int _open;    // pages in the channel, or being read
    private int _pages;

    public async Task<Report> RunAsync(Uri start, CancellationToken stop = default)
    {
        Add(start, start);
        Task[] team = Enumerable.Range(0, workers).Select(_ => WorkAsync(start, stop)).ToArray();
        await Task.WhenAll(team);

        List<BrokenLink> broken = [];
        foreach ((Uri page, Uri link) in _found)
        {
            Target target = await _targets[WithoutAnchor(link)];
            string anchor = Uri.UnescapeDataString(link.Fragment.TrimStart('#'));
            if (target.Problem is { } problem) broken.Add(new BrokenLink(page, link, problem));
            else if (anchor is not ("" or "top") && target.Anchors is { } anchors && !anchors.Contains(anchor)) broken.Add(new BrokenLink(page, link, "no such place on the page"));
        }
        return new Report([.. broken.OrderBy(link => link.Page.AbsoluteUri, StringComparer.Ordinal).ThenBy(link => link.Link.AbsoluteUri, StringComparer.Ordinal)], _pages, _targets.Count);
    }

    private async Task WorkAsync(Uri start, CancellationToken stop)
    {
        await foreach (Uri address in _waiting.Reader.ReadAllAsync(stop))
        {
            var done = new TaskCompletionSource<Target>();
            if (_targets.TryAdd(address, done.Task)) done.SetResult(await CheckAsync(start, address, stop));
            // The last one out turns off the light: no page is open, so no new ones can come.
            if (Interlocked.Decrement(ref _open) == 0) _waiting.Writer.Complete();
        }
    }

    private void Add(Uri page, Uri link)
    {
        _found.Enqueue((page, link));
        Uri address = WithoutAnchor(link);
        if (_targets.ContainsKey(address) || _targets.Count >= MaxPages) return;
        Interlocked.Increment(ref _open);
        _waiting.Writer.TryWrite(address);
    }

    private async Task<Target> CheckAsync(Uri start, Uri address, CancellationToken stop)
    {
        bool isInside = IsInside(start, address);
        for (int attempt = 1; ; attempt++)
        {
            try
            {
                // Outside the site we only want to know whether it's there, so we don't ask for the page itself.
                using HttpResponseMessage response = await SendAsync(isInside ? HttpMethod.Get : HttpMethod.Head, address, stop);
                if (IsTemporary(response.StatusCode) && attempt < MaxTries)
                {
                    await Task.Delay(Pause(response, attempt), stop);
                    continue;
                }
                if (!response.IsSuccessStatusCode) return new Target($"{(int)response.StatusCode} {response.ReasonPhrase}".Trim(), null);
                Uri page = response.RequestMessage?.RequestUri ?? address;    // where we ended up, after any redirects
                if (!IsInside(start, page) || !IsReadable(response.Content.Headers)) return new Target(null, null);

                Interlocked.Increment(ref _pages);
                PageLinks links = PageLinks.Read(await response.Content.ReadAsStringAsync(stop), page);
                foreach (Uri link in links.Links) Add(page, link);
                return new Target(null, links.Anchors);
            }
            catch (HttpRequestException problem)
            {
                if (attempt == MaxTries) return new Target(problem.HttpRequestError == HttpRequestError.NameResolutionError ? "no such site" : problem.Message, null);
            }
            catch (OperationCanceledException) when (!stop.IsCancellationRequested)
            {
                if (attempt == MaxTries) return new Target("no answer in time", null);
            }
        }
    }

    private async Task<HttpResponseMessage> SendAsync(HttpMethod method, Uri address, CancellationToken stop)
    {
        HttpResponseMessage response = await http.SendAsync(new HttpRequestMessage(method, address), HttpCompletionOption.ResponseHeadersRead, stop);
        // Some servers don't know HEAD, or refuse it. Then ask for the page after all.
        if (method != HttpMethod.Head || response.IsSuccessStatusCode || IsTemporary(response.StatusCode)) return response;
        response.Dispose();
        return await http.SendAsync(new HttpRequestMessage(HttpMethod.Get, address), HttpCompletionOption.ResponseHeadersRead, stop);
    }

    private static bool IsTemporary(HttpStatusCode status) => status is HttpStatusCode.TooManyRequests or HttpStatusCode.BadGateway or HttpStatusCode.ServiceUnavailable or HttpStatusCode.GatewayTimeout;

    // As long as the server asks for, but not all day.
    private static TimeSpan Pause(HttpResponseMessage response, int attempt)
    {
        TimeSpan asked = response.Headers.RetryAfter?.Delta ?? TimeSpan.FromSeconds(attempt);
        return asked < TimeSpan.FromSeconds(30) ? asked : TimeSpan.FromSeconds(30);
    }

    private static bool IsReadable(HttpContentHeaders headers) =>
        headers.ContentType?.MediaType == "text/html" && headers.ContentLength is null or <= MaxPageSize;

    private static bool IsInside(Uri start, Uri address) => address.Authority == start.Authority && address.Scheme == start.Scheme;

    private static Uri WithoutAnchor(Uri link) => link.Fragment == "" ? link : new Uri(link.GetLeftPart(UriPartial.Query));
}
```

### Step 4: `Linkcheck/Program.cs`

```csharp
using Linkcheck;

if (args is not [string address] || !Uri.TryCreate(address, UriKind.Absolute, out Uri? start) || start.Scheme is not ("http" or "https"))
{
    Console.Error.WriteLine("Usage: linkcheck https://example.com/");
    return 2;
}

using var stop = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true;
    stop.Cancel();
};
using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(15) };
http.DefaultRequestHeaders.UserAgent.ParseAdd("linkcheck/1.0");    // say who's asking

try
{
    Report report = await new LinkChecker(http).RunAsync(start, stop.Token);
    foreach (IGrouping<Uri, BrokenLink> page in report.Broken.GroupBy(link => link.Page))
    {
        Console.WriteLine(page.Key);
        foreach (BrokenLink link in page) Console.WriteLine($"  {link.Link}: {link.Reason}");
    }
    Console.WriteLine($"{report.PagesRead} pages, {report.LinksChecked} addresses, {report.Broken.Count} broken links.");
    return report.Broken.Count == 0 ? 0 : 1;
}
catch (OperationCanceledException)
{
    Console.Error.WriteLine("Stopped.");
    return 130;
}
```

### Step 5: `Linkcheck.Tests/LinkCheckerTests.cs`

Tests that need the real internet are slow, and fail when a stranger's server has a bad day. So the tests bring their own:

```csharp
using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Headers;
using System.Text;

namespace Linkcheck.Tests;

// A whole internet in a dictionary.
public sealed class FakeWeb : HttpMessageHandler
{
    private readonly Dictionary<string, Func<HttpRequestMessage, HttpResponseMessage>> _pages = [];

    public ConcurrentQueue<string> Requests { get; } = new();

    public FakeWeb Page(string address, string html) => On(address, _ => new HttpResponseMessage { Content = new StringContent(html, Encoding.UTF8, "text/html") });

    public FakeWeb On(string address, Func<HttpRequestMessage, HttpResponseMessage> answer)
    {
        _pages[address] = answer;
        return this;
    }

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken stop)
    {
        string address = request.RequestUri!.AbsoluteUri;
        Requests.Enqueue($"{request.Method} {address}");
        HttpResponseMessage response = _pages.TryGetValue(address, out var answer) ? answer(request) : new HttpResponseMessage(HttpStatusCode.NotFound);
        response.RequestMessage ??= request;
        return Task.FromResult(response);
    }
}

public class LinkCheckerTests
{
    private readonly FakeWeb _web = new();

    private Task<Report> CheckAsync() =>
        new LinkChecker(new HttpClient(_web)).RunAsync(new Uri("https://site.example/")).WaitAsync(TimeSpan.FromSeconds(20));

    [Fact]
    public async Task Broken_links_are_reported_with_the_page_they_are_on()
    {
        _web.Page("https://site.example/", "<a href='about'>About</a> <img src='/logo.png'> <a href='mailto:me@site.example'>Mail</a>")
            .Page("https://site.example/about", "<a href='/'>Home</a> <a href='missing#x'>?</a>")
            .Page("https://site.example/logo.png", "");

        Report report = await CheckAsync();

        BrokenLink broken = Assert.Single(report.Broken);
        Assert.Equal(("https://site.example/about", "https://site.example/missing#x", "404 Not Found"), (broken.Page.AbsoluteUri, broken.Link.AbsoluteUri, broken.Reason));
    }

    [Fact]
    public async Task Every_address_is_asked_for_once_and_circles_end()
    {
        _web.Page("https://site.example/", "<a href='a'>a</a><a href='b'>b</a><a href='a#top'>a</a>")
            .Page("https://site.example/a", "<a href='b'>b</a><a href='/'>home</a>")
            .Page("https://site.example/b", "<a href='a'>a</a><a href='b'>me</a>");

        Report report = await CheckAsync();

        Assert.Empty(report.Broken);
        Assert.Equal(3, report.PagesRead);
        Assert.Equal(3, _web.Requests.Count);
    }

    [Fact]
    public async Task Links_to_a_place_on_a_page_are_checked_too()
    {
        _web.Page("https://site.example/", "<h2 id='news'>News</h2><a href='#news'>ok</a><a href='#nwes'>typo</a><a href='#'>up</a>");

        BrokenLink broken = Assert.Single((await CheckAsync()).Broken);

        Assert.Equal("no such place on the page", broken.Reason);
        Assert.Equal("#nwes", broken.Link.Fragment);
    }

    [Fact]
    public async Task Other_sites_are_checked_but_not_read()
    {
        _web.Page("https://site.example/", "<a href='https://other.example/'>other</a>")
            .Page("https://other.example/", "<a href='https://other.example/broken'>not our business</a>");

        Report report = await CheckAsync();

        Assert.Empty(report.Broken);
        Assert.Equal(["GET https://site.example/", "HEAD https://other.example/"], _web.Requests);
    }

    [Fact]
    public async Task A_page_that_moved_to_another_site_is_not_read()
    {
        // HttpClient follows the redirect, and leaves the last address in RequestMessage.
        _web.Page("https://site.example/", "<a href='/old'>old</a>")
            .On("https://site.example/old", _ => new HttpResponseMessage
            {
                Content = new StringContent("<a href='https://other.example/broken'>not our business</a>", Encoding.UTF8, "text/html"),
                RequestMessage = new HttpRequestMessage(HttpMethod.Get, "https://other.example/new"),
            });

        Report report = await CheckAsync();

        Assert.Empty(report.Broken);
        Assert.Equal(1, report.PagesRead);
    }

    [Fact]
    public async Task A_server_that_refuses_HEAD_gets_a_second_chance()
    {
        _web.Page("https://site.example/", "<a href='https://other.example/'>other</a>")
            .On("https://other.example/", request => new HttpResponseMessage(request.Method == HttpMethod.Head ? HttpStatusCode.MethodNotAllowed : HttpStatusCode.OK));

        Assert.Empty((await CheckAsync()).Broken);
    }

    [Fact]
    public async Task A_busy_server_is_asked_again_when_it_says_so()
    {
        int calls = 0;
        _web.On("https://site.example/", _ =>
        {
            if (++calls > 1) return new HttpResponseMessage { Content = new StringContent("<p>hello", Encoding.UTF8, "text/html") };
            var busy = new HttpResponseMessage(HttpStatusCode.TooManyRequests);
            busy.Headers.RetryAfter = new RetryConditionHeaderValue(TimeSpan.FromMilliseconds(1));
            return busy;
        });

        Report report = await CheckAsync();

        Assert.Empty(report.Broken);
        Assert.Equal(2, calls);
    }

    [Fact]
    public async Task A_site_that_does_not_answer_is_a_broken_link_not_a_crash()
    {
        _web.Page("https://site.example/", "<a href='https://gone.example/'>gone</a>")
            .On("https://gone.example/", _ => throw new HttpRequestException(HttpRequestError.NameResolutionError));

        Assert.Equal("no such site", Assert.Single((await CheckAsync()).Broken).Reason);
    }
}
```

```console
$ dotnet test
Passed!  - Failed:     0, Passed:     8, Skipped:     0, Total:     8
```

### Step 6: use it

Try it on a site that you run, or on one on your own computer:

```console
$ dotnet run --project Linkcheck -- http://127.0.0.1:8766/
http://127.0.0.1:8766/17
  http://127.0.0.1:8766/gone: 404 Not Found
http://127.0.0.1:8766/40
  http://127.0.0.1:8766/3#prices: no such place on the page
201 pages, 202 addresses, 2 broken links.
```

It exits with 1 if anything is broken, so a build can stop there.

> [!WARNING]
> A crawler can send hundreds of requests a minute. Point it at your own sites, or ask first. The links to other sites are only checked, never followed.

## How it works

### A channel and a team

A `Channel` is a queue that's made for several threads. `ReadAllAsync` waits until there's something to take, and ends when the channel is closed.

But who closes it? An empty queue isn't the end: a worker may be reading a page right now, and find ten more. So `_open` counts the pages that are waiting **or being read**. It goes up *before* a page enters the channel, and down after the page's links have been added. When it reaches 0, no more can come.

### Each address once

Two workers may take the same address at nearly the same moment. `TryAdd` lets exactly one of them win. The other one skips it.

What's stored isn't the answer but a `Task`: a promise of the answer. At the end every promise has been kept, and `await` gives you the result at once.

### HEAD, GET and patience

For a link to another site, we only want to know "is it there?" A `HEAD` request asks for the answer without the page. Some servers refuse it, and then we ask again with `GET`. With `ResponseHeadersRead`, even that doesn't download the page.

"429 Too Many Requests" and "503 Service Unavailable" mean *not now*, not *gone*. The server can say when to come back, in a header called `Retry-After`. We wait as long as it asks, up to 30 seconds, and try three times in all.

### Equal, but not the same

> [!PITFALL]
> `new Uri("https://site.example/#a") == new Uri("https://site.example/#b")` is `true`. `Uri` ignores what comes after the `#`. The first version of this lesson's code used `Distinct()`, and one of two links to the same page got lost. `DistinctBy(link => link.AbsoluteUri)` compares the text.

### A whole internet in a dictionary

`HttpClient` gives every request to an `HttpMessageHandler`. In the program, that's the one that talks to the network. In the tests, it's `FakeWeb`, which looks the answer up. The code in between can't tell the difference, and a test can make a server busy, slow or gone, just when it needs to.

## Challenge

> [!CHALLENGE]
> With `workers: 16`, a small server gets 16 requests at once. Make the checker polite: at most two requests to the same server at the same time, however many workers there are.
>
> `SemaphoreSlim` is a door that lets only so many through. How do you get one door for each server? And how do you prove in a test that it works?

> [!CHECK]
> 1. The queue is empty. Why isn't that enough to stop?
> 2. Why does `_open` go up before the address is written to the channel, not after?
> 3. When is `HEAD` better than `GET`?
> 4. What makes the tests independent of the internet?

## Solution: a door for each server

In `LinkChecker`:

```csharp
private const int AtOnce = 2;    // requests to one server at the same time

private readonly ConcurrentDictionary<string, SemaphoreSlim> _doors = new();    // one for each server
```

`WorkAsync` goes through the door before it asks:

```csharp
private async Task WorkAsync(Uri start, CancellationToken stop)
{
    await foreach (Uri address in _waiting.Reader.ReadAllAsync(stop))
    {
        var done = new TaskCompletionSource<Target>();
        if (_targets.TryAdd(address, done.Task))
        {
            SemaphoreSlim door = _doors.GetOrAdd(address.Authority, _ => new SemaphoreSlim(AtOnce));
            await door.WaitAsync(stop);
            try
            {
                done.SetResult(await CheckAsync(start, address, stop));
            }
            finally
            {
                door.Release();
            }
        }
        // The last one out turns off the light: no page is open, so no new ones can come.
        if (Interlocked.Decrement(ref _open) == 0) _waiting.Writer.Complete();
    }
}
```

The `finally` is important. If a worker left through an exception without `Release`, its place would be gone for good.

For the test, `FakeWeb` counts how many requests are going on, and takes a moment for each:

```csharp
public int MostAtOnce { get; private set; }
private readonly Lock _lock = new();
private int _now;

protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken stop)
{
    lock (_lock) MostAtOnce = Math.Max(MostAtOnce, ++_now);
    await Task.Delay(5, stop);
    lock (_lock) _now--;
```

At the end of the method, `return response;` is enough now, because it's `async`.

```csharp
[Fact]
public async Task A_server_never_gets_more_than_two_requests_at_once()
{
    _web.Page("https://site.example/", string.Concat(Enumerable.Range(0, 30).Select(i => $"<a href='/{i}'>{i}</a>")));
    for (int i = 0; i < 30; i++) _web.Page($"https://site.example/{i}", "");

    await new LinkChecker(new HttpClient(_web), workers: 8).RunAsync(new Uri("https://site.example/"));

    Assert.Equal(2, _web.MostAtOnce);
}
```

It asks for exactly 2, not "at most 2". That also proves that the workers really do work at the same time.

## Self-check answers

1. A worker may be reading a page that has more links on it.
2. Otherwise another worker could take the address, finish it and count down to 0 before we've counted it. The channel would close too early.
3. When you only want to know whether something is there. The answer has no content to download.
4. `HttpClient` gets a handler that answers from a dictionary.

## Checkpoint

- [ ] `dotnet test` passes.
- [ ] You've checked a site of your own, and know whether it has broken links.
- [ ] You can explain when the channel is closed, and by whom.

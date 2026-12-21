---
title: Unit testing
group: .NET platform
summary: Setting up an xUnit test project, Fact and Theory, the asserts you'll use, testing exceptions and async code, fakes versus mocks, test naming, and code coverage.
---
## Set up

```bash
dotnet new xunit -n PocketQuest.Tests
dotnet sln add PocketQuest.Tests
dotnet add PocketQuest.Tests reference PocketQuest.Core
dotnet test
```

Test the library project (`PocketQuest.Core`), not the console project: put logic in a class library so it's easy to test.

## Fact and Theory

```csharp
using Xunit;

public class DamageTests
{
    [Fact]                                               // one case
    public void Hit_reduces_hp()
    {
        var hero = new Hero("Ash", hp: 10);              // arrange
        hero.Hit(3);                                     // act
        Assert.Equal(7, hero.Hp);                        // assert
    }

    [Theory]                                             // many cases, same shape
    [InlineData(10, 3, 7)]
    [InlineData(10, 15, 0)]                              // never below zero
    [InlineData(5, 0, 5)]
    public void Hit_never_goes_negative(int start, int damage, int expected)
    {
        var hero = new Hero("Ash", hp: start);
        hero.Hit(damage);
        Assert.Equal(expected, hero.Hp);
    }
}
```

## Asserts you'll use

```csharp
Assert.Equal(expected, actual);           Assert.NotEqual(a, b);
Assert.True(cond);                        Assert.False(cond);
Assert.Null(x);                           Assert.NotNull(x);
Assert.Empty(list);                       Assert.Single(list);
Assert.Contains("Ash", names);            Assert.DoesNotContain(item, list);
Assert.Equal(0.3, 0.1 + 0.2, precision: 10);
Assert.InRange(score, 0, 100);
Assert.IsType<Dog>(pet);                  var d = Assert.IsType<Dog>(pet.Value);
Assert.Equivalent(new { Name = "Ash" }, hero);   // compares matching properties
```

## Exceptions and async

```csharp
[Fact]
public void Negative_damage_is_rejected()
{
    var hero = new Hero("Ash", hp: 10);
    var ex = Assert.Throws<ArgumentOutOfRangeException>(() => hero.Hit(-1));
    Assert.Equal("damage", ex.ParamName);
}

[Fact]
public async Task Loads_a_save()
{
    var store = new SaveStore(new InMemoryFiles());
    await store.SaveAsync("slot1", new Save(Level: 3));
    Save? back = await store.LoadAsync("slot1");
    Assert.Equal(3, back?.Level);
}

[Fact]
public async Task Missing_save_throws() =>
    await Assert.ThrowsAsync<FileNotFoundException>(() => new SaveStore(new InMemoryFiles()).LoadRequiredAsync("nope"));
```

## Fakes and mocks

Prefer a small hand-written **fake** that implements your interface:

```csharp
sealed class InMemoryFiles : IFiles
{
    private readonly Dictionary<string, string> _files = [];
    public Task WriteAsync(string path, string text) { _files[path] = text; return Task.CompletedTask; }
    public Task<string?> ReadAsync(string path) => Task.FromResult(_files.GetValueOrDefault(path));
}
```

Reach for a mocking library (NSubstitute, Moq) when you need to check that a call happened, or the interface is big:

```csharp
var mailer = Substitute.For<IMailer>();
new Signup(mailer).Register("ash@example.com");
mailer.Received(1).Send("ash@example.com", Arg.Any<string>());
```

For time, inject `TimeProvider` and use `FakeTimeProvider` (package `Microsoft.Extensions.TimeProvider.Testing`).

## Shared setup

```csharp
public class InventoryTests : IDisposable
{
    private readonly Inventory _inv = new();               // a new instance per test: tests stay independent
    public InventoryTests() => _inv.Add(new Item("Potion", 10));
    public void Dispose() { /* clean up temp files etc. */ }
}
```

## Running a subset

```bash
dotnet test --filter "FullyQualifiedName~Damage"      # names containing Damage
dotnet test --filter "Category=Slow"                  # with [Trait("Category", "Slow")]
dotnet test --logger "console;verbosity=detailed"
dotnet test --collect:"XPlat Code Coverage"           # coverage (coverlet.collector)
```

## Naming and shape

- One behaviour per test, named as a sentence: `Hit_never_goes_negative`.
- Arrange, act, assert, with a blank line between each.
- Test behaviour through public methods, not private details.
- A failing test should say what broke without opening the debugger.

> [!NOTE]
> MSTest and NUnit work the same way (`[TestMethod]`/`[Test]`, `[DataRow]`/`[TestCase]`). Pick whichever your team uses; this reference sticks to xUnit.

> [!TIP]
> Use `[Fact]` for one case and `[Theory]` with `[InlineData]` to run the same test over many inputs. `Assert.Throws<T>` checks that code fails the way you expect.

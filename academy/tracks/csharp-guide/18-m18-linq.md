---
title: "M18: LINQ"
group: "Part 3: Collections and functional C#"
summary: Filtering, projection, ordering, grouping, joining, aggregation, element operators, deferred execution and query syntax.
decks: [csharp]
labs: [csharp-linq-drills]
---
## What you'll learn

- What LINQ is, and how it builds on generics (M15), collections (M16) and lambdas (M17)
- Filtering, projecting and ordering: `Where`, `Select`, `OrderBy`, `ThenBy`, `Skip`, `Take`
- Grouping and counting: `GroupBy`, `CountBy`, `AggregateBy`, `ToDictionary`, `ToLookup`
- Combining sequences: `Join`, `SelectMany`, `Zip`
- Aggregates: `Count`, `Sum`, `Average`, `Min`, `Max`, `MinBy`, `MaxBy`, `Aggregate`
- `First` vs `Single` vs their `OrDefault` forms
- Deferred execution and the multiple-enumeration trap
- Query syntax, and when to use it

## Questions, not loops

**LINQ** (Language Integrated Query) is a set of extension methods on `IEnumerable<T>` in `System.Linq` (already imported in new projects). Each one takes a lambda and returns a new sequence, so you chain them into a pipeline that reads like the question you're asking.

```csharp
record Product(string Name, string Category, decimal Price, int Stock);

List<Product> products =
[
    new("Keyboard", "Peripherals", 49.99m, 12),
    new("Mouse", "Peripherals", 19.99m, 0),
    new("Monitor", "Displays", 189m, 4),
    new("Webcam", "Peripherals", 59m, 7),
    new("Laptop stand", "Accessories", 29.5m, 20),
];

// "Names of in-stock peripherals, cheapest first"
var names = products
    .Where(p => p.Category == "Peripherals" && p.Stock > 0)
    .OrderBy(p => p.Price)
    .Select(p => p.Name);

Console.WriteLine(string.Join(", ", names));   // Keyboard, Webcam
```

The same with loops needs a temporary list, a sort with a comparison and a second loop. LINQ works on anything enumerable: arrays, lists, dictionaries, sets, `File.ReadLines`, and (in A8) database tables.

> [!PYTHON]
> `Where` is a comprehension's `if`, `Select` is its expression, `OrderBy` is `sorted(key=…)`, `GroupBy` is `itertools.groupby` without the need to sort first, and the whole chain is lazy, like a generator expression.

## Filter, project, order, page

```csharp
var cheap = products.Where(p => p.Price < 50m);
var labels = products.Select(p => $"{p.Name} ({p.Price:C})");
var withIndex = products.Select((p, i) => $"{i + 1}. {p.Name}");
var summaries = products.Select(p => new { p.Name, Value = p.Price * p.Stock });   // anonymous type

var sorted = products
    .OrderBy(p => p.Category)
    .ThenByDescending(p => p.Price);          // second key, only to break ties

var page2 = products.OrderBy(p => p.Name).Skip(2).Take(2);   // paging
var distinctCats = products.Select(p => p.Category).Distinct();
var firstPerCategory = products.DistinctBy(p => p.Category);   // first of each category
```

> [!PITFALL]
> `.OrderBy(a).OrderBy(b)` sorts by `b` only, throwing away the first sort. Use `.OrderBy(a).ThenBy(b)`.

## Element operators: First, Single, and friends

| Method | Returns | When there's no match | When there are several |
|---|---|---|---|
| `First(pred)` | the first match | throws | the first |
| `FirstOrDefault(pred)` | the first match | `default` (`null`/`0`) | the first |
| `Single(pred)` | the only match | throws | **throws** |
| `SingleOrDefault(pred)` | the only match | `default` | **throws** |
| `Last`, `ElementAt(i)` | … | throws | — |

```csharp
var monitor = products.First(p => p.Category == "Displays");
var tablet = products.FirstOrDefault(p => p.Name == "Tablet");      // null
var fallback = products.FirstOrDefault(p => p.Name == "Tablet",
    new Product("None", "-", 0, 0));                                 // custom default
```

Use `Single` when "exactly one" is a rule you want enforced (looking up by a unique id); use `First` when you only want the first of possibly many.

## Aggregates

```csharp
int count = products.Count(p => p.Stock == 0);              // 1
decimal stockValue = products.Sum(p => p.Price * p.Stock);
decimal avg = products.Average(p => p.Price);
decimal maxPrice = products.Max(p => p.Price);              // the value: 189
Product priciest = products.MaxBy(p => p.Price)!;           // the item: Monitor
bool anyOut = products.Any(p => p.Stock == 0);
bool allPriced = products.All(p => p.Price > 0);
string csv = products.Select(p => p.Name).Aggregate((a, b) => $"{a},{b}");
```

> [!PITFALL]
> `Average`, `Max` and `Min` throw `InvalidOperationException` on an empty sequence of non-nullable numbers. Check `Any()` first, or use `DefaultIfEmpty()`: `xs.DefaultIfEmpty(0).Average()`.

## Grouping

```csharp
foreach (var group in products.GroupBy(p => p.Category))
{
    Console.WriteLine($"{group.Key}: {group.Count()} products, {group.Sum(p => p.Stock)} in stock");
    foreach (var p in group) Console.WriteLine($"  {p.Name}");
}

var perCategory = products.GroupBy(p => p.Category)
    .Select(g => new { Category = g.Key, Cheapest = g.MinBy(p => p.Price)!.Name })
    .OrderBy(x => x.Category);
```

Shortcuts (.NET 9+):

```csharp
foreach (var (category, n) in products.CountBy(p => p.Category))
    Console.WriteLine($"{category}: {n}");

var valueByCategory = products.AggregateBy(
    keySelector: p => p.Category,
    seed: 0m,
    func: (total, p) => total + p.Price * p.Stock);
```

Turning results into lookups:

```csharp
Dictionary<string, Product> byName = products.ToDictionary(p => p.Name);   // throws on duplicate keys
ILookup<string, Product> byCategory = products.ToLookup(p => p.Category);
foreach (var p in byCategory["Peripherals"]) Console.WriteLine(p.Name);   // missing key: empty, no exception
HashSet<string> categories = products.Select(p => p.Category).ToHashSet();
```

## Joining and flattening

```csharp
record Order(int Id, string Customer, string ProductName, int Quantity);

List<Order> orders = [new(1, "Ada", "Monitor", 2), new(2, "Ken", "Mouse", 1), new(3, "Ada", "Webcam", 1)];

var lines = orders.Join(products,
    o => o.ProductName,                 // key on the left
    p => p.Name,                        // key on the right
    (o, p) => new { o.Customer, p.Name, Total = p.Price * o.Quantity });

var spendPerCustomer = lines.GroupBy(l => l.Customer)
    .Select(g => (Customer: g.Key, Spent: g.Sum(l => l.Total)));

// SelectMany flattens "a list of lists"
string[] sentences = ["the cat sat", "the dog ran"];
var allWords = sentences.SelectMany(s => s.Split(' ')).Distinct();   // the, cat, sat, dog, ran

// Zip pairs two sequences item by item
string[] days = ["Mon", "Tue", "Wed"];
int[] sales = [12, 30, 18];
var report = days.Zip(sales, (d, s) => $"{d}: {s}");
```

.NET 10 also adds `LeftJoin` and `RightJoin` for outer joins; before that, an outer join needs `GroupJoin` with `SelectMany` and `DefaultIfEmpty`.

## Deferred execution

Most LINQ methods don't do any work when you call them. They return a **recipe** that runs each time you enumerate it (with `foreach`, `ToList()`, `Count()`, …).

```csharp
var stockList = new List<int> { 1, 2, 3 };
var big = stockList.Where(n => n > 1);        // nothing has run yet
stockList.Add(10);
Console.WriteLine(string.Join(",", big));     // 2,3,10: it ran just now, and saw the 10
```

That's powerful (pipelines over huge files never load everything into memory) but has two traps:

> [!PITFALL]
> **Multiple enumeration.** Every `foreach`, `Count()` or `Any()` on a deferred query runs the whole pipeline again. If the source is slow (a file, a web call, a database) or random, materialize once with `.ToList()` or `.ToArray()` and reuse the list.

```csharp
var expensive = File.ReadLines("orders.csv").Skip(1).Select(ParseOrder);
// Bad: reads the file three times
// if (expensive.Any()) Console.WriteLine($"{expensive.Count()} orders, max {expensive.Max(o => o.Total)}");

var parsed = expensive.ToList();              // read once
```

Methods that return a single value (`Count`, `Sum`, `First`, `ToList`, `ToDictionary`, `Any`) run immediately.

## Query syntax

C# has a SQL-like alternative syntax that compiles to the same method calls:

```csharp
var inStock =
    from p in products
    where p.Stock > 0
    orderby p.Price descending
    select new { p.Name, p.Price };

var grouped =
    from p in products
    group p by p.Category into g
    select new { Category = g.Key, Count = g.Count() };
```

Query syntax reads well for joins and `let` (naming an intermediate value). Method syntax is more common, has more operators (`Take`, `MaxBy`, `CountBy` have no query keyword) and is what you'll see in most codebases. Mixing is fine: `(from p in products where p.Stock > 0 select p).Count()`.

## Practice

**1.** From `int[] nums = [5, 3, 8, 1, 9, 2]`, get the squares of the even numbers, largest first.

:::solution
```csharp
int[] nums = [5, 3, 8, 1, 9, 2];
var result = nums.Where(n => n % 2 == 0).Select(n => n * n).OrderDescending();
Console.WriteLine(string.Join(", ", result));    // 64, 4
```
:::

**2.** Given a list of words, build a `Dictionary<char, int>` of how many words start with each letter, ignoring case.

:::solution
```csharp
string[] words = ["Apple", "avocado", "banana", "Blueberry", "cherry", "apricot"];
var byLetter = words.CountBy(w => char.ToLowerInvariant(w[0])).ToDictionary();
foreach (var (letter, n) in byLetter) Console.WriteLine($"{letter}: {n}");   // a: 3, b: 2, c: 1
```
:::

**3.** What does this print, and why?

```csharp
var numbers = new List<int> { 1, 2, 3 };
var doubled = numbers.Select(n => { Console.Write("*"); return n * 2; });
Console.WriteLine(doubled.Count());
Console.WriteLine(doubled.Sum());
```

:::answer
`***3` then `***12`. The `Select` is deferred, so its lambda runs once per item **each time** the query is enumerated. `Count()` and `Sum()` each enumerate it, so the stars print twice. A `.ToList()` after `Select` would run it once.
:::

## Project: Sales analytics

> [!PROJECT]
> Generate 200 orders with a seeded `Random(42)` (so everyone gets the same data): order id, date in 2026, customer (from 8 names), region (North, South, East, West), product (from a small catalogue with category and unit price) and quantity 1–5. Then answer these 12 questions with LINQ, one query each, and print the answers neatly:
> 1. Total revenue.
> 2. Number of orders and average order value.
> 3. Top 3 customers by revenue.
> 4. Revenue by month (Jan–Dec, in order, including months with no orders).
> 5. Best-selling product by units.
> 6. Best category in each region.
> 7. The largest single order (with customer and product).
> 8. Customers who ordered from every category.
> 9. Each customer's first order date.
> 10. Regions ranked by average order value.
> 11. Products never ordered in the East.
> 12. The longest run of consecutive days with at least one order.

:::hint
Make an `OrderLine` record that already has `Category` and `Total` (join the catalogue once when generating). Every later query gets simpler.
:::

:::hint
Q4: start from `Enumerable.Range(1, 12)` and look up each month in a dictionary of totals, defaulting to 0. Q8: compare each customer's `Select(o => o.Category).ToHashSet()` with the full set of categories using `SetEquals`. Q12: take the distinct sorted dates and walk them once, counting while each date is the previous one plus a day (a plain loop is fine for this one; LINQ isn't always the best tool).
:::

:::solution Project solution
```csharp
using System.Globalization;

var catalogue = new Product[]
{
    new("Laptop", "Computers", 1199m), new("Monitor", "Computers", 249m),
    new("Keyboard", "Accessories", 59m), new("Mouse", "Accessories", 25m),
    new("Headset", "Audio", 89m), new("Speaker", "Audio", 129m),
    new("Desk", "Furniture", 349m), new("Chair", "Furniture", 279m),
};
string[] customers = ["Ada", "Ken", "Lin", "Sam", "Mia", "Raj", "Zoe", "Tom"];
string[] regions = ["North", "South", "East", "West"];

var rng = new Random(42);
var start = new DateOnly(2026, 1, 1);
List<OrderLine> orders = [.. Enumerable.Range(1, 200).Select(id =>
{
    var product = catalogue[rng.Next(catalogue.Length)];
    return new OrderLine(id, start.AddDays(rng.Next(365)), customers[rng.Next(customers.Length)],
        regions[rng.Next(regions.Length)], product.Name, product.Category, rng.Next(1, 6), product.Price);
})];

var culture = CultureInfo.GetCultureInfo("en-US");
string Money(decimal m) => m.ToString("C0", culture);
void Q(int n, string question, object answer) => Console.WriteLine($"{n,2}. {question}: {answer}");

// 1
Q(1, "Total revenue", Money(orders.Sum(o => o.Total)));

// 2
Q(2, "Orders / average order value", $"{orders.Count} / {Money(orders.Average(o => o.Total))}");

// 3
var top3 = orders.GroupBy(o => o.Customer)
    .Select(g => (Customer: g.Key, Revenue: g.Sum(o => o.Total)))
    .OrderByDescending(x => x.Revenue).Take(3);
Q(3, "Top 3 customers", string.Join(", ", top3.Select(x => $"{x.Customer} {Money(x.Revenue)}")));

// 4
var byMonth = orders.GroupBy(o => o.Date.Month).ToDictionary(g => g.Key, g => g.Sum(o => o.Total));
var months = Enumerable.Range(1, 12)
    .Select(m => $"{culture.DateTimeFormat.GetAbbreviatedMonthName(m)} {Money(byMonth.GetValueOrDefault(m))}");
Q(4, "Revenue by month", "\n    " + string.Join("\n    ", months));

// 5
var bestProduct = orders.GroupBy(o => o.Product).MaxBy(g => g.Sum(o => o.Quantity))!;
Q(5, "Best-selling product (units)", $"{bestProduct.Key} ({bestProduct.Sum(o => o.Quantity)})");

// 6
var bestPerRegion = orders.GroupBy(o => o.Region).OrderBy(g => g.Key)
    .Select(g => $"{g.Key}: {g.GroupBy(o => o.Category).MaxBy(c => c.Sum(o => o.Total))!.Key}");
Q(6, "Best category per region", string.Join(", ", bestPerRegion));

// 7
var biggest = orders.MaxBy(o => o.Total)!;
Q(7, "Largest order", $"#{biggest.Id} {biggest.Customer}, {biggest.Quantity} x {biggest.Product} = {Money(biggest.Total)}");

// 8
var allCategories = catalogue.Select(p => p.Category).ToHashSet();
var everyCategory = orders.GroupBy(o => o.Customer)
    .Where(g => g.Select(o => o.Category).ToHashSet().SetEquals(allCategories))
    .Select(g => g.Key).Order();
Q(8, "Ordered from every category", string.Join(", ", everyCategory));

// 9
var firstOrders = orders.GroupBy(o => o.Customer).OrderBy(g => g.Key)
    .Select(g => $"{g.Key} {g.Min(o => o.Date):MMM d}");
Q(9, "First order per customer", string.Join(", ", firstOrders));

// 10
var regionsByAov = orders.GroupBy(o => o.Region)
    .Select(g => (Region: g.Key, Aov: g.Average(o => o.Total)))
    .OrderByDescending(x => x.Aov);
Q(10, "Regions by average order value", string.Join(", ", regionsByAov.Select(x => $"{x.Region} {Money(x.Aov)}")));

// 11
var soldInEast = orders.Where(o => o.Region == "East").Select(o => o.Product).ToHashSet();
var neverEast = catalogue.Select(p => p.Name).Where(name => !soldInEast.Contains(name));
Q(11, "Never ordered in the East", neverEast.Any() ? string.Join(", ", neverEast) : "(none)");

// 12
var days = orders.Select(o => o.Date).Distinct().Order().ToList();
int best = 1, run = 1;
for (int i = 1; i < days.Count; i++)
{
    run = days[i] == days[i - 1].AddDays(1) ? run + 1 : 1;
    best = Math.Max(best, run);
}
Q(12, "Longest run of consecutive order days", $"{best} days");
```

```csharp
public sealed record Product(string Name, string Category, decimal Price);

public sealed record OrderLine(int Id, DateOnly Date, string Customer, string Region,
    string Product, string Category, int Quantity, decimal UnitPrice)
{
    public decimal Total => UnitPrice * Quantity;
}
```

Your numbers will match these exactly, because the data comes from `Random(42)`:

```text
 1. Total revenue: $196,382
 2. Orders / average order value: 200 / $982
 3. Top 3 customers: Ken $37,220, Tom $37,092, Ada $24,338
 4. Revenue by month:
    Jan $13,571
    Feb $27,557
    Mar $14,072
    Apr $16,551
    May $15,083
    Jun $27,442
    Jul $14,664
    Aug $13,164
    Sep $17,048
    Oct $10,852
    Nov $8,476
    Dec $17,902
 5. Best-selling product (units): Headset (114)
 6. Best category per region: East: Computers, North: Computers, South: Computers, West: Computers
 7. Largest order: #76 Tom, 5 x Laptop = $5,995
 8. Ordered from every category: Ada, Ken, Lin, Mia, Raj, Sam, Tom, Zoe
 9. First order per customer: Ada Jan 2, Ken Jan 2, Lin Jan 5, Mia Jan 26, Raj Jan 17, Sam Jan 4, Tom Jan 7, Zoe Jan 24
10. Regions by average order value: West $1,171, South $1,148, East $907, North $747
11. Never ordered in the East: (none)
12. Longest run of consecutive order days: 7 days
```
:::

> [!CHALLENGE]
> Read the orders from a CSV file instead (`File.ReadLines(path).Skip(1).Select(Parse)`), and add a `--month 2026-06` option that filters every answer to one month. Notice how a single `Where` at the start of the pipeline is all it takes.

## Quick reference

| Task | Method |
|---|---|
| Filter | `Where(x => …)` |
| Transform | `Select(x => …)`, `SelectMany(x => …)` |
| Sort | `OrderBy`, `OrderByDescending`, `ThenBy`, `Order()` |
| Page | `Skip(n)`, `Take(n)`, `Chunk(size)` |
| Unique | `Distinct()`, `DistinctBy(x => key)` |
| Group / count | `GroupBy`, `CountBy`, `AggregateBy`, `ToLookup` |
| Combine | `Join`, `LeftJoin` (.NET 10), `Zip`, `Concat`, `Union`, `Intersect`, `Except` |
| Test | `Any`, `All`, `Contains` |
| One item | `First`, `FirstOrDefault`, `Single`, `Last`, `ElementAt` |
| Numbers | `Count`, `Sum`, `Average`, `Min`, `Max`, `MinBy`, `MaxBy`, `Aggregate` |
| Materialize | `ToList`, `ToArray`, `ToDictionary`, `ToHashSet` |

## Self-check

**Q1.** When does a LINQ query like `list.Where(x => x > 3)` actually run?

:::answer
When it's enumerated: a `foreach`, or a method that needs the results (`ToList`, `Count`, `Sum`, `First`…). Creating it only builds the pipeline, and each enumeration runs it again.
:::

**Q2.** You're looking up a customer by a unique id. `First` or `Single`?

:::answer
`Single` (or `SingleOrDefault`): it enforces that the id really is unique, throwing if two records share it, which surfaces a data bug instead of silently picking one.
:::

**Q3.** What's the difference between `Max(p => p.Price)` and `MaxBy(p => p.Price)`?

:::answer
`Max` returns the largest *price* (a `decimal`). `MaxBy` returns the *product* with the largest price.
:::

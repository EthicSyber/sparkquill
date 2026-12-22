---
title: "J20: this, prototypes and classes"
group: "Part 4: Deeper JavaScript"
summary: How this is decided, call/apply/bind, arrow functions and this, prototypes, classes, private fields, getters, static, inheritance.
decks: [web-dev]
---
## What you'll learn

- How JavaScript decides what `this` is, and the bug that catches everyone
- `call`, `apply` and `bind`, and why arrow functions don't have their own `this`
- Prototypes: how objects share methods
- Classes: constructors, methods, `#private` fields, getters and setters, `static`
- Inheritance with `extends` and `super`
- When a class is the right tool, and when plain objects and functions are better

## What `this` is

Inside a function, `this` usually means "the object this was called on". It's decided **when the function is called**, not where it's written:

```js run
const plant = {
  name: "Basil",
  describe() {
    return `${this.name} needs water`;     // this = the object before the dot
  },
};
console.log(plant.describe());             // Basil needs water

const other = { name: "Mint", describe: plant.describe };
console.log(other.describe());             // Mint needs water: same function, different this

const loose = plant.describe;              // no dot when it's called, so this isn't plant
console.log(loose());                      // " needs water": this is window, and window.name is ""

class Timer {
  seconds = 0;
  tick() { this.seconds += 1; }
}
const timer = new Timer();
const tick = timer.tick;                   // the same mistake inside a class
try {
  tick();
} catch (error) {
  console.log(error.name, "|", error.message);
}
```

- `plant.describe()`: the object before the dot is `this`, so `this.name` is "Basil".
- `other.describe()`: the same function, called on `other`, gets `other`.
- `loose()`: no dot, so no object. In a classic script, `this` falls back to `window` (whose `name` happens to be an empty string), giving the strange " needs water".
- Classes and modules use **strict mode**, where a call with no object gets `this` as `undefined`, so `tick()` fails loudly instead. That's better: the bug shows itself.

This "lost `this`" happens whenever you pass a method somewhere to be called later: `setTimeout(timer.tick, 1000)`, `button.addEventListener("click", timer.tick)`, `array.forEach(obj.method)`. The function is passed without its object.

The rules, in order:

| How it's called | `this` is |
|---|---|
| `new Thing()` | the new object |
| `fn.call(obj)`, `fn.apply(obj)`, or a function from `fn.bind(obj)` | `obj` |
| `obj.fn()` | `obj` |
| `fn()` | `undefined` in strict code (`window` in a classic script) |

**Arrow functions** don't follow these rules at all: they have no `this` of their own, and use the `this` of the code around them.

## `call`, `apply` and `bind`

```js run
function introduce(greeting, punctuation) {
  return `${greeting}, I'm ${this.name}${punctuation}`;
}
const sam = { name: "Sam" };

console.log(introduce.call(sam, "Hi", "!"));        // Hi, I'm Sam!
console.log(introduce.apply(sam, ["Hello", "."]));  // Hello, I'm Sam.

const samSays = introduce.bind(sam);                // a new function with this fixed
console.log(samSays("Hey", "?"));                   // Hey, I'm Sam?

class Counter {
  count = 0;
  constructor() {
    this.addBound = this.add.bind(this);            // fixed copy, safe to pass around
  }
  add() { this.count += 1; }
  addArrow = () => { this.count += 1; };            // arrow in a field: this is always this object
}
const c = new Counter();
[1, 2, 3].forEach(c.addBound);                      // passed as a callback: still works
[1, 2].forEach(c.addArrow);
console.log(c.count);                               // 5
```

- `call(thisValue, ...args)` and `apply(thisValue, [args])` call a function once with a chosen `this`.
- `bind(thisValue)` returns a **new function** with `this` fixed, which is safe to pass around as a callback.
- An arrow function stored in a class field (`addArrow = () => {...}`) is the other common fix: each object gets its own arrow, whose `this` is always that object.

## Arrows and `this`

Because arrows use the surrounding `this`, they're the natural choice for callbacks *inside* methods:

```js run
const garden = {
  name: "Allotment 7",
  plants: ["basil", "mint"],
  listWithArrow() {
    return this.plants.map(p => `${p} in ${this.name}`);     // arrow: uses listWithArrow's this
  },
  listWithFunction() {
    return this.plants.map(function (p) {
      return `${p} in ${this.name}`;                         // a normal function gets its own this
    });
  },
};
console.log(garden.listWithArrow());       // ["basil in Allotment 7", "mint in Allotment 7"]
console.log(garden.listWithFunction());    // ["basil in ", "mint in "]: this was window
```

The arrow inside `listWithArrow` sees the method's `this`, the garden. The `function` inside `listWithFunction` is called by `map` with no object, so it gets its own `this` (here `window`). The flip side: don't write *methods* as arrows in object literals, because then `this` isn't the object.

## Prototypes

Every object has a hidden link to another object, its **prototype**. When you read a property the object doesn't have, JavaScript looks on the prototype, then on *its* prototype, and so on: the **prototype chain**.

```js run
const animal = {
  breathe() { return `${this.name} breathes`; },
};
const dog = Object.create(animal);        // dog's prototype is animal
dog.name = "Rex";
dog.bark = function () { return "Woof"; };

console.log(dog.bark());                  // Woof: dog's own property
console.log(dog.breathe());               // Rex breathes: found on the prototype
console.log(Object.hasOwn(dog, "breathe"), Object.hasOwn(dog, "name"));   // false true
console.log(Object.getPrototypeOf(dog) === animal);                      // true

// Arrays work the same way: map lives on Array.prototype, shared by every array.
const list = [1, 2];
console.log(Object.hasOwn(list, "map"), list.map === Array.prototype.map); // false true
console.log(Object.getPrototypeOf(Array.prototype) === Object.prototype);  // true: the chain goes on
console.log(Object.getPrototypeOf(Object.prototype));                      // null: the end
```

- `dog` doesn't have `breathe`, so JavaScript found it on `animal`, and called it with `this` as `dog`.
- `Object.hasOwn(obj, key)` asks whether a property is the object's *own*.
- This is how every array has `map` without each one storing a copy: it lives once, on `Array.prototype`.
- The chain ends at `Object.prototype`, whose prototype is `null`.

You'll rarely use `Object.create` yourself, but it explains what classes really do.

## Classes

A **class** is a tidy way to make many objects of the same shape, with shared methods:

```js run
class Plant {
  static #count = 0;                         // shared by the class, private
  #waterings = [];                           // private: one per object

  constructor(name, daysBetweenWatering) {
    if (!name) throw new TypeError("A plant needs a name");
    this.name = name;                        // public
    this.daysBetweenWatering = daysBetweenWatering;
    Plant.#count += 1;
  }

  water(date) {
    this.#waterings.push(date);
    return this;                             // returning this lets calls be chained
  }

  get lastWatered() {                        // read like a property
    return this.#waterings.at(-1) ?? null;
  }

  set daysBetweenWatering(days) {            // runs on assignment
    if (!Number.isInteger(days) || days < 1) throw new RangeError(`Bad watering gap: ${days}`);
    this._days = days;
  }
  get daysBetweenWatering() { return this._days; }

  static get count() { return Plant.#count; }
  static fromLine(line) {                    // a "factory": another way to make one
    const [name, days] = line.split(",");
    return new Plant(name.trim(), Number(days));
  }
}

const basil = new Plant("Basil", 2).water("2026-12-20").water("2026-12-22");
console.log(basil.lastWatered);              // 2026-12-22
const mint = Plant.fromLine("Mint, 3");
console.log(mint.name, mint.daysBetweenWatering, Plant.count);   // Mint 3 2
try {
  mint.daysBetweenWatering = 0;
} catch (error) {
  console.log(error.message);                // Bad watering gap: 0
}
console.log(Object.keys(basil));             // ["name", "_days"]: #waterings isn't a property
console.log(typeof Plant, Object.getPrototypeOf(basil) === Plant.prototype);   // function true
```

- `constructor` runs when you call `new Plant(...)`, and sets the new object up. Check arguments there, so an object can't start out broken.
- Methods (`water`) are stored once on `Plant.prototype` and shared, exactly as in the last section: a class is a nicer way to write prototypes. `typeof Plant` is `"function"`.
- **`#private`** fields and methods can only be used by code inside the class body. They aren't properties at all (`Object.keys` doesn't list them), and trying to use one from outside is a syntax error.
- A **getter** (`get lastWatered()`) runs when the property is read; a **setter** runs when it's assigned, and is a good place for checks. The constructor's `this.daysBetweenWatering = ...` goes through the setter too.
- **`static`** members belong to the class itself, not to each object: `Plant.count`, `Plant.fromLine(...)`. A static method that builds objects is often called a **factory**.
- Returning `this` from a method lets calls be chained: `new Plant(...).water(...).water(...)`.

The `_days` property in the example shows the older convention: an underscore meant "please treat as private", but nothing stopped anyone using it. `#` actually enforces it.

## Inheritance

`extends` makes one class build on another:

```js run
class Plant {
  constructor(name) { this.name = name; }
  describe() { return `${this.name} is a plant`; }
}

class Herb extends Plant {
  constructor(name, flavour) {
    super(name);                               // must run before using this
    this.flavour = flavour;
  }
  describe() {
    return `${super.describe()} with a ${this.flavour} taste`;   // the parent's version, extended
  }
}

const mint = new Herb("Mint", "fresh");
console.log(mint.describe());                  // Mint is a plant with a fresh taste
console.log(mint instanceof Herb, mint instanceof Plant);   // true true
console.log(Object.getPrototypeOf(Herb.prototype) === Plant.prototype);   // true: it's the prototype chain

class Broken extends Plant {
  constructor(name) {
    this.name = name;                          // this before super
  }
}
try {
  new Broken("x");
} catch (error) {
  console.log(error.name);                     // ReferenceError
}
```

- `super(...)` calls the parent's constructor, and **must** come before any use of `this` in the child's constructor.
- A method with the same name **overrides** the parent's. `super.describe()` calls the parent's version, so the child can add to it instead of repeating it.
- `instanceof` checks the prototype chain, so a `Herb` is also a `Plant`.

Use inheritance sparingly. It fits a true "is a kind of" relationship with shared behaviour, like a savings account being a kind of bank account. Long chains of classes are hard to change, and often a class that **holds** another object (composition) is simpler.

## Classes or plain objects?

| Use | When |
|---|---|
| A plain object (`{ ... }`) | data: a todo, a setting, something you'll turn into JSON |
| Functions | logic that takes data and returns data (J18's pure functions) |
| A closure (J19) | one-off private state, such as `debounce` |
| A class | many objects with the same behaviour and rules to protect, such as accounts |

JavaScript doesn't require classes for anything, and plenty of good code uses none. Reach for one when you have objects with **rules that must always hold** (a balance never negative) and behaviour that goes with the data.

## Practice

**1. Lost again.** Why does `setTimeout(timer.tick, 1000)` fail, and what are two fixes?

:::answer
`setTimeout` receives the function without its object, so when it calls it, `this` isn't `timer`. Fixes: `setTimeout(() => timer.tick(), 1000)`, or `setTimeout(timer.tick.bind(timer), 1000)` (or define `tick` as an arrow in a class field).
:::

**2. Temperature.** Write a `Temperature` class that stores Celsius privately, has `celsius` and `fahrenheit` getters and setters, refuses temperatures below absolute zero (-273.15 °C), and has a `static fromFahrenheit(f)` factory.

:::solution
```js run
class Temperature {
  #celsius;
  constructor(celsius) { this.celsius = celsius; }       // goes through the setter's check

  get celsius() { return this.#celsius; }
  set celsius(value) {
    if (typeof value !== "number" || value < -273.15) throw new RangeError(`Impossible temperature: ${value}`);
    this.#celsius = value;
  }
  get fahrenheit() { return this.#celsius * 9 / 5 + 32; }
  set fahrenheit(value) { this.celsius = (value - 32) * 5 / 9; }

  static fromFahrenheit(f) {
    const t = new Temperature(0);
    t.fahrenheit = f;
    return t;
  }
}

const greenhouse = new Temperature(25);
console.log(greenhouse.fahrenheit);                  // 77
greenhouse.fahrenheit = 50;
console.log(greenhouse.celsius);                     // 10
console.log(Temperature.fromFahrenheit(212).celsius);   // 100
try {
  greenhouse.celsius = -300;
} catch (error) {
  console.log(error.message);                        // Impossible temperature: -300
}
```

The `fahrenheit` setter converts and assigns to `celsius`, so the absolute-zero check is written once and applies both ways.
:::

**3. Class or not?** You're storing a list of recipes to save as JSON and show on a page. Class or plain objects?

:::answer
Plain objects: they're data, and `JSON.stringify` and `JSON.parse` work with plain objects directly. Classes would need converting back after loading, for no gain.
:::

## Project: Bank account

> [!PROJECT]
> In `~/CodingLab/javascript/j20/bank.js`, write:
> 1. A `BankAccount` class with an owner, an account number from a private static counter, and a **private** balance that can only change through `deposit` and `withdraw`.
> 2. Checks: amounts must be positive numbers of pounds with no fractions of a penny; withdrawing more than the balance throws a custom `InsufficientFundsError`.
> 3. A read-only `balance`, a `history` that callers can't change, and a readable `toString()`.
> 4. A `SavingsAccount` subclass with an interest rate and a limit on withdrawals per month, and an `endOfMonth()` method that adds a month's interest and resets the limit.
> 5. Tests for every rule.

:::hint
Store money as whole pence, not pounds: `0.1 + 0.2` isn't exactly `0.3` in JavaScript (J2), but `10 + 20` is exactly `30`. Convert at the edges: pounds in, pence inside, pounds out. Give `BankAccount` a `checkWithdrawal(pence)` method that does nothing; `SavingsAccount` can override it to add its own rule, which runs before any money moves.
:::

:::solution Project solution
```js run
const gbp = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" });

class InsufficientFundsError extends Error {
  constructor(needed, available) {
    super(`Not enough money: tried ${gbp.format(needed / 100)}, have ${gbp.format(available / 100)}`);
    this.name = "InsufficientFundsError";
  }
}

class BankAccount {
  static #nextNumber = 1001;
  #balance = 0;                         // in pence: whole numbers, so no rounding errors
  #history = [];

  constructor(owner) {
    if (typeof owner !== "string" || owner.trim() === "") throw new TypeError("An account needs an owner");
    this.owner = owner.trim();
    this.number = BankAccount.#nextNumber++;
  }

  static #pence(amount) {
    if (typeof amount !== "number" || !Number.isFinite(amount) || amount <= 0) {
      throw new RangeError(`Amounts must be a positive number of pounds, not ${amount}`);
    }
    const pence = Math.round(amount * 100);
    if (Math.abs(pence - amount * 100) > 1e-6) throw new RangeError(`No fractions of a penny: ${amount}`);
    return pence;
  }

  deposit(amount) {
    const pence = BankAccount.#pence(amount);
    this.#balance += pence;
    this.#history.push({ type: "deposit", pence });
    return this;
  }

  withdraw(amount) {
    const pence = BankAccount.#pence(amount);
    this.checkWithdrawal(pence);          // a hook subclasses can add rules to
    if (pence > this.#balance) throw new InsufficientFundsError(pence, this.#balance);
    this.#balance -= pence;
    this.#history.push({ type: "withdrawal", pence });
    return this;
  }

  checkWithdrawal(pence) {}                // no extra rules for a basic account

  get balance() { return this.#balance / 100; }
  get history() { return this.#history.map(h => ({ ...h })); }   // copies
  toString() { return `${this.number} ${this.owner}: ${gbp.format(this.balance)}`; }
}

class SavingsAccount extends BankAccount {
  #withdrawalsLeft;

  constructor(owner, ratePercent, withdrawalsPerMonth = 3) {
    super(owner);
    if (!(ratePercent >= 0 && ratePercent <= 20)) throw new RangeError(`Rate must be 0 to 20%, not ${ratePercent}`);
    this.ratePercent = ratePercent;
    this.withdrawalsPerMonth = withdrawalsPerMonth;
    this.#withdrawalsLeft = withdrawalsPerMonth;
  }

  checkWithdrawal(pence) {
    if (this.#withdrawalsLeft === 0) throw new Error("No withdrawals left this month");
    super.checkWithdrawal(pence);
  }

  withdraw(amount) {
    super.withdraw(amount);               // only counts if the withdrawal worked
    this.#withdrawalsLeft -= 1;
    return this;
  }

  endOfMonth() {
    const interest = Math.round(this.balance * 100 * this.ratePercent / 100 / 12) / 100;
    if (interest > 0) this.deposit(interest);
    this.#withdrawalsLeft = this.withdrawalsPerMonth;
    return interest;
  }

  toString() { return `${super.toString()} (savings, ${this.ratePercent}%)`; }
}

// ----- tests -----
const current = new BankAccount("Sam Rivera").deposit(50).withdraw(12.5);
console.log(String(current));                       // 1001 Sam Rivera: £37.50

console.log(0.1 + 0.2);                             // 0.30000000000000004: why we count pence
const pennies = new BankAccount("Alex").deposit(0.1).deposit(0.2);
console.log(pennies.balance);                       // 0.3

for (const bad of [() => current.withdraw(100), () => current.deposit(-5), () => current.deposit(1.005), () => new BankAccount(" ")]) {
  try { bad(); } catch (error) { console.log(`${error.name}: ${error.message}`); }
}

current.balance = 1000000;                          // no setter: ignored
console.log(current.balance, Object.keys(current)); // 37.5 ["owner", "number"]
current.history.push({ type: "deposit", pence: 999 });
console.log(current.history.length);                // 2: a copy was changed, not the account

const savings = new SavingsAccount("Sam Rivera", 4.5, 2).deposit(1200);
savings.withdraw(10).withdraw(10);
try { savings.withdraw(10); } catch (error) { console.log(error.message); }   // No withdrawals left this month
console.log(savings.endOfMonth(), String(savings)); // 4.43 1003 Sam Rivera: £1,184.43 (savings, 4.5%)
savings.withdraw(10);                               // allowed again after the month ends
console.log(savings instanceof BankAccount, savings.history.length);   // true 5
```

- The balance is in **pence**, so £0.10 plus £0.20 is exactly £0.30, where adding pounds as numbers gave `0.30000000000000004`.
- `#balance` and `#history` can't be touched from outside: assigning to `balance` was ignored, `Object.keys` shows only `owner` and `number`, and changing the copy from `history` left the account's own list alone.
- `InsufficientFundsError` extends `Error` and sets its `name`, so code can tell it apart from other errors (J22 goes further).
- `SavingsAccount` adds its rule by overriding `checkWithdrawal`, which the parent calls *before* moving money, and counts a withdrawal only after `super.withdraw` succeeds. A refused withdrawal therefore changes nothing.
- A month's interest on £1,180 at 4.5% is £4.425, rounded to the nearest penny: £4.43. A real bank's rounding rules would be in its terms; the point is that rounding happens once, on purpose.
:::

> [!CHALLENGE]
> Add `transfer(to, amount)` to `BankAccount`, so money moves between two accounts only if **both** steps can happen: if the withdrawal fails, nothing changes. Then add a `static fromJSON(data)` that rebuilds an account from saved data, checking every field.

## Quick reference

| You want | Write |
|---|---|
| A method's object | `this` (decided by how it's called) |
| Fix `this` for a callback | `() => obj.method()` or `obj.method.bind(obj)` |
| Call with a chosen `this` | `fn.call(obj, a, b)`, `fn.apply(obj, [a, b])` |
| A class | `class Name { constructor(...) { ... } method() { ... } }` |
| Private data | `#field`, `#method()` |
| Computed or checked properties | `get name() {}`, `set name(value) {}` |
| Belongs to the class | `static count`, `static fromLine(line) {}` |
| Inherit | `class Child extends Parent`, `super(...)`, `super.method()` |
| Own or inherited? | `Object.hasOwn(obj, "key")` |
| Kind of object | `obj instanceof Class` |

## Self-check

**1.** In `obj.method()`, what is `this`?

:::answer
`obj`, the object before the dot.
:::

**2.** Why do arrow functions work well as callbacks inside methods?

:::answer
They don't have their own `this`; they use the method's `this`, so the callback still sees the object.
:::

**3.** Where are a class's methods stored?

:::answer
Once, on the class's prototype (`ClassName.prototype`), shared by every object made from it.
:::

**4.** What's the difference between `#balance` and `_balance`?

:::answer
`#balance` is truly private: code outside the class can't use it at all. `_balance` is an ordinary property that's private only by convention.
:::

**5.** What must a subclass constructor do before using `this`?

:::answer
Call `super(...)`, which runs the parent's constructor; using `this` before it throws a `ReferenceError`.
:::

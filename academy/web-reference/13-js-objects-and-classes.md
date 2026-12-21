---
title: Objects and classes
group: JavaScript
summary: Object literals, reading and writing properties, destructuring, spread, Object.entries and friends, copying, getters, classes with private fields, inheritance and this.
---
## Object literals

```js
const key = 'level';
const hero = {
  name: 'Ada',
  hp: 10,
  'max-hp': 20,                 // quoted key
  [key]: 3,                     // computed key → level: 3
  greet() { return `I am ${this.name}`; },   // method shorthand
};

hero.name;            hero['max-hp'];      hero.mana ?? 0
hero.hp = 9;          delete hero['max-hp'];
'name' in hero;       Object.hasOwn(hero, 'name');
```

Shorthand: `const name = 'Bo'; const p = { name };` is `{ name: 'Bo' }`.

## Working with keys and values

```js run
const scores = { ada: 93, linus: 81, grace: 77 };
console.log(Object.keys(scores));
console.log(Object.values(scores).reduce((a, b) => a + b));
for (const [who, score] of Object.entries(scores)) console.log(`${who}: ${score}`);
const curved = Object.fromEntries(Object.entries(scores).map(([k, v]) => [k, Math.min(100, v + 5)]));
console.log(curved);
```

## Destructuring and spread

```js run
const user = { id: 7, name: 'Ada', address: { city: 'London' }, role: 'admin' };
const { name, address: { city }, role = 'user', ...rest } = user;
console.log(name, city, role, rest);                 // Ada London admin { id: 7 }

const updated = { ...user, name: 'Ada L.' };          // copy with a change
console.log(updated.name, user.name);
console.log(updated.address === user.address);        // true: spread is shallow
const deep = structuredClone(user);
console.log(deep.address === user.address);           // false
```

## Getters, setters and freezing

```js
const temp = {
  celsius: 20,
  get fahrenheit() { return this.celsius * 9 / 5 + 32; },
  set fahrenheit(f) { this.celsius = (f - 32) * 5 / 9; },
};
temp.fahrenheit = 212;     // celsius is now 100

const config = Object.freeze({ debug: false });   // shallow: nested objects can still change
```

## Classes

```js run
class Account {
  static #nextId = 1;
  #balance = 0;                                   // private: only code inside the class can touch it

  constructor(owner) {
    this.id = Account.#nextId++;
    this.owner = owner;
  }

  get balance() { return this.#balance; }

  deposit(amount) {
    if (!(amount > 0)) throw new RangeError('Deposit must be positive.');
    this.#balance += amount;
    return this;                                  // allows chaining
  }

  toString() { return `#${this.id} ${this.owner}: ${this.#balance.toFixed(2)}`; }
}

class Savings extends Account {
  constructor(owner, rate) {
    super(owner);                                 // must call before using this
    this.rate = rate;
  }
  addInterest() { return this.deposit(this.balance * this.rate); }
}

const s = new Savings('Ada', 0.05).deposit(100).addInterest();
console.log(String(s), s instanceof Account);
try { s.deposit(-5); } catch (e) { console.log(e.name, e.message); }
```

## `this`

`this` is decided by **how a function is called**, not where it's written:

| Call | `this` is |
|---|---|
| `obj.method()` | `obj` |
| `fn()` (plain call, in a module or class) | `undefined` |
| `new Fn()` | the new object |
| arrow function | whatever `this` was outside it |
| `fn.call(x)`, `fn.bind(x)` | `x` |

```js
class Timer {
  count = 0;
  start() {
    setInterval(() => this.count++, 1000);     // ✅ arrow keeps this
    // setInterval(function () { this.count++ }, 1000);   // ❌ this is undefined here
  }
}
const { start } = new Timer();   // ⚠ detached: start() now has this === undefined
```

> [!PITFALL]
> `this` is set by how a method is *called*, so it gets lost when you pass a method around as a callback (`button.onclick = player.heal`). Wrap it in an arrow function or use `bind`. Fields that start with `#` are truly private: code outside the class can't read them at all.

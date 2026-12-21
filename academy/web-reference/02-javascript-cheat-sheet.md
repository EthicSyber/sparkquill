---
title: JavaScript cheat sheet
group: Start here
summary: The shape of every common JavaScript construct on one page, from variables and loops to classes, modules, promises and the DOM.
---
## Variables and values

```js
const name = 'Ada';          // can't be reassigned (use by default)
let score = 0;               // can be reassigned
// var: old function-scoped style; avoid in new code

typeof 42            // 'number'   (one number type: 64-bit float; also 10n bigint)
typeof 'hi'          // 'string'
typeof true          // 'boolean'
typeof undefined     // 'undefined'
typeof null          // 'object'   (a famous historical bug)
typeof {}            // 'object'
typeof []            // 'object'   → use Array.isArray([])
typeof (() => 1)     // 'function'
```

## Operators

```js
a === b   a !== b                 // strict equality: always use these
a == b                            // loose: converts types first ('1' == 1 is true). Avoid.
a && b    a || b    !a            // logic; return one of the operands
a ?? b                            // b only if a is null or undefined
obj?.prop   obj?.[key]   fn?.()   // optional chaining
x ??= 1   x ||= 1   x &&= 1       // logical assignment
2 ** 10                           // 1024
cond ? 'yes' : 'no'
```

## Strings

```js
const msg = `Hello, ${name}! You have ${score} points.`;   // template literal
'abc'.length   'abc'.toUpperCase()   ' x '.trim()
'a,b,c'.split(',')   ['a', 'b'].join(' + ')
'hello'.includes('ell')   'hello'.startsWith('he')   'hello'.at(-1)
'hello'.slice(1, 3)   'ha'.repeat(3)   'a-b-c'.replaceAll('-', '/')
```

## Control flow

```js
if (score > 90) { } else if (score > 50) { } else { }

switch (day) {
  case 'sat':
  case 'sun': weekend(); break;
  default: work();
}

for (let i = 0; i < 3; i++) { }
for (const item of items) { }          // values of an array, string, Map, Set
for (const key in obj) { }             // keys of an object (prefer Object.keys/entries)
while (running) { }
```

## Functions

```js
function add(a, b = 0) { return a + b; }       // declaration, default parameter
const double = (x) => x * 2;                   // arrow function
const sum = (...nums) => nums.reduce((t, n) => t + n, 0);   // rest parameters
const greet = ({ name, title = 'friend' }) => `Hi ${title} ${name}`;  // destructured parameter
```

## Arrays

```js
const nums = [3, 1, 2];
nums.push(4); nums.pop(); nums.unshift(0); nums.shift();
nums.map((n) => n * 2)            // new array
nums.filter((n) => n > 1)         // new array
nums.reduce((t, n) => t + n, 0)   // one value
nums.find((n) => n > 1)   nums.findIndex(...)   nums.some(...)   nums.every(...)
nums.includes(2)   nums.indexOf(2)   nums.at(-1)
nums.toSorted((a, b) => a - b)    // sorted copy (sort() changes the array in place)
[...nums, 5]   const [first, ...rest] = nums;
```

## Objects

```js
const user = { name: 'Ada', age: 36, 'fav-color': 'teal' };
user.name   user['fav-color']   user.email ?? 'none'
const { name: userName, age } = user;        // destructure (with rename)
const copy = { ...user, age: 37 };           // spread: shallow copy with a change
Object.keys(user)   Object.values(user)   Object.entries(user)
JSON.stringify(user)   JSON.parse(text)
structuredClone(user)                        // deep copy
```

## Classes

```js
class Hero {
  #hp = 10;                                  // private field
  static count = 0;
  constructor(name) { this.name = name; Hero.count++; }
  get hp() { return this.#hp; }
  hit(dmg) { this.#hp = Math.max(0, this.#hp - dmg); return this; }
}
class Mage extends Hero {
  constructor(name) { super(name); this.mana = 50; }
}
```

## Modules

```js
// math.js
export const PI = 3.14159;
export function area(r) { return PI * r * r; }
export default class Circle { }

// main.js  (loaded with <script type="module" src="main.js">)
import Circle, { area, PI as pi } from './math.js';
```

## Async

```js
async function load() {
  try {
    const res = await fetch('/api/items');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    console.error('Load failed:', err);
    return [];
  }
}
const [a, b] = await Promise.all([load(), load()]);   // top-level await works in modules
setTimeout(() => console.log('later'), 500);
```

## DOM

```js
const btn = document.querySelector('#save');          // first match
const items = document.querySelectorAll('.item');      // all matches
btn.textContent = 'Saving…';                           // safe text
btn.classList.add('busy');   btn.classList.toggle('on');
btn.setAttribute('aria-busy', 'true');
btn.addEventListener('click', (event) => { event.preventDefault(); });
const li = document.createElement('li');
li.textContent = 'New item';
list.append(li);
```

Try it:

```js run
const people = [{ name: 'Ada', age: 36 }, { name: 'Linus', age: 21 }, { name: 'Grace', age: 85 }];
const names = people.filter((p) => p.age > 30).map((p) => p.name.toUpperCase());
console.log(names.join(', '));
console.log(`Average age: ${(people.reduce((t, p) => t + p.age, 0) / people.length).toFixed(1)}`);
```

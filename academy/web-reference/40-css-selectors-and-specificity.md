---
title: Selectors, the cascade and specificity
group: CSS
summary: Every kind of selector, pseudo-classes like :has and :is, how the cascade picks a winner, calculating specificity, inheritance, cascade layers, and keeping specificity low.
---
## Selector types

| Selector | Matches | Specificity |
|---|---|---|
| `*` | everything | 0-0-0 |
| `p` | elements | 0-0-1 |
| `.card`, `[type="email"]`, `:hover` | classes, attributes, pseudo-classes | 0-1-0 |
| `#main` | an id | 1-0-0 |
| `style="…"` | inline style | beats all selectors |
| `!important` | jumps the queue (avoid) | — |

## Combinators

```css
article p { }        /* descendant: any p inside article */
ul > li { }          /* child: direct children only */
h2 + p { }           /* adjacent sibling: the p right after an h2 */
h2 ~ p { }           /* general sibling: every p after an h2 */
```

## Useful pseudo-classes

```css
a:hover, a:focus-visible { }               /* pointer over / keyboard focus */
input:focus { }    input:disabled { }    input:checked { }
input:invalid { }  input:user-invalid { }  input:placeholder-shown { }
li:first-child { }  li:last-child { }  li:nth-child(2n + 1) { }  li:only-child { }
p:empty { }  :target { }  :root { }
.btn:not(.primary) { }
:is(h1, h2, h3) a { }          /* specificity of the most specific item in the list */
:where(h1, h2, h3) a { }       /* same, but specificity 0: easy to override */
.card:has(img) { }             /* parent selector: a card that contains an img */
form:has(:user-invalid) .submit { opacity: 0.5; }
```

## Pseudo-elements

```css
.required::after { content: ' *'; color: crimson; }
p::first-line { font-weight: 600; }
li::marker { color: teal; }
::selection { background: #00e5ff55; }
input::placeholder { color: #889; }
```

## How the cascade picks a winner

When several rules set the same property on an element, the browser compares, in order:

1. **Origin and importance**: browser defaults < your styles; `!important` flips the order.
2. **Cascade layers**: rules in later `@layer`s win; unlayered styles beat layered ones.
3. **Specificity**: the higher score wins (compare left to right: ids, then classes, then elements).
4. **Order**: if all else is equal, the rule that appears **last** wins.

```css
#nav a { color: red; }          /* 1-0-1 */
.menu a.active { color: blue; } /* 0-2-1 */
a { color: green; }             /* 0-0-1 */
/* a link inside #nav: red wins (1-0-1 beats 0-2-1, because ids are compared first) */
```

## Inheritance

Text properties (`color`, `font-*`, `line-height`, `text-align`, `visibility`, `cursor`) **inherit** from the parent. Box properties (`margin`, `padding`, `border`, `background`, `width`) don't. Force it with `inherit`, reset with `initial`, or `all: unset`.

## Cascade layers

```css
@layer reset, base, components, utilities;      /* later layers win */

@layer reset { *, *::before, *::after { box-sizing: border-box; margin: 0; } }
@layer components { .btn { padding: .5rem 1rem; } }
@layer utilities { .mt-0 { margin-top: 0; } }   /* always beats components, whatever the specificity */
```

## Keep specificity low

- Style with **classes**; avoid ids and long chains like `.page .sidebar ul li a`.
- Use `:where()` in base styles so components can override them easily.
- Reach for `!important` only in utilities that must always win.
- If you're fighting the cascade, use DevTools → Elements → Styles: crossed-out rules show what lost and why.

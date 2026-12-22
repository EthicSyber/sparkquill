---
title: "H6: Page structure and semantics"
group: "Part 1: HTML foundations"
summary: Landmarks (header, nav, main, aside, footer), section vs article vs div, navigation and skip links, the head in depth (description, Open Graph, favicons, theme-color), details and dialog, and building a whole page skeleton.
decks: [web-dev]
---
## What you'll learn

- The landmark elements: `header`, `nav`, `main`, `aside` and `footer`, and what assistive technology does with them
- When to use `section`, `article` or `div`
- Navigation menus as lists of links, with the current page marked
- A skip link, so keyboard users can jump past the menu
- The `head` in depth: a description, link previews (Open Graph), favicons and `theme-color`
- `details` for things that open and close, and `dialog` for pop-up boxes, with no JavaScript
- How to check a page's structure in the browser's accessibility tree

So far, each page has been one column of content. Real pages have more: a site name and menu at the top, the content, maybe a sidebar, and a footer. HTML has an element for each of those parts, and using them makes a page easier to use for everyone, especially people who don't see it.

## Landmarks

A **landmark** is a large region of a page with a known job. People using a screen reader (software that reads the page aloud, such as VoiceOver on a Mac or NVDA on Windows) can list a page's landmarks and jump straight to one, the way you'd glance at the top of a page for the menu. Five elements create them:

| Element | Landmark | Holds |
|---|---|---|
| `header` | banner | the site name or logo, often the main menu: the same on every page |
| `nav` | navigation | a group of important links: the main menu, a table of contents |
| `main` | main | this page's own content. **One per page.** |
| `aside` | complementary | related but separate: a sidebar, "related posts" |
| `footer` | contentinfo | copyright, contact, small links: the same on every page |

Here's a page that uses all five:

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Sam Rivera: home</title>
</head>
<body>
  <a href="#main">Skip to content</a>
  <header>
    <p><a href="/">Sam Rivera</a></p>
    <nav aria-label="Main">
      <ul>
        <li><a href="/" aria-current="page">Home</a></li>
        <li><a href="/about.html">About</a></li>
        <li><a href="/projects.html">Projects</a></li>
      </ul>
    </nav>
  </header>
  <main id="main">
    <h1>Hi, I'm Sam</h1>
    <p>I'm learning web development, one module at a time.</p>
    <article>
      <h2>My first CSS layout</h2>
      <p>Grid finally clicked this week.</p>
    </article>
  </main>
  <aside aria-label="Now reading">
    <h2>Now reading</h2>
    <p>Notes on accessible forms.</p>
  </aside>
  <footer>
    <p>© 2026 Sam Rivera</p>
  </footer>
</body>
</html>
```

The browser turns the page into an **accessibility tree**: the version of the page that screen readers and other assistive technology use. This is that page's tree, as Chrome builds it:

```text
- link "Skip to content":
  - /url: "#main"
- banner:
  - paragraph:
    - link "Sam Rivera":
      - /url: /
  - navigation "Main":
    - list:
      - listitem:
        - link "Home":
          - /url: /
      - listitem:
        - link "About":
          - /url: /about.html
      - listitem:
        - link "Projects":
          - /url: /projects.html
- main:
  - heading "Hi, I'm Sam" [level=1]
  - paragraph: I'm learning web development, one module at a time.
  - article:
    - heading "My first CSS layout" [level=2]
    - paragraph: Grid finally clicked this week.
- complementary "Now reading":
  - heading "Now reading" [level=2]
  - paragraph: Notes on accessible forms.
- contentinfo:
  - paragraph: © 2026 Sam Rivera
```

Every landmark is there by its role name (`banner`, `navigation`, `main`, `complementary`, `contentinfo`), and the menu is "navigation Main", thanks to `aria-label`. A screen reader user can jump to "main" and start reading at "Hi, I'm Sam".

> [!NOTE]
> `header` and `footer` are only the page's banner and contentinfo when they're not inside an `article`, `section`, `aside`, `nav` or `main`. Inside an article, they're just that article's header and footer (a byline, a date), and the tree shows no landmark for them. That's what you want: one banner per page.

Rules that keep landmarks useful:

- **One `main`**, holding everything that's unique to this page.
- **All content inside a landmark.** Text outside them is easy to miss when someone jumps between landmarks. (The skip link is the exception: it has to come first.)
- **Name repeated landmarks.** Two `nav` elements, such as a main menu and a footer menu, need different `aria-label`s ("Main", "Footer") so people can tell them apart. Don't put the word "navigation" in the label: the screen reader already says it.

## `section`, `article` or `div`?

All three group content, but they mean different things:

- **`article`**: complete on its own. It would make sense if you copied it to another site: a blog post, a news story, a product card, a comment. An `article` usually has its own heading.
- **`section`**: a part of something bigger, with its own heading: the chapters of a long page, the "Ingredients" and "Steps" of a recipe.
- **`div`**: no meaning at all. Use it when you need a box only for styling or layout.

A simple decision rule: *would it make sense on its own?* `article`. *Is it a titled part of this page?* `section`. *Neither?* `div`.

What these do in the accessibility tree is less than you might expect:

```html run
<article>
  <header><h2>Post</h2></header>
  <p>Text</p>
  <footer><p>Posted today</p></footer>
</article>
<section><h2>News</h2></section>
<section><p>no name</p></section>
```

```text
- article:
  - heading "Post" [level=2]
  - paragraph: Text
  - paragraph: Posted today
- heading "News" [level=2]
- paragraph: no name
```

The `article` is announced; the `section`s aren't. A `section` becomes a landmark (a "region") only when it has a name, such as `aria-labelledby` pointing at its heading. That's on purpose: a page with twenty named regions is as hard to move around as one with none. Most of the time, a section's heading is what helps, because screen reader users also jump from heading to heading.

> [!PITFALL]
> Don't use `section` as a fancier `div`. If a `section` has no heading, it was probably meant to be a `div`. And don't skip `div` out of guilt: a page full of `section`s with no headings is no more meaningful than one full of `div`s.

## Navigation menus

A menu is a list of links, so mark it up as one: a `nav` holding a `ul` of `li`s, each with an `a`. Screen readers then say "list, 3 items", which tells people how big the menu is before they go through it.

Mark the page you're on with `aria-current="page"`. Screen readers say "current page" on that link, and you can style it (H7 shows how):

```html
<nav aria-label="Main">
  <ul>
    <li><a href="/" aria-current="page">Home</a></li>
    <li><a href="/about.html">About</a></li>
    <li><a href="/projects.html">Projects</a></li>
  </ul>
</nav>
```

On the about page, `aria-current="page"` moves to the About link.

## A skip link

Keyboard users move through a page with **Tab**, one link or button at a time. On a site with a long menu, that's a dozen presses before every page's content, every time. A **skip link** is a link to `main` that comes first on the page, so one Tab and Enter jumps past the menu:

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Skip link</title>
  <style>
    /* Hidden until it has keyboard focus. H7 explains these selectors. */
    .skip { position: absolute; left: -9999px; }
    .skip:focus { left: 1rem; top: 1rem; padding: 0.5rem 1rem; background: #ffd400; color: #000; }
  </style>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header>
    <nav aria-label="Main">
      <ul>
        <li><a href="#">Home</a></li><li><a href="#">About</a></li><li><a href="#">Projects</a></li>
        <li><a href="#">Blog</a></li><li><a href="#">Talks</a></li><li><a href="#">Contact</a></li>
      </ul>
    </nav>
  </header>
  <main id="main" tabindex="-1">
    <h1>Welcome</h1>
    <p>Click in this preview, then press Tab: the skip link appears. Press Enter, then Tab again: you're in the content.</p>
    <p><a href="#">A link in the content</a></p>
  </main>
</body>
</html>
```

The link points at `#main`, the `id` of the `main` element. `tabindex="-1"` on `main` lets the browser move keyboard focus there (not just scroll), so the next Tab continues from the content. The link is moved off-screen until it's focused rather than hidden with `display: none`, because a hidden link can't be focused at all.

## The `head` in depth

Nothing in `head` appears on the page, but it decides how the page looks everywhere else: in search results, in a browser tab, on a phone's home screen, and in the preview card when someone pastes your link into a chat. A complete `head`:

```html
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>About me: Sam Rivera</title>
  <meta name="description" content="Sam Rivera is learning web development. Notes, projects and what's next.">
  <link rel="canonical" href="https://sam.example/about.html">

  <!-- Link previews in chats and social apps (Open Graph) -->
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://sam.example/about.html">
  <meta property="og:title" content="About me: Sam Rivera">
  <meta property="og:description" content="Notes, projects and what's next.">
  <meta property="og:image" content="https://sam.example/images/preview.png">
  <meta property="og:image:alt" content="Sam at a laptop, with a cup of coffee">

  <!-- Icons and colours -->
  <link rel="icon" href="/favicon.ico" sizes="32x32">
  <link rel="icon" href="/icon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <meta name="theme-color" content="#0b1220">

  <link rel="stylesheet" href="/css/site.css">
</head>
```

| Tag | What it's for |
|---|---|
| `title` | The tab, bookmarks, history, and the blue link in search results. Put the page first and the site second: "About me: Sam Rivera". |
| `meta name="description"` | The short text under the link in search results, often. One or two sentences, different on every page. |
| `link rel="canonical"` | The page's one true address, when it can be reached by several (with and without `www`, with tracking parameters). |
| `og:` tags | **Open Graph**: the title, text and picture of the preview card in Messages, WhatsApp, Slack, LinkedIn and most other apps. `og:image` must be a full `https://` address; about 1200 by 630 pixels works everywhere. |
| `rel="icon"` | The favicon in tabs. An `.ico` for older browsers, plus an SVG that stays sharp at any size. |
| `rel="apple-touch-icon"` | The icon when someone adds the page to an iPhone or iPad home screen (180 by 180 pixels). |
| `theme-color` | The colour some browsers use for their toolbar around your page. |

> [!TIP]
> Link previews are made by the chat app's servers, which fetch your page once and often keep the result. They can't see a page on your own computer: the `og:` tags start working once the site is online (for example on GitHub Pages). If you change the image later, an old preview may hang around for a while.

## `details` and `dialog`

Two elements give you interactive pieces with no JavaScript.

**`details` and `summary`** make a **disclosure**: a summary line you click to show or hide the rest. Good for FAQs and "show more". Add `name` to several `details` and opening one closes the others, like an accordion:

```html run
<h2>Questions</h2>
<details name="faq" open>
  <summary>Do I need to know CSS first?</summary>
  <p>No. This track starts with HTML, and CSS begins in H7.</p>
</details>
<details name="faq">
  <summary>Which browser should I use?</summary>
  <p>Any current one: Chrome, Edge, Firefox or Safari.</p>
</details>
<details name="faq">
  <summary>How long does each module take?</summary>
  <p>About an hour to read, and an evening for the project.</p>
</details>
```

**`dialog`** is a box that appears over the page. A **modal** dialog (`show-modal`) blocks the rest of the page until it's closed, keeps keyboard focus inside itself, and closes with **Esc**. Buttons open and close it with `commandfor` (the dialog's `id`) and `command`:

```html run
<button commandfor="subscribe" command="show-modal">Subscribe</button>

<dialog id="subscribe" aria-labelledby="subscribe-title">
  <h2 id="subscribe-title">Get new posts by email</h2>
  <form method="dialog">
    <p><label for="email">Email</label> <input id="email" type="email" autocomplete="email"></p>
    <button>Subscribe</button>
    <button type="button" commandfor="subscribe" command="close">Cancel</button>
  </form>
</dialog>
```

A form with `method="dialog"` closes its dialog when it's submitted, instead of sending anything; a real form would post to a server first (H5). `commandfor` and `command` are new: they work in every current browser, but not in ones from before 2025, where the button does nothing. J14 shows the JavaScript way (`dialog.showModal()`), which works everywhere, and H19 styles dialogs.

## Checking the structure

Every browser's DevTools can show the accessibility tree:

- **Chrome and Edge**: DevTools → **Elements**, then the **Accessibility** tab on the right. Tick **Enable full-page accessibility tree** to see the whole tree instead of the HTML.
- **Firefox**: DevTools → **Accessibility**. Its **Check for issues** menu finds missing labels and poor contrast.
- **Safari**: **Web Inspector** → **Elements** → **Node** → **Accessibility**, for the selected element.

And try it for real: on a Mac, **VoiceOver** (Cmd+F5) with the **rotor** (Control+Option+U) lists a page's landmarks and headings; on Windows, **NVDA** (free) does the same with D for landmarks and H for headings.

## Practice

**1. Div soup.** This page uses only `div`s. Rewrite it with the right elements, without changing what it shows.

```html run
<div class="top">
  <div class="name">Pocket Recipes</div>
  <div class="menu">
    <a href="/">Recipes</a> | <a href="/tips.html">Tips</a> | <a href="/about.html">About</a>
  </div>
</div>
<div class="content">
  <div class="title">Tomato soup</div>
  <div class="text">Ready in twenty minutes.</div>
</div>
<div class="side">
  <div class="title2">Popular</div>
  <div class="text"><a href="/pancakes.html">Pancakes</a></div>
</div>
<div class="bottom">© 2026 Pocket Recipes</div>
```

:::hint
Go part by part: which one is the banner, the menu, this page's own content, the related links, and the footer? The menu is a list, and the "titles" are headings.
:::

:::solution
```html run
<header>
  <p>Pocket Recipes</p>
  <nav aria-label="Main">
    <ul>
      <li><a href="/" aria-current="page">Recipes</a></li>
      <li><a href="/tips.html">Tips</a></li>
      <li><a href="/about.html">About</a></li>
    </ul>
  </nav>
</header>
<main>
  <article>
    <h1>Tomato soup</h1>
    <p>Ready in twenty minutes.</p>
  </article>
</main>
<aside aria-labelledby="popular">
  <h2 id="popular">Popular</h2>
  <ul>
    <li><a href="/pancakes.html">Pancakes</a></li>
  </ul>
</aside>
<footer>
  <p>© 2026 Pocket Recipes</p>
</footer>
```

The " | " separators are gone: the list says where one link ends and the next begins, and CSS can draw separators later if you want them. The site name is a `p`, not the `h1`: the page's `h1` is what *this* page is about.
:::

**2. Which element?** Pick `article`, `section`, `aside` or `div` for each: (a) one comment under a blog post; (b) the "Step 2: Choose a plan" part of a sign-up page; (c) a box that exists only to put two columns side by side; (d) "You might also like" links next to a recipe.

:::answer
(a) `article`: a comment makes sense on its own. (b) `section`, with "Step 2: Choose a plan" as its heading. (c) `div`: it's only for layout. (d) `aside`: related, but not part of the recipe.
:::

**3. Better link previews.** A page's `head` has only `<title>Home</title>`. List what you'd add so its link preview and search result are useful, and why.

:::answer
A specific `title` ("Pocket Recipes: quick meals for busy evenings"), a `meta name="description"`, and the Open Graph tags `og:title`, `og:description`, `og:image` (a full `https://` address), `og:image:alt`, `og:url` and `og:type`. Search results use the title and often the description; chat apps build their preview card from the `og:` tags, and without an image most show only a bare link.
:::

## Project: Personal site skeleton

> [!PROJECT]
> Create `~/CodingLab/html-css/h06/` with `index.html` (home) and `about.html`:
>
> - the same `header` (your name and a `nav` with Home and About), `main` and `footer` on both pages, with `aria-current="page"` on the right link
> - a skip link to `main` on both
> - a full `head` on each: a specific `title` and `description`, `og:` tags (with an image in an `images/` folder), a favicon and `theme-color`
> - on the home page, two `article`s (things you've made or learned) and an `aside`; on the about page, `section`s with headings, and a `details` with something fun
>
> Check both pages' accessibility trees in DevTools, and that Tab, then Enter, on the skip link lands in `main`. When the site is online (GitHub Pages is free), paste its address into a chat and check the preview.

:::hint
Write one page completely, check it, then copy it to make the second and change only `main`, the `title`, the `description`, the `og:` tags and `aria-current`. Everything else stays the same; in H20 and later in ASP.NET, you'll see ways to share it without copying.
:::

:::solution Project solution
`index.html`:

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Sam Rivera: learning web development</title>
  <meta name="description" content="Projects and notes from Sam Rivera, who is learning HTML, CSS and JavaScript.">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://samrivera.github.io/">
  <meta property="og:title" content="Sam Rivera: learning web development">
  <meta property="og:description" content="Projects and notes, one module at a time.">
  <meta property="og:image" content="https://samrivera.github.io/images/preview.png">
  <meta property="og:image:alt" content="Sam's initials, SR, in white on dark blue">
  <link rel="icon" href="favicon.ico" sizes="32x32">
  <link rel="icon" href="images/icon.svg" type="image/svg+xml">
  <meta name="theme-color" content="#0b1220">
  <style>
    .skip { position: absolute; left: -9999px; }
    .skip:focus { left: 1rem; top: 1rem; padding: 0.5rem 1rem; background: #ffd400; color: #000; }
  </style>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header>
    <p><a href="index.html">Sam Rivera</a></p>
    <nav aria-label="Main">
      <ul>
        <li><a href="index.html" aria-current="page">Home</a></li>
        <li><a href="about.html">About</a></li>
      </ul>
    </nav>
  </header>

  <main id="main" tabindex="-1">
    <h1>Learning web development</h1>
    <p>I'm working through HTML and CSS. Here's what I've made so far.</p>

    <article>
      <h2>A recipe page</h2>
      <p>My grandmother's tomato pasta, marked up with lists, a definition list for the timings, and a quote.</p>
      <p><a href="recipe.html">See the recipe</a></p>
    </article>

    <article>
      <h2>An event sign-up form</h2>
      <p>Every input type I could find, with labels, help text and validation.</p>
      <p><a href="form.html">Try the form</a></p>
    </article>
  </main>

  <aside aria-labelledby="next">
    <h2 id="next">Up next</h2>
    <p>CSS, starting with selectors.</p>
  </aside>

  <footer>
    <p>© 2026 Sam Rivera. Made by hand, in HTML.</p>
  </footer>
</body>
</html>
```

`about.html` has the same `head` (with its own `title`, `description`, `og:url` and `og:title`), header, skip link and footer; `aria-current="page"` is on About; and its `main` is:

```html run
<main id="main" tabindex="-1">
  <h1>About me</h1>

  <section aria-labelledby="now">
    <h2 id="now">What I'm doing now</h2>
    <p>Learning web development in the evenings, and building a site to keep track of it.</p>
  </section>

  <section aria-labelledby="why">
    <h2 id="why">Why the web</h2>
    <p>Anything I make here works on every phone and computer, and I can share it with a link.</p>
  </section>

  <details>
    <summary>Something you might not know</summary>
    <p>I once made a website for my cat. It had more visitors than this one.</p>
  </details>
</main>
```
:::

> [!CHALLENGE]
> Add a third page, `projects.html`, with a `nav` inside `main` that works as a table of contents (links to each project's `section` by its `id`), and give that `nav` an `aria-label` that's different from the main menu's. Then add a "Contact me" button that opens a `dialog` with your email address and a Close button.

## Quick reference

| You want | Use |
|---|---|
| Site name, logo, main menu | `header` (outside any `article` or `section`) |
| A group of important links | `nav`, with `aria-label` if there's more than one |
| This page's own content | `main`, once |
| Related side content | `aside` |
| Copyright, contact | `footer` |
| Complete on its own | `article` |
| A titled part of the page | `section` (a landmark only with `aria-labelledby`) |
| A box for styling only | `div` |
| The current page in a menu | `aria-current="page"` |
| Jump past the menu | `<a href="#main">Skip to content</a>` first, `id="main" tabindex="-1"` on `main` |
| Search result text | `<meta name="description" content="...">` |
| Link previews | `og:title`, `og:description`, `og:image`, `og:url`, `og:type` |
| Icons | `link rel="icon"`, `rel="apple-touch-icon"`; `meta name="theme-color"` |
| Show and hide | `details` + `summary` (`name` for an accordion) |
| A pop-up box | `dialog`; `button commandfor="id" command="show-modal"` / `"close"` |

## Self-check

**Q1.** What does a landmark do for someone using a screen reader?

:::answer
It lets them list the page's main regions (banner, navigation, main, complementary, contentinfo) and jump straight to one, such as the main content, instead of listening to everything from the top.
:::

**Q2.** A blog post has a `header` with its title and date. Why doesn't that create a second banner landmark?

:::answer
`header` is a banner landmark only when it isn't inside an `article`, `section`, `aside`, `nav` or `main`. Inside the post's `article`, it's simply that article's header, so the page still has one banner.
:::

**Q3.** How do you decide between `article`, `section` and `div`?

:::answer
If it makes sense on its own (a post, a card, a comment), `article`. If it's a titled part of this page, `section`, with a heading. If it's only there for styling or layout, `div`.
:::

**Q4.** Why is a skip link hidden off-screen instead of with `display: none`?

:::answer
An element with `display: none` can't receive keyboard focus, so nobody could Tab to it. Moving it off-screen keeps it focusable, and CSS brings it back into view when it has focus.
:::

**Q5.** Your link preview in a chat shows no picture. What's the most likely cause?

:::answer
The page has no `og:image` tag, or its value isn't a full `https://` address that the chat app's servers can fetch (a relative path, or a file only on your computer). Apps may also keep an old preview for a while after you fix it.
:::

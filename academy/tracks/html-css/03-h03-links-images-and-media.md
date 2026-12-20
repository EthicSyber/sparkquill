---
title: "H3: Links, images and media"
group: "Part 1: HTML foundations"
summary: URLs (absolute, root-relative, relative, fragments), links and good link text, new tabs, email and phone links, downloads; images with alt text, width and height, lazy loading, figure and figcaption, srcset and picture; image formats; audio, video and captions; iframes.
decks: [web-dev]
---
## What you'll learn

- How URLs work: absolute, root-relative, relative and fragment
- Writing links that make sense to everyone
- Opening new tabs safely, and email, phone and download links
- Images: `alt` text, `width` and `height`, lazy loading
- `figure` and `figcaption`
- Responsive images with `srcset`, `sizes` and `picture`
- Which image format to use
- Audio, video and captions, and embedding with `iframe`

## URLs: where a link points

The `href` of a link (and the `src` of an image) is a URL. There are four kinds you'll write:

| Kind | Example | Resolves to (from `https://site.com/blog/post.html`) |
|---|---|---|
| **absolute** | `https://example.com/about` | exactly that |
| **root-relative** | `/images/logo.png` | `https://site.com/images/logo.png` |
| **relative** | `photo.jpg`, `./photo.jpg`, `../index.html` | `https://site.com/blog/photo.jpg`, the same, `https://site.com/index.html` |
| **fragment** | `#steps` | the element with `id="steps"` on the current page |

`./` means "this folder" and `../` means "one folder up", the same as in your terminal.

> [!PITFALL]
> Root-relative URLs (`/images/logo.png`) start from the **site root**. When you open a file directly from Finder (`file:///Users/you/...`), the "root" is the root of your whole disk, so they break. That's one reason to use Live Preview, which serves your folder like a real site. Inside a lab folder, prefer **relative** URLs.

> [!HINT]
> URLs are case-sensitive on most servers, and macOS hides that from you because its disk isn't case-sensitive by default. `Photo.JPG` works on your Mac and breaks on a Linux server. Use lowercase file names with hyphens: `team-photo.jpg`.

## Links

```html run
<!doctype html>
<html lang="en">
<head>
  <style>
    section { min-height: 200px; border-top: 1px solid #ccc; }
  </style>
</head>
<body>
  <nav>
    <a href="#ingredients">Ingredients</a> ·
    <a href="#steps">Steps</a>
  </nav>
  <h1>Tea</h1>
  <section id="ingredients">
    <h2>Ingredients</h2>
    <p>Water and a tea bag.</p>
  </section>
  <section id="steps">
    <h2>Steps</h2>
    <p>Boil, pour, wait. <a href="#top">Back to top</a></p>
  </section>
</body>
</html>
```

Click the links in the preview: fragment links scroll to the element with that `id`. `#top` is special and always means the top of the page.

> [!NOTE]
> In these previews, links to **other** pages and sites are blocked by the sandbox that keeps lesson code away from your notes. Try those in your lab folder.

### Link text

Screen reader users often pull up a **list of all links** on a page, out of context. Every link's text has to make sense on its own (the link text is in **bold** here):

| ❌ | ✅ |
|---|---|
| To read our refund policy, click **here**. | Read our **refund policy**. |
| **Read more** | **Read more about the Pocket Quest release** |
| **https://learn.microsoft.com/dotnet/csharp/** | **The C# documentation** |

Links **go somewhere**; buttons **do something**. If clicking it navigates to a URL, it's an `a`. If it submits, opens a menu or toggles something on the page, it's a `button` (H5). An `a` without an `href` isn't a link at all: it can't be focused with the keyboard.

### New tabs, email, phone and downloads

```html
<a href="https://developer.mozilla.org" target="_blank" rel="noopener">MDN (opens in a new tab)</a>
<a href="mailto:ada@example.com?subject=Hello">Email Ada</a>
<a href="tel:+15551234567">Call +1 555 123 4567</a>
<a href="report.pdf" download>Download the report (PDF, 2 MB)</a>
```

| Attribute | Effect |
|---|---|
| `target="_blank"` | opens a new tab or window |
| `rel="noopener"` | stops the new page from controlling yours through `window.opener`. Modern browsers do this automatically for `_blank`, but writing it is harmless and protects older ones. |
| `download` | downloads instead of navigating (same-origin files only) |
| `mailto:` / `tel:` | opens the email app / dialer |

> [!HINT]
> Don't open new tabs by default. People can choose to with ⌘-click, but they can't easily undo a tab you forced on them. When you do use `_blank`, say so in the link text. Also say when a link opens a file, with its type and size.

## Images

```html run
<!doctype html>
<html lang="en">
<body>
  <img src="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='120'><rect width='100%' height='100%' fill='%232a9d8f'/><circle cx='60' cy='60' r='35' fill='%23e9c46a'/></svg>"
       alt="A yellow sun on a teal sky"
       width="240" height="120">

  <p>And an image that fails to load:</p>
  <img src="missing-photo.jpg" alt="The team at the 2026 launch party" width="240" height="120">
</body>
</html>
```

The first `src` is a tiny SVG image written directly in the URL (a **data URL**), so the examples work offline. You'll normally write `src="images/sun.svg"`. The second image doesn't exist, so the browser shows its `alt` text instead, which is what a screen reader reads, and what everyone sees on a slow or failed connection.

### Writing good `alt` text

| Image | `alt` |
|---|---|
| informative photo | what matters about it, in a sentence: `alt="Three hikers on a snowy ridge at sunset"` |
| image that contains text | the text: `alt="50% off everything this weekend"` |
| image that's the only content of a link or button | where it goes or what it does: `alt="Home"`, `alt="Search"` |
| decorative (a flourish, a background texture) | **empty**: `alt=""`, so screen readers skip it |
| complex (a chart, a diagram) | a short summary in `alt`, and the details in the page text or a `figcaption` |

> [!PITFALL]
> Leaving `alt` **out** is not the same as `alt=""`. Without it, many screen readers read the file name instead ("IMG underscore 4 0 3 1 dot jpeg"). Every `img` needs an `alt`, and `alt=""` is the right value for decoration. Don't start with "Image of…"; the screen reader already says "image".

### `width` and `height`

Always give `width` and `height` in pixels, matching the image's real proportions. The browser then reserves the right space **before** the image downloads, so the text doesn't jump when it arrives. That jump is called **layout shift**, and it's measured by Google's Core Web Vitals. CSS can still resize the image (H14); the attributes set the **aspect ratio**.

### Lazy loading

```html
<img src="gallery/photo-12.jpg" alt="…" width="800" height="600" loading="lazy">
```

`loading="lazy"` waits to download images until they're near the screen. Use it for images further down the page, but **not** for the main image at the top: that one should load as soon as possible.

## `figure` and `figcaption`

A `figure` is self-contained content that's referred to from the main text, like a photo, chart, diagram or code listing, with an optional caption:

```html run
<!doctype html>
<html lang="en">
<body>
  <figure>
    <img src="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='120'><rect x='20' y='70' width='50' height='40' fill='%23264653'/><rect x='90' y='40' width='50' height='70' fill='%232a9d8f'/><rect x='160' y='20' width='50' height='90' fill='%23e9c46a'/><rect x='230' y='55' width='50' height='55' fill='%23f4a261'/></svg>"
         alt="Bar chart: sales rise from Q1 to a peak in Q3, then fall in Q4"
         width="300" height="120">
    <figcaption>Figure 1. Quarterly sales, 2026. Q3 was the best quarter.</figcaption>
  </figure>
</body>
</html>
```

## Responsive images

A phone doesn't need the 2,400-pixel photo a desktop wants. `srcset` lists versions with their real widths (`w`), and `sizes` says how wide the image will be shown. The browser picks the best file for the screen and its pixel density:

```html run
<!doctype html>
<html lang="en">
<body>
  <img sizes="100vw" alt="A test banner" width="1200" height="300" style="width: 100%; height: auto">
  <script>
    // This script only makes two test images, so the example works offline.
    // In a real page you'd write srcset straight in the HTML (see below).
    const banner = (label, width, color) => "data:image/svg+xml," + encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${width / 4}">` +
      `<rect width="100%" height="100%" fill="${color}"/>` +
      `<text x="5%" y="60%" font-size="${width / 12}" fill="white">${label}</text></svg>`);
    const small = banner("small file: 400w", 400, "#e76f51");
    const large = banner("large file: 1200w", 1200, "#264653");

    const img = document.querySelector("img");
    img.addEventListener("load", () =>
      console.log("Chose the", img.currentSrc === large ? "large" : "small", "file for a",
                  innerWidth, "px wide preview at", devicePixelRatio + "x density"));
    addEventListener("load", () => (img.srcset = `${small} 400w, ${large} 1200w`), { once: true });
  </script>
</body>
</html>
```

Drag the preview narrow, press Run again, and the browser may switch to the small file. (Once it has the large one, it might keep using it, since a bigger image still looks sharp.)

In a real project it looks like this:

```html
<img src="hero-800.jpg"
     srcset="hero-400.jpg 400w, hero-800.jpg 800w, hero-1600.jpg 1600w"
     sizes="(max-width: 700px) 100vw, 700px"
     alt="…" width="1600" height="900">
```

Read `sizes` as: "on screens up to 700 pixels wide, the image fills the screen; otherwise it's 700 pixels wide". For new formats, or a different crop on small screens (**art direction**), wrap it in `picture`:

```html
<picture>
  <source srcset="hero.avif" type="image/avif">
  <source srcset="hero.webp" type="image/webp">
  <img src="hero.jpg" alt="…" width="1600" height="900">
</picture>
```

The browser uses the first `source` it supports, and the `img` is both the fallback and the element that's actually shown. `alt`, `width` and `height` always go on the `img`.

## Image formats

| Format | Best for | Notes |
|---|---|---|
| **JPEG** | photos | lossy, no transparency, works everywhere |
| **PNG** | screenshots, images with sharp edges or transparency | lossless, large for photos |
| **WebP** | photos and graphics | smaller than JPEG and PNG, supports transparency; supported everywhere current |
| **AVIF** | photos | usually smaller still; supported in all current major browsers |
| **SVG** | icons, logos, illustrations, charts | vector: sharp at any size, tiny, can be styled with CSS |
| GIF | (avoid) | use a short `video` instead of animated GIFs; it's far smaller |

## Audio and video

```html
<video controls width="640" height="360" poster="intro-poster.jpg" preload="metadata">
  <source src="intro.webm" type="video/webm">
  <source src="intro.mp4" type="video/mp4">
  <track kind="captions" src="intro.en.vtt" srclang="en" label="English" default>
  <p>Your browser can't play this video. <a href="intro.mp4">Download it (MP4, 12 MB)</a>.</p>
</video>

<audio controls src="episode-1.mp3"></audio>
```

| Attribute | Effect |
|---|---|
| `controls` | shows play, volume and the timeline. Leave it out only if you build your own. |
| `poster` | the image before playback |
| `preload="metadata"` | loads only the length and size until the user presses play |
| `autoplay muted loop playsinline` | a silent background video. Browsers block autoplay **with sound**. |
| `track kind="captions"` | captions in WebVTT format (`.vtt`): required for accessibility |

## Embedding with `iframe`

An `iframe` shows another page inside yours: maps, videos from hosting sites, and these lesson previews.

```html
<iframe src="https://www.openstreetmap.org/export/embed.html?bbox=-0.13,51.50,-0.12,51.51"
        title="Map of central London" width="600" height="400" loading="lazy"></iframe>
```

Always give an `iframe` a `title`; it's what a screen reader announces. The `sandbox` attribute restricts what the embedded page can do. This site runs your code in `<iframe sandbox="allow-scripts …">`, which is why it can't reach your notes.

## Practice

**1.** Your page is at `https://site.com/recipes/pasta/index.html`. Where does each of these point?

```text
a) sauce.html        b) ../soup.html        c) /images/pasta.jpg
d) ./img/step1.jpg   e) #steps              f) ../../about.html
```

:::solution
- a) `https://site.com/recipes/pasta/sauce.html`
- b) `https://site.com/recipes/soup.html`
- c) `https://site.com/images/pasta.jpg`
- d) `https://site.com/recipes/pasta/img/step1.jpg`
- e) the element with `id="steps"` on the current page
- f) `https://site.com/about.html`
:::

**2.** Rewrite these so they're accessible:

```html
<p>For our opening hours, <a href="/hours">click here</a>.</p>
<a href="/"><img src="logo.svg"></a>
<img src="divider-flourish.png">
<a href="annual-report.pdf" target="_blank">Report</a>
```

:::hint
Link text that makes sense alone; an image that's the only content of a link describes the destination; decoration gets an empty `alt`; say when a link opens a file or a new tab.
:::

:::solution
```html
<p>See our <a href="/hours">opening hours</a>.</p>
<a href="/"><img src="logo.svg" alt="SparkQuill home" width="160" height="40"></a>
<img src="divider-flourish.png" alt="" width="400" height="20">
<a href="annual-report.pdf">2026 annual report (PDF, 3 MB)</a>
```
The new tab is gone: a PDF opens in the browser's viewer, and the user can choose a new tab.
:::

**3.** Write a `figure` for a photo of your workspace: an image with good `alt` text, `width`, `height`, `loading="lazy"`, and a caption that adds something the `alt` doesn't.

:::solution
```html
<figure>
  <img src="images/desk.jpg"
       alt="A laptop showing VS Code next to a mug of tea and a notebook of C# notes"
       width="1200" height="800" loading="lazy">
  <figcaption>My SparkQuill setup: the notebook is for the self-check questions.</figcaption>
</figure>
```
The `alt` describes what's in the picture for someone who can't see it; the caption is for everyone and adds context.
:::

## Project: Travel postcard page

> [!PROJECT]
> Create `~/CodingLab/html-css/h03/` with an `index.html` and an `images/` folder holding at least three of your own photos (or any free images). Build a one-page postcard about a place you've been:
>
> - a `nav` at the top with fragment links to three sections, each section with an `id` and an `h2`
> - at least three images with real `alt` text, `width` and `height`, and `loading="lazy"` on all but the first
> - one image in a `figure` with a `figcaption`
> - at least one decorative image with `alt=""`
> - an external link to the place's official site, with honest link text
> - a "Back to top" link at the end
> - an email link to yourself with a subject line
>
> Validate it and open it with Live Preview. Then rename one image file and check that its `alt` text appears in its place.

:::hint
Get each photo's real size from Finder (select it, ⌘I, **More Info**), and use those numbers for `width` and `height`, or numbers with the same ratio.
:::

:::hint
On a Mac you can make a smaller copy for the web with **Preview → Tools → Adjust Size**. Aim for about 1600 pixels wide and under 300 KB.
:::

:::solution Project solution
```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Postcard from Lisbon</title>
</head>
<body>
  <h1>Postcard from Lisbon</h1>
  <nav>
    <a href="#trams">Trams</a> ·
    <a href="#food">Food</a> ·
    <a href="#views">Views</a>
  </nav>

  <img src="images/alfama-rooftops.jpg"
       alt="Terracotta rooftops of the Alfama district running down to the river"
       width="1600" height="900">

  <section id="trams">
    <h2>Trams</h2>
    <p>The yellow number 28 tram climbs streets so steep and narrow you can touch the walls.</p>
    <img src="images/tram-28.jpg" alt="A yellow tram squeezing between old houses on a steep street"
         width="1200" height="800" loading="lazy">
  </section>

  <section id="food">
    <h2>Food</h2>
    <figure>
      <img src="images/pastel-de-nata.jpg" alt="Two custard tarts with blistered, caramelized tops"
           width="1200" height="800" loading="lazy">
      <figcaption>Pastéis de nata, still warm. Add cinnamon.</figcaption>
    </figure>
  </section>

  <img src="images/tile-border.png" alt="" width="1600" height="40" loading="lazy">

  <section id="views">
    <h2>Views</h2>
    <p>Every hill ends at a <i lang="pt">miradouro</i>, a viewpoint. The official
       <a href="https://www.visitlisboa.com">Visit Lisboa tourism site</a> lists them all.</p>
  </section>

  <p><a href="mailto:me@example.com?subject=Your%20Lisbon%20postcard">Email me about this trip</a></p>
  <p><a href="#top">Back to top</a></p>
</body>
</html>
```
In `mailto:` links, spaces in the subject are written `%20`, the same URL encoding you'll meet with query strings in JavaScript (J24) and ASP.NET (A3).
:::

> [!CHALLENGE]
> Make two sizes of your first image (800 and 1600 pixels wide) and add `srcset` and `sizes`. Open DevTools → **Network**, filter by **Img**, and reload with the device toolbar set to a phone and then to a desktop. Watch which file downloads.

## Quick reference

| Task | Code |
|---|---|
| link to a page | `<a href="about.html">About us</a>` |
| link to a section | `<a href="#steps">Steps</a>` + `id="steps"` |
| new tab | `target="_blank" rel="noopener"`, and say so in the text |
| email / phone | `href="mailto:a@b.com?subject=Hi"` / `href="tel:+15551234567"` |
| download | `<a href="file.pdf" download>` |
| image | `<img src="x.jpg" alt="…" width="800" height="600">` |
| decorative image | `alt=""` |
| load later | `loading="lazy"` (not on the top image) |
| captioned image | `<figure><img …><figcaption>…</figcaption></figure>` |
| responsive sizes | `srcset="a-400.jpg 400w, a-800.jpg 800w" sizes="(max-width: 700px) 100vw, 700px"` |
| modern formats | `<picture><source srcset="x.avif" type="image/avif"><img …></picture>` |
| video | `<video controls width height poster><source …><track kind="captions" …></video>` |
| embed | `<iframe src="…" title="…" loading="lazy">` |

## Self-check

**Q1.** What's the difference between `alt=""` and no `alt` at all?

:::answer
`alt=""` tells assistive technology the image is decorative, so it's skipped. With no `alt`, screen readers often announce the file name instead, and the HTML is invalid.
:::

**Q2.** Why give an image `width` and `height` when CSS will resize it anyway?

:::answer
The attributes give the browser the aspect ratio before the image downloads, so it reserves the right space and the page doesn't jump (layout shift). CSS like `width: 100%; height: auto` then scales it within that ratio.
:::

**Q3.** A "Delete" control is written `<a href="#" onclick="deleteHero()">Delete</a>`. What's wrong?

:::answer
It doesn't go anywhere; it does something, so it should be a `<button type="button">`. A link with `href="#"` also scrolls to the top and adds a history entry, and screen readers announce it as a link, which misleads users.
:::

**Q4.** In `<picture>`, which element gets the `alt`, and what happens in a browser that supports none of the `source` types?

:::answer
The `img` gets `alt`, `width` and `height`; it's the element that's actually displayed. If no `source` type is supported, the browser falls back to the `img`'s own `src`.
:::

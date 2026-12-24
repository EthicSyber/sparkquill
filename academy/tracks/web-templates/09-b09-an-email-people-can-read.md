---
title: "B9: An email that arrives in one piece"
group: "Part 2: Pages people need"
summary: "Build a newsletter that holds together in every mail program: tables, inline styles, a button that always looks like one, a text version, and dark mode as an extra."
---
## What you'll build

The June newsletter of Holm Mere, the place with the bats from [B0](/tracks/web-templates/b00-from-ugly-to-good). It has a moon, a button, four dates and a short story. You'll also build a file that you can open in a mail program, to see it as an email.

You'll use things here that every other lesson tells you to avoid: tables for the layout, and styles in the HTML. It's not that emails are made by people who don't know better. They run in other programs, and those know less CSS.

## What you'll learn

- What a mail program does with your HTML
- A layout from tables, and when that's right
- Building in two layers: what must work, and what's nice to have
- A button that looks like a button everywhere
- The text version, the preview line and the way out

## The other browser

A web page is shown by one of three or four engines, and all of them know grid. An email is shown by dozens of programs. Before it shows yours, each one takes out what it doesn't like:

| | What happens |
|---|---|
| Gmail | removes `flex`, `grid`, `position` and `<link>`. Reads `<style>` only in the `<head>`, and in some cases not at all |
| Outlook for Windows, the classic one | draws emails with the engine of Microsoft Word. No `max-width`, no `border-radius`. Microsoft supports it until 2029 at the earliest |
| Apple Mail | knows nearly everything a browser knows |
| All of them | no JavaScript, ever, and often no pictures until the reader allows them |

So you can't write one design and expect it to look the same everywhere. You write one that's **complete** without the extras, and then **better** with them.

> [!NOTE]
> These lists change. Google keeps [its own for Gmail](https://developers.google.com/workspace/gmail/design/css), and [caniemail.com](https://www.caniemail.com) has one for all programs. Look there before you use anything new.

## Layer one: what must work

**The layout is tables.** Word understands tables, and so does everything else. This is a table that isn't a table of data, so say it: `role="presentation"`. Then a screen reader reads only what's in it, and not "table with one column and five rows".

**The styles are in the elements.** `<style>` can disappear, `style="…"` stays. That means writing the same thing many times. Nobody does it by hand for long: newsletter tools and "CSS inliners" take a normal stylesheet and copy it into the elements.

**The width is 600 pixels**, or less if the window is narrower:

```html
<!--[if mso]><table role="presentation" width="600"><tr><td><![endif]-->
<table role="presentation" width="100%" style="max-width: 600px;">
  …
</table>
<!--[if mso]></td></tr></table><![endif]-->
```

Classic Outlook doesn't know `max-width`, so without help the email would be as wide as the window. The two strange comments are only for that program. It reads what's inside them and gets a fixed table around everything. For all others they're comments.

**The colours are written twice**, `bgcolor="#0f1f22"` and `background: #0f1f22`. The old attribute is for the old programs.

**The fonts are the ones people have.** Georgia for the headings, Arial for the text. No web fonts: Gmail takes them out.

**Sizes are in pixels.** On web pages you use `rem`. In an email you don't know what the page around it says.

## The moon

```html
<tr><td width="88" height="88" bgcolor="#f3d98a" style="width: 88px; height: 88px; background: #f3d98a; border-radius: 44px; font-size: 0; line-height: 0;">&nbsp;</td></tr>
```

A cell with 88 pixels on each side and round corners. No picture that has to be allowed first, and it's there at once. In classic Outlook the moon is square. That's not pretty, but nobody misses any information. This is how you decide about every extra: **what's left when it's gone?**

## The button

A button made as a picture vanishes when pictures are off. A link with padding loses its padding in Word. So the colour is on the cell, and the space is written for both:

```html
<td bgcolor="#f3d98a" style="border-radius: 6px; mso-padding-alt: 14px 28px;">
  <a class="button" href="https://holm-mere.example/walks" style="display: inline-block; padding: 14px 28px; border-radius: 6px; background: #f3d98a; font: bold 17px/22px Arial, Helvetica, sans-serif; color: #1d1a0c; text-decoration: none;">Book a walk</a>
</td>
```

`mso-padding-alt` is only read by the programs that use Word. Everyone else ignores a property they don't know. It's the only line in this track that a CSS checker complains about, and here that's on purpose.

One button is enough. An email with one question gets more answers than one with five.

## Layer two: nice to have

```html
  /* Extras. The email has to look right without any of this. */
  .button:hover { background: #ffffff !important; }
  @media (max-width: 480px) {
    .pad { padding-left: 24px !important; padding-right: 24px !important; }
    .big { font-size: 38px !important; }
  }
</style>
```

These rules need `!important`, because an inline style is stronger than any rule in a stylesheet. That's the one good use of it here.

Dark mode has its **own** `<style>`:

```html
@media (prefers-color-scheme: dark) {
  .page { background: #0b1719 !important; }
  .card { background: #17292c !important; }
  .text { color: #e6ebe4 !important; }
  .quiet { color: #a3b5b1 !important; }
  .rule { border-color: #35494b !important; }
  .link { color: #f3d98a !important; }
}
```

Why two? Gmail has been known to throw away a whole `<style>` block when there's one thing in it that it doesn't like. In two blocks, only one of them can get lost.

> [!PITFALL]
> Some programs change the colours by themselves in dark mode, and you can't stop them. White becomes black, and black text becomes white. So never use a dark logo on a transparent background, and never write text whose colour only works on one background you haven't set. This design is safe, because its darkest part is already dark, and every area has its own background.

## The line in the inbox

Next to the subject, the inbox shows the first words of the email. Without help that's "Holm Mere Nature Reserve June". This is better:

```html
<div style="display: none; max-height: 0; overflow: hidden;">Four walks in June, and what the detector heard on Tuesday.</div>
```

It isn't visible in the email itself. Subject and preview belong together: *The bats are back. Four walks in June, and what the detector heard on Tuesday.*

## Things that aren't design

- **A way out, easy to find.** In many countries it's the law. Gmail and Yahoo also want a button in their own menu, for everyone who sends to a lot of people. That's what the lines `List-Unsubscribe` below are for.
- **Why someone gets this**, in one sentence, and who you are, with an address.
- **Under 102 KB.** Gmail cuts off longer emails and hides the rest behind a link. The way out is at the end, so it would be gone. This one has 7 KB. Pictures don't count, because they're loaded from your server.
- **Addresses in full.** `/walks` means nothing in an inbox. Write `https://…` in every link and every picture.

## The whole email

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>The bats are back</title>
  <style>
    /* Extras. The email has to look right without any of this. */
    .button:hover { background: #ffffff !important; }
    @media (max-width: 480px) {
      .pad { padding-left: 24px !important; padding-right: 24px !important; }
      .big { font-size: 38px !important; }
    }
  </style>
  <style>
    @media (prefers-color-scheme: dark) {
      .page { background: #0b1719 !important; }
      .card { background: #17292c !important; }
      .text { color: #e6ebe4 !important; }
      .quiet { color: #a3b5b1 !important; }
      .rule { border-color: #35494b !important; }
      .link { color: #f3d98a !important; }
    }
  </style>
</head>
<body class="page" style="margin: 0; padding: 0; background: #e9ece6;">
  <div style="display: none; max-height: 0; overflow: hidden;">Four walks in June, and what the detector heard on Tuesday.</div>

  <table class="page" role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background: #e9ece6;">
    <tr>
      <td align="center" style="padding: 24px 12px;">
        <!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"><tr><td><![endif]-->
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width: 600px;">

          <!-- The night -->
          <tr>
            <td class="pad" bgcolor="#0f1f22" style="padding: 32px 40px 40px; background: #0f1f22; border-radius: 12px 12px 0 0;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td valign="top" style="font: 15px/22px Arial, Helvetica, sans-serif; color: #a3b5b1;">Holm Mere Nature Reserve<br>June</td>
                  <td width="88" align="right" valign="top">
                    <table role="presentation" cellpadding="0" cellspacing="0" border="0">
                      <tr><td width="88" height="88" bgcolor="#f3d98a" style="width: 88px; height: 88px; background: #f3d98a; border-radius: 44px; font-size: 0; line-height: 0;">&nbsp;</td></tr>
                    </table>
                  </td>
                </tr>
              </table>
              <h1 class="big" style="margin: 24px 0 16px; font: normal 48px/1.1 Georgia, 'Times New Roman', serif; color: #ffffff;">The bats are back</h1>
              <p style="margin: 0 0 28px; font: 18px/28px Arial, Helvetica, sans-serif; color: #dfe6df;">On Tuesday we counted 214 of them leaving the boathouse roof. That's 60 more than last June. Come and hear them.</p>
              <table role="presentation" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td bgcolor="#f3d98a" style="border-radius: 6px; mso-padding-alt: 14px 28px;">
                    <a class="button" href="https://holm-mere.example/walks" style="display: inline-block; padding: 14px 28px; border-radius: 6px; background: #f3d98a; font: bold 17px/22px Arial, Helvetica, sans-serif; color: #1d1a0c; text-decoration: none;">Book a walk</a>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- The dates -->
          <tr>
            <td class="card pad" bgcolor="#ffffff" style="padding: 32px 40px 8px; background: #ffffff;">
              <h2 class="text" style="margin: 0 0 12px; font: normal 26px/32px Georgia, 'Times New Roman', serif; color: #1c2b2d;">Four Fridays in June</h2>
              <table width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <th class="text rule" scope="row" width="80" align="left" valign="top" style="padding: 14px 12px 14px 0; border-top: 1px solid #d3d9d1; font: bold 16px/24px Arial, Helvetica, sans-serif; color: #1c2b2d;">4 June</th>
                  <td class="text rule" valign="top" style="padding: 14px 0; border-top: 1px solid #d3d9d1; font: 16px/24px Arial, Helvetica, sans-serif; color: #1c2b2d;">Along the north shore<br><span class="quiet" style="color: #56655f;">9.15 pm, 5 places left</span></td>
                </tr>
                <tr>
                  <th class="text rule" scope="row" width="80" align="left" valign="top" style="padding: 14px 12px 14px 0; border-top: 1px solid #d3d9d1; font: bold 16px/24px Arial, Helvetica, sans-serif; color: #1c2b2d;">11 June</th>
                  <td class="text rule" valign="top" style="padding: 14px 0; border-top: 1px solid #d3d9d1; font: 16px/24px Arial, Helvetica, sans-serif; color: #1c2b2d;">For children from six, and it ends early<br><span class="quiet" style="color: #56655f;">9.15 pm, 8 places left</span></td>
                </tr>
                <tr>
                  <th class="text rule" scope="row" width="80" align="left" valign="top" style="padding: 14px 12px 14px 0; border-top: 1px solid #d3d9d1; font: bold 16px/24px Arial, Helvetica, sans-serif; color: #1c2b2d;">18 June</th>
                  <td class="text rule" valign="top" style="padding: 14px 0; border-top: 1px solid #d3d9d1; font: 16px/24px Arial, Helvetica, sans-serif; color: #1c2b2d;">Bats over Holm Mere, the long one<br><span class="quiet" style="color: #56655f;">9.30 pm, 12 places left</span></td>
                </tr>
                <tr>
                  <th class="text rule" scope="row" width="80" align="left" valign="top" style="padding: 14px 12px 14px 0; border-top: 1px solid #d3d9d1; font: bold 16px/24px Arial, Helvetica, sans-serif; color: #1c2b2d;">25 June</th>
                  <td class="text rule" valign="top" style="padding: 14px 0; border-top: 1px solid #d3d9d1; font: 16px/24px Arial, Helvetica, sans-serif; color: #1c2b2d;">By canoe<br><span class="quiet" style="color: #56655f;">Full. Write to us if you want to wait for a place</span></td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- One short story -->
          <tr>
            <td class="card pad" bgcolor="#ffffff" style="padding: 24px 40px 36px; background: #ffffff; border-radius: 0 0 12px 12px;">
              <h2 class="text" style="margin: 0 0 12px; font: normal 26px/32px Georgia, 'Times New Roman', serif; color: #1c2b2d;">What the detector heard</h2>
              <p class="text" style="margin: 0; font: 16px/26px Arial, Helvetica, sans-serif; color: #1c2b2d;">Just before midnight there was a call we hadn't recorded here since 2019: a noctule, one of the largest bats in the country. <a class="link" href="https://holm-mere.example/noctule" style="color: #1a6470;">Listen to the recording</a>.</p>
            </td>
          </tr>

          <!-- Why you get this, and how to stop it -->
          <tr>
            <td class="pad quiet" align="left" style="padding: 24px 40px; font: 14px/22px Arial, Helvetica, sans-serif; color: #56655f;">
              You get this once a month, because you signed up on our website.<br>
              <a class="link" href="https://holm-mere.example/stop?id=8f2c" style="color: #1a6470;">Stop these emails</a><br><br>
              Holm Mere Nature Reserve, The Boathouse, Shore Lane, Holm
            </td>
          </tr>
        </table>
        <!--[if mso]></td></tr></table><![endif]-->
      </td>
    </tr>
  </table>
</body>
</html>
```

Then look at it the hard way: delete both `<style>` blocks and press **Run** again. It has to be nearly the same. In **Phone width** you'll see what gets lost: the title takes two lines, and the space on the sides is a bit too wide. That's fine.

## See it as an email

An email is a text file. At the top are lines such as `Subject:`, then come the parts. This one has two: a text version first, then the HTML. A mail program shows the last one it understands.

Save this as `bats.eml`, put the whole template in the marked place, and open the file. Apple Mail, Outlook and Thunderbird can show it:

```text
From: Holm Mere <hello@holm-mere.example>
To: you@example.com
Subject: The bats are back
X-Unsent: 1
List-Unsubscribe: <https://holm-mere.example/stop?id=8f2c>
List-Unsubscribe-Post: List-Unsubscribe=One-Click
MIME-Version: 1.0
Content-Type: multipart/alternative; boundary="part"

--part
Content-Type: text/plain; charset=utf-8
Content-Transfer-Encoding: 8bit

THE BATS ARE BACK

On Tuesday we counted 214 of them leaving the boathouse roof.
That's 60 more than last June. Come and hear them.

Book a walk: https://holm-mere.example/walks

FOUR FRIDAYS IN JUNE

 4 June  Along the north shore, 9.15 pm
11 June  For children from six, 9.15 pm
18 June  Bats over Holm Mere, the long one, 9.30 pm
25 June  By canoe (full)

You get this once a month, because you signed up on our website.
Stop these emails: https://holm-mere.example/stop?id=8f2c

--part
Content-Type: text/html; charset=utf-8
Content-Transfer-Encoding: 8bit

<!doctype html>
(the whole template goes here)

--part--
```

The text version isn't only for old computers. Watches, some screen readers and people who switched off HTML get it, and an email without it looks a little more like spam. `X-Unsent: 1` makes Outlook open it as a draft.

To send a real one, don't use your mail program: it changes the HTML. Use a newsletter service. It has a field for the HTML, sends you a test, takes care of the way out, and proves to other servers that the mail is really from you.

## Practice

**1. The other way round.** You want to write a password email: "Someone wants to set a new password for your account." What does the button say, what's in the preview line, and what do you leave out?

:::answer
The button says **Set a new password**. The preview line: "The link works for 30 minutes. If it wasn't you, do nothing." Leave out everything else: no news, no offers, no pictures. Below the button, the address stands once more as text, for people who can't click it. This kind of email needs no `List-Unsubscribe`, because the person asked for it a moment ago.
:::

**2. Two columns.** You'd like two pictures next to each other, and below each other on a phone, but without a media query. How?

:::hint
What do words do when the line is full?
:::

:::answer
```html
<td align="center" style="font-size: 0;">
  <div style="display: inline-block; width: 100%; max-width: 260px; font-size: 16px;">…</div>
  <div style="display: inline-block; width: 100%; max-width: 260px; font-size: 16px;">…</div>
</td>
```

Boxes with `inline-block` behave like words: when there's no room for the second one, it goes to the next line. `font-size: 0` takes away the space between them. Classic Outlook shows them below each other, and that's fine, too.
:::

**3. A picture.** Add a photo of a bat, 520 pixels wide. What has to be in the HTML so that the email still works while the picture is blocked?

:::answer
```html
<img src="https://holm-mere.example/mail/noctule.jpg" width="520" alt="A noctule with open wings, as long as a hand"
  style="display: block; width: 100%; max-width: 520px; height: auto; font: 16px/24px Arial, sans-serif; color: #56655f;">
```

A full address, `width` as an attribute for Outlook, and an `alt` text. Most programs show that text in the size and colour you give the picture. `display: block` removes the small gap below it.
:::

## Quick reference

| On a web page | In an email |
|---|---|
| grid, flex | tables with `role="presentation"` |
| a stylesheet | `style="…"` on every element |
| `max-width` | `max-width`, and a fixed table for Outlook |
| `rem` | `px` |
| your own font | Georgia, Arial |
| padding on a link | padding, a coloured cell and `mso-padding-alt` |
| `/walks` | `https://…/walks` |
| JavaScript | a link to a web page |

## Self-check

> [!CHECK]
> - Why are the styles in the elements, and what's in `<style>`, then?
> - What does `role="presentation"` do?
> - What happens to an email with 120 KB in Gmail?
> - Why does an email need a text version?

**Next:** nine lessons, a dozen pages, and each has its own CSS. Now you make one kit out of them.

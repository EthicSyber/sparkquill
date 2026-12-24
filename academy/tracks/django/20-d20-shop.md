---
title: "D20: A shop that never sells the same thing twice"
group: "Part 3: Full-scale projects"
summary: "Build a shop with prices, stock, orders and payments, where a hundred people can want the last one and the books still add up to the cent."
decks: [python, sql]
---
## What you'll build

Kilnshop, a small shop for pottery. People fill a basket, order, and pay at a payment company. It sounds like the most ordinary site in the world. But a shop has a property that a help desk doesn't have: **every mistake costs money, and somebody notices**.

You'll also run Sparkpay, a pretend payment company. It behaves like the real ones on a bad day: its messages come late, twice, and in the wrong order. At the end, a hundred people want forty mugs in the same second, and afterwards your books add up to the cent.

## What you'll learn

- Prices, tax and discounts without lost cents
- Holding things for somebody who's still paying, and letting go of them again
- Why a button that's pressed twice must not order twice
- Webhooks: messages from another company, and how to trust them
- Paying back, even if the line is dead at that moment
- An account book that can't be wrong in secret

## Before you start

This is a new project. Take what you know from Emberdesk: `config/env.py` from D8, the PostgreSQL from `compose.yaml`, and `config/asgi.py` from D16.

```bash
uv init --bare kilnshop && cd kilnshop
uv add "django~=6.1.4" "psycopg[binary,pool]" uvicorn
uv add --dev ruff
uv run django-admin startproject config .
uv run manage.py startapp shop
docker compose -f ../emberdesk/compose.yaml exec db createdb -U emberdesk kilnshop
```

:::solution Settings and addresses
`.env.example`, which you copy to `.env`:

```ini
# Copy this file to .env and fill it in. .env never goes into Git.
SECRET_KEY=
DATABASE_URL=postgresql://emberdesk:emberdesk@127.0.0.1:5432/kilnshop
DEBUG=yes
ALLOWED_HOSTS=127.0.0.1,localhost
# From the payment company: its address, our key, and the secret that signs its messages
SPARKPAY_URL=http://127.0.0.1:9000
SPARKPAY_KEY=sk_practice
SPARKPAY_SECRET=whsec_practice
```

`config/settings.py`:

```python
from pathlib import Path

from django.utils.csp import CSP

from .env import Env

BASE_DIR = Path(__file__).resolve().parent.parent

env = Env()
DEBUG = env.switch("DEBUG")
SECRET_KEY = env.text("SECRET_KEY")
ALLOWED_HOSTS = env.words("ALLOWED_HOSTS")
DATABASES = {"default": env.database("DATABASE_URL")}
DATABASES["default"]["OPTIONS"] = {"pool": {"min_size": 1, "max_size": 10, "timeout": 20}}
SPARKPAY_URL = env.text("SPARKPAY_URL").rstrip("/")
SPARKPAY_KEY = env.text("SPARKPAY_KEY")
SPARKPAY_SECRET = env.text("SPARKPAY_SECRET")
if not DEBUG and len(SECRET_KEY) < 50:
    env.problems.append("SECRET_KEY needs 50 characters or more on a real site")
if not DEBUG and not SPARKPAY_URL.startswith("https://"):
    env.problems.append("SPARKPAY_URL has to start with https:// on a real site")
env.check()

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "shop",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "static-files"

SECURE_CSP = {
    "default-src": [CSP.NONE],
    "script-src": [CSP.SELF],
    "style-src": [CSP.SELF],
    "img-src": [CSP.SELF],
    "form-action": [CSP.SELF, SPARKPAY_URL],  # paying is a form that ends on the page of Sparkpay
    "base-uri": [CSP.NONE],
    "frame-ancestors": [CSP.NONE],
}

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600
    SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"line": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {"line": {"class": "logging.StreamHandler", "formatter": "line"}},
    "loggers": {"kilnshop": {"handlers": ["line"], "level": "INFO", "propagate": False}},
}
```

`config/urls.py`:

```python
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("shop.urls")),
]
```
:::

## Step 1: money

How do you store $14.50? Let's see what happens with the obvious way:

```python
>>> 0.10 + 0.20 == 0.30
False
>>> round(2.675, 2)
2.67
>>> 3 * round(10 / 3, 2)
9.99
```

The first two come from floats. They're stored in binary, and 0.1 has no exact binary form, just as 1/3 has no exact decimal one. `Decimal` helps with those two, but not with the third: a cent is gone, and no kind of number brings it back.

So Kilnshop has two rules. **Money is a whole number of cents.** And **whoever divides an amount has to say where the leftover cents go**. `shop/money.py`:

```python
"""Money is a whole number of cents. There are no floats in this shop."""


def tax_on(cents, rate):
    """`rate` is in hundredths of a percent, so 825 is 8.25 %. Half a cent is rounded up."""
    return (cents * rate + 5_000) // 10_000


def split(cents, weights):
    """Divide an amount in proportion, so that the parts add up to exactly the amount again."""
    total = sum(weights)
    parts = [cents * weight // total for weight in weights]
    # Rounding down leaves a few cents. They go to those who lost the most
    lost = [cents * weight % total for weight in weights]
    for i in sorted(range(len(weights)), key=lambda i: (-lost[i], i))[: cents - sum(parts)]:
        parts[i] += 1
    return parts


def show(cents):
    sign = "-" if cents < 0 else ""
    return f"{sign}${abs(cents) // 100:,}.{abs(cents) % 100:02}"
```

```python
>>> from shop.money import show, split, tax_on
>>> split(1000, [1, 1, 1])
[334, 333, 333]
>>> sum(_)
1000
>>> tax_on(1450, 825)
120
>>> show(145000)
'$1,450.00'
```

The rounding of tax is a question for the law, and not for you. Some countries want it for each line, others for the whole bill, and the results differ by a cent now and then. Here it's for each line. Write the rule down in one place, and use it everywhere.

> [!NOTE]
> Many currencies have two digits after the point, but the yen has none and the Kuwaiti dinar has three. If you ever sell in several currencies, store the currency next to each amount. Never add amounts without looking at it.

## Step 2: the tables

:::solution shop/models.py, all of it
```python
import secrets
import uuid

from django.db import models
from django.db.models import F, Q, Sum
from django.urls import reverse

from . import money


class Product(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    price = models.PositiveIntegerField(help_text="In cents, without tax")
    tax = models.PositiveSmallIntegerField(default=825, help_text="In hundredths of a percent: 825 is 8.25 %")
    stock = models.PositiveIntegerField(
        default=0, editable=False, help_text="What can still be sold. Things in unpaid orders are off already"
    )

    class Meta:
        ordering = ["name"]
        constraints = [models.CheckConstraint(condition=Q(price__gt=0), name="nothing_is_free")]

    def __str__(self):
        return self.name


class Delivery(models.Model):
    """New things on the shelf. Stock is only ever added or taken, never set."""

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="deliveries")
    number = models.IntegerField(help_text="Below zero if something is broken or lost")
    note = models.CharField(max_length=200, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "deliveries"

    def __str__(self):
        return f"{self.number:+} {self.product}"


class Status(models.TextChoices):
    PLACED = "placed", "Waiting for your payment"
    PAID = "paid", "Paid"
    EXPIRED = "expired", "Not paid in time"
    CANCELLED = "cancelled", "Cancelled, and your money is on its way back"


def new_code():
    return secrets.token_urlsafe(16)


class Order(models.Model):
    HOLDS_STOCK = (Status.PLACED, Status.PAID)

    key = models.UUIDField(unique=True, editable=False, help_text="From the form: one press, one order")
    code = models.CharField(max_length=32, unique=True, default=new_code, editable=False)
    email = models.EmailField()
    status = models.CharField(max_length=10, choices=Status, default=Status.PLACED)
    net = models.PositiveIntegerField()
    tax = models.PositiveIntegerField()
    created = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, editable=False)
    payment = models.CharField(max_length=64, blank=True, editable=False, help_text="Its number at Sparkpay")

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.CheckConstraint(condition=Q(status__in=Status.values), name="order_status_known")
        ]
        indexes = [models.Index(fields=["created"], condition=Q(status=Status.PLACED), name="order_unpaid")]

    def __str__(self):
        return f"Order {self.pk}"

    def get_absolute_url(self):
        return reverse("shop:order", args=[self.code])

    @property
    def total(self):
        return self.net + self.tax

    @property
    def refunded(self):
        """Also what has been asked for and hasn't arrived yet."""
        return self.refunds.aggregate(sum=Sum("cents", default=0))["sum"]


class Line(models.Model):
    """Name, price and tax as they were at that moment. The product may change tomorrow."""

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="+")
    name = models.CharField(max_length=100)
    price = models.PositiveIntegerField()
    number = models.PositiveIntegerField()
    net = models.GeneratedField(
        expression=F("price") * F("number"), output_field=models.PositiveIntegerField(), db_persist=True
    )
    tax = models.PositiveIntegerField()

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["order", "product"], name="product_once_in_an_order"),
            models.CheckConstraint(condition=Q(number__gt=0), name="line_has_a_number"),
        ]

    def __str__(self):
        return f"{self.number} x {self.name}"


class Refund(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="refunds")
    key = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    cents = models.PositiveIntegerField()
    reason = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)
    sent = models.DateTimeField(null=True, editable=False)  # Sparkpay has heard of it
    done = models.DateTimeField(null=True, editable=False)  # Sparkpay has paid it back

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(cents__gt=0), name="refund_not_empty")]

    def __str__(self):
        return f"{money.show(self.cents)} back for order {self.order_id}"


class Message(models.Model):
    """What Sparkpay has told us, word for word. Its number makes sure that each one counts once."""

    id = models.CharField(primary_key=True, max_length=64)
    body = models.JSONField()
    received = models.DateTimeField(auto_now_add=True)
    problem = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-received"]

    def __str__(self):
        return self.id


class Account(models.TextChoices):
    SPARKPAY = "sparkpay", "Money that Sparkpay holds for us"
    SALES = "sales", "What we've sold"
    TAX = "tax", "Tax that we owe the state"
    CUSTOMERS = "customers", "Money that isn't ours and goes back"


class Booking(models.Model):
    """Something happened with money. It's never changed, and never deleted."""

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="bookings")
    text = models.CharField(max_length=100)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.text


class Entry(models.Model):
    """Where it came from (below zero), and where it went. Together that's always zero."""

    booking = models.ForeignKey(Booking, on_delete=models.PROTECT, related_name="entries")
    account = models.CharField(max_length=10, choices=Account)
    cents = models.IntegerField()

    class Meta:
        verbose_name_plural = "entries"

    def __str__(self):
        return f"{self.account} {money.show(self.cents)}"
```
:::

Try to write these yourself, and then compare. Look for these decisions:

- **`Line` copies the name, the price and the tax.** An order is a contract. If the mug costs more tomorrow, or gets a new name, the order of today must not change with it.
- **`stock` is what can still be sold.** The things in unpaid orders are off already. That makes the question "is there one left?" very simple, and it's the question that a hundred people ask at once.
- **`stock` can't be edited, not even in the admin.** Suppose the form in the admin shows 12. You type 22, because ten new ones have come. Meanwhile three were sold, and your 22 wipes that out. So there's a table `Delivery`: "ten more". Adding is safe, setting isn't.
- **`Order.code` is random**, and it's in the address. There are no accounts in this shop, so whoever has the address may see the order. With `/orders/17/`, everyone could read the orders 1 to 16.
- **`Order.key`** is for Step 4, `Refund` for Step 7 and `Entry` for Step 8.

## Step 3: a hundred people, forty mugs

This is how most people write it the first time:

```python
product = Product.objects.get(pk=pk)
if product.stock < number:
    raise SoldOut(f"Only {product.stock} of {product} left.")
product.stock -= number
product.save()
```

It works, on your machine, with one visitor. I ran it with `rush.py` (it's at the end of Step 6), where 100 people press the button at the same moment. There were 40 mugs:

```text
$ uv run python rush.py ember-mug
 100 paid
$ uv run manage.py check_books
CommandError: Ember mug: 40 came, 100 are in orders, and 22 are left?
```

A hundred mugs sold, forty in the house, and the shop still thinks that it has 22. Between reading and writing, others have read the same number. Each of them writes its own result over that of the others.

In D9 you locked the row for this. Here there's a way that's even shorter. Ask and take in **one single step**:

```python
Product.objects.filter(pk=pk, stock__gte=number).update(stock=F("stock") - number)
```

This is one `UPDATE … WHERE stock >= 1`. PostgreSQL lets only one at a time change a row, and the next one looks at the condition **again** with the new value. The result is the number of rows changed: 1 means you've got it, and 0 means there weren't enough.

In `shop/steps.py`, which is again the only place that changes anything:

```python
def _take(items):
    """`items` is {number of the product: how many}. All of them or, with SoldOut, none."""
    for pk, number in sorted(items.items()):  # everybody in the same order, or two orders wait for each other
        if not Product.objects.filter(pk=pk, stock__gte=number).update(stock=F("stock") - number):
            product = Product.objects.filter(pk=pk).first()
            raise SoldOut(f"Only {product.stock} of {product} left." if product else "Something is gone.")
```

Why `sorted`? Suppose Ada orders a mug and a bowl, and Grace a bowl and a mug. Ada has locked the mug and wants the bowl. Grace has locked the bowl and wants the mug. Both wait forever. That's a **deadlock**. PostgreSQL notices after a second and throws one of them out with an error. If everybody takes things in the same order, it can't happen.

## Step 4: from the basket to the order

The basket is in the session, and it only has numbers of products and how many. No prices, because it might lie there for a week. `shop/basket.py`:

```python
"""The basket is in the session: {number of the product: how many}. No prices, because those can change."""

import uuid

from . import money
from .models import Product

MOST = 20


class Basket:
    def __init__(self, session):
        self.session = session
        self.items = {int(pk): number for pk, number in session.get("basket", {}).items()}

    @property
    def key(self):
        """The next order gets this. Pressing twice sends it twice, and that's how we notice."""
        return self.session.get("key", "")

    def put(self, pk, number):
        if number > 0:
            self.items[pk] = min(number, MOST)
        else:
            self.items.pop(pk, None)
        self.session["basket"] = {str(pk): number for pk, number in self.items.items()}
        self.session["key"] = str(uuid.uuid4())

    def clear(self):
        self.session.pop("basket", None)
        self.session.pop("key", None)

    def lines(self):
        """For the page only. The order works everything out again."""
        products = Product.objects.in_bulk(self.items)
        lines = []
        for pk, number in self.items.items():
            if product := products.get(pk):
                net = product.price * number
                lines.append((product, number, net, money.tax_on(net, product.tax)))
        return lines
```

What can go wrong when somebody presses "Order"?

1. **They press twice**, because the site is slow. Or the network breaks, and the browser sends it again.
2. **The price has changed** since the page was opened.
3. **The basket has changed** in another window.

For the first one, each basket gets a random `key`, and it's a hidden field in the form. The database allows each key only once. So the second press finds the order of the first one, and shows it. That's called an **idempotency key**: you can do it as often as you like, and it happens once.

For the second, the form also carries the total that was on the page. If the order comes out differently, it's refused with the new price. Nobody has to pay an amount that they haven't seen.

```python
def place(items, email, key, seen):
    """Take the things off the shelf, and write down what was agreed. `seen` is the total on the page."""
    if order := Order.objects.filter(key=key).first():
        return order  # the button was pressed twice
    if not items:
        raise Refused("Your basket is empty.")
    with transaction.atomic():
        _take(items)
        products = Product.objects.in_bulk(items)  # after _take, so nobody can change them any more
        lines = [
            Line(
                product=product,
                name=product.name,
                price=product.price,
                number=items[product.pk],
                tax=money.tax_on(product.price * items[product.pk], product.tax),
            )
            for product in map(products.get, items)
        ]
        order, new = Order.objects.get_or_create(
            key=key,
            defaults={
                "email": email,
                "net": sum(line.price * line.number for line in lines),
                "tax": sum(line.tax for line in lines),
            },
        )
        if new and order.total != seen:
            raise Refused(f"The price has changed. It's {money.show(order.total)} now.")
        if not new:  # pressed twice within the same moment: the other one was first
            transaction.set_rollback(True)
            return order
        for line in lines:
            line.order = order
        Line.objects.bulk_create(lines)
    return order
```

Look at the order of things in here. First take the stock, then read the prices. Taking locks the rows of the products until the end of the transaction, so nobody can change a price in between.

If two presses arrive in the very same moment, neither finds an order at the top. Both take stock. Then `get_or_create` lets one of them win, and the other takes back everything that it did, with `set_rollback(True)`.

:::solution The views, the addresses and the templates
`shop/views.py`:

```python
import json

from django import forms
from django.contrib import messages
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_safe

from . import sparkpay, steps
from .basket import MOST, Basket
from .models import Order, Product, Status


class NumberForm(forms.Form):
    number = forms.IntegerField(min_value=0, max_value=MOST)


class CheckoutForm(forms.Form):
    email = forms.EmailField(label="Where may we write to?")
    key = forms.UUIDField(widget=forms.HiddenInput)
    seen = forms.IntegerField(widget=forms.HiddenInput)


@require_safe
def products(request):
    return render(request, "shop/products.html", {"products": Product.objects.all()})


@require_POST
def put(request, pk):
    form = NumberForm(request.POST)
    if form.is_valid():
        Basket(request.session).put(get_object_or_404(Product, pk=pk).pk, form.cleaned_data["number"])
    else:
        messages.error(request, f"A number from 0 to {MOST}, please.")
    return redirect("shop:basket")


@never_cache
def basket(request):
    mine = Basket(request.session)
    form = CheckoutForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            return redirect(checkout(mine, **form.cleaned_data))
        except steps.Refused as reason:
            messages.error(request, str(reason))
            return redirect("shop:basket")
    lines = mine.lines()
    net, tax = sum(line[2] for line in lines), sum(line[3] for line in lines)
    if not form.is_bound:
        form = CheckoutForm(initial={"key": mine.key, "seen": net + tax})
    context = {"lines": lines, "net": net, "tax": tax, "total": net + tax, "form": form, "most": MOST}
    return render(request, "shop/basket.html", context)


def checkout(mine, email, key, seen):
    if order := Order.objects.filter(key=key).first():
        return order
    if str(key) != mine.key:
        raise steps.Refused("Your basket has changed in another window. Please look at it again.")
    order = steps.place(mine.items, email, key, seen)
    mine.clear()
    return order


@never_cache
@require_safe
def order(request, code):
    """There are no accounts. Whoever knows the long code has got it from us."""
    return render(request, "shop/order.html", {"order": get_object_or_404(Order, code=code)})


@require_POST
def pay(request, code):
    order = get_object_or_404(Order, code=code)
    if order.status != Status.PLACED:
        return redirect(order)
    try:
        page = sparkpay.new_payment(order, request.build_absolute_uri(order.get_absolute_url()))
    except sparkpay.NoAnswer:
        messages.error(request, "Sparkpay doesn't answer. You haven't paid yet. Please try again soon.")
        return redirect(order)
    return redirect(page)


@csrf_exempt  # Sparkpay has no cookie from us. The signature says who it is
@require_POST
def from_sparkpay(request):
    if not sparkpay.is_genuine(request.body, request.headers.get("Sparkpay-Signature", "")):
        return HttpResponseBadRequest("wrong signature")
    steps.receive(json.loads(request.body))
    return HttpResponse()
```

`shop/urls.py`:

```python
from django.urls import path

from . import views

app_name = "shop"

urlpatterns = [
    path("", views.products, name="products"),
    path("basket/", views.basket, name="basket"),
    path("basket/<int:pk>/", views.put, name="put"),
    path("orders/<str:code>/", views.order, name="order"),
    path("orders/<str:code>/pay/", views.pay, name="pay"),
    path("sparkpay/messages/", views.from_sparkpay, name="from-sparkpay"),
]
```

`shop/templatetags/money.py` (with an empty `__init__.py` next to it):

```python
from django import template

from shop.money import show

register = template.Library()
register.filter("money", show)
```

`shop/templates/shop/base.html`:

```html
{% load static %}<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Kilnshop{% endblock %}</title>
  <link rel="stylesheet" href="{% static 'shop/shop.css' %}">
</head>
<body>
  <header>
    <a class="brand" href="{% url 'shop:products' %}">Kilnshop</a>
    <a href="{% url 'shop:basket' %}">Basket</a>
  </header>
  <main>
    {% for message in messages %}<p class="message" role="status">{{ message }}</p>{% endfor %}
    {% block content %}{% endblock %}
  </main>
</body>
</html>
```

`shop/templates/shop/products.html`:

```html
{% extends "shop/base.html" %}
{% load money %}

{% block content %}
  <h1>Fresh from the kiln</h1>
  <ul class="cards">
    {% for product in products %}
      <li class="card">
        <h2>{{ product }}</h2>
        <p>{{ product.price|money }}, plus tax.
          {% if product.stock == 0 %}Sold out.{% elif product.stock < 5 %}Only {{ product.stock }} left.{% endif %}</p>
        {% if product.stock %}
          <form method="post" action="{% url 'shop:put' product.pk %}">
            {% csrf_token %}
            <input type="hidden" name="number" value="1">
            <button aria-label="Put {{ product }} into the basket">Into the basket</button>
          </form>
        {% endif %}
      </li>
    {% endfor %}
  </ul>
{% endblock %}
```

`shop/templates/shop/basket.html`:

```html
{% extends "shop/base.html" %}
{% load money %}

{% block title %}Basket | {{ block.super }}{% endblock %}

{% block content %}
  <h1>Your basket</h1>
  {% if lines %}
    <ul class="lines">
      {% for product, number, net, tax in lines %}
        <li>
          <span>{{ product }}</span>
          <form method="post" action="{% url 'shop:put' product.pk %}">
            {% csrf_token %}
            <input type="number" name="number" min="0" max="{{ most }}" value="{{ number }}" aria-label="How many of {{ product }}">
            <button class="quiet">Change</button>
          </form>
          <span>{{ net|money }}</span>
        </li>
      {% endfor %}
    </ul>
    <p>Tax: {{ tax|money }}</p>
    <p class="total">Total: {{ total|money }}</p>
    <form method="post">
      {% csrf_token %}
      {{ form.as_div }}
      <button>Order, and go on to pay</button>
    </form>
  {% else %}
    <p>There's nothing in it. <a href="{% url 'shop:products' %}">Look around</a></p>
  {% endif %}
{% endblock %}
```

`shop/templates/shop/order.html`:

```html
{% extends "shop/base.html" %}
{% load money %}

{% block title %}{{ order }} | {{ block.super }}{% endblock %}

{% block content %}
  <h1>{{ order }}</h1>
  <p class="message">{{ order.get_status_display }}</p>
  <ul class="lines">
    {% for line in order.lines.all %}<li><span>{{ line }}</span> <span>{{ line.net|money }}</span></li>{% endfor %}
  </ul>
  <p>Tax: {{ order.tax|money }}</p>
  <p class="total">Total: {{ order.total|money }}</p>
  {% for refund in order.refunds.all %}
    <p>{{ refund.cents|money }} {% if refund.done %}paid back on {{ refund.done|date }}{% else %}on its way back to you{% endif %}: {{ refund.reason }}</p>
  {% endfor %}
  {% if order.status == "placed" %}
    <form method="post" action="{% url 'shop:pay' order.code %}">
      {% csrf_token %}
      <button>Pay {{ order.total|money }}</button>
    </form>
    <p>We keep your things for 15 minutes. If you've just paid, <a href="">look again</a> in a moment.</p>
  {% endif %}
{% endblock %}
```

`shop/static/shop/shop.css`:

```css
:root { color-scheme: dark; --bg: #140d0a; --panel: #211610; --line: #5b3a26; --text: #f6e9df; --fire: #ff9d5c; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text); font: 1rem/1.6 system-ui, sans-serif; }
header { display: flex; gap: 1rem; align-items: baseline; padding: 1rem; border-bottom: 1px solid var(--line); }
main { max-width: 48rem; margin: 0 auto; padding: 1rem; }
a { color: var(--fire); }
.brand { font-weight: 700; font-size: 1.2rem; text-decoration: none; }
.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(14rem, 100%), 1fr)); gap: 1rem; padding: 0; list-style: none; }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: .5rem; padding: 1rem; }
.card h2 { margin: 0; font-size: 1.1rem; }
.lines { padding: 0; list-style: none; }
.lines li { display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; justify-content: space-between; padding: .5rem 0; border-bottom: 1px solid var(--line); }
.lines li > :first-child { flex: 1 1 12rem; }
.lines li > :last-child { font-variant-numeric: tabular-nums; }
.total { font-size: 1.2rem; font-weight: 700; }
.message { border: 1px solid var(--fire); border-radius: .5rem; padding: .5rem 1rem; }
label { display: block; font-weight: 600; }
form > div { margin-bottom: 1rem; }
input { padding: .5rem; background: var(--panel); color: var(--text); border: 1px solid var(--line); border-radius: .25rem; font: inherit; max-width: 100%; }
button { padding: .5rem 1.25rem; background: var(--fire); color: #1c0d04; border: 0; border-radius: .25rem; font: inherit; font-weight: 700; }
button.quiet { background: none; color: var(--fire); border: 1px solid var(--line); font-weight: 400; }
.errorlist { color: var(--fire); }
:focus-visible { outline: 2px solid var(--fire); outline-offset: 2px; }
```
:::

### Not paid

Some people order and never pay. Their things can't lie in the back room forever, so after 15 minutes they go back on the shelf:

```python
@transaction.atomic
def expire_one():
    """The oldest order that nobody has paid for in time. Its things go back on the shelf."""
    waiting = Order.objects.filter(status=Status.PLACED, created__lt=timezone.now() - HOLD)
    order = waiting.order_by("created").select_for_update(skip_locked=True).first()
    if order:
        _put_back(order)
        order.status = Status.EXPIRED
        order.save(update_fields=["status"])
    return order
```

One order in each transaction, and `skip_locked` as in D9, so that two of these can run side by side. If one order makes trouble, the others are still done.

## Step 5: the payment company

You never touch card numbers. There are strict rules for those who do, and it's not worth it. You tell the payment company "31.39 dollars, please, for this order". It answers with an address, and you send the customer there. Copy `sparkpay.py` into the project. It's a program of its own, and it needs nothing but Python:

:::solution sparkpay.py, the pretend company
```python
"""Sparkpay, a payment company for practice. Not part of the shop: it runs by itself and forgets everything.

python sparkpay.py            behaves well
python sparkpay.py --rough    messages come late, twice and in the wrong order, as in real life
"""

import hashlib
import hmac
import html
import json
import os
import random
import sys
import threading
import time
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 9000
SHOP = os.environ.get("SHOP_MESSAGES", "http://127.0.0.1:8000/sparkpay/messages/")
KEY = os.environ.get("SPARKPAY_KEY", "sk_practice")
SECRET = os.environ.get("SPARKPAY_SECRET", "whsec_practice").encode()
ROUGH = "--rough" in sys.argv

lock = threading.Lock()
payments = {}  # number: payment
answers = {}  # Idempotency-Key: what we answered the first time
PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Sparkpay</title>
<h1>Sparkpay</h1><p>Pay ${} to the shop?</p>
<form method="post"><button name="card" value="good">Pay</button>
<button name="card" value="bad">Pay with an empty card</button></form>"""


def tell(kind, payment, **more):
    """Until the shop says 200. A real company tries for days."""
    event = {"id": f"ev_{uuid.uuid4().hex}", "type": kind, "payment": payment["id"]}
    body = json.dumps({**event, "reference": payment["reference"], **more}).encode()

    def deliver():
        for wait in (0, 1, 2, 4, 8, 16):
            time.sleep(wait + (random.uniform(0, 3) if ROUGH else 0))
            sent = str(int(time.time()))
            signature = hmac.new(SECRET, sent.encode() + b"." + body, hashlib.sha256).hexdigest()
            headers = {"Content-Type": "application/json", "Sparkpay-Signature": f"t={sent},v1={signature}"}
            try:
                urllib.request.urlopen(urllib.request.Request(SHOP, body, headers), timeout=20).close()
                return
            except OSError as error:
                print(f"{kind} for {payment['id']}: {error}, trying again")

    for _ in range(random.choice((1, 2, 3)) if ROUGH else 1):
        threading.Thread(target=deliver, daemon=True).start()


def new_payment(data):
    payment = {
        **{"id": f"pay_{uuid.uuid4().hex}", "paid": 0, "refunded": 0},
        **{name: data[name] for name in ("cents", "reference", "back_to")},
    }
    payments[payment["id"]] = payment
    return {"id": payment["id"], "page": f"http://127.0.0.1:{PORT}/pay/{payment['id']}"}


def new_refund(data):
    payment = next(p for p in payments.values() if p["reference"] == data["reference"] and p["paid"])
    if payment["refunded"] + data["cents"] > payment["paid"]:
        raise ValueError("more than was paid")
    payment["refunded"] += data["cents"]
    tell("refund.done", payment, refund=data["refund"], cents=data["cents"])
    return {"status": "on its way"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/payments" and self.is_the_shop():
            with lock:
                return self.answer(200, {"payments": list(payments.values())})
        payment = payments.get(self.path.removeprefix("/pay/"))
        if payment is None:
            return self.answer(404, {"error": "unknown"})
        self.answer(200, PAGE.format(html.escape(f"{payment['cents'] / 100:.2f}")))

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if payment := payments.get(self.path.removeprefix("/pay/")):
            return self.pay(payment, b"card=good" in body)
        action = {"/payments": new_payment, "/refunds": new_refund}.get(self.path)
        if action is None or not self.is_the_shop():
            return self.answer(403, {"error": "who are you?"})
        with lock:  # the same key gets the same answer, and nothing happens twice
            key = self.headers["Idempotency-Key"]
            if key not in answers:
                try:
                    answers[key] = action(json.loads(body))
                except (ValueError, KeyError, StopIteration) as error:
                    return self.answer(400, {"error": str(error)})
            self.answer(200, answers[key])

    def pay(self, payment, good):
        with lock:
            first = good and not payment["paid"]
            if first:
                payment["paid"] = payment["cents"]
        if first:
            tell("payment.paid", payment, cents=payment["cents"])
        elif not good:
            tell("payment.failed", payment)
        self.send_response(303)
        self.send_header("Location", payment["back_to"])
        self.end_headers()

    def is_the_shop(self):
        return hmac.compare_digest(self.headers.get("Authorization", ""), f"Bearer {KEY}")

    def answer(self, status, content):
        page = isinstance(content, str)
        body = (content if page else json.dumps(content)).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8" if page else "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    request_queue_size = 200


if __name__ == "__main__":
    print(f"Sparkpay is open on http://127.0.0.1:{PORT}" + (", and in a rough mood" if ROUGH else ""))
    Server(("127.0.0.1", PORT), Handler).serve_forever()
```
:::

Your side of it is `shop/sparkpay.py`:

```python
"""All we know about Sparkpay: how to ask it for something, and how to check that a message is from it."""

import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request

from django.conf import settings

OLDEST = 300  # seconds


class NoAnswer(Exception):
    """Perhaps it has heard us, and perhaps it hasn't. Ask again with the same key."""


def ask(path, data=None, key=None):
    request = urllib.request.Request(  # noqa: S310 (the address comes from the settings)
        settings.SPARKPAY_URL + path,
        data=None if data is None else json.dumps(data).encode(),
        headers={
            "Authorization": f"Bearer {settings.SPARKPAY_KEY}",
            "Content-Type": "application/json",
            **({"Idempotency-Key": str(key)} if key else {}),
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:  # noqa: S310
            return json.load(answer)
    except (OSError, ValueError) as error:
        raise NoAnswer(str(error)) from error


def new_payment(order, back_to):
    data = {"cents": order.total, "reference": order.code, "back_to": back_to}
    return ask("/payments", data, key=order.code)["page"]


def new_refund(refund):
    data = {"cents": refund.cents, "reference": refund.order.code, "refund": str(refund.key)}
    return ask("/refunds", data, key=refund.key)


def is_genuine(body, header, now=None):
    """The header looks like `t=1767000000,v1=5257a8…`. The signature covers the time and the raw body."""
    parts = dict(part.split("=", 1) for part in header.split(",") if "=" in part)
    sent = parts.get("t", "")
    if not (sent.isascii() and sent.isdigit() and len(sent) < 12):
        return False
    if abs((now or time.time()) - int(sent)) > OLDEST:
        return False
    return hmac.compare_digest(sign(body, sent).encode(), parts.get("v1", "").encode())


def sign(body, sent):
    return hmac.new(
        settings.SPARKPAY_SECRET.encode(), sent.encode() + b"." + body, hashlib.sha256
    ).hexdigest()
```

Think about `NoAnswer` for a moment. The line broke. Has Sparkpay heard you, or not? **You can't know.** If you ask again, there might be two payments. If you don't, there might be none. That's why Sparkpay takes an idempotency key as well, like all the real ones. With the same key it gives the same answer, and makes nothing new. Then the way out is simple: when in doubt, ask again.

And one more rule: **never talk to another company inside a transaction**. If it takes ten seconds to answer, your locks are held for ten seconds. Then nobody else can buy a mug. In `pay`, the order was saved long before.

## Step 6: has it been paid?

After paying, the customer comes back to your site. Is that the proof? No. Anybody can type that address. And some people pay and close the window at once, and never come back.

The proof is a message that Sparkpay sends **directly to your server**. It's called a **webhook**. It has four habits that you have to be ready for:

| What happens | What you do |
|---|---|
| Anybody can send you such a message | Check the signature |
| It comes twice, or five times | Remember its number, and count it once |
| It comes late, after the order has expired | Look what's still possible |
| It isn't what you expected | Don't guess. Call a person |

**The signature.** You and Sparkpay share a secret. Sparkpay puts it together with the message and makes a fingerprint, with HMAC. You do the same and compare. Whoever doesn't know the secret can't make the fingerprint. Look at `is_genuine` above. It uses `request.body`, the raw bytes, because if you read the JSON and write it again, a space may have moved. The time is signed as well. Otherwise somebody could record a genuine message and play it to you next year.

**Once.** The rest is in `shop/steps.py`:

```python
@transaction.atomic
def receive(event):
    """If anything fails in here, nothing is saved, and Sparkpay sends the message again."""
    message, new = Message.objects.get_or_create(id=event["id"], defaults={"body": event})
    if not new:
        return
    if handle := {"payment.paid": _paid, "refund.done": _refunded}.get(event["type"]):
        message.problem = handle(event) or ""
        if message.problem:  # trying again wouldn't help. Somebody has to look
            log.error("message %s: %s", message.pk, message.problem)
            message.save(update_fields=["problem"])


def _paid(event):
    order = Order.objects.select_for_update().filter(code=event["reference"]).first()
    if order is None:
        return "for an order that we don't have"
    if event["cents"] != order.total:
        return f"{money.show(event['cents'])} for {order}, which costs {money.show(order.total)}"
    if order.paid_at:
        return "" if event["payment"] == order.payment else f"{order} has been paid twice"
    order.paid_at = timezone.now()
    order.payment = event["payment"]
    order.status = Status.PAID if order.status == Status.PLACED or _still_there(order) else Status.CANCELLED
    order.save(update_fields=["status", "paid_at", "payment"])
    if order.status == Status.PAID:
        ledger.paid(order)
    else:
        ledger.paid_too_late(order)
        Refund.objects.create(order=order, cents=order.total, reason="Paid too late, and sold out meanwhile")
    return ""


def _still_there(order):
    """The order has expired, and now it's paid after all. Perhaps nobody has bought the things yet."""
    try:
        with transaction.atomic():
            _take(dict(order.lines.values_list("product_id", "number")))
    except SoldOut:
        return False
    return True
```

`Message` has the number of the message as its primary key. If it's there already, we're done. The important part is that the message and all that it causes are saved **in the same transaction**. If something crashes in the middle, the message is forgotten, too. Sparkpay gets a 500, and tries again later. If you saved the message first and worked afterwards, a crash in between would mean: marked as done, and never done.

But a number alone isn't enough. A company might tell you the same news twice, with two numbers. So `_paid` also looks at the order: is it paid already? Then there's nothing to do.

**Late.** The order has expired, the mug is back on the shelf, and now the money comes after all. If the mug is still there, take it again, and everything is fine. If somebody else has it, you have money that isn't yours. The order is cancelled and the money goes back, and nobody has to write an angry email first.

**Strange.** A payment of $0.01 for an order that costs $31.39. Or for one that you don't know. Trying again won't help, so the answer is 200, or Sparkpay would send it for days. But `problem` says what's wrong, and a person looks at it.

### Now the rush

`rush.py` plays a hundred visitors with real forms and cookies, and all of them press the button at the same moment:

:::solution rush.py
```python
"""A hundred people want the same thing at the same moment: python rush.py the-last-dragon"""

import http.cookiejar
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

SHOP = "http://127.0.0.1:8000"
PEOPLE = 100


class Visitor:
    """A browser without a window: it keeps cookies and sends the forms that are on the page."""

    def __init__(self):
        self.cookies = urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        self.browser = urllib.request.build_opener(self.cookies)

    def go(self, address, **form):
        data = urllib.parse.urlencode(form).encode() if form else None
        with self.browser.open(urllib.parse.urljoin(SHOP, address), data, timeout=60) as answer:
            self.address, self.page = answer.url, answer.read().decode()

    def field(self, name):
        return re.search(rf'name="{name}" value="([^"]*)"', self.page)[1]


def visit(number, start, results):
    try:
        me = Visitor()
        me.go("/")
        me.go(PUT, number=1, csrfmiddlewaretoken=me.field("csrfmiddlewaretoken"))
        form = {name: me.field(name) for name in ("csrfmiddlewaretoken", "key", "seen")}
        start.wait(30)  # everybody presses the button together
        me.go("/basket/", email=f"visitor{number}@example.org", **form)
        if "/orders/" not in me.address:
            results.append("too late")
            return
        me.go(me.address + "pay/", csrfmiddlewaretoken=me.field("csrfmiddlewaretoken"))
        me.go(me.address, card="good")
        results.append("paid")
    except Exception as error:
        results.append(f"error: {error!r}")
        start.abort()  # don't let the others wait


if __name__ == "__main__":
    first = Visitor()
    first.go("/")
    # The form of this product is the one before its button
    card = next(part for part in first.page.split("<li") if sys.argv[1].replace("-", " ") in part.lower())
    PUT = re.search(r'action="([^"]+)"', card)[1]
    start, results = threading.Barrier(PEOPLE), []
    people = [threading.Thread(target=visit, args=(i, start, results)) for i in range(PEOPLE)]
    began = time.perf_counter()
    for thread in people:
        thread.start()
    for thread in people:
        thread.join()
    for result, number in Counter(results).most_common():
        print(f"{number:4} {result}")
    print(f"{time.perf_counter() - began:.1f} s")
```
:::

A few things to sell, with `shop/management/commands/fill_shelves.py`:

```python
THINGS = [
    ("Ember mug", 1450, 40),
    ("Ash bowl", 2399, 25),
    ("Cinder vase", 7900, 4),
    ("The last dragon", 19999, 1),
]


class Command(BaseCommand):
    help = "A few things to sell."

    def handle(self, **options):
        for name, price, number in THINGS:
            slug = name.lower().replace(" ", "-")
            product, new = Product.objects.get_or_create(slug=slug, defaults={"name": name, "price": price})
            if new:
                deliver(product, number, "The first ones")
```

Sparkpay runs in a second terminal, in a rough mood. Then it sends its messages late, two or three times, and in any order:

```bash
uv run manage.py migrate
uv run manage.py fill_shelves
uv run uvicorn config.asgi:application
uv run python sparkpay.py --rough     # in another terminal
```

```text
$ uv run python rush.py ember-mug
  60 too late
  40 paid
6.7 s
$ uv run python rush.py the-last-dragon
  99 too late
   1 paid
5.7 s
```

Exactly 40 mugs and one dragon. Everyone else reads "Only 0 of Ember mug left", and hasn't paid a cent.

## Step 7: paying back

A mug arrives broken. You open the order in the admin, and want to pay back five dollars. What if Sparkpay doesn't answer at that moment?

Do it in two steps. First only write down that it **has to be done**. Then a second program does it, and tries until it works:

```python
@transaction.atomic
def refund(order_pk, cents, reason):
    """Only writes down that it has to be done. `send_refunds` does it."""
    order = Order.objects.select_for_update().get(pk=order_pk)
    left = order.total - order.refunded if order.paid_at else 0
    if not 0 < cents <= left:
        raise Refused(f"Between $0.01 and {money.show(left)}, please.")
    return Refund.objects.create(order=order, cents=cents, reason=reason)


def send_refunds():
    """Can stop at any point, and start again. Sparkpay knows the key, and pays each one back once."""
    for one in Refund.objects.filter(sent=None).select_related("order").order_by("pk"):
        sparkpay.new_refund(one)
        Refund.objects.filter(pk=one.pk).update(sent=timezone.now())
```

This is called an **outbox**. You know it already: your job queue from D12 does the same. `order.refunded` counts what's still on its way, too. Otherwise two colleagues could each pay back the whole amount in the same minute.

Follow a crash through `send_refunds`. The line breaks after Sparkpay has heard it, but before we've written `sent`. The next run sends it again, with the same key. Sparkpay knows the key, and doesn't pay twice.

`shop/management/commands/tidy.py` does what has to be done every minute:

```python
import logging

from django.core.management.base import BaseCommand

from shop import sparkpay, steps

log = logging.getLogger("kilnshop")


class Command(BaseCommand):
    help = "Every minute: put the things of unpaid orders back, and send refunds to Sparkpay."

    def handle(self, **options):
        while order := steps.expire_one():
            log.info("%s has expired", order)
        try:
            steps.send_refunds()
        except sparkpay.NoAnswer as error:
            log.warning("Sparkpay doesn't answer, the refunds have to wait: %s", error)
```

:::solution The admin, with a button for paying back
`shop/admin.py`:

```python
from django import forms
from django.contrib import admin, messages
from django.db import transaction

from . import money, steps
from .models import Booking, Delivery, Entry, Line, Message, Order, Product, Refund


class ReadOnly:
    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "price", "tax", "stock"]
    prepopulated_fields = {"slug": ["name"]}
    readonly_fields = ["stock"]


class DeliveryForm(forms.ModelForm):
    class Meta:
        model = Delivery
        fields = ["product", "number", "note"]

    def clean(self):
        data = super().clean()
        if not self.errors and data["product"].stock + data["number"] < 0:
            raise forms.ValidationError("There aren't that many left.")
        return data


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    form = DeliveryForm
    list_display = ["created", "product", "number", "note"]

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        obj.pk = steps.deliver(obj.product, obj.number, obj.note).pk


class LineInline(ReadOnly, admin.TabularInline):
    model = Line


class RefundInline(ReadOnly, admin.TabularInline):
    model = Refund


class RefundForm(admin.helpers.ActionForm):
    dollars = forms.DecimalField(required=False, decimal_places=2, label="Dollars")


@admin.register(Order)
class OrderAdmin(ReadOnly, admin.ModelAdmin):
    list_display = ["id", "email", "status", "money", "created"]
    list_filter = ["status"]
    search_fields = ["email", "code"]
    inlines = [LineInline, RefundInline]
    action_form = RefundForm
    actions = ["pay_back"]

    @admin.display(description="total")
    def money(self, order):
        return money.show(order.total)

    @admin.action(description="Pay back")
    def pay_back(self, request, orders):
        """All of it, or the amount next to the button."""
        form = RefundForm(request.POST)
        form.fields["action"].choices = self.get_action_choices(request)
        if not form.is_valid():
            return self.message_user(request, "That's not an amount.", messages.ERROR)
        dollars = form.cleaned_data["dollars"]
        try:
            with transaction.atomic():
                for order in orders:
                    cents = order.total - order.refunded if dollars is None else int(dollars * 100)
                    steps.refund(order.pk, cents, "From the shop")
                    self.log_change(request, order, f"{money.show(cents)} back")
        except steps.Refused as reason:
            return self.message_user(request, f"{order}: {reason}", messages.ERROR)
        self.message_user(request, "It's on its way.")


@admin.register(Message)
class MessageAdmin(ReadOnly, admin.ModelAdmin):
    list_display = ["id", "received", "problem"]
    list_filter = [("problem", admin.EmptyFieldListFilter)]


class EntryInline(ReadOnly, admin.TabularInline):
    model = Entry


@admin.register(Booking)
class BookingAdmin(ReadOnly, admin.ModelAdmin):
    list_display = ["id", "order", "text", "created"]
    inlines = [EntryInline]
```

Orders, messages and bookings can be read but not changed. Whoever changes an amount by hand makes the books wrong, and always with the best intentions.
:::

## Step 8: a book that always adds up

You could calculate your income from the orders. But then an error in the orders is an error in your income, and nothing tells you. For 500 years, merchants have done it differently. They write down each movement of money **twice**: where it came from, and where it went. That's called **double-entry bookkeeping**.

Somebody pays $31.39 for two mugs:

| Account | Amount | |
|---|---|---|
| `sparkpay` | +$31.39 | Sparkpay holds it for us |
| `sales` | −$29.00 | that's where it came from |
| `tax` | −$2.39 | and this part belongs to the state |

Together that's zero, always. If it isn't, somebody has made a mistake, and you know it **at that moment**. `shop/ledger.py`:

```python
"""The account book. Every booking says where money came from and where it went."""

from django.db import transaction
from django.db.models import Sum

from . import money
from .models import Account, Booking, Entry, Status


@transaction.atomic
def book(order, text, **cents):
    booking = Booking.objects.create(order=order, text=text)
    Entry.objects.bulk_create(
        Entry(booking=booking, account=Account(account), cents=value) for account, value in cents.items()
    )
    return booking


def paid(order):
    book(order, "paid", sparkpay=order.total, sales=-order.net, tax=-order.tax)


def paid_too_late(order):
    """We have the money and nothing to give for it, so it isn't ours."""
    book(order, "paid too late", sparkpay=order.total, customers=-order.total)


def paid_back(refund):
    order = refund.order
    if order.status == Status.CANCELLED:
        book(order, "paid back", sparkpay=-refund.cents, customers=refund.cents)
        return
    # Of 5 dollars back, how much was tax? Look at all that has been paid back, or the cents drift apart
    before = order.total - balance(Account.SPARKPAY, order)
    net, tax = (
        after - earlier
        for after, earlier in zip(shares(order, before + refund.cents), shares(order, before), strict=True)
    )
    book(order, "paid back", sparkpay=-refund.cents, sales=net, tax=tax)


def shares(order, cents):
    return money.split(cents, [order.net, order.tax])


def balance(account, order=None):
    entries = Entry.objects.filter(account=account)
    if order:
        entries = entries.filter(booking__order=order)
    return entries.aggregate(sum=Sum("cents", default=0))["sum"]
```

Look at `paid_back`. If you pay back five dollars, how much of it was tax? You divide it in proportion. But if you pay back three times and round three times, a cent may drift off. So it calculates what the shares of **everything so far** are, and books the difference. After the whole amount has been paid back, every account is at zero again.

Two promises are too important for Python. Nobody may change the past, and each booking must be zero. `shop/migrations/0002_the_book_is_final.py`:

```python
from django.db import migrations

FINAL = """
CREATE FUNCTION shop_book_is_final() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'the account book cannot be changed, only added to'
        USING ERRCODE = 'integrity_constraint_violation';
END
$$;
CREATE TRIGGER shop_book_is_final BEFORE UPDATE OR DELETE ON shop_entry
    FOR EACH ROW EXECUTE FUNCTION shop_book_is_final();
CREATE TRIGGER shop_book_is_final BEFORE UPDATE OR DELETE ON shop_booking
    FOR EACH ROW EXECUTE FUNCTION shop_book_is_final();
"""
NOT_FINAL = """
DROP TRIGGER shop_book_is_final ON shop_entry;
DROP TRIGGER shop_book_is_final ON shop_booking;
DROP FUNCTION shop_book_is_final();
"""

# One entry alone is never zero. So PostgreSQL looks at the end of the transaction, when all are there
ZERO = """
CREATE FUNCTION shop_booking_is_zero() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (SELECT sum(cents) FROM shop_entry WHERE booking_id = NEW.booking_id) <> 0 THEN
        RAISE EXCEPTION 'booking % does not add up to zero', NEW.booking_id
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN NULL;
END
$$;
CREATE CONSTRAINT TRIGGER shop_booking_is_zero AFTER INSERT ON shop_entry
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION shop_booking_is_zero();
"""
NOT_ZERO = """
DROP TRIGGER shop_booking_is_zero ON shop_entry;
DROP FUNCTION shop_booking_is_zero();
"""


class Migration(migrations.Migration):
    dependencies = [("shop", "0001_initial")]
    operations = [migrations.RunSQL(FINAL, NOT_FINAL), migrations.RunSQL(ZERO, NOT_ZERO)]
```

The second one is a **constraint trigger**, and it's `DEFERRED`: it looks at the end of the transaction. After the first of three entries, the sum can't be zero yet.

If you've booked something wrong, you don't erase it. You book the opposite, and then the right thing. Everybody can still see what happened.

### Do the others see it the same way?

Your book adds up. But does it match the shelf, and what Sparkpay says? `shop/management/commands/check_books.py` asks every night:

```python
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q, Sum

from shop import ledger, sparkpay
from shop.models import Account, Line, Message, Order, Product
from shop.money import show


class Command(BaseCommand):
    help = "Every night: does everything add up, and does Sparkpay see it the same way?"

    def handle(self, **options):
        wrong = [*self.stock(), *self.money(), *self.messages()]
        for account, name in Account.choices:
            self.stdout.write(f"{name:35} {show(ledger.balance(account)):>14}")
        if wrong:
            raise CommandError("\n".join(wrong))
        self.stdout.write("Everything adds up.")

    def stock(self):
        """What came in, minus what's in orders, has to be what's on the shelf."""
        held = Line.objects.filter(order__status__in=Order.HOLDS_STOCK)
        for product in Product.objects.all():
            came = product.deliveries.aggregate(sum=Sum("number", default=0))["sum"]
            gone = held.filter(product=product).aggregate(sum=Sum("number", default=0))["sum"]
            if came - gone != product.stock:
                yield f"{product}: {came} came, {gone} are in orders, and {product.stock} are left?"

    def money(self):
        """Go through the payments of Sparkpay one by one, and then look for some that only we know."""
        ours = {
            order.code: order.received
            for order in Order.objects.annotate(
                received=Sum(
                    "bookings__entries__cents", filter=Q(bookings__entries__account=Account.SPARKPAY)
                )
            ).exclude(received=None)
        }
        for payment in sparkpay.ask("/payments")["payments"]:
            code, theirs = payment["reference"], payment["paid"] - payment["refunded"]
            if theirs != ours.pop(code, 0):
                yield f"{code}: Sparkpay says {show(theirs)}, and our book says something else"
        for code in ours:
            yield f"{code}: Sparkpay knows nothing about it"

    def messages(self):
        for message in Message.objects.exclude(problem=""):
            yield f"message {message.pk}: {message.problem}"
```

After the rush:

```text
$ uv run manage.py check_books
Money that Sparkpay holds for us           $844.49
What we've sold                           -$779.99
Tax that we owe the state                  -$64.50
Money that isn't ours and goes back          $0.00
Everything adds up.
```

The amounts at `sales` are below zero, because that's where the money comes from. Accountants are used to it.

This command is worth more than many tests. Tests check the cases that you've thought of. This one finds that **something** is wrong, even if you've never thought of it.

## Step 9: tests

Most tests are quick ones without any network. `Shop` has a few helpers. One of them signs a message just like Sparkpay does. `shop/tests/base.py`:

```python
import json
import time
import uuid

from shop import money, sparkpay, steps
from shop.models import Account, Product


class Shop:
    def product(self, name="Ember mug", price=1450, stock=5, tax=825):
        product = Product.objects.create(name=name, slug=name.lower().replace(" ", "-"), price=price, tax=tax)
        steps.deliver(product, stock)
        product.refresh_from_db()
        return product

    def place(self, *things, key=None):
        """things: (product, number), …"""
        seen = sum(p.price * n + money.tax_on(p.price * n, p.tax) for p, n in things)
        return steps.place({p.pk: n for p, n in things}, "ada@example.org", key or uuid.uuid4(), seen)

    def paid(self, order, **changes):
        """What Sparkpay says when an order has been paid."""
        event = {"id": f"ev_{uuid.uuid4().hex}", "type": "payment.paid", "payment": f"pay_{order.pk}"}
        return {**event, "reference": order.code, "cents": order.total, **changes}

    def paid_back(self, refund, **changes):
        event = {"id": f"ev_{uuid.uuid4().hex}", "type": "refund.done", "payment": "pay_1"}
        more = {"reference": refund.order.code, "refund": str(refund.key), "cents": refund.cents}
        return {**event, **more, **changes}

    def post(self, event, *, age=0, signature=None):
        body, sent = json.dumps(event).encode(), str(int(time.time()) - age)
        signature = signature or f"t={sent},v1={sparkpay.sign(body, sent)}"
        headers = {"Sparkpay-Signature": signature}
        return self.client.post("/sparkpay/messages/", body, "application/json", headers=headers)

    def stock(self, product):
        product.refresh_from_db()
        return product.stock

    def book(self):
        from shop.ledger import balance

        return {account.value: balance(account) for account in Account if balance(account)}
```

`shop/tests/test_payments.py`:

```python
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.utils import timezone

from shop import ledger, sparkpay, steps
from shop.models import Booking, Entry, Message, Order, Refund

from .base import Shop


class MessageTests(Shop, TestCase):
    def setUp(self):
        self.mug = self.product()
        self.order = self.place((self.mug, 2))  # $29.00 and $2.39 tax

    def status(self):
        self.order.refresh_from_db()
        return self.order.status

    def test_paid(self):
        self.assertEqual(self.post(self.paid(self.order)).status_code, 200)
        self.assertEqual(self.status(), "paid")
        self.assertEqual(self.book(), {"sparkpay": 3139, "sales": -2900, "tax": -239})

    def test_the_same_message_three_times(self):
        event = self.paid(self.order)
        self.assertEqual({self.post(event).status_code for _ in range(3)}, {200})
        self.assertEqual(Booking.objects.count(), 1)

    def test_the_same_news_with_another_number(self):
        self.post(self.paid(self.order))
        self.post(self.paid(self.order))
        self.assertEqual((Booking.objects.count(), Message.objects.exclude(problem="").count()), (1, 0))

    def test_forged_or_old(self):
        event = self.paid(self.order)
        for wrong in (
            {"signature": "t=1,v1=0"},
            {"signature": "nonsense"},
            {"age": -301},
            {"age": 301},
        ):
            with self.subTest(wrong):
                self.assertEqual(self.post(event, **wrong).status_code, 400)
        genuine = f"t=1700000000,v1={sparkpay.sign(b'{}', '1700000000')}"
        self.assertTrue(sparkpay.is_genuine(b"{}", genuine, now=1700000100))
        self.assertFalse(sparkpay.is_genuine(b"{ }", genuine, now=1700000100))
        self.assertEqual(self.status(), "placed")

    def test_not_what_we_asked_for(self):
        for changes in ({"cents": 1}, {"reference": "unknown"}):
            self.assertEqual(self.post(self.paid(self.order, **changes)).status_code, 200)
        self.assertEqual(Message.objects.exclude(problem="").count(), 2)
        self.assertEqual((self.status(), self.book()), ("placed", {}))

    def test_a_crash_forgets_the_message_too(self):
        event = self.paid(self.order)
        with mock.patch.object(ledger, "paid", side_effect=OSError), self.assertRaises(OSError):
            self.post(event)
        self.assertFalse(Message.objects.exists())
        self.post(event)
        self.assertEqual(self.status(), "paid")

    def expire(self):
        Order.objects.filter(pk=self.order.pk).update(created=timezone.now() - timedelta(minutes=16))
        steps.expire_one()

    def test_late_but_still_there(self):
        self.expire()
        self.post(self.paid(self.order))
        self.assertEqual((self.status(), self.stock(self.mug)), ("paid", 3))

    def test_too_late(self):
        self.expire()
        self.place((self.mug, 4))
        self.post(self.paid(self.order))
        self.assertEqual((self.status(), self.stock(self.mug)), ("cancelled", 1))
        self.assertEqual(self.book(), {"sparkpay": 3139, "customers": -3139})
        self.post(self.paid_back(Refund.objects.get()))
        self.assertEqual(self.book(), {})


class RefundTests(Shop, TestCase):
    def setUp(self):
        self.order = self.place((self.product(price=999), 1))  # $9.99 and $0.82 tax
        self.post(self.paid(self.order))

    def test_in_three_parts_down_to_zero(self):
        for cents in (100, 333, 648):
            self.post(self.paid_back(steps.refund(self.order.pk, cents, "cracked")))
        self.assertEqual(self.book(), {})
        with self.assertRaises(steps.Refused):
            steps.refund(self.order.pk, 1, "more")

    def test_never_more_than_was_paid(self):
        for cents in (0, -5, 1082):
            with self.assertRaises(steps.Refused):
                steps.refund(self.order.pk, cents, "")
        steps.refund(self.order.pk, 1000, "cracked")
        with self.assertRaisesMessage(steps.Refused, "$0.81"):  # what's on its way counts already
            steps.refund(self.order.pk, 82, "cracked")

    def test_not_paid_yet(self):
        order = self.place((self.product("Bowl"), 1))
        with self.assertRaises(steps.Refused):
            steps.refund(order.pk, 1, "")

    def test_sparkpay_is_away_for_a_while(self):
        refund = steps.refund(self.order.pk, 100, "cracked")
        with mock.patch.object(sparkpay, "ask", side_effect=sparkpay.NoAnswer), self.assertLogs("kilnshop"):
            call_command("tidy")
        with mock.patch.object(sparkpay, "ask") as ask:
            call_command("tidy")
            call_command("tidy")
        ask.assert_called_once()
        self.assertEqual(ask.call_args.kwargs["key"], refund.key)

    def test_twice_and_unknown(self):
        refund = steps.refund(self.order.pk, 100, "cracked")
        self.post(self.paid_back(refund))
        self.post(self.paid_back(refund))
        self.assertEqual(Booking.objects.count(), 2)
        self.post(self.paid_back(refund, cents=99))
        self.assertEqual(Message.objects.exclude(problem="").count(), 1)

    def test_from_the_admin(self):
        self.client.force_login(User.objects.create_superuser("boss"))
        data = {"action": "pay_back", "_selected_action": [self.order.pk], "dollars": "2.50"}
        self.client.post("/admin/shop/order/", data)
        self.assertEqual(Refund.objects.get().cents, 250)
        self.assertContains(
            self.client.post("/admin/shop/order/", {**data, "dollars": "99"}, follow=True), "Between"
        )
        self.client.post("/admin/shop/order/", {**data, "dollars": ""})
        self.assertEqual(self.order.refunded, self.order.total)


class BookTests(Shop, TestCase):
    def setUp(self):
        self.mug = self.product()
        self.order = self.place((self.mug, 1))
        self.post(self.paid(self.order))

    def test_nobody_changes_the_past(self):
        for change in (lambda: Entry.objects.update(cents=0), lambda: Booking.objects.filter().delete()):
            with self.assertRaises(IntegrityError), transaction.atomic():
                change()

    def test_a_booking_that_is_not_zero(self):
        with self.assertRaisesMessage(IntegrityError, "does not add up to zero"), transaction.atomic():
            ledger.book(self.order, "wrong", sparkpay=5, sales=-4)
            with connection.cursor() as cursor:
                cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")  # look now, and not at the end

    def check(self, paid):
        payments = [{"reference": self.order.code, "paid": paid, "refunded": 0}]
        with mock.patch.object(sparkpay, "ask", return_value={"payments": payments}):
            call_command("check_books", stdout=(out := StringIO()))
        return out.getvalue()

    def test_check_books(self):
        self.assertIn("Everything adds up.", self.check(self.order.total))
        with self.assertRaisesMessage(CommandError, "our book says something else"):
            self.check(5)
        type(self.mug).objects.update(stock=7)
        with self.assertRaisesMessage(CommandError, "5 came, 1 are in orders, and 7 are left?"):
            self.check(self.order.total)

    def test_a_delivery_in_the_admin(self):
        self.client.force_login(User.objects.create_superuser("boss"))
        for number, stock in ((10, 14), (-20, 14), (-4, 10)):
            self.client.post("/admin/shop/delivery/add/", {"product": self.mug.pk, "number": number})
            self.assertEqual(self.stock(self.mug), stock)
        for page in ("order", "product", "delivery", "booking", "message"):
            self.assertEqual(self.client.get(f"/admin/shop/{page}/").status_code, 200)
        self.assertEqual(self.client.get(f"/admin/shop/order/{self.order.pk}/change/").status_code, 200)
```

For the rush, there are real threads. A `TestCase` packs everything into one transaction, and other connections can't see into it. So `RushTests` is a `TransactionTestCase`, as in D9. `shop/tests/test_orders.py`:

```python
import threading
import uuid
from datetime import timedelta
from unittest import mock

from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from shop import sparkpay, steps
from shop.models import Order, Product

from .base import Shop


class PlaceTests(Shop, TestCase):
    def test_what_was_agreed_stays(self):
        mug, bowl = self.product(), self.product("Ash bowl", 2399)
        order = self.place((mug, 2), (bowl, 1))
        self.assertEqual((order.net, order.tax, order.total), (5299, 239 + 198, 5736))
        Product.objects.update(price=99_999, name="New")
        self.assertEqual([str(line) for line in order.lines.all()], ["2 x Ember mug", "1 x Ash bowl"])
        self.assertEqual((self.stock(mug), self.stock(bowl)), (3, 4))

    def test_all_or_nothing(self):
        mug, dragon = self.product(), self.product("Dragon", stock=1)
        with self.assertRaisesMessage(steps.SoldOut, "Only 1 of Dragon left."):
            self.place((mug, 2), (dragon, 2))
        self.assertEqual((self.stock(mug), Order.objects.count()), (5, 0))

    def test_the_price_has_changed(self):
        mug = self.product()
        Product.objects.update(price=9999)
        with self.assertRaisesMessage(steps.Refused, "The price has changed. It's $108.24 now."):
            self.place((mug, 1))
        self.assertEqual(self.stock(mug), 5)

    def test_not_paid_in_time(self):
        mug = self.product()
        old, new = self.place((mug, 2)), self.place((mug, 1))
        Order.objects.filter(pk=old.pk).update(created=timezone.now() - timedelta(minutes=16))
        self.assertEqual((steps.expire_one(), steps.expire_one()), (old, None))
        new.refresh_from_db()
        self.assertEqual((self.stock(mug), new.status), (4, "placed"))

    def test_things_that_break(self):
        mug = self.product()
        steps.deliver(mug, -2, "fell down")
        with self.assertRaises(steps.Refused):
            steps.deliver(mug, -4)
        self.assertEqual((self.stock(mug), mug.deliveries.count()), (3, 2))


class RushTests(Shop, TransactionTestCase):
    """Real threads with real connections. A TestCase would keep them all in one transaction."""

    def together(self, *jobs):
        results, start = [], threading.Barrier(len(jobs))

        def run(job):
            start.wait()
            try:
                results.append(job())
            except steps.SoldOut:
                results.append(None)
            finally:
                connection.close()

        threads = [threading.Thread(target=run, args=(job,)) for job in jobs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(len(results), len(jobs))
        return results

    def test_the_last_three(self):
        dragon = self.product(stock=3)
        orders = self.together(*[lambda: self.place((dragon, 1))] * 8)
        self.assertEqual((len(orders) - orders.count(None), self.stock(dragon)), (3, 0))

    def test_pressed_twice(self):
        mug, key = self.product(), uuid.uuid4()
        orders = self.together(*[lambda: self.place((mug, 1), key=key)] * 6)
        self.assertEqual((len(set(orders)), self.stock(mug)), (1, 4))

    def test_two_baskets_in_different_order(self):
        mug, bowl = self.product(stock=50), self.product("Ash bowl", stock=50)
        one, two = (lambda: self.place((mug, 1), (bowl, 1))), (lambda: self.place((bowl, 1), (mug, 1)))
        self.together(*[one, two] * 5)
        self.assertEqual((self.stock(mug), self.stock(bowl)), (40, 40))


class PageTests(Shop, TestCase):
    def order(self, **changes):
        form = self.client.get("/basket/").context["form"].initial
        return self.client.post("/basket/", {**form, "email": "ada@example.org", **changes}, follow=True)

    def test_from_the_shelf_to_the_payment_page(self):
        mug = self.product()
        self.client.post(f"/basket/{mug.pk}/", {"number": 2}, follow=True)
        page = self.order()
        self.assertContains(page, "Pay $31.39")
        order = Order.objects.get()
        with mock.patch.object(sparkpay, "ask", return_value={"page": "http://127.0.0.1:9000/pay/1"}) as ask:
            answer = self.client.post(f"/orders/{order.code}/pay/")
        self.assertRedirects(answer, "http://127.0.0.1:9000/pay/1", fetch_redirect_response=False)
        self.assertEqual(ask.call_args.args[1]["cents"], 3139)
        self.assertEqual(ask.call_args.kwargs["key"], order.code)
        self.assertContains(self.client.get("/basket/"), "nothing in it")

    def test_sparkpay_is_away(self):
        order = self.place((self.product(), 1))
        with mock.patch.object(sparkpay.urllib.request, "urlopen", side_effect=TimeoutError):
            page = self.client.post(f"/orders/{order.code}/pay/", follow=True)
        self.assertContains(page, "You haven&#x27;t paid yet")
        self.assertContains(page, "Pay $15.70")

    def test_the_basket_changed_in_another_window(self):
        mug = self.product()
        self.client.post(f"/basket/{mug.pk}/", {"number": 1})
        old = self.client.get("/basket/").context["form"].initial
        self.client.post(f"/basket/{mug.pk}/", {"number": 5})
        self.assertContains(self.order(**old), "Your basket has changed")
        self.assertFalse(Order.objects.exists())

    def test_the_back_button(self):
        mug = self.product()
        self.client.post(f"/basket/{mug.pk}/", {"number": 1})
        form = {**self.client.get("/basket/").context["form"].initial, "email": "ada@example.org"}
        first, second = (self.client.post("/basket/", form) for _ in range(2))
        self.assertEqual(first.url, second.url)
        self.assertEqual(self.stock(mug), 4)

    def test_nonsense(self):
        mug = self.product()
        for number in ("-1", "21", "x", ""):
            self.client.post(f"/basket/{mug.pk}/", {"number": number})
        self.assertNotIn("basket", self.client.session)
        self.assertEqual(self.client.get("/orders/1/").status_code, 404)
```

:::solution The tests for money
`shop/tests/test_money.py`:

```python
from django.test import SimpleTestCase

from shop.money import show, split, tax_on


class MoneyTests(SimpleTestCase):
    def test_tax(self):
        for cents, rate, tax in ((1450, 825, 120), (100, 825, 8), (200, 725, 15), (1, 825, 0), (0, 825, 0)):
            with self.subTest(cents=cents, rate=rate):
                self.assertEqual(tax_on(cents, rate), tax)

    def test_the_parts_are_the_whole(self):
        self.assertEqual(split(100, [1, 1, 1]), [34, 33, 33])
        self.assertEqual(split(5, [1000, 1]), [5, 0])
        for cents in range(200):
            for weights in ([1450, 120], [1, 2, 3, 4], [7, 7, 7], [0, 5]):
                self.assertEqual(sum(split(cents, weights)), cents)

    def test_show(self):
        self.assertEqual([show(n) for n in (0, 5, 123456, -250)], ["$0.00", "$0.05", "$1,234.56", "-$2.50"])
```
:::

```text
$ uv run manage.py test --noinput
Found 34 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.................2026-12-24 11:54:55,285 ERROR kilnshop: message ev_b459088dccba4e27a4add812733a1da0: $0.01 for Order 15, which costs $31.39
2026-12-24 11:54:55,289 ERROR kilnshop: message ev_5460fb6eb04c4c27a7fa3e382122024e: for an order that we don't have
..........2026-12-24 11:54:55,722 ERROR kilnshop: message ev_9c492cf8a76841189415814a73098ab1: a refund that we haven't asked for
.......
----------------------------------------------------------------------
Ran 34 tests in 1.584s

OK
Destroying test database for alias 'default'...
```

The three `ERROR` lines belong there. They're the messages that a person should look at.

## How it works

The whole life of an order:

```text
              paid in time
   placed ───────────────────▶ paid ──▶ (paid back, all or some)
     │                          ▲
     │ 15 minutes               │ paid late, and still there
     ▼                          │
   expired ─────────────────────┤
                                │ paid late, and sold out
                                ▼
                            cancelled ──▶ (all of it paid back)
```

Three programs work on it: the site, Sparkpay, and `tidy`. They don't wait for each other, and each of them can crash at any moment. It still comes out right, because of three habits that you'll need in every system that talks to another one:

1. **Everything that can be sent twice has a key**, and whoever receives it remembers the key.
2. **What belongs together is saved together**: the message with its effect, the stock with the order.
3. **Somebody compares**, every night, and says it aloud when two sides disagree.

You can't have "exactly once" over a network. Nobody can. You can have "at least once", and a receiver who doesn't mind.

## Practice

**1.** Ada orders, and pays after 15 minutes and one second. `tidy` and the message from Sparkpay arrive in the same moment. What happens?

:::answer
Both want to lock the row of the order. If the message gets it first, the order is paid. `tidy` skips locked rows, and next time the order isn't `placed` any more. If `tidy` gets it first, the message waits. Then it finds an expired order, and takes the things again if they're still there. In both cases it comes out right.
:::

**2.** Sparkpay keeps 2.9 % and 30 cents of each payment. How do you book that?

:::answer
With one more account, `fees`. For $31.39 the fee is $1.21. When Sparkpay reports it, book `fees` +121 and `sparkpay` −121. The customer has still paid $31.39, and the sale is still $29.00. Only what Sparkpay holds for you gets smaller. `check_books` has to know about it, too.
:::

**3.** Why does a wrong amount get the answer 200? Wouldn't an error be more honest?

:::answer
The status isn't for people. It tells Sparkpay whether to try again. The message has arrived and it's saved, so trying again makes no sense. After many errors, some companies even turn off your address, and then the good messages don't arrive either. The error is told to the one who can do something about it: it's in the log, in the admin and in `check_books`.
:::

> [!PROJECT]
> **Vouchers.** "FIRE" gives 10 % off, but only for the first 50 orders, and only until Sunday. The discount is worked out for the whole order, but each line may have a different tax. So it has to be divided among the lines, to the cent. When 100 people use the voucher at the same moment, 50 of them get it. If an order expires, its use of the voucher comes back. And the total on the page has to be the total of the order.

:::hint
You have all the tools. `split` divides the discount. The voucher is used up in the same way as the stock, with one `update`. The most work is in the tests.
:::

:::solution Project solution
```diff
--- a/shop/models.py
+++ b/shop/models.py
@@ -5,2 +5,3 @@
 from django.db.models import F, Q, Sum
+from django.db.models.functions import Upper
 from django.urls import reverse
@@ -53,2 +54,18 @@
 
+class Voucher(models.Model):
+    code = models.CharField(max_length=30, unique=True)
+    percent = models.PositiveSmallIntegerField()
+    left = models.PositiveIntegerField(help_text="How many orders may still use it")
+    ends = models.DateTimeField()
+
+    class Meta:
+        constraints = [
+            models.CheckConstraint(condition=Q(percent__range=(1, 90)), name="voucher_percent_makes_sense"),
+            models.CheckConstraint(condition=Q(code=Upper("code")), name="voucher_code_in_capitals"),
+        ]
+
+    def __str__(self):
+        return self.code
+
+
 class Order(models.Model):
@@ -60,2 +77,3 @@
     status = models.CharField(max_length=10, choices=Status, default=Status.PLACED)
+    voucher = models.ForeignKey(Voucher, on_delete=models.PROTECT, null=True, related_name="+")
     net = models.PositiveIntegerField()
@@ -97,4 +115,7 @@
     number = models.PositiveIntegerField()
+    off = models.PositiveIntegerField(default=0, help_text="This line's share of the voucher")
     net = models.GeneratedField(
-        expression=F("price") * F("number"), output_field=models.PositiveIntegerField(), db_persist=True
+        expression=F("price") * F("number") - F("off"),
+        output_field=models.PositiveIntegerField(),
+        db_persist=True,
     )
--- a/shop/steps.py
+++ b/shop/steps.py
@@ -10,3 +10,3 @@
 from . import ledger, money, sparkpay
-from .models import Delivery, Line, Message, Order, Product, Refund, Status
+from .models import Delivery, Line, Message, Order, Product, Refund, Status, Voucher
 
@@ -50,3 +50,3 @@
 
-def place(items, email, key, seen):
+def place(items, email, key, seen, code=""):
     """Take the things off the shelf, and write down what was agreed. `seen` is the total on the page."""
@@ -59,2 +59,5 @@
         products = Product.objects.in_bulk(items)  # after _take, so nobody can change them any more
+        voucher = _use(code) if code else None
+        full = [products[pk].price * number for pk, number in items.items()]
+        off = discounts(full, voucher)
         lines = [
@@ -65,5 +68,6 @@
                 number=items[product.pk],
-                tax=money.tax_on(product.price * items[product.pk], product.tax),
+                off=less,
+                tax=money.tax_on(before - less, product.tax),
             )
-            for product in map(products.get, items)
+            for product, before, less in zip(map(products.get, items), full, off, strict=True)
         ]
@@ -73,3 +77,4 @@
                 "email": email,
-                "net": sum(line.price * line.number for line in lines),
+                "voucher": voucher,
+                "net": sum(full) - sum(off),
                 "tax": sum(line.tax for line in lines),
@@ -88,2 +93,18 @@
 
+def discounts(full, voucher):
+    """One discount for the whole order, divided among the lines, because each has its own tax."""
+    return money.split(sum(full) * voucher.percent // 100, full) if voucher else [0] * len(full)
+
+
+def find_voucher(code):
+    return Voucher.objects.filter(code=code.strip().upper(), ends__gt=timezone.now(), left__gt=0)
+
+
+def _use(code):
+    """The same trick as with the stock: ask and take in a single step."""
+    if not find_voucher(code).update(left=F("left") - 1):
+        raise Refused("This voucher doesn't work any more.")
+    return Voucher.objects.get(code=code.strip().upper())
+
+
 @transaction.atomic
@@ -95,2 +116,3 @@
         _put_back(order)
+        Voucher.objects.filter(pk=order.voucher_id).update(left=F("left") + 1)
         order.status = Status.EXPIRED
--- a/shop/views.py
+++ b/shop/views.py
@@ -10,3 +10,3 @@
 
-from . import sparkpay, steps
+from . import money, sparkpay, steps
 from .basket import MOST, Basket
@@ -22,2 +22,3 @@
     key = forms.UUIDField(widget=forms.HiddenInput)
+    code = forms.CharField(widget=forms.HiddenInput, required=False)
     seen = forms.IntegerField(widget=forms.HiddenInput)
@@ -51,6 +52,24 @@
     lines = mine.lines()
-    net, tax = sum(line[2] for line in lines), sum(line[3] for line in lines)
+    code = request.GET.get("voucher", "")
+    voucher = steps.find_voucher(code).first() if code else None
+    if code and not voucher:
+        messages.error(request, "This voucher doesn't work, or not any more.")
+    full = [net for _, _, net, _ in lines]
+    off = steps.discounts(full, voucher)
+    net = sum(full) - sum(off)
+    tax = sum(money.tax_on(line[2] - less, line[0].tax) for line, less in zip(lines, off, strict=True))
     if not form.is_bound:
-        form = CheckoutForm(initial={"key": mine.key, "seen": net + tax})
-    context = {"lines": lines, "net": net, "tax": tax, "total": net + tax, "form": form, "most": MOST}
+        form = CheckoutForm(
+            initial={"key": mine.key, "seen": net + tax, "code": voucher.code if voucher else ""}
+        )
+    context = {
+        "voucher": voucher,
+        "off": sum(off),
+        "lines": lines,
+        "net": net,
+        "tax": tax,
+        "total": net + tax,
+        "form": form,
+        "most": MOST,
+    }
     return render(request, "shop/basket.html", context)
@@ -58,3 +77,3 @@
 
-def checkout(mine, email, key, seen):
+def checkout(mine, email, key, seen, code):
     if order := Order.objects.filter(key=key).first():
@@ -63,3 +82,3 @@
         raise steps.Refused("Your basket has changed in another window. Please look at it again.")
-    order = steps.place(mine.items, email, key, seen)
+    order = steps.place(mine.items, email, key, seen, code)
     mine.clear()
--- a/shop/templates/shop/basket.html
+++ b/shop/templates/shop/basket.html
@@ -21,2 +21,7 @@
     </ul>
+    <form>
+      <label>Voucher <input name="voucher" value="{{ voucher.code }}"></label>
+      <button class="quiet">Use it</button>
+    </form>
+    {% if voucher %}<p>{{ voucher.percent }} % off: {{ off|money }}</p>{% endif %}
     <p>Tax: {{ tax|money }}</p>
--- a/shop/admin.py
+++ b/shop/admin.py
@@ -5,3 +5,3 @@
 from . import money, steps
-from .models import Booking, Delivery, Entry, Line, Message, Order, Product, Refund
+from .models import Booking, Delivery, Entry, Line, Message, Order, Product, Refund, Voucher
 
@@ -111 +111,6 @@
     inlines = [EntryInline]
+
+
+@admin.register(Voucher)
+class VoucherAdmin(admin.ModelAdmin):
+    list_display = ["code", "percent", "left", "ends"]
```

`makemigrations` writes the migration, but it doesn't work: "Modifying GeneratedFields is not supported". Django can't change the formula of a generated column. You have to remove the column and add it again. It loses nothing, because PostgreSQL works out all the values again. In `shop/migrations/0003_voucher.py`:

```python
# makemigrations wrote an AlterField here, but Django can't change a generated column
migrations.RemoveField(model_name="line", name="net"),
migrations.AddField(
    model_name="line",
    name="net",
    field=models.GeneratedField(
        db_persist=True,
        expression=django.db.models.expressions.CombinedExpression(
            django.db.models.expressions.CombinedExpression(
                models.F("price"), "*", models.F("number")
            ),
            "-",
            models.F("off"),
        ),
        output_field=models.PositiveIntegerField(),
    ),
),
migrations.CreateModel(
```

`shop/tests/test_vouchers.py`:

```python
import uuid
from datetime import timedelta

from django.db import transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from shop import steps
from shop.models import Order, Voucher

from .base import Shop
from .test_orders import RushTests


class VoucherShop(Shop):
    def voucher(self, percent=10, left=3, **more):
        ends = timezone.now() + timedelta(days=1)
        return Voucher.objects.create(
            **{"code": "FIRE", "percent": percent, "left": left, "ends": ends, **more}
        )

    def buy(self, *things, code="fire"):
        voucher = steps.find_voucher(code).first()
        full = [product.price * number for product, number in things]
        off = steps.discounts(full, voucher)
        seen = sum(
            before - less + steps.money.tax_on(before - less, thing[0].tax)
            for thing, before, less in zip(things, full, off, strict=True)
        )
        return steps.place({p.pk: n for p, n in things}, "ada@example.org", uuid.uuid4(), seen, code)


class VoucherTests(VoucherShop, TestCase):
    def test_every_line_has_its_share_and_its_tax(self):
        self.voucher()
        order = self.buy((self.product(price=1000), 1), (self.product("Book", price=333, tax=0), 1))
        self.assertEqual(
            [(line.off, line.net, line.tax) for line in order.lines.all()], [(100, 900, 74), (33, 300, 0)]
        )
        self.assertEqual((order.net, order.tax), (1200, 74))
        self.post(self.paid(order))
        self.assertEqual(self.book(), {"sparkpay": 1274, "sales": -1200, "tax": -74})

    def test_it_comes_back_when_nobody_pays(self):
        voucher, mug = self.voucher(left=1), self.product()
        order = self.buy((mug, 1))
        with self.assertRaisesMessage(steps.Refused, "doesn't work any more"), transaction.atomic():
            self.buy((mug, 1))
        self.assertEqual(self.stock(mug), 4)
        Order.objects.filter(pk=order.pk).update(created=timezone.now() - timedelta(hours=1))
        steps.expire_one()
        voucher.refresh_from_db()
        self.assertEqual(voucher.left, 1)

    def test_over(self):
        self.voucher(ends=timezone.now())
        with self.assertRaises(steps.Refused):
            self.buy((self.product(), 1))

    def test_the_page_and_the_order_agree(self):
        self.voucher(percent=33)
        for product in (self.product(), self.product("Ash bowl", 2399)):
            self.client.post(f"/basket/{product.pk}/", {"number": 3})
        form = self.client.get("/basket/?voucher=fire").context["form"].initial
        page = self.client.post("/basket/", {**form, "email": "ada@example.org"}, follow=True)
        self.assertContains(page, "Waiting for your payment")


class VoucherRushTests(VoucherShop, TransactionTestCase):
    together = RushTests.together

    def test_the_last_two_uses(self):
        self.voucher(left=2)
        mug = self.product(stock=50)

        def buy():
            try:
                return self.buy((mug, 1))
            except steps.Refused:
                return None

        orders = self.together(*[buy] * 6)
        self.assertEqual((6 - orders.count(None), self.stock(mug)), (2, 48))
```

If an order is paid late, it keeps its discount, even if the voucher has been used up meanwhile. The customer was promised that price.
:::

## Quick reference

| Task | How |
|---|---|
| Store money | Whole cents, in an `IntegerField` |
| Divide without losing a cent | Round down, then hand out the rest |
| Take from a stock | `filter(stock__gte=n).update(stock=F("stock") - n)` |
| Avoid deadlocks | Lock rows in the same order, everywhere |
| Press twice, order once | A unique key in the form |
| Check a signature | `hmac.new(secret, time + b"." + body, sha256)` and `hmac.compare_digest` |
| A view without a CSRF token | `@csrf_exempt`, only if something else proves the sender |
| Check at the end of the transaction | `CREATE CONSTRAINT TRIGGER … DEFERRABLE INITIALLY DEFERRED` |
| Check it now after all | `SET CONSTRAINTS ALL IMMEDIATE` |

## Self-check

**Q1.** Why isn't `if product.stock >= 1: product.stock -= 1; product.save()` enough, even inside `transaction.atomic()`?

:::answer
A transaction doesn't stop others from reading. Two of them read the same number, and each writes its own result. You need a lock (`select_for_update`), or a single `UPDATE` with the condition in it.
:::

**Q2.** The customer is back on your page after paying, and the order still says "Waiting for your payment". Is that a bug?

:::answer
No. The proof is the message from Sparkpay, and it may take a few seconds longer than the customer. Tell people to look again in a moment. Never mark an order as paid because somebody has opened a page.
:::

**Q3.** `check_books` says "Sparkpay says $10.70, and our book says something else", and one minute later all is well. What was it?

:::answer
A refund on its way. Sparkpay has paid it back already, and its message hasn't arrived yet. When two systems talk to each other, there's always a moment when they disagree. That's why you compare at night, and why you look again before you get alarmed.
:::

> [!CHECK]
> You're done with D20 when `rush.py` sells exactly as many as there are, with Sparkpay in a rough mood, and `check_books` says "Everything adds up." Next, a system that has to stay awake when all the others are down: [D21, the uptime monitor](/tracks/django/d21-uptime).

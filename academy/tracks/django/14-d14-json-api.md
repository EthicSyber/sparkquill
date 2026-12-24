---
title: "D14: An API for other programs"
group: "Part 2: Emberdesk, built to last"
summary: "Let scripts and other systems open tickets: a JSON API with tokens, versions, clear errors and limits."
decks: [python, web-dev, http-status-codes]
---
## What you'll build

A door for programs. A server opens a ticket when its disk is nearly full, a chat bot answers one, and the company's report counts them. They get JSON in place of pages, and a token in place of a password.

## What you'll learn

- What an API is, first with plain Django and nothing else
- The same with Django REST framework, and what you get for it
- Tokens: stored as hashes, limited in time and rights, easy to withdraw
- Errors that a program can read, and pages of results that don't skip anything
- A description of the API that's checked by the tests

## What makes a program different?

| A person | A program |
|---|---|
| reads the page and finds the button | needs the same names in the same places, for years |
| signs in with a password and a second step | runs at night, alone |
| sees "something went wrong" and thinks | needs a number that says what to do now |
| clicks once a second at most | asks a thousand times if you let it |

An API is a promise. You can move a button on a page tomorrow. If you rename a field in the API, programs that you've never heard of break tonight.

## Step 1: tokens

Never give a program somebody's password. It would be in a file on a server, it could do everything, and you couldn't take it back without locking the person out. A **token** is a password for one purpose.

```bash
uv add djangorestframework drf-spectacular
uv run manage.py startapp api
```

`api/models.py`:

```python
import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

PREFIX = "ember_"


def hash_of(text):
    return hashlib.sha256(text.encode()).hexdigest()


class TokenManager(models.Manager):
    def issue(self, owner, name, *, can_write=False, days=365):
        """Make a token and give back (token, text). The text exists only here and now."""
        text = PREFIX + secrets.token_urlsafe(32)
        token = self.create(
            owner=owner,
            name=name,
            can_write=can_write,
            hash=hash_of(text),
            hint=text[: len(PREFIX) + 4],
            expires=timezone.now() + timedelta(days=days),
        )
        return token, text

    def find(self, text):
        """The token, if it's valid now, and its owner too."""
        valid = Q(withdrawn=None, expires__gt=timezone.now(), owner__is_active=True)
        return self.filter(valid, hash=hash_of(text)).select_related("owner").first()


class Token(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tokens")
    name = models.CharField("what is it for?", max_length=60)
    can_write = models.BooleanField("may change things", default=False)
    hash = models.CharField(max_length=64, unique=True, editable=False)
    hint = models.CharField(max_length=10, editable=False)
    created = models.DateTimeField(auto_now_add=True)
    expires = models.DateTimeField(editable=False)
    withdrawn = models.DateTimeField(null=True, editable=False)
    used = models.DateTimeField("last used", null=True, editable=False)

    objects = TokenManager()

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return f"{self.name} ({self.hint}…)"
```

Four decisions are in there:

- **Only the hash is stored.** If somebody steals the database, they have no tokens. Passwords need a slow hash (D3), because people choose bad ones and they can be guessed. This text is 32 random bytes, and nobody guesses those, so a fast hash is enough. That's good, because it's needed for each request.
- **It starts with `ember_`.** If a token ends up in a public repository, a scanner can find it. Several companies search for such beginnings and tell you.
- **It only reads, unless you say otherwise**, and it ends after a year.
- **`used`** shows when it was last used. "Never used" and "last used ten months ago" can go.

People make them on a page of their own. `api/pages.py`:

```python
"""The page where people make and withdraw their tokens."""

from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from .models import Token


class TokenForm(forms.ModelForm):
    class Meta:
        model = Token
        fields = ["name", "can_write"]


@never_cache
@require_http_methods(["GET", "POST"])
def tokens(request):
    form, text = TokenForm(request.POST or None), None
    if form.is_valid():
        _, text = Token.objects.issue(request.user, **form.cleaned_data)
        form = TokenForm()
    mine = request.user.tokens.filter(withdrawn=None, expires__gt=timezone.now())
    return render(request, "api/tokens.html", {"form": form, "text": text, "tokens": mine})


@require_POST
def withdraw(request, pk):
    token = get_object_or_404(request.user.tokens, pk=pk)
    token.withdrawn = token.withdrawn or timezone.now()
    token.save(update_fields=["withdrawn"])
    messages.success(request, f"{token} doesn't work any more.")
    return redirect("tokens")
```

The new token is shown once, right in the answer, and it isn't put into a message or a redirect. From then on, only its first letters are known.

:::answer The page, and the link to it
`api/templates/api/tokens.html`:

```html
{% extends "desk/base.html" %}

{% block title %}Tokens | {{ block.super }}{% endblock %}

{% block content %}
  <h1>Tokens for programs</h1>
  {% if text %}
    <p class="message">Copy your new token now. It's never shown again.</p>
    <pre>{{ text }}</pre>
  {% endif %}
  <ul class="cards">
    {% for token in tokens %}
      <li class="card">
        <h2>{{ token }}</h2>
        <p class="tag">
          {{ token.can_write|yesno:"reads and writes,only reads" }}, until {{ token.expires|date:"j M Y" }},
          {% if token.used %}last used {{ token.used|timesince }} ago{% else %}never used{% endif %}
        </p>
        <form method="post" action="{% url 'withdraw-token' token.pk %}">
          {% csrf_token %}
          <button class="danger">Withdraw</button>
        </form>
      </li>
    {% empty %}
      <li>You have no tokens.</li>
    {% endfor %}
  </ul>
  <h2>New token</h2>
  <form method="post">
    {% csrf_token %}
    {{ form.as_div }}
    <button>Make it</button>
  </form>
{% endblock %}
```

In `base.html`, next to "New ticket":

```html
      <a href="{% url 'tokens' %}">Tokens</a>
```
:::

## Step 2: plain Django

You don't need a framework to answer with JSON. Here's a list of tickets, and a way to make one, in `api/plain.py`:

```python
import json

from django.contrib.auth.decorators import login_not_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from desk import steps
from desk.forms import TicketForm
from desk.models import Ticket

from .models import Token


def as_json(ticket):
    return {"id": ticket.pk, "title": ticket.title, "status": ticket.status, "created": ticket.created}


@csrf_exempt
@login_not_required
@require_http_methods(["GET", "POST"])
def tickets(request):
    token = Token.objects.find(request.headers.get("Authorization", "").removeprefix("Bearer "))
    if token is None:
        return JsonResponse({"title": "No valid token"}, status=401, headers={"WWW-Authenticate": "Bearer"})
    if request.method == "GET":
        found = Ticket.objects.visible_to(token.owner)[:50]
        return JsonResponse({"results": [as_json(ticket) for ticket in found]})
    if not token.can_write:
        return JsonResponse({"title": "This token may only read"}, status=403)
    try:
        data = json.loads(request.body)
    except ValueError:
        return JsonResponse({"title": "That isn't JSON"}, status=400)
    form = TicketForm(data if isinstance(data, dict) else {}, instance=Ticket(requester=token.owner))
    if not form.is_valid():
        return JsonResponse({"title": "Some fields aren't right", "errors": form.errors}, status=400)
    return JsonResponse(as_json(steps.send(form.instance)), status=201)
```

```text
$ curl -s http://127.0.0.1:8000/api/plain/ -H 'Authorization: Bearer ember_adas-token'
{"results": [{"id": 2, "title": "No coffee", "status": "new", "created": "2026-12-24T10:27:17.257Z"}, {"id": 1, "title": "Printer on fire", "status": "new", "created": "2026-12-24T10:27:17.249Z"}]}
$ curl -s http://127.0.0.1:8000/api/plain/ -H 'Authorization: Bearer ember_adas-token' -d '{"title": "Disk full"}'
{"title": "Some fields aren't right", "errors": {"description": ["This field is required."]}}
```

That's an API. Look at what it does, because every API has these parts: who's asking, may they, is the input right, do it, answer with the right number. Two decorators need a reason:

- **`login_not_required`**: the program has no session. The view checks the token itself.
- **`csrf_exempt`**: isn't that dangerous? A forged form works because the **browser** sends the cookie along by itself. No browser sends an `Authorization` header by itself. Without a cookie, there's nothing to forge. But that's only true as long as this view ignores the session, and this one does.

For two addresses, that's all you need. For twenty, you'd write the same lines twenty times. That's when a framework is worth it. Delete `plain.py`.

## Step 3: the same with a framework

**Django REST framework**, or DRF, has a class for each of those parts. First, who's asking. `api/authentication.py`:

```python
from datetime import timedelta

from django.utils import timezone
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.throttling import BaseThrottle

from accounts.limits import allowed

from .models import Token


class TokenAuthentication(BaseAuthentication):
    """Authorization: Bearer ember_…"""

    def authenticate(self, request):
        kind, _, text = get_authorization_header(request).decode("latin-1").partition(" ")
        if kind.lower() != "bearer":
            return None
        token = Token.objects.find(text.strip())
        if token is None:
            raise AuthenticationFailed("This token is unknown, expired or withdrawn.")
        now = timezone.now()
        if token.used is None or token.used < now - timedelta(minutes=5):
            Token.objects.filter(pk=token.pk).update(used=now)
        return token.owner, token

    def authenticate_header(self, request):
        return "Bearer"


class TokenMayDoThis(BasePermission):
    message = "This token may only read."

    def has_permission(self, request, view):
        return bool(request.auth) and (request.method in SAFE_METHODS or request.auth.can_write)


class TokenThrottle(BaseThrottle):
    """120 requests a minute for each token, counted in the database (D13)."""

    def allow_request(self, request, view):
        return request.auth is None or allowed(f"api:{request.auth.pk}", 120, 1)

    def wait(self):
        return 60


class TokenScheme(OpenApiAuthenticationExtension):
    target_class = TokenAuthentication
    name = "token"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer"}
```

`TokenThrottle` uses the counter from D13. DRF has throttles of its own, but they count in the cache, which by default is separate in each server process. With four processes, "120 a minute" would be 480.

Next, what a ticket looks like from outside. A **serializer** is for JSON what a form is for HTML. `api/serializers.py`:

```python
from rest_framework import serializers

from desk.models import Reply, Status, Ticket
from desk.steps import steps_for


class TicketSerializer(serializers.ModelSerializer):
    requester = serializers.CharField(source="requester.name", read_only=True)
    assignee = serializers.CharField(source="assignee.name", read_only=True, allow_null=True)
    steps = serializers.SerializerMethodField(help_text="The statuses this ticket can go to, for you, now.")

    class Meta:
        model = Ticket
        fields = [
            "id", "title", "description", "status", "requester", "assignee", "created", "updated", "steps",
        ]  # fmt: skip
        read_only_fields = ["status"]

    def get_steps(self, ticket) -> list[str]:
        return [to for to, _ in steps_for(self.context["request"].user, ticket)]


class ReplySerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.name", read_only=True)

    class Meta:
        model = Reply
        fields = ["id", "author", "text", "internal", "created"]

    def validate_internal(self, internal):
        if internal and not self.context["request"].user.is_agent:
            raise serializers.ValidationError("Only agents write internal notes.")
        return internal


class StepSerializer(serializers.Serializer):
    to = serializers.ChoiceField(choices=Status.choices)
    seen = serializers.ChoiceField(choices=Status.choices, help_text="The status you know. 409 if it's old.")


class FilterSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Status.choices, required=False)
    updated_since = serializers.DateTimeField(required=False)
```

> [!PITFALL]
> Name the fields, one by one. With `fields = "__all__"`, each column that you add to the model from now on is public at once. That's the mistake from D4, and here nobody sees it, because there's no page to look at.

`steps` tells the program what it can do with this ticket now. Then the rules don't have to be written again in each program.

The views, `api/views.py`:

```python
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import CursorPagination
from rest_framework.response import Response

from desk import steps
from desk.models import Ticket

from .serializers import FilterSerializer, ReplySerializer, StepSerializer, TicketSerializer


class NewestFirst(CursorPagination):
    page_size = 50
    max_page_size = 100
    page_size_query_param = "size"
    ordering = ["-created", "-id"]


class TicketViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet
):
    serializer_class = TicketSerializer
    pagination_class = NewestFirst
    queryset = Ticket.objects.none()

    def get_queryset(self):
        return Ticket.objects.visible_to(self.request.user).select_related("requester", "assignee")

    @extend_schema(parameters=[FilterSerializer])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def filter_queryset(self, tickets):
        if self.action != "list":
            return tickets
        wanted = FilterSerializer(data=self.request.query_params)
        wanted.is_valid(raise_exception=True)
        if "status" in wanted.validated_data:
            tickets = tickets.filter(status=wanted.validated_data["status"])
        if "updated_since" in wanted.validated_data:
            tickets = tickets.filter(updated__gte=wanted.validated_data["updated_since"])
        return tickets

    def perform_create(self, serializer):
        ticket = Ticket(requester=self.request.user, **serializer.validated_data)
        serializer.instance = steps.send(ticket)

    @extend_schema(request=StepSerializer, responses=TicketSerializer)
    @action(detail=True, methods=["post"])
    def step(self, request, pk):
        wanted = StepSerializer(data=request.data)
        wanted.is_valid(raise_exception=True)
        ticket = steps.move(self.get_object().pk, by=request.user, **wanted.validated_data)
        return Response(self.get_serializer(ticket).data)

    @extend_schema(responses=ReplySerializer(many=True))
    @action(detail=True, pagination_class=None, serializer_class=ReplySerializer)
    def replies(self, request, pk):
        replies = self.get_object().replies.visible_to(request.user).select_related("author")
        return Response(self.get_serializer(replies, many=True).data)

    @extend_schema(request=ReplySerializer, responses={201: ReplySerializer})
    @replies.mapping.post
    def add_reply(self, request, pk):
        wanted = self.get_serializer(data=request.data)
        wanted.is_valid(raise_exception=True)
        reply = steps.reply(self.get_object().pk, by=request.user, **wanted.validated_data)
        return Response(self.get_serializer(reply).data, status=status.HTTP_201_CREATED)
```

A **viewset** is several views in one class: the list, one ticket, a new one, and two actions of your own. Notice what's **not** in there. No rules. `visible_to`, `steps.send`, `steps.move` and `steps.reply` do the work, as they do for the pages. So the history gets its line, Ada gets her email, and the race is over before it starts. That's why you put it all in `steps.py`.

`api/urls.py`:

```python
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView
from rest_framework.routers import SimpleRouter

from .views import TicketViewSet

app_name = "api"

router = SimpleRouter()
router.register("tickets", TicketViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
]
```

And in `config/urls.py`, with `from api import pages`:

```python
path("api/v1/", include("api.urls")),
path("tokens/", pages.tokens, name="tokens"),
path("tokens/<int:pk>/withdraw/", pages.withdraw, name="withdraw-token"),
```

The version is in the address from the first day. If you have to break the promise one day, you make `v2`, and `v1` keeps working until the last program has moved.

In the settings, add `"api"`, `"rest_framework"` and `"drf_spectacular"` to `INSTALLED_APPS`, and:

```python
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["api.authentication.TokenAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["api.authentication.TokenMayDoThis"],
    "DEFAULT_THROTTLE_CLASSES": ["api.authentication.TokenThrottle"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "api.errors.handle",
}
SPECTACULAR_SETTINGS = {
```

```python
SPECTACULAR_SETTINGS = {
    "TITLE": "Emberdesk",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {"StatusEnum": "desk.models.Status"},
}
```

By default, DRF also accepts a browser's session, forms, and shows an HTML page for each address. That's handy for trying things out. Here it's JSON and tokens and nothing else, because everything you don't need is something you don't have to protect.

```bash
uv run manage.py makemigrations api
uv run manage.py migrate
```

```text
$ curl -s 'http://127.0.0.1:8000/api/v1/tickets/?size=1' -H 'Authorization: Bearer ember_graces-token' | python -m json.tool
{
    "next": "http://127.0.0.1:8000/api/v1/tickets/?cursor=cD0yMDI2LTEyLTI0KzEwJTNBMjclM0ExNy4yNTczODIlMkIwMCUzQTAw&size=1",
    "previous": null,
    "results": [
        {
            "id": 2,
            "title": "No coffee",
            "description": "Help",
            "status": "new",
            "requester": "Ada",
            "assignee": null,
            "created": "2026-12-24T10:27:17.257382Z",
            "updated": "2026-12-24T10:27:17.257393Z",
            "steps": [
                "open"
            ]
        }
    ]
}
```

## Step 4: errors that help

A person reads the text. A program looks at the number, so the number has to be right:

| Number | It means | What the program does |
|---|---|---|
| 400 | your data is wrong | stop, and tell somebody |
| 401 | no valid token | stop, and get a new one |
| 403 | valid, but not for this | stop |
| 404 | doesn't exist, or isn't yours | stop |
| 409 | not possible now, things have changed | load it again, and decide again |
| 429 | too much | wait as long as `Retry-After` says |
| 500, 503 | our fault | wait, and try again |

`api/errors.py` gives them all the same form. There's a standard for it, RFC 9457:

```python
"""Every error has the same form: application/problem+json, RFC 9457."""

from django.http import JsonResponse
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.views import exception_handler

from desk.steps import StepRefused


class Conflict(APIException):
    status_code = 409
    default_detail = "That isn't possible now."


def problem(status, title, **more):
    body = {"status": status, "title": title, **more}
    return JsonResponse(body, status=status, content_type="application/problem+json")


def handle(error, context):
    if isinstance(error, StepRefused):
        error = Conflict(str(error))
    response = exception_handler(error, context)
    if response is None:
        return None  # a mistake of ours: let Django log it and answer 500
    if isinstance(error, ValidationError):
        found = problem(400, "Some fields aren't right.", errors=response.data)
    else:
        found = problem(response.status_code, str(response.data["detail"]))
    for name in ("WWW-Authenticate", "Retry-After", "Allow"):
        if name in response:
            found[name] = response[name]
    return found
```

```text
$ curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/api/v1/tickets/1/step/ -H 'Authorization: Bearer ember_graces-token' -H 'Content-Type: application/json' -d '{"to": "open", "seen": "new"}' -o /dev/null
 200
$ curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/api/v1/tickets/1/step/ -H 'Authorization: Bearer ember_graces-token' -H 'Content-Type: application/json' -d '{"to": "open", "seen": "new"}'
{"status": 409, "title": "Somebody was quicker: this ticket is being worked on now."} 409
$ curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/api/v1/tickets/ -H 'Authorization: Bearer ember_adas-token' -H 'Content-Type: application/json' -d '{"title": "Disk full"}'
{"status": 400, "title": "Some fields aren't right.", "errors": {"description": ["This field is required."]}} 400
$ curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/api/v1/tickets/ -H 'Authorization: Bearer ember_wrong'
{"status": 401, "title": "This token is unknown, expired or withdrawn."} 401
```

`handle` answers with `None` for mistakes that it doesn't know. Then Django logs them and answers 500. Never catch everything and answer 400: you'd tell the program that it's their fault, and you'd never hear about your own.

## Step 5: pages that don't skip

In D5 you made pages with "give me number 26 to 50". For a program that reads **everything**, that has a hole. While it reads page 1, a new ticket arrives at the top. Everything moves down by one, and the last ticket of page 1 is now the first of page 2. The program gets it twice. If a ticket disappears, it misses one.

`CursorPagination` doesn't count. Its `next` address says "after this ticket", and that stays true whatever happens at the top. There's a price: no "page 7", and no total. A program needs neither. It's also quick on the last page, and D15 shows why that matters.

## Step 6: a description

How does somebody learn what your API can do? By hand-written documentation, which is wrong after a month. Or by a description that's made from the code. `drf-spectacular` writes it in the OpenAPI format:

```text
$ uv run manage.py spectacular 2>/dev/null | head -24
openapi: 3.0.3
info:
  title: Emberdesk
  version: 1.0.0
paths:
  /api/v1/tickets/:
    get:
      operationId: tickets_list
      parameters:
      - name: cursor
        required: false
        in: query
        description: The pagination cursor value.
        schema:
          type: string
      - name: size
        required: false
        in: query
        description: Number of results to return per page.
        schema:
          type: integer
      - in: query
        name: status
        schema:
```

Many programs read this format. They make a page to try things out, or a ready-made client in twenty languages. The tests make sure that it's complete.

## Step 7: a program that uses it

`disk_watch.py` runs on some other server. It has only the address and a token:

```python
"""Opens a ticket when the disk is nearly full. Uses only what comes with Python.

EMBERDESK_TOKEN=ember_… python disk_watch.py http://127.0.0.1:8000
"""

import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request


def call(site, path, data=None):
    request = urllib.request.Request(  # noqa: S310
        f"{site}/api/v1{path}",
        json.dumps(data).encode() if data else None,
        {"Authorization": f"Bearer {os.environ['EMBERDESK_TOKEN']}", "Content-Type": "application/json"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=10) as answer:  # noqa: S310
                return json.load(answer)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503) or attempt == 3:
                sys.exit(f"{error.code}: {json.load(error)}")
            time.sleep(int(error.headers.get("Retry-After", 5)))


def main(site, limit=90):
    disk = shutil.disk_usage("/")
    percent = round(100 * disk.used / disk.total)
    if percent < limit:
        return print(f"{percent}% full. Nothing to do.")
    title = f"Disk of {os.uname().nodename} is nearly full"
    if any(ticket["title"] == title for ticket in call(site, "/tickets/?status=new")["results"]):
        return print("There's a ticket already.")
    ticket = call(site, "/tickets/", {"title": title, "description": f"{percent}% of / is used."})
    print(f"Ticket {ticket['id']} is {ticket['status']}.")


if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:]))
```

```text
$ export EMBERDESK_TOKEN=ember_adas-token; uv run disk_watch.py http://127.0.0.1:8000; uv run disk_watch.py http://127.0.0.1:8000
Ticket 3 is new.
There's a ticket already.
```

Write a small client for your own API. You'll notice what's missing. This one looks for an open ticket first, so it doesn't open a new one each hour. That needed the filter for the status.

## Step 8: tests

`api/tests/test_api.py`:

```python
from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from api.models import Token
from desk import steps
from desk.tests.base import People


class ApiTests(People, TestCase):
    def setUp(self):
        self.make_people()
        self.printer = self.ticket()
        self.address = f"/api/v1/tickets/{self.printer.pk}/"

    def call(self, user, method, address, data=None, can_write=True):
        _, text = Token.objects.issue(user, "test", can_write=can_write)
        return self.ask(text, method, address, data)

    def ask(self, text, method, address, data=None):
        headers = {"Authorization": f"Bearer {text}"} if text else {}
        ask = getattr(self.client, method)
        return ask(address, data, content_type="application/json", headers=headers)

    def test_a_ticket_and_back(self):
        made = self.call(self.ada, "post", "/api/v1/tickets/", {"title": "Disk full", "description": "db1"})
        self.assertEqual(made.status_code, 201)
        found = self.call(self.ada, "get", f"/api/v1/tickets/{made.json()['id']}/").json()
        self.assertEqual((found["title"], found["requester"], found["status"]), ("Disk full", "Ada", "new"))

    def test_without_a_valid_token_nothing_works(self):
        self.client.force_login(self.ada)  # a browser's session isn't enough
        for text in ("", "ember_wrong", "ember_é"):
            answer = self.ask(text, "get", self.address)
            self.assertEqual((answer.status_code, answer["WWW-Authenticate"]), (401, "Bearer"))

    def test_tokens_end(self):
        for change in (
            {"withdrawn": timezone.now()},
            {"expires": timezone.now() - timedelta(seconds=1)},
        ):
            token, text = Token.objects.issue(self.ada, "x")
            self.assertEqual(self.ask(text, "get", self.address).status_code, 200)
            Token.objects.filter(pk=token.pk).update(**change)
            self.assertEqual(self.ask(text, "get", self.address).status_code, 401)
        _, text = Token.objects.issue(self.ada, "x")
        self.ada.is_active = False
        self.ada.save()
        self.assertEqual(self.ask(text, "get", self.address).status_code, 401)

    def test_a_reading_token_changes_nothing(self):
        answer = self.call(self.grace, "post", f"{self.address}step/", {"to": "open", "seen": "new"}, False)
        self.assertEqual((answer.status_code, answer.json()["title"]), (403, "This token may only read."))

    def test_the_same_rules_as_on_the_pages(self):
        self.assertEqual(self.call(self.eve, "get", self.address).status_code, 404)
        self.assertEqual(self.call(self.eve, "get", "/api/v1/tickets/").json()["results"], [])
        self.assertEqual(
            self.call(self.eve, "post", f"{self.address}replies/", {"text": "x"}).status_code, 404
        )
        steps.reply(self.printer.pk, "Not again", by=self.grace, internal=True)
        self.assertEqual(self.call(self.ada, "get", f"{self.address}replies/").json(), [])
        self.assertEqual(len(self.call(self.linus, "get", f"{self.address}replies/").json()), 1)
        note = {"text": "x", "internal": True}
        self.assertEqual(self.call(self.ada, "post", f"{self.address}replies/", note).status_code, 400)

    def test_steps(self):
        move = {"to": "open", "seen": "new"}
        first = self.call(self.grace, "post", f"{self.address}step/", move)
        self.assertEqual(
            (first.json()["assignee"], first.json()["steps"]), ("Grace", ["waiting", "solved", "new"])
        )
        second = self.call(self.linus, "post", f"{self.address}step/", move)
        self.assertEqual((second.status_code, second["Content-Type"]), (409, "application/problem+json"))
        self.assertIn("quicker", second.json()["title"])

    def test_mistakes_have_names(self):
        answer = self.call(self.ada, "post", "/api/v1/tickets/", {"title": "x" * 200, "status": "closed"})
        self.assertEqual(answer.status_code, 400)
        self.assertEqual(set(answer.json()["errors"]), {"title", "description"})
        self.assertEqual(self.call(self.ada, "get", "/api/v1/tickets/?status=odd").status_code, 400)

    def test_every_ticket_once_even_if_new_ones_arrive(self):
        for number in range(8):
            self.ticket(f"Ticket {number}")
        _, text = Token.objects.issue(self.ada, "x")
        seen, address = [], "/api/v1/tickets/?size=4"
        while address:
            page = self.ask(text, "get", address).json()
            seen += [ticket["title"] for ticket in page["results"]]
            address = page["next"]
            self.ticket("Newer")
        self.assertEqual(len(seen), 9)
        self.assertEqual(len(set(seen)), 9)

    def test_too_many(self):
        _, text = Token.objects.issue(self.ada, "x")
        codes = [self.ask(text, "get", self.address).status_code for _ in range(121)]
        self.assertEqual(codes, [200] * 120 + [429])
        self.assertEqual(self.ask(text, "get", self.address)["Retry-After"], "60")

    def test_the_description_fits_the_api(self):
        out = StringIO()
        call_command("spectacular", "--validate", "--fail-on-warn", stdout=out)
        self.assertIn("/api/v1/tickets/{id}/step/", out.getvalue())


class TokenPageTests(People, TestCase):
    def setUp(self):
        self.make_people()
        self.client.force_login(self.ada)

    def test_shown_once_and_stored_as_a_hash(self):
        page = self.client.post(reverse("tokens"), {"name": "backup script"})
        text = page.context["text"]
        self.assertContains(page, text)
        self.assertNotContains(self.client.get(reverse("tokens")), text)
        self.assertNotIn(text, str(Token.objects.values_list().get()))
        self.assertEqual(Token.objects.find(text).owner, self.ada)

    def test_only_the_owner_withdraws(self):
        token, text = Token.objects.issue(self.eve, "eve's")
        address = reverse("withdraw-token", args=[token.pk])
        self.assertEqual(self.client.post(address).status_code, 404)
        self.client.force_login(self.eve)
        self.client.post(address)
        self.assertIsNone(Token.objects.find(text))
```

`test_the_same_rules_as_on_the_pages` is the most important one. An API is a second door to the same house, and it's the door that people forget: the page hides the internal notes, and the API hands them out.

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 74 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
..........................................................................
----------------------------------------------------------------------
Ran 74 tests in 8.449s

OK
Destroying test database for alias 'default'...
```

## How it works

A request to `/api/v1/tickets/7/step/` goes through these stations:

1. The router finds the viewset and the method `step`.
2. `TokenAuthentication` turns the header into `request.user` and `request.auth`. If there's no valid token: 401.
3. `TokenMayDoThis` says yes or no: 403.
4. `TokenThrottle` counts: 429.
5. `step` reads the body with a serializer (400), finds the ticket among those that are visible (404), and takes the step (409).
6. A serializer turns the ticket into simple values, and a renderer turns those into JSON.

Any station can stop with an exception, and `errors.handle` makes the answer.

## Practice

**1.** The company's report needs to know which tickets have changed since last night. Which request is that? And why isn't there "deleted since"?

:::answer
`/api/v1/tickets/?updated_since=2026-12-23T22:00:00Z`. Tickets are never deleted, only closed, so a closed ticket shows up as changed. That's one more reason not to delete: whoever copies your data can't see what isn't there any more.
:::

**2.** You want to rename `title` to `subject`. How do you do it without breaking anyone?

:::answer
Add `subject` and keep `title`, with the same value in both. Write in the description that `title` will go, and when. Look in the logs who still uses it, as far as you can tell, and only take it out in `v2`. Adding is nearly always safe. Renaming and removing never are.
:::

**3.** A web page on `https://status.example.org` wants to call your API with JavaScript. The browser refuses. Why, and what would you have to do?

:::answer
A script may only read answers from its own site, unless the other site allows it with headers. That's CORS, and there's a package, `django-cors-headers`. Allow exactly this one address and never `*`. But think about the token first: in a page, every visitor can read it. A small program on the status page's own server, which keeps the token to itself, is the better way.
:::

> [!PROJECT]
> **Safe to send twice.** `disk_watch.py` sends a new ticket, the ticket is made, and then the connection breaks before the answer arrives. Was it made? The program can't know. If it sends again, there may be two. Accept a header, `Idempotency-Key`, with a text that the program makes up. The first request with a key does its work, and the answer is stored. Every further one with the same key gets the same answer, and nothing happens. Think about these: two at the same moment, the same key with other data, a request that was refused, and somebody else's key.

:::hint
A table with a unique rule for token and key. Put the whole thing in `transaction.atomic`: then a second request with the same key **waits** at the `INSERT`, until the first one is through. If the first one is refused, its row disappears with it, and the key is free again. Compare a hash of the body, to notice other data.
:::

:::solution Project solution
In `api/models.py`:

```python
class SentRequest(models.Model):
    token = models.ForeignKey(Token, on_delete=models.CASCADE)
    key = models.CharField(max_length=100)
    body = models.CharField(max_length=64)
    answer = models.JSONField(null=True)
    created = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["token", "key"], name="request_once_per_key")]

    def __str__(self):
        return self.key
```

`api/once.py`:

```python
"""The same request twice gives the same answer, and happens once."""

import json

from django.db import transaction
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response

from .models import SentRequest, hash_of


class OtherRequest(APIException):
    status_code = 422
    default_detail = "This Idempotency-Key was used for a different request."


class OnceMixin:
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        key = request.headers.get("Idempotency-Key")
        if key is None:
            return super().create(request, *args, **kwargs)
        if not 8 <= len(key) <= 100:
            raise ValidationError({"Idempotency-Key": ["Use 8 to 100 characters, for example a UUID."]})
        # A second request with the same key waits here until the first one is saved
        sent, new = SentRequest.objects.get_or_create(
            token=request.auth, key=key, defaults={"body": hash_of(json.dumps(request.data, sort_keys=True))}
        )
        if new:
            answer = super().create(request, *args, **kwargs)
            sent.answer = answer.data
            sent.save()
            return answer
        if sent.body != hash_of(json.dumps(request.data, sort_keys=True)):
            raise OtherRequest
        return Response(sent.answer, status=201, headers={"Idempotency-Replayed": "true"})
```

In `api/views.py`, `OnceMixin` becomes the **first** class of the viewset, so its `create` comes before the other one.

`api/tests/test_once.py`:

```python
import threading

from django.db import connection
from django.test import Client, TransactionTestCase

from api.models import SentRequest, Token
from desk.models import Ticket
from desk.tests.base import People


class OnceTests(People, TransactionTestCase):
    def setUp(self):
        self.make_people()
        _, self.token = Token.objects.issue(self.ada, "x", can_write=True)

    def send(self, key="11111111-aaaa", token=None, **data):
        headers = {"Authorization": f"Bearer {token or self.token}", "Idempotency-Key": key}
        data = {"title": "Disk full", "description": "db1", **data}
        return Client().post("/api/v1/tickets/", data, content_type="application/json", headers=headers)

    def test_twice_is_once(self):
        first, second = self.send(), self.send()
        self.assertEqual((first.status_code, second.status_code), (201, 201))
        self.assertEqual(first.json(), second.json())
        self.assertEqual(second["Idempotency-Replayed"], "true")
        self.assertEqual(Ticket.objects.count(), 1)

    def test_five_at_the_same_moment(self):
        answers = []

        def run():
            answers.append(self.send().json()["id"])
            connection.close()

        threads = [threading.Thread(target=run) for _ in range(5)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        self.assertEqual((len(answers), len(set(answers))), (5, 1))
        self.assertEqual(Ticket.objects.count(), 1)

    def test_another_body_is_a_mistake(self):
        self.send()
        self.assertEqual(self.send(title="Something else").status_code, 422)

    def test_a_refused_request_doesnt_use_up_the_key(self):
        self.assertEqual(self.send(title="").status_code, 400)
        self.assertEqual(SentRequest.objects.count(), 0)
        self.assertEqual(self.send().status_code, 201)

    def test_keys_belong_to_a_token(self):
        _, eve = Token.objects.issue(self.eve, "x", can_write=True)
        self.assertNotEqual(self.send().json()["id"], self.send(token=eve).json()["id"])
```

It's the double click from D9 again, this time for programs. Companies that take payments have worked this way for years, and you'll use it for one in D20. Clean the table up at night: a key only has to live for a day.
:::

## Quick reference

| Task | How |
|---|---|
| Answer with JSON, without DRF | `JsonResponse({...}, status=201)` |
| Read JSON, without DRF | `json.loads(request.body)` |
| What a thing looks like | `serializers.ModelSerializer`, with `fields` one by one |
| Check data without a model | `serializers.Serializer`, then `is_valid(raise_exception=True)` |
| List, one, new, change, delete | `ModelViewSet`, or only the mixins you need |
| An action of your own | `@action(detail=True, methods=["post"])` |
| Addresses | `SimpleRouter().register("tickets", TicketViewSet)` |
| Who's asking | `request.user`, `request.auth` |
| Steady pages | `CursorPagination` |
| The description | `manage.py spectacular --validate --fail-on-warn` |

## Self-check

**Q1.** Why is a fast hash fine for tokens, but not for passwords?

:::answer
A slow hash protects against guessing. People choose passwords that are on lists, so somebody with the hashes can try a few million. A token is 32 random bytes. There's no list, and trying all of them would take longer than the sun will last, even with the fastest hash.
:::

**Q2.** Your API answers 200 with `{"error": "not found"}`. What's wrong with that?

:::answer
The number says "all is well", and that's what every program, proxy and monitor in between looks at. The one who called has to read the text to find out that it failed, and most of them won't. Use the number, and put the details in the body.
:::

**Q3.** Grace leaves the company. What about her tokens?

:::answer
Her account is set to inactive, and `find` only accepts tokens whose owner is active. So they stop at the same moment. If a script of the company ran with her token, it stops too, and that's how you find out. Programs should have an account of their own, not the one of whoever set them up.
:::

> [!CHECK]
> You're done with D14 when `disk_watch.py` opens one ticket and not two, a reading token can't change anything, and all tests pass. Emberdesk is popular now, and it's getting slow: [D15, fast with a million rows](/tracks/django/d15-fast-under-load).

---
title: Safe queries and parameters
group: Doing it well
summary: KQL is read-only, but queries built from user input can still be abused - KQL injection, query parameters with declare query_parameters, passing them from code, who can run control commands, and keeping sensitive values out of query logs.
---
A KQL query can't change data, so it can't drop a table the way SQL injection can. But a query that pastes user input into its text can still be made to **return data it shouldn't** or to run for so long it hurts everyone else. The fix is the same as in SQL: pass values as **parameters**, never by joining strings.

## KQL injection

Imagine a small web page that lets a help-desk user see the sign-ins of the account they type in. The code builds the query by joining strings:

```python
# DON'T: user input pasted into the query text
query = 'SigninLogs | where UserPrincipalName == "' + user_input + '" | project TimeGenerated, IPAddress'
```

With an ordinary input it works. Now the input is `x" or 1 == 1 or "x" == "y`, and the query the page runs becomes:

```kql
SigninLogs | where UserPrincipalName == "x" or 1 == 1 or "x" == "y" | project TimeGenerated, IPAddress
| count
```

```text
Count
-----
 1469
(1 row)
```

Every row of the table, for every user, instead of one person's sign-ins. (The `| count` is added here so the result fits on the page.) Input with a `|` in it can go further and add whole operators, such as a `union` with another table.

## Query parameters

KQL has real parameters. The query declares them with `declare query_parameters`, and the values travel separately from the query text, so they can never change its shape:

```kql
declare query_parameters(user: string = "kai@example.org");
SigninLogs
| where UserPrincipalName == user
| summarize Signins = count(), IPs = dcount(IPAddress)
```

```text
Signins | IPs
--------+----
     72 |   3
(1 row)
```

The default value (`= "kai@example.org"`) is only used when the caller doesn't pass one. Sent with the attack string as the value, the same query simply finds no user with that strange name.

From Python with the `azure-kusto-data` package, set the values on the request properties:

```python
from azure.kusto.data import ClientRequestProperties

props = ClientRequestProperties()
props.set_parameter("user", user_input)
query = """
declare query_parameters(user: string);
SigninLogs
| where UserPrincipalName == user
| project TimeGenerated, IPAddress
"""
result = client.execute(database, query, props)
```

The [how to query KQL from Python](/kql-reference/how-to-query-kql-from-python) page runs this end to end, with the attack input.

## If you can't use parameters

Some tools only accept query text. Then:

- **Allow-list** the input: for an account name, accept only letters, digits, `.`, `-`, `_` and `@`, and reject everything else.
- **Escape quotes** by putting the value in a verbatim string and doubling any `"` inside it (`@"..."` treats `""` as one quote), after the allow-list, not instead of it.
- **Limit what the identity can read**: the account the page uses should only see the tables it needs.

## Who can do what

- **Queries** need read permission on the database or workspace. In Sentinel and Log Analytics that's a role such as Log Analytics Reader or Microsoft Sentinel Reader; table-level and resource-context permissions can narrow it further.
- **Control commands** (those that start with `.`) need database admin or ingestor roles in Azure Data Explorer, and aren't available at all in Sentinel or Defender hunting.

## Secrets in queries

Query text is logged (in `.show queries` in Azure Data Explorer, and in audit logs in Log Analytics). Never paste a secret, such as a SAS token for `externaldata`, as plain text. Use an obfuscated string literal, `h"..."` or `h@"..."`, which Kusto hides in its logs, or better, use a managed identity so there's no secret at all.

---
title: How to query KQL from Python
group: How to
summary: A complete Python program that runs a KQL query with the azure-kusto-data package - connecting to the emulator or a real cluster, passing parameters safely, reading the results, handling errors - tested against the attack input from the safety page.
---
**The job:** a small command-line tool that takes an account name and prints a one-line summary of its sign-ins. It works against the Kusto emulator with no sign-in, and against a real Azure Data Explorer cluster (including the free one) using your Azure CLI login.

## Install

```bash
python3 -m venv .venv
. .venv/bin/activate          # on Windows: .venv\Scripts\activate
pip install azure-kusto-data
```

`azure-kusto-data` is Microsoft's official client for Kusto. (Its sister package, `azure-kusto-ingest`, loads data; you don't need it to query.)

## The program

```python
"""Look up one account's sign-ins in the SparkQuill KQL sample data.

Usage: python signins.py ACCOUNT [CLUSTER_URL] [DATABASE]
Needs: pip install azure-kusto-data
"""
import sys
from datetime import timedelta

from azure.kusto.data import ClientRequestProperties, KustoClient, KustoConnectionStringBuilder
from azure.kusto.data.exceptions import KustoServiceError

QUERY = """
declare query_parameters(user: string);
SigninLogs
| where UserPrincipalName =~ user
| summarize Signins = countif(ResultType == "0"), Failures = countif(ResultType != "0"),
            IPs = dcount(IPAddress), Last = max(TimeGenerated) by UserPrincipalName
"""


def connect(url: str) -> KustoClient:
    if url.startswith("http://localhost") or url.startswith("http://127.0.0.1"):
        kcsb = KustoConnectionStringBuilder.with_no_authentication(url)  # the emulator has no sign-in
    else:
        kcsb = KustoConnectionStringBuilder.with_az_cli_authentication(url)  # run `az login` first
    return KustoClient(kcsb)


def lookup(client: KustoClient, database: str, user: str) -> list[dict]:
    props = ClientRequestProperties()
    props.set_parameter("user", user)
    props.set_option(ClientRequestProperties.request_timeout_option_name, timedelta(minutes=1))
    response = client.execute(database, QUERY, props)
    table = response.primary_results[0]
    return [row.to_dict() for row in table]


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    user = sys.argv[1]
    url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8080"
    database = sys.argv[3] if len(sys.argv) > 3 else "NetDefaultDB"
    with connect(url) as client:
        try:
            rows = lookup(client, database, user)
        except KustoServiceError as e:
            print(f"query failed: {e}", file=sys.stderr)
            return 1
    if not rows:
        print(f"no sign-ins for {user!r}")
        return 0
    for r in rows:
        print(f"{r['UserPrincipalName']}: {r['Signins']} sign-ins, {r['Failures']} failures, "
              f"{r['IPs']} IP addresses, last {r['Last']:%Y-%m-%d %H:%M} UTC")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

What each part does:

- **`connect()`** picks how to sign in. The emulator has no authentication, so it uses `with_no_authentication`. Anything else uses the Azure CLI: run `az login` once and the program borrows that sign-in. The package also supports managed identities, service principals and interactive browser sign-in.
- **`QUERY`** declares a parameter, `user`, instead of pasting the input into the text. See [safe queries and parameters](/kql-reference/safe-queries-and-parameters).
- **`ClientRequestProperties`** carries the parameter value and a one-minute timeout.
- **`primary_results[0]`** is the result table. Each row can be read by column name (`row["Signins"]`) or turned into a dictionary. Datetimes come back as Python `datetime` objects in UTC, and `dynamic` values as dictionaries and lists.
- **`KustoServiceError`** is raised when the engine rejects the query; its message is the same one you'd see in the web UI.
- **`with connect(url) as client`** closes the connection when you're done.

## Run it

```bash
python signins.py kai@example.org
```

```text
kai@example.org: 69 sign-ins, 3 failures, 3 IP addresses, last 2026-12-15 01:54 UTC
```

The comparison uses `=~`, so case doesn't matter:

```bash
python signins.py KAI@EXAMPLE.ORG
```

```text
kai@example.org: 69 sign-ins, 3 failures, 3 IP addresses, last 2026-12-15 01:54 UTC
```

And the injection string from the safety page is just an odd account name that doesn't exist:

```bash
python signins.py 'x" or 1 == 1 or "x" == "y'
```

```text
no sign-ins for 'x" or 1 == 1 or "x" == "y'
```

## Against a real cluster

Pass the cluster's URL (shown on its overview page, like `https://yourcluster.region.kusto.windows.net`) and your database:

```bash
az login
python signins.py kai@example.org https://yourcluster.region.kusto.windows.net MyDatabase
```

For Sentinel and Log Analytics, use the `azure-monitor-query` package instead, which takes a workspace ID rather than a cluster URL; the KQL is the same.

## Variations

- **Into pandas**: `from azure.kusto.data.helpers import dataframe_from_result_table`, then `dataframe_from_result_table(response.primary_results[0])`.
- **Many queries**: create one `KustoClient` and reuse it; it keeps its connection open.
- **Long results**: add `| take 10000` while you're developing, and set the `truncationmaxrecords` option only when you really need more.

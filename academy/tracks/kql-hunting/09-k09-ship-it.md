---
title: "K9: Ship it"
group: "Part 4: Detection engineering"
summary: Finish the job like a professional - an incident report where every claim cites a query, a detection repository with a backtest, rules deployed to Microsoft Sentinel as an ARM template, CI that runs everything against the Kusto emulator, and a review checklist for every new rule.
---
## What you'll build

Eight modules of hunting found four intrusions and a failed fifth attack. None of that helps anyone until it's written down, and the detections from K6 only protect anyone once they're running in a SIEM and stay correct as people change them.

The project, **k9-ship-it**, is a small repository that does both:

- **report/**: an incident report for the whole two weeks, where every claim cites an evidence query, and a check that the queries still return what the report says
- **detections/**: the six K6 rules with their backtest
- **tools/**: a script that turns the rules into one ARM template for Microsoft Sentinel, and the checkers
- **.github/workflows/detections.yml**: CI that starts the Kusto emulator, loads the sample data, and runs it all on every push

## What you'll learn

- how to write an incident report people can check: summary, timeline, affected accounts, response, lessons
- evidence queries: one claim, one query, saved next to the report
- why `expected.txt` matters for a report as much as for code
- the shape of a detection repository, and why rules belong in Git
- Sentinel scheduled rules as an ARM template, deployed with the Azure CLI
- running KQL in CI with the emulator as a service container
- a review checklist for every new or changed rule

## Step 1: the reader comes first

An incident report has several readers who want different things. Managers read the first paragraph and stop. The people fixing things read the response section. Auditors, lawyers and next year's team read the timeline and want to know how you know. So the report goes from short to detailed:

1. **Summary**: what happened, how bad, is it over. A few sentences, no jargon.
2. **Timeline**: one row per event, in UTC, oldest first.
3. **Affected accounts and machines**: the list someone will work through.
4. **Response**: what's done and what's still to do.
5. **Lessons**: what would have caught it sooner, and what changes now.
6. **Evidence**: the queries behind every claim.

Here's the start of the project's report:

```markdown
# Incident report: four intrusions, 1 to 14 December 2026

## Summary

Between 4 and 13 December, attackers got into the company four separate ways: a password
spray that took over one cloud account, a phishing document that installed an implant on one
laptop, a brute-forced remote desktop logon to a database server, and a brute-forced SSH login
to the web server. A fifth attack, a brute force against one more cloud account, failed. ...
**[E01] [E02]**
```

> [!TIP]
> Write the summary last. You only know which three facts matter once you've written all the others down.

## Step 2: one claim, one query

The **[E01]** in the summary is a citation. It points to `report/evidence/E01-attacks-at-a-glance.kql`, a saved query whose result backs the claim. A reader who doubts "four bursts of failed logins" can run it and see. So can you, in six months, when someone asks.

```kql
// E01: every hour with an unusual burst of failed logins, on every system
let failures = union
    (SigninLogs | where ResultType !in ("0", "50140") | project TimeGenerated, Source = "Entra ID"),
    (SecurityEvent | where EventID == 4625 | project TimeGenerated, Source = "Windows"),
    (Syslog | where ProcessName == "sshd" and SyslogMessage has_any ("Failed password", "Invalid user") | project TimeGenerated, Source = "sshd");
failures
| make-series Failures = count() default = 0 on TimeGenerated from datetime(2026-12-01) to datetime(2026-12-15) step 1h by Source
| extend (Flag, Score, Baseline) = series_decompose_anomalies(Failures, 3)
| mv-expand TimeGenerated to typeof(datetime), Failures to typeof(long), Flag to typeof(int)
| where Flag == 1 and Failures >= 10
| project Hour = TimeGenerated, Source, Failures
| sort by Hour asc
```

```text
Hour                 | Source   | Failures
---------------------+----------+---------
2026-12-09T03:00:00Z | Entra ID |       24
2026-12-11T22:00:00Z | Entra ID |       39
2026-12-12T01:00:00Z | Windows  |      220
2026-12-13T02:00:00Z | sshd     |       90
(4 rows)
```

Each evidence query answers one question, with no time window or name left for the reader to fill in. Some, like E01, find things without knowing what they're looking for. Others, like E04, tell one story in order and become rows of the timeline:

```kql
// E04: the break-in on SRV-DB01, step by step
let host = "SRV-DB01.corp.example.org";
let attacker = "203.0.113.9";
let Events = SecurityEvent | where Computer == host and TimeGenerated between (datetime(2026-12-12 01:00) .. datetime(2026-12-12 02:00));
union
    (Events | where EventID == 4625 and IpAddress == attacker
        | summarize Time = min(TimeGenerated), N = count(), Last = max(TimeGenerated)
        | project Time, Step = "brute force", Detail = strcat(N, " failed logons until ", format_datetime(Last, "HH:mm:ss"))),
    (Events | where EventID == 4624 and IpAddress == attacker | project Time = TimeGenerated, Step = "logon", Detail = strcat(Account, " by remote desktop")),
    (Events | where EventID == 4688 and SubjectUserName == "backupadmin" | project Time = TimeGenerated, Step = "command", Detail = CommandLine)
| sort by Time asc
```

```text
Time                 | Step        | Detail
---------------------+-------------+-----------------------------------------------------------------------------------------------------
2026-12-12T01:03:05Z | brute force | 220 failed logons until 01:17:27
2026-12-12T01:17:38Z | logon       | CORP\backupadmin by remote desktop
2026-12-12T01:18:18Z | command     | cmd.exe
2026-12-12T01:18:53Z | command     | whoami /all
2026-12-12T01:19:14Z | command     | net user svc-backup2 Winter2026! /add
2026-12-12T01:19:48Z | command     | net localgroup administrators svc-backup2 /add
2026-12-12T01:20:48Z | command     | schtasks /create /tn "Windows Update Helper" /tr "C:\ProgramData\updhelp.exe" /sc onlogon /ru SYSTEM
2026-12-12T01:21:58Z | command     | wevtutil cl Security
(8 rows)
```

The `Step` column is there for the report: each row of the result is a sentence of the timeline, and the query is short enough to read in the report's review.

> [!NOTE]
> Evidence queries quote the facts you found in earlier modules (the attacker's address, the server) because by now they **are** facts. That's the opposite of a detection, which must not know them in advance.

## Step 3: a report that can be checked

The report was written from the evidence results, so save those too: `report/expected.txt` is the output of every evidence query, produced by the same `kqlcheck.py` as every module since K1. If the data changes (a late log arrives, someone fixes the loader) and a result moves, the check fails and you know which part of the report to re-read.

The second check is on the report itself. Every `[Exx]` must have a query, and every query must be cited, or it's evidence for nothing:

```python
"""Check that a report and its evidence folder agree.

    python tools/check_report.py report/INCIDENT-REPORT.md report/evidence

Every citation such as [E04] must have a file evidence/E04-*.kql, and every
evidence file must be cited at least once. Exit code 1 if anything is missing.
"""
import re
import sys
from pathlib import Path


def main(report_path, evidence_dir):
    text = Path(report_path).read_text(encoding="utf-8")
    cited = set(re.findall(r"\[(E\d\d)\]", text))
    files = {p.name.split("-", 1)[0]: p.name for p in Path(evidence_dir).glob("E*.kql")}
    problems = []
    for ref in sorted(cited - files.keys()):
        problems.append(f"{ref} is cited but there is no {evidence_dir}/{ref}-*.kql")
    for ref in sorted(files.keys() - cited):
        problems.append(f"{files[ref]} is never cited in the report")
    for problem in problems:
        print("✗", problem)
    if problems:
        return 1
    print(f"✓ {len(cited)} evidence queries, every one cited and every citation backed")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
```

```text
✓ 8 evidence queries, every one cited and every citation backed
```

> [!PITFALL]
> Don't round in the report what the query gives exactly, and don't let the two drift. If E06 says 512 connections, the report says 512, not "about 500". The day a reviewer finds one number that doesn't match, they stop trusting the others.

## Step 4: rules in a repository

The six K6 rules are already files: YAML with the query and its schedule, entities and details. In a SIEM's web page, a rule is something someone clicked together, and nobody knows who changed the threshold last March or why. In Git, every change is a commit with a reason, a review, and a way back.

```text
k9-ship-it/
├── .github/workflows/detections.yml
├── REVIEW-CHECKLIST.md
├── check.sh
├── detections/
│   ├── backtest.py
│   ├── expected.txt
│   └── rules/
│       ├── beaconing.yaml
│       ├── office-spawns-shell.yaml
│       ├── password-spray.yaml
│       ├── rdp-success-after-failures.yaml
│       ├── signin-brute-force.yaml
│       └── ssh-brute-force.yaml
├── report/
│   ├── INCIDENT-REPORT.md
│   ├── expected.txt
│   └── evidence/  (E01 to E08)
└── tools/
    ├── build_arm.py
    ├── check_report.py
    └── kqlcheck.py
```

`detections/expected.txt` is the backtest's output from K6: exactly one alert per attack, and the beacon twice because it lasted longer than the suppression. A pull request that changes a rule and also changes that file is saying "the alerts change, on purpose". One that changes the file without a reason in the description gets questions.

## Step 5: rules as an ARM template

Microsoft Sentinel stores each scheduled rule as an Azure resource of type `Microsoft.SecurityInsights/alertRules`, attached to the Log Analytics workspace it runs on. An **ARM template** is a JSON file listing resources to create; deploying it again updates them in place. So the rules can be deployed the same way as any other Azure resource, from a file in Git.

`tools/build_arm.py` turns the YAML rules into one template. Most fields copy across; a few need converting:

- durations: `1h` becomes `PT1H` and `1d` becomes `P1D` (ISO 8601, as the API expects)
- `triggerOperator: gt` becomes `GreaterThan`
- MITRE techniques are split: `T1110` goes in `techniques`, `T1110.001` in `subTechniques`
- the rule's `id` becomes the resource name, so the same rule always updates the same resource

```python
"""Build one ARM template that deploys every rule in a folder as a Microsoft Sentinel
scheduled analytics rule.

    python tools/build_arm.py detections/rules build/sentinel-rules.json

Then, with the Azure CLI signed in to the subscription:

    az deployment group create --resource-group RG --template-file build/sentinel-rules.json \
        --parameters workspaceName=WORKSPACE

The rule's `id` becomes the resource name, so deploying again updates the same rules.
Needs: pip install pyyaml
"""
import json
import re
import sys
from pathlib import Path

import yaml

API_VERSION = "2025-09-01"
OPERATORS = {"gt": "GreaterThan", "lt": "LessThan", "eq": "Equal", "ne": "NotEqual"}


def iso_duration(text):
    """'10m' -> 'PT10M', '1h' -> 'PT1H', '1d' -> 'P1D' (ISO 8601, as the API wants)."""
    m = re.fullmatch(r"(\d+)([mhd])", str(text))
    if not m:
        raise ValueError(f"{text!r} is not a duration like 10m, 1h or 1d")
    number, unit = m.groups()
    return f"P{number}D" if unit == "d" else f"PT{number}{unit.upper()}"


def resource(rule):
    techniques = [t for t in rule.get("techniques", []) if "." not in t]
    sub_techniques = [t for t in rule.get("techniques", []) if "." in t]
    # A sub-technique's parent must be listed as a technique too.
    techniques += sorted({t.split(".")[0] for t in sub_techniques} - set(techniques))
    properties = {
        "displayName": rule["name"],
        "description": rule["description"].strip(),
        "severity": rule["severity"],
        "enabled": True,
        "query": rule["query"].strip(),
        "queryFrequency": iso_duration(rule["queryFrequency"]),
        "queryPeriod": iso_duration(rule["queryPeriod"]),
        "triggerOperator": OPERATORS[rule["triggerOperator"]],
        "triggerThreshold": rule["triggerThreshold"],
        "suppressionEnabled": bool(rule.get("suppressionEnabled", False)),
        "suppressionDuration": iso_duration(rule.get("suppressionDuration", "5h")),
        "tactics": rule.get("tactics", []),
        "techniques": techniques,
        "subTechniques": sub_techniques,
        "entityMappings": rule["entityMappings"],
        "incidentConfiguration": {
            "createIncident": True,
            "groupingConfiguration": {"enabled": True, "matchingMethod": "AllEntities",
                                      "lookbackDuration": "PT5H", "reopenClosedIncident": False},
        },
    }
    if rule.get("customDetails"):
        properties["customDetails"] = rule["customDetails"]
    if rule.get("alertDetailsOverride"):
        properties["alertDetailsOverride"] = rule["alertDetailsOverride"]
    return {
        "type": "Microsoft.SecurityInsights/alertRules",
        "apiVersion": API_VERSION,
        "scope": "[format('Microsoft.OperationalInsights/workspaces/{0}', parameters('workspaceName'))]",
        "name": rule["id"],
        "kind": "Scheduled",
        "properties": properties,
    }


def main():
    if len(sys.argv) != 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    rules = [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(Path(sys.argv[1]).glob("*.yaml"))]
    ids = [r["id"] for r in rules]
    if len(set(ids)) != len(ids):
        print("two rules share an id", file=sys.stderr)
        return 1
    template = {
        "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
        "contentVersion": "1.0.0.0",
        "parameters": {"workspaceName": {"type": "string",
                                         "metadata": {"description": "The Log Analytics workspace that Sentinel runs on"}}},
        "resources": [resource(r) for r in rules],
    }
    out = Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8")
    print(f"built {out} with {len(rules)} rules")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Here's the SSH rule from the template it builds (the query is cut short):

```text
{
  "type": "Microsoft.SecurityInsights/alertRules",
  "apiVersion": "2025-09-01",
  "scope": "[format('Microsoft.OperationalInsights/workspaces/{0}', parameters('workspaceName'))]",
  "name": "6b1f0b6e-3c51-4f4e-9d0a-5a1c2f0e7a06",
  "kind": "Scheduled",
  "properties": {
    "displayName": "SSH brute force against a Linux server",
    "description": "One address with 20 or more failed SSH logins (wrong password or unknown user) on one\nserver within ten minutes. Succeeded is true if the same address then logged in.",
    "severity": "Medium",
    "enabled": true,
    "query": "let minFailures = 20;\n...",
    "queryFrequency": "PT1H",
    "queryPeriod": "PT1H",
    "triggerOperator": "GreaterThan",
    "triggerThreshold": 0,
    "suppressionEnabled": false,
    "suppressionDuration": "PT5H",
    "tactics": [
      "CredentialAccess"
    ],
    "techniques": [
      "T1110"
    ],
    "subTechniques": [
      "T1110.001"
    ],
    "entityMappings": [
      {
        "entityType": "Host",
        "fieldMappings": [
          {
            "identifier": "HostName",
            "columnName": "Computer"
          }
        ]
      },
      {
        "entityType": "IP",
        "fieldMappings": [
          {
            "identifier": "Address",
            "columnName": "SourceIP"
          }
        ]
      }
    ],
    "incidentConfiguration": {
      "createIncident": true,
      "groupingConfiguration": {
        "enabled": true,
        "matchingMethod": "AllEntities",
        "lookbackDuration": "PT5H",
        "reopenClosedIncident": false
      }
    },
    "customDetails": {
      "Failures": "Failures",
      "Succeeded": "Succeeded"
    },
    "alertDetailsOverride": {
      "alertDisplayNameFormat": "SSH brute force on {{Computer}} from {{SourceIP}}"
    }
  }
}
```

The `scope` line attaches the rule to the workspace named by the `workspaceName` parameter. The `incidentConfiguration` groups alerts with the same entities from the last five hours into one incident, so the analyst sees one case per attack.

## Step 6: deploy

With a Sentinel workspace and the Azure CLI signed in (`az login`), check what would change, then deploy:

```bash
python tools/build_arm.py detections/rules build/sentinel-rules.json
az deployment group what-if --resource-group RG --template-file build/sentinel-rules.json \
    --parameters workspaceName=WORKSPACE
az deployment group create --resource-group RG --template-file build/sentinel-rules.json \
    --parameters workspaceName=WORKSPACE
```

Replace `RG` with the workspace's resource group and `WORKSPACE` with its name. `what-if` lists the rules it would create or change without touching anything, which is the step to read in a review.

> [!NOTE]
> Sentinel is moving from the Azure portal into the Microsoft Defender portal, and Microsoft has set 31 March 2027 as the end of managing it in the Azure portal. The rules are the same Azure resources either way, so this deployment works for both; only where you look at the alerts changes.

There are other ways to get the same rules in:

- **Bicep** is a shorter language that compiles to ARM. `az bicep decompile --file build/sentinel-rules.json` turns this template into a `.bicep` file to start from.
- Sentinel's **Repositories** feature connects a GitHub or Azure DevOps repository and deploys the ARM or Bicep files in it on every push to a branch.
- A free trial is the place to try it: deploy to a workspace you made for practice, never straight to a company's production SIEM.

> [!PITFALL]
> A rule that deploys isn't a rule that works. The emulator doesn't have your real tables, so a column name that differs in production (`IPAddress` vs `IpAddress`) only shows up there. After a deploy, run each rule's query once in the Logs page over the last day, and watch the first week of alerts.

## Step 7: CI against the emulator

The checks only help if they run every time, not when someone remembers. The workflow starts the Kusto emulator as a **service container**, loads the sample data, and runs `check.sh`:

```yaml
# Check the detection repo on every push and pull request: load the sample data into
# the Kusto emulator, re-run the report's evidence, backtest every rule, and build the
# ARM template that deploys the rules to Microsoft Sentinel.
name: detections

on:
  push:
  pull_request:

permissions:
  contents: read

env:
  # The sample data the report and the backtest were written against.
  DATA_URL: https://raw.githubusercontent.com/EthicSyber/sparkquill/v1.18.3/datasets/kql

jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    services:
      kusto:
        image: mcr.microsoft.com/azuredataexplorer/kustainer-linux:latest
        env:
          ACCEPT_EULA: "Y"
        ports:
          - 8080:8080
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: "3.12"
      - name: Install
        run: pip install azure-kusto-data pyyaml
      - name: Wait for the Kusto emulator
        run: |
          for i in $(seq 1 60); do
            if curl -sf -X POST http://localhost:8080/v1/rest/mgmt \
                 -H 'Content-Type: application/json' \
                 -d '{"db":"NetDefaultDB","csl":".show version"}' > /dev/null; then
              echo "ready after about $((i * 5)) seconds"; exit 0
            fi
            sleep 5
          done
          echo "the emulator did not start"; exit 1
      - name: Load the sample data
        run: |
          mkdir -p data
          for f in load_kql.py schema.kql SigninLogs.csv SecurityEvent.csv \
                   DeviceProcessEvents.csv DeviceNetworkEvents.csv \
                   DeviceRegistryEvents.csv Syslog.csv; do
            curl -sfL "$DATA_URL/$f" -o "data/$f"
          done
          python data/load_kql.py
      - name: Check evidence, report and rules
        run: sh check.sh
      - uses: actions/upload-artifact@v7
        with:
          name: sentinel-rules
          path: build/sentinel-rules.json
```

A few choices in it:

- The emulator takes a while to start, so the wait loop asks it for its version every five seconds, and gives up after five minutes with a clear message.
- The sample data comes from a **tagged** version of the SparkQuill repository (`v1.18.3`), not from `main`. If it came from `main`, a change there could break your CI without any change of yours.
- The ARM template is uploaded as an artifact, so a reviewer can download exactly what a deploy would send.

`check.sh` runs all four checks and fails if any does, but runs them all first, so one push shows every problem:

```bash
#!/bin/sh
# Check the whole detection repo: the report's evidence, the report's citations,
# the backtest of every rule, and the ARM template build.
# Usage: ./check.sh                        (the Kusto emulator on localhost:8080)
#        ./check.sh CLUSTER_URL DATABASE   (a real cluster; run `az login` first)
cd "$(dirname "$0")" || exit 1
PY="${PYTHON:-python3}"
mkdir -p build
status=0

"$PY" tools/kqlcheck.py report/evidence "$@" > build/evidence.txt
if diff -u report/expected.txt build/evidence.txt; then
    echo "✓ every evidence query returns what the report was written from"
else
    echo "✗ evidence results differ (see the diff above)"; status=1
fi

"$PY" tools/check_report.py report/INCIDENT-REPORT.md report/evidence || status=1

"$PY" detections/backtest.py detections/rules "$@" > build/alerts.txt
if diff -u detections/expected.txt build/alerts.txt; then
    echo "✓ every rule raises exactly the expected alerts"
else
    echo "✗ some alerts differ (see the diff above)"; status=1
fi

"$PY" tools/build_arm.py detections/rules build/sentinel-rules.json || status=1
exit $status
```

On a fresh runner the whole job takes a few minutes, most of it starting the emulator and running the backtest.

> [!WARNING]
> The emulator image is only built for x86-64 (amd64). GitHub's standard Linux runners are x86-64, so CI works, but it won't start on a Mac with Apple silicon. There, run `check.sh` against your free cluster: `./check.sh https://YOURCLUSTER.REGION.kusto.windows.net MyDatabase`, after `az login`.

## Step 8: a review checklist

Tests prove a rule finds the attacks you have data for. They can't tell you whether its description makes sense at 03:00, or whether anyone owns it. That's what review is for, and a checklist makes review the same every time:

```markdown
# Review checklist for a new or changed rule

Copy this into the pull request and tick every line before you merge.

## Does it work?

- [ ] The rule's query runs on its own in the Logs page, over the rule's `queryPeriod`.
- [ ] `check.sh` passes, and `detections/expected.txt` was updated on purpose, not to make the diff go away.
- [ ] The backtest shows the rule firing on the attack it's for. If the sample data has no such attack, the pull request says how it was tested.

## Is it quiet enough?

- [ ] The backtest shows no alerts that aren't attacks, or each one is explained in the pull request.
- [ ] The threshold is justified by numbers (a distribution query, a baseline), not a guess.
- [ ] Known good sources are excluded by a shared list (such as `TrustedAddresses()`), not by addresses typed into the rule.
- [ ] Suppression is set so one attack gives one alert, and it's no longer than the attack could last unnoticed.

## Is it cheap enough?

- [ ] The query filters on time and on a selective column first, before any `parse`, `extend` or `join`.
- [ ] `queryPeriod` is no longer than the query needs, and `queryFrequency` is no more often than someone will act on.
- [ ] Any `join` has the smaller table on the left, and a time limit on both sides.

## Can someone act on the alert?

- [ ] `alertDisplayNameFormat` names who or what, so the alert list is readable without opening each one.
- [ ] Every account, host and IP the rule returns is mapped in `entityMappings`.
- [ ] `customDetails` holds the numbers the analyst needs first (counts, first and last time).
- [ ] `description` says what the rule looks for, why it matters, and the first thing to check.
- [ ] `tactics` and `techniques` match MITRE ATT&CK.

## Who owns it?

- [ ] The rule has an owner who will answer for its false positives.
- [ ] A new rule has a new `id` (a fresh GUID). A changed rule keeps its `id`, so the deployment updates it instead of adding a copy.
```

> [!TIP]
> On GitHub, save the checklist as `.github/pull_request_template.md` and every pull request starts with it already filled in as boxes to tick.

## Where to go next

You can now hunt across sign-in, Windows, endpoint and Linux logs, turn hunts into tested rules, and ship them. Some places to keep going:

- **[K10: A security dashboard](/tracks/kql-hunting/k10-security-dashboard)** puts your alerts, incidents and hunts on one page, as a Sentinel workbook built from files.
- **The KQL reference** on this site, and Microsoft's Kusto Query Language documentation, for every operator and function.
- **Community content**: the `Azure/Azure-Sentinel` repository on GitHub holds hundreds of hunting queries and detection rules. Read them with a critical eye, the way you'd review a pull request: many are good, some are noisy, and all were written for someone else's data.
- **SC-200** (Microsoft Security Operations Analyst) covers KQL, Sentinel and Defender, if you want a certificate for what you can now do.
- **Your own data**: a home lab with a Linux server and the Azure Monitor agent, or the free cluster with logs you export yourself. Real data is messier than any sample, and that's where hunting gets interesting.

## Practice

**1.** Add an evidence query `E09-kai-after-takeover.kql` listing every successful sign-in by kai from the spraying address, and run `tools/check_report.py`. What does it say, and what do you have to do to make it pass?

:::solution
```kql
SigninLogs
| where UserPrincipalName == "kai@example.org" and IPAddress == "203.0.113.45" and ResultType == "0"
| project TimeGenerated, AppDisplayName, ClientAppUsed, Location
| sort by TimeGenerated asc
```

```text
TimeGenerated        | AppDisplayName             | ClientAppUsed       | Location
---------------------+----------------------------+---------------------+---------
2026-12-09T03:22:52Z | Office 365 Exchange Online | Exchange ActiveSync | NL
2026-12-09T04:14:51Z | Office 365 Exchange Online | Exchange ActiveSync | NL
2026-12-09T04:22:29Z | Office 365 Exchange Online | Exchange ActiveSync | NL
2026-12-09T04:31:28Z | Office 365 Exchange Online | Exchange ActiveSync | NL
2026-12-09T04:47:50Z | Office 365 Exchange Online | Exchange ActiveSync | NL
(5 rows)
```

`check_report.py` reports `E09-kai-after-takeover.kql is never cited in the report` and exits with 1. Cite it where it's needed, for example in kai's row of the affected accounts table, then run `check.sh`: it now fails on the evidence diff, because `report/expected.txt` has no E09. Re-generate it with `python tools/kqlcheck.py report/evidence > report/expected.txt`, read the new section, and commit all three files together.
:::

**2.** Someone raises the SSH rule's `minFailures` from 20 to 100 "to cut noise". What does CI say, and what should the reviewer ask?

:::answer
The backtest diff shows the SSH brute force alert disappearing, because the attack in the data had 90 failures. CI fails. The reviewer should ask which noise this is meant to cut (with a distribution query over real data, as in K6), and point out that the change would have missed the one real attack the rule exists for. If there really is noise, excluding known scanners or a per-server baseline from K8 is a better fix than a threshold that misses attacks.
:::

**3.** Turn K8's `05-new-ssh-method` hunt into a seventh rule. What do you need to change so that it suits a schedule, and which checklist items need the most thought?

:::answer
A first-seen hunt needs history but should alert only on what's new now. Give it a `queryPeriod` of 14d and a `queryFrequency` of 1h, and keep only rows whose first time is inside the last hour. Then give it a new GUID as `id`, entity mappings for the host and the account, and a display name like `{{User}} logged in to {{Computer}} with a password for the first time`. Re-run the backtest and update `detections/expected.txt` on purpose. The hardest checklist items are cost (14 days of Syslog every hour) and false positives (a new admin's first login also looks new), so it needs an owner who will tune it.
:::

## Project solution

> [!PROJECT]
> **k9-ship-it**: an incident report with eight evidence queries, the six K6 rules with their backtest, an ARM template builder, a CI workflow and a review checklist. `check.sh` checks it all.

The report, the tools and the workflow are in the steps above, and the rules and `backtest.py` are the ones from K6. `.gitignore` keeps `build/` out of Git. `report/expected.txt`:

```text
== E01-attacks-at-a-glance.kql ==
Hour                 | Source   | Failures
---------------------+----------+---------
2026-12-09T03:00:00Z | Entra ID |       24
2026-12-11T22:00:00Z | Entra ID |       39
2026-12-12T01:00:00Z | Windows  |      220
2026-12-13T02:00:00Z | sshd     |       90
(4 rows)

== E02-attacker-addresses-everywhere.kql ==
Address       | Where                                       | Events | Successes | First                | Last
--------------+---------------------------------------------+--------+-----------+----------------------+---------------------
203.0.113.200 | Entra ID sign-ins                           |      1 |         1 | 2026-12-04T09:55:18Z | 2026-12-04T09:55:18Z
203.0.113.45  | Entra ID sign-ins                           |     29 |         5 | 2026-12-09T03:11:14Z | 2026-12-09T04:47:50Z
198.51.100.77 | connections from ws-07.corp.example.org     |    514 |       514 | 2026-12-10T14:21:28Z | 2026-12-12T08:58:46Z
198.51.100.23 | Entra ID sign-ins                           |     38 |         0 | 2026-12-11T22:00:09Z | 2026-12-11T22:04:14Z
203.0.113.9   | Windows logons on SRV-DB01.corp.example.org |    221 |         1 | 2026-12-12T01:03:05Z | 2026-12-12T01:17:38Z
198.51.100.66 | SSH on web-01                               |     91 |         1 | 2026-12-13T02:14:02Z | 2026-12-13T02:17:59Z
(6 rows)

== E03-affected-accounts.kql ==
Account          | Where                     | How                                | First
-----------------+---------------------------+------------------------------------+---------------------
mira@example.org | Entra ID                  | signed in from 203.0.113.200       | 2026-12-04T09:55:18Z
kai@example.org  | Entra ID                  | signed in from 203.0.113.45        | 2026-12-09T03:22:52Z
hana             | ws-07.corp.example.org    | ran the implant                    | 2026-12-10T14:22:10Z
backupadmin      | SRV-DB01.corp.example.org | logged on by remote desktop        | 2026-12-12T01:17:38Z
svc-backup2      | SRV-DB01.corp.example.org | created by backupadmin             | 2026-12-12T01:19:15Z
deploy           | web-01                    | logged in over SSH with a password | 2026-12-13T02:17:59Z
(6 rows)

== E04-rdp-break-in.kql ==
Time                 | Step        | Detail
---------------------+-------------+-----------------------------------------------------------------------------------------------------
2026-12-12T01:03:05Z | brute force | 220 failed logons until 01:17:27
2026-12-12T01:17:38Z | logon       | CORP\backupadmin by remote desktop
2026-12-12T01:18:18Z | command     | cmd.exe
2026-12-12T01:18:53Z | command     | whoami /all
2026-12-12T01:19:14Z | command     | net user svc-backup2 Winter2026! /add
2026-12-12T01:19:48Z | command     | net localgroup administrators svc-backup2 /add
2026-12-12T01:20:48Z | command     | schtasks /create /tn "Windows Update Helper" /tr "C:\ProgramData\updhelp.exe" /sc onlogon /ru SYSTEM
2026-12-12T01:21:58Z | command     | wevtutil cl Security
(8 rows)

== E05-phishing-chain.kql ==
Time                 | Device                 | Parent         | Child
---------------------+------------------------+----------------+---------------
2026-12-10T14:21:07Z | ws-07.corp.example.org | outlook.exe    | winword.exe
2026-12-10T14:21:26Z | ws-07.corp.example.org | winword.exe    | powershell.exe
2026-12-10T14:21:47Z | ws-07.corp.example.org | powershell.exe | certutil.exe
2026-12-10T14:22:10Z | ws-07.corp.example.org | powershell.exe | rundll32.exe
2026-12-10T14:22:37Z | ws-07.corp.example.org | powershell.exe | reg.exe
2026-12-10T14:23:07Z | ws-07.corp.example.org | rundll32.exe   | whoami.exe
2026-12-10T14:23:21Z | ws-07.corp.example.org | rundll32.exe   | nltest.exe
(7 rows)

== E06-beacon.kql ==
DeviceName             | RemoteIP      | Connections | First                | Last                 | Urls                       | Hours
-----------------------+---------------+-------------+----------------------+----------------------+----------------------------+------
ws-07.corp.example.org | 198.51.100.77 |         512 | 2026-12-10T14:22:17Z | 2026-12-12T08:58:46Z | ["cdn-update.example.net"] |  42.6
(1 row)

== E07-ssh-break-in.kql ==
Time                 | Step        | Detail
---------------------+-------------+-------------------------------------------------------------------------------------
2026-12-13T02:14:02Z | brute force | 90 failures until 02:17:56
2026-12-13T02:17:59Z | login       | Accepted password for deploy from 198.51.100.66 port 51122 ssh2
2026-12-13T02:18:39Z | sudo        | deploy : TTY=pts/0 ; PWD=/home/deploy ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow
(3 rows)

== E08-persistence.kql ==
Time                 | Host                      | What                                                  | Detail
---------------------+---------------------------+-------------------------------------------------------+----------------------------------------------------------------------
2026-12-10T14:22:37Z | ws-07.corp.example.org    | Run key value set                                     | OneDriveSync = rundll32.exe C:\Users\hana\AppData\Roaming\a.dll,Start
2026-12-12T01:19:15Z | SRV-DB01.corp.example.org | A user account was created.                           | SRV-DB01\svc-backup2
2026-12-12T01:19:49Z | SRV-DB01.corp.example.org | A member was added to a security-enabled local group. | SRV-DB01\svc-backup2
2026-12-12T01:20:49Z | SRV-DB01.corp.example.org | A scheduled task was created.                         | \Windows Update Helper
(4 rows)
```

Running `check.sh` against the emulator:

```text
✓ every evidence query returns what the report was written from
✓ 8 evidence queries, every one cited and every citation backed
✓ every rule raises exactly the expected alerts
built build/sentinel-rules.json with 6 rules
```

> [!CHALLENGE]
> Fork the repository's layout for your own lab. Pick one attack you can safely run against your own machine (failed SSH logins against a test server is a good start), collect the logs, write the evidence queries and a one-page report, and turn your hunt into a rule with a backtest over your own data.

## Quick reference

| Task | How |
|---|---|
| cite evidence in a report | `**[E04]**` and a file `evidence/E04-name.kql` |
| save what the report was written from | `python tools/kqlcheck.py report/evidence > report/expected.txt` |
| check citations | `python tools/check_report.py report/INCIDENT-REPORT.md report/evidence` |
| rules to ARM | `python tools/build_arm.py detections/rules build/sentinel-rules.json` |
| preview a deploy | `az deployment group what-if --resource-group RG --template-file FILE --parameters workspaceName=WS` |
| deploy | `az deployment group create ...` (same arguments) |
| ARM to Bicep | `az bicep decompile --file build/sentinel-rules.json` |
| emulator in CI | `services:` with `kustainer-linux`, `ACCEPT_EULA: "Y"`, port 8080, then a wait loop |
| everything at once | `./check.sh` (emulator) or `./check.sh CLUSTER_URL DATABASE` |

## Self-check

1. Why does the summary come first but get written last?
2. What does a citation like **[E04]** give a reader that a sentence alone doesn't?
3. Why save `report/expected.txt`, when the report is already written?
4. Why does the rule's `id` become the ARM resource name?
5. Why does CI fetch the sample data from a tag rather than from `main`?
6. Name two things the checklist catches that the backtest can't.

:::answer
1. Most readers stop after the summary, so it goes first. You only know what matters most once the rest is written down, so you write it last.
2. A way to check the claim: the exact query that shows it, which anyone can re-run.
3. If the data changes later, the evidence check fails and shows which results moved, so you know which part of the report to re-read. Without it, the report and the data could drift apart silently.
4. Deploying again then updates the same rule instead of adding a copy. Change the id and you get a second rule alongside the first.
5. A tag never changes, so CI fails only because of your own changes, not because the data changed somewhere else.
6. Any two of: a description an analyst can't act on, missing entity mappings, an unclear display name, a query that's too expensive, a threshold without numbers behind it, and a rule with no owner.
:::

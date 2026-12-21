---
title: Dynamic values and JSON
group: Querying
summary: The dynamic type for JSON objects and arrays - reading fields with dot and bracket syntax, tostring before comparing, parse_json, mv-expand to turn arrays into rows, bag_unpack to turn objects into columns, and building JSON with bag_pack.
---
Many log columns hold JSON: device details, locations, alert entities, raw event payloads. KQL keeps them as the **`dynamic`** type, which can hold an object (`{...}`), an array (`[...]`) or a single value.

```kql
SigninLogs
| where UserPrincipalName == "mira@example.org"
| take 1
| project DeviceDetail, LocationDetails
```

```text
DeviceDetail                                        | LocationDetails
----------------------------------------------------+-----------------------------------------
{"operatingSystem":"macOS","browser":"Safari 26.1"} | {"city":"London","countryOrRegion":"GB"}
(1 row)
```

## Reading fields

Use a dot, or brackets with a quoted name (needed when the name has spaces or odd characters):

```kql
SigninLogs
| where UserPrincipalName == "mira@example.org"
| take 1
| project OS = DeviceDetail.operatingSystem, Browser = DeviceDetail["browser"], City = LocationDetails.city
```

```text
OS    | Browser     | City
------+-------------+-------
macOS | Safari 26.1 | London
(1 row)
```

The values you get out are still `dynamic`. **Convert them with `tostring()`, `toint()` and friends before you compare, group or join on them**, or you'll get errors and surprises:

```kql
SigninLogs
| summarize Signins = count() by DeviceDetail.operatingSystem
```

```text
Semantic error: SEM0001: Summarize group key 'DeviceDetail_operatingSystem' is of a 'dynamic' type. Please use an explicit cast (for example, 'summarize ... by tostring(DeviceDetail_operatingSystem)') as grouping by a 'dynamic' type is not supported.
```

```kql
SigninLogs
| summarize Signins = count() by OS = tostring(DeviceDetail.operatingSystem)
| sort by Signins desc
```

```text
OS      | Signins
--------+--------
Windows |    1061
macOS   |     341
Linux   |      67
(3 rows)
```

A field that doesn't exist gives an empty value, not an error, so a typo in a field name quietly returns nothing. Check with a `take 1` first.

## Arrays

Index an array from 0, or from the end with negative numbers. `array_length()` counts its elements:

```kql
print a = dynamic(["admin", "root", "deploy"])
| extend First = a[0], Last = a[-1], Count = array_length(a), HasRoot = set_has_element(a, "root")
```

```text
a                         | First | Last   | Count | HasRoot
--------------------------+-------+--------+-------+--------
["admin","root","deploy"] | admin | deploy |     3 | true
(1 row)
```

## parse_json: from text to dynamic

When JSON arrives as a `string` (in a CSV file, or a generic message column), `parse_json()` turns it into `dynamic` so you can read its fields:

```kql
print raw = '{"user":"kai","roles":["reader","mailbox"],"mfa":false}'
| extend j = parse_json(raw)
| project User = tostring(j.user), FirstRole = tostring(j.roles[0]), Mfa = tobool(j.mfa)
```

```text
User | FirstRole | Mfa
-----+-----------+------
kai  | reader    | false
(1 row)
```

`todynamic()` is another name for the same function.

## mv-expand: one row per array element

`mv-expand` copies the row once for each element of an array, which lets you group or join on the elements:

```kql
SecurityEvent
| where EventID == 4625 and IpAddress == "203.0.113.9"
| summarize Accounts = make_set(TargetUserName) by IpAddress
| mv-expand Account = Accounts to typeof(string)
| project IpAddress, Account
| sort by Account asc
```

```text
IpAddress   | Account
------------+--------------
203.0.113.9 | admin
203.0.113.9 | administrator
203.0.113.9 | backup
203.0.113.9 | backupadmin
203.0.113.9 | scanner
203.0.113.9 | sql
203.0.113.9 | test
203.0.113.9 | user
(8 rows)
```

`to typeof(string)` gives the new column a proper type instead of `dynamic`. `mv-expand` also expands objects, into one row per property.

`mv-apply` runs a small subquery on each row's array, for questions like "the largest element" or "elements that match":

```kql
print Ports = dynamic([22, 80, 443, 3389, 8080])
| mv-apply p = Ports to typeof(int) on (where p > 1024 | summarize HighPorts = make_list(p))
```

```text
Ports                 | HighPorts
----------------------+------------
[22,80,443,3389,8080] | [3389,8080]
(1 row)
```

## bag_unpack: object properties as columns

`evaluate bag_unpack()` turns each property of an object into its own column. It's handy for a quick look at what a JSON column holds:

```kql
SigninLogs
| where UserPrincipalName == "mira@example.org"
| take 1
| project UserPrincipalName, DeviceDetail
| evaluate bag_unpack(DeviceDetail)
```

```text
UserPrincipalName | browser     | operatingSystem
------------------+-------------+----------------
mira@example.org  | Safari 26.1 | macOS
(1 row)
```

## Building JSON

`bag_pack()` builds an object from name and value pairs, and `pack_array()` builds an array. They're how you return nested results, for example the "custom details" of a detection rule:

```kql
SigninLogs
| where IPAddress == "203.0.113.45" and ResultType != "50126"
| project TimeGenerated, Details = bag_pack("user", UserPrincipalName, "result", ResultType, "client", ClientAppUsed)
| sort by TimeGenerated asc
| take 3
```

```text
TimeGenerated        | Details
---------------------+----------------------------------------------------------------------------
2026-12-09T03:22:52Z | {"user":"kai@example.org","result":"0","client":"Exchange ActiveSync"}
2026-12-09T03:38:54Z | {"user":"zane@example.org","result":"50057","client":"Exchange ActiveSync"}
2026-12-09T04:14:51Z | {"user":"kai@example.org","result":"0","client":"Exchange ActiveSync"}
(3 rows)
```

`make_bag()` is the aggregation that merges many objects into one, and `bag_keys()` lists an object's property names.

## Things to know

- Grouping by a `dynamic` value isn't allowed, and comparing one to a string can surprise you. Get into the habit of `tostring()`.
- `dynamic(null)` is an empty dynamic value; test with `isempty()`.
- In Sentinel, some JSON columns are stored as strings (for example `AdditionalFields` in some tables). If `.field` gives nothing, try `parse_json(Column).field`.

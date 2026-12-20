# labs/

Every Terminal Lab the website publishes lives here, one file per lab, named `<id>.json`.

Only the SparkQuill lab format is accepted: see [Terminal labs in docs/SCHEMA.md](../docs/SCHEMA.md#terminal-labs). `sparkquill check` and CI refuse anything else, so a broken lab never reaches the site.

```bash
sparkquill validate labs        # check everything here
sparkquill lab bash-basics      # try one in your terminal
```

Outputs are canned text. Keep IP addresses in the documentation ranges (`198.51.100.0/24`, `203.0.113.0/24`) and never put real hostnames, accounts or secrets in a lab.

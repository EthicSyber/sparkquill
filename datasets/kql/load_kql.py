"""Load the SparkQuill KQL sample data into a Kusto emulator (or any cluster that
accepts unauthenticated requests, which in practice means the emulator).

    python load_kql.py                 # http://localhost:8080, database NetDefaultDB
    python load_kql.py URL DATABASE

Needs: pip install azure-kusto-data
Drops and recreates the six tables, so running it twice is safe.
"""
import sys
from pathlib import Path

from azure.kusto.data import KustoClient, KustoConnectionStringBuilder

HERE = Path(__file__).resolve().parent
TABLES = ["SigninLogs", "SecurityEvent", "DeviceProcessEvents", "DeviceNetworkEvents", "DeviceRegistryEvents", "Syslog"]
CHUNK = 500


def main() -> int:
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
    db = sys.argv[2] if len(sys.argv) > 2 else "NetDefaultDB"
    client = KustoClient(KustoConnectionStringBuilder.with_no_authentication(url))
    creates = [line for line in (HERE / "schema.kql").read_text(encoding="utf-8").splitlines() if line.startswith(".create")]
    for table, create in zip(TABLES, creates):
        client.execute_mgmt(db, f".drop table {table} ifexists")
        client.execute_mgmt(db, create)
        lines = (HERE / f"{table}.csv").read_text(encoding="utf-8").splitlines()[1:]
        for i in range(0, len(lines), CHUNK):
            body = "\n".join(lines[i:i + CHUNK])
            client.execute_mgmt(db, f".ingest inline into table {table} with (format='csv') <|\n{body}")
        count = client.execute(db, f"{table} | count").primary_results[0][0][0]
        print(f"{table:<22}{count:>6} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

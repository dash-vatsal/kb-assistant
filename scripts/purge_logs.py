"""Retention: delete query logs (and their feedback) older than N days.  python scripts/purge_logs.py 90"""
import sys
from kb.audit import purge_logs
from kb.db import connect

if __name__ == "__main__":
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 90
    n = purge_logs(connect(), days)
    print(f"deleted {n} query_log rows older than {days} days")

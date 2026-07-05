"""
dashboard.py — text-based status report and monthly summary.
"""

from offense_config import PENALTY_THRESHOLD_POINTS, FINE_AMOUNT
import database as db


def print_status():
    status = db.get_status()
    breakdown = db.violation_breakdown()
    points = status["current_points"]
    threshold = PENALTY_THRESHOLD_POINTS

    print("\n=========== ECO MONITOR STATUS ===========")
    print(f" Month: {status['month_key']}")
    print(f" Current points: {points}/{threshold}")
    print(f" Points until self-fine: {max(0, threshold - points)}")
    print(f" Violations logged this month: {status['total_violations']}")
    print(f" Self-fines this month: {status['total_fines']}")
    if breakdown:
        print(" Breakdown:")
        for k, v in sorted(breakdown.items(), key=lambda kv: -kv[1]):
            print(f"   - {k}: {v}")
    print("===========================================\n")


def print_recent(limit=10):
    rows = db.get_recent_violations(limit)
    print(f"\n--- Last {len(rows)} logged violations ---")
    for r in rows:
        fine_tag = " [FINE TRIGGERED]" if r["triggered_fine"] else ""
        print(f" {r['timestamp']}  {r['violation_type']} (+{r['demerit_points']}){fine_tag}")
    print("-----------------------------------\n")


def monthly_report(month_key=None):
    status = db.get_status(month_key)
    rows = db.get_month_violations(month_key)
    return {
        "month": status["month_key"],
        "total_violations": status["total_violations"],
        "current_points": status["current_points"],
        "total_fines": status["total_fines"],
        "log": rows,
    }

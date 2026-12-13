def report(rows):
    by_id = {r["request_id"]:r for r in rows
             if r["service"] == "shelf" and r["route"] == "/books"}
    if not by_id:
        return 0, None, None, []
    failed = [rid for rid, r in by_id.items() if 500 <= r["status"] < 600]
    worst = min(by_id, key=lambda rid: (-by_id[rid]["elapsed_ms"], rid))
    both = sorted(rid for rid in failed if by_id[rid]["elapsed_ms"] >= 300)
    return len(by_id), len(failed)/len(by_id), worst, both

def report(rows):
    if not rows:
        return 0, 0, None, []
    errors = [r for r in rows if r["status"] >= 400]
    slowest = max(rows, key=lambda r: r["elapsed_ms"])
    return len(rows), len(errors)/len(rows), slowest["request_id"], []

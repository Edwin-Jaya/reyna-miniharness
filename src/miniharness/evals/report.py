def summarize(records: list[dict]) -> dict:
    summary = {}
    for record in records:
        row = summary.setdefault(record["id"], {"passed": 0, "graded": 0, "errors": 0})
        if record["status"] == "error":
            row["errors"] += 1
        else:
            row["graded"] += 1
            if record["passed"]:
                row["passed"] += 1
    return summary

def print_summary(summary: dict) -> None:
    print()
    print("Task        Passed   Errors")
    for task_id, row in summary.items():
        score = f"{row['passed']}/{row['graded']}"
        print(f"{task_id:<12}{score:<9}{row['errors']}")
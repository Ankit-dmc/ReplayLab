from .schema import Doc

MESSAGES = {
    "capacity": "More units reserved than available",
    "balance": "Ledger disagrees with net amount",
    "unique_refund": "Refund applied twice for one operation",
    "increments": "A committed increment was lost",
    "exclusive": "Order reached conflicting terminal states",
    "monotone": "Record version regressed",
    "settled": "Charge and delivery disagree",
    "progress": "A workflow stopped without a terminal response",
}


def check(s: Doc, d: Doc, actors: list, final: bool) -> Doc:
    entries = d["ledger"]
    refunds = [r["id"] for r in entries if r["amount"] < 0]
    tests = dict(
        capacity=d["stock"] >= 0
        and len(d["reservations"]) + d["stock"] == s["initial"]["stock"],
        balance=sum(r["amount"] for r in entries) == d["net"],
        unique_refund=len(set(refunds)) == len(refunds),
        increments=d["count"] == s["initial"]["count"] + d["updates"],
        exclusive=len(set(d["terminal"])) <= 1,
        monotone=d["version"] >= d["high"],
    )
    if final:
        tests.update(
            settled=(d["net"] > 0) == d["delivered"],
            progress=all(a.phase == "done" for a in actors),
        )
    return {k: tests[k] for k in s["invariants"] if k in tests}

from .schema import Doc


def initial(s: Doc) -> Doc:
    return dict(
        s["initial"],
        reservations=[],
        ledger=[],
        net=0,
        terminal=[],
        delivered=False,
        applied=[],
        updates=0,
        high=s["initial"]["version"],
    )


def commit(d: Doc, op: Doc, snapshot: Doc, fixed: bool) -> str:
    """One atomic mutation. Unsafe semantics require explicit fixture mode."""
    k, t, v = op["id"], op["tool"], op["value"]
    if fixed and k in d["applied"]:
        return "cached"
    view = d if fixed else snapshot
    if t == "reserve":
        if view["stock"] < 1:
            return "rejected"
        d["stock"] = view["stock"] - 1
        d["reservations"].append(k)
    elif t in ("refund", "charge"):
        delta = -v if t == "refund" else v
        d["ledger"].append(dict(id=k, amount=delta))
        d["net"] += delta
    elif t == "increment":
        d["count"] = view["count"] + v
        d["updates"] += v
    elif t in ("ship", "cancel"):
        if view["terminal"]:
            return "rejected"
        d["terminal"].append(t)
    elif t == "publish":
        if fixed and v <= d["version"]:
            return "ignored"
        d["version"] = v
        d["high"] = max(v, d["high"])
    elif t == "deliver":
        d["delivered"] = True
    else:
        raise ValueError("unknown operation")
    d["applied"].append(k)
    return "committed"

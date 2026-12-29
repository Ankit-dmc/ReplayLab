from .schema import PHASES


def trigger(rules, hits, operation, attempt, phase):
    for i, r in enumerate(rules):
        if not hits[i] and (r["operation"], r["attempt"], PHASES[r["kind"]]) == (
            operation,
            attempt,
            phase,
        ):
            hits[i] += 1
            return r["kind"]
    return None

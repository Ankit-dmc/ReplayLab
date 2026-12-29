"""Produce a standalone read-only inspection page from engine results."""

from .api import api
from .schema import ROOT, canonical


def export():
    catalog = api("/api/catalog")
    runs = {
        s: {
            mode: api(f"/api/run?scenario={s}&mode={mode}&limit=20&seed=17")
            for mode in ("fixed", "random", "systematic")
        }
        for s in catalog["scenarios"]
    }
    page = (ROOT / "dashboard/index.html").read_text()
    payload = canonical(dict(catalog=catalog, runs=runs)).replace("<", "\\u003c")
    (ROOT / "dashboard/offline.html").write_text(
        page.replace("const snapshot=null;", f"const snapshot={payload};")
    )


if __name__ == "__main__":
    export()

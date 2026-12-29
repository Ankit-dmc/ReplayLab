# Contributing

Use Python 3.12. Runtime dependencies are entirely from the standard library. For development, use the pinned environment.

```sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r dev.lock
python -m pytest -q
ruff check .
ruff format --check .
mypy replaylab
```

The offline suite uses unittest and generated inputs over 40 seeds. It needs no installation. The uv lock describes the source-only runtime. The development pins include pytest (MIT), mypy (MIT) and Ruff (MIT) plus their dependencies. No tool binaries are bundled. Refer to installed package metadata for their individual licenses.

Keep fixtures synthetic. Describe a state property, show a failing schedule, implement a correction and test replay. Preserve old trace semantics or increment the engine version. Re-run benchmark and export when changing fixtures. Record changes to bounds and measurement conditions. Never include real service credentials or captured customer data.

# Boundaries

ReplayLab controls explicit phases of finite scripted workflows. It cannot observe arbitrary thread interleavings, simulate unmodeled network behavior, or reproduce model reasoning. A future adapter must capture tool decisions before replay. No live agent or external service is included.

The queue models one pending phase per actor. Duplication is serialized redelivery. Fault triggers are fixed inputs and DFS varies actor order only. Standard fixtures have no blocking waits, so deadlock classification is tested with a constructed world. The search copies state at every edge and grows combinatorially. A timeout can yield different coverage across machines.

A trace checks consistency against the supplied fixture and engine version. It is not a signed provenance record. Replay checks each recorded fault against the configured trigger before applying it. No automatic trace minimization is included. The CLI stores JSON files, with no database or background service. The inspector shows a representative path per variant. When decisions differ after recovery it falls back to the first corrected path.

Validation used Python 3.12 on macOS arm64. In-memory HTTP and CLI tests ran locally. Live socket serving, browser layout and the hosted CI workflow remain unverified.

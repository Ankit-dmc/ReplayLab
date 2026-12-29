# Prior art and scope

[Microsoft Coyote](https://github.com/microsoft/coyote) systematically schedules concurrent C# code and reproduces failures. [FoundationDB](https://apple.github.io/foundationdb/testing) exercises distributed behavior under controlled simulated time and failures. ReplayLab borrows the testing principles of scheduling choices and replay, with a much smaller unit of control, an explicit phase of a synthetic tool call.

[Rystic](https://www.ycombinator.com/companies/rystic) describes agent and code testing in simulated environments. [Hue](https://www.ycombinator.com/companies/hue) describes stateful replicas for agent evaluation. ReplayLab uses small business records to study ordering. Neither company is integrated or affiliated.

[Agent-Diff](https://github.com/agent-diff-bench/agent-diff) supplies interactive API sandboxes. [AgentProbe](https://github.com/chhayankjain/agentprobe-toolkit) injects deterministic tool faults and checks activation. [τ-bench](https://github.com/sierra-research/tau2-bench) evaluates agent interaction with users and tools. Here the workflows are fixed so a failed state check can be attributed to a specific operation ordering and fault history.

These are established techniques. The contribution is a compact executable experiment combining them for shared business state. No upstream fixtures, implementation code or benchmark scores were imported.

Runtime references include the [Python 3.12 HTTP server documentation](https://docs.python.org/3.12/library/http.server.html) and [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/).

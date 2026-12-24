# Design notes

## The problem to validate

When a connection fails after a configuration change, an ordinary user often has to repeat several checks and explain the results to someone else. The goal is to give the user a baseline and a clear comparison, not another list of network statistics. We still need feedback from real users to establish how much time this saves.

## Existing tools

| Tool | What it already does | What we want to explore |
| --- | --- | --- |
| [mtr](https://github.com/traviscross/mtr) | Route and latency diagnostics, with structured reports. | Import comparable reports later; add change context and explain what the results do and do not show. |
| [Uptime Kuma](https://github.com/louislam/uptime-kuma) | Ongoing monitoring of configured services. | A short, repeatable before/after workflow without running a monitoring service. |
| [Faultline](https://github.com/weegienamja/Faultline-Network-Diagnostics) | Local troubleshooting and evidence preservation. | Shared recipes that teach or guide users through changes; validate whether this actually differs from existing workflows. |
| [Netdryrun](https://github.com/netdryrun/Netdryrun) | Changes tested in container-based routing environments. | Consider integration for advanced lab users, not rewriting the engine. |

These tools overlap with the proposal. We should reuse established tools when they fit and contribute improvements upstream rather than claiming to fix problems we have not reproduced. The current prototype contains no code from these projects.

## Use cases to test

- Home: compare access to a NAS before and after switching from Wi-Fi to Ethernet.
- Small team: verify that an internal service remains reachable after an authorized network configuration change.
- Learner: reproduce an unavailable service in a safe lab and share the observations with a classmate.

A public repository should collect both successful and unsuccessful examples. Measure time to complete a diagnostic, how many tools the user had to open, and whether someone else can reproduce the result.

## Scope of the first release

The current CLI tests only name resolution and TCP connection. The next feature should be a repeatable scenario format and better evidence over repeated samples. A GUI, packet loss, jitter and advanced policy validation can come later if the core workflow proves useful.

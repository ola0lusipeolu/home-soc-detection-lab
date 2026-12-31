# Home SOC Detection Lab

A private, hands-on security monitoring lab built to collect Linux SSH authentication events, detect repeated login failures, and investigate them in Splunk. The project demonstrates the workflow from endpoint telemetry through log ingestion, detection engineering, alert validation and analyst triage.

**Status:** Core lab validated on December 30–31, 2026. This is a controlled lab, not a production SOC or a claim of a real compromise.

## Architecture

```mermaid
flowchart LR
  subgraph Pi["Raspberry Pi 4 · Debian Linux"]
    SSH["OpenSSH"] --> J["systemd journal"]
    J --> F["Python forwarder + systemd"]
    F --> C["Persistent journal cursor"]
  end
  F -->|HTTPS with public-key pinning| T["Private Tailscale network"]
  subgraph Mac["MacBook · Docker Desktop"]
    S["Tailscale Serve TCP 8088"] --> P["HAProxy · localhost:8088"]
    P -->|Docker network| H["Splunk HEC · TCP 8088"]
    H --> I["soc_linux index"]
    I --> D["SPL detection"]
    I --> V["Three-panel dashboard"]
    D --> A["Scheduled alert · Medium"]
  end
  T --> S
```

Splunk Web is bound to localhost on port 8000. HEC is reachable through the private tailnet rather than through a public router port. HAProxy forwards TCP without terminating TLS. The journal forwarder uses the collector's pinned public key and a dedicated HEC token stored outside source control.

## Environment

| Component | Role |
|---|---|
| Raspberry Pi 4 | SSH endpoint and Linux event source |
| Debian 13 / systemd | Authentication journal and persistent service |
| Python 3 / curl | Journal parsing, HEC delivery, retry and cursor checkpoint |
| Tailscale | Private connectivity |
| Docker Desktop / HAProxy | Splunk container and TCP proxy |
| Splunk Enterprise | Event ingestion, SPL search, alerts and dashboard |

## Detection and results

The detection groups failed SSH password events by host, source IP, username and fixed five-minute time bucket. If three or more failures occur in one bucket it returns a result. This is an intentionally low threshold for the controlled lab; it is not a universal production rule.

| Validation | Observed result |
|---|---|
| Manual HEC health and ingestion test | Healthy collector; authenticated event accepted and found in Splunk |
| Continuous SSH telemetry | New successful and failed logins indexed from Raspberry Pi without manual file upload |
| Repeated failures | Two controlled clusters, three failed logins each |
| Scheduled alert | Medium-severity alert fired automatically on the second cluster, 17:26:01 UTC on Dec 30 |
| Dashboard | Six failures and three successful logins in a shared seven-day range on Dec 31 |
| Scheduler troubleshooting | Three latest runs succeeded with zero dispatch lag after an earlier delayed/skipped execution |

See [incident case report](docs/incident-report.md), [operations guide](docs/operations.md) and [detection SPL](detections/ssh_repeated_failures.spl). Raw screenshots and authentication logs are not included because they contain private device/account information. The case report provides anonymized evidence, not fabricated screenshots.

## Dashboard

- **Repeated SSH Authentication Failures:** grouped detections with host, source, username and count.
- **SSH Authentication Activity Over Time:** 15-minute authentication timeline (failed/successful).
- **SSH Authentication by Source and User:** count by source IP, username and outcome.

All panels use a shared time picker. The [Classic dashboard XML](dashboards/ssh-security-monitoring.xml) reflects the validated dashboard configuration.

## Repository

```text
config/hec-haproxy.cfg
forwarder/soc-hec-forwarder.py
forwarder/soc-hec-forwarder.service
detections/ssh_repeated_failures.spl
detections/ssh_authentication_timeline.spl
detections/ssh_authentication_by_source_user.spl
dashboards/ssh-security-monitoring.xml
docs/incident-report.md
docs/operations.md
tests/test_forwarder.py
```

The forwarder is the lab implementation with the collector address replaced by a placeholder. Configure your own private endpoint and credentials before deploying. See the operations guide.

## Limitations and next steps

- The detection uses fixed, non-overlapping buckets. A sequence spanning a boundary may be missed. Legitimate authentication mistakes can trigger a result.
- HEC acceptance is not indexer acknowledgment. Retry and durable cursors reduce loss risk, but journal retention and replay behavior matter; duplicates are possible after an interruption.
- Splunk is running on a laptop. Sleep, downtime or scheduler contention can delay ingestion or alerts. A scheduled search can miss late events.
- The test covered SSH password authentication on a single owned endpoint. It did not demonstrate production-scale detection or malicious Internet activity.
- Future work: evaluate outage recovery, rolling-window logic, failure-followed-by-success correlation, Windows telemetry and more robust alert handling.

## Security

Never publish HEC tokens, TLS pins, real usernames, Tailscale addresses, private logs or raw screenshots. Keep the lab private and rotate previously exposed credentials before publication. Test only on systems you own or are authorized to monitor.

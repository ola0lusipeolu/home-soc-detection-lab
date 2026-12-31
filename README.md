# Home SOC Detection Lab | Linux SSH Monitoring

**Splunk Enterprise · Raspberry Pi · Python · Docker · Tailscale**

A hands-on detection engineering project that turns live Linux SSH authentication events into searchable telemetry, a scheduled alert and an analyst dashboard.

## Executive summary

**Security problem:** Repeated SSH login failures can indicate attempted password guessing, but an analyst needs context, reliable telemetry and a repeatable detection rule before escalating.

**What I built:** An endpoint-to-SIEM pipeline using a Raspberry Pi, secure private networking, a Python journal forwarder and Splunk. I implemented a scheduled SPL detection and verified both the search result and automated alert using controlled authentication tests on my own equipment.

**Outcome:** Two clusters of repeated authentication failures were identified. The scheduled alert fired automatically on the second cluster. The dashboard displayed six failed and three successful authentication events within the selected seven-day range.

**Scope:** Core functionality validated December 30–31, 2026. This is a controlled lab with one endpoint, not production monitoring or evidence of unauthorized compromise.

## Validation results

| Check | Observed result |
|---|---|
| HEC connection | Healthy collector; test event accepted and retrieved |
| Continuous forwarding | Successful and failed SSH events indexed automatically |
| Detection rule | Two clusters of three failures each |
| Scheduled alert | Medium alert fired on Dec 30 at 17:26:01 UTC |
| Dashboard | Six failures, three successes across shared time range |
| Scheduler troubleshooting | Three consecutive successful runs with zero dispatch lag after a delayed/skipped run |
| Offline tests | 3/3 passing (payload, cursor checkpoint, mocked HEC outcomes) |

[Incident case report](docs/incident-report.md) · [Detection query](detections/ssh_repeated_failures.spl) · [Operations guide](docs/operations.md) · [Offline tests](tests/test_forwarder.py)

## Runtime evidence (redacted)

Actual captures from controlled lab validation. Opaque masks hide account information, hostnames, private network addresses and session identifiers. The underlying test results and counts remain unchanged.

### Live monitoring dashboard

![Splunk dashboard showing two failure clusters and six failed and three successful SSH logins](screenshots/04-soc-dashboard.png)

### Scheduled alert

![Splunk Triggered Alerts showing the Medium repeated SSH authentication failure alert](screenshots/02-triggered-alert.png)

### Detection search result

![Splunk SPL detecting three failures in the same five-minute window](screenshots/03-alert-result.png)

### Live authentication event

![Automatically indexed SSH authentication event showing Accepted password](screenshots/01-live-ssh-event.png)

See [evidence notes](screenshots/README.md) for the context and redaction method.

## Detection specification

| Field | Configuration |
|---|---|
| Use case | Repeated SSH password authentication failures |
| Data source | OpenSSH systemd journal, forwarded to `soc_linux` |
| Event filter | `source=ssh-journal-live`, `sourcetype=linux:ssh:journal`, failed password events |
| Aggregation | Host + source IP + username in fixed five-minute buckets |
| Threshold | At least 3 failures in one bucket (lab threshold) |
| Schedule | Every 5 minutes, with a one-minute ingestion buffer |
| Action | Add to Triggered Alerts; Medium |
| ATT&CK mapping | [T1110.001 — Password Guessing](https://attack.mitre.org/techniques/T1110/001/), a possible signal, not proof of an attack |

The rule extracts the account and source, groups failed events and returns a result only when the threshold is met. An analyst reviews the source, account, authentication outcomes and context before deciding whether to escalate. Password spraying and successful account compromise are outside the validated rule's scope.

## Engineering findings and coverage gaps

| Observation | Decision / next step |
|---|---|
| Fixed buckets can split a burst into two below-threshold groups | Design a rolling-window rule and compare it against the original on synthetic and controlled test events |
| Three failures can be ordinary typing mistakes | Test benign below-threshold and repeated legitimate failure cases before setting a realistic threshold |
| HEC acceptance is not an indexer acknowledgment | Check retention/replay behavior; validate outage recovery separately |
| Laptop sleep or scheduling contention can delay detection | Monitor scheduler health; measure late arrival and missed execution cases |
| Only password failures on a single endpoint are validated | Expand to failure-followed-by-success and other authentication sources |

## Portfolio roadmap

The SSH lab is the first project in a planned series. Future projects are not represented as completed:

1. **SSH detection engineering:** improve rolling-window coverage and add reproducible benign and suspicious test cases.
2. **Authentication correlation:** validate a failure-followed-by-success signal and investigate possible account compromise.
3. **Identity security:** use a personal test tenant or synthetic Entra ID authentication data to examine risky sign-ins, account changes and MFA evidence.
4. **Endpoint security:** collect Windows security events and build independent, tested detection use cases.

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

## Reproduce the offline checks

From the repository root:

```bash
python3 -m unittest discover -s tests -v
```

These tests do not connect to the lab or run SPL. The live detection was validated in Splunk separately. A repeatable fixture-based SPL regression suite and CI are future work.

## Evidence and privacy

Raw screenshots and authentication logs are retained privately because they contain user and network identifiers. The case report summarizes observed counts and timings with identifiers removed. The reviewed screenshots above contain permanent opaque redactions. Original images and raw logs remain private.

The forwarder is the lab implementation with the collector address replaced by a placeholder. Configure your own private endpoint and credentials before deploying. Never publish HEC tokens, TLS pins, private addresses, real account names, raw logs or unsanitized screenshots. Test only systems you own or have authorization to monitor.

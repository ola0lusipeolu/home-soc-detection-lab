# Runtime evidence

These four original lab captures are from the controlled validation on December 30–31, 2026. They are not generated illustrations. The screenshots were cropped where useful and permanently flattened with opaque masks covering sensitive account display information, hostnames, usernames, private network addresses and individual SSH session identifiers. Image metadata was stripped; visible results and timestamps were preserved. The originals remain private.

| File | What it verifies |
|---|---|
| [01-live-ssh-event.png](01-live-ssh-event.png) | A new successful SSH login was automatically received by Splunk |
| [02-triggered-alert.png](02-triggered-alert.png) | The scheduled Medium alert fired at 17:26:01 UTC |
| [03-alert-result.png](03-alert-result.png) | The alert search grouped three failed logins in one five-minute bucket |
| [04-soc-dashboard.png](04-soc-dashboard.png) | Shared seven-day dashboard shows six failed and three successful logins; a transient scheduler warning visible in the header was investigated separately in the [case report](../docs/incident-report.md) |

No account credentials, network addresses, raw authentication logs, or TLS pins are included.

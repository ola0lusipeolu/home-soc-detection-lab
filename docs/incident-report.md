# Incident case report: repeated SSH authentication failures

**Case:** SOC-LAB-001 · **Date:** 2026-12-30 · **Severity:** Medium (configured lab alert)  
**Disposition:** Controlled test, known authorized source; no evidence of an actual compromise.

## Summary

The Raspberry Pi SSH service recorded repeated failed password logins during an intentionally generated validation exercise. The Python journal forwarder sent the events through a private Tailscale network to Splunk HEC. The SPL rule grouped the events by source, user and host in five-minute buckets. A scheduled alert triggered on the second test cluster.

## Anonymized evidence

The original events and screenshots are retained privately. Private identifiers below are replaced by descriptive labels; counts and UTC times are from the observed lab results.

| UTC time | Observed event |
|---|---|
| 16:51:26 | Successful authentication received by Splunk |
| 16:55:46–16:55:57 | Three failed password events from the same authorized test client/user |
| 17:20–17:25 | Second cluster of three failed logins |
| 17:26:01 | Automatic Medium alert, “SSH - Repeated Authentication Failures” |
| Dec 31, 20:14 | Seven-day dashboard shows two qualifying clusters, six failures and three successes |

The first rule search returned the 16:55 bucket with a count of 3. The scheduled alert's result returned the 17:20 bucket with a count of 3. The alert was enabled after the first test, so only the second cluster was used to verify the scheduled action.

**Affected endpoint:** Raspberry Pi lab host.  
**Source:** authorized Mac test client (address redacted).  
**Target account:** authorized lab account (name redacted).

## Analyst investigation

1. Open the triggered alert and inspect the associated result.
2. Pivot to raw SSH events in `index=soc_linux source=ssh-journal-live` for the matching host, source, user and time window. Compare failed and accepted authentication events.
3. Verify whether the source IP and account belong to an authorized management client. Review the context before interpreting repeated failures as a compromise.
4. Document the associated authentication outcome and check surrounding activity. In a real investigation, escalate unexplained failures or subsequent suspicious successes to the appropriate incident responder.
5. Close this case as an authorized simulation: the failures were deliberately generated, and no unauthorized activity was established.

## Detection details

- SPL rule: [ssh_repeated_failures.spl](../detections/ssh_repeated_failures.spl)
- Threshold: at least three failures within a fixed five-minute bucket, grouped by host, source and user.
- Scheduled cron: `1-59/5 * * * *`; earliest `-6m@m`, latest `-1m@m`.
- Trigger: results greater than zero; once per search; action: Add to Triggered Alerts; severity Medium.

The one-minute buffer allows time for normal ingestion but is not a guarantee against late arrival. The alert detects possible brute-force behavior, not a confirmed attacker.

## Follow-up

A subsequent dashboard verification revealed a temporary scheduler problem: an alert execution was delayed 546 seconds, and one run was skipped because the concurrent-running-job limit was reached. The three most recent executions then returned success with zero dispatch lag. This illustrates why SOC monitoring must include the health of the detection platform itself. No production incident or root cause beyond the observed scheduler condition is claimed.

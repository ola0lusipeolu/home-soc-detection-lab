# Lab operations and reproduction notes

This guide describes the validated architecture and the files needed to reproduce it. Replace all placeholders with your own settings. Do not expose the Pi, Splunk Web or HEC directly to the Internet.

## 1. On the Mac / Docker host

- Use a Splunk Enterprise Docker container named `soc-splunk` with persistent configuration and data volumes. The lab used a 10.9.0.3 image on Apple Silicon via AMD64 emulation and bound Splunk Web only to `127.0.0.1:8000`.
- Sign in locally at `http://localhost:8000`. Create index `soc_linux`. Enable HEC over TLS on port 8088 and create a dedicated token limited to the intended index. Store the token privately.
- Connect Splunk and HAProxy to a dedicated Docker network named `soc-hec-net`. Use [hec-haproxy.cfg](../config/hec-haproxy.cfg). Bind the proxy container's published port only to `127.0.0.1:8088`.
- Configure Tailscale Serve on the Mac to expose the TCP proxy only inside the private tailnet. Verify the serve status and tailnet access policy. Do not use Funnel or router port forwarding.
- Obtain the collector certificate's SPKI SHA-256 pin from the trusted local endpoint. Verify the pin out of band before deploying to the Pi; do not publish it.

## 2. On the Raspberry Pi (SSH terminal)

- Confirm OpenSSH service is collecting events in the systemd journal. Install Python 3 and curl if needed.
- Create root-owned `/etc/soc-hec-forwarder` with mode 0700. Store the HEC token only in `headers` (mode 0600), in this two-line format:

```text
Authorization: Splunk YOUR_PRIVATE_HEC_TOKEN
Content-Type: application/json
```

- Store the trusted `sha256//BASE64_PUBLIC_KEY_HASH` in `pin` (mode 0600). Placeholder values are not real credentials.
- Edit the forwarder template's `URL` to match your actual tailnet endpoint. Copy the Python file to `/usr/local/sbin/soc-hec-forwarder.py` and the service unit to `/etc/systemd/system/soc-hec-forwarder.service` with root ownership. Keep the original scripts separate from the deployed copy.
- Validate the HEC health endpoint with pinned TLS and verify a test event is searchable. Do not publish authentication tokens or live addresses.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now soc-hec-forwarder.service
sudo systemctl status soc-hec-forwarder.service --no-pager
sudo journalctl -u soc-hec-forwarder.service -n 15 --no-pager
```

The service starts on boot and retries failed HEC delivery. It begins after the most recent SSH journal entry on its first run and checkpoints the cursor after collector acceptance. It requires retained journal entries and a reachable collector.

## 3. Splunk detection and dashboard

Search index `soc_linux` for `source=ssh-journal-live sourcetype="linux:ssh:journal"`. Save the repeated-failures query as a scheduled alert, using the schedule and trigger configuration in the [case report](incident-report.md). Import the dashboard XML into a Classic dashboard via Edit → Source. Set the time picker to a range that includes your authorized test events.

## 4. Validation checklist

- [x] HEC healthy, authenticated test event accepted and searchable.
- [x] Live accepted SSH password event forwarded.
- [x] Controlled failed logins counted by matching source and username.
- [x] Scheduled alert fired and its result was inspected.
- [x] Dashboard displays correct counts and responds to shared time range.
- [ ] Outage and restart recovery tested end to end (future work).
- [ ] Credential rotation confirmed and only sanitized evidence approved before public publishing.

## 5. Daily shutdown / startup

On the Mac, stop containers without deleting volumes:

```bash
docker stop soc-hec-proxy soc-splunk
```

To resume, start Docker Desktop then:

```bash
docker start soc-splunk soc-hec-proxy
docker ps
tailscale serve status
```

Allow Splunk to initialize before testing HEC. The Pi forwarder can remain on and retry while the Mac is unavailable. If intentionally shutting down the Pi, use `sudo poweroff` before unplugging it. Avoid deleting journal or state files.

## 6. Scheduler health

In Splunk, review recent execution logs:

```spl
index=_internal sourcetype=scheduler savedsearch_name="SSH - Repeated Authentication Failures"
| eval lag_seconds=dispatch_time-scheduled_time
| table _time status lag_seconds run_time result_count reason
| sort - _time
```

Use the last hour. Check missed searches, lag and the reason field. Keep the Mac running during testing, and investigate recurrent skips before adjusting scheduler settings.

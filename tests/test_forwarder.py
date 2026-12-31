"""Offline tests for portable forwarder template, no external connections."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

spec = importlib.util.spec_from_file_location(
    "forwarder", Path(__file__).resolve().parents[1] / "forwarder" / "soc-hec-forwarder.py"
)
forwarder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(forwarder)

ENTRY = {
    "__REALTIME_TIMESTAMP": "1798649700000000",
    "__CURSOR": "synthetic-cursor",
    "_HOSTNAME": "lab-pi",
    "SYSLOG_IDENTIFIER": "sshd",
    "_PID": "123",
    "MESSAGE": "Failed password for lab-user from 192.0.2.10 port 60000 ssh2",
}

class ForwarderTests(unittest.TestCase):
    def test_payload_metadata(self):
        payload = json.loads(forwarder.payload(ENTRY))
        self.assertEqual(payload["host"], "lab-pi")
        self.assertEqual(payload["index"], "soc_linux")
        self.assertEqual(payload["source"], "ssh-journal-live")
        self.assertEqual(payload["sourcetype"], "linux:ssh:journal")
        self.assertEqual(payload["time"], 1798649700.0)
        self.assertIn("Failed password", payload["event"])

    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "cursor"
            with patch.object(forwarder, "STATE", state):
                forwarder.checkpoint("test-cursor")
                self.assertEqual(state.read_text(), "test-cursor\n")
                self.assertFalse(state.with_suffix(".tmp").exists())

    def test_hec_acceptance_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp)
            (cfg / "pin").write_text("sha256//synthetic-pin")
            with patch.object(forwarder, "CONFIG", cfg), patch.object(
                forwarder.subprocess, "run"
            ) as run:
                for status, response, expected in [
                    (0, '{"code":0}', True),
                    (0, '{"code":3}', False),
                    (7, "", False),
                    (0, "invalid json", False),
                ]:
                    run.return_value = Mock(returncode=status, stdout=response)
                    self.assertEqual(forwarder.send(ENTRY), expected)

if __name__ == "__main__":
    unittest.main()

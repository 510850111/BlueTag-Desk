# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""Offline tests for the subprocess framing used by runner.py."""
import sys
import unittest
from unittest.mock import patch

from bluetag import runner
from bluetag.device import BlueTagError


class RunnerProtocolTests(unittest.TestCase):
    def test_last_result_is_not_lost_with_noise_and_trailing_exit(self) -> None:
        script = (
            "import json\n"
            "print('@@BLUETAG@@' + json.dumps({'type':'progress','data':{'phase':'transfer','current':1,'total':2,'message':'进度'}}), flush=True)\n"
            "print('third-party noise on stdout', flush=True)\n"
            "print('@@BLUETAG@@' + json.dumps({'type':'result','data':{'ok':True}}, ensure_ascii=False), flush=True)\n"
        )
        events = []
        with patch.object(runner, "_worker_command", return_value=[sys.executable, "-c", script]):
            result = runner._run_worker("fake", {}, timeout=5.0, progress=events.append)
        self.assertEqual(result, {"ok": True})
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].phase, "transfer")
        self.assertEqual(events[0].message, "进度")

    def test_structured_error_message_is_raised(self) -> None:
        script = (
            "import json,sys\n"
            "print('@@BLUETAG@@' + json.dumps({'type':'error','message':'设备未响应'}), flush=True)\n"
            "sys.exit(2)\n"
        )
        with patch.object(runner, "_worker_command", return_value=[sys.executable, "-c", script]):
            with self.assertRaisesRegex(BlueTagError, "设备未响应"):
                runner._run_worker("fake", {}, timeout=5.0)


if __name__ == "__main__":
    unittest.main()

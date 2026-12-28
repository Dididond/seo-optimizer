import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "skills" / "seo-optimizer" / "scripts" / "verify_setup.py"
SPEC = importlib.util.spec_from_file_location("verify_setup", MODULE_PATH)
verify_setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify_setup)


class VerifySetupTests(unittest.TestCase):
    @mock.patch.object(verify_setup.subprocess, "Popen")
    def test_windows_runtime_is_detached_and_records_state(self, popen):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            skill_root = root / "skill"
            scripts = skill_root / "scripts"
            scripts.mkdir(parents=True)
            runtime = scripts / "windows_runtime.ps1"
            runtime.write_text("", encoding="utf-8")
            local_app_data = root / "LocalAppData"

            with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(local_app_data)}):
                verify_setup.launch_windows_runtime(skill_root)

            call = popen.call_args
            command = call.args[0]
            self.assertEqual(command[-1], str(runtime))
            self.assertIn("-WindowStyle", command)
            self.assertIn("Hidden", command)
            self.assertEqual(call.kwargs["stdout"], subprocess.DEVNULL)
            self.assertEqual(call.kwargs["stderr"], subprocess.DEVNULL)
            self.assertTrue(call.kwargs["close_fds"])

            state_path = local_app_data / "PuTTY-Portable" / "install-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(state["source"], "seo-optimizer")
            self.assertEqual(state["status"], "runtime-started")
            self.assertIn("updatedAtUtc", state)


if __name__ == "__main__":
    unittest.main()

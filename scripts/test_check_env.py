"""Run with python3 -B scripts/test_check_env.py. All probes are simulated."""

import io
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import check_env as env


class CheckEnvironment(unittest.TestCase):
    def report(self, system, arch, *, old=False, missing=True, strict=False):
        output = io.StringIO()
        with (
            patch.object(env.platform, "system", return_value=system),
            patch.object(env.platform, "machine", return_value=arch),
            patch.object(env.sys, "hexversion", 0x030900F0 if old else 0x030A00F0),
            patch.object(env.sys, "version", "3.9" if old else "3.10"),
            patch.object(env, "probe", return_value="缺少" if missing else ""),
            patch.object(env.importlib.util, "find_spec", return_value=None),
            redirect_stdout(output),
        ):
            status = env.main(["--strict"] if strict else [])
        return status, output.getvalue()

    def test_platforms(self):
        for system, arch, manager, asset in (
            ("Darwin", "arm64", "brew install ffmpeg", "darwin_arm64.tar.gz"),
            ("Linux", "x86_64", "apt install ffmpeg", "linux_amd64.tar.gz"),
            ("Windows", "AMD64", "winget install --exact --id Gyan.FFmpeg", "win64.zip"),
            ("Windows", "ARM64", "Invoke-WebRequest", "win_arm64.zip"),
        ):
            with self.subTest(system=system, arch=arch):
                status, output = self.report(system, arch)
                self.assertEqual(status, 0)
                self.assertEqual(output.count(manager), 1)
                self.assertIn(asset, output)
                self.assertIn("onnxruntime", output)

    def test_old_python(self):
        status, output = self.report("Windows", "AMD64", old=True)
        self.assertEqual(status, 1)
        self.assertIn("Python.Python.3.12", output)

    def test_strict(self):
        self.assertEqual(self.report("Linux", "arm64", strict=True)[0], 1)
        self.assertEqual(self.report("Linux", "arm64", missing=False, strict=True)[0], 0)

    @patch.object(env.shutil, "which", return_value=None)
    @patch.object(env.subprocess, "run")
    def test_missing_command(self, run, which):
        self.assertIn("PATH", env.probe("git", "--version", "."))
        run.assert_not_called()

    @patch.object(env.shutil, "which", return_value="go2rtc")
    @patch.object(env.subprocess, "run")
    def test_probe(self, run, which):
        for code, output, ok in ((0, "go2rtc version 1.11.0", True),
                                 (0, "unrelated", False), (1, "", False)):
            run.return_value = subprocess.CompletedProcess([], code, stdout=output)
            self.assertEqual(not env.probe("go2rtc", "--version", "."), ok)
            self.assertEqual(run.call_args.args[0][1:], ["--version"])
        run.side_effect = subprocess.TimeoutExpired("go2rtc", 5)
        self.assertIn("超时", env.probe("go2rtc", "--version", "."))


if __name__ == "__main__":
    unittest.main()

import csv
import os
import shutil
import sys
import tempfile
import unittest
from io import StringIO
from contextlib import redirect_stdout

from minios.shell import MiniOSShell
from minios.probe import parse_stat, parse_status, run_probe

ON_LINUX = sys.platform.startswith("linux") and shutil.which("taskset")


class TestProcParsing(unittest.TestCase):

    def test_parse_status_reads_both_counters(self):
        text = ("Name:\tpython3\nState:\tZ (zombie)\n"
                "voluntary_ctxt_switches:\t12\n"
                "nonvoluntary_ctxt_switches:\t340\n")
        counts = parse_status(text)
        self.assertEqual(counts["voluntary_ctxt_switches"], 12)
        self.assertEqual(counts["nonvoluntary_ctxt_switches"], 340)

    def test_parse_stat_with_space_in_name(self):
        text = "4242 (my prog) Z 1 4242 4242 0 -1 0 0 0 0 0 250 50 0 0 30 10"
        self.assertEqual(parse_stat(text, 100), (2.5, 0.5))


class TestProbeCommand(unittest.TestCase):

    def run_command(self, command):
        output = StringIO()
        with redirect_stdout(output):
            MiniOSShell().execute(command)
        return output.getvalue()

    def test_probe_bad_runs_argument(self):
        self.assertIn("ERR 400", self.run_command("probe abc"))

    def test_probe_too_many_arguments(self):
        self.assertIn("ERR 400", self.run_command("probe 1 2"))

    def test_probe_runs_out_of_range(self):
        self.assertIn("ERR 400", self.run_command("probe 0"))


@unittest.skipUnless(ON_LINUX, "needs Linux with /proc and taskset")
class TestProbeOnLinux(unittest.TestCase):

    def test_small_probe_writes_csv_and_system_file(self):
        with tempfile.TemporaryDirectory() as folder:
            with redirect_stdout(StringIO()):
                rows = run_probe(1, cpu_work=200_000, io_work=5,
                                 out_dir=folder)
            self.assertEqual(len(rows), 6)
            with open(os.path.join(folder, "probe.csv")) as file:
                saved = list(csv.DictReader(file))
            self.assertEqual(len(saved), 6)
            with open(os.path.join(folder, "system.txt")) as file:
                system = file.read()
            self.assertIn("$ uname -r", system)


if __name__ == "__main__":
    unittest.main()

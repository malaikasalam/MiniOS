
import unittest
import os
import tempfile
from io import StringIO
from contextlib import redirect_stdout

from minios.shell import MiniOSShell


class TestMiniOSShell(unittest.TestCase):

    def setUp(self):
        self.shell = MiniOSShell()

    def execute_command(self, command):
        output = StringIO()

        with redirect_stdout(output):
            self.shell.execute(command)

        return output.getvalue()

    # ---------------- BASIC COMMAND TESTS ----------------

    def test_help_command(self):
        output = self.execute_command("help")
        self.assertIn("spawn", output)

    def test_unknown_command(self):
        output = self.execute_command("unknown")
        self.assertIn("ERR 404", output)

    def test_empty_command(self):
        output = self.execute_command("")
        self.assertEqual(output, "")

    # ---------------- SPAWN TESTS ----------------

    def test_spawn_valid_process(self):
        output = self.execute_command("spawn P1 0 5 2")

        self.assertIn("created", output.lower())
        self.assertEqual(len(self.shell.processes), 1)

    def test_spawn_missing_arguments(self):
        output = self.execute_command("spawn P1 0")
        self.assertIn("ERR 400", output)

    def test_spawn_invalid_arrival(self):
        output = self.execute_command("spawn P1 -1 5 2")
        self.assertIn("ERR 400", output)

    def test_spawn_zero_burst(self):
        output = self.execute_command("spawn P1 0 0 2")
        self.assertIn("ERR 400", output)

    def test_spawn_invalid_number(self):
        output = self.execute_command("spawn P1 abc 5 2")
        self.assertIn("ERR 400", output)

    # ---------------- KILL TESTS ----------------

    def test_kill_nonexistent_process(self):
        output = self.execute_command("kill 999")
        self.assertIn("ERR 404", output)

    def test_kill_existing_process(self):
        self.execute_command("spawn P1 0 5 2")
        output = self.execute_command("kill 1")

        self.assertEqual(len(self.shell.processes), 0)

    # ---------------- SCHEDULER TESTS ----------------

    def test_scheduler_without_processes(self):
        output = self.execute_command("sched fcfs")
        self.assertIn("No processes", output)

    def test_invalid_round_robin_quantum(self):
        self.execute_command("spawn P1 0 5 2")
        output = self.execute_command("sched rr 0")

        self.assertIn("ERR 400", output)

    def test_scheduler_missing_algorithm(self):
        output = self.execute_command("sched")
        self.assertIn("ERR 400", output)

    # ---------------- CSV LOAD TESTS ----------------

    def test_missing_csv_file(self):
        output = self.execute_command("load missing_file.csv")
        self.assertIn("ERR 404", output)

    def test_load_valid_csv(self):
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".csv",
            delete=False
        ) as file:
            file.write(
                "pid,name,arrival,burst,priority\n"
                "1,P1,0,5,2\n"
            )
            filename = file.name

        try:
            output = self.execute_command("load " + filename)

            self.assertEqual(len(self.shell.processes), 1)
        finally:
            os.remove(filename)

    def test_duplicate_process_ids(self):
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".csv",
            delete=False
        ) as file:
            file.write(
                "pid,name,arrival,burst,priority\n"
                "1,P1,0,5,2\n"
                "1,P2,1,3,1\n"
            )
            filename = file.name

        try:
            output = self.execute_command("load " + filename)
            self.assertIn("ERR 400", output)
        finally:
            os.remove(filename)


if __name__ == "__main__":
    unittest.main()


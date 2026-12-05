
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


    # ---------------- ADDITIONAL C7 AND CSV TESTS ----------------

    def test_exact_c7_scheduler_output(self):
        self.execute_command("load workloads/sample.csv")
        output = self.execute_command("sched fcfs")

        self.assertIn(
            "GANTT: [0-P1-5] [5-P2-8] [8-P3-16] [16-P4-22]",
            output
        )
        self.assertIn("PID CT TAT WT RT", output)
        self.assertIn("P1 5 5 0 0", output)
        self.assertIn(
            "AVG_WT=5.75 AVG_TAT=11.25 AVG_RT=5.75 "
            "CPU_UTIL=100.00% THROUGHPUT=0.18 SWITCHES=3",
            output
        )

    def test_visual_scheduling_flag(self):
        from unittest.mock import patch
        from minios.scheduler import Scheduler

        self.execute_command("spawn P1 0 5 2")

        with patch.object(Scheduler, "print_report") as report:
            self.execute_command("sched fcfs --visual")

        report.assert_called_once_with("FCFS", True)

    def test_empty_scheduler_returns_error(self):
        output = self.execute_command("sched fcfs")
        self.assertIn("ERR 400", output)
        self.assertIn("No processes", output)

    def test_non_numeric_round_robin_quantum(self):
        self.execute_command("spawn P1 0 5 2")
        output = self.execute_command("sched rr abc")

        self.assertIn("ERR 400", output)
        self.assertIn("Quantum must be a whole number", output)

    def test_csv_headers_with_spaces_and_bom(self):
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8-sig",
            suffix=".csv",
            delete=False
        ) as file:
            file.write(
                " PID , NAME , ARRIVAL , BURST , PRIORITY \n"
                " 1 , P1 , 0 , 5 , 2 \n"
            )
            filename = file.name

        try:
            output = self.execute_command("load " + filename)

            self.assertIn("1 processes loaded successfully", output)
            self.assertEqual(len(self.shell.processes), 1)
            self.assertEqual(self.shell.processes[0].name, "P1")
        finally:
            os.remove(filename)

    def test_process_table_shows_execution_times(self):
        self.execute_command("spawn P1 0 5 2")
        self.execute_command("sched fcfs")

        output = self.execute_command("ps")

        self.assertIn("FIRST_RUN", output)
        self.assertIn("FINISH", output)
        self.assertIn("0", output)
        self.assertIn("5", output)


if __name__ == "__main__":
    unittest.main()


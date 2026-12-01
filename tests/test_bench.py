import csv
import os
import tempfile
import unittest
from io import StringIO
from contextlib import redirect_stdout

from minios.pcb import PCB
from minios.shell import MiniOSShell
from minios.bench import (
    make_workload, run_algorithm, run_bench, write_bench_csv, CSV_COLUMNS
)


def sample_processes():
    # The sample workload from the brief.
    return [
        PCB(1, "P1", 0, 5, 2),
        PCB(2, "P2", 1, 3, 1),
        PCB(3, "P3", 2, 8, 4),
        PCB(4, "P4", 3, 6, 3),
    ]


class TestWorkloads(unittest.TestCase):

    def test_workload_has_50_processes(self):
        self.assertEqual(len(make_workload("mixed", 1)), 50)

    def test_same_seed_gives_same_workload(self):
        first = [p.burst for p in make_workload("mixed", 7)]
        second = [p.burst for p in make_workload("mixed", 7)]
        self.assertEqual(first, second)

    def test_burst_ranges(self):
        for process in make_workload("cpu-heavy", 1):
            self.assertTrue(20 <= process.burst <= 50)
        for process in make_workload("interactive", 1):
            self.assertTrue(1 <= process.burst <= 5)

    def test_unknown_workload(self):
        with self.assertRaises(ValueError):
            make_workload("gaming", 1)


class TestRunAlgorithm(unittest.TestCase):

    def test_self_check_from_brief(self):
        # algo, quantum, AVG_WT, AVG_TAT, AVG_RT, switches
        expected = [
            ("fcfs", None, 5.75, 11.25, 5.75, 3),
            ("sjf", None, 5.25, 10.75, 5.25, 3),
            ("srtf", None, 5.00, 10.50, 4.25, 4),
            ("rr", 4, 9.25, 14.75, 4.00, 6),
        ]
        for algo, quantum, wt, tat, rt, switches in expected:
            row = run_algorithm(algo, sample_processes(), quantum)
            self.assertEqual(
                (row["avg_wt"], row["avg_tat"], row["avg_rt"],
                 row["switches"]),
                (wt, tat, rt, switches),
            )

    def test_unknown_algorithm(self):
        with self.assertRaises(ValueError):
            run_algorithm("lottery", sample_processes())



class TestBench(unittest.TestCase):

    def test_one_seed_gives_27_rows(self):
        # 3 workloads x (4 algorithms + RR with 5 quanta) = 27
        rows = run_bench(1)
        self.assertEqual(len(rows), 27)
        quanta = sorted(r["quantum"] for r in rows if r["algo"] == "rr")
        self.assertEqual(quanta, [1, 1, 1, 2, 2, 2, 4, 4, 4,
                                  8, 8, 8, 16, 16, 16])

    def test_csv_has_brief_columns(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "bench.csv")
            write_bench_csv(run_bench(1), path)

            with open(path) as file:
                reader = csv.DictReader(file)
                rows = list(reader)

            self.assertEqual(reader.fieldnames, CSV_COLUMNS)
            self.assertEqual(len(rows), 27)

    def test_bench_command_bad_arguments(self):
        for command in ("bench abc", "bench 0", "bench 1 2"):
            output = StringIO()
            with redirect_stdout(output):
                MiniOSShell().execute(command)
            self.assertIn("ERR 400", output.getvalue())

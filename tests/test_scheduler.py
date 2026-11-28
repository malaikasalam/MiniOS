
import unittest

from minios.pcb import PCB
from minios.scheduler import Scheduler


class TestScheduler(unittest.TestCase):

    def create_processes(self):
        # Create the official sample processes.
        return [
            PCB(1, "P1", 0, 5, 2),
            PCB(2, "P2", 1, 3, 1),
            PCB(3, "P3", 2, 8, 4),
            PCB(4, "P4", 3, 6, 3)
        ]

    # ---------------- FCFS TESTS ----------------

    def test_fcfs_gantt(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.fcfs()

        expected = [
            (1, 0, 5),
            (2, 5, 8),
            (3, 8, 16),
            (4, 16, 22)
        ]

        self.assertEqual(scheduler.gantt, expected)

    def test_fcfs_average_waiting_time(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.fcfs()

        avg_wt, avg_tat, avg_rt = scheduler.calculate_averages()

        self.assertEqual(avg_wt, 5.75)

    # ---------------- SJF TESTS ----------------

    def test_sjf_gantt(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.sjf()

        expected = [
            (1, 0, 5),
            (2, 5, 8),
            (4, 8, 14),
            (3, 14, 22)
        ]

        self.assertEqual(scheduler.gantt, expected)

    # ---------------- PRIORITY TESTS ----------------

    def test_priority_gantt(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.priority_scheduling()

        expected = [
            (1, 0, 5),
            (2, 5, 8),
            (4, 8, 14),
            (3, 14, 22)
        ]

        self.assertEqual(scheduler.gantt, expected)

    # ---------------- SRTF TESTS ----------------

    def test_srtf_gantt(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.srtf()

        expected = [
            (1, 0, 1),
            (2, 1, 4),
            (1, 4, 8),
            (4, 8, 14),
            (3, 14, 22)
        ]

        self.assertEqual(scheduler.gantt, expected)

    # ---------------- ROUND ROBIN TESTS ----------------

    def test_round_robin_gantt(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.round_robin(4)

        expected = [
            (1, 0, 4),
            (2, 4, 7),
            (3, 7, 11),
            (4, 11, 15),
            (1, 15, 16),
            (3, 16, 20),
            (4, 20, 22)
        ]

        self.assertEqual(scheduler.gantt, expected)

    def test_invalid_round_robin_quantum(self):
        scheduler = Scheduler(self.create_processes())

        with self.assertRaises(ValueError):
            scheduler.round_robin(0)

    # ---------------- METRICS TESTS ----------------

    def test_completion_times(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.fcfs()

        expected = [5, 8, 16, 22]

        actual = [
            scheduler.metrics[p.pid]["CT"]
            for p in scheduler.processes
        ]

        self.assertEqual(actual, expected)

    def test_turnaround_times(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.fcfs()

        expected = [5, 7, 14, 19]

        actual = [
            scheduler.metrics[p.pid]["TAT"]
            for p in scheduler.processes
        ]

        self.assertEqual(actual, expected)

    def test_waiting_times(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.fcfs()

        expected = [0, 4, 6, 13]

        actual = [
            scheduler.metrics[p.pid]["WT"]
            for p in scheduler.processes
        ]

        self.assertEqual(actual, expected)

    def test_response_times(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.fcfs()

        expected = [0, 4, 6, 13]

        actual = [
            scheduler.metrics[p.pid]["RT"]
            for p in scheduler.processes
        ]

        self.assertEqual(actual, expected)

    def test_cpu_utilization(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.fcfs()

        self.assertEqual(
            scheduler.calculate_cpu_utilization(), 100
        )

    def test_throughput(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.fcfs()

        expected = 4 / 22

        self.assertAlmostEqual(
            scheduler.calculate_throughput(), expected
        )

    def test_context_switches(self):
        scheduler = Scheduler(self.create_processes())
        scheduler.fcfs()

        self.assertEqual(scheduler.context_switches, 3)

    # ---------------- IDLE CPU TESTS ----------------

    def test_idle_time(self):
        processes = [
            PCB(1, "P1", 2, 2, 1),
            PCB(2, "P2", 5, 1, 2)
        ]

        scheduler = Scheduler(processes)
        scheduler.fcfs()

        expected = [
            (None, 0, 2),
            (1, 2, 4),
            (None, 4, 5),
            (2, 5, 6)
        ]

        self.assertEqual(scheduler.gantt, expected)

    def test_cpu_utilization_with_idle_time(self):
        processes = [
            PCB(1, "P1", 2, 2, 1),
            PCB(2, "P2", 5, 1, 2)
        ]

        scheduler = Scheduler(processes)
        scheduler.fcfs()

        self.assertEqual(
            scheduler.calculate_cpu_utilization(), 50
        )

    # ---------------- RESET TEST ----------------

    def test_scheduler_resets_processes(self):
        scheduler = Scheduler(self.create_processes())

        scheduler.fcfs()
        scheduler.sjf()

        self.assertEqual(scheduler.current_time, 22)
        self.assertEqual(scheduler.cpu_busy_time, 22)

        for process in scheduler.processes:
            self.assertEqual(process.state, "TERMINATED")
            self.assertEqual(process.remaining, 0)

    # ---------------- C5 TIE-BREAKING TESTS ----------------

    def test_fcfs_lower_pid_wins_arrival_tie(self):
        processes = [
            PCB(2, "P2", 0, 2, 1),
            PCB(1, "P1", 0, 2, 1)
        ]

        scheduler = Scheduler(processes)
        scheduler.fcfs()

        self.assertEqual(
            scheduler.gantt,
            [(1, 0, 2), (2, 2, 4)]
        )

    def test_sjf_lower_pid_wins_burst_tie(self):
        processes = [
            PCB(2, "P2", 0, 3, 1),
            PCB(1, "P1", 0, 3, 1)
        ]

        scheduler = Scheduler(processes)
        scheduler.sjf()

        self.assertEqual(
            scheduler.gantt,
            [(1, 0, 3), (2, 3, 6)]
        )

    def test_priority_lower_pid_wins_priority_tie(self):
        processes = [
            PCB(2, "P2", 0, 3, 1),
            PCB(1, "P1", 0, 3, 1)
        ]

        scheduler = Scheduler(processes)
        scheduler.priority_scheduling()

        self.assertEqual(
            scheduler.gantt,
            [(1, 0, 3), (2, 3, 6)]
        )

    def test_srtf_lower_pid_wins_remaining_time_tie(self):
        processes = [
            PCB(2, "P2", 0, 3, 1),
            PCB(1, "P1", 0, 3, 1)
        ]

        scheduler = Scheduler(processes)
        scheduler.srtf()

        self.assertEqual(
            scheduler.gantt,
            [(1, 0, 3), (2, 3, 6)]
        )

    def test_round_robin_lower_pid_wins_arrival_tie(self):
        processes = [
            PCB(2, "P2", 0, 2, 1),
            PCB(1, "P1", 0, 2, 1)
        ]

        scheduler = Scheduler(processes)
        scheduler.round_robin(1)

        expected = [
            (1, 0, 1),
            (2, 1, 2),
            (1, 2, 3),
            (2, 3, 4)
        ]

        self.assertEqual(scheduler.gantt, expected)

    def test_round_robin_new_arrivals_before_requeued_process(self):
        processes = [
            PCB(1, "P1", 0, 3, 1),
            PCB(2, "P2", 1, 1, 2)
        ]

        scheduler = Scheduler(processes)
        scheduler.round_robin(1)

        expected = [
            (1, 0, 1),
            (2, 1, 2),
            (1, 2, 4)
        ]

        self.assertEqual(scheduler.gantt, expected)


if __name__ == "__main__":
    unittest.main()


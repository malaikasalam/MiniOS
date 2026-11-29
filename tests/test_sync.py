import unittest
from io import StringIO
from contextlib import redirect_stdout

from minios.shell import MiniOSShell
from minios.sync_lab import (
    run_race,
    run_bounded_buffer,
    run_philosophers,
    run_sync,
)


def quiet(*args, **kwargs):
    # Swallow output so the test log stays readable.
    pass


class TestRaceCondition(unittest.TestCase):

    def test_lock_gives_exact_total(self):
        result = run_race(threads=2, iterations=50_000, out=quiet)
        self.assertEqual(result["safe_total"], 100_000)

    def test_unlocked_total_never_exceeds_expected(self):
        result = run_race(threads=2, iterations=50_000, out=quiet)
        self.assertLessEqual(result["unsafe_total"], result["expected"])

    def test_lost_updates_match_difference(self):
        result = run_race(threads=2, iterations=50_000, out=quiet)
        self.assertEqual(
            result["lost_updates"],
            result["expected"] - result["unsafe_total"],
        )

    def test_race_with_four_threads(self):
        result = run_race(threads=4, iterations=20_000, out=quiet)
        self.assertEqual(result["safe_total"], 80_000)

    def test_race_rejects_one_thread(self):
        with self.assertRaises(ValueError):
            run_race(threads=1, iterations=10, out=quiet)


class TestBoundedBuffer(unittest.TestCase):

    def test_buffer_counts_are_consistent(self):
        result = run_bounded_buffer(
            threads=2, seconds=0.5, verbose=False, out=quiet
        )
        self.assertTrue(result["consistent"])
        self.assertEqual(
            result["produced"],
            result["consumed"] + result["in_buffer"],
        )

    def test_buffer_never_exceeds_five(self):
        result = run_bounded_buffer(
            threads=3, seconds=0.5, verbose=False, out=quiet
        )
        self.assertLessEqual(result["max_occupancy"], 5)
        self.assertLessEqual(result["in_buffer"], 5)

    def test_items_are_produced_and_consumed(self):
        result = run_bounded_buffer(
            threads=1, seconds=0.5, verbose=False, out=quiet
        )
        self.assertGreater(result["produced"], 0)
        self.assertGreater(result["consumed"], 0)

    def test_buffer_rejects_bad_seconds(self):
        with self.assertRaises(ValueError):
            run_bounded_buffer(threads=2, seconds=0, out=quiet)


class TestDiningPhilosophers(unittest.TestCase):

    def test_every_philosopher_eats(self):
        result = run_philosophers(
            count=5, seconds=0.3, verbose=False, out=quiet
        )
        self.assertTrue(result["everyone_ate"])
        self.assertTrue(all(meals >= 1 for meals in result["meals"]))

    def test_no_deadlock(self):
        result = run_philosophers(
            count=5, seconds=0.3, verbose=False, out=quiet
        )
        self.assertFalse(result["deadlocked"])

    def test_two_philosophers(self):
        result = run_philosophers(
            count=2, seconds=0.2, verbose=False, out=quiet
        )
        self.assertTrue(result["everyone_ate"])

    def test_rejects_one_philosopher(self):
        with self.assertRaises(ValueError):
            run_philosophers(count=1, seconds=0.2, out=quiet)

    def test_unknown_problem(self):
        with self.assertRaises(ValueError):
            run_sync("sleeping-barber", out=quiet)


class TestSyncShellCommand(unittest.TestCase):

    def setUp(self):
        self.shell = MiniOSShell()

    def execute_command(self, command):
        output = StringIO()

        with redirect_stdout(output):
            self.shell.execute(command)

        return output.getvalue()

    def test_sync_without_problem(self):
        output = self.execute_command("sync")
        self.assertIn("ERR 400", output)

    def test_sync_unknown_problem(self):
        output = self.execute_command("sync banana")
        self.assertIn("ERR 400", output)

    def test_sync_non_numeric_threads(self):
        output = self.execute_command("sync philosophers abc")
        self.assertIn("ERR 400", output)

    def test_sync_too_many_arguments(self):
        output = self.execute_command("sync race 2 1 extra")
        self.assertIn("ERR 400", output)

    def test_sync_philosophers_from_shell(self):
        output = self.execute_command("sync philosophers 5 0.2")
        self.assertIn("RESULT: OK", output)

    def test_sync_bounded_buffer_from_shell(self):
        output = self.execute_command("sync bounded-buffer 2 0.3")
        self.assertIn("RESULT: OK", output)
        self.assertIn("PRODUCED=", output)


if __name__ == "__main__":
    unittest.main()
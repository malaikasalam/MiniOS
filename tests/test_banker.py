import os
import tempfile
import unittest
from io import StringIO
from contextlib import redirect_stdout

from minios.shell import MiniOSShell
from minios.banker import (
    BankerState,
    load_banker_file,
    is_safe,
    request_resources,
)

SAMPLE = "workloads/bankers.txt"


def quiet_state():
    # Fresh copy of the lecture example for every test.
    return load_banker_file(SAMPLE)


class TestSafety(unittest.TestCase):

    def test_need_matrix(self):
        state = quiet_state()
        self.assertEqual(state.need[0], [7, 4, 3])
        self.assertEqual(state.need[4], [4, 3, 1])

    def test_lecture_example_is_safe(self):
        safe, sequence = is_safe(quiet_state())
        self.assertTrue(safe)
        self.assertEqual(sequence, [1, 3, 4, 0, 2])

    def test_unsafe_state(self):
        state = BankerState([0, 0], [[1, 0], [0, 1]], [[2, 1], [1, 2]])
        safe, sequence = is_safe(state)
        self.assertFalse(safe)

    def test_all_zero_need_is_safe(self):
        state = BankerState([0], [[1], [2]], [[1], [2]])
        safe, sequence = is_safe(state)
        self.assertTrue(safe)
        self.assertEqual(len(sequence), 2)


class TestRequest(unittest.TestCase):

    def test_request_granted(self):
        state = quiet_state()
        self.assertEqual(request_resources(state, 1, [1, 0, 2]), "GRANTED")
        self.assertEqual(state.available, [2, 3, 0])

    def test_request_exceeds_need(self):
        state = quiet_state()
        result = request_resources(state, 0, [8, 0, 0])
        self.assertEqual(result, "DENIED (exceeds need)")

    def test_request_insufficient_available(self):
        state = quiet_state()
        result = request_resources(state, 0, [4, 0, 0])
        self.assertEqual(result, "DENIED (insufficient available)")

    def test_request_unsafe_rolls_back(self):
        state = quiet_state()
        request_resources(state, 1, [1, 0, 2])
        result = request_resources(state, 0, [0, 2, 0])
        self.assertEqual(result, "DENIED (unsafe state)")
        self.assertEqual(state.available, [2, 3, 0])

    def test_request_bad_pid(self):
        with self.assertRaises(ValueError):
            request_resources(quiet_state(), 7, [0, 0, 0])


class TestBankerShell(unittest.TestCase):

    def setUp(self):
        self.shell = MiniOSShell()

    def run_command(self, command):
        output = StringIO()

        with redirect_stdout(output):
            self.shell.execute(command)

        return output.getvalue()

    def test_bankers_prints_safe(self):
        output = self.run_command("bankers " + SAMPLE)
        self.assertIn("NEED:", output)
        self.assertIn("SAFE: <P1,P3,P4,P0,P2>", output)

    def test_bankers_missing_file(self):
        output = self.run_command("bankers nofile.txt")
        self.assertIn("ERR 404", output)

    def test_request_before_bankers(self):
        output = self.run_command("request 1 1 0 2")
        self.assertIn("ERR 400", output)

    def test_request_from_shell(self):
        self.run_command("bankers " + SAMPLE)
        output = self.run_command("request P1 1 0 2")
        self.assertIn("GRANTED", output)

    def test_bad_file_format(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False
        ) as file:
            file.write("available 1 1\nallocation\n0 1\nmax\n1\n")
            name = file.name

        try:
            output = self.run_command("bankers " + name)
            self.assertIn("ERR 400", output)
        finally:
            os.remove(name)


if __name__ == "__main__":
    unittest.main()

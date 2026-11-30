import unittest
from io import StringIO
from contextlib import redirect_stdout

from minios.shell import MiniOSShell
from minios.memory import ContiguousMemory, PagingUnit


def holes_memory():
    # 1000 KB with holes: [100-300] 200 KB, [450-600] 150 KB, [700-1000] 300 KB
    memory = ContiguousMemory(1000)
    memory.allocate(1, 100, "first")
    memory.allocate(2, 200, "first")
    memory.allocate(3, 150, "first")
    memory.allocate(4, 150, "first")
    memory.allocate(5, 100, "first")
    memory.free(2)
    memory.free(4)
    return memory


class TestAllocation(unittest.TestCase):

    def test_first_fit(self):
        block = holes_memory().allocate(9, 120, "first")
        self.assertEqual(block.start, 100)

    def test_best_fit(self):
        block = holes_memory().allocate(9, 120, "best")
        self.assertEqual(block.start, 450)

    def test_worst_fit(self):
        block = holes_memory().allocate(9, 120, "worst")
        self.assertEqual(block.start, 700)

    def test_allocation_fails_with_fragmentation(self):
        memory = holes_memory()
        total, largest, count = memory.fragmentation()
        self.assertEqual((total, largest, count), (650, 300, 3))
        self.assertIsNone(memory.allocate(9, 400, "first"))

    def test_bad_strategy(self):
        with self.assertRaises(ValueError):
            ContiguousMemory(100).allocate(1, 10, "middle")


class TestFree(unittest.TestCase):

    def test_free_merges_neighbouring_holes(self):
        memory = holes_memory()
        memory.free(3)
        total, largest, count = memory.fragmentation()
        self.assertEqual((largest, count), (500, 2))

    def test_free_everything_gives_one_hole(self):
        memory = holes_memory()
        for pid in (1, 3, 5):
            memory.free(pid)
        self.assertEqual(memory.fragmentation(), (1000, 1000, 1))

    def test_free_unknown_pid(self):
        with self.assertRaises(ValueError):
            ContiguousMemory(100).free(7)


class TestPaging(unittest.TestCase):

    def setUp(self):
        self.paging = PagingUnit()
        self.paging.set_page_size(4096)
        self.paging.set_page_table(1, [5, 2, 7, 1])

    def test_brief_self_check(self):
        self.assertEqual(
            self.paging.translate(1, 9000),
            "PAGE=2 OFFSET=808 FRAME=7 PHYSICAL=29480",
        )

    def test_invalid_page(self):
        self.assertEqual(
            self.paging.translate(1, 16400),
            "INVALID: page beyond page table",
        )

    def test_address_zero(self):
        self.assertIn("PHYSICAL=20480", self.paging.translate(1, 0))


class TestMemoryShell(unittest.TestCase):

    def setUp(self):
        self.shell = MiniOSShell()

    def run_command(self, command):
        output = StringIO()

        with redirect_stdout(output):
            self.shell.execute(command)

        return output.getvalue()

    def test_malloc_before_init(self):
        self.assertIn("ERR 400", self.run_command("malloc 1 10 first"))

    def test_mem_shows_fragmentation(self):
        self.run_command("mem init 500")
        self.run_command("malloc 1 100 first")
        output = self.run_command("mem")
        self.assertIn("EXTERNAL_FRAGMENTATION=400 KB", output)

    def test_translate_from_shell(self):
        self.run_command("pagesize 4096")
        self.run_command("pagetable 1 5 2 7 1")
        output = self.run_command("translate 1 9000")
        self.assertIn("PHYSICAL=29480", output)

    def test_translate_without_page_size(self):
        self.assertIn("ERR 400", self.run_command("translate 1 10"))


if __name__ == "__main__":
    unittest.main()

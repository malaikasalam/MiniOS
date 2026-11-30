"""
M4: Memory management (Lectures 12 and 13, Chapter 8).

Part 1: contiguous allocation with first, best and worst fit.
Part 2: paging and logical-to-physical address translation.
"""


class Block:
    # One piece of memory: a hole (owner None) or a process block.

    def __init__(self, start, size, owner=None):
        self.start = start
        self.size = size
        self.owner = owner

    def end(self):
        return self.start + self.size


class ContiguousMemory:
    # Lecture concept: contiguous memory allocation. Memory is a
    # list of blocks sorted by start address; free blocks are holes.

    STRATEGIES = ("first", "best", "worst")

    def __init__(self, size_kb):
        if size_kb <= 0:
            raise ValueError("Memory size must be greater than zero.")

        self.size = size_kb
        self.blocks = [Block(0, size_kb)]

    def holes(self):
        return [block for block in self.blocks if block.owner is None]

    def find_block(self, pid):
        for block in self.blocks:
            if block.owner == pid:
                return block

        return None

    def choose_hole(self, size_kb, strategy):
        # Lecture concept: placement strategies.
        #   first fit - the first hole that is big enough
        #   best fit  - the smallest hole that is big enough
        #   worst fit - the largest hole
        candidates = [hole for hole in self.holes() if hole.size >= size_kb]

        if not candidates:
            return None

        if strategy == "first":
            return min(candidates, key=lambda hole: hole.start)

        if strategy == "best":
            return min(candidates, key=lambda hole: (hole.size, hole.start))

        return min(candidates, key=lambda hole: (-hole.size, hole.start))

    def allocate(self, pid, size_kb, strategy):
        # Lecture concept: allocate a contiguous block. The chosen
        # hole is split into the process block and a smaller hole.
        if strategy not in self.STRATEGIES:
            raise ValueError("Strategy must be first, best or worst.")

        if size_kb <= 0:
            raise ValueError("Size must be greater than zero.")

        if self.find_block(pid) is not None:
            raise ValueError(f"P{pid} already has memory. Free it first.")

        hole = self.choose_hole(size_kb, strategy)

        if hole is None:
            return None

        index = self.blocks.index(hole)
        block = Block(hole.start, size_kb, pid)
        self.blocks[index] = block

        if hole.size > size_kb:
            leftover = Block(block.end(), hole.size - size_kb)
            self.blocks.insert(index + 1, leftover)

        return block

    def fragmentation(self):
        # Lecture concept: external fragmentation. Free memory is
        # split into holes; a request can fail even when the total
        # free memory is enough, because no single hole is big enough.
        sizes = [hole.size for hole in self.holes()]
        return sum(sizes), max(sizes, default=0), len(sizes)

    def print_map(self, out=print):
        # Print every block in address order, then the fragmentation.
        out(f"MEMORY MAP (total {self.size} KB):")

        for block in self.blocks:
            name = "FREE" if block.owner is None else f"P{block.owner}"
            out(f"[{block.start}-{block.end()}] {name} {block.size} KB")

        total, largest, count = self.fragmentation()
        out(f"EXTERNAL_FRAGMENTATION={total} KB "
            f"LARGEST_HOLE={largest} KB HOLES={count}")

    def free(self, pid):
        # Lecture concept: deallocation and coalescing. The block
        # becomes a hole, then neighbouring holes are merged into one.
        block = self.find_block(pid)

        if block is None:
            raise ValueError(f"P{pid} has no memory allocated.")

        freed = block.size
        block.owner = None
        merged = []

        for current in self.blocks:
            if (merged and merged[-1].owner is None
                    and current.owner is None):
                merged[-1].size += current.size
            else:
                merged.append(current)

        self.blocks = merged
        return freed


class PagingUnit:
    # Lecture concept: paging. Logical memory is split into pages
    # and physical memory into frames of the same size. Each process
    # has a page table: page number -> frame number.

    def __init__(self):
        self.page_size = None
        self.page_tables = {}

    def set_page_size(self, size_bytes):
        if size_bytes <= 0:
            raise ValueError("Page size must be greater than zero.")

        self.page_size = size_bytes

    def set_page_table(self, pid, frames):
        if not frames or any(frame < 0 for frame in frames):
            raise ValueError("Give one or more non-negative frame numbers.")

        self.page_tables[pid] = list(frames)

    def translate(self, pid, logical):
        # Lecture concept: address translation.
        #   page   = logical // page_size
        #   offset = logical %  page_size
        #   physical = frame * page_size + offset
        if self.page_size is None:
            raise ValueError("Set the page size first: pagesize <bytes>")

        if pid not in self.page_tables:
            raise ValueError(f"P{pid} has no page table.")

        if logical < 0:
            raise ValueError("Logical address cannot be negative.")

        page = logical // self.page_size
        offset = logical % self.page_size
        table = self.page_tables[pid]

        if page >= len(table):
            return "INVALID: page beyond page table"

        frame = table[page]
        physical = frame * self.page_size + offset
        return (f"PAGE={page} OFFSET={offset} "
                f"FRAME={frame} PHYSICAL={physical}")

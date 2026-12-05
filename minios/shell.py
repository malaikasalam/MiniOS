
import csv

from minios.pcb import PCB
from minios.scheduler import Scheduler
from minios.sync_lab import run_sync
from minios.banker import load_banker_file, run_bankers, request_resources
from minios.memory import ContiguousMemory, PagingUnit
from minios.probe import run_probe, DEFAULT_RUNS
from minios.bench import (
    run_bench, write_bench_csv, print_bench_summary, NUM_SEEDS, BENCH_CSV
)

class MiniOSShell:

    def __init__(self):
        self.processes = []
        self.running = True
        self.banker_state = None
        self.memory = None
        self.paging = PagingUnit()

    # Lecture concept: Command-line interface and batch command execution.
    def run(self, script_file=None):
        print("\n================================")
        print("       Welcome to MiniOS")
        print("================================")
        print("Type 'help' to see available commands.\n")

        # Execute commands from a script file if provided.
        if script_file:
            try:
                with open(script_file, "r") as file:
                    for line in file:
                        command = line.strip()

                        if not command or command.startswith("#"):
                            continue

                        print(f"minios> {command}")
                        self.execute(command)

                        if not self.running:
                            break

            except FileNotFoundError:
                print(f"ERR 404: Script file '{script_file}' not found.")

            except OSError as error:
                print(f"ERR 500: Unable to read script file: {error}")

            return

        # Normal interactive shell.
        while self.running:
            try:
                command = input("minios> ").strip()

                if command:
                    self.execute(command)

            except KeyboardInterrupt:
                print("\nUse 'exit' to close MiniOS.")

            except EOFError:
                print("\nMiniOS closed.")
                self.running = False

    # Lecture concept: Command interpretation in an operating system shell.
    def execute(self, command):
        parts = command.split()

        if not parts:
            return

        action = parts[0].lower()

        try:
            if action == "help":
                self.show_help()

            elif action == "spawn":
                self.spawn_process(parts)

            elif action == "ps":
                self.show_processes()

            elif action == "load":
                self.load_processes(parts)

            elif action == "kill":
                self.kill_process(parts)

            elif action == "sched":
                self.run_scheduler(parts)

            elif action == "sync":
                self.run_sync_lab(parts)

            elif action == "bankers":
                self.run_bankers_command(parts)

            elif action == "request":
                self.run_request_command(parts)

            elif action in ("mem", "malloc", "free"):
                self.run_memory_command(action, parts)

            elif action in ("pagesize", "pagetable", "translate"):
                self.run_paging_command(action, parts)

            elif action == "probe":
                self.run_probe_command(parts)

            elif action == "bench":
                self.run_bench_command(parts)

            elif action == "reset":
                self.reset_processes()

            elif action == "exit":
                self.running = False
                print("MiniOS closed.")

            else:
                print(f"ERR 404: Unknown command '{action}'.")

        except ValueError as error:
            print(f"ERR 400: {error}")

        except FileNotFoundError:
            print("ERR 404: File not found.")

        except OSError as error:
            print(f"ERR 500: File operation failed: {error}")

        except Exception as error:
            print(f"ERR 500: {error}")

    # Lecture concept: Shell help and command documentation.
    def show_help(self):
        print("""
Available MiniOS Commands:

help                         Show available commands
spawn <name> <arrival> <burst> <priority>
                             Create a process
ps                           Display process table
load <file.csv>              Load processes from CSV
kill <pid>                   Remove a process
sched fcfs                   Run FCFS scheduling
sched sjf                    Run SJF scheduling
sched srtf                   Run SRTF scheduling
sched priority               Run Priority scheduling
sched rr <quantum>           Run Round Robin scheduling
sched <algorithm> --visual   Show scheduling Gantt chart
sync race [threads]          Race condition, then fixed with a lock
sync bounded-buffer [threads] [seconds]
                             Producer-consumer (mutex + 2 semaphores)
sync philosophers [n] [seconds]
                             Dining philosophers without deadlock
bankers <file>               Bankers algorithm: Need matrix, SAFE or UNSAFE
request <pid> <r1 r2 ...>    Resource-request algorithm
mem init <KB>                Create a memory of the given size
malloc <pid> <KB> <first|best|worst>
                             Allocate a contiguous block
free <pid>                   Release the block of a process
mem                          Memory map and external fragmentation
pagesize <bytes>             Set the page size
pagetable <pid> <f0 f1 ...>  Define the page table of a process
translate <pid> <logical>    Logical to physical address
probe [runs]                 Real Linux experiment (default 5 runs)
bench [seeds]                Benchmark all algorithms (default 10 seeds)
reset                        Reset process information
exit                         Close MiniOS
""")

    # Lecture concept: Process creation using a Process Control Block.
    def spawn_process(self, parts):
        if len(parts) != 5:
            raise ValueError(
                "Usage: spawn <name> <arrival> <burst> <priority>"
            )

        name = parts[1]

        if not name.strip():
            raise ValueError("Process name cannot be empty.")

        arrival = int(parts[2])
        burst = int(parts[3])
        priority = int(parts[4])

        if arrival < 0 or burst <= 0:
            raise ValueError(
                "Arrival must be non-negative and burst must be positive."
            )

        pid = max(
            (process.pid for process in self.processes),
            default=0
        ) + 1

        process = PCB(pid, name, arrival, burst, priority)
        self.processes.append(process)

        print(f"Process {name} created successfully. PID = {pid}")

    # Lecture concept: Process table and Process Control Block information.
    def show_processes(self):
        if not self.processes:
            print("No processes available.")
            return

        print("\nPROCESS TABLE")
        print("-" * 105)

        print(
            f"{'PID':<8}{'NAME':<12}{'STATE':<15}"
            f"{'ARRIVAL':<10}{'BURST':<10}"
            f"{'REMAINING':<12}{'PRIORITY':<10}"
            f"{'FIRST_RUN':<12}{'FINISH':<10}"
        )

        print("-" * 105)

        for process in self.processes:
            first_run = (
                process.first_run_time
                if process.first_run_time is not None
                else "-"
            )

            finish = (
                process.finish_time
                if process.finish_time is not None
                else "-"
            )

            print(
                f"{process.pid:<8}{process.name:<12}"
                f"{process.state:<15}{process.arrival:<10}"
                f"{process.burst:<10}{process.remaining:<12}"
                f"{process.priority:<10}"
                f"{first_run:<12}{finish:<10}"
            )

        print("-" * 105)

    # Lecture concept: Loading and validating process workload files.
    def load_processes(self, parts):
        if len(parts) != 2:
            raise ValueError("Usage: load <file.csv>")

        filename = parts[1]
        loaded_processes = []

        # Handle UTF-8 BOM and spaces after CSV delimiters.
        with open(filename, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file, skipinitialspace=True)

            # Normalize column names to handle extra spaces and capitalization.
            if reader.fieldnames:
                reader.fieldnames = [
                    name.strip().lower() for name in reader.fieldnames
                ]

            required_columns = {
                "pid", "name", "arrival", "burst", "priority"
            }

            if not reader.fieldnames or not required_columns.issubset(
                reader.fieldnames
            ):
                raise ValueError(
                    "CSV must contain pid,name,arrival,burst,priority."
                )

            for row_number, row in enumerate(reader, start=2):

                # Reject incomplete or incorrectly structured rows.
                if (
                    None in row
                    or any(
                        row.get(column) is None
                        or not row[column].strip()
                        for column in required_columns
                    )
                ):
                    raise ValueError(
                        f"Invalid or incomplete CSV row: {row_number}."
                    )

                try:
                    pid = int(row["pid"].strip())
                    name = row["name"].strip()
                    arrival = int(row["arrival"].strip())
                    burst = int(row["burst"].strip())
                    priority = int(row["priority"].strip())

                except (ValueError, TypeError):
                    raise ValueError(
                        f"Invalid data in CSV row: {row_number}."
                    )

                if pid <= 0 or arrival < 0 or burst <= 0:
                    raise ValueError(
                        f"Invalid process values in CSV row: {row_number}."
                    )

                if not name:
                    raise ValueError(
                        f"Process name missing in CSV row: {row_number}."
                    )

                process = PCB(
                    pid, name, arrival, burst, priority
                )

                loaded_processes.append(process)

        if not loaded_processes:
            raise ValueError("The CSV file contains no processes.")

        pids = [process.pid for process in loaded_processes]

        if len(pids) != len(set(pids)):
            raise ValueError("Duplicate process IDs found in CSV.")

        self.processes = loaded_processes

        print(
            f"{len(self.processes)} processes loaded successfully."
        )

    # Lecture concept: Process termination and process identification.
    def kill_process(self, parts):
        if len(parts) != 2:
            raise ValueError("Usage: kill <pid>")

        pid = int(parts[1])

        for process in self.processes:
            if process.pid == pid:
                self.processes.remove(process)
                print(f"Process with PID {pid} removed.")
                return

        print(f"ERR 404: Process with PID {pid} not found.")

    # Lecture concept: CPU scheduling algorithm selection.
    def run_scheduler(self, parts):
        # Lecture concept: CPU scheduling algorithms and command validation.

        visual = "--visual" in parts
        parts = [part for part in parts if part != "--visual"]

        if len(parts) < 2:
            raise ValueError("Usage: sched <algorithm>")

        if not self.processes:
            raise ValueError("No processes available. Use spawn or load first.")

        algorithm = parts[1].lower()
        scheduler = Scheduler(self.processes)

        if algorithm == "fcfs":
            if len(parts) != 2:
                raise ValueError("Usage: sched fcfs")
            scheduler.fcfs()

        elif algorithm == "sjf":
            if len(parts) != 2:
                raise ValueError("Usage: sched sjf")
            scheduler.sjf()

        elif algorithm == "srtf":
            if len(parts) != 2:
                raise ValueError("Usage: sched srtf")
            scheduler.srtf()

        elif algorithm == "priority":
            if len(parts) != 2:
                raise ValueError("Usage: sched priority")
            scheduler.priority()

        elif algorithm == "rr":
            if len(parts) != 3:
                raise ValueError("Usage: sched rr <quantum>")

            try:
                quantum = int(parts[2])
            except ValueError:
                raise ValueError("Quantum must be a whole number.")

            if quantum <= 0:
                raise ValueError("Quantum must be greater than zero.")

            scheduler.round_robin(quantum)

        else:
            raise ValueError(
                "Choose fcfs, sjf, srtf, priority, or rr."
            )

        scheduler.print_report(algorithm.upper(), visual)

    # Lecture concept: Returning processes to their initial NEW state.
    def reset_processes(self):
        if not self.processes:
            print("No processes available to reset.")
            return

        scheduler = Scheduler(self.processes)
        scheduler.reset_processes()

        print("All processes have been reset.")

    # Lecture concept: Process synchronization demos (M2, Chapter 5).
    def run_sync_lab(self, parts):
        usage = (
            "Usage: sync <race|bounded-buffer|philosophers> "
            "[threads] [seconds]"
        )

        if len(parts) < 2 or len(parts) > 4:
            raise ValueError(usage)

        problem = parts[1].lower()
        threads = None
        seconds = 2.0

        try:
            if len(parts) >= 3:
                threads = int(parts[2])

            if len(parts) == 4:
                seconds = float(parts[3])

        except ValueError:
            raise ValueError(usage)

        run_sync(problem, threads, seconds)

    # Lecture concept: Deadlock avoidance with the Banker's algorithm (M3).
    def run_bankers_command(self, parts):
        if len(parts) != 2:
            raise ValueError("Usage: bankers <file>")

        self.banker_state = load_banker_file(parts[1])
        run_bankers(self.banker_state)

    # Lecture concept: Banker's resource-request algorithm (M3).
    def run_request_command(self, parts):
        if len(parts) < 3:
            raise ValueError("Usage: request <pid> <r1 r2 ...>")

        if self.banker_state is None:
            raise ValueError("Load a state first with: bankers <file>")

        try:
            pid = int(parts[1].upper().lstrip("P"))
            request = [int(value) for value in parts[2:]]
        except ValueError:
            raise ValueError("Usage: request <pid> <r1 r2 ...>")

        print(request_resources(self.banker_state, pid, request))

    @staticmethod
    def parse_int(text, label):
        # Turn "P1" or "1" into 1; raise ValueError for bad input.
        try:
            return int(text.upper().lstrip("P"))
        except ValueError:
            raise ValueError(f"{label} must be a whole number.")

    # Lecture concept: contiguous memory allocation commands (M4).
    def run_memory_command(self, action, parts):
        if action == "mem" and len(parts) == 3 and parts[1] == "init":
            self.memory = ContiguousMemory(self.parse_int(parts[2], "Size"))
            print(f"Memory created: {self.memory.size} KB")
            return

        if self.memory is None:
            raise ValueError("Create memory first: mem init <KB>")

        if action == "mem" and len(parts) == 1:
            self.memory.print_map()

        elif action == "malloc" and len(parts) == 4:
            pid = self.parse_int(parts[1], "PID")
            size = self.parse_int(parts[2], "Size")
            strategy = parts[3].lower()
            block = self.memory.allocate(pid, size, strategy)

            if block is None:
                _, largest, _ = self.memory.fragmentation()
                print(f"FAILED: no hole of {size} KB "
                      f"(largest hole {largest} KB)")
            else:
                print(f"ALLOCATED P{pid} {size} KB at "
                      f"[{block.start}-{block.end()}] ({strategy} fit)")

        elif action == "free" and len(parts) == 2:
            pid = self.parse_int(parts[1], "PID")
            size = self.memory.free(pid)
            print(f"FREED P{pid} ({size} KB)")

        else:
            raise ValueError(
                "Usage: mem init <KB> | mem | "
                "malloc <pid> <KB> <first|best|worst> | free <pid>"
            )

    # Lecture concept: paging and address translation commands (M4).
    def run_paging_command(self, action, parts):
        if action == "pagesize" and len(parts) == 2:
            self.paging.set_page_size(self.parse_int(parts[1], "Page size"))
            print(f"Page size set to {self.paging.page_size} bytes")

        elif action == "pagetable" and len(parts) >= 3:
            pid = self.parse_int(parts[1], "PID")
            frames = [self.parse_int(f, "Frame") for f in parts[2:]]
            self.paging.set_page_table(pid, frames)
            print(f"Page table for P{pid}: {frames}")

        elif action == "translate" and len(parts) == 3:
            pid = self.parse_int(parts[1], "PID")
            logical = self.parse_int(parts[2], "Address")
            print(self.paging.translate(pid, logical))

        else:
            raise ValueError(
                "Usage: pagesize <bytes> | pagetable <pid> <f0 f1 ...> "
                "| translate <pid> <logical>"
            )


    # Lecture concept: validating the model on the real kernel (M5).
    def run_probe_command(self, parts):
        if len(parts) > 2:
            raise ValueError("Usage: probe [runs]")

        runs = DEFAULT_RUNS
        if len(parts) == 2:
            runs = self.parse_int(parts[1], "Runs")

        run_probe(runs)


    # Lecture concept: benchmarking scheduling algorithms (M6).
    def run_bench_command(self, parts):
        if len(parts) > 2:
            raise ValueError("Usage: bench [seeds]")

        seeds = NUM_SEEDS
        if len(parts) == 2:
            seeds = self.parse_int(parts[1], "Seeds")

        if seeds < 1 or seeds > 50:
            raise ValueError("Seeds must be between 1 and 50.")

        rows = run_bench(seeds)
        write_bench_csv(rows)
        print_bench_summary(rows)
        print(f"\nSaved {BENCH_CSV} ({len(rows)} rows)")

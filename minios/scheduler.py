
class Scheduler:

    def __init__(self, processes):
        self.processes = processes
        self.reset_processes()

    def reset_processes(self):
        # Reset all processes before running an algorithm.
        for process in self.processes:
            process.state = "NEW"
            process.remaining = process.burst
            process.first_run_time = None
            process.finish_time = None

        self.gantt = []
        self.context_switches = 0
        self.current_time = 0
        self.cpu_busy_time = 0
        self.metrics = {}

    def append_gantt(self, pid, start, end):
        # Join consecutive time units of the same process.
        if self.gantt:
            last_pid, last_start, last_end = self.gantt[-1]

            if last_pid == pid and last_end == start:
                self.gantt[-1] = (pid, last_start, end)
                return

        self.gantt.append((pid, start, end))

    # --------------------------------------------------
    # FCFS, SJF AND PRIORITY SCHEDULING
    # --------------------------------------------------

    def simulate_non_preemptive(self, algorithm):
        # Lecture concept: Non-preemptive CPU scheduling.
        self.reset_processes()

        ready_queue = []
        completed = 0
        total_processes = len(self.processes)
        last_process_pid = None

        while completed < total_processes:

            # Add newly arrived processes to the READY queue.
            for process in self.processes:
                if process.state == "NEW" and process.arrival <= self.current_time:
                    process.state = "READY"
                    ready_queue.append(process)

            # If no process is ready, CPU stays idle.
            if not ready_queue:
                self.append_gantt(
                    None, self.current_time, self.current_time + 1
                )
                self.current_time += 1
                last_process_pid = None
                continue

            # Select a process according to the algorithm.
            # C5: Use earlier arrival and lower PID as tie-breakers.
            if algorithm == "fcfs":
                selected = min(
                    ready_queue,
                    key=lambda p: (p.arrival, p.pid)
                )

            elif algorithm == "sjf":
                selected = min(
                    ready_queue,
                    key=lambda p: (p.burst, p.arrival, p.pid)
                )

            elif algorithm == "priority":
                selected = min(
                    ready_queue,
                    key=lambda p: (p.priority, p.arrival, p.pid)
                )

            else:
                raise ValueError("Unknown scheduling algorithm.")

            ready_queue.remove(selected)

            # Count a context switch when CPU changes processes.
            if last_process_pid is not None and last_process_pid != selected.pid:
                self.context_switches += 1

            selected.state = "RUNNING"

            # Save the first time this process gets the CPU.
            if selected.first_run_time is None:
                selected.first_run_time = self.current_time

            # Non-preemptive: run until the process finishes.
            while selected.remaining > 0:
                start = self.current_time

                self.current_time += 1
                selected.remaining -= 1
                self.cpu_busy_time += 1

                self.append_gantt(
                    selected.pid, start, self.current_time
                )

                # Add new arrivals while the process is running.
                for process in self.processes:
                    if process.state == "NEW" and process.arrival <= self.current_time:
                        process.state = "READY"
                        ready_queue.append(process)

            selected.finish_time = self.current_time
            selected.state = "TERMINATED"

            completed += 1
            last_process_pid = selected.pid

        self.calculate_metrics()

    def fcfs(self):
        # Lecture concept: First Come First Serve.
        self.simulate_non_preemptive("fcfs")

    def sjf(self):
        # Lecture concept: Shortest Job First.
        self.simulate_non_preemptive("sjf")

    def priority_scheduling(self):
        # Lecture concept: Non-preemptive Priority Scheduling.
        self.simulate_non_preemptive("priority")

    def priority(self):
        # Short name for Priority Scheduling.
        self.priority_scheduling()

    # --------------------------------------------------
    # SRTF SCHEDULING
    # --------------------------------------------------

    def srtf(self):
        # Lecture concept: Preemptive Shortest Remaining Time First.
        self.reset_processes()

        completed = 0
        total_processes = len(self.processes)
        last_process_pid = None

        while completed < total_processes:

            # Find processes that have arrived and are unfinished.
            available = []

            for process in self.processes:
                if process.arrival <= self.current_time and process.remaining > 0:
                    available.append(process)

            # If no process is available, CPU stays idle.
            if not available:
                self.append_gantt(
                    None, self.current_time, self.current_time + 1
                )
                self.current_time += 1
                last_process_pid = None
                continue

            # Select shortest remaining time.
            # C5: Earlier arrival, then lower PID breaks ties.
            selected = min(
                available,
                key=lambda p: (p.remaining, p.arrival, p.pid)
            )

            # Count a context switch if CPU changes processes.
            if last_process_pid is not None and last_process_pid != selected.pid:
                self.context_switches += 1

            selected.state = "RUNNING"

            # Save the first time this process gets the CPU.
            if selected.first_run_time is None:
                selected.first_run_time = self.current_time

            # SRTF is preemptive, so run for one time unit.
            start = self.current_time

            self.current_time += 1
            selected.remaining -= 1
            self.cpu_busy_time += 1

            self.append_gantt(
                selected.pid, start, self.current_time
            )

            # Check whether the process has finished.
            if selected.remaining == 0:
                selected.finish_time = self.current_time
                selected.state = "TERMINATED"
                completed += 1
            else:
                selected.state = "READY"

            last_process_pid = selected.pid

        self.calculate_metrics()

    # --------------------------------------------------
    # ROUND ROBIN SCHEDULING
    # --------------------------------------------------

    def round_robin(self, quantum):
        # Lecture concept: Round Robin CPU scheduling and FIFO ready queues.
        if quantum <= 0:
            raise ValueError("Time quantum must be greater than zero.")

        self.reset_processes()

        ready_queue = []
        completed = 0
        total_processes = len(self.processes)
        last_process_pid = None

        # C5: Sort by arrival time, then lower PID.
        ordered_processes = sorted(
            self.processes,
            key=lambda p: (p.arrival, p.pid)
        )

        while completed < total_processes:

            # Add newly arrived processes in C5 order.
            for process in ordered_processes:
                if (
                    process.state == "NEW"
                    and process.arrival <= self.current_time
                ):
                    process.state = "READY"
                    ready_queue.append(process)

            # If no process is ready, CPU stays idle.
            if not ready_queue:
                self.append_gantt(
                    None, self.current_time, self.current_time + 1
                )
                self.current_time += 1
                last_process_pid = None
                continue

            # Select the first process from the FIFO queue.
            selected = ready_queue.pop(0)

            if (
                last_process_pid is not None
                and last_process_pid != selected.pid
            ):
                self.context_switches += 1

            selected.state = "RUNNING"

            # Save the first time this process gets the CPU.
            if selected.first_run_time is None:
                selected.first_run_time = self.current_time

            time_used = 0

            # Run until quantum ends or process finishes.
            while time_used < quantum and selected.remaining > 0:
                start = self.current_time

                self.current_time += 1
                selected.remaining -= 1
                self.cpu_busy_time += 1
                time_used += 1

                self.append_gantt(
                    selected.pid, start, self.current_time
                )

                # Add arrivals before requeuing the current process.
                for process in ordered_processes:
                    if (
                        process.state == "NEW"
                        and process.arrival <= self.current_time
                    ):
                        process.state = "READY"
                        ready_queue.append(process)

            # If process finishes, mark it TERMINATED.
            if selected.remaining == 0:
                selected.finish_time = self.current_time
                selected.state = "TERMINATED"
                completed += 1

            else:
                # If unfinished, put it at the back of the queue.
                selected.state = "READY"
                ready_queue.append(selected)

            last_process_pid = selected.pid

        self.calculate_metrics()

    # --------------------------------------------------
    # PROCESS METRICS
    # --------------------------------------------------

    def calculate_metrics(self):
        # Calculate CT, TAT, WT and RT for every process.
        self.metrics = {}

        for process in self.processes:
            completion_time = process.finish_time

            turnaround_time = completion_time - process.arrival
            waiting_time = turnaround_time - process.burst
            response_time = process.first_run_time - process.arrival

            self.metrics[process.pid] = {
                "CT": completion_time,
                "TAT": turnaround_time,
                "WT": waiting_time,
                "RT": response_time
            }

    def calculate_averages(self):
        # Calculate average waiting, turnaround and response times.
        total = len(self.processes)

        if total == 0:
            return 0, 0, 0

        total_wt = 0
        total_tat = 0
        total_rt = 0

        for process in self.processes:
            result = self.metrics[process.pid]

            total_wt += result["WT"]
            total_tat += result["TAT"]
            total_rt += result["RT"]

        avg_wt = total_wt / total
        avg_tat = total_tat / total
        avg_rt = total_rt / total

        return avg_wt, avg_tat, avg_rt

    def calculate_cpu_utilization(self):
        # Calculate percentage of time CPU was busy.
        if self.current_time == 0:
            return 0

        return (self.cpu_busy_time / self.current_time) * 100

    def calculate_throughput(self):
        # Calculate completed processes per time unit.
        if self.current_time == 0:
            return 0

        return len(self.processes) / self.current_time

    # --------------------------------------------------
    # VISUAL GANTT CHART
    # --------------------------------------------------

    def print_gantt_chart(self):
        # Display each execution segment in a box.
        if not self.gantt:
            print("No Gantt chart available.")
            return

        widths = []

        for pid, start, end in self.gantt:

            if pid is None:
                name = "IDLE"
            else:
                name = next(
                    p.name for p in self.processes if p.pid == pid
                )

            time_text = str(start) + " - " + str(end)

            width = max(
                9,
                len(name) + 2,
                len(time_text) + 2
            )

            widths.append(width)

        # Print top border.
        print("+" + "+".join("-" * width for width in widths) + "+")

        # Print process names.
        print("|" + "|".join(
            (
                "IDLE" if pid is None else
                next(p.name for p in self.processes if p.pid == pid)
            ).center(widths[i])
            for i, (pid, start, end) in enumerate(self.gantt)
        ) + "|")

        # Print start and end times.
        print("|" + "|".join(
            (str(start) + " - " + str(end)).center(widths[i])
            for i, (pid, start, end) in enumerate(self.gantt)
        ) + "|")

        # Print bottom border.
        print("+" + "+".join("-" * width for width in widths) + "+")

    # --------------------------------------------------
    # FINAL REPORT
    # --------------------------------------------------

    def print_report(self, algorithm):
        # Display the scheduling results.
        print("\n==========", algorithm, "==========")

        # Print the required Gantt chart format.
        print("\nGANTT:", end=" ")

        for pid, start, end in self.gantt:

            if pid is None:
                label = "IDLE"
            else:
                label = next(
                    p.name for p in self.processes if p.pid == pid
                )

            print(f"[{start}-{label}-{end}]", end=" ")

        print("\n")

        # Print the visual Gantt chart.
        print("GANTT VISUAL:")
        self.print_gantt_chart()

        print()

        # Print individual process metrics.
        print(
            f"{'PID':<8}{'CT':<8}{'TAT':<8}"
            f"{'WT':<8}{'RT':<8}"
        )

        for process in self.processes:
            result = self.metrics[process.pid]

            print(
                f"{process.name:<8}"
                f"{result['CT']:<8}"
                f"{result['TAT']:<8}"
                f"{result['WT']:<8}"
                f"{result['RT']:<8}"
            )

        # Calculate average and CPU metrics.
        avg_wt, avg_tat, avg_rt = self.calculate_averages()
        cpu_util = self.calculate_cpu_utilization()
        throughput = self.calculate_throughput()

        print(f"\nAVG_WT={avg_wt:.2f}")
        print(f"AVG_TAT={avg_tat:.2f}")
        print(f"AVG_RT={avg_rt:.2f}")
        print(f"CPU_UTIL={cpu_util:.2f}%")
        print(f"THROUGHPUT={throughput:.2f}")
        print(f"SWITCHES={self.context_switches}")


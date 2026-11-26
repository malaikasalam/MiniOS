
class Scheduler:
    def __init__(self, processes):
        self.processes = processes
        self.gantt_chart = []
        self.cpu_busy_time = 0
        self.total_time = 0

    def reset_processes(self):
        # Restore every process to its original state before scheduling.
        for process in self.processes:
            process.remaining = process.burst
            process.update_state("NEW")
            process.first_run_time = None
            process.finish_time = None

        self.gantt_chart = []
        self.cpu_busy_time = 0
        self.total_time = 0

    def fcfs(self):
        # FCFS executes processes in arrival order.
        # PID breaks ties when arrival times are equal.

        self.reset_processes()
        current_time = 0

        ordered_processes = sorted(
            self.processes,
            key=lambda p: (p.arrival, p.pid)
        )

        for process in ordered_processes:

            # Record CPU idle time if no process has arrived.
            if current_time < process.arrival:
                self.gantt_chart.append(
                    ("IDLE", current_time, process.arrival)
                )
                current_time = process.arrival

            process.update_state("RUNNING")

            # Record the first time this process gets CPU.
            if process.first_run_time is None:
                process.first_run_time = current_time

            start_time = current_time
            run_time = process.remaining

            current_time += run_time
            self.cpu_busy_time += run_time

            process.remaining = 0
            process.finish_time = current_time
            process.update_state("TERMINATED")

            self.gantt_chart.append(
                (process.pid, start_time, current_time)
            )

        self.total_time = current_time

        return self.gantt_chart

    def sjf(self):
        # SJF selects the shortest available process.
        # It is non-preemptive, so a selected process runs to completion.

        self.reset_processes()
        current_time = 0
        pending = list(self.processes)

        while pending:

            # Find processes that have already arrived.
            ready = [
                p for p in pending
                if p.arrival <= current_time
            ]

            # If no process is available, move to the next arrival.
            if not ready:
                next_arrival = min(
                    p.arrival for p in pending
                )

                self.gantt_chart.append(
                    ("IDLE", current_time, next_arrival)
                )

                current_time = next_arrival
                continue

            # Select shortest burst, then earlier arrival, then lower PID.
            process = min(
                ready,
                key=lambda p: (p.burst, p.arrival, p.pid)
            )

            process.update_state("RUNNING")

            # Record the first time this process gets CPU.
            if process.first_run_time is None:
                process.first_run_time = current_time

            start_time = current_time
            run_time = process.remaining

            current_time += run_time
            self.cpu_busy_time += run_time

            process.remaining = 0
            process.finish_time = current_time
            process.update_state("TERMINATED")

            self.gantt_chart.append(
                (process.pid, start_time, current_time)
            )

            pending.remove(process)

        self.total_time = current_time

        return self.gantt_chart

    def calculate_metrics(self):
        # Calculate CT, TAT, WT and RT for completed processes.

        metrics = []

        for process in self.processes:

            # Skip processes that have not completed execution.
            if process.finish_time is None:
                continue

            completion_time = process.finish_time
            turnaround_time = completion_time - process.arrival
            waiting_time = turnaround_time - process.burst

            response_time = (
                process.first_run_time - process.arrival
            )

            metrics.append({
                "PID": process.pid,
                "CT": completion_time,
                "TAT": turnaround_time,
                "WT": waiting_time,
                "RT": response_time
            })

        return metrics

    def calculate_averages(self):
        # Calculate average turnaround, waiting and response times.

        metrics = self.calculate_metrics()
        total = len(metrics)

        if total == 0:
            return {}

        return {
            "Average TAT": sum(
                m["TAT"] for m in metrics
            ) / total,

            "Average WT": sum(
                m["WT"] for m in metrics
            ) / total,

            "Average RT": sum(
                m["RT"] for m in metrics
            ) / total
        }

    def calculate_cpu_utilization(self):
        # Calculate the percentage of elapsed time spent executing.

        if self.total_time == 0:
            return 0

        return (
            self.cpu_busy_time / self.total_time
        ) * 100

    def calculate_throughput(self):
        # Calculate completed processes per unit of elapsed time.

        if self.total_time == 0:
            return 0

        completed_processes = len(
            [
                p for p in self.processes
                if p.finish_time is not None
            ]
        )

        return completed_processes / self.total_time



class Scheduler:
    def __init__(self, processes):
        self.processes = processes
        self.gantt_chart = []
        self.cpu_busy_time = 0
        self.total_time = 0

    def fcfs(self):
        # FCFS executes processes in arrival order.
        # PID is used to break ties when arrival times are equal.

        current_time = 0
        self.gantt_chart = []
        self.cpu_busy_time = 0
        self.total_time = 0

        ordered_processes = sorted(
            self.processes,
            key=lambda p: (p.arrival, p.pid)
        )

        for process in ordered_processes:

            # Record CPU idle time when no process has arrived.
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

            current_time += process.remaining
            self.cpu_busy_time += process.remaining

            process.remaining = 0
            process.finish_time = current_time
            process.update_state("TERMINATED")

            self.gantt_chart.append(
                (process.pid, start_time, current_time)
            )

        self.total_time = current_time

        return self.gantt_chart

    def calculate_metrics(self):
        # Calculate CT, TAT, WT and RT for every completed process.

        metrics = []

        for process in self.processes:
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
            "Average TAT": sum(m["TAT"] for m in metrics) / total,
            "Average WT": sum(m["WT"] for m in metrics) / total,
            "Average RT": sum(m["RT"] for m in metrics) / total
        }

    def calculate_cpu_utilization(self):
        # CPU utilization is the percentage of elapsed time
        # during which the CPU was executing processes.

        if self.total_time == 0:
            return 0

        return (self.cpu_busy_time / self.total_time) * 100

    def calculate_throughput(self):
        # Throughput measures completed processes per time unit.

        if self.total_time == 0:
            return 0

        completed_processes = len(
            [p for p in self.processes if p.finish_time is not None]
        )

        return completed_processes / self.total_time


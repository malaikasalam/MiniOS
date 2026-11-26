class Scheduler:
    def __init__(self, processes):
        self.processes = processes
        self.gantt_chart = []

    def fcfs(self):
        current_time = 0

        ordered_processes = sorted(
            self.processes,
            key=lambda p: (p.arrival, p.pid)
        )

        for process in ordered_processes:

            if current_time < process.arrival:
                current_time = process.arrival

            process.update_state("RUNNING")

            if process.first_run_time is None:
                process.first_run_time = current_time

            start_time = current_time
            current_time += process.remaining

            process.remaining = 0
            process.finish_time = current_time
            process.update_state("TERMINATED")

            self.gantt_chart.append(
                (process.pid, start_time, current_time)
            )

        return self.gantt_chart
    def calculate_metrics(self):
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
        metrics = self.calculate_metrics()

        total = len(metrics)

        if total == 0:
            return {}

        return {
            "Average TAT": sum(m["TAT"] for m in metrics) / total,
            "Average WT": sum(m["WT"] for m in metrics) / total,
            "Average RT": sum(m["RT"] for m in metrics) / total
        }

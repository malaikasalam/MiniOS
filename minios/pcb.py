class PCB:
    def __init__(self, pid, name, arrival, burst, priority):
        self.pid = pid
        self.name = name
        self.state = "NEW"

        self.arrival = arrival
        self.burst = burst
        self.remaining = burst
        self.priority = priority

        self.first_run_time = None
        self.finish_time = None

    def update_state(self, new_state):
        self.state = new_state

    def __str__(self):
        return (
            f"PID: {self.pid} | "
            f"Name: {self.name} | "
            f"State: {self.state} | "
            f"Arrival: {self.arrival} | "
            f"Burst: {self.burst} | "
            f"Remaining: {self.remaining}"
        )

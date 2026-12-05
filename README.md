# MiniOS Lab – Operating Systems Semester Project

## 1. Project Overview

MiniOS Lab is an educational Operating System simulator developed using Python. It demonstrates important Operating System concepts through practical implementations, command-line interaction, simulations, and experiments.

The project covers process management, CPU scheduling, synchronization, deadlock avoidance, memory management, Linux system probing, and performance benchmarking.

## 2. Project Objectives

- Understand Process Control Blocks and process states.
- Implement and compare CPU scheduling algorithms.
- Demonstrate synchronization problems and solutions.
- Apply the Banker's Algorithm for deadlock avoidance.
- Simulate contiguous memory allocation and paging.
- Perform experiments on a Linux operating system.
- Analyze scheduling performance through benchmarking.

## 3. Implemented Modules

### M0 – Process Management and Shell

- Interactive command-line shell.
- Process creation, termination, loading, and listing.
- Process Control Block (PCB).
- Process information includes PID, name, state, arrival time, burst time, remaining time, priority, first-run time, and finish time.

### M1 – CPU Scheduling

Implemented algorithms:

- First Come First Served (FCFS)
- Shortest Job First (SJF)
- Shortest Remaining Time First (SRTF)
- Priority Scheduling
- Round Robin (RR)

Performance metrics:

- Completion Time (CT)
- Turnaround Time (TAT)
- Waiting Time (WT)
- Response Time (RT)
- Average scheduling metrics
- CPU utilization
- Throughput
- Context switches
- Gantt chart visualization

### M2 – Process Synchronization

Demonstrates:

- Race condition and mutual exclusion using locks.
- Producer-consumer problem using a bounded buffer.
- Dining philosophers problem.

### M3 – Deadlock Avoidance

Implements the Banker's Algorithm, including:

- Need matrix calculation.
- Safe-state detection.
- Safe sequence generation.
- Resource-request algorithm.

### M4 – Memory Management

Includes:

- Contiguous memory allocation.
- First Fit, Best Fit, and Worst Fit strategies.
- Memory allocation and deallocation.
- External fragmentation calculation.
- Paging and logical-to-physical address translation.

### M5 – Linux System Probing

Performs experiments on the Linux environment to examine:

- CPU and I/O workloads.
- Process information.
- Scheduling priority.
- Context switches.
- CPU and system performance measurements.

### M6 – Performance Benchmarking and Analysis

Includes:

- Generated process workloads.
- Comparison of CPU scheduling algorithms.
- Round Robin quantum experiments.
- Benchmark result storage in CSV format.
- Statistical analysis and visualization.

## 4. Technologies Used

- Python 3
- Linux / Ubuntu
- Git and GitHub
- Python standard library
- Pandas and Matplotlib for data analysis and visualization

## 5. Project Structure

```text
MiniOS/
│
├── minios/
│   ├── __init__.py
│   ├── __main__.py
│   ├── pcb.py
│   ├── scheduler.py
│   ├── shell.py
│   ├── sync_lab.py
│   ├── banker.py
│   ├── memory.py
│   ├── probe.py
│   └── bench.py
│
├── tests/
│   ├── test_scheduler.py
│   ├── test_shell.py
│   ├── test_sync.py
│   ├── test_banker.py
│   ├── test_memory.py
│   ├── test_probe.py
│   └── test_bench.py
│
├── workloads/
│   ├── sample.csv
│   ├── bankers.txt
│   ├── demo_m2_m4.txt
│   └── test_commands.txt
│
├── results/
│   ├── bench.csv
│   ├── probe.csv
│   └── system.txt
│
├── analysis.py
├── README.md
└── .gitignore
```

## 6. Installation and Execution

### Requirements

- Python 3.10 or later
- Ubuntu or another compatible Linux environment

Clone the repository:

```bash
git clone https://github.com/malaikasalam/MiniOS.git
cd MiniOS
```

Start the interactive shell:

```bash
python3 -m minios
```

Display command-line options:

```bash
python3 -m minios --help
```

Run a script:

```bash
python3 -m minios --script workloads/test_commands.txt
```

Run with a reproducible random seed:

```bash
python3 -m minios --seed 42
```

## 7. Available Commands

| Command | Description |
|---|---|
| `help` | Display available commands |
| `spawn <name> <arrival> <burst> <priority>` | Create a process |
| `ps` | Display process information |
| `load <file.csv>` | Load processes from CSV |
| `kill <pid>` | Terminate a process |
| `sched fcfs` | Run FCFS |
| `sched sjf` | Run SJF |
| `sched srtf` | Run SRTF |
| `sched priority` | Run Priority Scheduling |
| `sched rr <quantum>` | Run Round Robin |
| `sync race` | Demonstrate race conditions |
| `sync bounded-buffer` | Run producer-consumer simulation |
| `sync philosophers` | Run dining philosophers simulation |
| `bankers <file>` | Run Banker's Algorithm |
| `request <pid> <resources>` | Request resources |
| `mem init <KB>` | Initialize memory |
| `malloc <pid> <KB> <strategy>` | Allocate memory |
| `free <pid>` | Release allocated memory |
| `mem` | Display memory map |
| `pagesize <bytes>` | Set page size |
| `pagetable <pid> <frames>` | Define a page table |
| `translate <pid> <logical>` | Translate a logical address |
| `probe [runs]` | Run Linux system experiments |
| `bench [seeds]` | Run scheduling benchmarks |
| `reset` | Reset process information |
| `exit` | Close MiniOS |

For visual scheduling output, the shell also supports the optional `--visual` flag:

```bash
sched fcfs --visual
```

## 8. Sample Workload

The project includes `workloads/sample.csv` for testing CPU scheduling.

Its columns are:

```text
pid,name,arrival,burst,priority
```

Load the sample workload:

```text
load workloads/sample.csv
```

Run FCFS:

```text
sched fcfs
```

## 9. Testing

The project includes unit tests for its main modules.

Run the complete test suite:

```bash
python3 -m unittest discover -s tests -v
```

Run an individual test module:

```bash
python3 -m unittest discover -s tests -p "test_scheduler.py" -v
```

## 10. Results and Analysis

The `results/` directory stores experimental outputs:

- `bench.csv` – CPU scheduling benchmark results.
- `probe.csv` – Linux system probing measurements.
- `system.txt` – System information collected during probing.

The `analysis.py` script processes benchmark data and generates performance comparisons and visualizations.

Run the analysis:

```bash
python3 analysis.py
```

## 11. Design Decisions

- The scheduler uses integer-based simulation rather than real-time delays.
- Process scheduling decisions follow arrival time, priority, and PID tie-breaking rules.
- Round Robin uses a ready queue to manage process execution.
- Scheduling performance is evaluated using standard OS metrics.
- Python's standard library is used for the core simulator.
- Experimental results are stored in CSV files for further analysis.

## 12. Limitations

- Linux system probing depends on Linux-specific process information.
- Experimental measurements may vary across hardware and operating system environments.
- The simulator is educational and does not replace a real operating system.
- Results depend on the workloads and parameters used during experiments.

## 13. Team Members

Operating Systems Semester Project – MiniOS Lab

| No. | Team Member |
|---|---|
| 1 | Hira Naseer |
| 2 | Malaika Noor |
| 3 | Malaika Salam |

## 14. Conclusion

MiniOS Lab provides practical implementations of major Operating System concepts. It combines simulation, command-line interaction, algorithmic implementations, Linux experiments, and performance analysis to strengthen understanding of Operating System functionality.

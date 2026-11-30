"""
M5: Ubuntu validation experiment.
"""

import csv
import os
import shutil
import subprocess
import sys
import tempfile
import time

NICE_VALUES = (0, 5, 10)
GROUPS = ("cpu", "io")
DEFAULT_RUNS = 5
CPU_WORK = 20_000_000
IO_WORK = 200
RESULTS_DIR = "results"
CSV_COLUMNS = [
    "run", "group", "nice", "pid", "voluntary_ctxt_switches",
    "nonvoluntary_ctxt_switches", "utime_s", "stime_s", "wall_s",
]


def cpu_worker(steps):
    # CPU-bound: only arithmetic, never waits (non-voluntary switches).
    total = 0
    for i in range(steps):
        total += i * i
    return total


def io_worker(steps):
    # I/O-bound: write, force to disk, wait (voluntary switches).
    with tempfile.TemporaryFile() as file:
        for _ in range(steps):
            file.write(b"x" * 512)
            file.flush()
            os.fsync(file.fileno())
            time.sleep(0.005)


def parse_status(text):
    counts = {}
    for line in text.splitlines():
        key, _, value = line.partition(":")
        if key in ("voluntary_ctxt_switches", "nonvoluntary_ctxt_switches"):
            counts[key] = int(value.strip())
    return counts


def parse_stat(text, ticks_per_second):
    # Fields 14 and 15 of /proc/<pid>/stat are utime and stime (ticks).
    after_name = text[text.rindex(")") + 2:].split()
    utime = int(after_name[11])
    stime = int(after_name[12])
    return utime / ticks_per_second, stime / ticks_per_second


def read_proc(pid):
    with open(f"/proc/{pid}/status") as file:
        counts = parse_status(file.read())
    with open(f"/proc/{pid}/stat") as file:
        utime, stime = parse_stat(file.read(), os.sysconf("SC_CLK_TCK"))
    return counts, utime, stime


def check_platform():
    if not sys.platform.startswith("linux") or not os.path.isdir("/proc"):
        raise RuntimeError("probe needs Linux with /proc.")
    if shutil.which("taskset") is None:
        raise RuntimeError("probe needs taskset (package util-linux).")


def start_child(group, nice, work):
    # Lecture concept: process creation (fork + exec).
    command = [
        "taskset", "-c", "0", "nice", "-n", str(nice),
        sys.executable, os.path.abspath(__file__), "--worker", group, str(work),
    ]
    return subprocess.Popen(command)


def has_exited(pid):
    # WNOWAIT: child stays a zombie so /proc can still be read.
    info = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    return info is not None


def run_once(run_number, cpu_work, io_work, snapshot=None):
    # Lecture concept: process states and CPU scheduling. Six children
    # compete for one core; read /proc when each becomes a zombie.
    start = time.perf_counter()
    children = {}
    for group in GROUPS:
        work = cpu_work if group == "cpu" else io_work
        for nice in NICE_VALUES:
            child = start_child(group, nice, work)
            children[child.pid] = (child, group, nice)

    if snapshot is not None:
        snapshot()

    rows = []
    while children:
        for pid in list(children):
            if not has_exited(pid):
                continue
            wall = time.perf_counter() - start
            counts, utime, stime = read_proc(pid)
            child, group, nice = children.pop(pid)
            child.wait()
            rows.append({
                "run": run_number, "group": group, "nice": nice, "pid": pid,
                "voluntary_ctxt_switches": counts["voluntary_ctxt_switches"],
                "nonvoluntary_ctxt_switches":
                    counts["nonvoluntary_ctxt_switches"],
                "utime_s": round(utime, 2), "stime_s": round(stime, 2),
                "wall_s": round(wall, 3),
            })
        time.sleep(0.01)
    return rows


def command_output(command):
    if shutil.which(command[0]) is None:
        return f"{command[0]} not installed (sudo apt install psmisc)\n"
    result = subprocess.run(command, capture_output=True, text=True)
    return result.stdout


def save_system_info(path):
    with open(path, "w") as file:
        for command in (["uname", "-r"],
                        ["ps", "-eo", "pid,ni,pri,stat,comm"],
                        ["pstree", "-p"]):
            file.write(f"$ {' '.join(command)}\n")
            file.write(command_output(command) + "\n")


def write_csv(rows, path):
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def print_summary(rows, runs):
    # Lecture concept: comparing CPU-bound and I/O-bound processes.
    print(f"\nPROBE SUMMARY ({runs} run(s), mean per child, all on core 0)")
    print(f"{'GROUP':<7}{'NICE':<6}{'VOL_CS':<10}{'NONVOL_CS':<11}"
          f"{'USER_S':<9}{'SYS_S':<8}{'WALL_S':<8}")
    for group in GROUPS:
        for nice in NICE_VALUES:
            same = [r for r in rows if r["group"] == group and r["nice"] == nice]
            n = len(same)
            print(
                f"{group:<7}{nice:<6}"
                f"{sum(r['voluntary_ctxt_switches'] for r in same) / n:<10.1f}"
                f"{sum(r['nonvoluntary_ctxt_switches'] for r in same) / n:<11.1f}"
                f"{sum(r['utime_s'] for r in same) / n:<9.2f}"
                f"{sum(r['stime_s'] for r in same) / n:<8.2f}"
                f"{sum(r['wall_s'] for r in same) / n:<8.2f}"
            )


def run_probe(runs=DEFAULT_RUNS, cpu_work=CPU_WORK, io_work=IO_WORK,
              out_dir=RESULTS_DIR):
    # Lecture concept: validating a scheduling model against the kernel.
    if runs < 1 or runs > 20:
        raise ValueError("runs must be between 1 and 20.")
    check_platform()
    os.makedirs(out_dir, exist_ok=True)
    system_path = os.path.join(out_dir, "system.txt")
    csv_path = os.path.join(out_dir, "probe.csv")

    rows = []
    for run in range(1, runs + 1):
        print(f"Run {run}/{runs}: 3 CPU-bound + 3 I/O-bound children ...")
        snapshot = (lambda: save_system_info(system_path)) if run == 1 else None
        rows.extend(run_once(run, cpu_work, io_work, snapshot))

    write_csv(rows, csv_path)
    print_summary(rows, runs)
    print(f"\nSaved {csv_path} ({len(rows)} rows) and {system_path}")
    return rows


if __name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "--worker":
    if sys.argv[2] == "cpu":
        cpu_worker(int(sys.argv[3]))
    else:
        io_worker(int(sys.argv[3]))

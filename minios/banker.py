"""
M3: Deadlock avoidance with the Banker's algorithm
(Lectures 10 and 11, Chapter 7).

Data structures (n processes, m resource types):
    available[m]       free instances of each resource
    allocation[n][m]   what each process holds now
    maximum[n][m]      the most each process may ever ask for
    need[n][m]         maximum - allocation (what it may still ask for)
"""


class BankerState:
    # Holds the matrices for one Banker's algorithm problem.

    def __init__(self, available, allocation, maximum):
        self.available = list(available)
        self.allocation = [list(row) for row in allocation]
        self.maximum = [list(row) for row in maximum]
        self.need = calculate_need(self.allocation, self.maximum)

    def process_count(self):
        return len(self.allocation)

    def resource_count(self):
        return len(self.available)


def calculate_need(allocation, maximum):
    # Lecture concept: Need[i][j] = Max[i][j] - Allocation[i][j].
    return [
        [maximum[i][j] - allocation[i][j] for j in range(len(maximum[i]))]
        for i in range(len(maximum))
    ]


def parse_numbers(words, line_number):
    # Turn a list of words into non-negative integers.
    try:
        numbers = [int(word) for word in words]
    except ValueError:
        raise ValueError(f"Line {line_number}: values must be whole numbers.")

    if any(number < 0 for number in numbers):
        raise ValueError(f"Line {line_number}: values cannot be negative.")

    return numbers


def load_banker_file(filename):
    # Lecture concept: Banker's algorithm input. Reads the
    # "available", "allocation" and "max" sections of the file
    # and checks that the matrices have matching sizes.
    available = None
    allocation = []
    maximum = []
    section = None

    with open(filename, "r") as file:
        for line_number, line in enumerate(file, start=1):
            words = line.split()

            # Skip empty lines and comments.
            if not words or words[0].startswith("#"):
                continue

            keyword = words[0].lower()

            if keyword == "available":
                available = parse_numbers(words[1:], line_number)
                section = None
            elif keyword == "allocation":
                section = allocation
            elif keyword == "max":
                section = maximum
            elif section is not None:
                section.append(parse_numbers(words, line_number))
            else:
                raise ValueError(f"Line {line_number}: unexpected data.")

    if not available:
        raise ValueError("File must contain an 'available' line.")

    if not allocation or len(allocation) != len(maximum):
        raise ValueError("Allocation and max need the same number of rows.")

    for row in allocation + maximum:
        if len(row) != len(available):
            raise ValueError(
                f"Every row needs {len(available)} resource values."
            )

    for i in range(len(allocation)):
        for j in range(len(available)):
            if allocation[i][j] > maximum[i][j]:
                raise ValueError(f"P{i} has more allocated than its max.")

    return BankerState(available, allocation, maximum)


def is_safe(state):
    # Lecture concept: safety algorithm.
    #   Work = Available, Finish[i] = False for every process.
    #   Find a process with Finish[i] == False and Need[i] <= Work.
    #   Pretend it runs to completion and returns its resources:
    #   Work = Work + Allocation[i], Finish[i] = True. Repeat.
    #   If every process finishes, the state is SAFE.
    work = list(state.available)
    finish = [False] * state.process_count()
    sequence = []

    progress = True

    while progress:
        progress = False

        for i in range(state.process_count()):
            if finish[i]:
                continue

            if all(state.need[i][j] <= work[j]
                   for j in range(state.resource_count())):
                for j in range(state.resource_count()):
                    work[j] += state.allocation[i][j]

                finish[i] = True
                sequence.append(i)
                progress = True

    return all(finish), sequence


def format_sequence(sequence):
    # Turn [1, 3, 4] into "<P1,P3,P4>".
    return "<" + ",".join(f"P{i}" for i in sequence) + ">"


def print_need(state, out=print):
    # Print the Need matrix, one row per process.
    out("NEED:")

    for i, row in enumerate(state.need):
        out(f"P{i} " + " ".join(str(value) for value in row))


def run_bankers(state, out=print):
    # Lecture concept: deadlock avoidance. Print Need, then
    # SAFE with a safe sequence, or UNSAFE.
    print_need(state, out)
    safe, sequence = is_safe(state)

    if safe:
        out(f"SAFE: {format_sequence(sequence)}")
    else:
        out("UNSAFE")

    return safe, sequence


def request_resources(state, pid, request):
    # Lecture concept: resource-request algorithm.
    #   1. If Request > Need, the process asked for more than it declared.
    #   2. If Request > Available, the process must wait.
    #   3. Pretend to grant it, then run the safety algorithm.
    #      Safe   -> keep the change (GRANTED).
    #      Unsafe -> undo the change (DENIED).
    if pid < 0 or pid >= state.process_count():
        raise ValueError(f"PID must be between 0 and {state.process_count() - 1}.")

    if len(request) != state.resource_count():
        raise ValueError(f"Request needs {state.resource_count()} values.")

    if any(value < 0 for value in request):
        raise ValueError("Request values cannot be negative.")

    m = state.resource_count()

    if any(request[j] > state.need[pid][j] for j in range(m)):
        return "DENIED (exceeds need)"

    if any(request[j] > state.available[j] for j in range(m)):
        return "DENIED (insufficient available)"

    # Pretend to allocate.
    for j in range(m):
        state.available[j] -= request[j]
        state.allocation[pid][j] += request[j]
        state.need[pid][j] -= request[j]

    safe, _ = is_safe(state)

    if safe:
        return "GRANTED"

    # Roll back: the new state would be unsafe.
    for j in range(m):
        state.available[j] += request[j]
        state.allocation[pid][j] -= request[j]
        state.need[pid][j] += request[j]

    return "DENIED (unsafe state)"

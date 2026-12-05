
import argparse
import random

from minios.shell import MiniOSShell

def main():
    # Lecture concept: Program entry point and command-line argument parsing.
    parser = argparse.ArgumentParser(
        description="MiniOS Operating System Simulator"
    )

    parser.add_argument(
        "--script",
        type=str,
        help="Execute commands from a script file."
    )

    parser.add_argument(
        "--seed",
        type=int,
        help="Set the random seed for reproducible results."
    )

    parser.add_argument(
        "command",
        nargs="*",
        help="Run one command and exit, e.g. probe 5"
    )
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    shell = MiniOSShell()
    # One command from the terminal: python3 -m minios probe
    if args.command:
        shell.execute(" ".join(args.command))
        return
    shell.run(script_file=args.script)

if __name__ == "__main__":
    main()












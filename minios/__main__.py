
import argparse
import random

from minios.shell import MiniOSShell

def main():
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

    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    shell = MiniOSShell()
    shell.run(script_file=args.script)

if __name__ == "__main__":
    main()












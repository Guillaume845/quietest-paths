"""Command line entry point.

    python -m quietest_paths --algo krt-sparse < instance.in > answers.out
    python -m quietest_paths --algo tarjan instance.in -o answers.out --time
"""

import argparse
import sys
import time

from . import SOLVERS
from .io import format_answers, parse_instance


def main(argv=None):
    parser = argparse.ArgumentParser(prog="quietest_paths", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", nargs="?", help="instance file (default: stdin)")
    parser.add_argument("-o", "--output", help="answer file (default: stdout)")
    parser.add_argument("--algo", default="krt-sparse", choices=sorted(SOLVERS))
    parser.add_argument("--time", action="store_true",
                        help="print the solving time (parsing excluded) to stderr")
    args = parser.parse_args(argv)

    if args.input:
        with open(args.input, "rb") as f:
            data = f.read()
    else:
        data = sys.stdin.buffer.read()
    n, edges, queries = parse_instance(data)

    start = time.perf_counter()
    answers = SOLVERS[args.algo](n, edges, queries)
    elapsed = time.perf_counter() - start

    text = format_answers(answers)
    if args.output:
        with open(args.output, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    if args.time:
        print(f"{args.algo}: {elapsed:.3f} s", file=sys.stderr)


if __name__ == "__main__":
    main()

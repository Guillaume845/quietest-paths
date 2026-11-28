"""Reading and writing the plain text format.

Input: ``n m``, then m lines ``u v c``, then ``q``, then q lines ``u v``.
Output: one answer per line.
"""


def parse_instance(data):
    """Parse the whole input given as bytes or str."""
    tokens = data.split()
    n, m = int(tokens[0]), int(tokens[1])
    nums = list(map(int, tokens[2:2 + 3 * m]))
    edges = list(zip(nums[0::3], nums[1::3], nums[2::3]))
    pos = 2 + 3 * m
    q = int(tokens[pos]) if pos < len(tokens) else 0
    nums = list(map(int, tokens[pos + 1:pos + 1 + 2 * q]))
    queries = list(zip(nums[0::2], nums[1::2]))
    return n, edges, queries


def read_instance(path):
    with open(path, "rb") as f:
        return parse_instance(f.read())


def format_instance(n, edges, queries):
    lines = [f"{n} {len(edges)}"]
    lines += [f"{u} {v} {c}" for u, v, c in edges]
    lines.append(str(len(queries)))
    lines += [f"{u} {v}" for u, v in queries]
    return "\n".join(lines) + "\n"


def format_answers(answers):
    return "".join(f"{a}\n" for a in answers)

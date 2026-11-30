import math
import random
from itertools import accumulate

n = 1_000_000
init = random.choices(range(n // 2), k=n)

c = init.copy()
s = list(range(1, n)) + [n - 1]

def pointer_jumping(s, c):
    """Basic algorithm: log n rounds, both steps synchronous. Sentinel absorbs the tail's self-loop."""
    n = len(s)
    c = c + [0]
    s = [n if s[i] == i else s[i] for i in range(n)] + [n]
    for _ in range(max(1, math.ceil(math.log2(n + 1)))):
        c = [c[i] + c[s[i]] for i in range(n + 1)]
        s = [s[s[i]] for i in range(n + 1)]
    return c[:n]


def list_rank(s, c, threshold):
    """R[i] = c[i] + c[s[i]] + ... up to and including the tail (tail: s[t] == t)."""
    n = len(s)
    if n <= threshold:
        return pointer_jumping(s, c)

    # Select independent set I: head coin here, tail coin at the successor
    head = [random.random() < 0.5 for _ in range(n)]
    in_I = [head[i] and not head[s[i]] for i in range(n)]  # tail never qualifies (s[t] == t)

    # Number the items of S with parallel prefix
    keep = [0 if in_I[i] else 1 for i in range(n)]
    new_id = [p - 1 for p in accumulate(keep)]  # valid for i in S
    m = sum(keep)

    # Contracted list (each entry is O(1) work, independent across i)
    s2, c2 = [0] * m, [0] * m
    for i in range(n):
        if in_I[i]:
            continue
        j = s[i]
        if in_I[j]:                       # skip over the removed successor
            s2[new_id[i]] = new_id[s[j]]
            c2[new_id[i]] = c[i] + c[j]
        else:
            s2[new_id[i]] = new_id[j]
            c2[new_id[i]] = c[i]

    R2 = list_rank(s2, c2, threshold)     # recursion on |S| elements

    # Extend to all elements
    R = [0] * n
    for i in range(n):
        if in_I[i]:
            R[i] = c[i] + R2[new_id[s[i]]]
        else:
            R[i] = R2[new_id[i]]
    return R

R = list_rank(s, c, max(2, n / math.log2(n)))
assert R == list(accumulate(init[::-1]))[::-1]
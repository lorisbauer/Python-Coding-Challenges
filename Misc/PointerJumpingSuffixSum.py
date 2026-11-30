import math
from itertools import accumulate

init = [5, 2, 9, 0, 2, 1, 6, 3, 5, 8]
n = len(init)

c = init + [0]
s = list(range(1, n + 1)) + [n]

for _ in range(math.ceil(math.log2(n + 1))):
    c = [c[i] + c[s[i]] for i in range(n + 1)]
    s = [s[s[i]] for i in range(n + 1)]

c = c[:n]
print(c)

assert c == list(accumulate(init[::-1]))[::-1]
import numpy as np
import matplotlib.pyplot as plt

K, STEPS, RUNS = 10, 1000, 500

def run(eps, rng, alpha=0.1, q_init=0.0):
    q_true = rng.normal(0, 1, K)           # stationary true values
    Q = np.full(K, q_init)                 # <- optimistic start: all estimates = q_init
    rewards = np.zeros(STEPS)

    for t in range(STEPS):
        a = rng.integers(K) if rng.random() < eps else np.argmax(Q)
        R = rng.normal(q_true[a], 1)
        Q[a] += alpha * (R - Q[a])         # constant step size, as in the book
        rewards[t] = R
    return rewards

rng = np.random.default_rng(0)
configs = [
    ("optimistic greedy: Q1=5, eps=0",   dict(eps=0.0, q_init=5.0)),
    ("realistic: Q1=0, eps=0.1",         dict(eps=0.1, q_init=0.0))
]
for label, kw in configs:
    avg = np.mean([run(rng=rng, **kw) for _ in range(RUNS)], axis=0)
    plt.plot(avg, label=label)

plt.xlabel("Steps"); plt.ylabel("Average reward"); plt.legend(); plt.show()
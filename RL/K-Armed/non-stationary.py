import numpy as np
import matplotlib.pyplot as plt

K, STEPS, RUNS = 10, 5000, 300

def run(eps, rng, alpha=None):
    q_true = np.zeros(K)                       # book's setup: all values start equal
    Q = np.zeros(K)
    N = np.zeros(K)
    rewards = np.zeros(STEPS)

    for t in range(STEPS):
        a = rng.integers(K) if rng.random() < eps else np.argmax(Q)
        R = rng.normal(q_true[a], 1)

        N[a] += 1
        step = (1 / N[a]) if alpha is None else alpha
        Q[a] += step * (R - Q[a])

        q_true += rng.normal(0, 0.01, K)       # non-stationary drift
        rewards[t] = R
    return rewards

rng = np.random.default_rng(0)
for label, alpha in [("sample average", None), ("alpha = 0.1", 0.1)]:
    avg = np.mean([run(0.1, rng, alpha) for _ in range(RUNS)], axis=0)
    plt.plot(avg, label=label)

plt.legend()
plt.xlabel("Steps")
plt.ylabel("Average reward")
plt.show()
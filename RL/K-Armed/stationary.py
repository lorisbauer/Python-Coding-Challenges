import numpy as np
import matplotlib.pyplot as plt

K, STEPS, RUNS = 10, 1000, 500   # arms, time steps, bandit problems (book uses 2000)

def run(eps, rng):
    q_true = rng.normal(0, 1, K)      # true values q*(a) ~ N(0,1)
    Q = np.zeros(K)                   # estimates Q(a)
    N = np.zeros(K)                   # pull counts n(a)
    rewards = np.zeros(STEPS)

    for t in range(STEPS):
        if rng.random() < eps:
            a = rng.integers(K)       # explore: random arm
        else:
            a = np.argmax(Q)          # exploit: greedy arm

        R = rng.normal(q_true[a], 1)  # reward ~ N(q*(a), 1)

        N[a] += 1
        Q[a] += (R - Q[a]) / N[a]     # NewEst = OldEst + 1/n * (Target - OldEst)

        rewards[t] = R
    return rewards

rng = np.random.default_rng(0)
for eps in [0, 0.01, 0.1]:
    avg = np.mean([run(eps, rng) for _ in range(RUNS)], axis=0)
    plt.plot(avg, label=f"eps = {eps}")

plt.xlabel("Steps")
plt.ylabel("Average reward")
plt.legend()
plt.show()
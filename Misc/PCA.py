import numpy as np
import matplotlib.pyplot as plt

def pca(X, k):
    """X: (n_samples, n_features). Returns scores, components, mean, explained ratio."""
    mean = X.mean(axis=0)
    Xc = X - mean                                       # 1. center
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)   # 2. decompose
    components = Vt[:k]                                 # 3. top-k directions (rows)
    scores = Xc @ components.T                          # 4. project
    ratio = S**2 / np.sum(S**2)
    return scores, components, mean, ratio[:k]

def choose_k(X, n_perm=200, q=95, seed=0):
    """Parallel analysis. Returns k and the null threshold as variance ratios."""
    rng = np.random.default_rng(seed)
    def spectrum(A):
        return np.linalg.svd(A - A.mean(axis=0), compute_uv=False)**2

    real = spectrum(X)
    null = np.array([spectrum(rng.permuted(X, axis=0)) for _ in range(n_perm)])
    thresh = np.percentile(null, q, axis=0)
    above = real > thresh
    k = len(above) if above.all() else int(np.argmin(above))
    return k, thresh / real.sum()

def plot_pca(X, Z, W, mu, ratio, thresh, k):
    """3D data with axes, scree plot, scores. Expects X with 3 features."""
    fig = plt.figure(figsize=(15, 4.5))
    idx = np.arange(1, len(ratio) + 1)

    ax = fig.add_subplot(1, 3, 1, projection="3d")
    ax.scatter(*X.T, s=10, alpha=0.4)
    std = np.sqrt(ratio * X.var(axis=0, ddof=1).sum())   # std along each PC
    for i, (w, s) in enumerate(zip(W, std)):
        ax.quiver(*mu, *(2 * s * w), color=f"C{i+1}", linewidth=2, label=f"PC{i+1}")
    ax.set(title="data + principal axes (2 std)", xlabel="x1", ylabel="x2", zlabel="x3")
    ax.set_aspect("equal")
    ax.legend()

    ax = fig.add_subplot(1, 3, 2)
    ax.bar(idx, ratio, label="data")
    ax.plot(idx, thresh, "o--", color="C3", label="shuffled, 95th pct.")
    ax.set(title=f"scree plot: chosen k = {k}", xlabel="component",
           ylabel="explained variance ratio", xticks=idx)
    ax.legend()

    ax = fig.add_subplot(1, 3, 3)
    ax.scatter(Z[:, 0], Z[:, 1], s=10)
    ax.set(title="scores", xlabel="PC1", ylabel="PC2")
    ax.set_aspect("equal", adjustable="datalim")

    fig.tight_layout()
    return fig

if __name__ == "__main__":
    # Toy data: 200 samples, 3 features, mostly driven by one hidden factor t
    n = 200

    rng = np.random.default_rng(0)
    t = rng.normal(size=n)
    X = np.column_stack([
         2.0 * t + 0.3 * rng.normal(size=n),
        -1.0 * t + 0.3 * rng.normal(size=n),
         0.5 * rng.normal(size=n),                        # independent noise
    ])

    k, thresh = choose_k(X)
    Z, W, mu, ratio = pca(X, k=X.shape[1])      # keep all components for plotting
    X_rec = Z[:, :k] @ W[:k] + mu               # reconstruct with the chosen k

    print("chosen k:", k)
    print("components:\n", W[:k])
    print("explained variance ratio:", ratio)
    print("reconstruction MSE:", np.mean((X - X_rec)**2))

    plot_pca(X, Z, W, mu, ratio, thresh, k)
    plt.show()
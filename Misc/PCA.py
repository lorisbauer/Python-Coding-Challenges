import numpy as np
import matplotlib.pyplot as plt


class PCA:
    """PCA for X of shape (n_samples, n_features).

    n_components=None chooses k by parallel analysis.
    """

    def __init__(self, n_components=None, standardize=False,
                 n_perm=200, percentile=95, seed=0):
        self.n_components = n_components
        self.standardize = standardize
        self.n_perm = n_perm
        self.percentile = percentile
        self.seed = seed

        # set by fit()
        self.mean = None          # mean of each feature
        self.scale = None         # divisor of each feature
        self.components = None    # all directions, one per row
        self.variance = None      # variance along each direction
        self.ratio = None         # share of the total variance
        self.threshold = None     # parallel analysis bar, as a share
        self.k = None             # number of directions to keep

    def fit(self, X):
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or len(X) < 2:
            raise ValueError("X must be 2D with at least 2 samples")
        if not np.isfinite(X).all():
            raise ValueError("X contains NaN or inf")

        self.mean = X.mean(axis=0)
        self.scale = np.ones(X.shape[1])
        if self.standardize:
            varying = np.ptp(X, axis=0) > 0          # leave constant columns alone
            self.scale[varying] = X[:, varying].std(axis=0, ddof=1)

        X_scaled = self.preprocess(X)
        _, S, Vt = np.linalg.svd(X_scaled, full_matrices=False)

        # fix the arbitrary signs: largest entry of each direction is positive
        largest = Vt[np.arange(len(Vt)), np.abs(Vt).argmax(axis=1)]
        self.components = Vt * np.sign(largest)[:, None]

        self.variance = S**2 / (len(X) - 1)
        total = self.variance.sum()
        if total == 0:
            raise ValueError("all samples are identical")
        self.ratio = self.variance / total

        self.threshold = None
        if self.n_components is None:
            self.k, bar = self.parallel_analysis(X_scaled)
            self.threshold = bar / total
        elif 0 <= self.n_components <= len(S):
            self.k = self.n_components
        else:
            raise ValueError(f"n_components must be between 0 and {len(S)}")

    def transform(self, X, k=None):
        """Scores along the first k directions (default: self.k)."""
        if k is None:
            k = self.k
        return self.preprocess(X) @ self.components[:k].T

    def inverse_transform(self, Z):
        """Map scores back to the original feature space."""
        directions = self.components[:Z.shape[1]]
        return Z @ directions * self.scale + self.mean

    def preprocess(self, X):
        return (np.asarray(X, dtype=float) - self.mean) / self.scale

    def parallel_analysis(self, X_scaled):
        """Return k and the variance each direction has to beat."""
        rng = np.random.default_rng(self.seed)
        null = []
        for _ in range(self.n_perm):
            shuffled = rng.permuted(X_scaled, axis=0)    # each column on its own
            S = np.linalg.svd(shuffled, compute_uv=False)
            null.append(S**2 / (len(shuffled) - 1))

        bar = np.percentile(null, self.percentile, axis=0)
        above = self.variance > bar
        k = len(above) if above.all() else int(np.argmin(above))
        return k, bar

class PCAPlot:
    """Plots for a fitted PCA. Needs at least 2 features.

    The 3D panel appears only for exactly 3 features.
    """

    def __init__(self, model, X):
        self.model = model
        self.X = np.asarray(X, dtype=float)

    def draw(self):
        is_3d = self.X.shape[1] == 3
        columns = 3 if is_3d else 2
        fig = plt.figure(figsize=(5 * columns, 4.5))

        if is_3d:
            self.draw_axes_3d(fig.add_subplot(1, columns, 1, projection="3d"))

        self.draw_scree(fig.add_subplot(1, columns, columns - 1))
        self.draw_scores(fig.add_subplot(1, columns, columns))

        fig.tight_layout()

    def draw_axes_3d(self, ax):
        model = self.model
        ax.scatter(*self.X.T, s=10, alpha=0.4)
        for i in range(len(model.components)):
            std = np.sqrt(model.variance[i])
            arrow = 2 * std * model.components[i] * model.scale    # original units
            ax.quiver(*model.mean, *arrow, color=f"C{i+1}", linewidth=2,
                      label=f"PC{i+1}")
        ax.set(title="data + principal axes (2 std)",
               xlabel="x1", ylabel="x2", zlabel="x3")
        ax.set_aspect("equal")
        ax.legend()

    def draw_scree(self, ax):
        model = self.model
        index = np.arange(1, len(model.ratio) + 1)
        ax.bar(index, model.ratio, label="data")
        if model.threshold is not None:
            ax.plot(index, model.threshold, "o--", color="C3",
                    label=f"shuffled, {model.percentile}th pct.")
        ax.set(title=f"scree plot: k = {model.k}", xlabel="component",
               ylabel="explained variance ratio", xticks=index)
        ax.legend()

    def draw_scores(self, ax):
        Z = self.model.transform(self.X, k=2)
        ax.scatter(Z[:, 0], Z[:, 1], s=10)
        ax.set(title="scores", xlabel="PC1", ylabel="PC2")
        ax.set_aspect("equal", adjustable="datalim")

def make_data(n=200, loadings=(2, -1, 0), noise=(0.3, 0.3, 0.5), seed=0):
    """One hidden factor t, mixed into the features, plus independent noise."""
    rng = np.random.default_rng(seed)

    t = rng.normal(size=n)
    E = rng.normal(size=(len(noise), n)).T * noise
    return np.outer(t, loadings) + E


def main():
    X = make_data()

    model = PCA()
    model.fit(X)
    Z = model.transform(X)
    X_rec = model.inverse_transform(Z)

    print("chosen k:", model.k)
    print("components:\n", model.components[:model.k])
    print("explained variance ratio:", model.ratio)
    print("reconstruction MSE:", np.mean((X - X_rec)**2))

    plot = PCAPlot(model, X)
    plot.draw()
    plt.show()


if __name__ == "__main__":
    main()
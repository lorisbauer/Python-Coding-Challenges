import matplotlib.pyplot as plt

plt.ion()

def plot(scores: list[int], mean_scores: list[float]) -> None:
    plt.clf()
    plt.title('Training...')
    plt.xlabel('Number of Games')
    plt.ylabel('Score')
    plt.plot(scores, label='score')
    plt.plot(mean_scores, label='mean (last 50)')
    plt.ylim(bottom=0)
    plt.legend(loc='upper left')
    plt.text(len(scores) - 1, scores[-1], str(scores[-1]))
    plt.text(len(mean_scores) - 1, mean_scores[-1], f"{mean_scores[-1]:.1f}")
    plt.pause(0.001)
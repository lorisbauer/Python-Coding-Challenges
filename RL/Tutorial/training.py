import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import timedelta

from agent import Agent
from config import Params
from game import SnakeGameAI
from plot import plot
import logging
from pathlib import Path

log = logging.getLogger("agent.training")

def setup_logging(log_file: Path) -> None:
    """Send training log lines to the console and to log_file."""
    if log.handlers:  # already set up
        return

    log.setLevel(logging.INFO)
    log.propagate = False
    log_file.parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(message)s")
    for handler in (logging.StreamHandler(), logging.FileHandler(log_file, encoding="utf-8")):
        handler.setFormatter(formatter)
        log.addHandler(handler)
    log.info("Params: " + ", ".join(f"{k}={v}" for k, v in vars(Params).items() if k.isupper()))

@dataclass
class Stats:
    scores: list[int] = field(default_factory=list)
    mean_scores: list[float] = field(default_factory=list)
    record: int = 0
    best_eval: float = -1.0
    steps: int = 0
    start_time: float = field(default_factory=time.perf_counter)

    @property
    def elapsed(self) -> float:
        return time.perf_counter() - self.start_time

    def add_game(self, score: int) -> None:
        self.scores.append(score)
        self.record = max(self.record, score)
        recent = self.scores[-Params.MEAN_WINDOW:]
        self.mean_scores.append(sum(recent) / len(recent))


class TrainingSession:
    def __init__(self, game: SnakeGameAI, agent: Agent | None = None) -> None:
        self.game = game
        self.agent = agent if agent is not None else Agent()
        self.stats = Stats()  # the clock starts here

    def run(self, n_games: int) -> None:
        while self.agent.n_games < n_games:
            done, score = self.play_and_learn()
            self.stats.steps += 1
            if done:
                self.finish_game(score)

    def evaluate(self, n_games: int = Params.EVAL_GAMES) -> tuple[float, Counter[str]]:
        total = 0
        reasons: Counter[str] = Counter()
        for _ in range(n_games):
            self.game.reset()
            done, score = False, 0
            while not done:
                action = self.agent.get_action(self.game.get_state(), explore=False)
                _, done, score = self.game.play_step(action)
            total += score
            reasons[self.game.death_reason] += 1
        self.game.reset()
        return total / n_games, reasons

    def play_and_learn(self) -> tuple[bool, int]:
        """One environment step plus one learning step."""
        state_old = self.game.get_state()
        action = self.agent.get_action(state_old)
        reward, done, score = self.game.play_step(action)
        self.agent.remember(state_old, action, reward, self.game.get_state(), done)
        self.agent.train_step()
        return done, score

    def finish_game(self, score: int) -> None:
        reason = self.game.death_reason  # read before reset()
        self.game.reset()
        self.agent.n_games += 1
        self.stats.add_game(score)

        s = self.stats
        log.info(f"Game {self.agent.n_games} | Score: {score} | Record: {s.record} | "
                 f"Death: {reason} | Eps: {self.agent.epsilon:.3f} | "
                 f"{s.steps / s.elapsed:.0f} steps/s | "
                 f"Time Passed: {timedelta(seconds=int(s.elapsed))}")

        if self.agent.n_games % Params.EVAL_EVERY == 0:
            self.evaluate_and_checkpoint()

        plot(s.scores, s.mean_scores)

    def evaluate_and_checkpoint(self) -> None:
        eval_score, reasons = self.evaluate()
        if eval_score > self.stats.best_eval:
            self.stats.best_eval = eval_score
            self.agent.model.save("best.pth")

        log.info(f"\tGreedy Eval: {eval_score:.1f} | Best: {self.stats.best_eval:.1f} "
                 f"| Deaths: {dict(reasons)}")

def watch(game: SnakeGameAI, agent: Agent) -> None:
    game.reset()
    while True:  # closing the window exits via sys.exit() in play_step
        _, done, score = game.play_step(agent.get_action(game.get_state(), explore=False))
        if done:
            print(f"Score: {score}")
            game.reset()
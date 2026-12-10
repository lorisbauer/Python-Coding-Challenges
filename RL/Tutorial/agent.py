import torch
import random
import numpy as np
import time
from datetime import timedelta
from game import SnakeGameAI
from model import LinearQNet, QTrainer
from plot import plot

Transition = tuple[np.ndarray, list[int], float, np.ndarray, bool]

class Params:
    MAX_MEMORY = 100_000
    BATCH_SIZE = 1024
    LR = 0.001
    GAMMA = 0.9
    INPUT_SIZE = 11
    HIDDEN_SIZE = 256
    OUTPUT_SIZE = 3

class ReplayBuffer:
    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.buffer: list[Transition] = []
        self.pos = 0  # next slot to write

    def push(self, transition: Transition) -> None:
        if len(self.buffer) < self.capacity:
            self.buffer.append(transition)
        else:
            self.buffer[self.pos] = transition  # overwrite the oldest
        self.pos = (self.pos + 1) % self.capacity

    def sample(self, batch_size: int) -> list[Transition]:
        return random.sample(self.buffer, min(len(self.buffer), batch_size))

    def __len__(self) -> int:
        return len(self.buffer)

class Agent:
    def __init__(self):
        self.n_games: int = 0
        self.epsilon: float = 0 #randomness
        self.memory: ReplayBuffer = ReplayBuffer(Params.MAX_MEMORY)
        self.model: LinearQNet = LinearQNet(Params.INPUT_SIZE, Params.HIDDEN_SIZE, Params.OUTPUT_SIZE)
        self.trainer: QTrainer = QTrainer(self.model, Params.LR, Params.GAMMA)

    def remember(self, state: np.ndarray, action: list[int], reward: float, next_state: np.ndarray, done: bool) -> None:
        self.memory.push((state, action, reward, next_state, done))

    def train_long_memory(self) -> None:
        if not self.memory:  # works through __len__
            return

        mini_sample = self.memory.sample(Params.BATCH_SIZE)
        states, actions, rewards, next_states, done_states = zip(*mini_sample)
        self.trainer.train_step(states, actions, rewards, next_states, done_states)

    def train_short_memory(self, state: np.ndarray, action: list[int], reward: float, next_state: np.ndarray, done: bool) -> None:
        self.trainer.train_step(state, action, reward, next_state, done)

    def get_action(self, state: np.ndarray, explore: bool = True) -> list[int]:
        self.epsilon = 80 - self.n_games
        if explore and random.randint(0, 200) < self.epsilon:
            move = random.randint(0, 2)
        else:
            with torch.no_grad():
                prediction = self.model(torch.tensor(state, dtype=torch.float))
            move = int(torch.argmax(prediction).item())

        final_move = [0, 0, 0]
        final_move[move] = 1
        return final_move

def train(game: SnakeGameAI, n_games: int = 200) -> Agent:
    plot_scores: list[int] = []
    plot_mean_scores: list[float] = []
    total_score: float = 0
    record: int = 0

    agent = Agent()

    start_time = time.perf_counter()
    while agent.n_games < n_games:
        state_old = game.get_state()

        final_move = agent.get_action(state_old)
        reward, done, score = game.play_step(final_move)
        state_new = game.get_state()

        agent.train_short_memory(state_old, final_move, reward, state_new, done)
        agent.remember(state_old, final_move, reward, state_new, done)

        if done:
            game.reset()
            agent.n_games += 1
            agent.train_long_memory()

            record = max(record, score)
            total_score += score
            plot_scores.append(score)
            plot_mean_scores.append(total_score / agent.n_games)

            time_passed = timedelta(seconds=int(time.perf_counter() - start_time))
            print(f"Game {agent.n_games} | Score: {score} | Record: {record} | Time Passed: {time_passed}")
            plot(plot_scores, plot_mean_scores)

    return agent


def watch(game: SnakeGameAI, agent: Agent) -> None:
    game.reset()
    while True:  # closing the window exits via sys.exit() in play_step
        _, done, score = game.play_step(agent.get_action(game.get_state(), explore=False))
        if done:
            print(f"Score: {score}")
            game.reset()


if __name__ == '__main__':
    game = SnakeGameAI(render=False)
    agent = train(game, n_games=200)
    agent.model.save()

    game.render = True
    watch(game, agent)

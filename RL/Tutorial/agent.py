import random

import numpy as np
import torch

from config import Params
from model import LinearQNet, QTrainer
from replay import ReplayBuffer


class Agent:
    def __init__(self) -> None:
        self.n_games: int = 0
        self.epsilon: float = Params.EPS_START
        self.memory = ReplayBuffer(Params.MAX_MEMORY)
        self.model = LinearQNet(Params.INPUT_SIZE, Params.HIDDEN_SIZE, Params.OUTPUT_SIZE)
        self.trainer = QTrainer(self.model)

    def remember(self, state: np.ndarray, action: list[int], reward: float,
                 next_state: np.ndarray, done: bool) -> None:
        self.memory.push((state, action, reward, next_state, done))

    def train_step(self) -> None:
        if len(self.memory) < Params.WARMUP:
            return
        batch = self.memory.sample(Params.BATCH_SIZE)
        self.trainer.train_step(*zip(*batch))

    def get_action(self, state: np.ndarray, explore: bool = True) -> list[int]:
        self.epsilon = max(Params.EPS_END, Params.EPS_START * Params.EPS_DECAY ** self.n_games)
        if explore and random.random() < self.epsilon:
            move = random.randint(0, 2)
        else:
            with torch.no_grad():
                prediction = self.model(torch.tensor(state, dtype=torch.float))
            move = int(torch.argmax(prediction).item())

        final_move = [0, 0, 0]
        final_move[move] = 1
        return final_move
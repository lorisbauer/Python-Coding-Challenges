import torch
import torch.nn as nn
import torch.nn.functional as F
from torch import Tensor
import torch.optim as optim
import numpy as np
from numpy.typing import ArrayLike
from pathlib import Path


class LinearQNet(nn.Module):
    def __init__(self, input_size: int, hidden_size: int, output_size: int):
        super(LinearQNet, self).__init__()
        self.linearFirst = nn.Linear(input_size, hidden_size)
        self.linearSecond = nn.Linear(hidden_size, output_size)

    def forward(self, x: Tensor) -> Tensor:
        x = F.relu(self.linearFirst(x))
        x = self.linearSecond(x)
        return x

    def save(self, file_name: str = "model.pth") -> None:
        folder = Path("model")
        folder.mkdir(exist_ok=True)
        torch.save(self.state_dict(), folder / file_name)

class QTrainer:
    def __init__(self, model: LinearQNet, lr: float, gamma: float):
        self.model = model
        self.lr = lr
        self.gamma = gamma
        self.optimizer = optim.Adam(self.model.parameters(), lr=lr)
        self.criterion = nn.MSELoss()

    def train_step(self, state: ArrayLike, action: ArrayLike, reward: ArrayLike,
                   next_state: ArrayLike, done: ArrayLike) -> None:
        states = torch.as_tensor(np.asarray(state), dtype=torch.float32)
        next_states = torch.as_tensor(np.asarray(next_state), dtype=torch.float32)
        actions = torch.as_tensor(np.asarray(action), dtype=torch.long)
        rewards = torch.as_tensor(np.asarray(reward), dtype=torch.float32)
        dones = torch.as_tensor(np.asarray(done), dtype=torch.bool)

        if states.ndim == 1:  # single sample -> batch of 1
            states, next_states, actions = states.unsqueeze(0), next_states.unsqueeze(0), actions.unsqueeze(0)
            rewards, dones = rewards.unsqueeze(0), dones.unsqueeze(0)

        prediction = self.model(states)

        with torch.no_grad():
            next_q = self.model(next_states).max(dim=1).values
            q_new = rewards + self.gamma * next_q * (~dones)

        target = prediction.detach().clone()
        target[torch.arange(len(states)), actions.argmax(dim=1)] = q_new

        self.optimizer.zero_grad()
        loss = self.criterion(target, prediction)
        loss.backward()
        self.optimizer.step()
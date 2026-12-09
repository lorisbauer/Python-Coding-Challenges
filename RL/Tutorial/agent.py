import torch
import random
import numpy as np
from collections import deque
from game import SnakeGameAI, Direction, Point

class Params:
    MAX_MEMORY = 100_000
    BATCH_SIZE = 1000
    LR = 0.001

class Agent:
    def __init__(self):
        pass

    def get_state(self, game: SnakeGameAI):
        pass

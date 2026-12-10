import sys
from typing import NamedTuple
import pygame
import random
from enum import Enum
import numpy as np

pygame.init()
font = pygame.font.Font('arial.ttf', 25)

class Direction(Enum):
    RIGHT = 1
    LEFT = 2
    UP = 3
    DOWN = 4

class Point(NamedTuple):
    x: int
    y: int

class Constants:
    WHITE = (255, 255, 255)
    RED = (200, 0, 0)
    BLUE1 = (0, 0, 255)
    BLUE2 = (0, 100, 255)
    BLACK = (0, 0, 0)

    BLOCK_SIZE = 20
    SPEED = 40

    REWARD_FOOD = 10
    REWARD_DEATH = -10
    REWARD_STEP = 0

    CLOCK_WISE = (Direction.RIGHT, Direction.DOWN, Direction.LEFT, Direction.UP)
    OFFSETS = {
        Direction.RIGHT: (1, 0),
        Direction.LEFT: (-1, 0),
        Direction.DOWN: (0, 1),
        Direction.UP: (0, -1),
    }

class SnakeGameAI:
    def __init__(self, w: int = 640, h: int = 480):
        self.food: Point
        self.snake: list[Point]
        self.score: int
        self.head: Point
        self.direction: Direction
        self.w: int = w
        self.h: int = h
        self.frame_iteration: int

        self.display = pygame.display.set_mode((self.w, self.h))
        self.clock = pygame.time.Clock()
        pygame.display.set_caption('Snake')

        self.reset()

    def place_food(self) -> None:
        max_x = (self.w - Constants.BLOCK_SIZE) // Constants.BLOCK_SIZE
        max_y = (self.h - Constants.BLOCK_SIZE) // Constants.BLOCK_SIZE
        while True:
            self.food = Point(random.randint(0, max_x) * Constants.BLOCK_SIZE,
                              random.randint(0, max_y) * Constants.BLOCK_SIZE)
            if self.food not in self.snake:
                return

    def play_step(self, action: list[int]) -> tuple[int, bool, int]:
        self.frame_iteration += 1
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        self.move(action)
        self.snake.insert(0, self.head)

        if self.is_collision() or self.frame_iteration > 100 * len(self.snake):
            return self.compute_reward(True, False), True, self.score

        ate_food = self.head == self.food
        if ate_food:
            self.score += 1
            self.place_food()
        else:
            self.snake.pop()

        self.update_ui()
        self.clock.tick(Constants.SPEED)
        return self.compute_reward(False, ate_food), False, self.score

    def is_collision(self, pt: Point | None = None) -> bool:
        if pt is None:
            pt = self.head

        out_of_bounds = not (0 <= pt.x <= self.w - Constants.BLOCK_SIZE
                             and 0 <= pt.y <= self.h - Constants.BLOCK_SIZE)
        return out_of_bounds or pt in self.snake[1:]

    @staticmethod
    def compute_reward(game_over: bool, ate_food: bool) -> int:
        if game_over:
            return Constants.REWARD_DEATH
        if ate_food:
            return Constants.REWARD_FOOD
        return Constants.REWARD_STEP

    def update_ui(self) -> None:
        self.display.fill(Constants.BLACK)

        for pt in self.snake:
            pygame.draw.rect(self.display,
                             Constants.BLUE1, pygame.Rect(pt.x, pt.y, Constants.BLOCK_SIZE, Constants.BLOCK_SIZE))
            pygame.draw.rect(self.display,
                             Constants.BLUE2, pygame.Rect(pt.x + 4, pt.y + 4, 12, 12))

        pygame.draw.rect(self.display,
                         Constants.RED, pygame.Rect(self.food.x, self.food.y, Constants.BLOCK_SIZE, Constants.BLOCK_SIZE))

        text = font.render("Score: " + str(self.score), True, Constants.WHITE)
        self.display.blit(text, [0, 0])
        pygame.display.flip()

    def move(self, action: list[int]) -> None:
        turn = 0
        if np.array_equal(action, [0, 1, 0]):  # right turn
            turn = 1
        elif np.array_equal(action, [0, 0, 1]):  # left turn
            turn = -1

        idx = Constants.CLOCK_WISE.index(self.direction)
        self.direction = Constants.CLOCK_WISE[(idx + turn) % 4]

        dx, dy = Constants.OFFSETS[self.direction]
        self.head = Point(self.head.x + dx * Constants.BLOCK_SIZE,
                          self.head.y + dy * Constants.BLOCK_SIZE)
    
    def reset(self) -> None:
        self.direction = Direction.RIGHT

        self.head = Point(self.w // 2, self.h // 2)
        self.snake = [self.head,
                      Point(self.head.x - Constants.BLOCK_SIZE, self.head.y),
                      Point(self.head.x - (2 * Constants.BLOCK_SIZE), self.head.y)]

        self.score = 0
        self.frame_iteration = 0
        self.place_food()

    def get_state(self) -> np.ndarray:
        head = self.snake[0]
        point_l = Point(head.x - Constants.BLOCK_SIZE, head.y)
        point_r = Point(head.x + Constants.BLOCK_SIZE, head.y)
        point_u = Point(head.x, head.y - Constants.BLOCK_SIZE)
        point_d = Point(head.x, head.y + Constants.BLOCK_SIZE)

        dir_l = self.direction == Direction.LEFT
        dir_r = self.direction == Direction.RIGHT
        dir_u = self.direction == Direction.UP
        dir_d = self.direction == Direction.DOWN

        state = [
            # Danger straight
            (dir_r and self.is_collision(point_r)) or
            (dir_l and self.is_collision(point_l)) or
            (dir_u and self.is_collision(point_u)) or
            (dir_d and self.is_collision(point_d)),

            # Danger right
            (dir_u and self.is_collision(point_r)) or
            (dir_d and self.is_collision(point_l)) or
            (dir_l and self.is_collision(point_u)) or
            (dir_r and self.is_collision(point_d)),

            # Danger left
            (dir_d and self.is_collision(point_r)) or
            (dir_u and self.is_collision(point_l)) or
            (dir_r and self.is_collision(point_u)) or
            (dir_l and self.is_collision(point_d)),

            # Move direction
            dir_l,
            dir_r,
            dir_u,
            dir_d,

            # Food location
            self.food.x < self.head.x,  # food left
            self.food.x > self.head.x,  # food right
            self.food.y < self.head.y,  # food up
            self.food.y > self.head.y   # food down
        ]
        return np.array(state, dtype=int)
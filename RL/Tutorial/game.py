import sys
import random
from collections import deque
from enum import IntEnum
from typing import NamedTuple

import numpy as np
import pygame

pygame.init()
font = pygame.font.SysFont('arial', 25)


class Direction(IntEnum):
    """Values are positions in clockwise order, so a turn is (d + turn) % 4."""
    RIGHT = 0
    DOWN = 1
    LEFT = 2
    UP = 3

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
    RENDER_FPS = 40     # constant speed while rendering; headless is uncapped
    EVENT_EVERY = 32    # headless: poll window events every N steps

    REWARD_FOOD = 10
    REWARD_DEATH = -10
    REWARD_STEP = 0
    REWARD_PROGRESS = 0.1

    # (dx, dy) in blocks, indexed by Direction value (clockwise order)
    OFFSETS = ((1, 0), (0, 1), (-1, 0), (0, -1))


class SnakeGameAI:
    def __init__(self, w: int = 640, h: int = 480, render: bool = True) -> None:
        self.render: bool = render
        self.w: int = w
        self.h: int = h
        self.max_x: int = w - Constants.BLOCK_SIZE
        self.max_y: int = h - Constants.BLOCK_SIZE
        # pixel deltas per direction, precomputed once
        self.deltas: tuple[tuple[int, int], ...] = tuple(
            (dx * Constants.BLOCK_SIZE, dy * Constants.BLOCK_SIZE) for dx, dy in Constants.OFFSETS)
        self.step_count: int = 0

        self.food: Point
        self.snake: deque[Point]
        self.occupied: set[Point]   # same cells as snake, for O(1) lookup
        self.score: int
        self.head: Point
        self.direction: int
        self.frames_since_food: int
        self.death_reason: str

        self.display = pygame.display.set_mode((self.w, self.h))
        self.clock = pygame.time.Clock()
        pygame.display.set_caption('Snake')

        self.reset()

    def place_food(self) -> None:
        max_col = self.max_x // Constants.BLOCK_SIZE
        max_row = self.max_y // Constants.BLOCK_SIZE
        while True:
            self.food = Point(random.randint(0, max_col) * Constants.BLOCK_SIZE,
                              random.randint(0, max_row) * Constants.BLOCK_SIZE)
            if self.food not in self.occupied:
                return

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                self.render = not self.render

    def play_step(self, action: list[int]) -> tuple[float, bool, int]:
        self.frames_since_food += 1
        self.step_count += 1
        if self.render or self.step_count % Constants.EVENT_EVERY == 0:
            self.handle_events()

        dist_before = self.food_distance()
        self.move(action)
        head = self.head

        collided = self.is_collision(head)  # checked before the new head is added
        self.snake.appendleft(head)
        self.occupied.add(head)

        starved = self.frames_since_food > 100 + 5 * len(self.snake)  # tunable
        if collided or starved:
            self.death_reason = self.find_death_reason(head, collided)
            return self.compute_reward(True, False), True, self.score

        ate_food = head == self.food
        if ate_food:
            self.frames_since_food = 0
            self.score += 1
            self.place_food()
        else:
            self.occupied.discard(self.snake.pop())

        if self.render:
            self.update_ui()
            self.clock.tick(Constants.RENDER_FPS)

        progress = 0 if ate_food else dist_before - self.food_distance()
        return self.compute_reward(False, ate_food, progress), False, self.score

    def find_death_reason(self, head: Point, collided: bool) -> str:
        if not collided:
            return "starved"
        if not (0 <= head.x <= self.max_x and 0 <= head.y <= self.max_y):
            return "wall"
        return "body"

    def is_collision(self, pt: Point) -> bool:
        return not (0 <= pt.x <= self.max_x and 0 <= pt.y <= self.max_y) or pt in self.occupied

    @staticmethod
    def compute_reward(game_over: bool, ate_food: bool, progress: int = 0) -> float:
        if game_over:
            return Constants.REWARD_DEATH
        if ate_food:
            return Constants.REWARD_FOOD
        return Constants.REWARD_STEP + Constants.REWARD_PROGRESS * progress

    def update_ui(self) -> None:
        self.display.fill(Constants.BLACK)

        for pt in self.snake:
            pygame.draw.rect(self.display, Constants.BLUE1,
                             pygame.Rect(pt.x, pt.y, Constants.BLOCK_SIZE, Constants.BLOCK_SIZE))
            pygame.draw.rect(self.display, Constants.BLUE2,
                             pygame.Rect(pt.x + 4, pt.y + 4, 12, 12))

        pygame.draw.rect(self.display, Constants.RED,
                         pygame.Rect(self.food.x, self.food.y, Constants.BLOCK_SIZE, Constants.BLOCK_SIZE))

        text = font.render("Score: " + str(self.score), True, Constants.WHITE)
        self.display.blit(text, [0, 0])
        pygame.display.flip()

    def move(self, action: list[int]) -> None:
        turn = action[1] - action[2]  # [1,0,0] straight, [0,1,0] right (+1), [0,0,1] left (-1)
        self.direction = (self.direction + turn) % 4
        dx, dy = self.deltas[self.direction]
        self.head = Point(self.head.x + dx, self.head.y + dy)

    def room_ratio(self, start: Point) -> float:
        if self.is_collision(start):
            return 0.0
        need = len(self.snake)
        seen = {start}
        queue = deque([start])
        while queue and len(seen) < need:
            x, y = queue.popleft()
            for dx, dy in self.deltas:
                n = Point(x + dx, y + dy)
                if n not in seen and not self.is_collision(n):
                    seen.add(n)
                    queue.append(n)
        return min(len(seen), need) / need

    def reset(self) -> None:
        self.direction = Direction.RIGHT

        self.head = Point(self.w // 2, self.h // 2)
        block = Constants.BLOCK_SIZE
        self.snake = deque([self.head,
                            Point(self.head.x - block, self.head.y),
                            Point(self.head.x - 2 * block, self.head.y)])
        self.occupied = set(self.snake)

        self.score = 0
        self.frames_since_food = 0
        self.place_food()

    def get_state(self) -> np.ndarray:
        d = self.direction
        head = self.head

        def cell(turn: int) -> Point:
            dx, dy = self.deltas[(d + turn) % 4]
            return Point(head.x + dx, head.y + dy)

        ahead, right, left = cell(0), cell(1), cell(-1)
        state = [
            self.is_collision(ahead), self.is_collision(right), self.is_collision(left),
            d == Direction.LEFT,
            d == Direction.RIGHT,
            d == Direction.UP,
            d == Direction.DOWN,
            self.food.x < head.x,
            self.food.x > head.x,
            self.food.y < head.y,
            self.food.y > head.y,
            self.room_ratio(ahead), self.room_ratio(right), self.room_ratio(left),
        ]
        return np.array(state, dtype=np.float32)

    def food_distance(self) -> int:
        return (abs(self.food.x - self.head.x) + abs(self.food.y - self.head.y)) // Constants.BLOCK_SIZE
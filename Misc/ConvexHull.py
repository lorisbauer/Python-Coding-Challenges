from itertools import chain
import pygame as p
import pygame.gfxdraw as gfx
import random
from typing import NamedTuple
p.init()

class Constants:
    WIDTH = 800
    HEIGHT = 800
    FPS = 60
    BG = (221, 225, 232)
    RING = (242, 244, 248)  # white-ish ring around dots (new)
    TEXT = (45, 52, 68)
    POINT = (86, 96, 118)
    HULL_POINT = (220, 72, 72)
    LOWER = (42, 100, 216)
    UPPER = (226, 130, 20)
    HULL_FILL = (60, 80, 200, 34)
    SHADOW = (20, 24, 40, 60)
    PANEL = (244, 246, 250, 205)  # (new)
    PANEL_EDGE = (176, 183, 198, 255)  # (new)
    RADIUS = 7

class Point(NamedTuple):
    x: int
    y: int

class ConvexHull:
    def __init__(self):
        self.pts: list[Point] = list()
        self.hull: list[Point] = list()
        self.lower: list[Point] = list()
        self.upper: list[Point] = list()

    @staticmethod
    def cross(a: Point, b: Point, c: Point) -> int:
        return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)

    def add_point(self, position: tuple[int, int]) -> None:
        self.hull.clear()
        self.lower.clear()
        self.upper.clear()
        self.pts.append(Point(*position))

    def add_random(self, n: int, margin: int = 60, avoid: p.Rect | None = None) -> None:
        added = 0
        while added < n:
            pos = (random.randint(margin, Constants.WIDTH - margin),
                   random.randint(margin, Constants.HEIGHT - margin))
            if avoid is not None and avoid.collidepoint(pos):
                continue  # resample instead of adding
            self.add_point(pos)
            added += 1

    def prepare_points(self) -> None:
        self.pts = sorted(set(self.pts))

    def lower_hull(self) -> list[Point]:
        L: list[Point] = []
        for pt in self.pts:
            while len(L) >= 2 and ConvexHull.cross(L[-2], L[-1], pt) <= 0:
                L.pop(-1)
            L.append(pt)
        return L

    def upper_hull(self) -> list[Point]:
        U: list[Point] = []
        for pt in self.pts[::-1]:
            while len(U) >= 2 and ConvexHull.cross(U[-2], U[-1], pt) <= 0:
                U.pop(-1)
            U.append(pt)
        return U

    def combine_hull(self) -> None:
        self.lower = self.lower_hull()
        self.upper = self.upper_hull()
        self.hull = list(chain(self.lower[:-1], self.upper[:-1]))

    def generate(self) -> None:
        self.prepare_points()
        if len(self.pts) < 3:
            return
        self.combine_hull()

    def get_points(self) -> list[Point]:
        return self.pts

    def get_hull(self) -> list[Point]:
        return self.hull

    def clear(self) -> None:
        self.pts.clear()
        self.hull.clear()
        self.lower.clear()
        self.upper.clear()

class Display:
    def __init__(self):
        self.running = True
        self.font = p.font.SysFont("consolas", 18)
        self.screen = p.display.set_mode((Constants.WIDTH, Constants.HEIGHT))
        self.overlay = p.Surface((Constants.WIDTH, Constants.HEIGHT), p.SRCALPHA)
        p.display.set_caption("Convex Hull")

        self.chain_cache: dict = {}
        self.hud_rect = p.Rect(0, 0, 0, 0)

        self.convex_hull = ConvexHull()

    def draw_dot(self, pos: Point, r: int, color) -> None:
        x, y = pos
        ring = r + 2
        gfx.filled_circle(self.screen, x + 1, y + 2, ring, Constants.SHADOW)  # shadow
        gfx.filled_circle(self.screen, x, y, ring, Constants.RING)  # ring
        gfx.aacircle(self.screen, x, y, ring, Constants.RING)
        gfx.filled_circle(self.screen, x, y, r, color)  # fill
        gfx.aacircle(self.screen, x, y, r, color)

    def draw_fill(self) -> None:
        hull = self.convex_hull.get_hull()
        if len(hull) >= 3:
            self.overlay.fill((0, 0, 0, 0))
            p.draw.polygon(self.overlay, Constants.HULL_FILL, hull)
            self.screen.blit(self.overlay, (0, 0))

    def draw_chain(self, chain: list[Point], color, width: int = 4, ss: int = 3) -> None:
        if len(chain) < 2:
            return

        key = (tuple(chain), color)
        if key not in self.chain_cache:
            if len(self.chain_cache) > 8:
                self.chain_cache.clear()

            pad = width + 2
            xs = [pt.x for pt in chain]
            ys = [pt.y for pt in chain]
            x0, y0 = min(xs) - pad, min(ys) - pad
            w, h = max(xs) + pad - x0, max(ys) + pad - y0

            big = p.Surface((w * ss, h * ss), p.SRCALPHA)
            big.fill((*color, 0))
            pts = [((x - x0) * ss, (y - y0) * ss) for x, y in chain]
            p.draw.lines(big, color, False, pts, width * ss)

            for pt in pts:
                p.draw.circle(big, color, pt, width * ss // 2)

            self.chain_cache[key] = (p.transform.smoothscale(big, (w, h)), x0, y0)

        surf, x0, y0 = self.chain_cache[key]
        self.screen.blit(surf, (x0, y0))

    def draw_points(self) -> None:
        on_hull = set(self.convex_hull.get_hull())
        for pt in self.convex_hull.get_points():
            if pt not in on_hull:
                self.draw_dot(pt, Constants.RADIUS, Constants.POINT)
        for pt in on_hull:
            self.draw_dot(pt, Constants.RADIUS + 2, Constants.HULL_POINT)

    def draw_hud(self) -> None:
        n = len(self.convex_hull.get_points())
        h = len(self.convex_hull.get_hull())
        lines = [f"points: {n}   hull vertices: {h}",
                 "click: add   SPACE: hull   R: 20 random   C: clear"]
        surfs = [self.font.render(t, True, Constants.TEXT) for t in lines]

        pad, gap = 10, 4
        w = max(s.get_width() for s in surfs) + 2 * pad
        height = sum(s.get_height() for s in surfs) + gap * (len(surfs) - 1) + 2 * pad

        panel = p.Surface((w, height), p.SRCALPHA)
        p.draw.rect(panel, Constants.PANEL, panel.get_rect(), border_radius=10)
        p.draw.rect(panel, Constants.PANEL_EDGE, panel.get_rect(), 1, border_radius=10)
        self.screen.blit(panel, (10, 10))

        y = 10 + pad
        for s in surfs:
            self.screen.blit(s, (10 + pad, y))
            y += s.get_height() + gap

        self.hud_rect = p.Rect(10, 10, w, height)

    def avoid_hud_rect(self) -> p.Rect:
        return self.hud_rect.inflate(2 * Constants.RADIUS, 2 * Constants.RADIUS)

    def draw(self) -> None:
        self.screen.fill(Constants.BG)
        self.draw_fill()
        self.draw_chain(self.convex_hull.lower, Constants.LOWER)
        self.draw_chain(self.convex_hull.upper, Constants.UPPER)
        self.draw_points()
        self.draw_hud()
        p.display.update()

    def main(self) -> None:
        clock = p.time.Clock()
        while self.running:
            clock.tick(Constants.FPS)
            for event in p.event.get():
                if event.type == p.QUIT:
                    self.running = False
                if event.type == p.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        pos = event.pos
                        if not self.avoid_hud_rect().collidepoint(pos):
                            self.convex_hull.add_point(pos)
                if event.type == p.KEYDOWN:
                    if event.key == p.K_SPACE:
                        self.convex_hull.generate()
                    if event.key == p.K_c:
                        self.convex_hull.clear()
                    if event.key == p.K_r:
                        self.convex_hull.add_random(20, avoid=self.avoid_hud_rect())
            self.draw()

if __name__ == "__main__":
    display = Display()
    display.main()

from pathlib import Path
from game import SnakeGameAI
from datetime import datetime
from training import TrainingSession, watch, setup_logging

def main() -> None:
    setup_logging(Path("logs") / f"train_{datetime.now():%Y%m%d_%H%M%S}.log")
    game = SnakeGameAI(render=False)
    session = TrainingSession(game)
    session.run(n_games=750)
    session.agent.model.save()  # last model

    if (Path("model") / "best.pth").exists():
        session.agent.model.load("best.pth")  # watch the best checkpoint instead

    game.render = True
    watch(game, session.agent)

if __name__ == '__main__':
    main()
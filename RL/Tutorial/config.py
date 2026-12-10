class Params:
    MAX_MEMORY = 100_000
    BATCH_SIZE = 64
    WARMUP = 1_000
    LR = 0.001
    GAMMA = 0.95
    EPS_START = 1.0
    EPS_END = 0.01      # floor: lets a looping policy escape
    EPS_DECAY = 0.97    # per game
    TARGET_SYNC = 500   # training steps
    INPUT_SIZE = 14
    HIDDEN_SIZE = 256
    OUTPUT_SIZE = 3
    MEAN_WINDOW = 50
    EVAL_EVERY = 50
    EVAL_GAMES = 20

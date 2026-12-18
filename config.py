"""Water Guard demonstration settings. These are synthetic assumptions."""

from datetime import datetime

FLAT_IDS = ("A101", "A102", "A103", "A104", "A105")
DAILY_LIMIT_L = 500.0
REFRESH_SECONDS = 2
SIMULATED_MINUTES = 2
IMBALANCE_TOLERANCE_LPM = 2.0
LOW_PRESSURE_BAR = 2.0
PERSISTENCE_READINGS = 3
MAX_HISTORY_BATCHES = 500
MAX_HISTORY_ALERTS = 100
PEAK_WINDOW_MINUTES = 30

# Offline examples and repeatable tests only. Live sessions read the IST clock.
SIMULATION_SEED = 42
SIMULATION_START = datetime(2026, 1, 1, 7, 0)
OVERUSE_FLAT = "A103"

# Separate randomness for generating data and fitting the forest.
TRAINING_SEED = 101
TEST_SEED = 202
FOREST_SEED = 303
TRAINING_DAYS = 7
FOREST_CONTAMINATION = 0.01

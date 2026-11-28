"""USB presence forecasts at a fixed horizon, separate from historical models."""
from forecasting import BinaryForecast


class Learner(BinaryForecast):
    def __init__(self, db, legacy_scheduler=False):
        # Retain the argument for existing callers. Scheduling belongs to the
        # bounded observation policy and is never selected by this predictor.
        super().__init__(db, 'presence')

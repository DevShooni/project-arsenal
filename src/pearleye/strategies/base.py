"""Strategy protocol and base class for Pearleye portfolio sleeves."""

from abc import ABC, abstractmethod
from typing import List

from pearleye.domain.models import MarketSnapshot, SleeveDefinition, TargetAllocation


class BaseStrategy(ABC):
    """Contract every Pearleye strategy sleeve implements."""

    definition: SleeveDefinition

    @abstractmethod
    def generate_targets(
        self, snapshot: MarketSnapshot, allocated_capital: float
    ) -> List[TargetAllocation]:
        """Return desired fractional weights (relative to sleeve capital) for this tick."""

"""
src/catalyst_monitor.py

Hard catalyst monitoring utilities for Hedge Engine.

Catalysts are defined before entry as required confirmation signals and
failure signals. Runtime evaluation is deterministic: catalyst failure gates
produce exit/reduce actions before any conviction or longer-duration thesis can
reinterpret the trade.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Mapping


SignalCondition = Callable[[Any], bool]


class CatalystState(Enum):
    CONFIRMED = "CONFIRMED"
    INTACT = "INTACT"
    DEGRADED = "DEGRADED"
    FAILED = "FAILED"


class CatalystAction(Enum):
    HOLD_OR_ADD = "HOLD_OR_ADD"
    HOLD = "HOLD"
    REDUCE = "REDUCE"
    EXIT_CATALYST_EXPOSURE = "EXIT_CATALYST_EXPOSURE"


@dataclass(frozen=True)
class Catalyst:
    name: str
    required_signals: Mapping[str, SignalCondition]
    failure_signals: Mapping[str, SignalCondition]


@dataclass(frozen=True)
class MarketObservation:
    signals: Mapping[str, Any]


@dataclass(frozen=True)
class CatalystEvaluation:
    catalyst: str
    state: CatalystState
    action: CatalystAction
    failures: List[str]
    confirmations: List[str]
    missing_required: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "catalyst": self.catalyst,
            "state": self.state.value,
            "action": self.action.value,
            "failures": list(self.failures),
            "confirmations": list(self.confirmations),
            "missing_required": list(self.missing_required),
        }


class CatalystMonitor:
    def evaluate(self, catalyst: Catalyst, market: MarketObservation) -> CatalystEvaluation:
        failures = []
        confirmations = []
        missing_required = []

        for signal, condition in catalyst.failure_signals.items():
            value = market.signals.get(signal)
            if value is not None and condition(value):
                failures.append(signal)

        for signal, condition in catalyst.required_signals.items():
            value = market.signals.get(signal)
            if value is None:
                missing_required.append(signal)
            elif condition(value):
                confirmations.append(signal)

        if len(failures) >= 2:
            return CatalystEvaluation(
                catalyst=catalyst.name,
                state=CatalystState.FAILED,
                action=CatalystAction.EXIT_CATALYST_EXPOSURE,
                failures=failures,
                confirmations=confirmations,
                missing_required=missing_required,
            )

        if failures:
            return CatalystEvaluation(
                catalyst=catalyst.name,
                state=CatalystState.DEGRADED,
                action=CatalystAction.REDUCE,
                failures=failures,
                confirmations=confirmations,
                missing_required=missing_required,
            )

        if len(confirmations) == len(catalyst.required_signals):
            return CatalystEvaluation(
                catalyst=catalyst.name,
                state=CatalystState.CONFIRMED,
                action=CatalystAction.HOLD_OR_ADD,
                failures=failures,
                confirmations=confirmations,
                missing_required=missing_required,
            )

        return CatalystEvaluation(
            catalyst=catalyst.name,
            state=CatalystState.INTACT,
            action=CatalystAction.HOLD,
            failures=failures,
            confirmations=confirmations,
            missing_required=missing_required,
        )


def warsh_ai_duration_expansion_catalyst() -> Catalyst:
    return Catalyst(
        name="Warsh / AI Duration Expansion",
        required_signals={
            "warsh_policy": lambda value: value in ("dovish", "neutral"),
            "two_year_yield_change_bp": lambda value: value <= 2,
            "qqq_relative_strength": lambda value: value >= 0,
        },
        failure_signals={
            "warsh_policy": lambda value: value == "hawkish",
            "two_year_yield_change_bp": lambda value: value >= 5,
            "second_order_vs_qqq": lambda value: value <= -1.0,
        },
    )
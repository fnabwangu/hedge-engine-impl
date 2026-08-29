from src.catalyst_monitor import (
    Catalyst,
    CatalystAction,
    CatalystMonitor,
    CatalystState,
    MarketObservation,
    warsh_ai_duration_expansion_catalyst,
)


def test_warsh_failure_exits_catalyst_exposure_even_with_confirmation():
    catalyst = warsh_ai_duration_expansion_catalyst()
    market = MarketObservation(
        signals={
            "warsh_policy": "hawkish",
            "two_year_yield_change_bp": 8,
            "qqq_relative_strength": 0.2,
            "second_order_vs_qqq": -2.3,
        }
    )

    result = CatalystMonitor().evaluate(catalyst, market)

    assert result.state is CatalystState.FAILED
    assert result.action is CatalystAction.EXIT_CATALYST_EXPOSURE
    assert result.failures == ["warsh_policy", "two_year_yield_change_bp", "second_order_vs_qqq"]
    assert result.confirmations == ["qqq_relative_strength"]


def test_single_failure_degrades_and_reduces():
    catalyst = warsh_ai_duration_expansion_catalyst()
    market = MarketObservation(
        signals={
            "warsh_policy": "hawkish",
            "two_year_yield_change_bp": 1,
            "qqq_relative_strength": 0.2,
            "second_order_vs_qqq": 0.4,
        }
    )

    result = CatalystMonitor().evaluate(catalyst, market)

    assert result.state is CatalystState.DEGRADED
    assert result.action is CatalystAction.REDUCE
    assert result.failures == ["warsh_policy"]


def test_all_required_signals_confirm_hold_or_add():
    catalyst = warsh_ai_duration_expansion_catalyst()
    market = MarketObservation(
        signals={
            "warsh_policy": "neutral",
            "two_year_yield_change_bp": 2,
            "qqq_relative_strength": 0.0,
            "second_order_vs_qqq": 0.1,
        }
    )

    result = CatalystMonitor().evaluate(catalyst, market)

    assert result.state is CatalystState.CONFIRMED
    assert result.action is CatalystAction.HOLD_OR_ADD
    assert result.failures == []
    assert result.confirmations == ["warsh_policy", "two_year_yield_change_bp", "qqq_relative_strength"]


def test_missing_required_signal_remains_intact():
    catalyst = Catalyst(
        name="Test Catalyst",
        required_signals={"signal_a": lambda value: value > 0, "signal_b": lambda value: value > 0},
        failure_signals={},
    )
    market = MarketObservation(signals={"signal_a": 1})

    result = CatalystMonitor().evaluate(catalyst, market)

    assert result.state is CatalystState.INTACT
    assert result.action is CatalystAction.HOLD
    assert result.confirmations == ["signal_a"]
    assert result.missing_required == ["signal_b"]


def test_result_serializes_enum_values_for_audit_records():
    catalyst = warsh_ai_duration_expansion_catalyst()
    market = MarketObservation(signals={"warsh_policy": "neutral", "two_year_yield_change_bp": 1, "qqq_relative_strength": 0.3})

    result = CatalystMonitor().evaluate(catalyst, market).to_dict()

    assert result["catalyst"] == "Warsh / AI Duration Expansion"
    assert result["state"] == "CONFIRMED"
    assert result["action"] == "HOLD_OR_ADD"
    assert result["failures"] == []
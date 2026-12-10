"""Stage 2 admits emerging trends without 52-week range gates."""
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from generate_stage2_stocks import _classify_stage


@pytest.mark.parametrize('hi52,lo52', [(200, 100), (120, 100), (200, 90)])
def test_stage2_accepts_four_ma_conditions_despite_old_range_gates(hi52, lo52):
    # Close is below 75% of the high and/or below 125% of the low.
    assert _classify_stage(110, 106, 103, 100, .1, hi52, lo52) == 'Stage 2'


@pytest.mark.parametrize('changes', [
    {'sma200': 110}, {'sma150': 110, 'sma50': 112}, {'sma50': 103}, {'slope200': 0},
])
def test_each_remaining_entry_condition_is_required(changes):
    values = dict(close=110, sma50=106, sma150=103, sma200=100,
                  slope200=.1, hi52=200, lo52=100)
    assert _classify_stage(**(values | changes)) != 'Stage 2'


def test_existing_stage2_pullback_retention_is_preserved():
    values = dict(close=105, sma50=104, sma150=106, sma200=100,
                  slope200=.1, hi52=200, lo52=100)
    assert _classify_stage(**values) != 'Stage 2'
    assert _classify_stage(**values, prev_stage='Stage 2') == 'Stage 2'
    assert _classify_stage(**(values | {'slope200': 0}), prev_stage='Stage 2') != 'Stage 2'

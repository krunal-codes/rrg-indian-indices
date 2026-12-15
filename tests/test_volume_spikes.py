"""Prior-session baseline, missing data and closed-session volume spikes."""
from datetime import datetime, timezone
from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import volume_spikes as vs


def sample(n=45):
    dates = pd.bdate_range('2024-01-02', periods=n)
    return dates, pd.Series(100., index=dates), pd.Series(100., index=dates)


def test_exact_two_times_threshold_excludes_current_day_from_average():
    dates, volumes, closes = sample()
    volumes.iloc[-1] = 200
    closes.iloc[-1] = 110
    signal = vs.volume_signal(volumes, closes, dates, str(dates[-1].date()))
    assert signal['windowComplete'] is True
    assert signal['latestRatio'] == 2
    assert signal['recentSpike']['volume'] == 200
    assert signal['recentSpike']['ratio'] == 2
    assert signal['recentSpike']['direction'] == 'Up'
    assert signal['recentSpike']['priceChangePct'] == 10
    assert len(signal['spikes1y']) == 1


@pytest.mark.parametrize('sessions_ago,included', [(0, True), (4, True), (5, False)])
def test_recent_spike_uses_five_market_sessions_not_calendar_days(sessions_ago, included):
    dates, volumes, closes = sample()
    volumes.iloc[-1 - sessions_ago] = 300
    result = vs.volume_signal(volumes, closes, dates, str(dates[-1].date()))
    assert (result['recentSpike'] is not None) is included
    assert len(result['spikes1y']) == 1
    assert result['spikes1y'][0]['sessionsAgo'] == sessions_ago


@pytest.mark.parametrize('price,direction', [(90, 'Down'), (100, 'Flat')])
def test_spikes_do_not_assume_bullish_price_action(price, direction):
    dates, volumes, closes = sample()
    volumes.iloc[-1] = 300
    closes.iloc[-1] = price
    result = vs.volume_signal(volumes, closes, dates, str(dates[-1].date()))
    assert result['recentSpike']['direction'] == direction


def test_missing_volume_is_not_forward_filled_or_treated_as_zero():
    dates, volumes, closes = sample()
    volumes.iloc[-8] = float('nan')
    volumes.iloc[-1] = 1000
    result = vs.volume_signal(volumes, closes, dates, str(dates[-1].date()))
    assert result['windowComplete'] is False
    assert result['latestRatio'] is None
    assert result['recentSpike'] is None
    stale = vs.volume_signal(volumes.iloc[:-1], closes, dates, str(dates[-1].date()))
    assert stale['sourceAsOf'] == str(dates[-2].date())
    assert stale['latestRatio'] is None


def test_zero_baseline_and_short_history_remain_unavailable():
    dates, volumes, closes = sample()
    volumes[:] = 0
    volumes.iloc[-1] = 100
    assert vs.volume_signal(volumes, closes, dates, str(dates[-1].date()))['latestRatio'] is None
    assert vs.volume_signal(volumes.tail(20), closes, dates[-20:], str(dates[-1].date()))['recentSpike'] is None


def test_intraday_session_is_excluded_until_after_the_close_settles():
    dates, volumes, closes = sample()
    volumes.iloc[-1] = 500
    day = dates[-1].date()
    before = datetime(day.year, day.month, day.day, 9, tzinfo=timezone.utc)  # 14:30 IST
    after = datetime(day.year, day.month, day.day, 11, tzinfo=timezone.utc)  # 16:30 IST
    result = vs.volume_signal(volumes, closes, dates, str(day), now=before)
    assert result['asOfDate'] == str(dates[-2].date())
    assert result['recentSpike'] is None
    assert vs.volume_signal(volumes, closes, dates, str(day), now=after)['recentSpike']['ratio'] == 5


def test_cache_suffixes_are_normalized_and_missing_symbols_are_unavailable(tmp_path, monkeypatch):
    dates, volumes, closes = sample()
    path = tmp_path / 'vol.csv.gz'
    volumes.iloc[-1] = 200
    pd.DataFrame({'TEST.NS': volumes}).rename_axis('Date').to_csv(path, compression='gzip')
    monkeypatch.setattr(vs, 'VOLUME_CACHE', path)
    rows = [{'symbol': 'TEST'}, {'symbol': 'MISSING'}]
    vs.enrich_volume_signals(rows, pd.DataFrame({'TEST.NS': closes}), dates, str(dates[-1].date()))
    assert rows[0]['volumeSignal']['recentSpike']['ratio'] == 2
    assert rows[1]['volumeSignal']['windowComplete'] is False
    assert rows[1]['volumeSignal']['sourceAsOf'] is None


def test_refresh_preserves_history_and_failed_source_preserves_cache(tmp_path, monkeypatch):
    import yfinance as yf
    dates, volumes, closes = sample()
    path = tmp_path / 'vol.csv.gz'
    pd.DataFrame({'TEST.NS': volumes.iloc[:-1]}).rename_axis('Date').to_csv(path, compression='gzip')
    monkeypatch.setattr(vs, 'VOLUME_CACHE', path)
    calls = []
    def download(*args, **kwargs):
        calls.append(kwargs)
        return pd.DataFrame({'Volume': [200]}, index=dates[-1:])
    monkeypatch.setattr(yf, 'download', download)
    rows = [{'symbol': 'TEST'}]
    vs.enrich_volume_signals(rows, pd.DataFrame({'TEST': closes}), dates, str(dates[-1].date()), refresh=True)
    assert len(vs.load_volume_cache()) == len(dates)
    assert rows[0]['volumeSignal']['recentSpike']['ratio'] == 2
    assert calls[0]['auto_adjust'] is False
    # A later requested session fails; retain old source date and expose incompleteness.
    later_dates = dates.append(pd.DatetimeIndex([dates[-1] + pd.offsets.BDay()]))
    monkeypatch.setattr(yf, 'download', lambda *a, **kw: (_ for _ in ()).throw(RuntimeError('offline')))
    vs.enrich_volume_signals(rows, pd.DataFrame({'TEST': closes}), later_dates, str(later_dates[-1].date()), refresh=True)
    assert rows[0]['volumeSignal']['sourceAsOf'] == str(dates[-1].date())
    assert rows[0]['volumeSignal']['windowComplete'] is False


def test_long_price_history_keeps_volume_spikes_limited_to_one_year():
    dates = pd.bdate_range('2019-01-02', periods=1600)
    volumes = pd.Series(100., index=dates)
    closes = pd.Series(100., index=dates)
    volumes.iloc[-400] = 400
    volumes.iloc[-10] = 400
    result = vs.volume_signal(volumes, closes, dates, str(dates[-1].date()))
    assert [event['date'] for event in result['spikes1y']] == [str(dates[-10].date())]
    assert all(pd.Timestamp(event['date']) >= dates[-1] - pd.DateOffset(years=1) for event in result['spikes1y'])

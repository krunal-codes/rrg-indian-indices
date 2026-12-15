"""India Refresh All must ship its market configuration, not depend on another checkout."""
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import generate_rrg_data as india


def test_india_market_configuration_is_present_and_usable():
    config = india.parse_markets_yaml(india.ENGINE_ROOT / 'config' / 'markets.yaml')
    assert config['benchmark']['ticker'] == india.slug_ticker(config['benchmark']['name'])
    assert config['groups']
    assert all(isinstance(name, str) and name for names in config['groups'].values() for name in names)
    assert config['yahoo_symbols']['Gold BeES'] == 'GOLDBEES.NS'


def test_india_refresh_reads_the_shipped_config_and_writes_its_own_cache(monkeypatch, tmp_path):
    config = india.parse_markets_yaml(india.ENGINE_ROOT / 'config' / 'markets.yaml')
    names = [config['benchmark']['name']] + [name for group, values in config['groups'].items()
                                                   if group != 'Alternative Assets' for name in values]
    cache = tmp_path / 'daily.csv.gz'
    dates = pd.bdate_range('2024-01-02', periods=2)
    observed = pd.Series([100., 101.], index=dates)
    monkeypatch.setattr(india, 'CACHE_PATH', cache)
    monkeypatch.setattr(india, '_official_catalog', lambda: {india._normal_name(name): name for name in names})
    monkeypatch.setattr(india, '_fetch_official_index', lambda _,start: observed)
    monkeypatch.setattr(india, '_fetch_yahoo_etf', lambda *args: observed)
    monkeypatch.setattr(india, '_fetch_india_stocks', lambda: pd.DataFrame())
    frame, warnings = india.refresh_official_prices()
    assert warnings == []
    assert config['benchmark']['ticker'] in frame.columns
    assert cache.exists()
    assert frame[config['benchmark']['ticker']].tolist() == [100., 101.]

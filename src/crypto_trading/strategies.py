"""Enhanced multi-factor adaptive strategies per asset class with refined indicators and regimes (v98)."""
import pandas as pd
import numpy as np
from typing import List, Dict

def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / (loss + 1e-10)
    return 100 - (100 / (1 + rs))

def _atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = np.abs(df["high"] - df["close"].shift())
    low_close = np.abs(df["low"] - df["close"].shift())
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.rolling(period).mean()

def _stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3):
    low_min = df["low"].rolling(k_period).min()
    high_max = df["high"].rolling(k_period).max()
    k = 100 * (df["close"] - low_min) / (high_max - low_min + 1e-10)
    d = k.rolling(d_period).mean()
    return k, d

def _adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    plus_dm = df["high"].diff().clip(lower=0)
    minus_dm = (-df["low"].diff()).clip(lower=0)
    tr = _atr(df, 1)
    plus_di = 100 * (plus_dm.rolling(period).mean() / (tr.rolling(period).mean() + 1e-10))
    minus_di = 100 * (minus_dm.rolling(period).mean() / (tr.rolling(period).mean() + 1e-10))
    dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-10)
    return dx.rolling(period).mean()

def _williams_r(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_max = df["high"].rolling(period).max()
    low_min = df["low"].rolling(period).min()
    return -100 * (high_max - df["close"]) / (high_max - low_min + 1e-10)

def _vwap(df: pd.DataFrame) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    return (typical * df["volume"]).cumsum() / df["volume"].cumsum()

def _supertrend_proxy(df: pd.DataFrame, period: int = 10, mult: float = 3.0) -> pd.Series:
    atr = _atr(df, period)
    hl2 = (df["high"] + df["low"]) / 2
    return np.where(df["close"] > hl2, 1, -1)

def _cci(df: pd.DataFrame, period: int = 20) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    ma = typical.rolling(period).mean()
    md = typical.rolling(period).apply(lambda x: np.abs(x - x.mean()).mean())
    return (typical - ma) / (0.015 * md + 1e-10)

def _ichimoku_proxy(df: pd.DataFrame):
    tenkan = (df["high"].rolling(9).max() + df["low"].rolling(9).min()) / 2
    kijun = (df["high"].rolling(26).max() + df["low"].rolling(26).min()) / 2
    span_a = (tenkan + kijun) / 2
    return tenkan, kijun, span_a

def _keltner_proxy(df: pd.DataFrame, period: int = 20, mult: float = 2.0):
    ema = df["close"].ewm(span=period).mean()
    atr = _atr(df, period)
    return ema + mult * atr, ema - mult * atr

def _obv_proxy(df: pd.DataFrame) -> pd.Series:
    direction = np.sign(df["close"].diff())
    return (direction * df["volume"]).cumsum()

def _klinger_proxy(df: pd.DataFrame, short: int = 34, long: int = 55) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    trend = np.sign(typical.diff())
    dm = df["high"] - df["low"]
    vf = trend * df["volume"] * dm
    return vf.ewm(span=short, adjust=False).mean() - vf.ewm(span=long, adjust=False).mean()

def _awesome_oscillator(df: pd.DataFrame) -> pd.Series:
    median = (df["high"] + df["low"]) / 2
    return median.rolling(5).mean() - median.rolling(34).mean()

def _force_index(df: pd.DataFrame, period: int = 13) -> pd.Series:
    fi = df["close"].diff() * df["volume"]
    return fi.ewm(span=period, adjust=False).mean()

def _aroon_proxy(df: pd.DataFrame, period: int = 25) -> pd.Series:
    high_idx = df["high"].rolling(period).apply(lambda x: period - 1 - np.argmax(x), raw=True)
    low_idx = df["low"].rolling(period).apply(lambda x: period - 1 - np.argmin(x), raw=True)
    aroon_up = 100 * (period - high_idx) / period
    aroon_down = 100 * (period - low_idx) / period
    return aroon_up - aroon_down

def _cmo_proxy(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    up = delta.where(delta > 0, 0).rolling(period).sum()
    down = (-delta.where(delta < 0, 0)).rolling(period).sum()
    return 100 * (up - down) / (up + down + 1e-10)

def _hurst_proxy(series: pd.Series, lags: int = 20) -> float:
    if len(series) < lags * 2:
        return 0.5
    lags_range = range(2, lags)
    tau = [np.std(np.subtract(series[lag:], series[:-lag])) for lag in lags_range]
    poly = np.polyfit(np.log(lags_range), np.log(tau), 1)
    return poly[0] * 2.0

def _mfi_proxy(df: pd.DataFrame, period: int = 14) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3
    mf = typical * df["volume"]
    pos = mf.where(typical > typical.shift(), 0).rolling(period).sum()
    neg = mf.where(typical < typical.shift(), 0).rolling(period).sum()
    return 100 - 100 / (1 + pos / (neg + 1e-10))

def _cmf_proxy(df: pd.DataFrame, period: int = 20) -> pd.Series:
    mfm = ((df["close"] - df["low"]) - (df["high"] - df["close"])) / (df["high"] - df["low"] + 1e-10)
    mfv = mfm * df["volume"]
    return mfv.rolling(period).sum() / df["volume"].rolling(period).sum()

def _tsi_proxy(series: pd.Series, r: int = 25, s: int = 13) -> pd.Series:
    pc = series.diff()
    abs_pc = pc.abs()
    ema1_pc = pc.ewm(span=r, adjust=False).mean()
    ema2_pc = ema1_pc.ewm(span=s, adjust=False).mean()
    ema1_abs = abs_pc.ewm(span=r, adjust=False).mean()
    ema2_abs = ema1_abs.ewm(span=s, adjust=False).mean()
    return 100 * ema2_pc / (ema2_abs + 1e-10)

def _stoch_rsi(series: pd.Series, period: int = 14, stoch_period: int = 14) -> pd.Series:
    rsi = _rsi(series, period)
    min_rsi = rsi.rolling(stoch_period).min()
    max_rsi = rsi.rolling(stoch_period).max()
    return 100 * (rsi - min_rsi) / (max_rsi - min_rsi + 1e-10)

def _ultimate_oscillator_proxy(df: pd.DataFrame) -> pd.Series:
    bp = df["close"] - df[["low", "close"].shift()].min(axis=1)
    tr = df[["high", "close"].shift()].max(axis=1) - df[["low", "close"].shift()].min(axis=1)
    avg7 = bp.rolling(7).sum() / (tr.rolling(7).sum() + 1e-10)
    avg14 = bp.rolling(14).sum() / (tr.rolling(14).sum() + 1e-10)
    avg28 = bp.rolling(28).sum() / (tr.rolling(28).sum() + 1e-10)
    return 100 * (4 * avg7 + 2 * avg14 + avg28) / 7

def _pivot_points_proxy(df: pd.DataFrame) -> pd.Series:
    prev_high = df["high"].shift(1)
    prev_low = df["low"].shift(1)
    prev_close = df["close"].shift(1)
    pivot = (prev_high + prev_low + prev_close) / 3
    return np.sign(df["close"] - pivot)

def _fisher_transform_proxy(series: pd.Series, period: int = 10) -> pd.Series:
    """Fisher Transform proxy for cycle identification."""
    min_val = series.rolling(period).min()
    max_val = series.rolling(period).max()
    value = 2 * ((series - min_val) / (max_val - min_val + 1e-10) - 0.5)
    value = value.clip(-0.999, 0.999)
    return 0.5 * np.log((1 + value) / (1 - value + 1e-10))

def _entropy_proxy(series: pd.Series) -> float:
    if len(series) < 5:
        return 0.0
    arr = series.dropna().values
    if len(arr) < 5:
        return 0.0
    hist, _ = np.histogram(arr, bins=min(8, len(arr)//2), density=True)
    hist = hist[hist > 0]
    return float(-np.sum(hist * np.log(hist + 1e-10)))

def _compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["ema_short"] = df["close"].ewm(span=12, adjust=False).mean()
    df["ema_long"] = df["close"].ewm(span=26, adjust=False).mean()
    df["rsi"] = _rsi(df["close"])
    df["macd"] = df["ema_short"] - df["ema_long"]
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["bb_mid"] = df["close"].rolling(20).mean()
    df["bb_std"] = df["close"].rolling(20).std()
    df["bb_upper"] = df["bb_mid"] + 2 * df["bb_std"]
    df["bb_lower"] = df["bb_mid"] - 2 * df["bb_std"]
    df["atr"] = _atr(df)
    df["vol"] = df["close"].pct_change().rolling(14).std()
    df["stoch_k"], df["stoch_d"] = _stochastic(df)
    df["adx"] = _adx(df)
    df["williams_r"] = _williams_r(df)
    df["vwap"] = _vwap(df)
    df["volume_ma"] = df["volume"].rolling(20).mean()
    df["vol_forecast"] = df["vol"].ewm(span=10, adjust=False).mean()
    df["trend_strength"] = np.abs(df["ema_short"] - df["ema_long"]) / df["close"]
    df["supertrend"] = _supertrend_proxy(df)
    df["cci"] = _cci(df)
    df["ichimoku_tenkan"], df["ichimoku_kijun"], _ = _ichimoku_proxy(df)
    df["keltner_upper"], df["keltner_lower"] = _keltner_proxy(df)
    df["obv"] = _obv_proxy(df)
    df["klinger"] = _klinger_proxy(df)
    df["ao"] = _awesome_oscillator(df)
    df["force"] = _force_index(df)
    df["aroon"] = _aroon_proxy(df)
    df["cmo"] = _cmo_proxy(df["close"])
    df["hurst"] = df["close"].pct_change().rolling(50).apply(_hurst_proxy, raw=False)
    df["mfi"] = _mfi_proxy(df)
    df["cmf"] = _cmf_proxy(df)
    df["tsi"] = _tsi_proxy(df["close"])
    df["stoch_rsi"] = _stoch_rsi(df["close"])
    df["uo"] = _ultimate_oscillator_proxy(df)
    df["pivot_bias"] = _pivot_points_proxy(df)
    df["fisher"] = _fisher_transform_proxy(df["close"])
    df["entropy"] = df["close"].pct_change().rolling(20).apply(_entropy_proxy, raw=False)
    if "onchain_proxy" in df.columns:
        df["onchain_bias"] = np.sign(df["onchain_proxy"].rolling(10).mean())
    else:
        df["onchain_bias"] = 0
    if "funding_proxy" in df.columns:
        df["funding_bias"] = np.sign(df["funding_proxy"].rolling(5).mean()) * -1
    else:
        df["funding_bias"] = 0
    if "vp_proxy" in df.columns:
        df["vp_bias"] = np.sign(df["close"] - df["vp_proxy"])
    else:
        df["vp_bias"] = 0
    if "liquidity_proxy" in df.columns:
        df["liq_bias"] = np.sign(df["liquidity_proxy"].rolling(10).mean() - df["liquidity_proxy"].rolling(30).mean())
    else:
        df["liq_bias"] = 0
    return df

def generate_signals(df: pd.DataFrame, asset_class: str = "major") -> List[Dict]:
    """Enhanced multi-factor signals with Fisher Transform proxy, better adaptive weighting, multi-horizon (v98). Paper only."""
    if df.empty or len(df) < 50:
        return []
    df = _compute_indicators(df)
    signals = []
    vol_q = df["vol"].quantile(0.65)
    target_vol = 0.015
    for i in range(50, len(df)):
        row = df.iloc[i]
        regime = "high_vol" if row["vol"] > vol_q else "low_vol"
        entropy_high = row.get("entropy", 0) > 2.3
        hurst_trend = row.get("hurst", 0.5) > 0.55
        if row["trend_strength"] > 0.012 and row["vol"] < vol_q and not entropy_high and hurst_trend:
            regime = "trending_low_vol"
        elif row["trend_strength"] > 0.008 and row["vol"] > vol_q:
            regime = "trending_high_vol"
        elif entropy_high or row.get("hurst", 0.5) < 0.45:
            regime = "chaotic"
        
        trend_bias = 1 if row["ema_short"] > row["ema_long"] else -1
        rsi_bias = 1 if row["rsi"] < 30 else -1 if row["rsi"] > 70 else 0
        macd_bias = 1 if row["macd"] > row["macd_signal"] else -1
        stoch_bias = 1 if row["stoch_k"] < 20 else -1 if row["stoch_k"] > 80 else 0
        klinger_bias = 1 if row["klinger"] > 0 else -1
        ao_bias = 1 if row["ao"] > 0 else -1
        force_bias = 1 if row["force"] > 0 else -1
        aroon_bias = 1 if row["aroon"] > 20 else -1 if row["aroon"] < -20 else 0
        cmo_bias = 1 if row["cmo"] > 20 else -1 if row["cmo"] < -20 else 0
        mfi_bias = 1 if row["mfi"] < 20 else -1 if row["mfi"] > 80 else 0
        cmf_bias = 1 if row["cmf"] > 0 else -1
        tsi_bias = 1 if row["tsi"] > 20 else -1 if row["tsi"] < -20 else 0
        stoch_rsi_bias = 1 if row["stoch_rsi"] < 20 else -1 if row["stoch_rsi"] > 80 else 0
        uo_bias = 1 if row["uo"] < 30 else -1 if row["uo"] > 70 else 0
        pivot_bias = int(row.get("pivot_bias", 0))
        fisher_bias = 1 if row.get("fisher", 0) > 0.5 else -1 if row.get("fisher", 0) < -0.5 else 0
        funding_bias = row.get("funding_bias", 0)
        onchain_bias = row.get("onchain_bias", 0)
        vp_bias = row.get("vp_bias", 0)
        liq_bias = row.get("liq_bias", 0)
        
        w_mult = 1.15 if regime == "trending_low_vol" else 0.85 if regime in ("high_vol", "chaotic") else 1.0
        if entropy_high:
            w_mult *= 0.9
        if asset_class == "major":
            score = w_mult * (trend_bias * 0.10 + macd_bias * 0.07 + klinger_bias * 0.05 + ao_bias * 0.04 +
                     force_bias * 0.03 + aroon_bias * 0.04 + cmo_bias * 0.04 + mfi_bias * 0.03 +
                     cmf_bias * 0.03 + rsi_bias * 0.05 + stoch_bias * 0.04 + tsi_bias * 0.05 +
                     stoch_rsi_bias * 0.04 + uo_bias * 0.04 + pivot_bias * 0.03 + fisher_bias * 0.04 + onchain_bias * 0.03 + vp_bias * 0.03 + liq_bias * 0.02)
        elif asset_class == "perp":
            score = w_mult * (trend_bias * 0.07 + funding_bias * 0.13 + macd_bias * 0.06 + klinger_bias * 0.05 +
                     ao_bias * 0.03 + force_bias * 0.03 + aroon_bias * 0.04 + cmf_bias * 0.03 + tsi_bias * 0.04 + uo_bias * 0.03 + pivot_bias * 0.03 + fisher_bias * 0.03 + liq_bias * 0.02)
        elif asset_class == "stable":
            peg_dev = abs(row["close"] - 1.0) if row["close"] > 0 else 0
            score = -np.sign(row["close"] - 1.0) * min(peg_dev * 10, 0.5) if peg_dev > 0.001 else 0
        elif asset_class == "high_vol":
            score = w_mult * (trend_bias * 0.05 + klinger_bias * 0.06 + ao_bias * 0.05 + force_bias * 0.05 +
                     aroon_bias * 0.04 + mfi_bias * 0.04 + tsi_bias * 0.04 + uo_bias * 0.03 + pivot_bias * 0.03 + fisher_bias * 0.04) * (1 if row["volume"] > row["volume_ma"] * 1.5 else 0.3)
        elif asset_class == "defi":
            score = w_mult * (trend_bias * 0.08 + onchain_bias * 0.07 + macd_bias * 0.06 + klinger_bias * 0.05 +
                     aroon_bias * 0.04 + rsi_bias * 0.04 + cmf_bias * 0.03 + tsi_bias * 0.04 + uo_bias * 0.03 + pivot_bias * 0.03 + fisher_bias * 0.03 + liq_bias * 0.02)
        else:
            score = w_mult * (trend_bias * 0.09 + macd_bias * 0.07 + klinger_bias * 0.05 + ao_bias * 0.04 +
                     force_bias * 0.03 + aroon_bias * 0.04 + cmo_bias * 0.03 + rsi_bias * 0.05 +
                     tsi_bias * 0.04 + uo_bias * 0.03 + pivot_bias * 0.03 + fisher_bias * 0.03 + vp_bias * 0.03 + liq_bias * 0.02)
        
        if regime in ("chaotic", "high_vol"):
            score *= 0.5
        elif regime == "trending_low_vol":
            score *= 1.2
        
        thresh = 0.15 if asset_class == "perp" else 0.12 if asset_class == "high_vol" else 0.09
        if regime in ("high_vol", "chaotic"):
            thresh += 0.05
        bias = 1 if score > thresh else -1 if score < -thresh else 0
        
        vol_adj = min(1.5, max(0.3, target_vol / (row["vol"] + 1e-6)))
        size_factor = 1.0 * vol_adj
        if asset_class == "perp":
            size_factor *= 0.35
        elif asset_class == "high_vol":
            size_factor *= 0.25
        elif asset_class == "stable":
            size_factor *= 0.45
        if entropy_high:
            size_factor *= 0.55
        if row.get("hurst", 0.5) < 0.4:
            size_factor *= 0.7
        if liq_bias < 0:
            size_factor *= 0.8
        
        signals.append({
            "timestamp": str(row["timestamp"]),
            "bias": int(bias),
            "score": round(float(score), 3),
            "regime": regime,
            "size_factor": round(float(size_factor), 2),
            "asset_class": asset_class,
            "klinger_bias": int(klinger_bias),
            "ao_bias": int(ao_bias),
            "aroon_bias": int(aroon_bias),
            "cmo_bias": int(cmo_bias),
            "mfi_bias": int(mfi_bias),
            "tsi_bias": int(tsi_bias),
            "stoch_rsi_bias": int(stoch_rsi_bias),
            "uo_bias": int(uo_bias),
            "pivot_bias": pivot_bias,
            "fisher_bias": int(fisher_bias),
            "liq_bias": int(liq_bias),
            "vol": round(float(row["vol"]), 4) if not np.isnan(row["vol"]) else 0.0
        })
    return signals

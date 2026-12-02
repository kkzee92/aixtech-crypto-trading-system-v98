# Enhanced Trading Strategies by Asset Class (v98)

All strategies are multi-factor, regime-aware (multi-window clustering with short/long consensus + entropy weighting + Hurst proxy + volume oscillators + TSI/StochRSI/Ultimate Oscillator/Pivot Points/Fisher Transform), and return structured signals with bias, score, size_factor. Position sizing is volatility-targeted, adaptive, liquidity-aware, and anomaly-aware.

## Majors (BTC, ETH)
Hybrid trend (EMA short/long + Supertrend/Ichimoku/Keltner + Aroon/CMO/Hurst proxies + multi-horizon + TSI/Klinger/Awesome Oscillator/Force Index/MFI/CMF + StochRSI + Ultimate Oscillator + Pivot Points + Fisher Transform proxy) + mean reversion (RSI, Stoch, Williams, CCI, BB) with volume confirmation (OBV, CMF, Klinger, Force, volume profile proxy), price-RSI divergence proxies, funding rate adjustment, on-chain activity proxy, liquidity proxy, and volatility scaling/targeting. Enhanced regime filter (incl. entropy and Hurst) suppresses signals in stress/chaos.

## Large Alts / Alts
Relative strength proxies + MACD + volume + momentum indicators (AO, Force, Aroon, TSI, Ultimate, Pivot, Fisher) + BTC regime filter. Reduced size when BTC is stressed; multi-window confirmation, volume oscillator alignment, and liquidity filter.

## DeFi
Protocol metrics proxies (TVL/fee via on-chain) + price/RSI + on-chain activity + divergence + MFI + volume oscillators (Klinger, Force, AO, CMF, TSI, Ultimate, Pivot, Fisher). Exit on fundamental deterioration or high volatility; tighter anomaly thresholds; liquidity awareness.

## Stablecoins
Peg premium arbitrage and yield differential signals. Very low directional risk; size based on deviation magnitude. Bias suppressed near peg; enhanced depeg detection with multi-window, entropy, volume, and liquidity proxies.

## High Volatility
Strict filters: extreme volume spike + moderate ATR + regime check + divergence caution + multi-window anomaly + volume oscillator caution + Hurst filter + TSI + Ultimate + Pivot + Fisher + liquidity. Tiny position sizes only; higher anomaly threshold.

## Perpetuals
Funding rate bias heavily weighted + momentum + trend + multi-window funding extremes + volume oscillators (Klinger, AO, Force, CMF, TSI, Ultimate, Pivot, Fisher) + Aroon confirmation + liquidity. Reduced size overall; liquidation risk proxies.

See `src/crypto_trading/strategies.py` for implementation details. All research/paper only.

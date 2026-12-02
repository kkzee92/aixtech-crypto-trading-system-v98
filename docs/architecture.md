# System Architecture (v98)

Paper-only crypto trading information system.

- **Data Layer**: Synthetic OHLCV + proxies (on-chain, funding, volume profile, liquidity).
- **Strategy Engine**: Multi-factor adaptive signals per asset class with regime detection, Fisher Transform, and anomaly-aware sizing.
- **Security Layer**: Zero-trust redaction, hash-chained audits with Merkle, HMAC, rate limiting, DP noise, anomaly detection.
- **CLI**: Demo mode for research and CI.

All research only. Builds on prior versions and zeekiankok92 harness.

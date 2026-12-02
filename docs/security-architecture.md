# Zero-Trust Cyber and Data Security Architecture (v98)

## Principles
- Never trust inputs: all feature data is validated and sanitized with expanded checks and type/range consistency.
- Least privilege: no live trading keys or withdrawal capabilities.
- Defense in depth: redaction + audit + anomaly detection + encryption helpers + HMAC + multi-window checks + DP noise + improved Merkle + statistical moments (skew/kurtosis) + range expansion + velocity + multi-horizon velocity + entropy + correlation + chain verification.
- Auditability: hash-chained logs with ISO timestamps, HMAC integrity, improved Merkle root simulation, and explicit chain verification for signals.
- Data minimization: synthetic data preferred; no PII or real secrets. Differential privacy noise on metrics.

## Components
- **Redaction**: Expanded regex patterns for API keys (incl. OpenAI, Anthropic, xAI, exchange keys, Google API, OpenRouter), private keys (hex), mnemonics, AWS keys, GitHub PATs, JWTs, wallet addresses (ETH/BTC/SOL-style), session tokens, PEM keys, additional cloud/token patterns.
- **AuditLog**: Hash-chained events with ISO timestamps, optional HMAC seals, improved Merkle-style root aggregation (pairwise), and verify_chain method.
- **Anomaly Detection**: Statistical (z-score + MAD + IQR + multi-window + skewness + kurtosis + range expansion + velocity + multi-horizon velocity + entropy + correlation) on numeric features; can veto signals.
- **Encryption**: Fernet helpers for demo encryption of sensitive demo payloads (ephemeral keys).
- **HMAC Integrity**: Signal payloads signed for tamper detection (demo key with rotation simulation).
- **Rate Limiting**: Time-windowed simulation with burst controls.
- **DP Noise**: Additive Laplace noise simulation for sensitive aggregates.
- **Input Validation/Sanitization**: Type, range, and multi-feature consistency checks in strategies and data layer; string sanitization helpers.
- **Data Integrity**: Checksums on feature batches + chain verification.

## Threat Model (Research Scope)
Focus on accidental secret leakage in logs, malformed data causing crashes, unauthorized modification of audit trails, signal tampering, multi-window data poisoning, entropy-based anomaly evasion, correlation attacks, statistical moment evasion, range expansion evasion, velocity evasion, key exposure. Not intended as production trading infrastructure.

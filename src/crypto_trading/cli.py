import argparse
from .strategies import generate_signals
from .security import AuditLog, redact_secrets, RateLimiter
from .data import generate_synthetic_candles

def main():
    parser = argparse.ArgumentParser(description="Crypto Trading Info System v98")
    parser.add_argument("command", choices=["demo", "signals"])
    parser.add_argument("--asset-class", default="major", help="major, large_alt, defi, stable, high_vol, perp")
    args = parser.parse_args()
    limiter = RateLimiter(max_calls=20, window_sec=60)
    if not limiter.allow():
        print("Rate limit exceeded (simulation)")
        return
    audit = AuditLog()
    if args.command == "demo":
        data = generate_synthetic_candles(200, asset_class=args.asset_class)
        signals = generate_signals(data, asset_class=args.asset_class)
        last_sig = signals[-1] if signals else {}
        digest = audit.log({"action": "demo_run", "asset_class": args.asset_class, "signals_count": len(signals), "last": last_sig})
        print(f"Demo completed for {args.asset_class}. Paper signals: {last_sig}")
        print("Audit digest:", digest)
        print("Merkle root:", audit.merkle_root())
        print("Chain valid:", audit.verify_chain())
        print(redact_secrets("Sample API_KEY=abc123 secret=xyz sk-ant-example xai-demo sk-or-v1-demo"))
    elif args.command == "signals":
        print("Signal generation (paper only) - use demo for full run")

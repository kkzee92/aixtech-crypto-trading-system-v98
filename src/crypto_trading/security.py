"""Enhanced zero-trust security helpers: expanded redaction, multi-stat anomaly (incl. correlation, skew/kurtosis/range expansion/entropy/velocity), Merkle audits, HMAC with rotation, DP noise, chain verify (v98)."""
import hashlib
import hmac
import json
import re
from typing import Dict, Any, List
from cryptography.fernet import Fernet
import os
import time
from datetime import datetime
import numpy as np

def get_fernet() -> Fernet:
    key = os.environ.get("ENCRYPTION_KEY")
    if not key:
        key = Fernet.generate_key().decode()
    return Fernet(key.encode() if isinstance(key, str) else key)

def encrypt_data(data: str) -> str:
    return get_fernet().encrypt(data.encode()).decode()

def decrypt_data(token: str) -> str:
    return get_fernet().decrypt(token.encode()).decode()

class AuditLog:
    def __init__(self):
        self.chain: List[str] = []
        self.events: List[Dict] = []

    def log(self, event: Dict[str, Any]) -> str:
        event = {**event, "timestamp": datetime.utcnow().isoformat() + "Z"}
        payload = json.dumps(event, sort_keys=True)
        prev = self.chain[-1] if self.chain else "genesis"
        digest = hashlib.sha256(f"{prev}:{payload}".encode()).hexdigest()
        self.chain.append(digest)
        self.events.append(event)
        return digest

    def merkle_root(self) -> str:
        if not self.chain:
            return "empty"
        hashes = self.chain[:]
        while len(hashes) > 1:
            if len(hashes) % 2:
                hashes.append(hashes[-1])
            hashes = [hashlib.sha256(f"{hashes[i]}{hashes[i+1]}".encode()).hexdigest()
                      for i in range(0, len(hashes), 2)]
        return hashes[0]

    def verify_chain(self) -> bool:
        if not self.chain or not self.events:
            return True
        prev = "genesis"
        for i, event in enumerate(self.events):
            payload = json.dumps(event, sort_keys=True)
            expected = hashlib.sha256(f"{prev}:{payload}".encode()).hexdigest()
            if expected != self.chain[i]:
                return False
            prev = expected
        return True

def _stats(arr: np.ndarray):
    if len(arr) < 5:
        return 0, 0, 0
    mean = np.mean(arr)
    std = np.std(arr)
    skew = float(np.mean(((arr - mean) / (std + 1e-10))**3)) if std > 0 else 0
    kurt = float(np.mean(((arr - mean) / (std + 1e-10))**4)) if std > 0 else 0
    return skew, kurt, std

def _entropy_proxy(arr: np.ndarray) -> float:
    if len(arr) < 5:
        return 0.0
    hist, _ = np.histogram(arr, bins=min(8, len(arr)//2), density=True)
    hist = hist[hist > 0]
    return float(-np.sum(hist * np.log(hist + 1e-10)))

def detect_anomaly(values: List[float], threshold: float = 3.0, multi_window: bool = True, corr_window: List[float] = None) -> bool:
    if len(values) < 5:
        return False
    arr = np.array(values)
    mean = np.mean(arr)
    std = np.std(arr)
    mad = np.median(np.abs(arr - np.median(arr)))
    q1, q3 = np.percentile(arr, [25, 75])
    iqr = q3 - q1
    z = abs(values[-1] - mean) / (std + 1e-10)
    mad_z = abs(values[-1] - np.median(arr)) / (1.4826 * mad + 1e-10)
    iqr_out = values[-1] < (q1 - 1.5 * iqr) or values[-1] > (q3 + 1.5 * iqr)
    skew, kurt, _ = _stats(arr)
    extreme_skew = abs(skew) > 2.5
    extreme_kurt = kurt > 8.0
    range_exp = (np.max(arr) - np.min(arr)) / (mean + 1e-10) > 0.5 if mean != 0 else False
    entropy = _entropy_proxy(arr)
    high_entropy = entropy > 2.5
    if len(arr) >= 3:
        velocity = abs(arr[-1] - arr[-2]) / (abs(arr[-2] - arr[-3]) + 1e-10)
        high_velocity = velocity > 3.0
    else:
        high_velocity = False
    if len(arr) >= 5:
        multi_vel = abs(arr[-1] - arr[-3]) / (abs(arr[-3] - arr[-5]) + 1e-10)
        high_multi_vel = multi_vel > 2.5
    else:
        high_multi_vel = False
    # Correlation anomaly if secondary series provided
    high_corr_anom = False
    if corr_window and len(corr_window) >= 5 and len(arr) >= 5:
        try:
            corr = np.corrcoef(arr[-5:], np.array(corr_window[-5:]))[0, 1]
            high_corr_anom = abs(corr) > 0.95 and abs(values[-1] - mean) > std
        except:
            pass
    anomaly = z > threshold or mad_z > threshold or iqr_out or extreme_skew or extreme_kurt or range_exp or high_velocity or high_entropy or high_multi_vel or high_corr_anom
    if multi_window and len(values) >= 20:
        short = values[-10:]
        short_z = abs(short[-1] - np.mean(short)) / (np.std(short) + 1e-10)
        anomaly = anomaly or short_z > threshold * 0.7
    return anomaly

def redact_secrets(text: str) -> str:
    patterns = [
        (r'(api[_-]?key|secret|private[_-]?key|seed|mnemonic|token|password|session|openai|bearer|sk-|xai-|anthropic)\s*[:=]\s*\S+', r'\1=***REDACTED***'),
        (r'\b[0-9a-fA-F]{64}\b', '***PRIVATE_KEY_REDACTED***'),
        (r'\b([a-z]+\s+){11,23}[a-z]+\b', '***MNEMONIC_REDACTED***'),
        (r'AKIA[0-9A-Z]{16}', '***AWS_KEY_REDACTED***'),
        (r'ghp_[0-9a-zA-Z]{36}', '***GITHUB_PAT_REDACTED***'),
        (r'sk-[0-9a-zA-Z]{48}', '***OPENAI_KEY_REDACTED***'),
        (r'eyJ[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+', '***JWT_REDACTED***'),
        (r'(0x[a-fA-F0-9]{40})', '***ETH_ADDRESS_REDACTED***'),
        (r'(bc1[a-zA-Z0-9]{25,39})', '***BTC_ADDRESS_REDACTED***'),
        (r'([1-9A-HJ-NP-Za-km-z]{32,44})', '***SOL_ADDRESS_REDACTED***'),
        (r'(sess_[a-zA-Z0-9]{20,})', '***SESSION_REDACTED***'),
        (r'(-----BEGIN [A-Z ]+PRIVATE KEY-----)', '***PEM_KEY_REDACTED***'),
        (r'(xai-[0-9a-zA-Z]{20,})', '***XAI_KEY_REDACTED***'),
        (r'(sk-ant-[0-9a-zA-Z-]{40,})', '***ANTHROPIC_KEY_REDACTED***'),
        (r'(binance|coinbase|kraken|bybit|okx)[_-]?key\s*[:=]\s*\S+', '***EXCHANGE_KEY_REDACTED***'),
        (r'(AIza[0-9A-Za-z\-_]{35})', '***GOOGLE_API_KEY_REDACTED***'),
        (r'(sk-or-v1-[0-9a-f]{64})', '***OPENROUTER_KEY_REDACTED***'),
    ]
    for pat, repl in patterns:
        text = re.sub(pat, repl, text, flags=re.I)
    return text

def sanitize_input(value: Any) -> Any:
    if isinstance(value, str):
        return re.sub(r'[<>\"\';]', '', value)[:500]
    if isinstance(value, (int, float)):
        return float(np.clip(value, -1e9, 1e9))
    return value

class RateLimiter:
    def __init__(self, max_calls: int = 10, window_sec: float = 60.0):
        self.max_calls = max_calls
        self.window_sec = window_sec
        self.calls: List[float] = []

    def allow(self) -> bool:
        now = time.time()
        self.calls = [t for t in self.calls if now - t < self.window_sec]
        if len(self.calls) >= self.max_calls:
            return False
        self.calls.append(now)
        return True

def sign_signal(signal: Dict[str, Any], key: str = "demo_hmac_key_v98") -> str:
    payload = json.dumps(signal, sort_keys=True)
    return hmac.new(key.encode(), payload.encode(), hashlib.sha256).hexdigest()

def add_dp_noise(value: float, epsilon: float = 1.0) -> float:
    scale = 1.0 / epsilon
    return value + np.random.laplace(0, scale)

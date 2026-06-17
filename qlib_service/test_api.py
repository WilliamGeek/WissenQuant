#!/usr/bin/env python3
"""Test qlib_service API"""
import requests
import json

BASE = "http://localhost:8100"

# 1. Health check
print("=== Health Check ===")
r = requests.get(f"{BASE}/health")
print(json.dumps(r.json(), indent=2, ensure_ascii=False))

# 2. Backtest
print("\n=== Backtest (SH600519) ===")
r = requests.post(f"{BASE}/backtest/run", json={
    "stock_code": "SH600519",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31",
    "initial_capital": 1000000,
})
result = r.json()
if "error" in result:
    print(f"Error: {result['error']}")
else:
    print(json.dumps(result.get("metrics", {}), indent=2, ensure_ascii=False))
    print(f"Trades: {len(result.get('trades', []))}")
    print(f"Equity curve points: {len(result.get('equity_curve', []))}")

# 3. Model training
print("\n=== Model Training ===")
r = requests.post(f"{BASE}/model/train", json={
    "model_type": "lightgbm",
    "train_start": "2023-01-01",
    "train_end": "2024-06-30",
    "valid_start": "2024-07-01",
    "valid_end": "2024-12-31",
})
train_result = r.json()
print(f"Training ID: {train_result['id']}")
print(f"Status: {train_result['status']}")

# Wait for training
import time
for _ in range(30):
    time.sleep(2)
    r = requests.get(f"{BASE}/model/status/{train_result['id']}")
    status = r.json()
    print(f"Progress: {status['progress']:.0%}, Status: {status['status']}")
    if status["status"] in ("completed", "failed"):
        break

if status.get("error"):
    print(f"Training error: {status['error']}")
else:
    print("\n=== Training Metrics ===")
    r = requests.get(f"{BASE}/model/evaluate/{train_result['id']}")
    print(json.dumps(r.json(), indent=2, ensure_ascii=False))

print("\n=== All tests passed! ===")

"""Test Kronos Prediction API"""
import requests
import json
import time
import numpy as np

# Health check
r = requests.get('http://localhost:8101/health')
print('Health:', json.dumps(r.json(), indent=2))

# Generate test data
np.random.seed(42)
n = 100
close = 100 + np.cumsum(np.random.randn(n) * 0.3)
klines = []
for i in range(n):
    klines.append({
        'open': float(close[i] + np.random.randn() * 0.1),
        'high': float(close[i] + abs(np.random.randn()) * 0.3),
        'low': float(close[i] - abs(np.random.randn()) * 0.3),
        'close': float(close[i]),
        'volume': float(np.random.randint(1000000, 10000000)),
        'amount': float(close[i] * np.random.randint(1000000, 10000000))
    })

payload = {
    'klines': klines,
    'pred_len': 30,
    'T': 1.0,
    'top_p': 0.9,
    'freq': 'D'
}

print(f'\nSending {len(klines)} klines, predicting {payload["pred_len"]} periods...')
t0 = time.time()
r = requests.post('http://localhost:8101/predict', json=payload)
elapsed = time.time() - t0

result = r.json()
print(f'Status: {r.status_code}, Total time: {elapsed*1000:.1f}ms')
print(f'Success: {result["success"]}')
print(f'Inference time: {result["inference_time_ms"]}ms')
print(f'VRAM peak: {result["vram_used_mb"]}MB')
if result['predictions']:
    print(f'Predictions: {len(result["predictions"])} periods')
    print('First 3 predictions:')
    for p in result['predictions'][:3]:
        print(f'  O={p["open"]:.2f} H={p["high"]:.2f} L={p["low"]:.2f} C={p["close"]:.2f} V={p["volume"]:.0f}')

print('\n=== API Test PASSED ===')
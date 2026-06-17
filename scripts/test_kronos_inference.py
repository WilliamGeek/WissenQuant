"""
Kronos Model Inference Test Script
Tests model loading, GPU inference, and prediction pipeline
"""
import os
import sys

os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

# Add Kronos model dir to path
sys.path.insert(0, '/home/debian/Projects/kronos')

import torch
import numpy as np
import pandas as pd

print('=' * 50)
print('Kronos Model Inference Test')
print('=' * 50)

# Check GPU
print(f'GPU available: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'GPU: {torch.cuda.get_device_name(0)}')
    print(f'VRAM: {round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 1)} GB')

from model import Kronos, KronosTokenizer, KronosPredictor

print('\nLoading Tokenizer...')
tokenizer = KronosTokenizer.from_pretrained("NeoQuasar/Kronos-Tokenizer-base")
print('Tokenizer loaded!')

print('\nLoading Kronos-small model...')
model = Kronos.from_pretrained("NeoQuasar/Kronos-small")
print('Model loaded!')

# Move to GPU
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
model = model.to(device)
tokenizer = tokenizer.to(device)
print(f'Models moved to {device}')

# Check VRAM usage
if torch.cuda.is_available():
    print(f'VRAM used: {round(torch.cuda.memory_allocated() / 1024**3, 2)} GB')

# Create synthetic test data
print('\nCreating synthetic test data...')
np.random.seed(42)
n_samples = 400
dates = pd.date_range('2024-01-01', periods=n_samples, freq='D')
close = 100 + np.cumsum(np.random.randn(n_samples) * 0.5)
df = pd.DataFrame({
    'open': close + np.random.randn(n_samples) * 0.1,
    'high': close + np.abs(np.random.randn(n_samples) * 0.3),
    'low': close - np.abs(np.random.randn(n_samples) * 0.3),
    'close': close,
    'volume': np.random.randint(1000000, 10000000, n_samples).astype(float),
    'amount': close * np.random.randint(1000000, 10000000, n_samples).astype(float)
})

x_timestamp = dates[:200]
y_timestamp = dates[200:260]

print(f'Input data shape: {df.shape}')
print(f'Lookback: {len(x_timestamp)}, Predict: {len(y_timestamp)} periods')

# Create predictor and run inference
print('\nRunning prediction...')
predictor = KronosPredictor(model, tokenizer, max_context=512, device=device)

pred_df = predictor.predict(
    df=df.iloc[:200],
    x_timestamp=x_timestamp,
    y_timestamp=y_timestamp,
    pred_len=60,
    T=1.0,
    top_p=0.9,
    sample_count=1,
    verbose=True
)

print(f'\nPrediction complete!')
print(f'Predicted {len(pred_df)} periods')
print('\nPredicted data (first 5):')
print(pred_df.head())

# Memory cleanup
if torch.cuda.is_available():
    print(f'\nPeak VRAM used: {round(torch.cuda.max_memory_allocated() / 1024**3, 2)} GB')
    torch.cuda.empty_cache()

print('\n=== Kronos Inference Test PASSED ===')
import numpy as np

def add_indicators(df, ma_fast=20, ma_slow=50, rsi_period=14):
    df = df.copy()
    df["ma_fast"] = df["close"].rolling(ma_fast).mean()
    df["ma_slow"] = df["close"].rolling(ma_slow).mean()
    df["vol_avg"] = df["volume"].rolling(ma_fast).mean()
    df["high_20"] = df["close"].rolling(20).max()
    df["high_52w"] = df["close"].rolling(252, min_periods=60).max()

    delta = df["close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(rsi_period).mean()
    avg_loss = loss.rolling(rsi_period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)

    df["rsi"] = 100 - (100 / (1 + rs))
    df["rsi"] = df["rsi"].fillna(50)
    return df

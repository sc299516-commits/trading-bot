import os
import json
import pandas as pd
import pandas_ta as ta
from oandapyV20 import API
from oandapyV20.endpoints.instruments import InstrumentsCandles
from dotenv import load_dotenv

load_dotenv()

access_token = os.getenv('OANDA_API_TOKEN')

def fetch_and_analyze():
    client = API(access_token=access_token)
    # Fetch USD_CHF (250 candles to ensure enough for EMA 50 and BBands)
    params = {"count": 250, "granularity": "M5"}
    r = InstrumentsCandles(instrument="USD_CHF", params=params)
    client.request(r)
    
    candles = r.response['candles']
    df = pd.DataFrame(columns=['Time', 'Open', 'High', 'Low', 'Close'])
    
    for i, c in enumerate(candles):
        if c['complete']:
            price_key = 'mid'
            if 'bid' in c: price_key = 'bid'
            elif 'ask' in c: price_key = 'ask'
            
            df.loc[i] = [
                c['time'],
                float(c[price_key]['o']),
                float(c[price_key]['h']),
                float(c[price_key]['l']),
                float(c[price_key]['c'])
            ]

    df['Open'] = df['Open'].astype(float)
    df['High'] = df['High'].astype(float)
    df['Low'] = df['Low'].astype(float)
    df['Close'] = df['Close'].astype(float)
    
    # Calculate indicators (matching bot.py)
    df["EMA_fast"] = ta.ema(df.Close, length=30)
    df["EMA_slow"] = ta.ema(df.Close, length=50)
    my_bbands = ta.bbands(df.Close, length=15, std=1.5)
    df = df.join(my_bbands)
    
    # Signal Logic
    df['Signal'] = 0
    backcandles = 7
    
    bbl_col = [c for c in df.columns if 'BBL' in c][0]
    bbu_col = [c for c in df.columns if 'BBU' in c][0]
    
    for i in range(backcandles, len(df)):
        df_slice = df.iloc[i - backcandles + 1 : i + 1]
        ema_signal = 0
        if all(df_slice["EMA_fast"] < df_slice["EMA_slow"]):
            ema_signal = 1  # Downtrend
        elif all(df_slice["EMA_fast"] > df_slice["EMA_slow"]):
            ema_signal = 2  # Uptrend
        
        price = df.Close.iloc[i]
        if ema_signal == 2 and price <= df[bbl_col].iloc[i]:
            df.loc[i, 'Signal'] = 2  # Buy
        elif ema_signal == 1 and price >= df[bbu_col].iloc[i]:
            df.loc[i, 'Signal'] = 1  # Sell

    # Convert to CHF/USD for plotting
    df['CHF_USD'] = 1.0 / df['Close']
    
    # Export for plotting
    df[['Time', 'CHF_USD', 'Signal']].to_json('chf_usd_signals.json', orient='records')
    print(f"Processed {len(df)} points with signals.")

if __name__ == "__main__":
    fetch_and_analyze()

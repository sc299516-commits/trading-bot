import os
import sys
import pandas as pd
import pandas_ta as ta
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from oandapyV20 import API
import oandapyV20.endpoints.orders as orders
import oandapyV20.endpoints.trades as trades
from oandapyV20.endpoints.instruments import InstrumentsCandles
from oandapyV20.endpoints.pricing import PricingInfo
from oandapyV20.contrib.requests import MarketOrderRequest, TakeProfitDetails, StopLossDetails
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

access_token = os.getenv('OANDA_API_TOKEN')
accountID = os.getenv('OANDA_ACCOUNT_ID')

def get_candles_frame(client, instrument, count=70, granularity="M5"):
    params = {"count": count, "granularity": granularity}
    r = InstrumentsCandles(instrument=instrument, params=params)
    client.request(r)
    candles = r.response['candles']
    
    df = pd.DataFrame(columns=['Open','Close','High','Low'])
    for i, candle in enumerate(candles):
        if candle['complete']:
            price_key = 'mid'
            if 'bid' in candle: price_key = 'bid'
            elif 'ask' in candle: price_key = 'ask'
            
            df.loc[i, ['Open']] = float(candle[price_key]['o'])
            df.loc[i, ['Close']] = float(candle[price_key]['c'])
            df.loc[i, ['High']] = float(candle[price_key]['h'])
            df.loc[i, ['Low']] = float(candle[price_key]['l'])

    df['Open'] = df['Open'].astype(float)
    df['Close'] = df['Close'].astype(float)
    df['High'] = df['High'].astype(float)
    df['Low'] = df['Low'].astype(float)
    
    # Calculate indicators
    df["ATR"] = ta.atr(df.High, df.Low, df.Close, length=7)
    df["EMA_fast"] = ta.ema(df.Close, length=30)
    df["EMA_slow"] = ta.ema(df.Close, length=50)
    df['RSI'] = ta.rsi(df.Close, length=10)
    my_bbands = ta.bbands(df.Close, length=15, std=1.5)
    df = df.join(my_bbands)
    
    return df

def get_signal(df, current_idx, backcandles=7):
    # EMA check
    df_slice = df.iloc[current_idx - backcandles + 1 : current_idx + 1]
    
    ema_signal = 0
    if all(df_slice["EMA_fast"] < df_slice["EMA_slow"]):
        ema_signal = 1  # Downtrend
    elif all(df_slice["EMA_fast"] > df_slice["EMA_slow"]):
        ema_signal = 2  # Uptrend
    
    # Bollinger Band check
    bbl_col = [c for c in df.columns if 'BBL' in c][0]
    bbu_col = [c for c in df.columns if 'BBU' in c][0]
    
    price = df.Close.iloc[current_idx]
    
    if ema_signal == 2 and price <= df[bbl_col].iloc[current_idx]:
        return 2  # Buy
    if ema_signal == 1 and price >= df[bbu_col].iloc[current_idx]:
        return 1  # Sell
        
    return 0

def trading_job():
    print(f"\n[{datetime.now()}] Starting signal check for all pairs...", flush=True)
    instruments = ["EUR_USD", "EUR_CHF", "USD_CHF"]
    try:
        client = API(access_token=access_token)
        
        for instrument in instruments:
            print(f"--- Checking {instrument} ---", flush=True)
            df = get_candles_frame(client, instrument)
            
            current_idx = len(df) - 1
            signal = get_signal(df, current_idx)
            
            # Get current pricing
            r_price = PricingInfo(accountID=accountID, params={"instruments": instrument})
            client.request(r_price)
            price_info = r_price.response['prices'][0]
            bid = float(price_info['bids'][0]['price'])
            ask = float(price_info['asks'][0]['price'])
            spread = ask - bid
            
            print(f"Signal: {signal}, Bid: {bid}, Ask: {ask}, Spread: {spread:.5f}", flush=True)
            
            if signal != 0:
                # Check open trades specifically for this instrument
                r_trades = trades.OpenTrades(accountID=accountID)
                client.request(r_trades)
                # Filter trades by instrument
                instrument_trades = [t for t in r_trades.response['trades'] if t['instrument'] == instrument]
                open_trades_count = len(instrument_trades)
                
                max_spread = 16e-5
                if open_trades_count == 0 and spread < max_spread:
                    slatr = 1.1 * df.ATR.iloc[current_idx]
                    TPSLRatio = 1.5
                    
                    if signal == 2: # Buy
                        sl = bid - slatr - spread
                        tp = ask + slatr * TPSLRatio + spread
                        mo = MarketOrderRequest(
                            instrument=instrument, units=3000,
                            takeProfitOnFill=TakeProfitDetails(price=tp).data,
                            stopLossOnFill=StopLossDetails(price=sl).data)
                        print(f"Executing BUY for {instrument}: TP={tp:.5f}, SL={sl:.5f}", flush=True)
                    else: # Sell
                        sl = ask + slatr + spread
                        tp = bid - slatr * TPSLRatio - spread
                        mo = MarketOrderRequest(
                            instrument=instrument, units=-3000,
                            takeProfitOnFill=TakeProfitDetails(price=tp).data,
                            stopLossOnFill=StopLossDetails(price=sl).data)
                        print(f"Executing SELL for {instrument}: TP={tp:.5f}, SL={sl:.5f}", flush=True)
                    
                    r_order = orders.OrderCreate(accountID, data=mo.data)
                    client.request(r_order)
                    print(f"Order created for {instrument}: {r_order.response}", flush=True)
                else:
                    print(f"Trade suppressed for {instrument}: Open trades={open_trades_count}, Spread={spread:.5f}", flush=True)
            else:
                print(f"No signal for {instrument}.", flush=True)
            
    except Exception as e:
        print(f"Error: {e}", flush=True)

if __name__ == "__main__":
    trading_job()
    scheduler = BlockingScheduler()
    scheduler.add_job(trading_job, 'interval', minutes=5)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

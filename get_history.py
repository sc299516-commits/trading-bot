import os
import json
import pandas as pd
from oandapyV20 import API
from oandapyV20.endpoints.instruments import InstrumentsCandles
from dotenv import load_dotenv

load_dotenv()

access_token = os.getenv('OANDA_API_TOKEN')

def fetch_data():
    client = API(access_token=access_token)
    # Fetch USD_CHF
    params = {"count": 100, "granularity": "M15"}
    r = InstrumentsCandles(instrument="USD_CHF", params=params)
    client.request(r)
    
    candles = r.response['candles']
    data = []
    for c in candles:
        if c['complete']:
            time = c['time']
            # Using mid prices
            usd_chf = float(c['mid']['c'])
            chf_usd = 1.0 / usd_chf
            data.append({"time": time, "value": chf_usd})
            
    with open('chf_usd_data.json', 'w') as f:
        json.dump(data, f)
    print(f"Saved {len(data)} points to chf_usd_data.json")

if __name__ == "__main__":
    fetch_data()

import json
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime

def plot_signals():
    with open('chf_usd_signals.json', 'r') as f:
        data = json.load(f)
    
    df = pd.DataFrame(data)
    df['Time'] = pd.to_datetime(df['Time'])
    
    plt.figure(figsize=(12, 7))
    
    # Plot the main rate
    plt.plot(df['Time'], df['CHF_USD'], color='#00bcd4', linewidth=1.5, label='CHF/USD Rate', alpha=0.8)
    
    # Highlight signals
    signals = df[df['Signal'] != 0]
    if not signals.empty:
        plt.scatter(signals['Time'], signals['CHF_USD'], color='red', s=40, label='Trading Signal Triggered', zorder=5)
        
        # Add small vertical markers for better visibility
        for idx, row in signals.iterrows():
            plt.axvline(x=row['Time'], color='red', linestyle='--', alpha=0.3, linewidth=0.8)

    plt.title('CHF/USD Exchange Rate with Signal Highlights (Red)')
    plt.xlabel('Time')
    plt.ylabel('CHF/USD')
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.legend()
    plt.tight_layout()
    
    plt.savefig('chf_usd_signals_plot.png')
    print("Plot with highlights saved to chf_usd_signals_plot.png")

if __name__ == "__main__":
    plot_signals()

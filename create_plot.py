import json
import matplotlib.pyplot as plt
from datetime import datetime

def plot_data():
    with open('chf_usd_data.json', 'r') as f:
        data = json.load(f)
    
    times = [datetime.strptime(d['time'], "%Y-%m-%dT%H:%M:%S.%f000Z") for d in data]
    values = [d['value'] for d in data]
    
    plt.figure(figsize=(10, 6))
    plt.plot(times, values, color='#00bcd4', linewidth=2)
    plt.title('CHF/USD FX Rate (15m Candles)')
    plt.xlabel('Time')
    plt.ylabel('CHF/USD')
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.tight_layout()
    
    plt.savefig('chf_usd_plot.png')
    print("Plot saved to chf_usd_plot.png")

if __name__ == "__main__":
    plot_data()

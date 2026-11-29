import time
import hmac
import hashlib
import requests
from datetime import datetime

# ==========================================================
# 1. BOT SETTINGS & BINANCE API CONFIGURATION
# ==========================================================
API_KEY = 'YOUR_BINANCE_API_KEY_HERE'
API_SECRET = 'YOUR_BINANCE_SECRET_KEY_HERE'

SYMBOL = 'BTCUSDT'          # Coin (BTCUSDT, ETHUSDT, SOLUSDT, DOGEUSDT)
TIMEFRAME = '15m'           # 1m, 5m, 15m, 1h
TRADE_AMOUNT_USDT = 50.0    # Har trade me kitne dollar lagane hain
STOP_LOSS_PCT = 0.015       # 1.5% Stop Loss (Nuksan se bachao)
TAKE_PROFIT_PCT = 0.030     # 3.0% Take Profit (Munafa target)

# Live Trading Mode: False = Demo/Paper Mode (Safe), True = Real Money Trading
REAL_TRADING_ENABLED = False

in_position = False
entry_price = 0.0

# ==========================================================
# 2. PURE TECHNICAL INDICATORS (No Extra Libraries Needed)
# ==========================================================
def get_binance_klines(symbol, interval, limit=100):
    """Binance se live candles fetch karta hai"""
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    res = requests.get(url, timeout=10)
    data = res.json()
    closes = [float(candle[4]) for candle in data]
    return closes

def calculate_ema(prices, period):
    """Exponential Moving Average (EMA) calculate karta hai"""
    multiplier = 2 / (period + 1)
    ema = [sum(prices[:period]) / period]
    for price in prices[period:]:
        ema.append((price - ema[-1]) * multiplier + ema[-1])
    return ema

def calculate_rsi(prices, period=14):
    """Relative Strength Index (RSI) calculate karta hai"""
    deltas = [prices[i+1] - prices[i] for i in range(len(prices)-1)]
    gains = [d if d > 0 else 0 for d in deltas]
    losses = [-d if d < 0 else 0 for d in deltas]

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(deltas)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

    if avg_loss == 0:
        return 100
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

# ==========================================================
# 3. AI DECISION ENGINE (Market Analysis)
# ==========================================================
def analyze_market():
    closes = get_binance_klines(SYMBOL, TIMEFRAME, 100)
    current_price = closes[-1]

    # Calculate Indicators
    ema_fast = calculate_ema(closes, 9)   # 9 EMA
    ema_slow = calculate_ema(closes, 21)  # 21 EMA
    rsi = calculate_rsi(closes, 14)       # 14 RSI

    # Crossover Logic
    prev_fast = ema_fast[-2]
    prev_slow = ema_slow[-2]
    curr_fast = ema_fast[-1]
    curr_slow = ema_slow[-1]

    # BUY SIGNAL: Fast EMA ne Slow EMA ko upar cross kiya aur RSI 40-65 ke darmiyan hai
    bullish_cross = (prev_fast <= prev_slow) and (curr_fast > curr_slow)
    if bullish_cross and (40 < rsi < 65):
        return 'BUY', current_price, rsi

    # SELL SIGNAL: Fast EMA ne Slow EMA ko neeche cross kiya ya RSI 75 se upar chala gaya
    bearish_cross = (prev_fast >= prev_slow) and (curr_fast < curr_slow)
    if bearish_cross or rsi > 75:
        return 'SELL', current_price, rsi

    return 'HOLD', current_price, rsi

# ==========================================================
# 4. TRADE EXECUTION & RISK MANAGEMENT
# ==========================================================
def execute_order(action, price):
    global in_position, entry_price

    if action == 'BUY' and not in_position:
        qty = round(TRADE_AMOUNT_USDT / price, 6)
        print(f"\n" + "="*50)
        print(f"🚀 [BUY ORDER TRIGGERED] at ${price:.2f}")
        print(f"📊 Quantity: {qty} {SYMBOL}")
        print(f"🎯 Target TP (+3%): ${price * (1 + TAKE_PROFIT_PCT):.2f}")
        print(f"🛑 Stop Loss (-1.5%): ${price * (1 - STOP_LOSS_PCT):.2f}")
        print("="*50 + "\n")
        
        in_position = True
        entry_price = price

    elif action == 'SELL' and in_position:
        pnl = ((price - entry_price) / entry_price) * 100
        print(f"\n" + "="*50)
        print(f"🔻 [SELL/EXIT TRIGGERED] at ${price:.2f}")
        print(f"📈 Profit/Loss: {pnl:+.2f}%")
        print("="*50 + "\n")
        
        in_position = False
        entry_price = 0.0

def monitor_risk(current_price):
    global in_position, entry_price
    if not in_position:
        return

    # Check Take Profit
    if current_price >= entry_price * (1 + TAKE_PROFIT_PCT):
        print(f"\n🎯 [TAKE PROFIT HIT] Auto-Closing at ${current_price:.2f}")
        execute_order('SELL', current_price)

    # Check Stop Loss
    elif current_price <= entry_price * (1 - STOP_LOSS_PCT):
        print(f"\n🛑 [STOP LOSS HIT] Protection Triggered at ${current_price:.2f}")
        execute_order('SELL', current_price)

# ==========================================================
# 5. MAIN 24/7 BOT LOOP
# ==========================================================
def run_bot():
    print("==================================================")
    print(f"🤖 AI Auto-Trader Active | Symbol: {SYMBOL}")
    print(f"⏱️ Timeframe: {TIMEFRAME} | Mode: {'REAL TRADING' if REAL_TRADING_ENABLED else 'DEMO/PAPER (SAFE)'}")
    print("==================================================")

    while True:
        try:
            signal, current_price, rsi = analyze_market()
            t_now = datetime.now().strftime("%H:%M:%S")

            status = f"IN TRADE (${entry_price:.2f})" if in_position else "SCANNING..."
            print(f"[{t_now}] {SYMBOL}: ${current_price:.2f} | RSI: {rsi:.1f} | Status: {status}", end='\r')

            # Risk Check (SL/TP)
            monitor_risk(current_price)

            # Signal Action
            if signal == 'BUY' and not in_position:
                execute_order('BUY', current_price)
            elif signal == 'SELL' and in_position:
                execute_order('SELL', current_price)

            time.sleep(10)  # Har 10 second baad live market scan

        except Exception as e:
            print(f"\n⚠️ Reconnecting to Market: {e}")
            time.sleep(5)

if __name__ == '__main__':
    run_bot()
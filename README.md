# Trading Bot — Binance Futures Testnet (USDT-M)

A clean Python CLI application to place **Market**, **Limit**, and **Stop-Market** orders on the Binance Futures Testnet. Built with structured separation of concerns: client layer, order logic, validation, logging, and CLI.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (HMAC-SHA256 signing)
│   ├── orders.py          # Order placement logic + OrderResult wrapper
│   ├── validators.py      # CLI input validation
│   └── logging_config.py  # File + console logging setup
├── cli.py                 # Entry point (argparse CLI)
├── logs/
│   └── trading_bot_YYYYMMDD.log
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Keys
1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **API Key** → copy your key and secret

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```
> Only `requests` is required — no third-party Binance SDK needed.

> **Base URL used:** `https://demo-fapi.binance.com` (Binance Futures Demo API)

### 3. Set Credentials (two options)

**Option A — Environment variables (recommended):**
```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

**Option B — Interactive prompt:**  
Just run the bot and it will ask you to type them in.

---

## How to Run

### Market Order (BUY)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --qty 0.001
```

### Market Order (SELL)
```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --qty 0.01
```

### Limit Order (BUY)
```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --qty 0.001 --price 60000
```

### Limit Order (SELL)
```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --qty 0.01 --price 3200
```

### Stop-Market Order (Bonus — SELL trigger)
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.001 --stop-price 60000
```

---

## Sample Output

```
====================================================
  Binance Futures Testnet — Trading Bot
====================================================

  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
────────────────────────────────────────────────────
Enter Binance API Key    : ****
Enter Binance API Secret : ****

  Connecting to Binance Futures Testnet...
  ✓ Connected.

────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────
  Order ID     : 4751823091
  Symbol       : BTCUSDT
  Side         : BUY
  Type         : MARKET
  Status       : FILLED
  Orig Qty     : 0.001
  Executed Qty : 0.001
  Avg Price    : 65234.50
────────────────────────────────────────────────────

  ✅  SUCCESS — Order placed! (ID: 4751823091)

  Log file: logs/trading_bot_20250715.log
```

---

## Logging

All API requests, responses, and errors are logged to `logs/trading_bot_YYYYMMDD.log`.

- **DEBUG** level in file → full request params, raw response bodies
- **INFO** level on console → clean human-readable summaries
- A new log file is created each day (date-stamped)

Sample log files covering a MARKET order, LIMIT order, and STOP_MARKET order are included in `logs/`.

---

## Validation & Error Handling

| Scenario | Behavior |
|---|---|
| Invalid side (e.g., `HOLD`) | Prints validation error, exits cleanly |
| Missing `--price` for LIMIT | Prints validation error, exits cleanly |
| Negative quantity | Prints validation error, exits cleanly |
| API key rejected | Logs API error code + message, exits |
| Network timeout | Logs timeout, exits with error message |
| Testnet unreachable | Ping check catches it before order attempt |

---

## Assumptions

1. **Testnet only** — base URL is hardcoded to `https://testnet.binancefuture.com`. Do not use with mainnet keys.
2. Limit orders use `timeInForce=GTC` (Good Till Cancelled) by default.
3. Quantity precision is passed as-is — Binance may reject if it doesn't match the symbol's step size. Round appropriately (e.g., BTC: 0.001, ETH: 0.01).
4. Credentials are never logged.

---

## Bonus Feature

**STOP_MARKET orders** are supported as a third order type:
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.001 --stop-price 60000
```
This places a stop-market sell that triggers if BTCUSDT drops to 60,000.

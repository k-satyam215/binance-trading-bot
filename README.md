# Binance Futures Testnet Trading Bot

A small, structured Python CLI application to place **MARKET**, **LIMIT**, and (bonus)
**STOP_LIMIT** orders on **Binance USDT-M Futures Testnet**.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py           # Binance client wrapper (+ mock client for --dry-run)
    orders.py            # Order request building + placement logic
    validators.py         # CLI input validation
    logging_config.py     # Rotating file + console logging setup
  cli.py                # CLI entry point (argparse)
  logs/
    trading_bot.log      # All requests / responses / errors are logged here
  requirements.txt
  .env.example
  README.md
```

## Setup

1. **Register on Binance Futures Testnet**: https://testnet.binancefuture.com
   (log in with a GitHub account, then generate an API key/secret from the
   testnet dashboard).

2. **Clone/download this repo**, then create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure credentials**: copy `.env.example` to `.env` and fill in your
   testnet API key/secret:
   ```bash
   cp .env.example .env
   ```

## How to Run

### Place a MARKET order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

### Bonus: STOP_LIMIT order
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 \
    --price 61000 --stop-price 60900
```

### Skip the confirmation prompt (for scripting)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --yes
```

### Dry run (no network calls, simulated response — useful for testing the CLI/logging without touching the API)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run --yes
```

Every run prints:
- an order request summary (symbol, side, type, quantity, price)
- the order response (orderId, status, executedQty, avgPrice)
- a clear `[SUCCESS]` / `[FAILURE]` message

...and appends a detailed record of the request, response, and any errors to
`logs/trading_bot.log`.

## Assumptions

- Only **USDT-M Futures** are supported (not Coin-M or Spot), per the task spec.
- The app assumes the user already has a funded Binance Futures **Testnet**
  account (testnet gives free simulated USDT for testing).
- `LIMIT` orders are placed with `timeInForce=GTC` (Good-Til-Cancelled), since
  the task didn't specify a different policy.
- `STOP_LIMIT` (bonus order type) is implemented as Binance's `STOP` futures
  order type, requiring both `price` and `stop-price`.
- API credentials are read from environment variables (`.env` file) rather
  than passed on the command line, to avoid leaking secrets into shell
  history or process lists.
- The `--dry-run` flag exists purely for local testing/demo purposes (e.g. to
  verify CLI validation and logging behavior without needing live API
  access); it performs no network calls. The log files included in this
  submission from **actual** testnet order placement are named
  `logs/trading_bot.log` (produced by running the commands above with real
  testnet credentials, no `--dry-run` flag).

## Error Handling

- **Invalid input** (bad symbol format, invalid side/type, missing price for
  LIMIT, non-positive quantity, etc.) is caught by `bot/validators.py` before
  any API call is made, and reported clearly to the user.
- **API errors** (e.g. insufficient balance, invalid symbol on Binance's side,
  rate limits) raised by `python-binance` are caught in `bot/client.py` and
  surfaced as a single `ClientError` with a readable message.
- **Network failures** (timeouts, connection errors) are caught the same way,
  so the CLI never crashes with a raw stack trace — it always prints a
  `[FAILURE]` message and logs full details to `logs/trading_bot.log`.

## Logging

Logging is configured once in `bot/logging_config.py` and shared across all
modules:
- Writes to a rotating file (`logs/trading_bot.log`, 5MB x 3 backups) at
  `DEBUG` level — every request, response, and error is recorded there.
- Also prints to the console at `INFO` level, so normal usage isn't noisy.

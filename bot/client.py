"""
Thin wrapper around python-binance's Client, scoped to USDT-M Futures Testnet.

Keeping this as its own layer means orders.py and cli.py never talk to the
Binance SDK directly -- they only talk to BasicFuturesClient. That makes it
easy to swap in a mock for tests or a REST-only implementation later.
"""

from bot.logging_config import get_logger

logger = get_logger()

FUTURES_TESTNET_BASE_URL = "https://demo-fapi.binance.com"


class ClientError(Exception):
    """Raised for any error talking to the Binance API (network, auth, API-level)."""


class FuturesTestnetClient:
    """Wraps python-binance for USDT-M Futures Testnet order placement."""

    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise ClientError(
                "Missing API credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET "
                "(see .env.example)."
            )

        try:
            # Imported here so the whole module doesn't hard-fail to import
            # if python-binance isn't installed yet (e.g. during --dry-run demos).
            from binance.client import Client

            # Binance retired the old testnet.binancefuture.com UI/API in favor
            # of the "Demo Trading" API at demo-fapi.binance.com. We do NOT rely
            # on python-binance's built-in testnet=True flag (it may still point
            # at the legacy host); instead we explicitly set the futures base URL.
            self._client = Client(api_key, api_secret)
            self._client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"
            logger.info("Initialized Binance Futures Demo Trading client (base_url=%s)",
                        FUTURES_TESTNET_BASE_URL)
        except ImportError as exc:
            raise ClientError(
                "python-binance is not installed. Run: pip install -r requirements.txt"
            ) from exc

    def create_order(self, **kwargs) -> dict:
        """
        Place a futures order. kwargs are passed straight through to
        futures_create_order (symbol, side, type, quantity, price, timeInForce, ...).
        """
        logger.info("Sending order request: %s", kwargs)
        try:
            response = self._client.futures_create_order(**kwargs)
            logger.info("Order response received: %s", response)
            return response
        except Exception as exc:  # noqa: BLE001 - we deliberately catch broadly here
            self._handle_exception(exc, kwargs)

    def _handle_exception(self, exc: Exception, request: dict):
        """Translate SDK/network exceptions into a single ClientError, logging details."""
        try:
            from binance.exceptions import BinanceAPIException, BinanceOrderException
        except ImportError:
            BinanceAPIException = BinanceOrderException = ()  # type: ignore

        if isinstance(exc, (BinanceAPIException, BinanceOrderException)):
            logger.error("Binance API error for request %s: %s", request, exc)
            raise ClientError(f"Binance API error: {exc}") from exc

        # Covers requests.exceptions.ConnectionError, Timeout, etc.
        logger.error("Network/unexpected error for request %s: %s", request, exc)
        raise ClientError(f"Network or unexpected error: {exc}") from exc


class MockFuturesClient:
    """
    A drop-in stand-in for FuturesTestnetClient that simulates Binance responses
    without any network access. Used only when the CLI is run with --dry-run,
    e.g. for local testing or generating example log output.
    """

    def __init__(self, *_, **__):
        logger.info("Initialized MOCK Futures Testnet client (--dry-run mode, no network calls)")
        self._order_id_seq = 1000000

    def create_order(self, **kwargs) -> dict:
        logger.info("Sending order request: %s", kwargs)
        self._order_id_seq += 1
        price = kwargs.get("price") or "0"
        response = {
            "orderId": self._order_id_seq,
            "symbol": kwargs.get("symbol"),
            "status": "FILLED" if kwargs.get("type") == "MARKET" else "NEW",
            "side": kwargs.get("side"),
            "type": kwargs.get("type"),
            "origQty": str(kwargs.get("quantity")),
            "executedQty": str(kwargs.get("quantity")) if kwargs.get("type") == "MARKET" else "0",
            "avgPrice": price if kwargs.get("type") == "MARKET" else "0",
            "price": price,
        }
        logger.info("Order response received: %s", response)
        return response

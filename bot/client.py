"""
client.py — Low-level Binance Futures Testnet REST client.
Handles authentication (HMAC-SHA256), request signing, and raw HTTP calls.
"""

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logger

BASE_URL = "https://demo-fapi.binance.com"
logger = setup_logger("client")


class BinanceClientError(Exception):
    """Raised for Binance API-level errors (non-2xx or error JSON)."""


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str):
        self.api_key = api_key
        self.api_secret = api_secret
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised (testnet).")

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign(self, params: Dict[str, Any]) -> str:
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        params = params or {}

        if signed:
            params["timestamp"] = self._timestamp()
            params["recvWindow"] = 10000
            params["signature"] = self._sign(params)

        url = f"{BASE_URL}{endpoint}"
        logger.debug("REQUEST  %s %s | params=%s", method.upper(), url, params)

        try:
            if method.upper() == "GET":
                resp = self.session.get(url, params=params, timeout=10)
            elif method.upper() == "POST":
                resp = self.session.post(url, data=params, timeout=10)
            elif method.upper() == "DELETE":
                resp = self.session.delete(url, params=params, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

        except requests.exceptions.ConnectionError as exc:
            logger.error("Network failure: %s", exc)
            raise BinanceClientError(f"Network failure: {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, url)
            raise BinanceClientError("Request timed out.") from None

        logger.debug("RESPONSE %s | body=%s", resp.status_code, resp.text[:500])

        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response: %s", resp.text[:200])
            raise BinanceClientError(f"Non-JSON response (HTTP {resp.status_code}).")

        # Binance returns error dicts even on 200 sometimes
        if isinstance(data, dict) and "code" in data and data["code"] < 0:
            logger.error("API error %s: %s", data.get("code"), data.get("msg"))
            raise BinanceClientError(
                f"API error {data.get('code')}: {data.get('msg')}"
            )

        if not resp.ok:
            raise BinanceClientError(
                f"HTTP {resp.status_code}: {data}"
            )

        return data

    # ------------------------------------------------------------------ #
    #  Public API methods                                                  #
    # ------------------------------------------------------------------ #

    def ping(self) -> bool:
        """Test connectivity."""
        try:
            self._request("GET", "/fapi/v1/ping")
            logger.info("Ping successful.")
            return True
        except BinanceClientError:
            return False

    def get_exchange_info(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_account(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **kwargs) -> Dict[str, Any]:
        """
        Place a futures order. kwargs are passed directly as API params.
        Required: symbol, side, type, quantity.
        """
        return self._request("POST", "/fapi/v1/order", params=kwargs, signed=True)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def get_open_orders(self, symbol: Optional[str] = None) -> Any:
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)

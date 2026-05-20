from dataclasses import dataclass
from decimal import Decimal

import httpx

from app.config import get_settings
from app.services.ton_comment import decode_comment_from_message


@dataclass(frozen=True)
class IncomingTonTransfer:
    tx_hash: str
    amount_ton: Decimal
    comment: str | None


def _normalize_tx_hash(raw: object) -> str | None:
    if raw is None:
        return None
    if isinstance(raw, dict):
        raw = raw.get("hash") or raw.get("tx_hash")
    if not raw:
        return None
    return str(raw).strip()


class ToncenterClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._address = settings.ton_deposit_address
        self._api_key = settings.toncenter_api_key
        self._base_url = "https://toncenter.com/api/v2"

    async def fetch_incoming_transfers(self, limit: int = 50) -> list[IncomingTonTransfer]:
        if not self._address:
            return []

        headers: dict[str, str] = {}
        if self._api_key:
            headers["X-API-Key"] = self._api_key

        params = {"address": self._address, "limit": limit, "archival": "true"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self._base_url}/getTransactions",
                params=params,
                headers=headers,
            )
            response.raise_for_status()
            payload = response.json()

        if not payload.get("ok"):
            raise RuntimeError(payload.get("error", "Toncenter request failed"))

        transfers: list[IncomingTonTransfer] = []
        for tx in payload.get("result", []):
            in_msg = tx.get("in_msg") or {}
            if not in_msg:
                continue

            value = in_msg.get("value")
            if value is None or int(value) <= 0:
                continue

            tx_hash = _normalize_tx_hash(tx.get("transaction_id")) or _normalize_tx_hash(
                tx.get("hash")
            )
            if not tx_hash:
                continue

            comment = decode_comment_from_message(
                in_msg.get("message"),
                in_msg.get("msg_data"),
            )
            amount_ton = Decimal(value) / Decimal("1000000000")
            transfers.append(
                IncomingTonTransfer(
                    tx_hash=tx_hash,
                    amount_ton=amount_ton,
                    comment=comment,
                )
            )

        return transfers

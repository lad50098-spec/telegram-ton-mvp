import base64
import binascii


def encode_text_comment_payload(comment: str) -> str:
    """Encode TON text comment (opcode 0 + utf-8) as base64 for wallet payload."""
    payload = b"\x00\x00\x00\x00" + comment.encode("utf-8")
    return base64.b64encode(payload).decode("ascii")


def decode_comment_from_message(message: str | None, msg_data: str | None = None) -> str | None:
    if message:
        return message.strip() or None

    if not msg_data:
        return None

    try:
        raw = bytes.fromhex(msg_data) if msg_data.startswith("0") else binascii.unhexlify(msg_data)
    except (ValueError, binascii.Error):
        return None

    if len(raw) >= 4 and raw[:4] == b"\x00\x00\x00\x00":
        try:
            return raw[4:].decode("utf-8").strip() or None
        except UnicodeDecodeError:
            return None
    return None

"""PostOffice module: mailbox allocation, message deposit/pickup, TTL expiry, size limits."""
import time
import uuid
from typing import Dict, List, Optional


class PostOffice:
    def __init__(self, max_message_size: int = 1024, default_ttl: int = 3600):
        self._mailboxes: Dict[str, dict] = {}
        self._max_message_size = max_message_size
        self._default_ttl = default_ttl

    def allocate_mailbox(self, name: str) -> str:
        if name in self._mailboxes:
            raise ValueError(f"Mailbox '{name}' already exists")
        mb_id = str(uuid.uuid4())
        self._mailboxes[name] = {"id": mb_id, "messages": [], "created_at": time.time()}
        return mb_id

    def deposit(self, mailbox_name: str, message: str, ttl: Optional[int] = None) -> str:
        mb = self._get_mailbox(mailbox_name)
        if len(message.encode("utf-8")) > self._max_message_size:
            raise ValueError(f"Message exceeds max size of {self._max_message_size} bytes")
        msg_id = str(uuid.uuid4())
        effective_ttl = ttl if ttl is not None else self._default_ttl
        entry = {"id": msg_id, "body": message, "deposited_at": time.time(), "expires_at": time.time() + effective_ttl}
        mb["messages"].append(entry)
        return msg_id

    def pickup(self, mailbox_name: str, message_id: str) -> dict:
        mb = self._get_mailbox(mailbox_name)
        now = time.time()
        mb["messages"] = [m for m in mb["messages"] if m["expires_at"] > now]
        for m in mb["messages"]:
            if m["id"] == message_id:
                mb["messages"].remove(m)
                return m
        raise KeyError(f"Message '{message_id}' not found")

    def list_messages(self, mailbox_name: str) -> List[dict]:
        mb = self._get_mailbox(mailbox_name)
        now = time.time()
        mb["messages"] = [m for m in mb["messages"] if m["expires_at"] > now]
        return list(mb["messages"])

    def _get_mailbox(self, name: str) -> dict:
        if name not in self._mailboxes:
            raise KeyError(f"Mailbox '{name}' not found")
        return self._mailboxes[name]

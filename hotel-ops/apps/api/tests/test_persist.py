import os
from pathlib import Path

from hotelops_api.persist import apply_snapshot, load_store, save_store, snapshot_dict
from hotelops_api.security import hash_password
from hotelops_api.store import Store


def test_snapshot_roundtrip(tmp_path: Path, monkeypatch: object) -> None:
    db = tmp_path / "hotelops.db"
    monkeypatch.setenv("HOTELOPS_DATA_PATH", str(db))

    first = Store()
    first.seed(password_hash=hash_password("password"))
    first.add_chat(
        property_id=next(iter(first.properties)),
        user_id=next(iter(first.users_by_email.values())).id,
        display_name="Dana Supervisor",
        body="persisted hello",
    )
    assert save_store(first) is True
    assert db.exists()

    second = Store()
    assert load_store(second) is True
    assert any(m.body == "persisted hello" for m in second.chat_messages)
    assert len(second.locations) == len(first.locations)
    assert "supervisor@example.com" in second.users_by_email


def test_memory_path_skips_io(monkeypatch: object) -> None:
    monkeypatch.setenv("HOTELOPS_DATA_PATH", "memory")
    s = Store()
    s.seed(password_hash=hash_password("password"))
    assert save_store(s) is False
    assert load_store(Store()) is False


def test_snapshot_dict_keys() -> None:
    s = Store()
    s.seed(password_hash=hash_password("password"))
    payload = snapshot_dict(s)
    apply_snapshot(Store(), payload)
    assert "properties" in payload
    assert "_chat_seq" in payload

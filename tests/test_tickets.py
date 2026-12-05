"""Tests for the ticket store + transcript builder (bot/tickets.py).

No live Discord: store behaviour and transcript text only.
"""
from bot.tickets import (TicketStore, build_transcript,
                         ticket_channel_name)


def test_open_list_close_ticket():
    store = TicketStore(":memory:")
    t = store.open_ticket(1, 500, 100, "Need help")
    assert t["status"] == "open"
    assert t["reason"] == "Need help"
    assert store.get_ticket_by_channel(500)["id"] == t["id"]
    assert store.get_open_ticket_for_user(1, 100)["id"] == t["id"]
    assert len(store.list_open_tickets(1)) == 1
    closed = store.close_ticket(t["id"])
    assert closed["status"] == "closed"
    assert closed["closed_at"]
    assert store.get_ticket_by_channel(500) is None
    assert store.list_open_tickets(1) == []
    assert store.close_ticket(t["id"]) is None  # already closed
    store.close()


def test_one_open_ticket_per_user_per_guild():
    store = TicketStore(":memory:")
    store.open_ticket(1, 500, 100, "first")
    store.open_ticket(1, 501, 100, "second")
    assert store.get_open_ticket_for_user(1, 100)["reason"] == "second"
    assert len(store.list_open_tickets(1)) == 2
    store.close()


def test_ticket_channel_name_is_discord_safe():
    assert ticket_channel_name("Cool User!", 3) == "ticket-cool-user-3"
    assert ticket_channel_name("!!!", 1) == "ticket-user-1"
    assert ticket_channel_name("a" * 40, 2).startswith("ticket-")


def test_build_transcript():
    messages = [
        {"author": "alice", "created_at": "2026-12-06T10:00:00",
         "content": "Hello, I need help", "attachments": []},
        {"author": "mod", "created_at": "2026-12-06T10:01:00",
         "content": "Sure — what happened?", "attachments": ["http://x/pic.png"]},
        {"author": "alice", "created_at": "2026-12-06T10:02:00",
         "content": "", "attachments": []},
    ]
    text = build_transcript("ticket-alice-1", messages)
    assert "ticket-alice-1" in text
    assert "Messages: 3" in text
    assert "alice: Hello, I need help" in text
    assert "mod: Sure — what happened?" in text
    assert "attached: http://x/pic.png" in text
    assert "(no text)" in text


def test_build_transcript_empty():
    text = build_transcript("ticket-x-9", [])
    assert "Messages: 0" in text

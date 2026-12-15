# -*- coding: utf-8 -*-
"""Smoke-test черновиков заказов, напоминаний, прав владельца и остатков.
Запуск: PYTHONPATH=. MISHKA_DB_PATH=/tmp/mishka_verify.db python scripts/verify_order_drafts.py
"""
from order_drafts import (
    save_order_draft, list_my_order_drafts, due_order_drafts,
    mark_order_draft_reminded, convert_latest_order_draft,
)
from audit_store import save_client_draft, delete_client_draft
from stock_service import set_stock_levels, reserve_stock_for_order
from db_layer import init_db_and_migrate

init_db_and_migrate()
actor = {"id": "991001", "role": "partner", "email": "draft-test@example.invalid"}
draft = save_order_draft(actor, {"total_sum": 12500, "state": {"items": [{"name": "Тест", "qty": 1}]}})
assert len(list_my_order_drafts(actor)) == 1
assert due_order_drafts(now=draft["started_ts"] + 3601)
mark_order_draft_reminded(draft["draft_id"], 1, now=draft["started_ts"] + 3601)
assert due_order_drafts(now=draft["started_ts"] + 3601 + 7201)
assert convert_latest_order_draft(actor, "VERIFY-ORDER")
assert not list_my_order_drafts(actor)

legacy = save_client_draft({"user_id": "991002", "title": "Legacy draft"})
try:
    save_client_draft({"user_id": "991003", "draft_id": legacy["draft_id"], "title": "Takeover"})
    raise AssertionError("Legacy draft ownership check failed")
except PermissionError:
    pass
assert not delete_client_draft(legacy["draft_id"], user_id="991003")
assert delete_client_draft(legacy["draft_id"], user_id="991002")

set_stock_levels("VERIFY-SKU", name="Тестовый товар", stock_qty=2)
reserve_stock_for_order("VERIFY-1", [{"item_key": "VERIFY-SKU", "name": "Тестовый товар", "qty": 2, "category": "caisson"}])
try:
    reserve_stock_for_order("VERIFY-2", [{"item_key": "VERIFY-SKU", "name": "Тестовый товар", "qty": 1, "category": "caisson"}])
    raise AssertionError("Stock oversell protection failed")
except ValueError:
    pass
print("OK: order drafts, 1/3/6h reminder schedule, ownership isolation and stock protection")

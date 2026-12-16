#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Инварианты логики «1/2 дома» и адаптера (как в calc_well до/после обновления сборок)."""
from collections import defaultdict

from calc_well import get_well_items


def sums(equip_type, houses_count):
    data = {
        "equip_type": equip_type,
        "chosen_kesson": "kesson_m1",
        "chosen_tank": "tank_100vt" if equip_type == "kesson_ga" else "tank_8bw",
        "chosen_pump": "pump_none",
        "depth": 40,
        "distance": 15,
        "distance_2": 20,
        "houses_count": houses_count,
        "include_heat_cable": True,
        "heat_houses": list(range(1, houses_count + 1)),
        "heat_cable_length": 3 * houses_count,
        "price_tier": "dealer",
    }
    acc = defaultdict(float)
    for it in get_well_items(data):
        acc[it["item_key"]] += float(it["qty"])
    return dict(acc)


def assert_eq(label, got, expect):
    if got != expect:
        raise SystemExit(f"FAIL {label}: got {got}, want {expect}")


def main():
  for equip in ("kesson_ga", "kesson_vfd"):
    m1 = sums(equip, 1)
    m2 = sums(equip, 2)
    assert_eq(f"{equip} tee 1 house", m1.get("pnd_tee_32", 0), 0)
    assert_eq(f"{equip} tee 2 houses", m2.get("pnd_tee_32", 0), 1)
    assert_eq(f"{equip} reduct 1 house", m1.get("pnd_reduct_32_20", 0), 1)
    assert_eq(f"{equip} reduct 2 houses", m2.get("pnd_reduct_32_20", 0), 2)
    assert_eq(f"{equip} NR 1 house", m1.get("pnd_coupling_32_1_nr", 0), 2)
    assert_eq(f"{equip} NR 2 houses", m2.get("pnd_coupling_32_1_nr", 0), 4)
    assert_eq(f"{equip} valve 1 house", m1.get("valve_brass_1", 0), 1)
    assert_eq(f"{equip} valve 2 houses", m2.get("valve_brass_1", 0), 2)
    assert_eq(f"{equip} heat kit 1 house", m1.get("heat_cable_kit", 0), 1)
    assert_eq(f"{equip} heat kit 2 houses", m2.get("heat_cable_kit", 0), 2)
  assert_eq("kesson no PVS on kesson_ga", sums("kesson_ga", 1).get("cable_pvs_3x2_5", 0), 0)

  a1 = sums("adapter", 1)
  a2 = sums("adapter", 2)
  assert_eq("adapter HP 1 house", a1.get("pnd_coupling_32_1_hp", 0), 4)
  assert_eq("adapter HP 2 houses", a2.get("pnd_coupling_32_1_hp", 0), 5)
  assert_eq("adapter valve 2 houses", a2.get("valve_brass_1", 0), 2)
  assert_eq("adapter PVS 1 house", a1.get("cable_pvs_3x2_5", 0), 15)
  print("OK: multi-house and adapter rules")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
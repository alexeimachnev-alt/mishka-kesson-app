#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сверка эталонных сумм сборок кессона (см. bundle_reference в calc_well).

Эталон ГА: УТ-435 «Кессон с гидробаком» — 62 894 ₽.
Эталон ЧП: УТ-435 «Кессон с Частотным Преобразователем» — 61 806 ₽.
(1 м трассы/глубины в bundle_reference, бак 100VT / 8BW.)
"""
from calc_well import get_well_items

EXPECTED = {"kesson_ga": 62894, "kesson_vfd": 61806}
TANKS = {"kesson_ga": "tank_100vt", "kesson_vfd": "tank_8bw"}


def main():
    ok = True
    for equip, expect in EXPECTED.items():
        items = get_well_items({
            "equip_type": equip,
            "chosen_kesson": "kesson_m1",
            "chosen_tank": TANKS[equip],
            "chosen_pump": "pump_none",
            "depth": 1,
            "distance": 1,
            "houses_count": 1,
            "bundle_reference": True,
            "price_tier": "dealer",
        })
        total = round(sum(i["qty"] * i["price"] for i in items))
        if total != expect:
            ok = False
            print(f"FAIL {equip}: {total} != {expect}")
        else:
            print(f"OK {equip}: {total} ₽")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сверка эталонных сумм, количества и порядка строк сборок кессона (см. bundle_reference в calc_well).

Эталон ГА: УТ-435 «Кессон с гидробаком» — 35 позиций, 62 894 ₽.
Эталон ЧП: УТ-435 «Кессон с Частотным Преобразователем» — 30 позиций, 61 806 ₽.
(1 м трассы/глубины в bundle_reference, бак 100VT / 8BW.)
"""
from calc_well import get_well_items

EXPECTED = {
    "kesson_ga": (62894, 35),
    "kesson_vfd": (61806, 30),
}
TANKS = {"kesson_ga": "tank_100vt", "kesson_vfd": "tank_8bw"}

EXPECTED_TRENCH_TAIL = [
    "pipe_pnd_20",
    "pnd_coupling_32_32",
    "pnd_reduct_32_20",
    "pnd_coupling_32_1_nr",
    "valve_brass_1",
    "check_valve_1",
    "pnd_coupling_32_1_nr",
    "well_head_osp",
    "pnd_elbow_32_32",
    "cable_clamp_4mm",
    "rope_3mm_304",
    "pipe_pnd_32",
    "plug_16a",
]


def main():
    ok = True
    for equip, (expect_total, expect_count) in EXPECTED.items():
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
        keys = [i["item_key"] for i in items]
        trench_slice = keys[22:35] if equip == "kesson_ga" else keys[13:26]
        if total != expect_total or len(items) != expect_count or trench_slice != EXPECTED_TRENCH_TAIL:
            ok = False
            print(
                f"FAIL {equip}: total={total} (want {expect_total}), "
                f"count={len(items)} (want {expect_count}), "
                f"trench_ok={trench_slice == EXPECTED_TRENCH_TAIL}"
            )
        else:
            print(f"OK {equip}: {len(items)} поз., {total} ₽")

    vfd_default = get_well_items({
        "equip_type": "kesson_vfd",
        "chosen_kesson": "kesson_m1",
        "chosen_pump": "pump_none",
        "depth": 1,
        "distance": 1,
        "houses_count": 1,
        "bundle_reference": True,
        "price_tier": "dealer",
    })
    vfd_def_total = round(sum(i["qty"] * i["price"] for i in vfd_default))
    if vfd_def_total != 61806 or vfd_default[-1]["item_key"] != "tank_8bw":
        ok = False
        print(f"FAIL kesson_vfd default tank: total={vfd_def_total}, last={vfd_default[-1]['item_key']}")
    else:
        print(f"OK kesson_vfd default tank: tank_8bw, {vfd_def_total} ₽")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

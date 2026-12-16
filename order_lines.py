"""Состав сметы. Клиент определяет количество, сервер — цены и номенклатуру."""
import math
from calc_well import HEAT_KEYS, price_heat_set
from uuid import uuid4

from calc_module import (OrderValidationError, tag_item_category, ITEM_TRANSLATIONS,
                         recompute_order_composition_flags, _resolve_inclusion_flags,
                         apply_personal_modifier_to_items)
from warehouse_items import is_physical_goods_item, initial_collected_flags

SYSTEM = {'delivery_truck_fee', 'referral_wallet_bonus', 'work_distance_over_150km'}


def number(value, label, digits=3):
    try:
        if isinstance(value, bool):
            raise ValueError
        n = float(value)
        if math.isfinite(n) and 0 <= n <= 1e9 and n == round(n, digits):
            return n
    except (TypeError, ValueError, OverflowError):
        pass
    raise OrderValidationError(f'Проверьте {label}')


def routes(data, required=False):
    count = data.get('houses_count', 1)
    if str(count) not in ('1', '2'):
        raise OrderValidationError('Укажите один или два дома')
    count = int(count)
    vals = data.get('distances')
    if vals is None or vals == []:
        vals = [data.get('distance'), data.get('distance_2')][:count]
    if not isinstance(vals, list) or len(vals) != count:
        raise OrderValidationError('Укажите расстояние для каждого дома')
    return [number(v if required or v not in (None, '') else 0,
                   f'расстояние до дома №{i+1}. Если трассы нет, введите 0')
            for i, v in enumerate(vals)]


def catalog(tier='dealer'):
    from admin_config import get_full_config
    from well_bundle_items import ITEM_NAMES, METER_KEYS
    cfg = get_full_config()
    rows = {}
    def add(key, row, work=False):
        if not key or key in SYSTEM or key == 'pump_none':
            return
        rows[key] = tag_item_category(dict(item_key=key, name=row['name'],
            unit=row.get('unit') or ('м' if key in METER_KEYS or key == 'pipe_pnd_25' else 'шт'),
            price=float(row['price']), is_work=work))
    for row in cfg['extra_catalog'] + cfg['custom_bundle_items']:
        add(row['code'], row)
    for key, price in cfg['prices'].items():
        if key in rows:
            rows[key]['price'] = float(price)
        else:
            name = ITEM_NAMES.get(key) or ITEM_TRANSLATIONS.get(key, {}).get('ru')
            if name:
                add(key, dict(name=name, price=price))
    for group in ('pump_catalog', 'tank_catalog', 'kesson_models'):
        for key, row in cfg[group].items():
            field = 'retail_price' if tier == 'retail' else 'dealer_price'
            add(key, dict(row, price=row.get(field, row['price'])))
    for row in cfg['services_catalog']:
        add(row['code'], row, True)
    return rows


def checkout(data):
    from calc_well import get_well_items, group_pipes
    raw = data.get('items')
    if raw is not None and not isinstance(raw, list):
        raise OrderValidationError('Неверный список позиций')
    if any(not isinstance(x, dict) for x in raw or []):
        raise OrderValidationError('Неверная позиция')
    goods, works = _resolve_inclusion_flags(data)
    rows = catalog(data.get('price_tier'))
    base = []
    if goods and data.get('mode', 'well') not in ('extras', 'septic', 'storm', 'drainage'):
        params = dict(data, distances=routes(data, True), bundle_reference=False)
        base = get_well_items(params)
        selected = next((x['heat_houses'] for x in base if x.get('heat_houses')), [])
        data['heat_houses'] = selected
        for line in base:
            rows[line['item_key']] = tag_item_category(line)
    result = []
    materials = base if raw is None else raw
    services = data.get('works_items')
    if services is None:
        services = raw or []
    for work, source in ((False, materials if goods else []), (True, services)):
        if work and not works:
            continue
        if not isinstance(source, list):
            raise OrderValidationError('Неверный список позиций')
        for line in source:
            if not isinstance(line, dict):
                raise OrderValidationError('Неверная позиция')
            key = line.get('item_key') or line.get('code') or line.get('itemKey')
            if not isinstance(key, str):
                raise OrderValidationError('Отсутствует код позиции')
            if key in SYSTEM:
                continue
            ref = rows.get(key)
            if ref is None:
                raise OrderValidationError(f'Позиция отсутствует в каталоге: {key}')
            if ref['is_work'] != work:
                continue
            qty = number(line.get('qty'), 'количество')
            if qty:
                result.append(dict(ref, qty=qty))
    return price_heat_set(group_pipes(result, keep_single=True))


def locked(order):
    total = float(order.get('total_sum') or 0)
    return (order.get('status') in ('paid', 'cancelled') or order.get('payment_status') == 'paid'
            or (total > 0 and float(order.get('paid_confirmed') or 0) >= total))


def addition(order, data):
    kind = data.get('kind')
    qty = number(data.get('qty'), 'количество')
    if not qty:
        raise OrderValidationError('Количество должно быть больше нуля')
    if kind == 'catalog' and isinstance(data.get('code'), str):
        raw = order.get('raw_data') or {}
        row = catalog(raw.get('price_tier')).get(data.get('code'))
        if not row:
            raise OrderValidationError('Позиция отсутствует в каталоге')
        return apply_personal_modifier_to_items([dict(row, qty=qty)], order.get('modifier_pct'),
                                                order.get('category_modifiers'))[0]
    name = str(data.get('name') or '').strip()
    unit = str(data.get('unit') or 'шт').strip()
    if kind not in ('market', 'work') or not 1 <= len(name) <= 150 or not 1 <= len(unit) <= 12 or any(
            c in name + unit for c in '<>&\r\n') or name.startswith(('[Работа]', '=', '+', '-', '@')):
        raise OrderValidationError('Проверьте название и единицу измерения')
    price = number(data.get('price'), 'цену', 2)
    if not price:
        raise OrderValidationError('Цена должна быть больше нуля')
    return tag_item_category(dict(item_key=kind+'_'+uuid4().hex, price=price, qty=qty, unit=unit,
        name=('[Куплено на объекте] ' if kind == 'market' else '') + name,
        category=kind, is_work=kind == 'work',
        provided_by='Покупка на объекте' if kind == 'market' else 'Бригада'))


def change(order, data, admin):
    if locked(order):
        raise OrderValidationError('Оплаченный или отменённый заказ закрыт для изменений')
    items = list(order['items'])
    flags = list(order.get('collected') or [])[:len(items)]
    flags.extend(initial_collected_flags(items)[len(flags):])
    if data.get('kind') == 'edit':
        idx = data.get('index')
        if not admin or type(idx) != int or not 0 <= idx < len(items):
            raise OrderValidationError('Нельзя изменить позицию')
        row = items[idx]
        if row.get('item_key') in SYSTEM or row.get('category') in ('bonus','delivery'):
            raise OrderValidationError('Служебная строка')
        qty = number(data.get('qty'), 'количество')
        if qty:
            items[idx] = dict(row, qty=qty)
            flags[idx] = not is_physical_goods_item(row)
        else:
            items.pop(idx)
            flags.pop(idx)
    else:
        row = addition(order, data)
        items.append(row)
        flags.append(not is_physical_goods_item(row))
    if row.get('item_key') in HEAT_KEYS:
        heat = [it for it in items if it['item_key'] in HEAT_KEYS]
        base = price_heat_set(heat)
        for line in base:
            line.pop('base_price', None)
            line.pop('_modifier_applied', None)
        priced = iter(apply_personal_modifier_to_items(base, order.get('modifier_pct'),
                                                       order.get('category_modifiers')))
        items = [next(priced) if it['item_key'] in HEAT_KEYS else it for it in items]
    if row.get('is_work'):
        from delivery_module import apply_works_distance_surcharge_to_items
        flags = [flag for flag, it in zip(flags, items) if it.get('item_key') != 'work_distance_over_150km']
        items, surcharge = apply_works_distance_surcharge_to_items(items, order.get('raw_data') or order)
        if surcharge:
            flags.append(True)
    normal = [it for it in items if it.get('item_key') not in SYSTEM]
    total = round(sum(it['price'] * it['qty'] for it in items), 2)
    if not normal or total < float(order.get('paid_confirmed') or 0):
        raise OrderValidationError('Пустая смета или сумма меньше уже внесённой оплаты')
    goods = sum(it['price'] * it['qty'] for it in normal if not it.get('is_work'))
    works = sum(it['price'] * it['qty'] for it in items if it.get('is_work'))
    order.update(items=items, collected=flags, total_sum=total, goods_subtotal=round(goods,2),
                 works_subtotal=round(works,2), **recompute_order_composition_flags(items))
    if row.get('is_work'):
        order['works_agreed'] = False
    if order.get('status') == 'completed':
        order['status'] = 'active'
    order['lines_rev'] = order.get('lines_rev', 0) + 1
    return row

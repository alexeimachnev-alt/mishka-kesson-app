"""Run with PYTHONPATH=. python scripts/verify_order_lines.py. No real orders or notifications."""
from contextlib import ExitStack
from math import ceil
from unittest.mock import patch
from flask import Flask
from importlib import import_module
api = import_module("blueprints.orders_bp")
from calc_well import get_well_items
from order_lines import checkout, catalog
from stock_service import _aggregate_physical_items
from mounting_card_excel import card_dict_from_order, build_mounting_card_xlsx_bytes
from mounting_card_pdf import build_mounting_card_pdf_bytes

pipe = "pipe_pnd_32"
def amount(lines):
    return sum(x['qty'] for x in lines if x['item_key'] == pipe)


def run():
    app = Flask(__name__)
    app.register_blueprint(api.orders_bp)
    app.testing = True
    client = app.test_client()
    with ExitStack() as stack:
        for target in ['calc_module.sync_to_google_sheet', 'calc_module.persist_active_orders',
                       'blueprints.orders_bp.persist_active_orders', 'blueprints.orders_bp.load_ios_users',
                       'blueprints.orders_bp.log_audit_event', 'ios_push.send_push_to_emails',
                       'ios_push.send_push_to_email', 'retention_worker.clear_abandoned_cart']:
            stack.enter_context(patch(target))
        stack.enter_context(patch.object(api, 'TELEGRAM_ACTIVE', False))
        stack.enter_context(patch.dict(api.ACTIVE_ORDERS, {}, clear=True))
        actor = stack.enter_context(patch.object(api, 'resolve_authenticated_actor', return_value=None))
        reserve = stack.enter_context(patch.object(api, 'sync_stock_on_order_items_changed'))
        for route in ['/api/miniapp_order', '/api/android/create_order']:
            for missing in [{}, {'distance':''}, {'distance':-2}, {'houses_count':2,'distances':[0]},
                            {'distances':[None]}, {'distance':'nan'}, {'distance':False}]:
                assert client.post(route, json=missing).status_code == 400
            for equip in ['adapter','kesson_vfd','kesson_ga']:
                params = dict(equip_type=equip, depth=55, distance=0)
                assert amount(get_well_items(params)) == 55
                assert amount(get_well_items(dict(params, houses_count=2, distances=[0, 1.5]))) == 60
                for depth, distances, expected in [(11, [12], 25), (12, [14], 30),
                                                    (16, [3, 6], 25), (20, [0, 0], 20),
                                                    (12.5, [12.5], 25), (25, [0.001], 30)]:
                    auto = get_well_items(dict(params, depth=depth, distances=distances,
                                               houses_count=len(distances)))
                    assert amount(auto) == expected
                    qty = {x['item_key']: x['qty'] for x in auto}
                    assert qty['pipe_pnd_20'] == ceil(sum(distances) / 5) * 5
                    if equip != 'adapter':
                        assert qty['pipe_ppr_32'] == 5
                split = [{'item_key':pipe, 'qty':n} for n in [11,12]]
                assert amount(checkout(dict(params,items=split))) == 25
                assert amount(checkout(dict(params,items=split[:1]))) == 11
                params['distance'] = 20
                assert amount(get_well_items(params)) == 75
                params['items'] = [{'item_key':pipe, 'qty':55, 'price':1, '_modifier_applied':True}]
                response = client.post(route, json=params)
                assert response.status_code == 200, response.json
                assert amount(response.json['items']) == 55 and len(response.json['items']) == 1
                assert response.json['total'] == 55 * catalog()[pipe]['price']
        for count, length in [(1, 3), (1, 8), (2, 6)]:
            params = dict(include_heat_cable=True, houses_count=count, distances=[0]*count,
                          heat_houses=list(range(1, count+1)),
                          heat_cable_length=length)
            heat = [x for x in get_well_items(params) if x['item_key'].startswith('heat_cable')]
            for lines in (heat, checkout(dict(params, items=heat))):
                assert sum(x['qty']*x['price'] for x in lines) == 5500*count
                assert _aggregate_physical_items(lines)['heat_cable'][0] == length
            for line in heat:
                single = checkout(dict(params, items=[line]))[0]
                assert single['price'] == catalog()[line['item_key']]['price']
        for selected in ([], [1], [2], [1, 2]):
            params = dict(houses_count=2, distances=[0,0], heat_houses=selected)
            for lines in (get_well_items(params), checkout(params)):
                heat = [x for x in lines if x['item_key'].startswith('heat_cable')]
                assert sum(x['qty'] * x['price'] for x in heat) == len(selected)*5500
                if heat:
                    assert heat[-1]['heat_houses'] == selected
        work = next(x for x in catalog().values() if x['is_work'])
        assert checkout(dict(mode='works',works_items=[dict(work,price=0,qty=1)]))[0]['price'] == work['price']
        oid = response.json['order_id']
        order = api.ACTIVE_ORDERS[oid]
        order.update(assigned_foreman_id='7', status='completed')
        stack.enter_context(patch.object(api, 'get_active_order', return_value=(order,oid)))
        url = '/api/v2/orders/'+oid+'/lines'
        assert client.get(url).status_code == 403
        actor.return_value = dict(id='8',role='foreman')
        assert client.get(url).status_code == 403
        actor.return_value = dict(id='7',role='foreman')
        assert client.get(url).json['existing'] == []
        def post(status=200, **kw):
            r = client.post(url,json={'revision':order.get('lines_rev',0), **kw})
            assert r.status_code == status, r.json
        post(403,kind='edit',index=0,qty=0)
        post(400,kind='work',name='Работа',price='nan',qty=1)
        post(kind='market',name='Муфта',qty=2,price=150)
        post(409,kind='market',name='Муфта',qty=2,price=150,revision=0)
        post(kind='work',name='Замена',price=200,qty=1.5)
        post(kind='catalog',code=work['item_key'],qty=1,price=1)
        assert order['works_subtotal'] == round(300 + work['price'],2)
        assert set(_aggregate_physical_items(order['items'])) == {pipe}
        assert not reserve.called and order['status']=='active'
        card = card_dict_from_order(oid,order)
        assert card['materials'][-1]['provided_by']=='Покупка на объекте'
        assert build_mounting_card_xlsx_bytes(card).startswith(b'PK')
        assert build_mounting_card_pdf_bytes(card).startswith(b'%PDF')
        order['warehouse_confirmed'] = True
        post(kind='catalog',code=pipe,qty=2)
        assert reserve.called
        actor.return_value=dict(id='9',role='auditor')
        post(403,kind='edit',index=0,qty=10)
        assert client.post('/api/android/create_order',json={'distance':0}).status_code == 403
        actor.return_value=dict(id='2',role='manager')
        post(kind='edit',index=0,qty=10)
        actor.return_value=dict(id='1',role='admin')
        post(kind='edit',index=2,qty=0)
        assert order['works_subtotal'] == work['price'] and amount(order['items'])==12
        assert len(order['collected']) == len(order['items'])
        order['status']='paid'
        post(400,kind='catalog',code=pipe,qty=1)
        assert client.post('/api/admin/remove_item',json=dict(order_id=oid,item_index=0)).status_code==400
        order.update(status='active',paid_confirmed=order['total_sum'])
        post(400,kind='edit',index=0,qty=0)
        print('OK: checkout, permissions, manual items, stock, totals, PDF, XLSX, payment lock')


if __name__ == '__main__':
    run()

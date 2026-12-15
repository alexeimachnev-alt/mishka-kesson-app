# -*- coding: utf-8 -*-
"""Безопасное хранение незавершённых оформлений заказов и расписания возврата."""
import json, time, uuid
from db_layer import init_db_and_migrate, db_session

REMINDER_OFFSETS = (3600, 3 * 3600, 6 * 3600)


def _owner_key(actor: dict) -> str:
    uid = str(actor.get('id') or '').strip()
    if uid and uid != '0': return 'uid:' + uid
    email = str(actor.get('email') or '').strip().lower()
    if email: return 'email:' + email
    phone = ''.join(c for c in str(actor.get('phone') or '') if c.isdigit())
    if len(phone) >= 10: return 'phone:' + phone[-10:]
    return ''


def save_order_draft(actor: dict, payload: dict) -> dict:
    init_db_and_migrate()
    owner = _owner_key(actor)
    if not owner: raise ValueError('Не удалось определить владельца черновика')
    now = time.time()
    draft_id = str(payload.get('draft_id') or '').strip()
    if not draft_id:
        with db_session() as conn:
            existing = conn.execute("SELECT draft_id FROM order_drafts WHERE owner_key=? AND status='open' ORDER BY updated_ts DESC LIMIT 1", (owner,)).fetchone()
        draft_id = str(existing['draft_id']) if existing else 'od_' + uuid.uuid4().hex[:16]
    state = payload.get('state') if isinstance(payload.get('state'), dict) else {}
    items = state.get('items') if isinstance(state.get('items'), list) else []
    total = max(0.0, float(payload.get('total_sum') or state.get('total_sum') or 0))
    title = str(payload.get('title') or 'Незавершённый заказ')[:140]
    role = str(actor.get('role') or 'client')
    kind = 'partner' if role == 'partner' else 'client'
    with db_session() as conn:
        old = conn.execute('SELECT * FROM order_drafts WHERE draft_id=?', (draft_id,)).fetchone()
        if old and old['owner_key'] != owner:
            raise PermissionError('Черновик принадлежит другому пользователю')
        started = float(old['started_ts']) if old else now
        stage = int(old['reminder_stage'] or 0) if old else 0
        next_due = now + REMINDER_OFFSETS[stage] - (now - started) if stage < 3 else 0
        # При изменении черновика не сбрасываем расписание уже отправленных напоминаний.
        conn.execute('''INSERT INTO order_drafts
            (draft_id,owner_key,user_id,email,phone,client_name,actor_role,order_kind,title,state_json,total_sum,status,started_ts,updated_ts,next_reminder_ts,reminder_stage,last_reminder_ts)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,'open',?,?,?,?,?)
            ON CONFLICT(draft_id) DO UPDATE SET
              email=excluded.email, phone=excluded.phone, client_name=excluded.client_name,
              title=excluded.title,state_json=excluded.state_json,total_sum=excluded.total_sum,
              updated_ts=excluded.updated_ts,next_reminder_ts=CASE WHEN order_drafts.reminder_stage>=3 THEN 0 ELSE order_drafts.next_reminder_ts END''',
            (draft_id,owner,str(actor.get('id') or ''),str(actor.get('email') or '').lower(),str(actor.get('phone') or ''),
             str(payload.get('client_name') or actor.get('name') or ''),role,kind,title,json.dumps(state,ensure_ascii=False),total,
             started,now,next_due,stage,float(old['last_reminder_ts'] or 0) if old else 0))
        row=conn.execute('SELECT * FROM order_drafts WHERE draft_id=?',(draft_id,)).fetchone()
    return _public(row)


def _public(row):
    d=dict(row)
    try: d['state']=json.loads(d.pop('state_json') or '{}')
    except Exception: d['state']={}
    return d


def list_my_order_drafts(actor: dict):
    init_db_and_migrate(); owner=_owner_key(actor)
    if not owner: return []
    with db_session() as conn:
        return [_public(r) for r in conn.execute("SELECT * FROM order_drafts WHERE owner_key=? AND status='open' ORDER BY updated_ts DESC LIMIT 50",(owner,))]


def delete_my_order_draft(actor: dict, draft_id: str) -> bool:
    init_db_and_migrate(); owner=_owner_key(actor)
    with db_session() as conn:
        cur=conn.execute("UPDATE order_drafts SET status='discarded',closed_ts=?,next_reminder_ts=0 WHERE draft_id=? AND owner_key=? AND status='open'",(time.time(),str(draft_id),owner))
        return cur.rowcount > 0


def convert_order_draft(actor: dict, draft_id: str, order_id: str) -> bool:
    init_db_and_migrate(); owner=_owner_key(actor)
    with db_session() as conn:
        cur=conn.execute("UPDATE order_drafts SET status='converted',converted_order_id=?,closed_ts=?,next_reminder_ts=0 WHERE draft_id=? AND owner_key=? AND status='open'",(str(order_id),time.time(),str(draft_id),owner))
        return cur.rowcount > 0


def list_abandoned_order_drafts(limit=300):
    init_db_and_migrate()
    with db_session() as conn:
        rows=conn.execute("SELECT * FROM order_drafts WHERE status='open' ORDER BY updated_ts DESC LIMIT ?",(max(1,min(int(limit),500)),)).fetchall()
        return [_public(r) for r in rows]


def due_order_drafts(now=None, limit=100):
    init_db_and_migrate(); now=float(now or time.time())
    with db_session() as conn:
        rows=conn.execute("SELECT * FROM order_drafts WHERE status='open' AND next_reminder_ts>0 AND next_reminder_ts<=? ORDER BY next_reminder_ts LIMIT ?",(now,limit)).fetchall()
        return [_public(r) for r in rows]


def mark_order_draft_reminded(draft_id: str, stage: int, now=None):
    now=float(now or time.time()); stage=max(1,min(3,int(stage)))
    next_due=now + (7200 if stage==1 else 10800) if stage<3 else 0
    with db_session() as conn:
        conn.execute("UPDATE order_drafts SET reminder_stage=?,last_reminder_ts=?,next_reminder_ts=? WHERE draft_id=? AND status='open'",(stage,now,next_due,str(draft_id)))


def order_draft_stats():
    init_db_and_migrate()
    with db_session() as conn:
        row=conn.execute("SELECT SUM(CASE WHEN status='open' THEN 1 ELSE 0 END) total, COALESCE(SUM(CASE WHEN status='open' THEN total_sum ELSE 0 END),0) amount, SUM(CASE WHEN status='open' AND reminder_stage=0 THEN 1 ELSE 0 END) untouched, SUM(CASE WHEN status='converted' THEN 1 ELSE 0 END) converted FROM order_drafts").fetchone()
        return {k:(row[k] or 0) for k in row.keys()}


def convert_latest_order_draft(actor: dict, order_id: str) -> bool:
    init_db_and_migrate(); owner=_owner_key(actor)
    if not owner: return False
    with db_session() as conn:
        row=conn.execute("SELECT draft_id FROM order_drafts WHERE owner_key=? AND status='open' ORDER BY updated_ts DESC LIMIT 1",(owner,)).fetchone()
        if not row: return False
        cur=conn.execute("UPDATE order_drafts SET status='converted',converted_order_id=?,closed_ts=?,next_reminder_ts=0 WHERE draft_id=? AND owner_key=? AND status='open'",(str(order_id),time.time(),str(row['draft_id']),owner))
        return cur.rowcount>0


def defer_order_draft_reminder(draft_id: str, now=None):
    now=float(now or time.time())
    with db_session() as conn:
        conn.execute("UPDATE order_drafts SET next_reminder_ts=? WHERE draft_id=? AND status='open'",(now+900,str(draft_id)))

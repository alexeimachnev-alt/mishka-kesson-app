// Суммируем исходные длины по артикулу до округления. Трос и кабель отдельно.
window.groupPipes = function (items) {
  const rows = [], pipes = new Map();
  for (const item of items) {
    const key = item.item_key;
    if (!key?.startsWith('pipe_') || item.is_work || !['м', 'м.п.', 'м.п', 'm'].includes(item.unit)) {
      rows.push(item);
      continue;
    }
    if (!pipes.has(key)) {
      const row = {...item};
      pipes.set(key, {row, mm: 0});
      rows.push(row);
    }
    pipes.get(key).mm += Math.round(Number(item.pipe_length ?? item.qty) * 1000);
  }
  for (const {row, mm} of pipes.values()) {
    row.pipe_length = mm / 1000;
    row.qty = Math.ceil(mm / 5000) * 5;
  }
  return rows;
};

// Общий редактор для карточек сотрудника и рабочего стола.
window.orderLines = function (box, id, headers, refresh) {
  const panel = document.createElement('details');
  panel.style.cssText = 'padding:14px;margin:12px 0;border:1px solid var(--border,#aaa);border-radius:14px';
  panel.innerHTML = `<summary style="cursor:pointer;font-weight:700">Изменить смету до оплаты</summary>
    <div role="status" style="margin-top:10px"></div>
    <form hidden>
      <label>Действие<select name="kind">
        <option value="goods">Добавить товар со склада</option>
        <option value="services">Добавить работу из прайса</option>
        <option value="market">Добавить покупку на объекте</option>
        <option value="work">Добавить работу вручную</option>
      </select></label>
      <label>Позиция<select name="code"></select></label>
      <label>Название<input name="title" maxlength="150" required></label>
      <label>Единица измерения<input name="unit" maxlength="12" value="шт" required></label>
      <label>Цена за единицу, ₽<input name="price" type="number" min="0.01" step="0.01" required></label>
      <label>Количество<input name="qty" type="number" min="0.001" step="0.001" value="1" required></label>
      <button type="submit" class="btn btn-primary">Добавить</button>
    </form>`;
  box.prepend(panel);
  const form = panel.querySelector('form'), status = panel.querySelector('[role=status]');
  const {kind, code, title, unit, price, qty} = form.elements;
  const save = form.querySelector('button');
  for (const el of form.elements) el.style.cssText = 'display:block;width:100%;box-sizing:border-box;margin:5px 0 12px;padding:10px;border-radius:9px;font-size:16px';
  save.style.background = '#176944';
  save.style.color = 'white';
  async function api(body) {
    const res = await fetch('/api/v2/orders/' + encodeURIComponent(id) + '/lines', {
      method: body ? 'POST' : 'GET', headers: headers({'Content-Type':'application/json'}),
      body: body ? JSON.stringify(body) : undefined
    });
    const data = await res.json();
    if (!res.ok) throw Error(data.message || 'Ошибка сохранения');
    return data;
  }
  panel.ontoggle = async () => {
    if (!panel.open || !form.hidden) return;
    status.textContent = 'Загрузка…';
    try {
      const data = await api();
      if (data.locked) {
        status.textContent = 'Заказ закрыт для изменений.';
        return;
      }
      if (data.existing.length) kind.add(new Option('Изменить количество или удалить', 'edit'));
      code.onchange = () => {
        if (kind.value === 'edit') qty.value = data.existing.find(x => x.index === Number(code.value)).qty;
      };
      kind.onchange = () => {
        const manual = ['market','work'].includes(kind.value), edit = kind.value === 'edit';
        for (const field of [title,unit,price]) field.parentElement.hidden = field.disabled = !manual;
        code.parentElement.hidden = code.disabled = manual;
        code.replaceChildren();
        unit.value = kind.value === 'work' ? 'усл.' : 'шт';
        qty.min = edit ? '0' : '0.001';
        qty.value = 1;
        save.textContent = edit ? 'Сохранить' : 'Добавить';
        status.textContent = edit ? 'Для удаления укажите 0.' : kind.value === 'market' ? 'Покупка войдёт в сумму без списания со склада.' : '';
        if (edit) {
          for (const x of data.existing) code.add(new Option(x.name + ' · ' + x.qty + ' ' + x.unit, x.index));
          code.onchange();
        } else if (!manual) {
          for (const x of data.catalog.filter(x => x.is_work === (kind.value === 'services')))
            code.add(new Option(x.name + ' · ' + x.price + ' ₽/' + x.unit, x.item_key));
        }
      };
      kind.onchange();
      form.hidden = false;
      form.onsubmit = async e => {
        e.preventDefault();
        if (save.disabled || (!Number(qty.value) && !confirm('Удалить позицию?'))) return;
        save.disabled = true;
        try {
          await api({kind: ['goods','services'].includes(kind.value) ? 'catalog' : kind.value,
            code: code.value, index: kind.value === 'edit' ? Number(code.value) : undefined,
            name: title.value, price: price.value, unit: unit.value, qty: qty.value, revision: data.revision});
          status.textContent = 'Смета сохранена';
          await refresh();
        } catch (err) { status.textContent = err.message; save.disabled = false; }
      };
    } catch (err) { status.textContent = err.message; }
  };
};

// По одному комплекту на ввод. Кабель остаётся в ведомости в метрах.
window.priceHeatSet = function (items, prices, factor = 1) {
  const has = key => items.some(it => it.item_key === key && it.qty > 0);
  const paired = has('heat_cable') && has('heat_cable_kit');
  for (const it of items) {
    const cable = it.item_key === 'heat_cable';
    if (!cable && it.item_key !== 'heat_cable_kit') continue;
    const single = Number(prices?.[it.item_key] ?? (cable ? 350 : 1400));
    it.base_price = paired ? (cable ? 0 : 5500) : single;
    it.price = Math.round(it.base_price * factor * 100) / 100;
    it.name = paired
      ? (cable ? 'Греющий кабель (входит в комплект)' : 'Греющий кабель + монтажный комплект')
      : (cable ? 'Греющий кабель' : 'Монтажный набор для греющего кабеля');
  }
};

// Встроенный калькулятор Mini App формирует массив заново при смене параметров.
// Перед отрисовкой новой сборки объединяем трубы, сохраняя отдельное правило для троса.
document.addEventListener('DOMContentLoaded', () => {
  const desktop = document.getElementById('cHeatCable');
  if (desktop) desktop.parentElement.lastChild.textContent = ' Греющий кабель + монтажный комплект (5 500 ₽ за ввод)';
  const label = document.querySelector('#include_heat_cable + span');
  if (label) label.textContent = 'Греющий кабель для защиты трубы + монтажный комплект — 5 500 ₽';
  const hint = document.querySelector('#heat_cable_len_box .field-hint');
  if (hint) hint.textContent = '5 500 ₽ за ввод. Длина кабеля входит в стоимость.';
  const option = document.querySelector('#extraCatalogSelect option[value="heat_cable"]');
  if (option) option.textContent = 'Греющий кабель + монтажный комплект (5 500 ₽ за ввод)';
  const depth = document.getElementById('pump_depth');
  if (!depth || typeof window.calcWell !== 'function') return;
  const render = window.recalcAndRender;
  const ropeLength = window.roundLengthCustom;
  let lastItems;
  const original = new WeakMap();

  // Оставляем исходную глубину и в расчёте, и при отправке заказа.
  window.roundLengthCustom = value => Number(value);
  window.recalcAndRender = function () {
    if (currentItems !== lastItems && !isUserEdited) {
      const rope = currentItems.find(it => it.item_key === 'rope_3mm_304');
      if (rope) rope.qty = ropeLength(depth.value || 40);
      const hint = document.getElementById('depth_round_hint');
      if (hint) hint.textContent = 'Трос: ' + ropeLength(depth.value || 40) + ' м. Труба: глубина + трассы, итог кратен 5 м';
      currentItems = groupPipes(currentItems);
      lastItems = currentItems;
    }
    for (const item of currentItems) {
      if (item.pipe_length != null && original.has(item) && original.get(item) !== item.qty) {
        delete item.pipe_length; // ручное изменение итогового метража
      }
      original.set(item, item.qty);
    }
    priceHeatSet(currentItems, window.SERVER_CONFIG?.prices);
    return render();
  };

  const add = window.addCatalogItem;
  window.addCatalogItem = function () {
    const key = document.getElementById('extraCatalogSelect')?.value;
    if (!key?.startsWith('pipe_')) return add();
    const existing = currentItems.find(it => it.item_key === key);
    if (existing) existing.qty = existing.pipe_length ?? existing.qty;
    add();
    const row = currentItems.find(it => it.item_key === key);
    if (row) {
      delete row.pipe_length;
      Object.assign(row, groupPipes([row])[0]);
      original.set(row, row.qty);
      render();
    }
  };
  if (!isUserEdited && currentItems.length) window.calcWell();
});

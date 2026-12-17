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
  if (document.getElementById('cHeatCable') && window.heatSelection) {
    const ids = window.heatSelection.selected();
    const kit = items.find(it => it.item_key === 'heat_cable_kit');
    if (kit && ids.length) {
      kit.heat_houses = ids;
      kit.qty = ids.length;
    }
  }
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
    if (paired && !cable && it.heat_houses?.length)
      it.name += ' · ' + it.heat_houses.map(n => 'дом №' + n).join(', ');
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
  const enabled = desktop || document.getElementById('include_heat_cable');
  if (!enabled) return;
  const count = document.getElementById(desktop ? 'cHouses' : 'houses_count');
  const length = document.getElementById(desktop ? 'cHeatLen' : 'heat_cable_length');
  const single = enabled.closest('label');
  const singleDisplay = single.style.display;
  const choices = document.createElement('div');
  choices.style.cssText = 'width:100%;padding:8px 0';
  choices.innerHTML = '<b>Греющий кабель + монтажный комплект</b><div>Выберите дома · 5 500 ₽ за каждый</div>';
  single.after(choices);
  const checks = [1, 2].map(n => {
    const label = document.createElement('label');
    label.style.cssText = 'display:inline-flex;align-items:center;gap:6px;margin:12px 20px 0 0;cursor:pointer';
    label.innerHTML = '<input type="checkbox" id="heatHouse' + n + '"> Дом №' + n;
    choices.append(label);
    return label.firstChild;
  });
  const selected = () => Number(count.value) === 2
    ? [1,2].filter(n => checks[n-1].checked) : (enabled.checked ? [1] : []);
  let multi = false;
  const sync = (restore) => {
    const two = Number(count.value) === 2;
    if (Array.isArray(restore) || two !== multi) {
      const ids = restore ?? (multi ? selectedBeforeSwitch() : (enabled.checked ? [1] : []));
      checks.forEach((el,i) => el.checked = ids.includes(i+1));
      if (!two) enabled.checked = ids.includes(1);
      multi = two;
      if (!length.dataset.userTouched) length.value = 3 * Math.max(1, selected().length);
    }
    choices.style.display = two ? 'block' : 'none';
    single.style.display = two ? 'none' : singleDisplay;
    if (two) enabled.checked = selected().length > 0;
    if (desktop) document.getElementById('cHeatLenWrap').classList.toggle('hidden', !enabled.checked);
  };
  function selectedBeforeSwitch() { return checks[0].checked ? [1] : []; }
  window.heatSelection = {sync, selected};
  if (desktop) {
    count.addEventListener('change', () => sync(), true);
    const update = () => {
      if ((Number(count.value) === 2) !== multi) sync();
    };
    new MutationObserver(update).observe(document.getElementById('cDist2Wrap'), {attributes:true, attributeFilter:['class']});
  }
  length.addEventListener('input', () => length.dataset.userTouched = '1');
  checks.forEach(el => el.addEventListener('change', () => {
    sync();
    if (!length.dataset.userTouched) length.value = 3 * Math.max(1, selected().length);
    if (desktop) Desk.onCalcHeatToggle();
    else {
      const manual = !document.body.dataset.orderPage && isUserEdited ? currentItems.filter(it => !['heat_cable','heat_cable_kit'].includes(it.item_key)) : null;
      window.calcWell();
      if (manual) {
        const heat = currentItems.filter(it => ['heat_cable','heat_cable_kit'].includes(it.item_key));
        currentItems = manual.concat(heat);
        isUserEdited = true;
        window.recalcAndRender();
      }
    }
  }));
  sync();
  if (!desktop) {
    const reset = window.resetOrder;
    window.resetOrder = function () {
      delete length.dataset.userTouched;
      sync([]);
      reset();
    };
  }
  const depth = document.getElementById('pump_depth');
  if (!depth || typeof window.calcWell !== 'function') return;
  const calculate = window.calcWell;
  window.calcWell = function (...args) {
    sync();
    return calculate(...args);
  };
  const render = window.recalcAndRender;
  const ropeLength = window.roundLengthCustom;
  let lastItems;
  const original = new WeakMap();

  // Оставляем исходную глубину и в расчёте, и при отправке заказа.
  window.roundLengthCustom = value => Number(value);
  window.normalizeMiniAppAssembly = function (items) {
    const rope = items.find(it => it.item_key === 'rope_3mm_304');
    if (rope) rope.qty = ropeLength(depth.value || 40);
    const hint = document.getElementById('depth_round_hint');
    if (hint) hint.textContent = 'Трос: ' + ropeLength(depth.value || 40) + ' м. Труба: глубина + трассы, итог кратен 5 м';
    const kit = items.find(it => it.item_key === 'heat_cable_kit');
    if (kit && enabled.checked) {
      kit.heat_houses = selected();
      kit.qty = kit.heat_houses.length;
    }
    return groupPipes(items);
  };
  window.recalcAndRender = function () {
    if (!document.body.dataset.orderPage && currentItems !== lastItems && !isUserEdited) {
      currentItems = window.normalizeMiniAppAssembly(currentItems);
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
    if (key === 'heat_cable' && multi && (!document.body.dataset.orderPage || document.body.dataset.orderPage === 'assembly')) {
      choices.scrollIntoView({block:'center'});
      checks[0].focus();
      return;
    }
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

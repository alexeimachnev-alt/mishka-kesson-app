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

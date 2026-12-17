const MobileOrder = (() => {
  const pages = {
    materials: ['Материалы', 'Найдите нужную позицию и добавьте её в заказ.'],
    assembly: ['Готовые сборки', 'Выберите систему и укажите параметры объекта.'],
    works: ['Монтажные работы', 'Выберите работы и укажите объём.'],
    project: ['Материалы + монтаж', 'Добавляйте всё нужное для объекта в одну корзину.'],
    cart: ['Корзина', 'Проверьте состав и количество.'],
    checkout: ['Оформление', 'Укажите, как получить заказ и с кем связаться.'],
  };
  const parameterIds = [
    'equip_type', 'kesson_price_tier', 'chosen_kesson', 'chosen_pump', 'chosen_tank',
    'sgon_32_qty', 'houses_count', 'pump_depth', 'trench_distance', 'trench_distance_2',
    'include_heat_cable', 'heat_cable_length', 'include_adapter_hydrants', 'logisticsType',
  ];
  const byId = id => document.getElementById(id);
  const rub = value => value.toLocaleString('ru-RU', { maximumFractionDigits: 2 }) + ' ₽';
  const itemKey = row => row.item_key || row.name;
  const draftsKey = () => 'mishka_order_v1_' + (getCurrentTelegramUserId() || 'browser');
  let page = 'home';
  let trail = [];
  let baseline = [];
  let ready = false;
  let request = null;
  let priceReview = null;
  let timer = null;
  let markup = '';
  let feedbackTimer;
  const flow = { assemblyEnabled: false, sending: false };

  function overlayOpen() {
    return document.body.hasAttribute('data-order-overlay') || byId('schemeSheet').style.display === 'block';
  }

  function feedback(message) {
    clearTimeout(feedbackTimer);
    byId('orderFeedback').textContent = message;
    if (message) feedbackTimer = setTimeout(() => { byId('orderFeedback').textContent = ''; }, 6500);
  }

  function setPage(next, focusSearch = false) {
    page = next;
    priceReview = null;
    document.body.dataset.orderPage = next;
    const [title, description] = pages[next] || ['', ''];
    byId('orderPageHeader').hidden = next === 'home';
    byId('orderPageTitle').textContent = title;
    byId('orderPageDescription').textContent = description;
    byId('orderPageDescription').hidden = !description;
    byId('orderProject').hidden = next !== 'project';
    byId('orderCartActions').hidden = next !== 'cart';
    byId('orderSummary').hidden = next !== 'checkout';
    feedback('');
    if (next === 'checkout') {
      const mode = hasSelectedWorks() ? (hasSelectedGoods() ? 'combined' : 'works') : 'materials';
      switchOrderMode(mode);
      initOrRefreshDeliveryMap();
    }
    if (next === 'cart' || next === 'works') renderWorksList();
    if (next === 'materials') filterExtraCatalog(false);
    sync();
    syncBackButton();
    if (focusSearch) byId('extraCatalogSearch').focus();
    else if (next !== 'home') byId('orderPageTitle').focus({ preventScroll: true });
    window.scrollTo({ top: 0, behavior: 'instant' });
  }

  function show(next, focusSearch = false) {
    if (flow.sending || overlayOpen() || (!pages[next] && next !== 'home')) return;
    if (next === 'home') trail = [];
    else if (page !== next) trail.push(page);
    setPage(next, focusSearch);
  }

  function back() {
    if (flow.sending) return;
    if (overlayOpen()) {
      if (byId('ownerAdminModal').style.display === 'block') closeOwnerAdminPanel();
      else closeAllBottomSheets();
      syncBackButton();
      return;
    }
    setPage(trail.pop() || 'home');
  }

  function syncBackButton() {
    const backButton = window.Telegram?.WebApp?.BackButton;
    if (!backButton) return;
    try {
      if (page !== 'home' || overlayOpen()) backButton.show();
      else backButton.hide();
    } catch (_) { /* Older Telegram clients may lack BackButton. */ }
  }

  function persist() {
    if (!ready) return;
    clearTimeout(timer);
    timer = setTimeout(save, 150);
  }

  function save() {
    if (!ready) return;
    const fields = Object.fromEntries(parameterIds.map(id => {
      const control = byId(id);
      return [id, control.type === 'checkbox' ? control.checked : control.value];
    }));
    try {
      localStorage.setItem(draftsKey(), JSON.stringify({
        fields, goods: currentItems, works: selectedWorks, baseline,
        assembly: flow.assemblyEnabled,
        heatHouses: window.heatSelection?.selected(),
        customHeatLength: byId('heat_cable_length').dataset.userTouched === '1',
        request,
      }));
    } catch (_) { /* Browsing contexts that disable storage can still place orders. */ }
  }

  function restore() {
    let draft;
    try {
      draft = JSON.parse(localStorage.getItem(draftsKey()) || 'null');
      const saved = JSON.parse(localStorage.getItem('mishka_saved_contact') || 'null');
      for (const [id, field] of [['contactName', 'name'], ['contactCompany', 'company'], ['contactPhone', 'phone']]) {
        if (saved && !byId(id).value && typeof saved[field] === 'string') byId(id).value = saved[field];
      }
    } catch (_) { /* Continue with the form already on screen. */ }
    if (draft && !hasSelectedGoods() && !hasSelectedWorks() && !flow.assemblyEnabled) {
      for (const id of parameterIds) {
        const control = byId(id);
        const value = draft.fields?.[id];
        if (control.type === 'checkbox') control.checked = value === true;
        else if (typeof value === 'string' && (control.tagName !== 'SELECT' ||
          Array.from(control.options).some(option => option.value === value))) control.value = value;
        if (id === 'equip_type') rebuildTankSelectForEquipType(control.value);
      }
      if (draft.customHeatLength) byId('heat_cable_length').dataset.userTouched = '1';
      window.heatSelection?.sync(draft.heatHouses);
      byId('house2_distance_box').style.display = byId('houses_count').value === '2' ? 'block' : 'none';
      const options = new Map(extraCatalogMasterOptions.map(option => [option.value, option.text]));
      currentItems = Array.isArray(draft.goods) ? draft.goods.map(row => {
        if (!options.has(row.item_key)) return row;
        const { price } = catalogItemInfo(row.item_key, options.get(row.item_key));
        return { ...row, base_price: price };
      }) : [];
      Object.assign(selectedWorks, draft.works || {});
      baseline = Array.isArray(draft.baseline) ? draft.baseline : [];
      flow.assemblyEnabled = draft.assembly === true;
      request = draft.request || null;
      calcWell();
      if (page === 'works' || page === 'cart') renderWorksList();
    }
    ready = true;
    sync();
  }

  // Apply the user's quantity changes on top of the latest calculated assembly.
  // Standalone lines are carried forward when the assembly is recalculated.
  function mergeCalculation(generated, previous) {
    if (!flow.assemblyEnabled) return previous;
    generated = window.normalizeMiniAppAssembly?.(generated) || generated;
    const before = new Map(baseline.map(row => [itemKey(row), row.qty]));
    const edited = new Map(previous.map(row => [itemKey(row), row]));
    const result = generated.map(row => {
      const key = itemKey(row);
      const actual = edited.get(key);
      if (before.has(key) && !actual) return { ...row, qty: 0 };
      if (actual && before.has(key) && actual.qty !== before.get(key)) {
        return { ...row, qty: actual.qty };
      }
      return actual && !before.has(key) ? { ...row, qty: row.qty + actual.qty } : row;
    });
    const included = new Set(generated.map(itemKey));
    baseline = generated.map(row => ({ item_key: itemKey(row), qty: row.qty }));
    return result.filter(row => row.qty > 0).concat(
      previous.filter(row => !before.has(itemKey(row)) && !included.has(itemKey(row)))
    );
  }

  function renderCatalog(options = extraCatalogFilteredOptions) {
    if (page !== 'materials') return;
    const matches = options.length ? options.map(option => {
      const current = currentItems.find(row => row.item_key === option.value);
      const qty = current?.qty || 0;
      const info = catalogItemInfo(option.value, option.text);
      const modifier = Math.max(0, 1 + Number(window.USER_PERSONAL_MODIFIER || 0) / 100);
      const displayPrice = rub(Math.round(info.price * modifier * 100) / 100) + ' / ' + info.unit;
      const label = info.name;
      return `<article class="order-product">
        <div><strong>${escapeExtraHtml(label)}</strong>
        ${displayPrice ? `<span class="order-product-price">${escapeExtraHtml(displayPrice)}</span>` : ''}
        ${qty ? `<span class="order-product-qty">${qty} ${escapeExtraHtml(current.unit)} в корзине</span>` : ''}</div>
        <button class="order-add" type="button" data-code="${escapeExtraHtml(option.value)}"
          aria-label="Добавить ${escapeExtraHtml(label)}">+ <span>Добавить</span></button>
      </article>`;
    }).join('') : '<p class="order-muted">Ничего не найдено. Попробуйте другое название или размер.</p>';
    if (matches === markup) return;
    markup = matches;
    const catalog = byId('orderCatalog');
    const focusCode = catalog.contains(document.activeElement) ? document.activeElement.dataset.code : null;
    catalog.innerHTML = matches;
    if (focusCode) Array.from(catalog.querySelectorAll('button')).find(btn => btn.dataset.code === focusCode)?.focus({ preventScroll: true });
  }

  function sync() {
    const goodsCount = currentItems.filter(row => row.qty > 0).length;
    const worksCount = ALL_WORKS.filter(row => selectedWorks[row.code] > 0).length;
    const count = goodsCount + worksCount;
    byId('orderNavCount').textContent = count || '';
    byId('resumeOrder').hidden = !count;
    byId('orderQuote').hidden = !count;
    if (page === 'cart') syncQuoteTotals();
    byId('orderEmpty').hidden = page !== 'cart' || count > 0;
    document.body.toggleAttribute('data-order-goods', goodsCount > 0);
    document.body.toggleAttribute('data-order-works', worksCount > 0);
    for (const [index, name] of ['home', 'materials', 'cart'].entries()) {
      const tab = byId('orderNav').children[index];
      if (page === name) tab.setAttribute('aria-current', 'page');
      else tab.removeAttribute('aria-current');
    }
    const dock = byId('floatingSummaryDock');
    const btn = byId('btnSubmit');
    dock.hidden = page === 'home' || (!count && page !== 'assembly');
    if (page !== 'checkout') {
      byId('dockTotalValue').textContent = rub(currentTotal + getWorksSubtotal());
      byId('dockItemsCount').textContent = count ? `В корзине · ${count}` : 'Комплект для объекта';
    }
    if (page === 'checkout' && !priceReview) {
      const parts = [
        ['Материалы', currentTotal],
        ['Работы', getWorksSubtotal()],
        ['Доставка / выезд', getActiveDeliveryPrice()],
        ['Выезд свыше 150 км', getActiveWorksOver150Surcharge()],
      ].filter(([, amount]) => amount > 0);
      byId('orderPriceRows').innerHTML = parts.map(([label, amount]) =>
        `<div class="order-price-row"><span>${label}</span><strong>${rub(amount)}</strong></div>`
      ).join('') + `<div class="order-price-row order-price-total"><strong>Итого</strong><strong>${
        rub(parts.reduce((sum, [, amount]) => sum + amount, 0))
      }</strong></div>`;
    }
    if (!flow.sending) {
      const lang = byId('langSelect').value;
      btn.textContent = page === 'assembly' ? (flow.assemblyEnabled ? 'Проверить состав' : 'Добавить комплект')
        : page === 'cart' ? 'К оформлению'
        : page === 'checkout' ? (priceReview ? 'Подтвердить сумму' : lang === 'ru' ? 'Оформить заказ' : DICT[lang]?.btnSubmit || 'Оформить заказ')
        : 'В корзину';
    }
    renderCatalog();
    persist();
  }

  function primary() {
    if (flow.sending) return;
    if (page === 'checkout') {
      if (!navigator.onLine) {
        feedback('Нет интернета. Корзина сохранена. Повторите отправку после подключения.');
        return;
      }
      sendOrder();
    } else if (page === 'assembly') {
      const count = Number(byId('houses_count').value);
      for (const id of ['trench_distance', 'trench_distance_2'].slice(0, count)) {
        const field = byId(id);
        if (!field.value || !field.checkValidity()) {
          feedback('Укажите длину трассы до каждого дома. Если трассы нет, введите 0.');
          field.focus();
          return;
        }
      }
      flow.assemblyEnabled = true;
      calcWell();
      show('cart');
    } else if (page === 'cart') {
      show('checkout');
    } else {
      show('cart');
    }
  }

  function payloadSignature(payload) {
    const fields = { ...payload };
    delete fields.init_data;
    const serialized = JSON.stringify(fields);
    // A lost response can be retried with the same token. Keep contact data out of the persisted token.
    let hash = 2166136261;
    for (const character of serialized) hash = Math.imul(hash ^ character.charCodeAt(0), 16777619);
    return (hash >>> 0).toString(16);
  }

  function requestKey(payload) {
    const signature = payloadSignature(payload);
    if (request?.signature !== signature) request = { signature, key: crypto.randomUUID() };
    save();
    return request.key;
  }

  async function reviewPrice(payload) {
    const signature = payloadSignature(payload);
    // Retry an order with an uncertain response before starting a different calculation.
    if (request?.signature === signature) return true;
    if (priceReview?.signature !== signature) priceReview = null;
    const response = await fetch('/api/calc_well', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
    });
    const review = await response.json();
    if (!response.ok || review.status !== 'success' || !Number.isFinite(review.total)) {
      feedback(review.message || 'Не удалось проверить стоимость. Повторите попытку.');
      return false;
    }
    if (Math.abs(review.total - Number(payload.total)) < 0.01 || priceReview?.total === review.total) return true;
    priceReview = { signature, total: review.total };
    const summary = byId('orderPriceRows');
    const note = document.createElement('p');
    note.textContent = 'Склад пересчитал стоимость. Проверьте новый итог перед оформлением.';
    const total = document.createElement('strong');
    total.textContent = rub(review.total);
    const details = document.createElement('details');
    const label = document.createElement('summary');
    label.textContent = 'Позиции после пересчёта';
    details.append(label);
    const list = document.createElement('ul');
    for (const item of review.items || []) {
      const line = document.createElement('li');
      line.textContent = `${item.name} · ${item.qty} ${item.unit} · ${rub(item.price * item.qty)}`;
      list.append(line);
    }
    details.append(list);
    summary.replaceChildren(note, total, details);
    byId('dockTotalValue').textContent = rub(review.total);
    summary.scrollIntoView({ block: 'center' });
    return false;
  }

  function complete() {
    baseline = [];
    currentItems = [];
    currentTotal = 0;
    for (const key of Object.keys(selectedWorks)) delete selectedWorks[key];
    flow.assemblyEnabled = false;
    request = null;
    save();
  }

  async function repeat(order, button) {
    if (button.disabled) return;
    if ((hasSelectedGoods() || hasSelectedWorks()) && !confirm('Заменить текущую корзину составом этого заказа?')) return;
    const systemRows = new Set(['delivery_truck_fee', 'referral_wallet_bonus', 'work_distance_over_150km']);
    const items = order.items.filter(item => !systemRows.has(item.item_key) && item.qty > 0);
    const codes = items.map(item => ({ item_key: item.item_key, qty: item.qty }));
    const works = items.filter(item => item.is_work || ALL_WORKS.some(work => work.code === item.item_key));
    const workCodes = new Set(works.map(item => item.item_key));
    const hasGoods = items.some(item => !workCodes.has(item.item_key));
    button.disabled = true;
    const originalLabel = button.textContent;
    button.textContent = 'Проверяем позиции…';
    try {
      const response = await fetch('/api/calc_well', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          mode: 'extras',
          include_goods: hasGoods,
          include_works: works.length > 0,
          items: codes,
          works_items: codes.filter(row => workCodes.has(row.item_key)),
          user_id: getCurrentTelegramUserId() || 0,
          init_data: window.Telegram?.WebApp?.initData || '',
        }),
      });
      const result = await response.json();
      if (!response.ok || result.status !== 'success' || !result.items?.length) {
        throw new Error(result.message || 'Проверьте наличие позиций в каталоге.');
      }
      // A delayed response must not replace a cart after the user has closed history.
      if (!button.isConnected || byId('history-modal').style.display !== 'block') return;
      baseline = [];
      flow.assemblyEnabled = false;
      currentItems = result.items.filter(item => !item.is_work);
      for (const key of Object.keys(selectedWorks)) delete selectedWorks[key];
      for (const item of result.items.filter(row => row.is_work)) {
        selectedWorks[item.item_key] = (selectedWorks[item.item_key] || 0) + item.qty;
      }
      byId('deliveryAddress').value = '';
      byId('deliveryTime').value = '';
      byId('pickupDateTime').value = '';
      deliveryQuote = null;
      lastRequestedCoords = null;
      request = null;
      closeOrderHistory();
      recalcAndRender();
      show('cart');
      feedback('Состав перенесён. Проверьте цены и укажите способ получения.');
    } catch (error) {
      if (button.isConnected) {
        const status = document.createElement('p');
        status.className = 'order-muted';
        status.setAttribute('role', 'status');
        status.textContent = 'Не удалось повторить заказ. ' + (error.message || 'Попробуйте ещё раз.');
        if (button.nextElementSibling?.getAttribute('role') === 'status') button.nextElementSibling.remove();
        button.after(status);
      }
    } finally {
      button.disabled = false;
      button.textContent = originalLabel;
    }
  }

  function quote() {
    const goods = currentItems.filter(item => item.qty > 0);
    const items = goods.concat(buildWorksItemsForPayload()).map(({ name, qty, unit, price }) => ({
      name: name.replace(/\s*\[[^\]]*(?:Дилер|Розн\.)[^\]]*\]/gi, '').replace(/\s*\(Розн\.[^)]*\)/gi, ''),
      qty, unit, price,
    }));
    return {
      items,
      project_title: 'Материалы и монтажные работы',
      margin_mode: byId('orderMarginMode').value,
      margin_value: Math.max(0, Number(byId('orderMarginValue').value) || 0),
    };
  }

  function syncQuoteTotals() {
    const value = quote();
    const cost = value.items.reduce((sum, item) => sum + item.price * item.qty, 0);
    const margin = value.margin_mode === 'percent' ? cost * value.margin_value / 100
      : value.margin_mode === 'fixed' && cost > 0 ? value.margin_value : 0;
    const factor = cost > 0 ? 1 + margin / cost : 1;
    const clientTotal = value.items.reduce((sum, item) => sum + Math.round(item.price * factor * 100) / 100 * item.qty, 0);
    byId('orderQuoteTotals').textContent =
      `Моя закупка ${rub(cost)} · Для клиента ${rub(clientTotal)} · Разница ${rub(clientTotal - cost)}`;
  }

  async function downloadQuote() {
    const button = byId('orderQuoteButton');
    if (button.disabled) return;
    const payload = quote();
    if (!payload.items.length) return;
    button.disabled = true;
    button.textContent = 'Готовим PDF…';
    try {
      const response = await fetch('/api/quote/pdf', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
      });
      if (!response.ok || !response.headers.get('Content-Type')?.startsWith('application/pdf')) {
        throw new Error('PDF недоступен');
      }
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement('a');
      link.href = url;
      link.download = 'КП-Мишка.pdf';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    } catch (_) {
      feedback('Не удалось скачать КП. Проверьте интернет и повторите попытку.');
    } finally {
      button.disabled = false;
      button.textContent = 'Скачать КП в PDF';
    }
  }

  function init() {
    byId('orderMarginMode').addEventListener('change', syncQuoteTotals);
    byId('orderMarginValue').addEventListener('input', syncQuoteTotals);
    byId('orderCatalog').addEventListener('click', event => {
      const button = event.target.closest('button[data-code]');
      if (!button) return;
      selectExtraCatalogItem(button.dataset.code, true);
      feedback('Добавлено в корзину');
    });
    document.addEventListener('input', event => {
      if (page === 'checkout' && priceReview) {
        priceReview = null;
        refreshAllTotalsWithDelivery();
      }
      if (parameterIds.includes(event.target.id) || /^heatHouse[12]$/.test(event.target.id)) persist();
    });
    window.addEventListener('pagehide', save);
    try { window.Telegram?.WebApp?.BackButton?.onClick(back); } catch (_) {}
    setPage('home');
  }

  return Object.assign(flow, { init, restore, show, back, sync, syncBackButton, primary, complete,
    mergeCalculation, renderCatalog, feedback, requestKey, reviewPrice, downloadQuote, repeat, isCart: () => page === 'cart', isCatalog: () => page === 'materials' });
})();

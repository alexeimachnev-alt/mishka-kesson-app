let currentOrderMode = 'materials';
    let includeGoods = true;
    let includeWorks = false;
    let selectedWorks = {};
    let currentWorkFilter = 'all';
    let activeTab = 'well';
    let currentItems = [];
    let currentTotal = 0;

    const ALL_WORKS = [
      {code: 'work_kesson_std', cat: 'kesson', name: 'Монтаж кессона (обвязка, ПНР, выход под кабель и магистраль)', price: 24000.0, unit: 'усл.'},
      {code: 'work_kesson_weld', cat: 'kesson', name: 'Монтаж кессона со сваркой (обвязка, ПНР, кабель, магистраль)', price: 26000.0, unit: 'усл.'},
      {code: 'work_kesson_extra_outlet', cat: 'kesson', name: 'Дополнительный выход из кессона', price: 1500.0, unit: 'шт.'},
      {code: 'work_kesson_demount_mount', cat: 'kesson', name: 'Демонтаж и повторный монтаж кессона', price: 60000.0, unit: 'компл.'},
      {code: 'work_adapter_turnkey', cat: 'kesson', name: 'Монтаж скважинного адаптера «под ключ»', price: 18000.0, unit: 'усл.'},
      {code: 'work_well_turnkey', cat: 'kesson', name: 'Монтаж колодца «под ключ»', price: 18000.0, unit: 'усл.'},
      {code: 'work_summer_tap', cat: 'kesson', name: 'Монтаж узла летнего полива', price: 13800.0, unit: 'усл.'},
      {code: 'work_pump_change_50', cat: 'kesson', name: 'Замена скважинного насоса до 50 м (труба 32 мм)', price: 35000.0, unit: 'усл.'},
      {code: 'work_pump_change_100', cat: 'kesson', name: 'Замена скважинного насоса от 50 до 100 м (труба 32 мм)', price: 50000.0, unit: 'усл.'},
      {code: 'work_pump_demount', cat: 'kesson', name: 'Демонтаж скважинного насоса (отдельно)', price: 12000.0, unit: 'усл.'},
      {code: 'work_self_overflow_3', cat: 'kesson', name: 'Монтаж самоизливной скважины с кессоном (до 3 м³/ч)', price: 45000.0, unit: 'усл.'},
      {code: 'work_self_overflow_10', cat: 'kesson', name: 'Монтаж самоизливной скважины с кессоном (от 3 до 10 м³/ч)', price: 75000.0, unit: 'усл.'},
      {code: 'work_self_overflow_30', cat: 'kesson', name: 'Монтаж самоизливной скважины с кессоном (от 10 до 30 м³/ч)', price: 100000.0, unit: 'усл.'},
      {code: 'work_septic_mount', cat: 'septic', name: 'Монтаж септика от 3 до 6 (стандарт)', price: 16000.0, unit: 'усл.'},
      {code: 'work_pipe_110_lay', cat: 'septic', name: 'Укладка трубы 110 в траншею', price: 200.0, unit: 'м.п.'},
      {code: 'work_dig_septic', cat: 'septic', name: 'Копка котлована под септик (стандарт 1.2х2 м)', price: 10000.0, unit: 'усл.'},
      {code: 'work_dig_trench_50', cat: 'earth', name: 'Земляные работы (траншея глубиной до 50 см)', price: 550.0, unit: 'м.п.'},
      {code: 'work_dig_trench_100', cat: 'earth', name: 'Земляные работы (траншея глубиной до 100 см)', price: 900.0, unit: 'м.п.'},
      {code: 'work_dig_trench_150', cat: 'earth', name: 'Земляные работы (траншея глубиной до 150 см)', price: 1500.0, unit: 'м.п.'},
      {code: 'work_dig_trench_200', cat: 'earth', name: 'Земляные работы (траншея глубиной до 200 см)', price: 2000.0, unit: 'м.п.'},
      {code: 'work_dig_kesson_type2', cat: 'earth', name: 'Копка котлована под кессон Тип 2 (1.2 м)', price: 12000.0, unit: 'усл.'},
      {code: 'work_dig_kesson_type3', cat: 'earth', name: 'Копка котлована под кессон Тип 3 (1.2–2.0 м)', price: 15000.0, unit: 'усл.'},
      {code: 'work_dig_kesson_type4', cat: 'earth', name: 'Копка котлована под кессон Тип 4 (1.5–2.0 м)', price: 18000.0, unit: 'усл.'},
      {code: 'work_undermine_2m', cat: 'earth', name: 'Подкоп под фундаментом / препятствием (до 2 м)', price: 2500.0, unit: 'усл.'},
      {code: 'work_undermine_5m', cat: 'earth', name: 'Подкоп под фундаментом / препятствием (от 2 до 5 м)', price: 5000.0, unit: 'усл.'},
      {code: 'work_trench_under_stilts', cat: 'earth', name: 'Копка траншеи под домом на сваях (глубина до 1 м)', price: 2000.0, unit: 'м.п.'},
      {code: 'work_min_digger_shift', cat: 'earth', name: 'Минимальный выезд землекопа', price: 7000.0, unit: 'выход'},
      {code: 'work_formwork_mount', cat: 'earth', name: 'Монтаж опалубки в траншее / котловане', price: 10000.0, unit: 'усл.'},
      {code: 'work_jackhammer_rent', cat: 'earth', name: 'Аренда отбойного молотка (за 1 день)', price: 2000.0, unit: 'день'},
      {code: 'work_soil_move_20m', cat: 'earth', name: 'Перенос грунта по участку (до 20 м)', price: 2500.0, unit: 'м³'},
      {code: 'work_sand_move_20m', cat: 'earth', name: 'Перевозка песка по участку (до 20 м)', price: 2000.0, unit: 'м³'},
      {code: 'work_sand_move_50m', cat: 'earth', name: 'Перевозка песка по участку (от 20 до 50 м)', price: 3000.0, unit: 'м³'},
      {code: 'work_equip_carry_40m', cat: 'earth', name: 'Перенос оборудования по участку (от 20 до 40 м)', price: 2500.0, unit: 'усл.'},
      {code: 'work_storm_lay_50', cat: 'drainage', name: 'Монтаж ливнёвки (глубина до 50 см)', price: 750.0, unit: 'м.п.'},
      {code: 'work_drain_softrock_1m', cat: 'drainage', name: 'Монтаж дренажа «Софтрок» (глубина до 1 м)', price: 900.0, unit: 'м.п.'},
      {code: 'work_drain_storm_combo_1m', cat: 'drainage', name: 'Монтаж дренажа и ливнёвки в одной траншее (глубина до 1 м)', price: 1200.0, unit: 'м.п.'},
      {code: 'work_drain_classic_1m', cat: 'drainage', name: 'Монтаж классического дренажа в щебне (глубина до 1 м)', price: 850.0, unit: 'м.п.'},
      {code: 'work_drain_sand_rubble_move', cat: 'drainage', name: 'Перенос песка и щебня под дренаж (до 30 м)', price: 1000.0, unit: 'м³'},
      {code: 'work_boiler_mount', cat: 'plumbing', name: 'Монтаж водонагревателя (бойлера)', price: 3000.0, unit: 'шт.'},
      {code: 'work_boiler_bypass', cat: 'plumbing', name: 'Сборка байпаса водонагревателя', price: 1500.0, unit: 'шт.'},
      {code: 'work_water_point', cat: 'plumbing', name: 'Монтаж точки водоснабжения (ХВС / ГВС)', price: 700.0, unit: 'точка'},
      {code: 'work_pipe_water_lay', cat: 'plumbing', name: 'Укладка трубы водопровода внутри дома', price: 200.0, unit: 'м.п.'},
      {code: 'work_sewer_point_110', cat: 'plumbing', name: 'Монтаж точки канализации D=110 мм', price: 500.0, unit: 'точка'},
      {code: 'work_sewer_point_50', cat: 'plumbing', name: 'Монтаж точки канализации D=50 мм', price: 500.0, unit: 'точка'},
      {code: 'work_toilet_mount', cat: 'plumbing', name: 'Установка и подключение унитаза', price: 1500.0, unit: 'шт.'},
      {code: 'work_sink_mount', cat: 'plumbing', name: 'Установка и подключение раковины / мойки', price: 1500.0, unit: 'шт.'},
      {code: 'work_shower_cabin', cat: 'plumbing', name: 'Сборка душевой кабины (стандарт)', price: 6000.0, unit: 'шт.'},
      {code: 'work_wall_hole_50', cat: 'plumbing', name: 'Отверстие в стене диаметром до 50 мм', price: 1000.0, unit: 'шт.'},
      {code: 'work_wall_hole_110', cat: 'plumbing', name: 'Отверстие в стене диаметром 50–110 мм', price: 1500.0, unit: 'шт.'},
      {code: 'work_diamond_drilling', cat: 'plumbing', name: 'Алмазное бурение технологических отверстий', price: 15000.0, unit: 'усл.'},
      {code: 'work_diagnostic_visit', cat: 'plumbing', name: 'Выезд специалиста, осмотр и диагностика', price: 10000.0, unit: 'выезд'}
    ];

    let isUserEdited = false;

    function selectTab(mode) {
      activeTab = mode;
      const tabMap = {
        well: { btn: 'btnTabWell', sec: 'secWell' },
        septic: { btn: 'btnTabSeptic', sec: 'secSeptic' },
        drainage: { btn: 'btnTabDrain', sec: 'secDrain' },
        storm: { btn: 'btnTabStorm', sec: 'secStorm' }
      };

      for (let k in tabMap) {
        const b = document.getElementById(tabMap[k].btn);
        const s = document.getElementById(tabMap[k].sec);
        if (b) b.classList.toggle('active', k === mode);
        if (s) s.style.display = (k === mode) ? 'block' : 'none';
      }
      document.getElementById('receipt-modal').style.display = 'none';
      if (mode === 'well') calcWell();
      if (currentOrderMode === 'works') {
        renderWorksList();
      }
    }

    function openDeliveryMapFromPickup() {
      const sel = document.getElementById('logisticsType');
      if (sel) sel.value = 'delivery';
      toggleLogisticsFields();
      const wrap = document.getElementById('deliveryMapWrap');
      if (wrap) wrap.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    function toggleLogisticsFields() {
      const logSel = document.getElementById('logisticsType');
      const isDelivery = logSel ? (logSel.value === 'delivery') : false;
      const pickupBox = document.getElementById('pickupBox');
      const deliveryBox = document.getElementById('deliveryBox');
      const matWrap = document.getElementById('materialsLogisticsWrapper');
      const custPhoneBox = document.getElementById('customerPhoneBox');
      const needsWorksAddress = includeWorks || currentOrderMode === 'works' || currentOrderMode === 'combined';

      if (custPhoneBox) {
        custPhoneBox.style.display = (currentOrderMode === 'works' || currentOrderMode === 'combined' || isDelivery) ? 'block' : 'none';
      }

      if (currentOrderMode === 'combined') {
        if (matWrap) matWrap.style.display = 'block';
        if (pickupBox) pickupBox.style.display = isDelivery ? 'none' : 'block';
        if (deliveryBox) deliveryBox.style.display = 'block';
        const hint = document.getElementById('worksDistanceHint');
        if (hint) hint.style.display = 'block';
        setTimeout(() => initOrRefreshDeliveryMap(), 120);
        setTimeout(() => { if (deliveryMap) deliveryMap.invalidateSize(); }, 350);
        refreshAllTotalsWithDelivery();
        return;
      }
      if (currentOrderMode === 'works') {
        if (matWrap) matWrap.style.display = 'none';
        if (deliveryBox) deliveryBox.style.display = 'block';
        setTimeout(() => initOrRefreshDeliveryMap(), 120);
        setTimeout(() => { if (deliveryMap) deliveryMap.invalidateSize(); }, 350);
        refreshAllTotalsWithDelivery();
        return;
      }
      if (matWrap) matWrap.style.display = 'block';
      if (pickupBox) pickupBox.style.display = isDelivery ? 'none' : 'block';
      const showDel = (isDelivery || needsWorksAddress);
      if (deliveryBox) deliveryBox.style.display = showDel ? 'block' : 'none';
      if (showDel) {
        setTimeout(() => initOrRefreshDeliveryMap(), 120);
        setTimeout(() => { if (deliveryMap) deliveryMap.invalidateSize(); }, 350);
      }
      refreshAllTotalsWithDelivery();
    }

    function getWorksSubtotal() {
      const modPct = parseFloat(window.USER_PERSONAL_MODIFIER || 0);
      const factor = Math.max(0, 1.0 + (modPct / 100.0));
      let sum = 0;
      ALL_WORKS.forEach(w => {
        const q = selectedWorks[w.code] || 0;
        if (q > 0) {
          sum += q * Math.round(w.price * factor * 100) / 100;
        }
      });
      return sum;
    }

    function buildWorksItemsForPayload() {
      const modPct = parseFloat(window.USER_PERSONAL_MODIFIER || 0);
      const factor = Math.max(0, 1.0 + (modPct / 100.0));
      const rows = [];
      ALL_WORKS.forEach(w => {
        const q = selectedWorks[w.code] || 0;
        if (q > 0) {
          const adjPrice = Math.round(w.price * factor * 100) / 100;
          rows.push({
            item_key: w.code,
            name: w.name,
            qty: q,
            unit: w.unit,
            base_price: w.price,
            price: adjPrice,
            is_work: true,
            category: 'works',
            _modifier_applied: true
          });
        }
      });
      return rows;
    }

    function hasSelectedWorks() {
      return ALL_WORKS.some(w => (selectedWorks[w.code] || 0) > 0);
    }

    function hasSelectedGoods() {
      return currentItems.some(it => (it.qty || 0) > 0);
    }

    function updateGrandTotal() {
      const combinedCard = document.getElementById('combinedTotalCard');
      if (currentOrderMode !== 'combined') {
        if (combinedCard) combinedCard.style.display = 'none';
        return;
      }
      const goodsSum = currentTotal || 0;
      const worksSum = getWorksSubtotal();
      const worksOver150Km = (typeof getActiveWorksOver150Km === 'function') ? getActiveWorksOver150Km() : 0;
      const worksOver150Rub = (typeof getActiveWorksOver150Surcharge === 'function') ? getActiveWorksOver150Surcharge() : 0;
      const delPrice = getActiveDeliveryPrice();
      const grand = goodsSum + worksSum + worksOver150Rub + delPrice;
      if (combinedCard) combinedCard.style.display = 'block';
      const gEl = document.getElementById('combinedGrandTotal');
      if (gEl) {
        gEl.innerText = grand.toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';
      }
      const bEl = document.getElementById('combinedBreakdown');
      if (bEl) {
        let br = `Оборудование: ${goodsSum.toLocaleString('ru-RU', {minimumFractionDigits: 2})} ₽ · Работы: ${worksSum.toLocaleString('ru-RU', {minimumFractionDigits: 2})} ₽`;
        if (worksOver150Rub > 0) {
          br += ` · Монтаж >150 км (+${worksOver150Km} км × 20 ₽): ${worksOver150Rub.toLocaleString('ru-RU')} ₽`;
        }
        if (delPrice > 0 && deliveryQuote) {
          br += ` · Доставка/выезд (${deliveryQuote.distance_km_billed} км): ${delPrice.toLocaleString('ru-RU')} ₽`;
        }
        bEl.innerText = br;
      }
    }

    function onLanguageChanged() {
      const lang = document.getElementById('langSelect').value || 'ru';
      const t = DICT[lang] || DICT.ru;

      const setT = (id, text) => {
        const el = document.getElementById(id);
        if (el && text) el.innerText = text;
      };

      setT('uiTitle', t.title);
      setT('btnTabWell', t.tabWell);
      setT('btnTabSeptic', t.tabSeptic);
      setT('btnTabDrain', t.tabDrain);
      setT('btnTabStorm', t.tabStorm);
      setT('lblLang', t.lblLang);
      setT('tEquip', t.tEquip);
      setT('lblEquipType', t.lblEquipType);
      setT('optVfd', t.optVfd);
      setT('optGa', t.optGa);
      setT('lblKessonModel', t.lblKessonModel);
      setT('tParams', t.tParams);
      setT('tSpec', t.tSpec);
      setT('lblAddExtra', t.lblAddExtra);
      setT('lblTotalText', t.lblTotalText);
      setT('tLogistics', t.tLogistics);
      setT('lblLogType', t.lblLogType);
      setT('optPickup', t.optPickup);
      setT('optDelivery', t.optDelivery);
      setT('lblPickupTime', t.lblPickupTime);
      setT('btnNavMaps', t.btnNavMaps);
      setT('lblDeliveryAddress', t.lblDeliveryAddress);
      setT('lblDeliveryTime', t.lblDeliveryTime);
      setT('tContact', t.tContact);
      setT('lblContactName', t.lblContactName);
      setT('lblCompany', t.lblCompany);
      const compInp = document.getElementById('contactCompany');
      if (compInp && t.phCompany) compInp.placeholder = t.phCompany;
      setT('lblContactPhone', t.lblContactPhone);
      setT('btnSubmit', t.btnSubmit);
      setT('badgeSuccess', t.badgeSuccess);
      setT('receiptSub', t.receiptSub);
      setT('lblReceiptTotal', t.lblReceiptTotal);
      setT('btnNewCalc', t.btnNewCalc);

      calcWell(true);
      if (currentOrderMode === 'works') {
        renderWorksList();
      }
    }


    const SCHEME_DATA = {
      kesson_ga: {
        badge: "Вариант 1 • Классическая система",
        title: "Кессон с гидробаком (реле давления)",
        essence: "Все ключевое оборудование (гидроаккумулятор, реле давления, манометры) находится в подземном герметичном кессоне. Насос работает по принципу «вкл/выкл» по достижении давления в баке.",
        visual: "На разрезе грунта показана скважина глубиной 60 м и пластиковый кессон с утепленной крышкой. Погружный насос подает воду из скважины через трубу в кессон. Внутри кессона установлен большой гидробак (расширительный бак) и блок автоматики с манометрами.",
        animText: "При открытии крана в доме вода сначала расходуется из гидробака. Когда давление падает до минимума, стрелка на реле давления смещается, и насос в скважине включается на полную мощность, наполняя бак заново. Вода поступает в дом (на кухню и в ванную).",
        svg: `
          <svg viewBox="0 0 420 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
            <!-- Небо и грунт -->
            <rect x="0" y="0" width="420" height="58" fill="#16222f"/>
            <rect x="0" y="58" width="420" height="132" fill="#1e293b"/>
            <line x1="0" y1="58" x2="420" y2="58" stroke="#2e8b57" stroke-width="3"/>
            <text x="10" y="72" fill="#64748b" font-size="9">Уровень грунта (разрез)</text>

            <!-- Скважина 60м -->
            <rect x="68" y="65" width="20" height="120" fill="#0f172a" stroke="#475569" stroke-width="1.5"/>
            <text x="12" y="175" fill="#94a3b8" font-size="9">Скважина 60 м</text>

            <!-- Насос в скважине -->
            <rect x="72" y="150" width="12" height="26" rx="3" fill="#38bdf8"/>
            <circle cx="78" cy="163" r="3" fill="#ffffff"/>

            <!-- Кессон МИШКА с утепленной крышкой -->
            <rect x="48" y="62" width="60" height="62" rx="4" fill="#1e3a5f" stroke="#38bdf8" stroke-width="2"/>
            <rect x="58" y="52" width="40" height="10" rx="2" fill="#22c55e" stroke="#15803d" stroke-width="1.5"/>
            <text x="48" y="47" fill="#86efac" font-size="9" font-weight="bold">Кессон «МИШКА»</text>

            <!-- Большой красный/синий гидробак и манометр/реле внутри кессона -->
            <rect x="82" y="82" width="20" height="34" rx="6" fill="#ef4444" stroke="#fca5a5" stroke-width="1.2"/>
            <text x="85" y="102" fill="#fff" font-size="7" font-weight="bold">ГА</text>
            <circle cx="62" cy="84" r="6" fill="#f8fafc" stroke="#f59e0b" stroke-width="1.5"/>
            <line x1="62" y1="84" x2="65" y2="80" stroke="#ef4444" stroke-width="1.5"/>
            <text x="53" y="74" fill="#fde047" font-size="7">Реле/Бар</text>

            <!-- Дом (на поверхности над зеленой линией) -->
            <polygon points="290,58 345,58 345,24 317,6 290,24" fill="#273549" stroke="#94a3b8" stroke-width="1.5"/>
            <rect x="300" y="32" width="14" height="12" fill="#38bdf8" opacity="0.7"/>
            <rect x="322" y="32" width="14" height="12" fill="#38bdf8" opacity="0.7"/>
            <text x="295" y="21" fill="#e2e8f0" font-size="8" font-weight="bold">Кухня / Ванная</text>

            <!-- Труба от насоса в кессон и под землей в дом -->
            <path d="M 78 150 L 78 98 L 318 98 L 318 45" fill="none" stroke="#1d4ed8" stroke-width="5" stroke-linecap="round"/>
            <path class="water-pipe-anim" d="M 78 150 L 78 98 L 318 98 L 318 45" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round"/>

            <!-- Подписи узлов -->
            <text x="145" y="92" fill="#71b1ff" font-size="9" font-weight="bold">Большой гидробак + Реле давления</text>
            <text x="145" y="114" fill="#94a3b8" font-size="8">Насос: режим «ВКЛ / ВЫКЛ» (100% мощность)</text>
          </svg>
        `
      },
      kesson_vfd: {
        badge: "Вариант 2 • Современная система",
        title: "Кессон с частотным преобразователем (ЧРП)",
        essence: "Похожа на первый вариант (оборудование в кессоне или доме), но вместо стандартного реле давления используется частотный преобразователь. Насос плавно регулирует обороты в зависимости от того, сколько кранов открыто в доме.",
        visual: "На схеме показан кессон, скважина и дом, но ключевой элемент — блок Частотного преобразователя (ЧРП) с цифровым дисплеем (частота тока плавно меняется от 35 до 50 Гц). Гидробак при этом используется компактный.",
        animText: "Когда вы открываете один кран, насос в скважине крутится на малых оборотах, поддерживая идеальное постоянное давление без скачков. Если открыть второй кран (душ + кухня), частотный преобразователь автоматически увеличивает обороты насоса, обеспечивая стабильный напор воды без просадок.",
        svg: `
          <svg viewBox="0 0 420 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
            <!-- Небо и грунт -->
            <rect x="0" y="0" width="420" height="58" fill="#16222f"/>
            <rect x="0" y="58" width="420" height="132" fill="#1e293b"/>
            <line x1="0" y1="58" x2="420" y2="58" stroke="#2e8b57" stroke-width="3"/>
            <text x="10" y="72" fill="#64748b" font-size="9">Уровень грунта (разрез)</text>

            <!-- Скважина 60м -->
            <rect x="68" y="65" width="20" height="120" fill="#0f172a" stroke="#475569" stroke-width="1.5"/>
            <text x="12" y="175" fill="#94a3b8" font-size="9">Скважина 60 м</text>

            <!-- Насос с плавными оборотами -->
            <rect x="72" y="150" width="12" height="26" rx="3" fill="#22d3ee"/>
            <circle cx="78" cy="163" r="3" fill="#ffffff"/>

            <!-- Кессон МИШКА -->
            <rect x="48" y="62" width="60" height="62" rx="4" fill="#1e3a5f" stroke="#22d3ee" stroke-width="2"/>
            <rect x="58" y="52" width="40" height="10" rx="2" fill="#22c55e" stroke="#15803d" stroke-width="1.5"/>
            <text x="48" y="47" fill="#86efac" font-size="9" font-weight="bold">Кессон «МИШКА»</text>

            <!-- Блок ЧРП с цифровым дисплеем 35-50 Гц и компактный бак 8л -->
            <rect x="53" y="72" width="26" height="20" rx="3" fill="#0f172a" stroke="#4ade80" stroke-width="1.5"/>
            <text x="56" y="85" fill="#4ade80" font-size="7" font-weight="bold">42Hz</text>
            <circle cx="93" cy="90" r="8" fill="#3b82f6" stroke="#93c5fd" stroke-width="1.2"/>
            <text x="89" y="93" fill="#fff" font-size="6" font-weight="bold">8л</text>

            <!-- Дом (на поверхности над зеленой линией) -->
            <polygon points="290,58 345,58 345,24 317,6 290,24" fill="#273549" stroke="#94a3b8" stroke-width="1.5"/>
            <rect x="300" y="32" width="14" height="12" fill="#22d3ee" opacity="0.8"/>
            <rect x="322" y="32" width="14" height="12" fill="#22d3ee" opacity="0.8"/>
            <text x="295" y="21" fill="#e2e8f0" font-size="8" font-weight="bold">Душ + Кухня</text>

            <!-- Труба от насоса в кессон и в дом -->
            <path d="M 78 150 L 78 98 L 318 98 L 318 45" fill="none" stroke="#0e7490" stroke-width="5" stroke-linecap="round"/>
            <path class="water-pipe-anim" d="M 78 150 L 78 98 L 318 98 L 318 45" fill="none" stroke="#22d3ee" stroke-width="2.5" stroke-linecap="round"/>

            <!-- Подписи узлов -->
            <text x="135" y="82" fill="#4ade80" font-size="9" font-weight="bold">ЧРП (35–50 Гц) + компактный бак</text>
            <text x="135" y="94" fill="#e2e8f0" font-size="8">Плавная регулировка оборотов насоса</text>
            <text x="135" y="114" fill="#94a3b8" font-size="8">Идеальное давление без скачков и просадок</text>
          </svg>
        `
      },
      adapter: {
        badge: "Вариант 3 • Бюджетная и скрытая схема",
        title: "Скважинный адаптер (оборудование в доме)",
        essence: "На поверхности нет громоздкого кессона — только аккуратный люк или оголовок. Соединение трубы со скважиной происходит под землей ниже глубины промерзания через специальный адаптер, а вся автоматика и гидробак выносятся в теплое помещение (в подвал или котельную дома).",
        visual: "На поверхности земли видна лишь небольшая крышка скважины. Ниже уровня промерзания грунта на обсадной трубе смонтирован скважинный адаптер, от которого отходит подземная труба прямо в дом.",
        animText: "Внутри отапливаемого помещения дома аккуратно размещены: большой гидробак, коллектор, фильтры и блок управления. При расходе воды сигнал поступает на погружный насос в скважине, вода по подземной трубе поступает в домовой узел и распределяется по точкам водоразбора (кухня, ванная). Это решение экономит место на участке и защищает оборудование от сырости.",
        svg: `
          <svg viewBox="0 0 420 190" width="100%" height="auto" xmlns="http://www.w3.org/2000/svg">
            <!-- Небо и грунт -->
            <rect x="0" y="0" width="420" height="58" fill="#16222f"/>
            <rect x="0" y="58" width="420" height="132" fill="#1e293b"/>
            <line x1="0" y1="58" x2="420" y2="58" stroke="#2e8b57" stroke-width="3"/>
            <text x="10" y="72" fill="#64748b" font-size="8">Ниже глубины промерзания</text>

            <!-- Скважина с аккуратной крышкой на поверхности -->
            <rect x="68" y="58" width="20" height="127" fill="#0f172a" stroke="#475569" stroke-width="1.5"/>
            <rect x="64" y="52" width="28" height="6" rx="2" fill="#f59e0b"/>
            <text x="38" y="46" fill="#fde047" font-size="8" font-weight="bold">Крышка скважины</text>

            <!-- Насос в скважине -->
            <rect x="72" y="150" width="12" height="26" rx="3" fill="#38bdf8"/>
            <circle cx="78" cy="163" r="3" fill="#ffffff"/>

            <!-- Латунный скважинный адаптер на обсадной трубе -->
            <rect x="82" y="92" width="12" height="12" rx="2" fill="#f59e0b" stroke="#fef08a" stroke-width="1.2"/>
            <text x="98" y="90" fill="#fde047" font-size="8" font-weight="bold">Адаптер TIM 1"</text>

            <!-- Дом с котельной/подвалом -->
            <polygon points="275,58 375,58 375,20 325,4 275,20" fill="#273549" stroke="#94a3b8" stroke-width="1.5"/>
            <rect x="275" y="58" width="100" height="56" fill="#1e293b" stroke="#64748b" stroke-width="1.5"/>
            <text x="283" y="28" fill="#e2e8f0" font-size="8" font-weight="bold">Дом (Кухня / Ванная)</text>
            <text x="282" y="70" fill="#93c5fd" font-size="7" font-weight="bold">Котельная / Подвал:</text>

            <!-- Гидробак, реле и фильтр внутри дома -->
            <rect x="338" y="76" width="22" height="32" rx="5" fill="#3b82f6" stroke="#93c5fd" stroke-width="1.2"/>
            <text x="342" y="95" fill="#fff" font-size="7" font-weight="bold">ГА</text>
            <circle cx="318" cy="86" r="5" fill="#f8fafc" stroke="#f59e0b" stroke-width="1.2"/>

            <!-- Труба от насоса через адаптер в дом -->
            <path d="M 78 150 L 78 98 L 338 98 L 338 42" fill="none" stroke="#1d4ed8" stroke-width="5" stroke-linecap="round"/>
            <path class="water-pipe-anim" d="M 78 150 L 78 98 L 338 98 L 338 42" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round"/>

            <text x="100" y="114" fill="#94a3b8" font-size="8">Экономит место на участке • Автоматика в тепле</text>
          </svg>
        `
      }
    };

    let showFullSchemeDetails = true;
    const VFD_TANK_KEYS = new Set(['tank_8bw', 'tank_24']);
    const LEGACY_DUPLICATE_TANK_KEYS = new Set(['tank_50', 'tank_80', 'tank_100', 'tank_150', 'tank_200', 'tank_300']);
    const DEFAULT_TANK_CATALOG = {
      tank_8bw: { name: 'Гидроаккумулятор для водоснабжения 8л BELAMOS 8BW синий, подвесной БЕЛАМОС', price: 1233 },
      tank_24: { name: 'Гидроаккумулятор 24л BELAMOS 24СТ2 синий', price: 1908 },
      tank_50_hit: { name: 'Гидроаккумулятор 50л Джилекс Г 50 «ХИТ»', price: 3784 },
      tank_50vt: { name: 'Гидроаккумулятор 50л BELAMOS 50VT', price: 3942 },
      tank_80vt: { name: 'Гидроаккумулятор 80л BELAMOS 80VT', price: 7567 },
      tank_100vt: { name: 'Гидроаккумулятор 100VT BELAMOS', price: 8412 },
      tank_300_dzhileks: { name: 'Гидроаккумулятор 300л Джилекс 300 В', price: 23050 }
    };

    function getEffectiveTankCatalog() {
      const srv = (window.SERVER_CONFIG && window.SERVER_CONFIG.tank_catalog && typeof window.SERVER_CONFIG.tank_catalog === 'object')
        ? window.SERVER_CONFIG.tank_catalog
        : {};
      const srvKeys = Object.keys(srv);
      const merged = {};
      // Если с сервера пришёл непустой каталог — берём его, но гарантируем наличие и ЧП-баков (8/24л), и ГА-баков (>24л)
      const hasSrvVfd = srvKeys.some(k => VFD_TANK_KEYS.has(k));
      const hasSrvGa = srvKeys.some(k => !VFD_TANK_KEYS.has(k) && !LEGACY_DUPLICATE_TANK_KEYS.has(k));
      if (!srvKeys.length) {
        Object.keys(DEFAULT_TANK_CATALOG).forEach(k => { merged[k] = { ...DEFAULT_TANK_CATALOG[k] }; });
        return merged;
      }
      if (!hasSrvVfd) {
        ['tank_8bw', 'tank_24'].forEach(k => { merged[k] = { ...DEFAULT_TANK_CATALOG[k] }; });
      }
      srvKeys.forEach(k => {
        if (LEGACY_DUPLICATE_TANK_KEYS.has(k) && (srv.tank_100vt || !hasSrvGa)) return;
        merged[k] = srv[k];
      });
      if (!hasSrvGa) {
        Object.keys(DEFAULT_TANK_CATALOG).forEach(k => {
          if (!VFD_TANK_KEYS.has(k) && !merged[k]) {
            merged[k] = { ...DEFAULT_TANK_CATALOG[k] };
          }
        });
      }
      return merged;
    }

    function tankOptionHtml(code, t, selectedCode) {
      const pr = parseFloat(t.price || 0);
      const sel = (code === selectedCode) ? ' selected' : '';
      const nm = String(t.name || code).replace(/"/g, '&quot;');
      const tLabel = `${t.name} — ${pr.toLocaleString('ru-RU')} ₽`;
      return `<option value="${code}" data-price="${pr}" data-name="${nm}"${sel}>${tLabel}</option>`;
    }

    function rebuildTankSelectForEquipType(equip_type) {
      const tSel = document.getElementById('chosen_tank');
      if (!tSel) return;
      const catalog = getEffectiveTankCatalog();
      const equip = equip_type || document.getElementById('equip_type')?.value || 'kesson_vfd';
      let prevVal = tSel.value || (equip === 'kesson_vfd' ? 'tank_8bw' : 'tank_100vt');
      const allKeys = Object.keys(catalog);
      let allowed = allKeys;
      if (equip === 'kesson_vfd') {
        // Кессон с частотным преобразователем: только 8л и 24л
        allowed = allKeys.filter(k => VFD_TANK_KEYS.has(k));
        if (!allowed.length) allowed = ['tank_8bw', 'tank_24'];
        if (!VFD_TANK_KEYS.has(prevVal) || !allowed.includes(prevVal)) prevVal = allowed.includes('tank_8bw') ? 'tank_8bw' : allowed[0];
      } else {
        // Кессон с гидробаком (и адаптер): все большие баки БЕЗ 8л и 24л
        allowed = allKeys.filter(k => !VFD_TANK_KEYS.has(k));
        if (!allowed.length) allowed = Object.keys(DEFAULT_TANK_CATALOG).filter(k => !VFD_TANK_KEYS.has(k));
        if (VFD_TANK_KEYS.has(prevVal) || !allowed.includes(prevVal)) {
          prevVal = allowed.includes('tank_100vt') ? 'tank_100vt' : allowed[0];
        }
      }
      let tHtml = '';
      allowed.forEach(code => {
        const entry = catalog[code] || DEFAULT_TANK_CATALOG[code];
        if (entry) {
          tHtml += tankOptionHtml(code, entry, prevVal);
        }
      });
      if (tHtml) {
        tSel.innerHTML = tHtml;
        tSel.value = prevVal;
      }
    }

    function onEquipTypeChanged() {
      const equip_type = document.getElementById('equip_type')?.value || 'kesson_vfd';
      syncTeslaEquipCards(equip_type);
      rebuildTankSelectForEquipType(equip_type);
      calcWell();
    }

    function toggleSchemeDetails() {
      showFullSchemeDetails = !showFullSchemeDetails;
      const equip_type = document.getElementById('equip_type')?.value || 'kesson_vfd';
      renderSchemeInfo(equip_type);
    }

    function renderSchemeInfo(equip_type) {
      const box = document.getElementById('scheme_info_container');
      if (!box) return;
      const d = SCHEME_DATA[equip_type] || SCHEME_DATA.kesson_vfd;

      box.innerHTML = `
        <div class="scheme-badge">${d.badge}</div>
        <div class="scheme-title">${d.title}</div>
        <div class="scheme-svg-wrap">${d.svg}</div>
        <div class="scheme-desc">
          <div style="margin-bottom:6px;"><b>Суть схемы:</b> ${d.essence}</div>
          ${showFullSchemeDetails ? `
            <div style="margin-bottom:6px;"><b>На схеме:</b> ${d.visual}</div>
            <div><b>Как работает система:</b> ${d.animText}</div>
          ` : ''}
        </div>
        <button type="button" class="scheme-toggle-btn" onclick="toggleSchemeDetails()">
          ${showFullSchemeDetails ? '🔼 Скрыть подробное описание схемы' : '🔽 Подробнее о работе этой схемы'}
        </button>
      `;
    }

    function roundLengthCustom(val) {
      const v = parseFloat(val);
      if (isNaN(v) || v <= 15) return 15;
      return Math.ceil(v / 5) * 5;
    }

    function onHousesCountChanged() {
      const housesCount = parseInt(document.getElementById('houses_count')?.value || '1', 10);
      const box2 = document.getElementById('house2_distance_box');
      if (box2) box2.style.display = (housesCount === 2) ? 'block' : 'none';
      const hcInput = document.getElementById('heat_cable_length');
      if (hcInput && (!hcInput.dataset.userTouched)) {
        hcInput.value = housesCount * 3;
      }
      calcWell();
    }

    function calcWell(forceReset = false) {
      if (isUserEdited && !forceReset) {
         // Optionally warn user
      }
      isUserEdited = false;

      const rawDepth = parseFloat(document.getElementById('pump_depth')?.value || 40) || 0;
      const rawDist1 = parseFloat(document.getElementById('trench_distance')?.value || 0) || 0;
      const housesCount = parseInt(document.getElementById('houses_count')?.value || '1', 10);
      const rawDist2 = (housesCount === 2) ? (parseFloat(document.getElementById('trench_distance_2')?.value || 0) || 0) : 0;

      // 1. Правило округления (<= 15 м -> 15 м; > 15 м -> вверх кратно 5)
      const depth = roundLengthCustom(rawDepth);
      const dist1 = rawDist1;
      const dist2 = (housesCount === 2) ? rawDist2 : 0;
      const distance = Number((dist1 + dist2).toFixed(3));

      // Обновляем подсказки округления в UI
      const depthHint = document.getElementById('depth_round_hint');
      if (depthHint) depthHint.innerText = `С учётом округления: ${depth} м`;
      const dist1Hint = document.getElementById('dist1_round_hint');
      if (dist1Hint) dist1Hint.innerText = !document.getElementById('trench_distance').value ? 'Введите метры или 0' : `В расчёт: ${dist1} м`;
      const dist2Hint = document.getElementById('dist2_round_hint');
      if (dist2Hint) dist2Hint.innerText = !document.getElementById('trench_distance_2').value ? 'Введите метры или 0' : `В расчёт: ${dist2} м (суммарная трасса: ${distance} м)`;

      const equip_type = document.getElementById('equip_type').value;
      renderSchemeInfo(equip_type);
      const kessonBox = document.getElementById('kesson_model_box');
      const adapterHydrantsBox = document.getElementById('adapter_hydrants_box');
      
      if (equip_type === 'adapter') {
          kessonBox.style.display = 'none';
          if (adapterHydrantsBox) adapterHydrantsBox.style.display = 'block';
      } else {
          kessonBox.style.display = 'block';
          if (adapterHydrantsBox) adapterHydrantsBox.style.display = 'none';
      }

      const includeHeatCable = document.getElementById('include_heat_cable')?.checked || false;
      const heatCableBox = document.getElementById('heat_cable_len_box');
      if (heatCableBox) heatCableBox.style.display = includeHeatCable ? 'block' : 'none';
      const heatCableLen = parseFloat(document.getElementById('heat_cable_length')?.value || (3 * housesCount)) || (3 * housesCount);

      const includeAdapterHydrants = (equip_type === 'adapter') && (document.getElementById('include_adapter_hydrants')?.checked || false);

      const kessonSelect = document.getElementById('chosen_kesson');
      const selectedOpt = kessonSelect.options[kessonSelect.selectedIndex];
      const kessonKey = kessonSelect.value;
      const priceTier = document.getElementById('kesson_price_tier')?.value || 'dealer';
      const dealerPrice = parseFloat(selectedOpt.getAttribute('data-dealer') || '42320');
      const retailPrice = parseFloat(selectedOpt.getAttribute('data-retail') || '70533');
      const baseKessonName = selectedOpt.getAttribute('data-name') || selectedOpt.text.split(' — ')[0];
      const kessonPrice = (priceTier === 'retail') ? retailPrice : dealerPrice;
      const tierBadge = (priceTier === 'retail') ? `Розн. ${retailPrice.toLocaleString('ru-RU')} ₽` : `Дилер ${dealerPrice.toLocaleString('ru-RU')} ₽ (Розн. ${retailPrice.toLocaleString('ru-RU')} ₽)`;
      const kessonName = `${baseKessonName} [${tierBadge}]`;

      const priceInfoEl = document.getElementById('kesson_price_info');
      if (priceInfoEl) {
        priceInfoEl.innerText = `Розн. ${retailPrice.toLocaleString('ru-RU')} ₽ | Дилер (скидка 40%): ${dealerPrice.toLocaleString('ru-RU')} ₽`;
      }
      const sgon32Qty = parseInt(document.getElementById('sgon_32_qty')?.value || '0', 10) || 0;

      const pumpSelect = document.getElementById('chosen_pump');
      const pumpOpt = pumpSelect.options[pumpSelect.selectedIndex];
      const pumpKey = pumpSelect.value;
      const pumpName = pumpOpt.getAttribute('data-name') || pumpOpt.text.split(' — ')[0];
      const pumpPriceAttr = pumpOpt.getAttribute('data-price');
      const pumpPriceText = pumpOpt.text.split(' — ')[1];
      const pumpPrice = (pumpPriceAttr !== null) ? parseFloat(pumpPriceAttr) : (pumpPriceText ? parseFloat(pumpPriceText.replace(/,/g, '.').replace(/[^0-9.]/g, '')) : 0);

      const tankSelect = document.getElementById('chosen_tank');
      if (tankSelect) {
        const curTankVal = tankSelect.value;
        const needVfdTank = (equip_type === 'kesson_vfd');
        const mismatch = !curTankVal
          || (needVfdTank && !VFD_TANK_KEYS.has(curTankVal))
          || (!needVfdTank && VFD_TANK_KEYS.has(curTankVal));
        if (mismatch) {
          rebuildTankSelectForEquipType(equip_type);
        }
      }
      const tankKey = tankSelect.value;
      const tankName = tankSelect.options[tankSelect.selectedIndex].getAttribute('data-name')
        || tankSelect.options[tankSelect.selectedIndex].text.split(' — ')[0];
      const tankPriceAttr = tankSelect.options[tankSelect.selectedIndex].getAttribute('data-price');
      const tankPriceText = tankSelect.options[tankSelect.selectedIndex].text.split(' — ')[1];
      const tankPrice = tankPriceAttr ? parseFloat(tankPriceAttr) : (tankPriceText ? parseFloat(tankPriceText.replace(/[^0-9.]/g, '')) : 0);

      const isVFD = (equip_type === 'kesson_vfd');
      currentItems = [];

      if (pumpPrice > 0) {
          currentItems.push({ item_key: pumpKey, name: pumpName, price: pumpPrice, qty: 1, unit: 'шт' });
      }

      const totalPipePnd32 = Number((depth + distance).toFixed(3));
      const reductQty = (housesCount === 2) ? 2 : 1;

      if (equip_type === 'adapter') {
          currentItems.push({ item_key: 'adapter_tim_1', name: 'Адаптер скважинный со сливным клапаном 1" TIM', price: 3627.31, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'cover_adapter', name: 'Крышка скважины Джилекс КС 110-133', price: 3351.60, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'pnd_coupling_32_1_hp', name: 'Муфта ПНД 32x1" HP Unidelta', price: 263.84, qty: 4 + (housesCount - 1), unit: 'шт' });
          currentItems.push({ item_key: tankKey, name: tankName + ' (в дом)', price: tankPrice, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'pressure_switch', name: 'Реле давления AQUARIO PS-5-2 (вращ.гайка) Акварио', price: 913, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'manometer', name: 'Манометр радиальный 0-10 бар Ø53мм (верт., корпус пластик, присоед. латунь 1/4")', price: 202, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'hose_giant_1_80cm', name: 'Подводка для воды угловая 1" 80см г/г ГИГАНТ', price: 864, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'valve_brass_1', name: 'Кран шаровой Вн/Нр (бабочка) 1"', price: 850, qty: housesCount, unit: 'шт' });
          currentItems.push({ item_key: 'brass_tee_1_bbb', name: 'Тройник для труб с внутренней резьбой ВВВ 1" латунь Millenium', price: 640.17, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'brass_tee_1_2_bbb', name: 'Тройник ВВВ 1/2" (латунь)', price: 269, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'brass_nipple_1', name: 'Ниппель НН 1" (латунь)', price: 196.76, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'brass_bushing_1_2_1_4', name: 'Футорка НВ 1/2"x1/4" (латунь)', price: 137, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'brass_nipple_1_2', name: 'Ниппель НН 1/2" (латунь)', price: 131, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'brass_nipple_1_2_1_4', name: 'Ниппель перех. НН 1/2"x1/4" (латунь)', price: 131, qty: 1, unit: 'шт' });

          if (includeAdapterHydrants) {
              currentItems.push({ item_key: 'hydrant_gdr_1900', name: 'Гидрант незамерзающий GDR " 1900 мм Беламос', price: 5902.80, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'tap_non_freezing_tim', name: 'Кран незамерзающий, 2.2м Гидрант W-HF0122 TIM', price: 7381.20, qty: 1, unit: 'шт' });
          }

          currentItems.push({ item_key: 'check_valve_1', name: 'Обратный клапан с металлическим седлом 1" г/ш Millennium', price: 1082, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'cable_clamp_4mm', name: 'Зажим для троса, AISI 316 (А4), 4мм', price: 50, qty: 4, unit: 'шт' });
          currentItems.push({ item_key: 'rope_3mm_304', name: 'Трос нержавеющая сталь 7х7 AISI 304, 3мм', price: 22, qty: depth, unit: 'м' });
          currentItems.push({ item_key: 'pipe_pnd_32', name: 'Труба ПНД 32х3,0 SDR 11 (PN 16) бух. 250м (синяя)', price: 83, qty: totalPipePnd32, unit: 'м' });
          currentItems.push({ item_key: 'pipe_pnd_20', name: 'Труба ПНД 20х2,0 SDR 11 (PN 16) бух. 500 м (синяя)', price: 36, qty: distance, unit: 'м' });
          currentItems.push({ item_key: 'cable_pvs_3x2_5', name: 'Кабель ПВС 3х2,5 белый гибкий', price: 84.89, qty: distance, unit: 'м' });
          currentItems.push({ item_key: 'pnd_coupling_32_32', name: 'Муфта ПНД 32x32 Unidelta', price: 417, qty: 1, unit: 'шт' });
          currentItems.push({ item_key: 'pnd_reduct_32_20', name: 'Муфта ПНД редукц. 32х20 Unidelta', price: 384, qty: reductQty, unit: 'шт' });
      } else {
          const inletCount = (housesCount === 2) ? 2 : 1;
          const valveBrassQty = inletCount;

          currentItems.push({ item_key: kessonKey, name: kessonName, price: kessonPrice, qty: 1, unit: 'шт' });
          if (sgon32Qty > 0) {
              currentItems.push({ item_key: 'sgon_32_extruder', name: 'Сгон 32 мм (экструдерная пайка) [Дилер: По согласованию / Розн. 380 ₽]', price: 380.00, qty: sgon32Qty, unit: 'шт' });
          }
          currentItems.push({ item_key: 'pipe_ppr_32', name: 'Труба полипропиленовая 32х5,4мм PN20 (цвет белый)', price: 162, qty: 4, unit: 'м' });

          if (isVFD) {
              currentItems.push({ item_key: 'ppr_elbow_90_32', name: 'Отвод 90° PP-R Millennium 32мм (цвет белый)', price: 76, qty: 4, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_elbow_45_32', name: 'Отвод 45° PP-R Millennium 32мм (цвет белый)', price: 71, qty: 4, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_plug_32', name: 'Заглушка PP-R Millennium 32мм (цвет белый)', price: 65, qty: 3, unit: 'шт' });
              currentItems.push({ item_key: 'valve_ppr_32', name: 'Кран шаровой PP-R VALFEX OPTIMA 32мм (цвет белый)', price: 160, qty: 4, unit: 'шт' });
              currentItems.push({ item_key: 'valve_watering_1_2', name: 'Кран шаровый VALFEX 1/2" водоразборный, ручка рычаг, с носиком под шланг', price: 466, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_tee_32', name: 'Тройник PP-R Millennium 32мм (цвет белый)', price: 82, qty: 3, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_coupling_32', name: 'Муфта PP-R Millennium 32мм (цвет белый)', price: 67, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_comb_elbow_32_1_2_bp', name: 'Отвод комб. с внутренней резьбой 90° PP-R Millennium 32-1/2" (цвет белый)', price: 170, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_comb_elbow_32_1_2_hp', name: 'Отвод комб. с наружной резьбой 90° PP-R Millennium 32-1/2" (цвет белый)', price: 152, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'hose_straight_1_2_60cm', name: 'Подводка для воды прямая 1/2" 60см г/г', price: 83, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'brass_bushing_1_2_1_4', name: 'Футорка НВ 1/2"x1/4" (латунь)', price: 137, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'pipe_pnd_20', name: 'Труба ПНД 20х2,0 SDR 11 (PN 16) бух. 500 м (синяя)', price: 36, qty: distance, unit: 'м' });
              currentItems.push({ item_key: 'pnd_coupling_32_32', name: 'Муфта ПНД 32x32 Unidelta', price: 417, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'pnd_reduct_32_20', name: 'Муфта ПНД редукц. 32х20 Unidelta', price: 384, qty: reductQty, unit: 'шт' });
              currentItems.push({ item_key: 'pnd_coupling_32_1_nr', name: 'Муфта ПНД 32x1" НР Unidelta', price: 231, qty: inletCount, unit: 'шт' });
              currentItems.push({ item_key: 'valve_brass_1', name: 'Кран шаровой Вн/Нр (бабочка) 1"', price: 850, qty: valveBrassQty, unit: 'шт' });
              currentItems.push({ item_key: 'check_valve_1', name: 'Обратный клапан с металлическим седлом 1" г/ш Millennium', price: 1082, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'pnd_coupling_32_1_nr', name: 'Муфта ПНД 32x1" НР Unidelta', price: 231, qty: inletCount, unit: 'шт' });
              currentItems.push({ item_key: 'well_head_osp', name: 'Оголовок для скважины Джилекс ОСП 110-133/32', price: 1840, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'pnd_elbow_32_32', name: 'Угол ПНД 32x32 Unidelta', price: 413, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'cable_clamp_4mm', name: 'Зажим для троса, AISI 316 (А4), 4мм', price: 50, qty: 4, unit: 'шт' });
              currentItems.push({ item_key: 'rope_3mm_304', name: 'Трос нержавеющая сталь 7х7 AISI 304, 3мм', price: 22, qty: depth, unit: 'м' });
              currentItems.push({ item_key: 'pipe_pnd_32', name: 'Труба ПНД 32х3,0 SDR 11 (PN 16) бух. 250м (синяя)', price: 83, qty: totalPipePnd32, unit: 'м' });
              currentItems.push({ item_key: 'plug_16a', name: 'Вилка электрическая прямая с заземлением белая 16А 250В', price: 124, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_trans_tee_32_1_2_bp', name: 'Тройник переходной комб. с внутренней резьбой PP-R Millennium 32x1/2"x32 (цвет белый)', price: 146, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_trans_tee_32_1_bp', name: 'Тройник переходной комб. с внутренней резьбой PP-R Millennium 32x1"x32 (цвет белый)', price: 289, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'vfd_fil10', name: 'Частотный преобразователь FIL-10 2.2KW 220V', price: 8513, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: tankKey, name: tankName, price: tankPrice, qty: 1, unit: 'шт' });
          } else {
              currentItems.push({ item_key: tankKey, name: tankName, price: tankPrice, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_elbow_90_32', name: 'Отвод 90° PP-R Millennium 32мм (цвет белый)', price: 76, qty: 4, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_elbow_45_32', name: 'Отвод 45° PP-R Millennium 32мм (цвет белый)', price: 71, qty: 4, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_plug_32', name: 'Заглушка PP-R Millennium 32мм (цвет белый)', price: 65, qty: 3, unit: 'шт' });
              currentItems.push({ item_key: 'valve_ppr_32', name: 'Кран шаровой PP-R VALFEX OPTIMA 32мм (цвет белый)', price: 160, qty: 4, unit: 'шт' });
              currentItems.push({ item_key: 'valve_watering_1_2', name: 'Кран шаровый VALFEX 1/2" водоразборный, ручка рычаг, с носиком под шланг', price: 466, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_trans_tee_32_1_hp', name: 'Тройник переходной комб. с наружной резьбой PP-R Millennium 32x1"x32 (цвет белый)', price: 220, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_tee_32', name: 'Тройник PP-R Millennium 32мм (цвет белый)', price: 82, qty: 3, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_coupling_32', name: 'Муфта PP-R Millennium 32мм (цвет белый)', price: 67, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_comb_elbow_32_1_2_bp', name: 'Отвод комб. с внутренней резьбой 90° PP-R Millennium 32-1/2" (цвет белый)', price: 170, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'ppr_comb_elbow_32_1_2_hp', name: 'Отвод комб. с наружной резьбой 90° PP-R Millennium 32-1/2" (цвет белый)', price: 152, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'hose_giant_1_80cm', name: 'Подводка для воды угловая 1" 80см г/г ГИГАНТ', price: 864, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'hose_straight_1_2_60cm', name: 'Подводка для воды прямая 1/2" 60см г/г', price: 83, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'pressure_switch', name: 'Реле давления AQUARIO PS-5-2 (вращ.гайка) Акварио', price: 913, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'manometer', name: 'Манометр радиальный 0-10 бар Ø53мм (верт., корпус пластик, присоед. латунь 1/4")', price: 202, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'brass_tee_1_2_bbb', name: 'Тройник ВВВ 1/2" (латунь)', price: 269, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'brass_nipple_1_2_3_8', name: 'Ниппель переходной НН 1/2"x3/8" (латунь)', price: 127, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'brass_nipple_1_2_1_4', name: 'Ниппель перех. НН 1/2"x1/4" (латунь)', price: 131, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'brass_bushing_1_2_1_4', name: 'Футорка НВ 1/2"x1/4" (латунь)', price: 137, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'brass_nipple_1_2', name: 'Ниппель НН 1/2" (латунь)', price: 131, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'pipe_pnd_20', name: 'Труба ПНД 20х2,0 SDR 11 (PN 16) бух. 500 м (синяя)', price: 36, qty: distance, unit: 'м' });
              currentItems.push({ item_key: 'pnd_coupling_32_32', name: 'Муфта ПНД 32x32 Unidelta', price: 417, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'pnd_reduct_32_20', name: 'Муфта ПНД редукц. 32х20 Unidelta', price: 384, qty: reductQty, unit: 'шт' });
              currentItems.push({ item_key: 'pnd_coupling_32_1_nr', name: 'Муфта ПНД 32x1" НР Unidelta', price: 231, qty: inletCount, unit: 'шт' });
              currentItems.push({ item_key: 'valve_brass_1', name: 'Кран шаровой Вн/Нр (бабочка) 1"', price: 850, qty: valveBrassQty, unit: 'шт' });
              currentItems.push({ item_key: 'check_valve_1', name: 'Обратный клапан с металлическим седлом 1" г/ш Millennium', price: 1082, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'pnd_coupling_32_1_nr', name: 'Муфта ПНД 32x1" НР Unidelta', price: 231, qty: inletCount, unit: 'шт' });
              currentItems.push({ item_key: 'well_head_osp', name: 'Оголовок для скважины Джилекс ОСП 110-133/32', price: 1840, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'pnd_elbow_32_32', name: 'Угол ПНД 32x32 Unidelta', price: 413, qty: 1, unit: 'шт' });
              currentItems.push({ item_key: 'cable_clamp_4mm', name: 'Зажим для троса, AISI 316 (А4), 4мм', price: 50, qty: 4, unit: 'шт' });
              currentItems.push({ item_key: 'rope_3mm_304', name: 'Трос нержавеющая сталь 7х7 AISI 304, 3мм', price: 22, qty: depth, unit: 'м' });
              currentItems.push({ item_key: 'pipe_pnd_32', name: 'Труба ПНД 32х3,0 SDR 11 (PN 16) бух. 250м (синяя)', price: 83, qty: totalPipePnd32, unit: 'м' });
              currentItems.push({ item_key: 'plug_16a', name: 'Вилка электрическая прямая с заземлением белая 16А 250В', price: 124, qty: 1, unit: 'шт' });
          }
      }

      if (housesCount === 2) {
          currentItems.push({
              item_key: 'pnd_tee_32',
              name: 'Тройник компрессионный ПНД 32х32х32 Unidelta (разветвитель на 2 дома)',
              price: 645.00,
              qty: 1,
              unit: 'шт'
          });
      }

      if (includeHeatCable && heatCableLen > 0) {
          currentItems.push({
              item_key: 'heat_cable',
              name: 'Кабель греющий саморегулирующийся (защита от замерзания)',
              price: 350.00,
              qty: heatCableLen,
              unit: 'м'
          });
          currentItems.push({
              item_key: 'heat_cable_kit',
              name: 'Монтажный набор для греющего кабеля',
              price: 1400.00,
              qty: housesCount,
              unit: 'шт'
          });
      }

      if (window.SERVER_CONFIG) {
        if (window.SERVER_CONFIG.prices) {
          currentItems.forEach(it => {
            if (it.item_key && window.SERVER_CONFIG.prices[it.item_key] !== undefined) {
              it.price = parseFloat(window.SERVER_CONFIG.prices[it.item_key]);
            }
          });
        }
        if (window.SERVER_CONFIG.kesson_models && window.SERVER_CONFIG.kesson_models[kessonKey]) {
          const km = window.SERVER_CONFIG.kesson_models[kessonKey];
          const dp = parseFloat(km.dealer_price ?? km.price ?? kessonPrice);
          const rp = parseFloat(km.retail_price ?? retailPrice);
          const usePrice = (priceTier === 'retail') ? rp : dp;
          const kit = currentItems.find(x => x.item_key === kessonKey);
          if (kit) kit.price = usePrice;
        }
        if (Array.isArray(window.SERVER_CONFIG.custom_bundle_items)) {
          window.SERVER_CONFIG.custom_bundle_items.forEach(cb => {
            if (cb.target === 'all_well' || cb.target === equip_type) {
              currentItems.push({
                item_key: cb.code,
                name: cb.name,
                price: parseFloat(cb.price) || 0,
                qty: parseFloat(cb.qty) || 1,
                unit: cb.unit || 'шт'
              });
            }
          });
        }
      }

      recalcAndRender();
    }

    function suggestHeatCableKit() {
      const hasHeatCable = currentItems.some(it => it.item_key === 'heat_cable' && it.qty > 0);
      if (hasHeatCable) {
        const housesCount = parseInt(document.getElementById('houses_count')?.value || '1', 10);
        let kitItem = currentItems.find(it => it.item_key === 'heat_cable_kit');
        if (!kitItem) {
          currentItems.push({
            item_key: 'heat_cable_kit',
            name: 'Монтажный набор для греющего кабеля',
            price: 1400.00,
            qty: housesCount,
            unit: 'шт'
          });
        } else if (kitItem.qty < 1) {
          kitItem.qty = housesCount;
        }
      }
    }

    function modifyItemQty(idx, delta) {
      if (!currentItems[idx]) return;
      isUserEdited = true;
      const previous = Number(currentItems[idx].qty);
      currentItems[idx].qty = Math.max(0, Number((previous + delta).toFixed(3)));
      if (currentItems[idx].qty === 0) {
        if (confirm(`Удалить «${currentItems[idx].name}» из сметы?`)) {
          currentItems.splice(idx, 1);
        } else currentItems[idx].qty = previous;
      }

      recalcAndRender();
      tgHapticImpact('light');
    }

    function setItemQtyManual(idx, val) {
      if (!currentItems[idx]) return;
      isUserEdited = true;
      const parsed = parseFloat(val);
      currentItems[idx].qty = (!isNaN(parsed) && parsed >= 0) ? parsed : 0;

      recalcAndRender();
    }

    function removeItem(idx) {
      if (!currentItems[idx]) return;
      isUserEdited = true;
      currentItems.splice(idx, 1);
      recalcAndRender();
    }


    let extraCatalogMasterOptions = [];
    let extraCatalogFilteredOptions = [];
    let extraCatalogActiveIdx = -1;

    function normalizeExtraSearchText(str) {
      return String(str || '').toLowerCase().replace(/ё/g, 'е');
    }

    function escapeExtraHtml(str) {
      return String(str || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function highlightExtraMatch(text, tokens) {
      if (!tokens || !tokens.length) return escapeExtraHtml(text);
      const raw = String(text || '');
      const norm = normalizeExtraSearchText(raw);
      const ranges = [];
      tokens.forEach(tok => {
        if (!tok) return;
        let pos = 0;
        while ((pos = norm.indexOf(tok, pos)) !== -1) {
          ranges.push([pos, pos + tok.length]);
          pos += tok.length;
        }
      });
      if (!ranges.length) return escapeExtraHtml(raw);
      ranges.sort((a, b) => a[0] - b[0]);
      const merged = [ranges[0]];
      for (let i = 1; i < ranges.length; i++) {
        const last = merged[merged.length - 1];
        if (ranges[i][0] <= last[1]) {
          last[1] = Math.max(last[1], ranges[i][1]);
        } else {
          merged.push(ranges[i]);
        }
      }
      let out = '';
      let cursor = 0;
      merged.forEach(([start, end]) => {
        if (start > cursor) out += escapeExtraHtml(raw.slice(cursor, start));
        out += '<mark>' + escapeExtraHtml(raw.slice(start, end)) + '</mark>';
        cursor = end;
      });
      if (cursor < raw.length) out += escapeExtraHtml(raw.slice(cursor));
      return out;
    }

    function syncExtraCatalogMasterFromSelect() {
      const sel = document.getElementById('extraCatalogSelect');
      if (!sel) return;
      extraCatalogMasterOptions = Array.from(sel.options)
        .filter(o => o.value && !o.disabled)
        .map(o => ({ value: o.value, text: o.text }));
      extraCatalogFilteredOptions = extraCatalogMasterOptions.slice();
    }

    function renderExtraCatalogSuggestions(matches, tokens) {
      const box = document.getElementById('extraCatalogSuggestions');
      if (!box) return;
      if (!matches.length) {
        box.innerHTML = '<div class="extra-suggestion-empty">Позиции по запросу не найдены</div>';
        box.style.display = 'block';
        return;
      }
      const limit = 30;
      const slice = matches.slice(0, limit);
      box.innerHTML = slice.map((item, idx) => {
        const activeCls = idx === extraCatalogActiveIdx ? ' active' : '';
        const safeVal = escapeExtraHtml(item.value).replace(/'/g, '&#39;');
        return `<div class="extra-suggestion-item${activeCls}" data-idx="${idx}" onmousedown="event.preventDefault(); selectExtraCatalogItem('${safeVal}', false);">`
          + `<span class="extra-suggestion-text">${highlightExtraMatch(item.text, tokens)}</span>`
          + `<button type="button" class="extra-suggestion-add" onmousedown="event.preventDefault(); event.stopPropagation(); selectExtraCatalogItem('${safeVal}', true);">+ Добавить</button>`
          + `</div>`;
      }).join('');
      box.style.display = 'block';
    }

    function closeExtraCatalogSuggestions() {
      const box = document.getElementById('extraCatalogSuggestions');
      if (box) box.style.display = 'none';
      extraCatalogActiveIdx = -1;
    }

    function openExtraCatalogSuggestions() {
      const input = document.getElementById('extraCatalogSearch');
      const query = (input ? input.value : '').trim();
      if (query) filterExtraCatalog(true);
    }

    function filterExtraCatalog(showDropdown) {
      const sel = document.getElementById('extraCatalogSelect');
      const input = document.getElementById('extraCatalogSearch');
      const clearBtn = document.getElementById('extraCatalogSearchClear');
      const metaEl = document.getElementById('extraCatalogSearchMeta');
      if (!sel) return;
      if (!extraCatalogMasterOptions.length) syncExtraCatalogMasterFromSelect();

      const rawQ = input ? input.value.trim() : '';
      if (clearBtn) clearBtn.style.display = rawQ ? 'inline-flex' : 'none';

      const normQ = normalizeExtraSearchText(rawQ);
      const tokens = normQ ? normQ.split(/\s+/).filter(Boolean) : [];
      const prevVal = sel.value;

      const matches = tokens.length
        ? extraCatalogMasterOptions.filter(opt => {
            const hay = normalizeExtraSearchText(opt.text + ' ' + opt.value);
            return tokens.every(tok => hay.includes(tok));
          })
        : extraCatalogMasterOptions.slice();

      extraCatalogFilteredOptions = matches;
      extraCatalogActiveIdx = matches.length ? 0 : -1;

      if (matches.length) {
        sel.innerHTML = matches.map(opt =>
          `<option value="${escapeExtraHtml(opt.value)}">${escapeExtraHtml(opt.text)}</option>`
        ).join('');
        if (matches.some(m => m.value === prevVal)) {
          sel.value = prevVal;
        } else {
          sel.value = matches[0].value;
        }
      } else {
        sel.innerHTML = '<option value="" disabled selected>Ничего не найдено по запросу</option>';
      }

      if (metaEl) {
        if (tokens.length) {
          metaEl.style.display = 'block';
          metaEl.textContent = matches.length
            ? `Найдено позиций: ${matches.length} из ${extraCatalogMasterOptions.length}`
            : 'Совпадений не найдено — попробуйте другое слово';
        } else {
          metaEl.style.display = 'none';
          metaEl.textContent = '';
        }
      }

      if (showDropdown && tokens.length) {
        renderExtraCatalogSuggestions(matches, tokens);
      } else {
        closeExtraCatalogSuggestions();
      }
    }

    function selectExtraCatalogItem(code, addImmediately) {
      const sel = document.getElementById('extraCatalogSelect');
      if (!sel || !code) return;
      if (!Array.from(sel.options).some(o => o.value === code)) {
        const found = extraCatalogMasterOptions.find(o => o.value === code);
        if (found) {
          sel.innerHTML = `<option value="${escapeExtraHtml(found.value)}">${escapeExtraHtml(found.text)}</option>`;
        }
      }
      sel.value = code;
      closeExtraCatalogSuggestions();
      if (addImmediately) {
        addCatalogItem();
      }
    }

    function clearExtraCatalogSearch() {
      const input = document.getElementById('extraCatalogSearch');
      if (input) {
        input.value = '';
        input.focus();
      }
      filterExtraCatalog(false);
    }

    function handleExtraCatalogSearchKey(e) {
      const box = document.getElementById('extraCatalogSuggestions');
      const isOpen = box && box.style.display === 'block';
      const maxIdx = Math.min(extraCatalogFilteredOptions.length, 30) - 1;
      if (e.key === 'Escape') {
        closeExtraCatalogSuggestions();
        return;
      }
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        if (!isOpen && extraCatalogFilteredOptions.length) {
          filterExtraCatalog(true);
          return;
        }
        if (maxIdx >= 0) {
          extraCatalogActiveIdx = extraCatalogActiveIdx < maxIdx ? extraCatalogActiveIdx + 1 : 0;
          const tokens = normalizeExtraSearchText(e.target.value.trim()).split(/\s+/).filter(Boolean);
          renderExtraCatalogSuggestions(extraCatalogFilteredOptions, tokens);
          const sel = document.getElementById('extraCatalogSelect');
          if (sel && extraCatalogFilteredOptions[extraCatalogActiveIdx]) {
            sel.value = extraCatalogFilteredOptions[extraCatalogActiveIdx].value;
          }
        }
        return;
      }
      if (e.key === 'ArrowUp') {
        e.preventDefault();
        if (maxIdx >= 0) {
          extraCatalogActiveIdx = extraCatalogActiveIdx > 0 ? extraCatalogActiveIdx - 1 : maxIdx;
          const tokens = normalizeExtraSearchText(e.target.value.trim()).split(/\s+/).filter(Boolean);
          renderExtraCatalogSuggestions(extraCatalogFilteredOptions, tokens);
          const sel = document.getElementById('extraCatalogSelect');
          if (sel && extraCatalogFilteredOptions[extraCatalogActiveIdx]) {
            sel.value = extraCatalogFilteredOptions[extraCatalogActiveIdx].value;
          }
        }
        return;
      }
      if (e.key === 'Enter') {
        e.preventDefault();
        const picked = extraCatalogFilteredOptions[extraCatalogActiveIdx >= 0 ? extraCatalogActiveIdx : 0];
        if (picked) {
          selectExtraCatalogItem(picked.value, true);
        }
      }
    }

    document.addEventListener('click', function(ev) {
      const wrap = document.getElementById('extraCatalogSearchWrap');
      if (wrap && !wrap.contains(ev.target)) {
        closeExtraCatalogSuggestions();
      }
    });

    function addCatalogItem() {
      const select = document.getElementById('extraCatalogSelect');
      if (!select || select.selectedIndex < 0) return;
      const val = select.value;
      if (!val) return;
      const text = select.options[select.selectedIndex].text;

      const catalogPrices = {
        "pipe_pnd_32": { name: "Труба ПНД 32х3,0 SDR 11 (PN 16) бух. 250м (синяя)", price: 83.00, unit: "м" },
        "pipe_pnd_20": { name: "Труба ПНД 20х2,0 SDR 11 (PN 16) бух. 500 м (синяя)", price: 36.00, unit: "м" },
        "cable_pvs_3x2_5": { name: "Кабель ПВС 3х2,5 белый гибкий", price: 84.89, unit: "м" },
        "rope_3mm_304": { name: "Трос нержавеющая сталь 7х7 AISI 304, 3мм", price: 22.00, unit: "м" },
        "cable_clamp_4mm": { name: "Зажим для троса, AISI 316 (А4), 4мм", price: 50.00, unit: "шт" },
        "vfd_fil10": { name: "Частотный преобразователь FIL-10 2.2KW 220V", price: 8513.00, unit: "шт" },
        "tank_8bw": { name: "Гидроаккумулятор для водоснабжения 8л BELAMOS 8BW синий, подвесной БЕЛАМОС", price: 1233.00, unit: "шт" },
        "tank_50": { name: "Гидроаккумулятор 50VT BELAMOS", price: 5421.00, unit: "шт" },
        "tank_100": { name: "Гидроаккумулятор 100VT BELAMOS", price: 8412.00, unit: "шт" },
        "pressure_switch": { name: "Реле давления AQUARIO PS-5-2 (вращ.гайка) Акварио", price: 913.00, unit: "шт" },
        "manometer": { name: 'Манометр радиальный 0-10 бар Ø53мм (верт., корпус пластик, присоед. латунь 1/4")', price: 202.00, unit: "шт" },
        "check_valve_1": { name: 'Обратный клапан с металлическим седлом 1" г/ш Millennium', price: 1082.00, unit: "шт" },
        "well_head_osp": { name: "Оголовок для скважины Джилекс ОСП 110-133/32", price: 1840.00, unit: "шт" },
        "valve_watering_1_2": { name: 'Кран шаровый VALFEX 1/2" водоразборный, ручка рычаг, с носиком под шланг', price: 466.00, unit: "шт" },
        "valve_brass_1": { name: 'Кран шаровой Вн/Нр (бабочка) 1"', price: 850.00, unit: "шт" },
        "valve_ppr_32": { name: "Кран шаровой PP-R VALFEX OPTIMA 32мм (цвет белый)", price: 160.00, unit: "шт" },
        "ppr_union_32_1": { name: "Муфта разъемная PP-R 32-1' ВР (американка)", price: 648.03, unit: "шт" },
        "sgon_32_extruder": { name: "Сгон 32 мм (экструдерная пайка) [Дилер: По согласованию / Розн. 380 ₽]", price: 380.00, unit: "шт" },
        "heat_cable": { name: "Кабель греющий саморегулирующийся (защита от замерзания)", price: 350.00, unit: "м" },
        "heat_cable_kit": { name: "Монтажный набор для греющего кабеля", price: 1400.00, unit: "шт" },
        "pnd_tee_32": { name: "Тройник компрессионный ПНД 32х32х32 Unidelta", price: 645.00, unit: "шт" },
        "pnd_reduct_32_20": { name: "Муфта ПНД редукц. 32х20 Unidelta", price: 384.00, unit: "шт" },
        "hydrant_gdr_1900": { name: 'Гидрант незамерзающий GDR " 1900 мм Беламос', price: 5902.80, unit: "шт" },
        "tap_non_freezing_tim": { name: "Кран незамерзающий, 2.2м Гидрант W-HF0122 TIM", price: 7381.20, unit: "шт" },
        "pump_waterstry_3_90": { name: "Скважинный насос WATERSTRY 3\" 3ST 3-90 (Н=108м, 5.4м3/час, каб. 1м, 1.5kW, 230V)", price: 19484.72, unit: "шт" },
        "pump_waterstry_2_50": { name: "Скважинный насос WATERSTRY 3\" 3ST 2-50 (Н=64м, 3.6м3/час, 0.55kW, 230V)", price: 12327.42, unit: "шт" },
        "pump_waterstry_2_120": { name: "Скважинный насос WATERSTRY 3\" 3ST 2-120 тм (1.5kW, 230V)", price: 19092.00, unit: "шт" },
        "pump_waterstry_2_85": { name: "Скважинный насос WATERSTRY 3\" 3ST 2-85 (0.92kW, 230V)", price: 13800.00, unit: "шт" },
        "pump_waterstry_1_60": { name: "Скважинный насос WATERSTRY 3\" 3ST 1-60 тм (Н=64м, 2.7м3/ч, каб. 1м, 0.37kW, 230V)", price: 11084.56, unit: "шт" },
        "pump_waterstry_2_100": { name: "Скважинный насос WATERSTRY 3\" 3ST 2-100 тм (1.1kW, 230V)", price: 16574.72, unit: "шт" },
        "pump_pw_tf3_80": { name: "Насос скважинный Power Water PW TF3-80 2.0 (каб. 50м, 85м, 3м3/час)", price: 14292.09, unit: "шт" },
        "pump_pw_tf3_60": { name: "Насос скважинный Power Water PW TF3-60 2.0 (каб. 35м, 65м, 3м3/час)", price: 11806.14, unit: "шт" },
        "pump_pw_tf3_40": { name: "Насос скважинный Power Water PW TF3-40 2.0 (каб. 20м, 45м, 3м3/час)", price: 9427.50, unit: "шт" },
        "pump_pw_tf3_110": { name: "Насос скважинный Power Water PW TF3-110 2.0 (каб. 65м, 110м, 3м3/час)", price: 18435.00, unit: "шт" },
        "pump_belamos_tf3_80_50m": { name: "Насос скважинный Belamos TF3-80 (2.7 м3/час, 45 л/мин, Н-80 м, d-78 мм, каб. 50 м)", price: 14695.20, unit: "шт" },
        "pump_belamos_tf3_80_1_5m": { name: "Насос скважинный Belamos TF3-80 (2.7 м3/час, 45 л/мин, Н-80 м, d-78 мм, каб. 1.5 м)", price: 11152.80, unit: "шт" },
        "pump_belamos_tf3_60": { name: "Насос скважинный Belamos TF3-60 (2.7 м3/час, 45 л/мин, Н-60 м, d-78 мм, каб. 35м)", price: 20350.00, unit: "шт" },
        "pump_belamos_tf3_40": { name: "Насос скважинный Belamos TF3-40 (2.7 м3/час, 45 л/мин, Н-40 м, d-78 мм, каб. 20 м)", price: 9771.60, unit: "шт" },
        "pump_belamos_tf3_200": { name: "Насос скважинный Belamos TF3-200 (2.7 м3/час, 45 л/мин, Н-200 м, d-78 мм, каб. 80 м)", price: 35043.60, unit: "шт" },
        "pump_belamos_tf3_150": { name: "Насос скважинный Belamos TF3-150 (2.7 м3/час, 45 л/мин, Н-150 м, d-78 мм, каб. 80м)", price: 25555.20, unit: "шт" },
        "pump_belamos_tf3_110_65m": { name: "Насос скважинный Belamos TF3-110 (2.7 м3/час, 45 л/мин, Н-110 м, d-78 мм, каб. 65 м)", price: 18363.60, unit: "шт" },
        "pump_belamos_tf3_110_1_5m": { name: "Насос скважинный Belamos TF3-110 (2.7 м3/час, 45 л/мин, Н-110 м, d-78 мм, каб. 1.5 м)", price: 12730.80, unit: "шт" },
        "pump_aquario_75_1_5m": { name: "Насос скважинный Aquario ASP1E-75-75 (встр. конд., каб. 1.5м, Q-50 л/мин, Н-85м)", price: 14976.00, unit: "шт" },
        "pump_aquario_125_15m": { name: "Насос скважинный Aquario ASP1E-125-75 (встр. конд., каб. 15м, Q-50 л/мин, Н-135м)", price: 22959.73, unit: "шт" },
        "pump_aquario_100_60m": { name: "Насос скважинный Aquario ASP1E-100-75 (встр. конд., каб. 60м, Q-50 л/мин, Н-110м)", price: 27251.63, unit: "шт" },
        "pump_aquario_55_35m": { name: "Насос погружной скважинный Aquario ASP1E-55-75 (3 м3/час, 50 л/мин, Н-60 м, d-76 мм, каб. 35 м)", price: 16321.52, unit: "шт" },
        "pump_belamos_dwp_180": { name: "Насос дренажный Belamos DWP 180 (116 л/мин, каб. 10м, Н-6м, с измельчителем для грязной воды)", price: 6083.75, unit: "шт" },
        "pump_belamos_omega_25": { name: "Насос погружной Belamos Omega 25 (83 л/мин, Н-6м, каб. 6м)", price: 3064.80, unit: "шт" }
      };

      let info = catalogPrices[val];
      if (window.SERVER_CONFIG && Array.isArray(window.SERVER_CONFIG.extra_catalog)) {
        const foundExtra = window.SERVER_CONFIG.extra_catalog.find(x => x.code === val);
        if (foundExtra) {
          info = { name: foundExtra.name, price: parseFloat(foundExtra.price) || 0, unit: foundExtra.unit || "шт" };
        }
      }
      if (info && window.SERVER_CONFIG && window.SERVER_CONFIG.prices && window.SERVER_CONFIG.prices[val] !== undefined) {
        info.price = parseFloat(window.SERVER_CONFIG.prices[val]);
      }
      if (!info) info = { name: text, price: 500, unit: "шт" };
      
      const existing = currentItems.find(it => it.item_key === val || it.name === info.name);
      if (existing) {
        existing.qty += 1;
        isUserEdited = true;
      } else {
        currentItems.push({
          item_key: val,
          name: info.name,
          price: info.price,
          unit: info.unit,
          qty: 1
        });
        isUserEdited = true;
      }
      // 3. Если добавили греющий кабель вручную из каталога — обязательно добавляем Монтажный набор (1400 ₽)
      if (val === 'heat_cable') suggestHeatCableKit();
      recalcAndRender();
    }

    function recalcAndRender() {
      const modPct = parseFloat(window.USER_PERSONAL_MODIFIER || 0);
      const factor = Math.max(0, 1.0 + (modPct / 100.0));

      const banner = document.getElementById('personalDiscountBanner');
      if (banner) {
        if (modPct < 0) {
          banner.style.display = 'block';
          banner.style.background = '#143325';
          banner.style.borderColor = '#22c55e';
          banner.style.color = '#86efac';
          banner.innerText = `🏷 Для вашего аккаунта действует персональная скидка ${modPct}% (цены пересчитаны автоматически)`;
        } else {
          banner.style.display = 'none';
        }
      }

      currentTotal = 0;
      let html = '<div style="display:flex; flex-direction:column; gap:2px;">';
      currentItems.forEach((it, idx) => {
        if (it.base_price === undefined) {
          it.base_price = parseFloat(it.price) || 0;
        }
        it.price = Math.round(it.base_price * factor * 100) / 100;
        it._modifier_applied = true;

        const itemSum = it.qty * it.price;
        currentTotal += itemSum;
        const qtyFormatted = (typeof it.qty === 'number') ? it.qty : parseFloat(it.qty || 0);

        const curLang = document.getElementById('langSelect').value || 'ru';
        let displayName = it.name;
        if (it.item_key && typeof ITEM_NAMES !== 'undefined' && ITEM_NAMES[it.item_key] && ITEM_NAMES[it.item_key][curLang]) {
          displayName = ITEM_NAMES[it.item_key][curLang];
        }

        const unitMap = {
          'м': { ru: 'м', tj: 'м', uz: 'm', hy: 'մ', ky: 'м' },
          'шт': { ru: 'шт', tj: 'дона', uz: 'dona', hy: 'հատ', ky: 'даана' },
          'компл.': { ru: 'компл.', tj: 'маҷм.', uz: "to'plam", hy: 'հավաք.', ky: 'компл.' }
        };
        const curUnit = it.unit || 'шт';
        const displayUnit = (unitMap[curUnit] && unitMap[curUnit][curLang]) ? unitMap[curUnit][curLang] : curUnit;

        html += `
        <div class="spec-item">
          <div class="spec-header">
            <div class="spec-name">
              ${idx+1}. ${displayName}
              <div class="spec-unit-price tabular">${it.price.toLocaleString('ru-RU', {minimumFractionDigits: 2})} ₽ / ${displayUnit}</div>
            </div>
            <button class="del-btn" type="button" title="Убрать" onclick="removeItem(${idx})">✕</button>
          </div>
          <div class="spec-controls-row">
            <div style="display:flex; align-items:center;">
              <div class="qty-ctrl">
                <button class="qty-btn" type="button" onclick="tgHapticSelection(); modifyItemQty(${idx}, -1)">−</button>
                <input class="qty-input tabular" type="number" min="0" step="any" value="${qtyFormatted}" onchange="setItemQtyManual(${idx}, this.value)">
                <button class="qty-btn" type="button" onclick="tgHapticSelection(); modifyItemQty(${idx}, 1)">+</button>
              </div>
              <span class="spec-unit-tag">${displayUnit}</span>
            </div>
            <div class="spec-subtotal tabular">${itemSum.toLocaleString('ru-RU', {minimumFractionDigits: 2})} ₽</div>
          </div>
        </div>`;
      });
      html += '</div>';

      document.getElementById('spec-list').innerHTML = html;
      document.getElementById('kesson-total').innerText = currentTotal.toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';
      if (typeof refreshAllTotalsWithDelivery === 'function') {
        refreshAllTotalsWithDelivery();
      }
    }

    async function sendOrder() {
      const btn = document.getElementById('btnSubmit');
      try {
        const lang = document.getElementById('langSelect').value || 'ru';
        const t = DICT[lang] || DICT.ru;

        const phone = document.getElementById('contactPhone').value.trim();
        if (!phone || phone.length < 6) {
          alert(t.errPhone);
          document.getElementById('contactPhone').focus();
          return;
        }

        const name = document.getElementById('contactName').value.trim() || 'Монтажник';
        const contactCompanyEl = document.getElementById('contactCompany');
        const company = contactCompanyEl ? contactCompanyEl.value.trim() : '';
        const customerName = (document.getElementById('customerName')?.value || '').trim();
        const customerPhone = (document.getElementById('customerPhone')?.value || '').trim();

        let deliveryDetails = '';
        let deliveryType = '';
        let itemsToOrder = [];
        let worksItemsPayload = [];
        let totalAmount = 0;

        const wantGoods = includeGoods && currentOrderMode !== 'works';
        const wantWorks = includeWorks && currentOrderMode !== 'materials';

        if (!wantGoods && !wantWorks) {
          alert('Выберите раздел заказа: материалы, работы или материалы и работы.');
          return;
        }

        const goodsOk = wantGoods && hasSelectedGoods();
        if (goodsOk && activeTab === 'well') {
          const count = Number(document.getElementById('houses_count').value);
          for (const id of ['trench_distance','trench_distance_2'].slice(0, count)) {
            const input = document.getElementById(id);
            if (!input.value || !input.checkValidity()) {
              alert('Укажите расстояние до каждого дома в метрах. Если трассы нет, введите 0.');
              input.focus();
              return;
            }
          }
        }
        const worksOk = wantWorks && hasSelectedWorks();
        if (!goodsOk && !worksOk) {
          alert('Добавьте позиции в смету: выберите оборудование/товары и/или монтажные работы.');
          return;
        }
        if (currentOrderMode === 'works' && !worksOk) {
          alert('Пожалуйста, выберите хотя бы одну услугу из списка работ!');
          return;
        }

        if (wantWorks) {
          const addr = document.getElementById('deliveryAddress').value.trim();
          if (!addr) {
            alert('Пожалуйста, укажите адрес объекта или поставьте точку на карте!');
            document.getElementById('deliveryAddress').focus();
            return;
          }
          const dTime = document.getElementById('deliveryTime').value.trim() || 'В согласованное время';
          const worksPart = `Объект: ${addr} | Время: ${dTime}`;
          worksItemsPayload = buildWorksItemsForPayload();
          if (wantGoods && goodsOk) {
            deliveryType = 'Комплексный заказ: материалы + монтаж и работы';
            deliveryDetails = worksPart;
          } else {
            deliveryType = 'Выезд монтажной бригады на объект';
            deliveryDetails = worksPart;
          }
        }

        if (wantGoods && goodsOk) {
          const logisticsType = document.getElementById('logisticsType').value;
          if (!wantWorks || !worksOk) {
            if (logisticsType === 'pickup') {
              deliveryType = 'Самовывоз со склада';
              const pTime = document.getElementById('pickupDateTime').value.trim();
              deliveryDetails = pTime ? pTime : 'Самовывоз со склада';
            } else {
              deliveryType = 'Доставка на объект';
              const addr = document.getElementById('deliveryAddress').value.trim();
              if (!addr) {
                alert(t.errDelivery);
                document.getElementById('deliveryAddress').focus();
                return;
              }
              const dTime = document.getElementById('deliveryTime').value.trim() || 'В течение дня';
              deliveryDetails = `Адрес: ${addr} | Время: ${dTime}`;
            }
          } else if (logisticsType === 'delivery') {
            const addr = document.getElementById('deliveryAddress').value.trim();
            const dTime = document.getElementById('deliveryTime').value.trim() || 'В течение дня';
            deliveryDetails += ` | Доставка материалов: ${addr} (${dTime})`;
          } else {
            const pTime = document.getElementById('pickupDateTime').value.trim() || 'Самовывоз со склада';
            deliveryDetails += ` | Материалы: самовывоз (${pTime})`;
          }
        }

        const goodsItems = wantGoods && goodsOk ? currentItems.filter(it => it.qty > 0) : [];
        itemsToOrder = goodsItems.concat(worksItemsPayload);
        totalAmount = goodsItems.reduce((s, it) => s + it.qty * it.price, 0)
          + worksItemsPayload.reduce((s, it) => s + it.qty * it.price, 0);
        if (currentOrderMode === 'combined') {
          updateGrandTotal();
          totalAmount = (currentTotal || 0) + getWorksSubtotal();
        }

        const tgApp = window.Telegram ? window.Telegram.WebApp : null;
        let tgUserId = getCurrentTelegramUserId() || 0;
        let tgUserTag = '';
        if (tgApp && tgApp.initDataUnsafe && tgApp.initDataUnsafe.user) {
            tgUserId = tgApp.initDataUnsafe.user.id || tgUserId;
            tgUserTag = tgApp.initDataUnsafe.user.username ? '@' + tgApp.initDataUnsafe.user.username : '';
        }

        const equipEl = document.getElementById('equip_type');
        const kessonEl = document.getElementById('chosen_kesson');
        const tankEl = document.getElementById('chosen_tank');
        const pumpEl = document.getElementById('chosen_pump');

        const chargeDelivery = isDeliveryFeeActive();
        if (chargeDelivery && !deliveryQuote) {
          const addrTry = document.getElementById('deliveryAddress').value.trim();
          if (addrTry) {
            await calculateDeliveryByAddress(addrTry);
          }
        }
        if (chargeDelivery && !deliveryQuote) {
          alert('Пожалуйста, поставьте точку на карте или нажмите «Найти» по адресу, чтобы рассчитать доставку по дорогам.');
          return;
        }
        const activeDelPrice = chargeDelivery ? getActiveDeliveryPrice() : 0;
        const activeWorksOver150 = (wantWorks && worksOk && typeof getActiveWorksOver150Surcharge === 'function') ? getActiveWorksOver150Surcharge() : 0;
        const finalTotalAmount = totalAmount + activeWorksOver150 + activeDelPrice;
        const cleanAddrText = document.getElementById('deliveryAddress').value.trim();

        const payload = {
          mode: currentOrderMode === 'works' ? 'works' : (currentOrderMode === 'combined' ? 'combined' : activeTab),
          include_goods: wantGoods && goodsOk,
          include_works: wantWorks && worksOk,
          works_items: worksItemsPayload,
          lang: lang,
          client_name: name,
          partner_name: name,
          worker_name: name,
          end_client_name: customerName,
          customer_name: customerName,
          company: company,
          phone: phone,
          customer_phone: customerPhone,
          delivery_type: deliveryType,
          delivery_info: deliveryDetails,
          charge_delivery_fee: chargeDelivery,
          delivery_address: chargeDelivery ? cleanAddrText : '',
          delivery_lat: (chargeDelivery && deliveryQuote) ? deliveryQuote.delivery_lat : null,
          delivery_lon: (chargeDelivery && deliveryQuote) ? deliveryQuote.delivery_lon : null,
          delivery_distance_km: (chargeDelivery && deliveryQuote) ? deliveryQuote.distance_km_billed : null,
          delivery_distance_km_billed: (chargeDelivery && deliveryQuote) ? deliveryQuote.distance_km_billed : null,
          delivery_distance_km_raw: (chargeDelivery && deliveryQuote) ? deliveryQuote.distance_km_raw : null,
          delivery_price: activeDelPrice,
          delivery_base_rub: (chargeDelivery && deliveryQuote) ? deliveryQuote.base_rub : 3000,
          delivery_per_km_rub: (chargeDelivery && deliveryQuote) ? deliveryQuote.per_km_rub : 55,
          yandex_navi_url: (chargeDelivery && deliveryQuote) ? deliveryQuote.yandex_navi_url : null,
          user_id: tgUserId,
          init_data: (tgApp && tgApp.initData) ? tgApp.initData : '',
          worker_tag: tgUserTag,
          equip_type: equipEl ? equipEl.value : 'kesson_vfd',
          chosen_kesson: kessonEl ? kessonEl.value : 'kesson_m1',
          price_tier: document.getElementById('kesson_price_tier')?.value || 'dealer',
          chosen_tank: tankEl ? tankEl.value : 'tank_100vt',
          chosen_pump: pumpEl ? pumpEl.value : 'pump_none',
          houses_count: parseInt(document.getElementById('houses_count')?.value || '1', 10),
          sgon_32_qty: Number(document.getElementById('sgon_32_qty')?.value || 0),
          depth: roundLengthCustom(document.getElementById('pump_depth')?.value || 40),
          distance: Number(document.getElementById('trench_distance')?.value || 0),
          distances: (parseInt(document.getElementById('houses_count')?.value || '1', 10) === 2)
            ? [Number(document.getElementById('trench_distance')?.value || 0), Number(document.getElementById('trench_distance_2')?.value || 0)]
            : [Number(document.getElementById('trench_distance')?.value || 0)],
          include_heat_cable: document.getElementById('include_heat_cable')?.checked || false,
          heat_cable_length: parseFloat(document.getElementById('heat_cable_length')?.value || 3) || 3,
          include_adapter_hydrants: document.getElementById('include_adapter_hydrants')?.checked || false,
          items: itemsToOrder,
          total: finalTotalAmount
        };

        if (btn) {
            btn.innerText = t.sending || "Отправка...";
            btn.disabled = true;
        }

        const res = await fetch('/api/miniapp_order', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify(payload)
        });
        const resp = await res.json();

        if (resp.status === 'ok') {
          document.getElementById('containerMaterials').style.display = 'none';
          document.getElementById('containerWorks').style.display = 'none';
          const combCard = document.getElementById('combinedTotalCard');
          if (combCard) combCard.style.display = 'none';

          setSheetBackdrop(true);
          setFloatingDockVisible(false);
          const receipt = document.getElementById('receipt-modal');
          receipt.style.display = 'block';
          document.getElementById('receipt-id').innerText = 'Заказ #' + resp.order_id;
          document.getElementById('receipt-total').innerText = (resp.total || finalTotalAmount).toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';

          let detHtml = `<p><b>🏢 Партнёр / контакт:</b> ${name}</p><p><b>🆔 Telegram ID:</b> <code>${tgUserId || 'Не определен'}</code></p><p><b>📞 Телефон партнёра:</b> ${phone}</p>`;
          if (customerName) {
            detHtml += `<p><b>🏠 Клиент (на объекте):</b> ${customerName}</p>`;
          }
          if (customerPhone) {
            detHtml += `<p><b>📱 Телефон клиента (на объекте):</b> ${customerPhone}</p>`;
          }
          if (company) detHtml += `<p><b>Компания:</b> ${company}</p>`;
          detHtml += `<p><b>Тип заказа:</b> ${deliveryType}</p>`;
          if (deliveryDetails && deliveryDetails !== '-') {
            detHtml += `<p><b>Детали логистики:</b> ${deliveryDetails}</p>`;
          }
          detHtml += '<div style="margin-top:10px; max-height:240px; overflow-y:auto; border:1px solid var(--border); border-radius:8px; padding:6px;">';

          const curLang = lang;
          const unitMap = {
            'м': { ru: 'м', tj: 'м', uz: 'm', hy: 'մ', ky: 'м' },
            'м.п.': { ru: 'м.п.', tj: 'м.п.', uz: 'm.p.', hy: 'գծ․մ', ky: 'м.п.' },
            'шт': { ru: 'шт', tj: 'дона', uz: 'dona', hy: 'հատ', ky: 'даана' },
            'шт.': { ru: 'шт.', tj: 'дона', uz: 'dona', hy: 'հատ', ky: 'даана' },
            'усл.': { ru: 'усл.', tj: 'хизм.', uz: 'xizm.', hy: 'ծառ.', ky: 'кызм.' },
            'точка': { ru: 'точка', tj: 'нуқта', uz: 'nuqta', hy: 'կետ', ky: 'чекит' },
            'компл.': { ru: 'компл.', tj: 'маҷм.', uz: "to'plam", hy: 'հավաք.', ky: 'компл.' }
          };

          (resp.items || itemsToOrder).forEach((x, i) => {
            let rName = x.name;
            if (x.item_key && typeof ITEM_NAMES !== 'undefined' && ITEM_NAMES[x.item_key] && ITEM_NAMES[x.item_key][curLang]) {
              rName = ITEM_NAMES[x.item_key][curLang];
            }
            const rUnit = (unitMap[x.unit] && unitMap[x.unit][curLang]) ? unitMap[x.unit][curLang] : (x.unit || 'усл.');
            detHtml += `<div style="padding:4px 0; border-bottom:1px solid rgba(255,255,255,0.06); font-size:12px;">${i+1}. ${rName} — <b>${x.qty} ${rUnit}</b> (${(x.qty*x.price).toFixed(2)} ₽)</div>`;
          });
          detHtml += '</div>';
          document.getElementById('receipt-details').innerHTML = detHtml;

          try {
            localStorage.setItem('mishka_saved_contact', JSON.stringify({ name: name, company: company, phone: phone }));
          } catch (e) {}
          saveOrderToLocalHistory({
            order_id: resp.order_id,
            date: new Date().toLocaleDateString('ru-RU'),
            total: resp.total || finalTotalAmount,
            status: 'active',
            is_works: wantWorks && !wantGoods,
            has_goods: wantGoods && goodsOk,
            has_works: wantWorks && worksOk,
            is_combined: wantGoods && goodsOk && wantWorks && worksOk,
            end_client_name: customerName,
            customer_phone: customerPhone,
            delivery_type: deliveryType,
            delivery_info: deliveryDetails,
            items: resp.items || itemsToOrder
          });
        } else {
          alert('Ошибка оформления заказа: ' + (resp.error || 'попробуйте позже'));
        }
      } catch (err) {
        alert('Сбой при отправке: ' + err.message);
        console.error(err);
      } finally {
        if (btn) {
          btn.disabled = false;
          const lang = document.getElementById('langSelect').value || 'ru';
          btn.innerText = (DICT[lang] && DICT[lang].btnSubmit) ? DICT[lang].btnSubmit : "Отправить заказ на склад";
        }
      }
    }

    function saveOrderToLocalHistory(orderRecord) {
      try {
        let history = JSON.parse(localStorage.getItem('mishka_orders_history') || '[]');
        history.unshift(orderRecord);
        localStorage.setItem('mishka_orders_history', JSON.stringify(history.slice(0, 50)));
      } catch(e) {
        console.error('Ошибка сохранения истории:', e);
      }
    }

    async function openOrderHistory() {
      document.getElementById('receipt-modal').style.display = 'none';
      document.getElementById('containerMaterials').style.display = 'none';
      document.getElementById('containerWorks').style.display = 'none';
      document.getElementById('cardLogistics').style.display = 'none';
      document.querySelector('.highlight-card:not(#cardLogistics)').style.display = 'none';
      document.getElementById('btnSubmit').style.display = 'none';

      setSheetBackdrop(true);
      setFloatingDockVisible(false);
      const historyModal = document.getElementById('history-modal');
      historyModal.style.display = 'block';

      const listContainer = document.getElementById('history-list-box');
      listContainer.innerHTML = '<p style="text-align:center; color:#94a3b8; font-size:13px;">⏳ Загрузка ваших заказов...</p>';

      const curLang = document.getElementById('langSelect').value || 'ru';
      let orders = [];

      const tgApp = window.Telegram ? window.Telegram.WebApp : null;
      let uid = 0;
      if (tgApp && tgApp.initDataUnsafe && tgApp.initDataUnsafe.user) {
          uid = tgApp.initDataUnsafe.user.id || 0;
      }
      
      const phoneEl = document.getElementById('contactPhone');
      const phone = phoneEl ? phoneEl.value.trim() : '';
      try {
        const res = await fetch(`/api/user_orders?user_id=${uid}&phone=${encodeURIComponent(phone)}`);
        if (res.ok) {
          const srvData = await res.json();
          if (srvData.orders && srvData.orders.length > 0) {
            orders = srvData.orders;
          }
        }
      } catch(err) {
        console.log('Сервер заказов недоступен, читаем из памяти устройства...');
      }

      if (orders.length === 0) {
        try {
          orders = JSON.parse(localStorage.getItem('mishka_orders_history') || '[]');
        } catch(e) {
          orders = [];
        }
      }

      if (orders.length === 0) {
        listContainer.innerHTML = '<p style="text-align:center; color:#94a3b8; font-size:13px; padding:20px 0;">У вас пока нет оформленных заказов.<br>Соберите свою первую смету!</p>';
        return;
      }

      let html = '';
      orders.forEach((ord, idx) => {
        const isWorks = ord.is_works || (ord.mode === 'works');
        const typeLabel = isWorks ? '🔨 Монтажные работы' : '📦 Оборудование и материалы';
        const totalFormatted = (ord.total || 0).toLocaleString('ru-RU', {minimumFractionDigits: 2});

        let statusText = 'В сборке';
        let statusBg = '#2563eb'; 
        const st = (ord.status || 'active').toLowerCase();
        
        if (st === 'cancelled') {
          statusText = 'Отменен';
          statusBg = '#dc2626'; 
        } else if (st === 'paid') {
          statusText = 'Оплачен';
          statusBg = '#16a34a'; 
        } else if (st === 'completed') {
          statusText = isWorks ? 'Согласован' : 'Собран';
          statusBg = '#22c55e'; 
        } else {
          statusText = isWorks ? 'На согласовании' : 'В сборке';
          statusBg = isWorks ? '#d97706' : '#2563eb'; 
        }

        html += `
        <div style="background:#17212b; border:1px solid rgba(255,255,255,0.08); border-radius:10px; padding:12px; margin-bottom:8px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <span style="font-weight:700; color:#fff; font-size:14px;">Заказ #${ord.order_id}</span>
            <span style="background:${statusBg}; color:#fff; font-size:11px; font-weight:700; padding:3px 10px; border-radius:12px;">${statusText}</span>
          </div>
          <div style="font-size:12px; color:#cbd5e1; margin-bottom:4px;">
            <b>Тип:</b> ${typeLabel}
          </div>
          <div style="font-size:12px; color:#94a3b8; margin-bottom:6px;">
            <b>Адрес/Получение:</b> ${ord.delivery_type || ''} (${ord.delivery_info || '-'})
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; font-size:13px; font-weight:700;">
            <span style="color:#4ade80;">Сумма: ${totalFormatted} ₽</span>
          </div>
        </div>`;
      });

      listContainer.innerHTML = html;
    }

    function closeOrderHistory() {
      document.getElementById('history-modal').style.display = 'none';
      setSheetBackdrop(false);
      setFloatingDockVisible(true);
      document.getElementById('cardLogistics').style.display = 'block';
      document.querySelector('.highlight-card:not(#cardLogistics)').style.display = 'block';
      document.getElementById('btnSubmit').style.display = 'block';
      switchOrderMode(currentOrderMode);
    }

    function resetOrder() {
      for (const id of ['trench_distance','trench_distance_2']) document.getElementById(id).value = '';
      document.getElementById('receipt-modal').style.display = 'none';
      setSheetBackdrop(false);
      setFloatingDockVisible(true);
      document.getElementById('cardLogistics').style.display = 'block';
      document.querySelector('.highlight-card:not(#cardLogistics)').style.display = 'block';
      document.getElementById('btnSubmit').style.display = 'block';
      selectTab('well');
      switchOrderMode('materials');
    }

    function switchOrderMode(mode) {
      currentOrderMode = mode;
      includeGoods = mode !== 'works';
      includeWorks = mode !== 'materials';

      const btnMat = document.getElementById('btnModeMaterials');
      const btnWorks = document.getElementById('btnModeWorks');
      const btnCombined = document.getElementById('btnModeCombined');
      if (btnMat) btnMat.classList.toggle('active', mode === 'materials');
      if (btnWorks) btnWorks.classList.toggle('active', mode === 'works');
      if (btnCombined) btnCombined.classList.toggle('active', mode === 'combined');
      updateSegmentedThumb(mode);
      tgHapticSelection();

      const receiptModal = document.getElementById('receipt-modal');
      const historyModal = document.getElementById('history-modal');
      if (receiptModal) receiptModal.style.display = 'none';
      if (historyModal) historyModal.style.display = 'none';

      const contMat = document.getElementById('containerMaterials');
      const contWorks = document.getElementById('containerWorks');
      const matLogWrapper = document.getElementById('materialsLogisticsWrapper');
      const tLog = document.getElementById('tLogistics');
      const lDelv = document.getElementById('lblDeliveryAddress');
      const lTime = document.getElementById('lblDeliveryTime');
      const hint = document.getElementById('worksDistanceHint');
      const custPhoneBox = document.getElementById('customerPhoneBox');

      if (custPhoneBox) {
        custPhoneBox.style.display = (mode === 'works' || mode === 'combined') ? 'block' : 'none';
      }

      if (mode === 'materials') {
        if (contMat) contMat.style.display = 'block';
        if (contWorks) contWorks.style.display = 'none';
        if (matLogWrapper) matLogWrapper.style.display = 'block';
        if (tLog) tLog.innerText = '🚚 Получение заказа';
        if (lDelv) lDelv.innerText = 'Точный адрес доставки (или укажите точку на карте):';
        if (lTime) lTime.innerText = 'Желаемое время доставки:';
        if (hint) hint.style.display = 'none';
        toggleLogisticsFields();
        if (!isUserEdited) calcWell(true);
      } else if (mode === 'works') {
        if (contMat) contMat.style.display = 'none';
        if (contWorks) contWorks.style.display = 'block';
        if (matLogWrapper) matLogWrapper.style.display = 'none';
        if (tLog) tLog.innerText = '📍 Адрес объекта и выезд бригады';
        if (lDelv) lDelv.innerText = 'Точный адрес проведения работ (или поставьте точку на карте):';
        if (lTime) lTime.innerText = 'Желаемая дата и время выезда бригады:';
        if (hint) hint.style.display = 'block';
        const delBox = document.getElementById('deliveryBox');
        if (delBox) delBox.style.display = 'block';
        renderWorksList();
        toggleLogisticsFields();
      } else {
        if (contMat) contMat.style.display = 'block';
        if (contWorks) contWorks.style.display = 'block';
        if (matLogWrapper) matLogWrapper.style.display = 'block';
        if (tLog) tLog.innerText = '📦+🔨 Материалы и монтаж — адрес объекта / доставки';
        if (lDelv) lDelv.innerText = 'Адрес объекта (куда везти и где работы — поставьте точку на карте):';
        if (lTime) lTime.innerText = 'Дата и время выезда бригады / доставки:';
        if (hint) hint.style.display = 'block';
        toggleLogisticsFields();
        if (!isUserEdited) calcWell(true);
        renderWorksList();
        updateGrandTotal();
      }
    }

    function filterWorks(cat, btn) {
      currentWorkFilter = cat;
      btn.parentElement.querySelectorAll('button').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      renderWorksList();
    }

    function renderWorksList() {
      const curLang = document.getElementById('langSelect').value || 'ru';
      const container = document.getElementById('worksListContainer');
      let html = '<div style="display:flex; flex-direction:column; gap:4px;">';

      const filtered = ALL_WORKS.filter(w => currentWorkFilter === 'all' || w.cat === currentWorkFilter);

      filtered.forEach(w => {
        const qty = selectedWorks[w.code] || 0;
        let displayName = w.name;
        if (typeof ITEM_NAMES !== 'undefined' && ITEM_NAMES[w.code] && ITEM_NAMES[w.code][curLang]) {
          displayName = ITEM_NAMES[w.code][curLang];
        }

        const isChecked = (qty > 0) ? 'checked' : '';

        html += `
        <div class="spec-item" style="flex-direction:row; align-items:center; gap:10px;">
          <input type="checkbox" style="width:22px; height:22px; min-height:22px; margin:0; padding:0; accent-color:var(--accent); -webkit-appearance:auto; appearance:auto; flex-shrink:0;" ${isChecked} onchange="tgHapticSelection(); toggleWorkCheck('${w.code}', this.checked)">
          <div style="flex:1; min-width:0;">
            <div style="font-size:0.86rem; font-weight:500; color:var(--text); line-height:1.3; word-break:break-word;">${displayName}</div>
            <div class="work-price-line tabular" style="font-size:0.76rem; color:var(--text-secondary); margin-top:2px;">${w.price.toLocaleString('ru-RU')} ₽ / ${w.unit}</div>
          </div>
          <div class="qty-ctrl" style="flex-shrink:0;">
            <button class="qty-btn" type="button" onclick="tgHapticSelection(); modifyWorkQty('${w.code}', -1)">−</button>
            <input class="qty-input tabular" type="number" min="0" value="${qty}" oninput="setWorkQtyManual('${w.code}', this.value)">
            <button class="qty-btn" type="button" onclick="tgHapticSelection(); modifyWorkQty('${w.code}', 1)">+</button>
          </div>
        </div>`;
      });

      html += '</div>';
      if (container) container.innerHTML = html;
      recalcWorksTotal();
    }

    function toggleWorkCheck(code, checked) {
      if (checked) {
        if (!selectedWorks[code] || selectedWorks[code] <= 0) {
          selectedWorks[code] = 1;
        }
      } else {
        selectedWorks[code] = 0;
      }
      renderWorksList();
    }

    function modifyWorkQty(code, delta) {
      const cur = selectedWorks[code] || 0;
      selectedWorks[code] = Math.max(0, cur + delta);
      renderWorksList();
    }

    function setWorkQtyManual(code, val) {
      const parsed = parseFloat(val);
      selectedWorks[code] = (!isNaN(parsed) && parsed >= 0) ? parsed : 0;
      recalcWorksTotal();
    }

    function recalcWorksTotal() {
      const modPct = parseFloat(window.USER_PERSONAL_MODIFIER || 0);
      const factor = Math.max(0, 1.0 + (modPct / 100.0));
      let sum = 0;
      ALL_WORKS.forEach(w => {
        const q = selectedWorks[w.code] || 0;
        const adjPrice = Math.round(w.price * factor * 100) / 100;
        sum += q * adjPrice;
      });
      const el = document.getElementById('worksTotalSum');
      if (el) el.innerText = sum.toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';
      if (typeof refreshAllTotalsWithDelivery === 'function') {
        refreshAllTotalsWithDelivery();
      }
    }

    const DICT = window.DICT || {
      ru: {
        title: "📦 Склад и Монтаж «МИШКА»",
        tabWell: "💧 Скважина / Кессон",
        lblLang: "🌐 Язык интерфейса",
        tEquip: "1. Вариант обустройства скважины",
        lblEquipType: "Тип системы:",
        optVfd: "Кессон с Частотным Преобразователем (ЧП)",
        optGa: "Кессон с гидробаком",
        lblKessonModel: "Модель кессона «МИШКА»:",
        tSpec: "2. Спецификация оборудования (можно изменить любое кол-во)",
        lblAddExtra: "➕ Добавить дополнительную позицию со склада:",
        lblTotalText: "ИТОГО К ОПЛАТЕ:",
        tLogistics: "🚚 Получение заказа",
        lblLogType: "Способ получения:",
        optPickup: "📦 Самовывоз со склада (п. Некрасовский)",
        optDelivery: "🚛 Доставка на объект заказчика",
        lblPickupTime: "Дата и время приезда на склад:",
        btnNavMaps: "📍 Открыть склад в Яндекс Навигаторе",
        lblDeliveryAddress: "Точный адрес проведения работ / доставки:",
        lblDeliveryTime: "Желаемая дата и время:",
        tContact: "📞 Контактные данные",
        lblContactName: "Имя клиента / монтажника:",
        lblCompany: "Компания / Организация:",
        phCompany: "Например: ООО АкваСтрой / Частный монтаж",
        lblContactPhone: "Телефон для связи:",
        btnSubmit: "Отправить заказ на склад",
        badgeSuccess: "🎉 Наряд-заказ успешно зарегистрирован!",
        receiptSub: "Команда «МИШКА» уже получила наряд в работу.",
        lblReceiptTotal: "Сумма к оплате:",
        btnNewCalc: "➕ Собрать ещё",
        errPhone: "Пожалуйста, укажите корректный номер телефона!",
        errDelivery: "Пожалуйста, укажите адрес доставки!",
        sending: "Отправка..."
      }
    };

    const OWNER_ADMIN_ID = 551209811;
    window.SERVER_CONFIG = null;
    let secretTapCounter = 0;
    let secretTapTimer = null;

    const COMPONENT_LABELS = {
      "adapter_tim_1": 'Адаптер скважинный со сливным клапаном 1" TIM',
      "cover_adapter": "Крышка скважины Джилекс КС 110-133",
      "well_head_osp": "Оголовок для скважины Джилекс ОСП 110-133/32",
      "vfd_fil10": "Частотный преобразователь FIL-10 2.2KW 220V",
      "pressure_switch": "Реле давления AQUARIO PS-5-2",
      "manometer": "Манометр радиальный 0-10 бар D53мм 1/4",
      "pipe_ppr_32": "Труба полипропиленовая 32х5,4мм PN20 (1 м)",
      "pipe_pnd_32": "Труба ПНД 32х3,0 SDR 11 синяя (1 м)",
      "pipe_pnd_20": "Труба ПНД 20x2,0 SDR 11 под кабель (1 м)",
      "cable_pvs_3x2_5": "Кабель ПВС 3х2,5 белый гибкий (1 м)",
      "rope_3mm_304": "Трос нержавеющая сталь 3мм AISI 304 (1 м)",
      "heat_cable": "Кабель греющий саморегулирующийся (1 м)",
      "heat_cable_kit": "Монтажный набор для греющего кабеля (обязательный)",
      "hydrant_gdr_1900": 'Гидрант незамерзающий GDR " 1900 мм Беламос',
      "tap_non_freezing_tim": "Кран незамерзающий, 2.2м Гидрант W-HF0122 TIM",
      "sgon_32_extruder": "Сгон 32 мм (экструдерная пайка)",
      "pnd_tee_32": "Тройник компрессионный ПНД 32х32х32 Unidelta",
      "pnd_reduct_32_20": "Муфта ПНД редукц. 32х20 Unidelta",
      "pnd_coupling_32_32": "Муфта ПНД 32x32 Unidelta",
      "pnd_coupling_32_1_hp": 'Муфта ПНД 32x1" HP Unidelta',
      "pnd_coupling_32_1_nr": 'Муфта ПНД 32x1" НР Unidelta',
      "pnd_elbow_32_1_hp": 'Угол ПНД 32x1" HP Unidelta',
      "pnd_elbow_32_32": "Угол ПНД 32x32 Unidelta",
      "check_valve_1": 'Обратный клапан 1" с металл. седлом Millennium',
      "valve_brass_1": 'Кран шаровой Вн/Нр (бабочка) 1" латунь',
      "valve_ppr_32": "Кран шаровой PP-R VALFEX OPTIMA 32мм",
      "valve_watering_1_2": 'Кран шаровый VALFEX 1/2" с носиком под шланг',
      "ppr_union_32_1": 'Муфта разъемная PP-R 32-1" (американка)',
      "ppr_comb_coupling_32_1_hp": 'Муфта комб. PP-R 32-1" HP неразъемная',
      "ppr_elbow_90_32": "Отвод 90* PP-R Millennium 32мм",
      "ppr_elbow_45_32": "Отвод 45* PP-R Millennium 32мм",
      "ppr_tee_32": "Тройник PP-R Millennium 32мм",
      "ppr_plug_32": "Заглушка PP-R Millennium 32мм",
      "ppr_coupling_32": "Муфта PP-R Millennium 32мм",
      "ppr_comb_elbow_32_1_2_bp": 'Отвод комб. ВР 90* PP-R 32-1/2"',
      "ppr_comb_elbow_32_1_2_hp": 'Отвод комб. НР 90* PP-R 32-1/2"',
      "ppr_trans_tee_32_1_2_bp": 'Тройник переходной ВР PP-R 32x1/2"x32',
      "ppr_trans_tee_32_1_bp": 'Тройник переходной ВР PP-R 32x1"x32',
      "ppr_trans_tee_32_1_hp": 'Тройник переходной НР PP-R 32x1"x32',
      "hose_giant_1_80cm": 'Подводка угловая 1" 80см ГИГАНТ',
      "hose_straight_1_2_60cm": 'Подводка прямая 1/2" 60см',
      "brass_tee_1_bbb": 'Тройник ВВВ 1" латунь',
      "brass_tee_1_2_bbb": 'Тройник ВВВ 1/2" латунь',
      "brass_nipple_1": 'Ниппель НН 1" латунь',
      "brass_nipple_1_2": 'Ниппель НН 1/2" латунь',
      "brass_nipple_1_2_1_4": 'Ниппель перех. НН 1/2"x1/4"',
      "brass_nipple_1_2_3_8": 'Ниппель перех. НН 1/2"x3/8"',
      "brass_bushing_1_2_1_4": 'Футорка НВ 1/2"x1/4"',
      "cable_clamp_4mm": "Зажим для троса AISI 316 4мм",
      "plug_16a": "Вилка электрическая 16A 250B"
    };

    function buildDefaultConfigFromDOM() {
      const cfg = {
        prices: {
          adapter_tim_1: 3627.31, cover_adapter: 3351.60, well_head_osp: 1840,
          vfd_fil10: 8513, pressure_switch: 913, manometer: 202,
          pipe_ppr_32: 162, pipe_pnd_32: 83, pipe_pnd_20: 36,
          cable_pvs_3x2_5: 84.89, rope_3mm_304: 22, heat_cable: 350.00,
          heat_cable_kit: 1400.00, hydrant_gdr_1900: 5902.80, tap_non_freezing_tim: 7381.20,
          sgon_32_extruder: 380.00, pnd_tee_32: 645.00, pnd_reduct_32_20: 384,
          pnd_coupling_32_32: 417, pnd_coupling_32_1_hp: 263.84, pnd_coupling_32_1_nr: 231,
          pnd_elbow_32_1_hp: 319.60, pnd_elbow_32_32: 413,
          check_valve_1: 1082, valve_brass_1: 850, valve_ppr_32: 160,
          valve_watering_1_2: 466, ppr_union_32_1: 648.03, ppr_comb_coupling_32_1_hp: 99.88,
          ppr_elbow_90_32: 76, ppr_elbow_45_32: 71, ppr_tee_32: 82,
          ppr_plug_32: 65, ppr_coupling_32: 67, ppr_comb_elbow_32_1_2_bp: 170,
          ppr_comb_elbow_32_1_2_hp: 152, ppr_trans_tee_32_1_2_bp: 146,
          ppr_trans_tee_32_1_bp: 289, ppr_trans_tee_32_1_hp: 220,
          hose_giant_1_80cm: 864, hose_straight_1_2_60cm: 83,
          brass_tee_1_bbb: 640.17, brass_tee_1_2_bbb: 269, brass_nipple_1: 196.76,
          brass_nipple_1_2: 131, brass_nipple_1_2_1_4: 131, brass_nipple_1_2_3_8: 127,
          brass_bushing_1_2_1_4: 137, cable_clamp_4mm: 50, plug_16a: 124,
          tank_8bw: 1233, tank_24: 1908, tank_100vt: 8412
        },
        kesson_models: {},
        pump_catalog: {},
        tank_catalog: {},
        extra_catalog: [],
        services_catalog: JSON.parse(JSON.stringify(ALL_WORKS)),
        custom_bundle_items: [],
        users_discounts: {},
        schemes: {
          kesson_ga: { badge: SCHEME_DATA.kesson_ga.badge, title: SCHEME_DATA.kesson_ga.title, essence: SCHEME_DATA.kesson_ga.essence, visual: SCHEME_DATA.kesson_ga.visual, animText: SCHEME_DATA.kesson_ga.animText },
          kesson_vfd: { badge: SCHEME_DATA.kesson_vfd.badge, title: SCHEME_DATA.kesson_vfd.title, essence: SCHEME_DATA.kesson_vfd.essence, visual: SCHEME_DATA.kesson_vfd.visual, animText: SCHEME_DATA.kesson_vfd.animText },
          adapter: { badge: SCHEME_DATA.adapter.badge, title: SCHEME_DATA.adapter.title, essence: SCHEME_DATA.adapter.essence, visual: SCHEME_DATA.adapter.visual, animText: SCHEME_DATA.adapter.animText }
        }
      };

      const kSel = document.getElementById('chosen_kesson');
      if (kSel) {
        Array.from(kSel.options).forEach(opt => {
          const dp = parseFloat(opt.getAttribute('data-dealer') || 0);
          const rp = parseFloat(opt.getAttribute('data-retail') || 0);
          const nm = opt.getAttribute('data-name') || opt.text.split(' — ')[0];
          cfg.kesson_models[opt.value] = { name: nm, price: dp, dealer_price: dp, retail_price: rp };
          cfg.prices[opt.value] = dp;
        });
      }

      const pSel = document.getElementById('chosen_pump');
      if (pSel) {
        Array.from(pSel.options).forEach(opt => {
          const pr = parseFloat(opt.getAttribute('data-price') || 0);
          const nm = opt.getAttribute('data-name') || opt.text.split(' — ')[0];
          cfg.pump_catalog[opt.value] = { name: nm, price: pr };
          if (pr > 0) cfg.prices[opt.value] = pr;
        });
      }

      Object.keys(DEFAULT_TANK_CATALOG).forEach(code => {
        cfg.tank_catalog[code] = { ...DEFAULT_TANK_CATALOG[code] };
        cfg.prices[code] = DEFAULT_TANK_CATALOG[code].price;
      });
      const tSel = document.getElementById('chosen_tank');
      if (tSel) {
        Array.from(tSel.options).forEach(opt => {
          if (!opt.value) return;
          const attrPr = parseFloat(opt.getAttribute('data-price') || '');
          const parts = opt.text.split(' — ');
          const nm = opt.getAttribute('data-name') || parts[0] || opt.text;
          const pr = Number.isFinite(attrPr) && attrPr > 0
            ? attrPr
            : (parts[1] ? parseFloat(parts[1].replace(/,/g, '.').replace(/[^0-9.]/g, '')) : (DEFAULT_TANK_CATALOG[opt.value]?.price || 0));
          cfg.tank_catalog[opt.value] = { name: nm, price: pr };
          cfg.prices[opt.value] = pr;
        });
      }

      const exSel = document.getElementById('extraCatalogSelect');
      if (exSel) {
        if (!extraCatalogMasterOptions.length) syncExtraCatalogMasterFromSelect();
        const srcOpts = extraCatalogMasterOptions.length
          ? extraCatalogMasterOptions
          : Array.from(exSel.options).filter(o => o.value && !o.disabled).map(o => ({ value: o.value, text: o.text }));
        srcOpts.forEach(opt => {
          const code = opt.value;
          const pr = cfg.prices[code] || 500;
          cfg.extra_catalog.push({ code: code, name: opt.text.split(' (')[0], price: pr, unit: 'шт' });
        });
      }

      return cfg;
    }

    function getCurrentTelegramUserId() {
      try {
        const tgApp = window.Telegram ? window.Telegram.WebApp : null;
        if (tgApp && tgApp.initDataUnsafe && tgApp.initDataUnsafe.user && tgApp.initDataUnsafe.user.id) {
          return parseInt(tgApp.initDataUnsafe.user.id, 10);
        }
      } catch (e) {}
      const urlParams = new URLSearchParams(window.location.search);
      if (urlParams.get('uid')) return parseInt(urlParams.get('uid'), 10);
      const savedDebugId = sessionStorage.getItem('mishka_owner_id');
      if (savedDebugId) return parseInt(savedDebugId, 10);
      return 0;
    }

    function onTitleSecretTap() {
      // 5 быстрых нажатий на заголовок открывают панель ввода ID для отладки с ПК
      secretTapCounter += 1;
      if (secretTapTimer) clearTimeout(secretTapTimer);
      secretTapTimer = setTimeout(() => { secretTapCounter = 0; }, 2500);

      if (secretTapCounter >= 5) {
        secretTapCounter = 0;
        const dbgBox = document.getElementById('secretDebugAuthBox');
        if (dbgBox) {
          dbgBox.style.display = 'block';
          const inp = document.getElementById('secretDebugAdminIdInput');
          if (inp) inp.focus();
        }
      }
    }

    async function confirmSecretDebugAuth() {
      const emailInp = document.getElementById('secretAdminEmailInput');
      const passInp = document.getElementById('secretAdminPassInput');
      const email = emailInp ? emailInp.value.trim() : '';
      const pass = passInp ? passInp.value.trim() : '';
      if (email && pass) {
        try {
          const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password: pass })
          });
          const resp = await res.json();
          if (res.ok && resp.status === 'ok' && resp.data && resp.data.token) {
            try { localStorage.setItem('mishka_auth_token', resp.data.token); } catch (e) {}
            window.FORCED_OWNER_ID = OWNER_ADMIN_ID;
            sessionStorage.setItem('mishka_owner_id', String(OWNER_ADMIN_ID));
            document.getElementById('secretDebugAuthBox').style.display = 'none';
            document.getElementById('ownerAdminTopBar').style.display = 'block';
            openOwnerAdminPanel();
            return;
          } else {
            alert(resp.message || 'Неверный email или пароль');
            return;
          }
        } catch (e) {
          alert('Ошибка входа: ' + e.message);
          return;
        }
      }
      const inp = document.getElementById('secretDebugAdminIdInput');
      const enteredId = inp ? parseInt(inp.value.trim(), 10) : 0;
      if (enteredId === OWNER_ADMIN_ID) {
        window.FORCED_OWNER_ID = OWNER_ADMIN_ID;
        sessionStorage.setItem('mishka_owner_id', String(OWNER_ADMIN_ID));
        document.getElementById('secretDebugAuthBox').style.display = 'none';
        document.getElementById('ownerAdminTopBar').style.display = 'block';
        openOwnerAdminPanel();
      } else {
        alert('Введите пароль администратора или корректный ID 551209811.');
      }
    }

    function getEffectiveAdminId() {
      return window.FORCED_OWNER_ID || getCurrentTelegramUserId();
    }


    async function openDesktopInBrowser(ev) {
      if (ev && ev.preventDefault) ev.preventDefault();
      const tg = (window.Telegram && window.Telegram.WebApp) ? window.Telegram.WebApp : null;
      let targetUrl = window.location.origin + '/desk';
      try {
        const res = await fetch('/api/desk/browser_handoff', {
          method: 'POST',
          headers: _getAdminAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify({})
        });
        if (res.ok) {
          const data = await res.json();
          if (data && data.url) targetUrl = data.url;
        }
      } catch (e) {}
      if (tg && typeof tg.openLink === 'function') {
        try {
          tg.openLink(targetUrl, { try_instant_view: false });
          return false;
        } catch (e) {}
      }
      const w = window.open(targetUrl, '_blank', 'noopener');
      if (!w) window.location.href = targetUrl;
      return false;
    }

    function toggleOwnerAdminPanel(evt) {
      if (evt) {
        evt.preventDefault();
        evt.stopPropagation();
      }
      const modal = document.getElementById('ownerAdminModal');
      if (modal && modal.style.display === 'block') {
        closeOwnerAdminPanel();
      } else {
        openOwnerAdminPanel();
      }
    }

    function openOwnerAdminPanel() {
      const uid = getEffectiveAdminId();
      if (uid !== OWNER_ADMIN_ID) {
        alert('Доступ запрещён! Только для владельца (ID 551209811).');
        return;
      }
      if (!window.SERVER_CONFIG) {
        window.SERVER_CONFIG = buildDefaultConfigFromDOM();
      }
      // Переключаем экран внутри Mini App на админ-панель без закрытия WebApp!
      setFloatingDockVisible(false);
      document.getElementById('ownerAdminModal').style.display = 'block';
      document.getElementById('containerMaterials').style.display = 'none';
      document.getElementById('containerWorks').style.display = 'none';
      document.getElementById('cardLogistics').style.display = 'none';
      const contactCard = document.querySelector('.highlight-card:not(#cardLogistics)');
      if (contactCard) contactCard.style.display = 'none';
      document.getElementById('btnSubmit').style.display = 'none';
      const histBtn = document.getElementById('btnOpenHistoryMain');
      if (histBtn) histBtn.style.display = 'none';

      const topBtn = document.getElementById('btnToggleOwnerAdmin');
      if (topBtn) topBtn.innerHTML = '<span>🔙 Вернуться к калькулятору заказа</span>';

      switchAdminSubTab('cards');
      onAdmNewTargetChange();
      renderAdminSchemeEditor();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    function closeOwnerAdminPanel() {
      document.getElementById('ownerAdminModal').style.display = 'none';
      setFloatingDockVisible(true);
      document.getElementById('cardLogistics').style.display = 'block';
      const contactCard = document.querySelector('.highlight-card:not(#cardLogistics)');
      if (contactCard) contactCard.style.display = 'block';
      document.getElementById('btnSubmit').style.display = 'block';
      const histBtn = document.getElementById('btnOpenHistoryMain');
      if (histBtn) histBtn.style.display = 'block';

      const topBtn = document.getElementById('btnToggleOwnerAdmin');
      if (topBtn) topBtn.innerHTML = '<span>👑 Управление ботом</span>';

      switchOrderMode(currentOrderMode);
      syncDOMFromServerConfig(window.SERVER_CONFIG);
    }

    let _adminOrdersCache = [];
    let _activeMountingCardId = '';

    function _getAdminAuthHeaders(extra = {}) {
      const h = { ...extra };
      const tgInitData = (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.initData) ? window.Telegram.WebApp.initData : '';
      if (tgInitData) h['X-Telegram-Init-Data'] = tgInitData;
      try {
        const tok = localStorage.getItem('mishka_auth_token') || '';
        if (tok) h['Authorization'] = 'Bearer ' + tok;
      } catch (e) {}
      return h;
    }

    async function loadAdminMountingCards() {
      const listBox = document.getElementById('admMountingCardsList');
      if (!listBox) return;
      listBox.innerHTML = '<div style="color:var(--text-secondary); font-size:0.8rem; padding:8px;">Загрузка заказов…</div>';
      try {
        const res = await fetch('/api/ios/orders', { headers: _getAdminAuthHeaders() });
        const data = await res.json();
        if (!res.ok || data.status !== 'ok') {
          listBox.innerHTML = `<div style="color:var(--danger); font-size:0.8rem; padding:8px;">${data.message || 'Нет доступа (откройте Mini App из Telegram владельца)'}</div>`;
          return;
        }
        _adminOrdersCache = Array.isArray(data.data) ? data.data : [];
        renderAdminMountingCardsList();
      } catch (e) {
        listBox.innerHTML = `<div style="color:var(--danger); font-size:0.8rem; padding:8px;">Ошибка сети: ${e.message}</div>`;
      }
    }

    function renderAdminMountingCardsList() {
      const listBox = document.getElementById('admMountingCardsList');
      if (!listBox) return;
      const q = (document.getElementById('admCardsSearch')?.value || '').trim().toLowerCase();
      const rows = _adminOrdersCache.filter(o => {
        if (!q) return true;
        const hay = `${o.id} ${o.clientName || ''} ${o.phone || ''} ${o.customerPhone || ''} ${o.deliveryAddress || ''} ${o.deliveryInfo || ''}`.toLowerCase();
        return hay.includes(q);
      });
      if (!rows.length) {
        listBox.innerHTML = '<div style="color:var(--text-secondary); font-size:0.8rem; padding:10px; text-align:center;">Заказы не найдены</div>';
        return;
      }
      listBox.innerHTML = rows.slice(0, 40).map(o => {
        const stBadge = o.internalStatus === 'paid' ? 'Оплачен' : (o.internalStatus === 'completed' ? 'Собран' : (o.internalStatus === 'cancelled' ? 'Отменён' : 'В работе'));
        const tot = Number(o.totalSum || 0).toLocaleString('ru-RU');
        const activeStyle = (String(o.id) === String(_activeMountingCardId))
          ? 'border-color:var(--accent); background:rgba(10,132,255,0.12);'
          : 'border-color:var(--border); background:var(--surface);';
        return `<div onclick="openAdminMountingCard('${String(o.id).replace(/'/g, '')}')" style="cursor:pointer; padding:10px 12px; border-radius:12px; border:1px solid; ${activeStyle} margin-bottom:6px; transition:all 0.2s;">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
            <b style="color:var(--text); font-size:0.84rem;">#${o.id} · ${o.clientName || 'Заказчик'}</b>
            <span class="tabular" style="font-size:0.8rem; color:var(--success); font-weight:700;">${tot} ₽</span>
          </div>
          <div style="font-size:0.74rem; color:var(--text-secondary); margin-top:3px;">${stBadge} · ${o.deliveryAddress || o.deliveryInfo || 'Самовывоз'}</div>
        </div>`;
      }).join('');
    }

    async function openAdminMountingCard(orderId) {
      _activeMountingCardId = orderId;
      renderAdminMountingCardsList();
      const box = document.getElementById('admMountingCardDetail');
      if (!box) return;
      box.style.display = 'block';
      box.innerHTML = '<div style="color:var(--text-secondary); font-size:0.82rem;">Загрузка карточки…</div>';
      try {
        const res = await fetch(`/api/v2/orders/${encodeURIComponent(orderId)}/mounting_card`, { headers: _getAdminAuthHeaders() });
        const resp = await res.json();
        if (!res.ok || resp.status !== 'ok') {
          box.innerHTML = `<div style="color:var(--danger);">${resp.message || 'Ошибка загрузки карточки'}</div>`;
          return;
        }
        renderAdminMountingCardDetail(resp.data);
        orderLines(document.getElementById('admMountingCardDetail'), orderId, _getAdminAuthHeaders, () => openAdminMountingCard(orderId));
      } catch (e) {
        box.innerHTML = `<div style="color:var(--danger);">${e.message}</div>`;
      }
    }

    function renderAdminMountingCardDetail(c) {
      const box = document.getElementById('admMountingCardDetail');
      if (!box || !c) return;
      const mats = c.materials || [];
      const wrks = c.works || [];
      const asmItems = c.assembly_items || [];
      const pmVal = c.payment_method || 'Наличные';
      const collectTxt = c.is_cashless ? 'Оплата без нал' : (c.to_collect_text || '0 ₽');
      const officeTxt = c.is_cashless ? 'Оплата без нал' : (c.to_office_text || '0 ₽');
      const collectedCnt = asmItems.filter(x => x.is_collected).length;

      const asmHtml = asmItems.length ? `
        <div style="background:var(--surface); padding:10px 12px; border-radius:12px; margin-bottom:10px; border:1px solid rgba(10,132,255,0.28);">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
            <span class="tabular" style="font-size:0.78rem; font-weight:700; color:#60A5FA;">СБОРКА НА СКЛАДЕ (${collectedCnt} / ${asmItems.length})</span>
            ${!c.warehouse_confirmed
              ? `<button type="button" class="btn-add-pill" style="min-height:32px; padding:0 10px; font-size:0.74rem;" onclick="confirmAdminOrderWarehouse('${c.order_number}')">Подтвердить на складе</button>`
              : `<button type="button" class="btn-secondary" style="min-height:32px; padding:4px 10px; font-size:0.74rem;" onclick="collectAllAdminOrderItems('${c.order_number}')">Отметить всё</button>`}
          </div>
          <div style="max-height:220px; overflow-y:auto;">
            ${asmItems.map(it => `
              <label style="display:flex; align-items:center; gap:8px; padding:6px 0; border-bottom:1px solid var(--border); margin-bottom:0; cursor:pointer; color:var(--text); font-size:0.78rem;">
                <input type="checkbox" ${it.is_collected ? 'checked' : ''} style="width:20px; height:20px; min-height:20px; margin:0; padding:0; accent-color:var(--success); -webkit-appearance:auto; appearance:auto; flex-shrink:0;" onchange="toggleAdminOrderItem('${c.order_number}', ${it.index}, this.checked)">
                <span style="flex:1; min-width:0; ${it.is_collected ? 'text-decoration:line-through; color:var(--text-secondary);' : ''}">${it.name} <b class="tabular">(${it.qty} ${it.unit})</b></span>
              </label>
            `).join('')}
          </div>
        </div>` : '';

      const matRowsHtml = mats.length ? mats.map((m, i) => `
        <div style="display:flex; justify-content:space-between; gap:8px; padding:5px 0; border-bottom:1px solid var(--border); font-size:0.78rem;">
          <span style="color:var(--text); min-width:0;">${i+1}. ${m.name} <b class="tabular">(${m.qty} ${m.unit})</b></span>
          <span class="tabular" style="color:var(--text-secondary); white-space:nowrap;">${(m.qty * m.price).toLocaleString('ru-RU')} ₽</span>
        </div>`).join('') : '<div style="font-size:0.76rem; color:var(--text-secondary);">— нет материалов —</div>';

      const wrkRowsHtml = wrks.length ? wrks.map((w, i) => `
        <div style="display:flex; justify-content:space-between; gap:8px; padding:5px 0; border-bottom:1px solid var(--border); font-size:0.78rem;">
          <span style="color:var(--text); min-width:0;">${i+1}. ${w.name} <b class="tabular">(${w.qty} ${w.unit})</b></span>
          <span class="tabular" style="color:var(--warning); white-space:nowrap;">${(w.qty * w.price).toLocaleString('ru-RU')} ₽</span>
        </div>`).join('') : '<div style="font-size:0.76rem; color:var(--text-secondary);">— нет работ —</div>';

      box.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <div style="font-size:0.94rem; font-weight:700; color:var(--text);">Монтажная карточка #${c.order_number}</div>
          <button type="button" class="sheet-close-btn" onclick="document.getElementById('admMountingCardDetail').style.display='none'">✕</button>
        </div>
        <div style="background:var(--surface); padding:10px 12px; border-radius:12px; margin-bottom:10px; font-size:0.8rem; line-height:1.5; border:1px solid var(--border);">
          <div><b>Адрес:</b> ${c.address || '—'}</div>
          ${c.geopoint ? `<div><b>Геоточка:</b> <code class="tabular">${c.geopoint}</code>${c.delivery_distance_km ? ` (${Math.round(Number(c.delivery_distance_km))} км)` : ''}${c.yandex_navi_url ? ` · <a href="${c.yandex_navi_url}" target="_blank" style="color:var(--accent);">Навигатор ↗</a>` : ''}${c.yandex_maps_url ? ` · <a href="${c.yandex_maps_url}" target="_blank" style="color:var(--accent);">Карта ↗</a>` : ''}</div>` : ''}
          <div><b>Клиент:</b> ${c.client_name || '—'} · <b>Тел.:</b> ${c.client_phone || '—'}</div>
          <div><b>B2B-партнёр:</b> ${c.partner_name || '—'} · <b>Тел.:</b> ${c.partner_phone || '—'}</div>
          <div><b>Дата монтажа:</b> ${c.mounting_date || '—'}</div>
        </div>
        ${asmHtml}
        <div style="background:var(--surface); padding:10px 12px; border-radius:12px; margin-bottom:10px; border:1px solid var(--border);">
          <div class="tabular" style="font-size:0.78rem; font-weight:700; color:#60A5FA; margin-bottom:6px;">1. МАТЕРИАЛЫ — ${Number(c.materials_sum || 0).toLocaleString('ru-RU')} ₽</div>
          ${matRowsHtml}
        </div>
        <div style="background:var(--surface); padding:10px 12px; border-radius:12px; margin-bottom:10px; border:1px solid var(--border);">
          <div class="tabular" style="font-size:0.78rem; font-weight:700; color:var(--warning); margin-bottom:6px;">2. РАБОТЫ — ${Number(c.works_sum || 0).toLocaleString('ru-RU')} ₽</div>
          ${wrkRowsHtml}
        </div>
        <div style="background:var(--surface); padding:12px; border-radius:12px; border:1px solid rgba(48,209,88,0.28); margin-bottom:10px;">
          <div class="tabular" style="font-size:0.88rem; font-weight:700; color:var(--success); margin-bottom:8px;">Итого по заказу: ${Number(c.total_sum || 0).toLocaleString('ru-RU')} ₽</div>
          <div class="grid-2" style="margin-bottom:8px;">
            <div>
              <label>Способ оплаты</label>
              <select id="mcPayMethod" style="margin-bottom:0;">
                <option value="Наличные"${pmVal === 'Наличные' ? ' selected' : ''}>Наличные</option>
                <option value="Безнал"${pmVal === 'Безнал' ? ' selected' : ''}>Безнал (Оплата без нал)</option>
                <option value="Перевод"${pmVal === 'Перевод' ? ' selected' : ''}>Перевод</option>
              </select>
            </div>
            <div>
              <label>Предоплата (₽)</label>
              <input type="number" id="mcPrepayment" value="${c.prepayment || 0}" step="any" style="margin-bottom:0;">
            </div>
            <div>
              <label>ЗП Бригадира (вручную)</label>
              <input type="number" id="mcForemanSalary" value="${c.foreman_salary != null ? c.foreman_salary : ''}" placeholder="Вручную" step="any" style="margin-bottom:0;">
            </div>
            <div>
              <label>Отдать в офис (вручную)</label>
              <input type="number" id="mcToOfficeManual" value="${c.to_office_manual != null ? c.to_office_manual : ''}" placeholder="Авто / вручную" step="any" style="margin-bottom:0;">
            </div>
          </div>
          <div class="tabular" style="background:rgba(255,159,10,0.1); border:1px solid rgba(255,159,10,0.3); border-radius:10px; padding:9px 10px; font-size:0.82rem; color:var(--warning); font-weight:600;">
            Забрать бригадиру: ${collectTxt} · Отдать в офис: ${officeTxt}
          </div>
        </div>
        <div style="display:flex; flex-direction:column; gap:8px;">
          <button type="button" class="btn-submit" style="width:100%; background:var(--success); color:#090A0D;" onclick="saveAdminMountingCard('${c.order_number}')">Сохранить карточку</button>
          <div style="font-size:0.74rem; color:var(--text-secondary); margin-top:4px;">Сохранить карточку на компьютер (Администратор):</div>
          <div class="grid-2">
            <button type="button" class="btn-secondary" onclick="downloadMountingCardFile('${c.order_number}', 'xlsx', 'admin')">📊 Скачать Excel</button>
            <button type="button" class="btn-secondary" onclick="downloadMountingCardFile('${c.order_number}', 'pdf', 'admin')">📄 Скачать PDF</button>
          </div>
          <div style="font-size:0.74rem; color:var(--text-secondary); margin-top:2px;">Сохранить карточку для бригадира:</div>
          <div class="grid-2">
            <button type="button" class="btn-secondary" style="color:var(--warning);" onclick="downloadMountingCardFile('${c.order_number}', 'xlsx', 'foreman')">👷 Excel (Бригадир)</button>
            <button type="button" class="btn-secondary" style="color:var(--warning);" onclick="downloadMountingCardFile('${c.order_number}', 'pdf', 'foreman')">👷 PDF (Бригадир)</button>
          </div>
        </div>
      `;
    }

    async function confirmAdminOrderWarehouse(orderId) {
      try {
        const res = await fetch('/api/admin/confirm_warehouse', {
          method: 'POST',
          headers: _getAdminAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify({ order_id: orderId })
        });
        const resp = await res.json();
        if (res.ok && resp.status === 'ok') {
          tgHapticImpact('light');
          openAdminMountingCard(orderId);
        } else {
          alert(resp.message || 'Не удалось подтвердить заказ');
        }
      } catch (e) {
        alert('Ошибка сети: ' + e.message);
      }
    }

    async function toggleAdminOrderItem(orderId, itemIndex, checked) {
      try {
        const res = await fetch('/api/admin/toggle_item', {
          method: 'POST',
          headers: _getAdminAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify({ order_id: orderId, item_index: itemIndex, is_collected: Boolean(checked) })
        });
        const resp = await res.json();
        if (res.ok && resp.status === 'ok') {
          tgHapticSelection();
          openAdminMountingCard(orderId);
        } else {
          alert(resp.message || 'Не удалось обновить позицию');
          openAdminMountingCard(orderId);
        }
      } catch (e) {
        alert('Ошибка сети: ' + e.message);
      }
    }

    async function collectAllAdminOrderItems(orderId) {
      try {
        const res = await fetch(`/api/orders/${encodeURIComponent(orderId)}/pickup_collect_all`, {
          method: 'POST',
          headers: _getAdminAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify({})
        });
        const resp = await res.json();
        if (res.ok && resp.status === 'ok') {
          tgHapticImpact('light');
          openAdminMountingCard(orderId);
        } else {
          alert(resp.message || 'Не удалось отметить позиции');
        }
      } catch (e) {
        alert('Ошибка сети: ' + e.message);
      }
    }

    async function saveAdminMountingCard(orderId) {
      const payload = {
        payment_method: document.getElementById('mcPayMethod')?.value || 'Наличные',
        prepayment: parseFloat(document.getElementById('mcPrepayment')?.value || '0') || 0,
        foreman_salary: document.getElementById('mcForemanSalary')?.value,
        to_office_manual: document.getElementById('mcToOfficeManual')?.value,
        init_data: (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.initData) ? window.Telegram.WebApp.initData : ''
      };
      try {
        const res = await fetch(`/api/v2/orders/${encodeURIComponent(orderId)}/mounting_card`, {
          method: 'POST',
          headers: _getAdminAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify(payload)
        });
        const resp = await res.json();
        if (res.ok && resp.status === 'ok') {
          renderAdminMountingCardDetail(resp.data);
          orderLines(document.getElementById('admMountingCardDetail'), orderId, _getAdminAuthHeaders, () => openAdminMountingCard(orderId));
          tgHapticImpact('light');
          alert('Монтажная карточка сохранена');
        } else {
          alert('Ошибка сохранения: ' + (resp.message || 'неизвестная ошибка'));
        }
      } catch (e) {
        alert('Ошибка сети: ' + e.message);
      }
    }

    async function downloadMountingCardFile(orderId, fmt, viewMode) {
      try {
        const res = await fetch(`/api/v2/orders/${encodeURIComponent(orderId)}/mounting_card/download_link`, {
          method: 'POST',
          headers: _getAdminAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify({ format: fmt || 'xlsx', view: viewMode || 'admin' })
        });
        const resp = await res.json().catch(() => ({}));
        if (!res.ok || resp.status !== 'ok' || !resp.url) {
          alert('Не удалось подготовить файл: ' + (resp.message || res.status));
          return;
        }
        tgHapticImpact('light');
        const tg = window.Telegram && window.Telegram.WebApp;
        if (tg && typeof tg.openLink === 'function' && tg.initData) {
          // В Telegram WebView открываем ссылку в системном браузере, чтобы файл сохранился на ПК/телефон
          tg.openLink(resp.url);
        } else {
          const a = document.createElement('a');
          a.href = resp.path || resp.url;
          a.download = resp.filename || `card_${orderId}.${fmt || 'xlsx'}`;
          document.body.appendChild(a);
          a.click();
          a.remove();
        }
      } catch (e) {
        alert('Ошибка скачивания: ' + e.message);
      }
    }

    function downloadMountingCardExcel(orderId, viewMode) {
      return downloadMountingCardFile(orderId, 'xlsx', viewMode);
    }

    function switchAdminSubTab(sub) {
      ['cards', 'prices', 'discounts', 'add', 'schemes', 'backup'].forEach(k => {
        const btn = document.getElementById('admTabBtn_' + k);
        const sec = document.getElementById('admSec_' + k);
        if (btn) btn.classList.toggle('active', k === sub);
        if (sec) sec.style.display = (k === sub) ? 'block' : 'none';
      });
      if (sub === 'cards') loadAdminMountingCards();
      if (sub === 'prices') renderAdminPricesEditor();
      if (sub === 'discounts') renderAdminDiscountsList();
      if (sub === 'schemes') renderAdminSchemeEditor();
    }

    function syncDOMFromServerConfig(cfg) {
      if (!cfg) return;
      window.SERVER_CONFIG = cfg;

      // 1. Обновляем описания схем
      if (cfg.schemes) {
        for (let k in cfg.schemes) {
          if (SCHEME_DATA[k]) {
            if (cfg.schemes[k].badge) SCHEME_DATA[k].badge = cfg.schemes[k].badge;
            if (cfg.schemes[k].title) SCHEME_DATA[k].title = cfg.schemes[k].title;
            if (cfg.schemes[k].essence) SCHEME_DATA[k].essence = cfg.schemes[k].essence;
            if (cfg.schemes[k].visual) SCHEME_DATA[k].visual = cfg.schemes[k].visual;
            if (cfg.schemes[k].animText) SCHEME_DATA[k].animText = cfg.schemes[k].animText;
          }
        }
      }

      // 2. Обновляем список Кессонов
      if (cfg.kesson_models) {
        const kSel = document.getElementById('chosen_kesson');
        if (kSel) {
          const prevVal = kSel.value || 'kesson_m1';
          let kHtml = '';
          Object.keys(cfg.kesson_models).forEach(code => {
            if (code === 'kesson_long') return;
            const m = cfg.kesson_models[code];
            const dp = parseFloat(m.dealer_price ?? m.price ?? 0);
            const rp = parseFloat(m.retail_price ?? Math.round(dp / 0.6));
            const sel = (code === prevVal) ? ' selected' : '';
            kHtml += `<option value="${code}" data-dealer="${dp}" data-retail="${rp}" data-name="${m.name.replace(/"/g, '&quot;')}"${sel}>${m.name} — Розн. ${rp.toLocaleString('ru-RU')} ₽ | Дилер ${dp.toLocaleString('ru-RU')} ₽</option>`;
          });
          if (kHtml) kSel.innerHTML = kHtml;
        }
      }

      // 3. Обновляем список Насосов
      if (cfg.pump_catalog) {
        const pSel = document.getElementById('chosen_pump');
        if (pSel) {
          const prevVal = pSel.value || 'pump_none';
          let pHtml = '';
          Object.keys(cfg.pump_catalog).forEach(code => {
            if (code === 'pump_belamos_tf3_80') return;
            const p = cfg.pump_catalog[code];
            const pr = parseFloat(p.price || 0);
            const sel = (code === prevVal) ? ' selected' : '';
            const label = pr > 0 ? `${p.name} — ${pr.toLocaleString('ru-RU', {minimumFractionDigits: 2})} ₽` : p.name;
            pHtml += `<option value="${code}" data-price="${pr}" data-name="${p.name.replace(/"/g, '&quot;')}"${sel}>${label}</option>`;
          });
          if (pHtml) pSel.innerHTML = pHtml;
        }
      }

      // 4. Гидробаки: полный каталог в конфиге; в UI — фильтр ЧП (8/24л) / ГА (>24л)
      cfg.tank_catalog = getEffectiveTankCatalog();
      rebuildTankSelectForEquipType(document.getElementById('equip_type')?.value || 'kesson_vfd');

      // 5. Обновляем список Доп. товаров со склада
      if (Array.isArray(cfg.extra_catalog) && cfg.extra_catalog.length > 0) {
        const exSel = document.getElementById('extraCatalogSelect');
        if (exSel) {
          let exHtml = '';
          cfg.extra_catalog.forEach(it => {
            const pr = parseFloat(it.price || 0);
            exHtml += `<option value="${it.code}">${it.name} (${pr.toLocaleString('ru-RU')} ₽/${it.unit || 'шт'})</option>`;
          });
          exSel.innerHTML = exHtml;
          syncExtraCatalogMasterFromSelect();
          filterExtraCatalog(false);
        }
      }

      // 6. Обновляем список Работ
      if (Array.isArray(cfg.services_catalog) && cfg.services_catalog.length > 0) {
        ALL_WORKS.length = 0;
        cfg.services_catalog.forEach(w => ALL_WORKS.push(w));
        if (currentOrderMode === 'works' || currentOrderMode === 'combined') renderWorksList();
      }

      calcWell(true);
    }

    async function loadServerConfigAndInit() {
      try {
        if (window.Telegram && window.Telegram.WebApp) {
          window.Telegram.WebApp.ready();
          window.Telegram.WebApp.expand();
        }
      } catch (e) {}

      if (!window.SERVER_CONFIG) {
        window.SERVER_CONFIG = buildDefaultConfigFromDOM();
      }

      const uid = getEffectiveAdminId();
      if (uid === OWNER_ADMIN_ID) {
        const topBar = document.getElementById('ownerAdminTopBar');
        if (topBar) topBar.style.display = 'block';
      }

      try {
        const cfgVer = Date.now();
        const res = await fetch(`/api/config?user_id=${uid}&_=${cfgVer}`, { headers: _getAdminAuthHeaders() });
        if (res.ok) {
          const data = await res.json();
          if (data.is_owner || uid === OWNER_ADMIN_ID) {
            const topBar = document.getElementById('ownerAdminTopBar');
            if (topBar) topBar.style.display = 'block';
          }
          if (data.personal_modifier !== undefined) {
            window.USER_PERSONAL_MODIFIER = parseFloat(data.personal_modifier) || 0;
          }
          if (data.config) {
            syncDOMFromServerConfig(data.config);
          } else if (!data.not_modified) {
            calcWell(true);
          }
          const urlParams = new URLSearchParams(window.location.search);
          if (urlParams.get('admin') === '1' && (data.is_owner || uid === OWNER_ADMIN_ID)) {
            openOwnerAdminPanel();
          }
        }
      } catch (e) {
        console.log('Используем локальный каталог:', e);
      }
      calcWell(true);
    }

    function renderAdminPricesEditor() {
      const box = document.getElementById('admPricesListBox');
      if (!box) return;
      if (!window.SERVER_CONFIG) window.SERVER_CONFIG = buildDefaultConfigFromDOM();
      const cat = document.getElementById('admPriceCatFilter').value;
      const searchVal = (document.getElementById('admSearchInput')?.value || '').trim().toLowerCase();
      const cfg = window.SERVER_CONFIG;
      let html = '';

      if (cat === 'kessons') {
        Object.keys(cfg.kesson_models || {}).forEach(code => {
          if (code === 'kesson_long') return;
          const m = cfg.kesson_models[code];
          if (searchVal && !m.name.toLowerCase().includes(searchVal)) return;
          html += `
          <div style="background:#131b24; padding:10px; border-radius:9px; margin-bottom:8px; border:1px solid rgba(255,255,255,0.08);">
            <label style="font-size:0.72rem; color:#94a3b8;">Название модели кессона:</label>
            <input type="text" value="${m.name.replace(/"/g, '&quot;')}" style="margin-bottom:6px; font-size:0.84rem; font-weight:700;" oninput="window.SERVER_CONFIG.kesson_models['${code}'].name = this.value">
            <div class="grid-2">
              <div>
                <label style="font-size:0.74rem; color:#4ade80;">Дилерская цена (-40%), ₽:</label>
                <input type="number" step="any" value="${m.dealer_price ?? m.price}" style="margin-bottom:0; padding:7px;" oninput="window.SERVER_CONFIG.kesson_models['${code}'].dealer_price = parseFloat(this.value)||0; window.SERVER_CONFIG.kesson_models['${code}'].price = parseFloat(this.value)||0; window.SERVER_CONFIG.prices['${code}'] = parseFloat(this.value)||0;">
              </div>
              <div>
                <label style="font-size:0.74rem; color:#93c5fd;">Розничная цена, ₽:</label>
                <input type="number" step="any" value="${m.retail_price ?? Math.round((m.price||0)/0.6)}" style="margin-bottom:0; padding:7px;" oninput="window.SERVER_CONFIG.kesson_models['${code}'].retail_price = parseFloat(this.value)||0;">
              </div>
            </div>
          </div>`;
        });
      } else if (cat === 'pumps') {
        Object.keys(cfg.pump_catalog || {}).forEach(code => {
          if (code === 'pump_none' || code === 'pump_belamos_tf3_80') return;
          const p = cfg.pump_catalog[code];
          if (searchVal && !p.name.toLowerCase().includes(searchVal)) return;
          html += `
          <div style="background:#131b24; padding:10px; border-radius:9px; margin-bottom:8px; border:1px solid rgba(255,255,255,0.08);">
            <label style="font-size:0.72rem; color:#94a3b8;">Название и характеристики насоса:</label>
            <input type="text" value="${p.name.replace(/"/g, '&quot;')}" style="margin-bottom:6px; font-size:0.82rem; font-weight:600;" oninput="window.SERVER_CONFIG.pump_catalog['${code}'].name = this.value">
            <div style="display:flex; align-items:center; justify-content:space-between; gap:8px;">
              <span style="font-size:0.78rem; color:#4ade80; font-weight:600;">Цена (₽):</span>
              <input type="number" step="any" value="${p.price}" style="width:140px; margin-bottom:0; padding:7px; font-weight:700;" oninput="window.SERVER_CONFIG.pump_catalog['${code}'].price = parseFloat(this.value)||0; window.SERVER_CONFIG.prices['${code}'] = parseFloat(this.value)||0;">
            </div>
          </div>`;
        });
      } else if (cat === 'tanks') {
        Object.keys(cfg.tank_catalog || {}).forEach(code => {
          const t = cfg.tank_catalog[code];
          if (searchVal && !t.name.toLowerCase().includes(searchVal)) return;
          html += `
          <div style="background:#131b24; padding:10px; border-radius:9px; margin-bottom:8px; border:1px solid rgba(255,255,255,0.08);">
            <input type="text" value="${t.name.replace(/"/g, '&quot;')}" style="margin-bottom:6px; font-size:0.84rem; font-weight:600;" oninput="window.SERVER_CONFIG.tank_catalog['${code}'].name = this.value">
            <div style="display:flex; align-items:center; justify-content:space-between; gap:8px;">
              <span style="font-size:0.78rem; color:#4ade80; font-weight:600;">Цена (₽):</span>
              <input type="number" step="any" value="${t.price}" style="width:140px; margin-bottom:0; padding:7px; font-weight:700;" oninput="window.SERVER_CONFIG.tank_catalog['${code}'].price = parseFloat(this.value)||0; window.SERVER_CONFIG.prices['${code}'] = parseFloat(this.value)||0;">
            </div>
          </div>`;
        });
      } else if (cat === 'components') {
        Object.keys(COMPONENT_LABELS).forEach(code => {
          const label = COMPONENT_LABELS[code];
          if (searchVal && !label.toLowerCase().includes(searchVal) && !code.toLowerCase().includes(searchVal)) return;
          const curP = (cfg.prices && cfg.prices[code] !== undefined) ? cfg.prices[code] : 0;
          html += `
          <div style="background:#131b24; padding:9px 10px; border-radius:9px; margin-bottom:6px; display:flex; justify-content:space-between; align-items:center; gap:8px; border:1px solid rgba(255,255,255,0.08);">
            <div style="font-size:0.82rem; color:#e2e8f0; flex:1; font-weight:600;">${label}</div>
            <input type="number" step="any" value="${curP}" style="width:115px; margin-bottom:0; padding:7px; font-weight:700;" oninput="window.SERVER_CONFIG.prices['${code}'] = parseFloat(this.value)||0;">
          </div>`;
        });
      } else if (cat === 'custom_bundle') {
        const list = cfg.custom_bundle_items || [];
        if (list.length === 0) {
          html = '<div style="text-align:center; padding:18px; color:#94a3b8; font-size:0.82rem;">В базовые комплекты пока не добавлено новых позиций. Перейдите во вкладку «➕ Добавить позицию», чтобы включить товар в комплектацию.</div>';
        } else {
          list.forEach((b, i) => {
            html += `
            <div style="background:#131b24; padding:10px; border-radius:9px; margin-bottom:8px; border:1px solid rgba(255,255,255,0.08);">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                <span style="font-size:0.74rem; color:#fde047; font-weight:700;">Комплект: ${b.target}</span>
                <button type="button" class="del-btn" onclick="window.SERVER_CONFIG.custom_bundle_items.splice(${i},1); renderAdminPricesEditor();">✖ Удалить</button>
              </div>
              <input type="text" value="${b.name.replace(/"/g, '&quot;')}" style="margin-bottom:6px; font-size:0.82rem;" oninput="window.SERVER_CONFIG.custom_bundle_items[${i}].name = this.value">
              <div class="grid-2">
                <div>
                  <label style="font-size:0.72rem;">Цена (₽):</label>
                  <input type="number" step="any" value="${b.price}" style="margin-bottom:0; padding:6px;" oninput="window.SERVER_CONFIG.custom_bundle_items[${i}].price = parseFloat(this.value)||0;">
                </div>
                <div>
                  <label style="font-size:0.72rem;">Кол-во (${b.unit}):</label>
                  <input type="number" step="any" value="${b.qty}" style="margin-bottom:0; padding:6px;" oninput="window.SERVER_CONFIG.custom_bundle_items[${i}].qty = parseFloat(this.value)||1;">
                </div>
              </div>
            </div>`;
          });
        }
      } else if (cat === 'extra_catalog') {
        (cfg.extra_catalog || []).forEach((it, i) => {
          if (searchVal && !it.name.toLowerCase().includes(searchVal)) return;
          html += `
          <div style="background:#131b24; padding:10px; border-radius:9px; margin-bottom:6px; border:1px solid rgba(255,255,255,0.08);">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:6px;">
              <input type="text" value="${it.name.replace(/"/g, '&quot;')}" style="margin-bottom:0; font-size:0.82rem; flex:1;" oninput="window.SERVER_CONFIG.extra_catalog[${i}].name = this.value">
              <button type="button" class="del-btn" onclick="window.SERVER_CONFIG.extra_catalog.splice(${i},1); renderAdminPricesEditor();">✖</button>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
              <span style="font-size:0.75rem; color:#94a3b8;">Ед. изм.: ${it.unit}</span>
              <input type="number" step="any" value="${it.price}" style="width:125px; margin-bottom:0; padding:6px; font-weight:700;" oninput="window.SERVER_CONFIG.extra_catalog[${i}].price = parseFloat(this.value)||0; window.SERVER_CONFIG.prices['${it.code}'] = parseFloat(this.value)||0;">
            </div>
          </div>`;
        });
      } else if (cat === 'works') {
        (cfg.services_catalog || []).forEach((w, i) => {
          if (searchVal && !w.name.toLowerCase().includes(searchVal)) return;
          html += `
          <div style="background:#131b24; padding:10px; border-radius:9px; margin-bottom:6px; border:1px solid rgba(255,255,255,0.08);">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:6px;">
              <input type="text" value="${w.name.replace(/"/g, '&quot;')}" style="margin-bottom:0; font-size:0.82rem; flex:1;" oninput="window.SERVER_CONFIG.services_catalog[${i}].name = this.value">
              <button type="button" class="del-btn" onclick="window.SERVER_CONFIG.services_catalog.splice(${i},1); renderAdminPricesEditor();">✖</button>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
              <span style="font-size:0.75rem; color:#94a3b8;">Категория: ${w.cat} (${w.unit})</span>
              <input type="number" step="any" value="${w.price}" style="width:125px; margin-bottom:0; padding:6px; font-weight:700;" oninput="window.SERVER_CONFIG.services_catalog[${i}].price = parseFloat(this.value)||0;">
            </div>
          </div>`;
        });
      }

      box.innerHTML = html || '<div style="text-align:center; padding:14px; color:#94a3b8;">Ничего не найдено</div>';
    }

    function onAdmNewTargetChange() {
      const t = document.getElementById('admNewTarget').value;
      document.getElementById('admNewRetailBox').style.display = (t === 'kesson') ? 'block' : 'none';
      document.getElementById('admNewQtyBox').style.display = t.startsWith('bundle_') ? 'block' : 'none';
      document.getElementById('admNewWorkCatBox').style.display = (t === 'work') ? 'block' : 'none';
      document.getElementById('lblAdmNewPrice1').innerText = (t === 'kesson') ? 'Дилерская цена (-40%), ₽:' : 'Цена за ед., ₽:';
    }

    async function addAdminNewItem() {
      if (!window.SERVER_CONFIG) window.SERVER_CONFIG = buildDefaultConfigFromDOM();
      const target = document.getElementById('admNewTarget').value;
      const name = document.getElementById('admNewName').value.trim();
      const price = parseFloat(document.getElementById('admNewPrice').value) || 0;
      const retailPrice = parseFloat(document.getElementById('admNewRetailPrice').value) || Math.round(price / 0.6);
      const unit = document.getElementById('admNewUnit').value || 'шт';
      const qty = parseFloat(document.getElementById('admNewQty').value) || 1;
      const workCat = document.getElementById('admNewWorkCat').value || 'kesson';

      if (!name) {
        alert('Пожалуйста, введите название товара или услуги!');
        return;
      }

      const code = 'item_' + Date.now();
      const cfg = window.SERVER_CONFIG;

      if (target === 'kesson') {
        cfg.kesson_models[code] = { name: name, price: price, dealer_price: price, retail_price: retailPrice };
        cfg.prices[code] = price;
        cfg.extra_catalog.unshift({ code: code, name: `${name} (Розн. ${retailPrice} / Дилер ${price} ₽)`, price: price, retail_price: retailPrice, unit: 'шт.' });
      } else if (target === 'pump') {
        cfg.pump_catalog[code] = { name: name, price: price };
        cfg.prices[code] = price;
        cfg.extra_catalog.push({ code: code, name: name, price: price, unit: 'шт.' });
      } else if (target === 'tank') {
        cfg.tank_catalog[code] = { name: name, price: price };
        cfg.prices[code] = price;
        cfg.extra_catalog.push({ code: code, name: name, price: price, unit: 'шт.' });
      } else if (target.startsWith('bundle_')) {
        const bundleType = target.replace('bundle_', '');
        if (!Array.isArray(cfg.custom_bundle_items)) cfg.custom_bundle_items = [];
        cfg.custom_bundle_items.push({ code: code, target: bundleType, name: name, price: price, qty: qty, unit: unit });
        cfg.prices[code] = price;
      } else if (target === 'extra_catalog') {
        cfg.extra_catalog.push({ code: code, name: name, price: price, unit: unit });
        cfg.prices[code] = price;
      } else if (target === 'work') {
        cfg.services_catalog.push({ code: code, cat: workCat, name: name, price: price, unit: unit });
      }

      document.getElementById('admNewName').value = '';
      syncDOMFromServerConfig(cfg);
      await saveOwnerAdminConfig();
    }

    function renderAdminDiscountsList() {
      const box = document.getElementById('admDiscountsListBox');
      if (!box) return;
      if (!window.SERVER_CONFIG) window.SERVER_CONFIG = buildDefaultConfigFromDOM();
      const discountsMap = window.SERVER_CONFIG.users_discounts || {};
      const keys = Object.keys(discountsMap);

      if (keys.length === 0) {
        box.innerHTML = '<div style="text-align:center; padding:14px; color:#94a3b8; font-size:0.8rem;">Персональные условия ещё не заданы ни для одного клиента.</div>';
        return;
      }

      let html = '';
      keys.forEach(tgId => {
        const entry = discountsMap[tgId];
        const pct = parseFloat(entry.percent !== undefined ? entry.percent : entry) || 0;
        const note = (entry && entry.note) ? entry.note : '';
        const isDiscount = pct < 0;
        const badgeColor = isDiscount ? '#14532d' : '#78350f';
        const textColor = isDiscount ? '#4ade80' : '#fde047';
        const labelText = isDiscount ? `Скидка ${pct}%` : `Наценка +${pct}%`;

        html += `
        <div style="background:#17212b; border:1px solid rgba(255,255,255,0.08); border-radius:9px; padding:9px 10px; margin-bottom:6px; display:flex; justify-content:space-between; align-items:center; gap:8px;">
          <div style="flex:1; cursor:pointer;" onclick="fillAdminDiscountForm('${tgId}')">
            <div style="font-size:0.84rem; font-weight:700; color:#fff;">🆔 <code>${tgId}</code> ${note ? '— ' + note : ''}</div>
            <div style="margin-top:3px;">
              <span style="background:${badgeColor}; color:${textColor}; font-size:0.74rem; font-weight:700; padding:2px 8px; border-radius:6px;">${labelText}</span>
            </div>
          </div>
          <button type="button" class="del-btn" title="Удалить условие" onclick="deleteAdminUserDiscount('${tgId}')">✖</button>
        </div>`;
      });
      box.innerHTML = html;
    }

    function fillAdminDiscountForm(tgId) {
      const discountsMap = (window.SERVER_CONFIG && window.SERVER_CONFIG.users_discounts) ? window.SERVER_CONFIG.users_discounts : {};
      const entry = discountsMap[tgId];
      if (!entry) return;
      const pct = parseFloat(entry.percent !== undefined ? entry.percent : entry) || 0;
      document.getElementById('admDiscTgId').value = tgId;
      document.getElementById('admDiscNote').value = entry.note || '';
      if (pct < 0) {
        document.getElementById('admDiscMinusVal').value = Math.abs(pct);
        document.getElementById('admDiscPlusVal').value = '';
      } else if (pct > 0) {
        document.getElementById('admDiscPlusVal').value = pct;
        document.getElementById('admDiscMinusVal').value = '';
      }
    }

    async function saveAdminUserDiscount() {
      const uid = getEffectiveAdminId();
      if (uid !== OWNER_ADMIN_ID) {
        alert('Доступ запрещён! Только для администратора 551209811.');
        return;
      }
      const targetTgId = (document.getElementById('admDiscTgId').value || '').trim();
      if (!targetTgId || !/^\d+$/.test(targetTgId)) {
        alert('Введите корректный цифровой Telegram ID клиента (только цифры, например: 123456789)!');
        document.getElementById('admDiscTgId').focus();
        return;
      }

      const minusVal = parseFloat(document.getElementById('admDiscMinusVal').value);
      const plusVal = parseFloat(document.getElementById('admDiscPlusVal').value);
      const note = (document.getElementById('admDiscNote').value || '').trim();

      let finalPct = 0;
      if (!isNaN(minusVal) && minusVal > 0) {
        finalPct = -Math.abs(minusVal);
      } else if (!isNaN(plusVal) && plusVal > 0) {
        finalPct = Math.abs(plusVal);
      } else {
        alert('Укажите процент персональной скидки ИЛИ процент персональной наценки!');
        return;
      }

      if (!window.SERVER_CONFIG) window.SERVER_CONFIG = buildDefaultConfigFromDOM();
      if (!window.SERVER_CONFIG.users_discounts) window.SERVER_CONFIG.users_discounts = {};
      window.SERVER_CONFIG.users_discounts[targetTgId] = {
        telegram_id: targetTgId,
        percent: finalPct,
        note: note
      };

      // Если админ тестирует скидку на самом себе — сразу обновляем его локальный модификатор
      if (String(getCurrentTelegramUserId()) === targetTgId) {
        window.USER_PERSONAL_MODIFIER = finalPct;
      }

      const tgInitData = (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.initData) ? window.Telegram.WebApp.initData : '';
      try {
        const res = await fetch('/api/admin/user_discount', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            user_id: uid,
            init_data: tgInitData,
            action: 'set',
            target_telegram_id: targetTgId,
            percent: finalPct,
            note: note
          })
        });
        const data = await res.json();
        if (res.ok && data.status === 'ok') {
          window.SERVER_CONFIG.users_discounts = data.users_discounts || window.SERVER_CONFIG.users_discounts;
          renderAdminDiscountsList();
          calcWell(true);
          document.getElementById('admDiscTgId').value = '';
          document.getElementById('admDiscMinusVal').value = '';
          document.getElementById('admDiscPlusVal').value = '';
          document.getElementById('admDiscNote').value = '';

          const st = document.getElementById('admSaveStatus');
          if (st) {
            st.style.display = 'block';
            st.style.background = '#14532d';
            st.style.color = '#4ade80';
            st.innerText = `✅ Персональное условие (${finalPct > 0 ? '+' + finalPct : finalPct}%) сохранено для ID ${targetTgId}!`;
          }
        } else {
          alert('Ошибка сохранения: ' + (data.message || 'неизвестная ошибка'));
        }
      } catch (e) {
        alert('Ошибка сети: ' + e.message);
      }
    }

    async function deleteAdminUserDiscount(targetTgId) {
      if (!confirm(`Удалить персональную скидку/наценку для клиента ID ${targetTgId}?`)) return;
      const uid = getEffectiveAdminId();
      const tgInitData = (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.initData) ? window.Telegram.WebApp.initData : '';
      try {
        const res = await fetch('/api/admin/user_discount', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            user_id: uid,
            init_data: tgInitData,
            action: 'delete',
            target_telegram_id: targetTgId
          })
        });
        const data = await res.json();
        if (res.ok && data.status === 'ok') {
          if (window.SERVER_CONFIG && window.SERVER_CONFIG.users_discounts) {
            delete window.SERVER_CONFIG.users_discounts[targetTgId];
          }
          if (String(getCurrentTelegramUserId()) === String(targetTgId)) {
            window.USER_PERSONAL_MODIFIER = 0;
          }
          renderAdminDiscountsList();
          calcWell(true);
        }
      } catch (e) {
        alert('Ошибка удаления: ' + e.message);
      }
    }

    function renderAdminSchemeEditor() {
      const sk = document.getElementById('admSchemeSelect').value;
      const d = (window.SERVER_CONFIG && window.SERVER_CONFIG.schemes && window.SERVER_CONFIG.schemes[sk]) ? window.SERVER_CONFIG.schemes[sk] : SCHEME_DATA[sk];
      if (!d) return;
      document.getElementById('admSchBadge').value = d.badge || '';
      document.getElementById('admSchTitle').value = d.title || '';
      document.getElementById('admSchEssence').value = d.essence || '';
      document.getElementById('admSchVisual').value = d.visual || '';
      document.getElementById('admSchAnim').value = d.animText || '';
    }

    function updateAdminSchemeField(field, val) {
      const sk = document.getElementById('admSchemeSelect').value;
      if (SCHEME_DATA[sk]) SCHEME_DATA[sk][field] = val;
      if (!window.SERVER_CONFIG) window.SERVER_CONFIG = buildDefaultConfigFromDOM();
      if (!window.SERVER_CONFIG.schemes) window.SERVER_CONFIG.schemes = {};
      if (!window.SERVER_CONFIG.schemes[sk]) window.SERVER_CONFIG.schemes[sk] = {};
      window.SERVER_CONFIG.schemes[sk][field] = val;
      renderSchemeInfo(document.getElementById('equip_type').value);
    }

    function importAdminConfigFile(inputEl) {
      const file = inputEl.files && inputEl.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = function(evt) {
        try {
          const parsed = JSON.parse(evt.target.result);
          syncDOMFromServerConfig(parsed);
          saveOwnerAdminConfig();
        } catch (err) {
          alert('Ошибка чтения JSON: ' + err.message);
        }
      };
      reader.readAsText(file);
    }

    async function saveOwnerAdminConfig() {
      const uid = getEffectiveAdminId();
      if (uid !== OWNER_ADMIN_ID) {
        alert('Доступ запрещён! Только для администратора 551209811.');
        return;
      }
      const st = document.getElementById('admSaveStatus');
      if (st) {
        st.style.display = 'block';
        st.style.background = '#1e3a8a';
        st.style.color = '#93c5fd';
        st.innerText = '⏳ Сохранение на сервере, синхронизация с Google Sheets и отправка бэкапа в Telegram...';
      }
      const tgInitData = (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.initData) ? window.Telegram.WebApp.initData : '';
      try {
        const res = await fetch('/api/admin/save_config', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            user_id: uid,
            init_data: tgInitData,
            config: window.SERVER_CONFIG,
            send_backup: true
          })
        });
        const data = await res.json();
        if (res.ok && data.status === 'ok') {
          syncDOMFromServerConfig(data.config);
          if (st) {
            st.style.background = '#14532d';
            st.style.color = '#4ade80';
            st.innerText = '✅ Успешно сохранено! База обновлена, синхронизирована с Google Sheets и отправлена вам в личку Telegram.';
          }
        } else {
          if (st) {
            st.style.background = '#7f1d1d';
            st.style.color = '#fca5a5';
            st.innerText = '❌ Ошибка сохранения: ' + (data.message || 'отказ сервера');
          }
        }
      } catch (e) {
        if (st) {
          st.style.background = '#7f1d1d';
          st.style.color = '#fca5a5';
          st.innerText = '❌ Сбой соединения: ' + e.message;
        }
      }
    }

    async function applyServicesConfig() {
      syncExtraCatalogMasterFromSelect();
      if (!window.SERVER_CONFIG) window.SERVER_CONFIG = buildDefaultConfigFromDOM();
      rebuildTankSelectForEquipType(document.getElementById('equip_type')?.value || 'kesson_vfd');
      calcWell(true);
      await loadServerConfigAndInit();
    }


    // =========================================================================
    // ИНТЕРАКТИВНАЯ КАРТА И РАСЧЁТ ДОСТАВКИ ПО ДОРОГАМ (3000 ₽ + 55 ₽/КМ)
    // =========================================================================
    const WAREHOUSE_COORDS = [56.047416, 37.538633];
    let deliveryMap = null;
    let warehouseMarker = null;
    let clientMarker = null;
    let routeLine = null;
    let deliveryQuote = null;
    let suggestTimer = null;
    let lastRequestedCoords = null;

    function makeClientPinIcon() {
      return L.divIcon({
        className: 'mishka-map-pin',
        html: '<div style="width:28px;height:36px;display:flex;align-items:center;justify-content:center;filter:drop-shadow(0 3px 6px rgba(0,0,0,0.65));"><svg width="28" height="36" viewBox="0 0 28 36" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M14 1C6.82 1 1 6.82 1 14C1 23.75 14 35 14 35C14 35 27 23.75 27 14C27 6.82 21.18 1 14 1Z" fill="#ef4444" stroke="#ffffff" stroke-width="2"/><circle cx="14" cy="14" r="5" fill="#ffffff"/></svg></div>',
        iconSize: [28, 36],
        iconAnchor: [14, 35],
        popupAnchor: [0, -34]
      });
    }

    function drawRouteOnDeliveryMap(destLat, destLon, geometry) {
      if (!deliveryMap) return;
      if (routeLine) {
        deliveryMap.removeLayer(routeLine);
        routeLine = null;
      }
      const hasRoadGeom = Array.isArray(geometry) && geometry.length >= 2;
      const pts = hasRoadGeom ? geometry : [WAREHOUSE_COORDS, [destLat, destLon]];
      routeLine = L.polyline(pts, {
        color: hasRoadGeom ? '#2ea6ff' : '#38bdf8',
        weight: hasRoadGeom ? 4 : 3,
        dashArray: hasRoadGeom ? null : '6, 8',
        opacity: hasRoadGeom ? 0.92 : 0.8
      }).addTo(deliveryMap);
      try {
        deliveryMap.fitBounds(routeLine.getBounds(), { padding: [32, 32], maxZoom: 14 });
      } catch (e) {
        deliveryMap.setView([destLat, destLon], 12);
      }
    }

    function isDeliveryFeeActive() {
      if (currentOrderMode === 'works' || currentOrderMode === 'combined') return true;
      const logSel = document.getElementById('logisticsType');
      return logSel && logSel.value === 'delivery';
    }

    const WORKS_FREE_DISTANCE_KM = 150;
    const WORKS_EXTRA_KM_RUB = 20;

    function getActiveDeliveryPrice() {
      if (!isDeliveryFeeActive() || !deliveryQuote) return 0;
      const p = parseFloat(deliveryQuote.delivery_price || 0);
      return Number.isFinite(p) && p > 0 ? p : 0;
    }

    function getActiveWorksOver150Km() {
      const wantsWorks = (currentOrderMode === 'works' || currentOrderMode === 'combined') && hasSelectedWorks();
      if (!wantsWorks || !deliveryQuote) return 0;
      const kmBilled = parseInt(deliveryQuote.distance_km_billed || deliveryQuote.distance_km_raw || 0, 10);
      return kmBilled > WORKS_FREE_DISTANCE_KM ? (kmBilled - WORKS_FREE_DISTANCE_KM) : 0;
    }

    function getActiveWorksOver150Surcharge() {
      const exKm = getActiveWorksOver150Km();
      return exKm > 0 ? exKm * WORKS_EXTRA_KM_RUB : 0;
    }

    function refreshAllTotalsWithDelivery() {
      const matDel = (currentOrderMode === 'materials') ? getActiveDeliveryPrice() : 0;
      const kTot = document.getElementById('kesson-total');
      if (kTot) {
        kTot.innerText = ((currentTotal || 0) + matDel).toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';
      }
      const matNote = document.getElementById('materialsDeliveryNote');
      if (matNote) {
        if (matDel > 0 && deliveryQuote) {
          matNote.style.display = 'block';
          matNote.innerText = `Включая доставку по дорогам (${deliveryQuote.distance_km_billed} км): +${matDel.toLocaleString('ru-RU')} ₽`;
        } else {
          matNote.style.display = 'none';
        }
      }
      const worksDel = (currentOrderMode === 'works') ? getActiveDeliveryPrice() : 0;
      const worksOver150Km = getActiveWorksOver150Km();
      const worksOver150Rub = getActiveWorksOver150Surcharge();
      const wSum = getWorksSubtotal();
      const wTot = document.getElementById('worksTotalSum');
      if (wTot) {
        wTot.innerText = (wSum + worksOver150Rub + worksDel).toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';
      }
      const wNote = document.getElementById('worksDeliveryNote');
      if (wNote) {
        const parts = [];
        if (worksOver150Rub > 0 && deliveryQuote) {
          parts.push(`Наценка за монтаж свыше 150 км (+${worksOver150Km} км × 20 ₽): +${worksOver150Rub.toLocaleString('ru-RU')} ₽`);
        }
        if (worksDel > 0 && deliveryQuote) {
          parts.push(`Выезд / доставка по дорогам (${deliveryQuote.distance_km_billed} км): +${worksDel.toLocaleString('ru-RU')} ₽`);
        }
        if (parts.length) {
          wNote.style.display = 'block';
          wNote.innerText = parts.join(' · ');
        } else {
          wNote.style.display = 'none';
        }
      }
      updateGrandTotal();
      updateFloatingDock();
    }

    function initOrRefreshDeliveryMap() {
      if (typeof L === 'undefined') return;
      const mapEl = document.getElementById('deliveryMap');
      if (!mapEl) return;

      if (!deliveryMap) {
        deliveryMap = L.map('deliveryMap', {
          center: WAREHOUSE_COORDS,
          zoom: 10,
          zoomControl: true
        });
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
          maxZoom: 18,
          attribution: '&copy; OpenStreetMap'
        }).addTo(deliveryMap);

        warehouseMarker = L.circleMarker(WAREHOUSE_COORDS, {
          radius: 9,
          color: '#ffffff',
          weight: 2,
          fillColor: '#2ea6ff',
          fillOpacity: 1
        }).addTo(deliveryMap).bindPopup('<b>📦 Склад «МИШКА»</b><br>п. Некрасовский');

        deliveryMap.on('click', function(e) {
          setClientMapPoint(e.latlng.lat, e.latlng.lng, true);
        });
      }

      setTimeout(() => {
        if (deliveryMap) deliveryMap.invalidateSize();
      }, 150);
    }

    function setClientMapPoint(lat, lon, shouldReverseGeocode = true) {
      const latNum = parseFloat(lat);
      const lonNum = parseFloat(lon);
      if (!Number.isFinite(latNum) || !Number.isFinite(lonNum)) return;

      initOrRefreshDeliveryMap();
      if (deliveryMap) {
        if (!clientMarker) {
          clientMarker = L.marker([latNum, lonNum], { draggable: true, icon: makeClientPinIcon() }).addTo(deliveryMap);
          clientMarker.on('dragend', function(ev) {
            const pos = ev.target.getLatLng();
            setClientMapPoint(pos.lat, pos.lng, true);
          });
        } else {
          clientMarker.setLatLng([latNum, lonNum]);
        }
        drawRouteOnDeliveryMap(latNum, lonNum, null);
      }

      lastRequestedCoords = { lat: latNum, lon: lonNum };
      calculateDeliveryByCoords(latNum, lonNum);
      if (shouldReverseGeocode) {
        reverseGeocodePoint(latNum, lonNum);
      }
    }

    async function reverseGeocodePoint(lat, lon) {
      try {
        const res = await fetch('/api/geocode/reverse', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ lat, lon })
        });
        const data = await res.json();
        if (res.ok && data.status === 'ok' && data.address) {
          const inp = document.getElementById('deliveryAddress');
          if (inp) inp.value = data.address;
        }
      } catch (e) {
        console.log('reverse geocode error:', e);
      }
    }

    async function calculateDeliveryByCoords(lat, lon) {
      const card = document.getElementById('deliveryQuoteCard');
      if (card) {
        card.className = 'delivery-quote-card loading';
        card.innerHTML = '⏳ Строим маршрут <b>по дорогам</b> от склада до выбранной точки…';
      }
      deliveryQuote = null;
      refreshAllTotalsWithDelivery();

      try {
        const res = await fetch('/api/calculate_delivery', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ lat, lon })
        });
        const data = await res.json();
        if (res.ok && data.status === 'ok') {
          deliveryQuote = data;
          if (Array.isArray(data.route_geometry) && data.route_geometry.length >= 2) {
            drawRouteOnDeliveryMap(lat, lon, data.route_geometry);
          }
          renderDeliveryQuoteCard(data);
          refreshAllTotalsWithDelivery();
        } else {
          renderDeliveryQuoteError(data.message || 'Не удалось построить маршрут по дорогам.');
        }
      } catch (e) {
        renderDeliveryQuoteError('Ошибка сети при расчёте маршрута: ' + e.message);
      }
    }

    async function calculateDeliveryByAddress(address) {
      const card = document.getElementById('deliveryQuoteCard');
      if (card) {
        card.className = 'delivery-quote-card loading';
        card.innerHTML = '⏳ Ищем адрес и строим маршрут <b>по дорогам</b>…';
      }
      try {
        const res = await fetch('/api/calculate_delivery', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ address })
        });
        const data = await res.json();
        if (res.ok && data.status === 'ok') {
          deliveryQuote = data;
          if (data.delivery_lat != null && data.delivery_lon != null) {
            lastRequestedCoords = { lat: data.delivery_lat, lon: data.delivery_lon };
            initOrRefreshDeliveryMap();
            if (deliveryMap) {
              if (!clientMarker) {
                clientMarker = L.marker([data.delivery_lat, data.delivery_lon], { draggable: true, icon: makeClientPinIcon() }).addTo(deliveryMap);
                clientMarker.on('dragend', function(ev) {
                  const pos = ev.target.getLatLng();
                  setClientMapPoint(pos.lat, pos.lng, true);
                });
              } else {
                clientMarker.setLatLng([data.delivery_lat, data.delivery_lon]);
              }
              drawRouteOnDeliveryMap(data.delivery_lat, data.delivery_lon, data.route_geometry);
            }
          }
          renderDeliveryQuoteCard(data);
          refreshAllTotalsWithDelivery();
          return true;
        } else {
          renderDeliveryQuoteError(data.message || 'Адрес не найден или маршрут по дорогам недоступен.');
          return false;
        }
      } catch (e) {
        renderDeliveryQuoteError('Ошибка сети: ' + e.message);
        return false;
      }
    }

    function renderDeliveryQuoteCard(q) {
      const card = document.getElementById('deliveryQuoteCard');
      if (!card) return;
      const baseRub = parseInt(q.base_rub || 3000, 10);
      const perKm = parseInt(q.per_km_rub || 55, 10);
      const kmRaw = q.distance_km_raw != null ? q.distance_km_raw : q.distance_km_billed;
      const kmBilled = parseInt(q.distance_km_billed || 0, 10);
      const totalRub = parseInt(q.delivery_price || 0, 10);
      const latTxt = Number(q.delivery_lat).toFixed(6);
      const lonTxt = Number(q.delivery_lon).toFixed(6);
      const estTag = q.is_estimated ? ' <span style="color:#fde047;">(ориентировочно)</span>' : '';
      const navLink = q.yandex_navi_url
        ? `<a href="${q.yandex_navi_url}" target="_blank" style="color:#71b1ff; text-decoration:underline; margin-left:8px;">Яндекс.Навигатор ↗</a>`
        : '';

      card.className = 'delivery-quote-card';
      card.innerHTML = `
        <div>🛣 <b>По дорогам от склада:</b> ${kmRaw} км (к расчёту: <b>${kmBilled} км</b>)${estTag}</div>
        <div>🧮 <b>Расчёт:</b> ${baseRub.toLocaleString('ru-RU')} ₽ (подача) + ${kmBilled} км × ${perKm} ₽</div>
        <div class="delivery-quote-price">🚛 Доставка / выезд: ${totalRub.toLocaleString('ru-RU')} ₽</div>
        ${kmBilled > WORKS_FREE_DISTANCE_KM ? `<div style="font-size:0.78rem; color:#FBBF24; font-weight:600; margin-top:4px;">🛠 Монтаж свыше 150 км: +${kmBilled - WORKS_FREE_DISTANCE_KM} км × ${WORKS_EXTRA_KM_RUB} ₽ = +${((kmBilled - WORKS_FREE_DISTANCE_KM) * WORKS_EXTRA_KM_RUB).toLocaleString('ru-RU')} ₽ (добавляется при выборе монтажных работ)</div>` : ''}
        <div style="font-size:0.73rem; color:#94a3b8; margin-top:4px;">
          📌 Точка: <code>${latTxt}, ${lonTxt}</code> ${navLink}
        </div>
      `;
    }

    function renderDeliveryQuoteError(msg) {
      const card = document.getElementById('deliveryQuoteCard');
      if (!card) return;
      deliveryQuote = null;
      refreshAllTotalsWithDelivery();
      const retryBtn = lastRequestedCoords
        ? `<button type="button" onclick="calculateDeliveryByCoords(${lastRequestedCoords.lat}, ${lastRequestedCoords.lon})" style="margin-top:6px; background:#334155; color:#fff; border:1px solid #64748b; border-radius:7px; padding:5px 10px; font-size:0.78rem; cursor:pointer;">🔄 Пересчитать маршрут</button>`
        : '';
      card.className = 'delivery-quote-card error';
      card.innerHTML = `⚠️ ${msg}<br><span style="font-size:0.74rem;">Попробуйте переставить точку ближе к дороге или уточнить адрес.</span><br>${retryBtn}`;
    }

    function onDeliveryAddressInput(val) {
      const list = document.getElementById('addrSuggestList');
      if (suggestTimer) clearTimeout(suggestTimer);
      const q = (val || '').trim();
      if (q.length < 3) {
        if (list) list.style.display = 'none';
        return;
      }
      suggestTimer = setTimeout(async () => {
        try {
          const res = await fetch('/api/geocode/suggest', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: q })
          });
          const data = await res.json();
          const items = (data && data.suggestions) ? data.suggestions : [];
          if (!list) return;
          if (!items.length) {
            list.style.display = 'none';
            return;
          }
          list.innerHTML = items.map((s, i) =>
            `<div class="addr-suggest-item" data-idx="${i}">${s.address}</div>`
          ).join('');
          list.style.display = 'block';
          list.querySelectorAll('.addr-suggest-item').forEach(el => {
            el.onclick = () => {
              const chosen = items[parseInt(el.dataset.idx, 10)];
              if (!chosen) return;
              document.getElementById('deliveryAddress').value = chosen.address;
              list.style.display = 'none';
              setClientMapPoint(chosen.lat, chosen.lon, false);
            };
          });
        } catch (e) {
          if (list) list.style.display = 'none';
        }
      }, 400);
    }

    async function findAddressOnMap() {
      const list = document.getElementById('addrSuggestList');
      if (list) list.style.display = 'none';
      const addr = (document.getElementById('deliveryAddress')?.value || '').trim();
      if (!addr) {
        alert('Введите адрес или координаты (например: 56.1234, 37.5678).');
        return;
      }
      await calculateDeliveryByAddress(addr);
    }

    function locateUserOnMap() {
      if (!navigator.geolocation) {
        alert('Геолокация недоступна в этом браузере. Поставьте точку на карте вручную.');
        return;
      }
      navigator.geolocation.getCurrentPosition(
        pos => {
          setClientMapPoint(pos.coords.latitude, pos.coords.longitude, true);
        },
        () => {
          alert('Не удалось определить ваше местоположение. Поставьте точку на карте вручную.');
        },
        { enableHighAccuracy: true, timeout: 10000 }
      );
    }

    document.addEventListener('click', function(ev) {
      const wrap = document.querySelector('.addr-search-wrap');
      const list = document.getElementById('addrSuggestList');
      if (list && wrap && !wrap.contains(ev.target)) {
        list.style.display = 'none';
      }
    });


    // =========================================================================
    // APPLE × TESLA UI CONTROLLER, TELEGRAM NATIVE CHROME & HAPTICS
    // =========================================================================
    function tgHapticSelection() {
      try { window.Telegram?.WebApp?.HapticFeedback?.selectionChanged?.(); } catch (e) {}
    }

    function tgHapticImpact(style = 'light') {
      try { window.Telegram?.WebApp?.HapticFeedback?.impactOccurred?.(style); } catch (e) {}
    }

    function initTelegramNativeChrome() {
      try {
        const tg = window.Telegram?.WebApp;
        if (!tg) return;
        if (typeof tg.ready === 'function') tg.ready();
        if (typeof tg.expand === 'function') tg.expand();
        if (typeof tg.setHeaderColor === 'function') tg.setHeaderColor('#090A0D');
        if (typeof tg.setBackgroundColor === 'function') tg.setBackgroundColor('#090A0D');
      } catch (e) {}
    }

    function syncTeslaEquipCards(equipType) {
      const val = equipType || document.getElementById('equip_type')?.value || 'kesson_vfd';
      document.querySelectorAll('#teslaEquipCards .tesla-card').forEach(btn => {
        btn.classList.toggle('selected', btn.getAttribute('data-equip') === val);
      });
    }

    function selectEquipCard(equipType) {
      const sel = document.getElementById('equip_type');
      if (sel) sel.value = equipType;
      syncTeslaEquipCards(equipType);
      tgHapticSelection();
      onEquipTypeChanged();
    }

    function updateSegmentedThumb(mode) {
      const thumb = document.getElementById('modeSegmentedThumb');
      if (!thumb) return;
      const idx = mode === 'works' ? 1 : (mode === 'combined' ? 2 : 0);
      thumb.style.transform = `translateX(${idx * 100}%)`;
    }

    function setSheetBackdrop(open) {
      const bd = document.getElementById('sheetBackdrop');
      if (!bd) return;
      bd.classList.toggle('open', Boolean(open));
    }

    function setFloatingDockVisible(visible) {
      const dock = document.getElementById('floatingSummaryDock');
      if (!dock) return;
      dock.style.display = visible ? 'block' : 'none';
    }

    function openSchemeSheet() {
      const equip = document.getElementById('equip_type')?.value || 'kesson_vfd';
      renderSchemeInfo(equip);
      setSheetBackdrop(true);
      const sheet = document.getElementById('schemeSheet');
      if (sheet) sheet.style.display = 'block';
      tgHapticSelection();
    }

    function closeSchemeSheet() {
      const sheet = document.getElementById('schemeSheet');
      if (sheet) sheet.style.display = 'none';
      const rec = document.getElementById('receipt-modal');
      const hist = document.getElementById('history-modal');
      const otherOpen = (rec && rec.style.display === 'block') || (hist && hist.style.display === 'block');
      if (!otherOpen) setSheetBackdrop(false);
    }

    function closeAllBottomSheets() {
      const sheet = document.getElementById('schemeSheet');
      if (sheet && sheet.style.display === 'block') {
        closeSchemeSheet();
        return;
      }
      const hist = document.getElementById('history-modal');
      if (hist && hist.style.display === 'block') {
        closeOrderHistory();
        return;
      }
      const rec = document.getElementById('receipt-modal');
      if (rec && rec.style.display === 'block') {
        resetOrder();
      }
    }

    function updateFloatingDock() {
      const totalEl = document.getElementById('dockTotalValue');
      const metaEl = document.getElementById('dockItemsCount');
      if (!totalEl || !metaEl) return;

      const delPrice = (typeof getActiveDeliveryPrice === 'function') ? getActiveDeliveryPrice() : 0;
      const over150Rub = (typeof getActiveWorksOver150Surcharge === 'function') ? getActiveWorksOver150Surcharge() : 0;
      const goodsCount = (currentItems || []).filter(it => (it.qty || 0) > 0).length;
      const worksCount = (ALL_WORKS || []).filter(w => (selectedWorks[w.code] || 0) > 0).length;

      let total = 0;
      let meta = '';
      if (currentOrderMode === 'works') {
        total = (typeof getWorksSubtotal === 'function' ? getWorksSubtotal() : 0) + over150Rub + delPrice;
        meta = worksCount ? `${worksCount} раб.` : 'Выберите работы';
      } else if (currentOrderMode === 'combined') {
        total = (currentTotal || 0) + (typeof getWorksSubtotal === 'function' ? getWorksSubtotal() : 0) + over150Rub + delPrice;
        meta = `${goodsCount} мат. · ${worksCount} раб.`;
      } else {
        total = (currentTotal || 0) + delPrice;
        meta = `${goodsCount} поз.`;
      }
      if (delPrice > 0 && typeof deliveryQuote !== 'undefined' && deliveryQuote) {
        meta += ` · ${deliveryQuote.distance_km_billed} км`;
      }
      totalEl.innerText = total.toLocaleString('ru-RU', { minimumFractionDigits: 0, maximumFractionDigits: 2 }) + ' ₽';
      metaEl.innerText = meta;
    }

    initTelegramNativeChrome();
    if ('serviceWorker' in navigator && !window.Telegram?.WebApp?.initData) { navigator.serviceWorker.register('/sw.js').catch(() => {}); }


    // === ЗАПУСК ПРИЛОЖЕНИЯ С УЧЕТОМ НАСТРОЕК ===
    syncTeslaEquipCards(); updateSegmentedThumb(currentOrderMode);
    applyServicesConfig().then(() => { syncTeslaEquipCards(); updateFloatingDock(); });
    
    if (currentOrderMode === 'works') {
      renderWorksList();
    }

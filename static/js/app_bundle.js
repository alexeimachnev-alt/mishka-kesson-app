let currentOrderMode = 'materials';
    let includeGoods = true;
    let includeWorks = false;
    let selectedWorks = {};
    let currentWorkFilter = 'all';
    let activeTab = 'well';
    let currentItems = [];
    let currentTotal = 0;

    const ALL_WORKS = [
      {code: 'work_kesson_std', cat: 'kesson', name: 'Монтаж кессона (обвязка, ПНР, выход под кабель и магистраль)', price: 23000.0, unit: 'усл.'},
      {code: 'work_kesson_weld', cat: 'kesson', name: 'Монтаж кессона со сваркой (обвязка, ПНР, кабель, магистраль)', price: 26000.0, unit: 'усл.'},
      {code: 'work_kesson_extra_outlet', cat: 'kesson', name: 'Дополнительный выход из кессона', price: 1500.0, unit: 'шт.'},
      {code: 'work_kesson_demount_mount', cat: 'kesson', name: 'Демонтаж и повторный монтаж кессона', price: 55000.0, unit: 'компл.'},
      {code: 'work_adapter_turnkey', cat: 'kesson', name: 'Монтаж скважинного адаптера «под ключ»', price: 17000.0, unit: 'усл.'},
      {code: 'work_well_turnkey', cat: 'kesson', name: 'Монтаж колодца «под ключ»', price: 17000.0, unit: 'усл.'},
      {code: 'work_summer_tap', cat: 'kesson', name: 'Монтаж узла летнего полива', price: 12000.0, unit: 'усл.'},
      {code: 'work_pump_change_50', cat: 'kesson', name: 'Замена скважинного насоса до 50 м (труба 32 мм)', price: 35000.0, unit: 'усл.'},
      {code: 'work_pump_change_100', cat: 'kesson', name: 'Замена скважинного насоса от 50 до 100 м (труба 32 мм)', price: 45000.0, unit: 'усл.'},
      {code: 'work_pump_demount', cat: 'kesson', name: 'Демонтаж скважинного насоса (отдельно)', price: 12000.0, unit: 'усл.'},
      {code: 'work_self_overflow_3', cat: 'kesson', name: 'Монтаж самоизливной скважины с кессоном (до 3 м³/ч)', price: 45000.0, unit: 'усл.'},
      {code: 'work_self_overflow_10', cat: 'kesson', name: 'Монтаж самоизливной скважины с кессоном (от 3 до 10 м³/ч)', price: 75000.0, unit: 'усл.'},
      {code: 'work_self_overflow_30', cat: 'kesson', name: 'Монтаж самоизливной скважины с кессоном (от 10 до 30 м³/ч)', price: 100000.0, unit: 'усл.'},
      {code: 'work_dig_trench_50', cat: 'earth', name: 'Земляные работы (траншея глубиной до 50 см)', price: 650.0, unit: 'м.п.'},
      {code: 'work_dig_trench_100', cat: 'earth', name: 'Земляные работы (траншея глубиной до 100 см)', price: 800.0, unit: 'м.п.'},
      {code: 'work_dig_trench_150', cat: 'earth', name: 'Земляные работы (траншея глубиной до 150 см)', price: 1100.0, unit: 'м.п.'},
      {code: 'work_dig_trench_200', cat: 'earth', name: 'Земляные работы (траншея глубиной до 200 см)', price: 1600.0, unit: 'м.п.'},
      {code: 'work_dig_kesson_type2', cat: 'earth', name: 'Копка котлована под кессон Тип 2 (1.2 м)', price: 9000.0, unit: 'усл.'},
      {code: 'work_dig_kesson_type3', cat: 'earth', name: 'Копка котлована под кессон Тип 3 (1.2–2.0 м)', price: 12000.0, unit: 'усл.'},
      {code: 'work_dig_kesson_type4', cat: 'earth', name: 'Копка котлована под кессон Тип 4 (1.5–2.0 м)', price: 15000.0, unit: 'усл.'},
      {code: 'work_undermine_2m', cat: 'earth', name: 'Подкоп под фундаментом / препятствием (до 2 м)', price: 3000.0, unit: 'усл.'},
      {code: 'work_undermine_5m', cat: 'earth', name: 'Подкоп под фундаментом / препятствием (от 2 до 5 м)', price: 5000.0, unit: 'усл.'},
      {code: 'work_trench_under_stilts', cat: 'earth', name: 'Копка траншеи под домом на сваях (глубина до 1 м)', price: 2000.0, unit: 'м.п.'},
      {code: 'work_min_digger_shift', cat: 'earth', name: 'Минимальный выезд землекопа', price: 5000.0, unit: 'выход'},
      {code: 'work_formwork_mount', cat: 'earth', name: 'Монтаж опалубки в траншее / котловане', price: 10000.0, unit: 'усл.'},
      {code: 'work_jackhammer_rent', cat: 'earth', name: 'Аренда отбойного молотка (за 1 день)', price: 2000.0, unit: 'день'},
      {code: 'work_soil_move_20m', cat: 'earth', name: 'Перенос грунта по участку (до 20 м)', price: 2500.0, unit: 'м³'},
      {code: 'work_sand_move_20m', cat: 'earth', name: 'Перевозка песка по участку (до 20 м)', price: 1500.0, unit: 'м³'},
      {code: 'work_sand_move_50m', cat: 'earth', name: 'Перевозка песка по участку (от 20 до 50 м)', price: 2500.0, unit: 'м³'},
      {code: 'work_equip_carry_40m', cat: 'earth', name: 'Перенос оборудования по участку (от 20 до 40 м)', price: 2500.0, unit: 'усл.'},
      {code: 'work_boiler_mount', cat: 'plumbing', name: 'Монтаж водонагревателя (бойлера)', price: 3000.0, unit: 'шт.'},
      {code: 'work_boiler_bypass', cat: 'plumbing', name: 'Сборка байпаса водонагревателя', price: 1500.0, unit: 'шт.'},
      {code: 'work_water_point', cat: 'plumbing', name: 'Монтаж точки водоснабжения (ХВС / ГВС)', price: 750.0, unit: 'точка'},
      {code: 'work_pipe_water_lay', cat: 'plumbing', name: 'Укладка трубы водопровода внутри дома', price: 200.0, unit: 'м.п.'},
      {code: 'work_sewer_point_110', cat: 'plumbing', name: 'Монтаж точки канализации D=110 мм', price: 1500.0, unit: 'точка'},
      {code: 'work_sewer_point_50', cat: 'plumbing', name: 'Монтаж точки канализации D=50 мм', price: 1000.0, unit: 'точка'},
      {code: 'work_toilet_mount', cat: 'plumbing', name: 'Установка и подключение унитаза', price: 1500.0, unit: 'шт.'},
      {code: 'work_sink_mount', cat: 'plumbing', name: 'Установка и подключение раковины / мойки', price: 1500.0, unit: 'шт.'},
      {code: 'work_shower_cabin', cat: 'plumbing', name: 'Сборка душевой кабины (стандарт)', price: 7000.0, unit: 'шт.'},
      {code: 'work_wall_hole_50', cat: 'plumbing', name: 'Отверстие в стене диаметром до 50 мм', price: 2500.0, unit: 'шт.'},
      {code: 'work_wall_hole_110', cat: 'plumbing', name: 'Отверстие в стене диаметром 50–110 мм', price: 4000.0, unit: 'шт.'},
      {code: 'work_diamond_drilling', cat: 'plumbing', name: 'Алмазное бурение технологических отверстий', price: 15000.0, unit: 'усл.'}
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
      const isDelivery = document.getElementById('logisticsType').value === 'delivery';
      const pickupBox = document.getElementById('pickupBox');
      const deliveryBox = document.getElementById('deliveryBox');
      const matWrap = document.getElementById('materialsLogisticsWrapper');
      const custPhoneBox = document.getElementById('customerPhoneBox');
      const needsWorksAddress = includeWorks || currentOrderMode === 'works' || currentOrderMode === 'combined';
      if (custPhoneBox) {
        custPhoneBox.style.display = (currentOrderMode === 'works' || currentOrderMode === 'combined') ? 'block' : 'none';
      }

      if (currentOrderMode === 'combined') {
        if (matWrap) matWrap.style.display = 'block';
        if (pickupBox) pickupBox.style.display = isDelivery ? 'none' : 'block';
        if (deliveryBox) deliveryBox.style.display = 'block';
        const hint = document.getElementById('worksDistanceHint');
      const custPhoneBox = document.getElementById('customerPhoneBox');
      if (custPhoneBox) custPhoneBox.style.display = (mode === 'works' || mode === 'combined') ? 'block' : 'none';
        if (hint) hint.style.display = 'block';
        setTimeout(() => initOrRefreshDeliveryMap(), 120);
        refreshAllTotalsWithDelivery();
        return;
      }
      if (currentOrderMode === 'works') {
        if (matWrap) matWrap.style.display = 'none';
        if (deliveryBox) deliveryBox.style.display = 'block';
        setTimeout(() => initOrRefreshDeliveryMap(), 120);
        refreshAllTotalsWithDelivery();
        return;
      }
      if (pickupBox) pickupBox.style.display = isDelivery ? 'none' : 'block';
      const showDel = (isDelivery || needsWorksAddress);
      if (deliveryBox) deliveryBox.style.display = showDel ? 'block' : 'none';
      if (showDel) {
        setTimeout(() => initOrRefreshDeliveryMap(), 120);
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
      const delPrice = getActiveDeliveryPrice();
      const grand = goodsSum + worksSum + delPrice;
      if (combinedCard) combinedCard.style.display = 'block';
      const gEl = document.getElementById('combinedGrandTotal');
      if (gEl) {
        gEl.innerText = grand.toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';
      }
      const bEl = document.getElementById('combinedBreakdown');
      if (bEl) {
        let br = `Оборудование: ${goodsSum.toLocaleString('ru-RU', {minimumFractionDigits: 2})} ₽ · Работы: ${worksSum.toLocaleString('ru-RU', {minimumFractionDigits: 2})} ₽`;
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
        allowed = allKeys.filter(k => VFD_TANK_KEYS.has(k));
        if (!allowed.length) allowed = ['tank_8bw', 'tank_24'];
        if (!VFD_TANK_KEYS.has(prevVal) || !allowed.includes(prevVal)) prevVal = allowed.includes('tank_8bw') ? 'tank_8bw' : allowed[0];
      } else {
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

    /** Parses price snippets from option labels: "1 908,00 ₽", "8 749 ₽", etc. */
    function parseRublesFromUiText(raw) {
      if (raw == null || raw === '') return 0;
      let s = String(raw).trim().replace(/\u00a0/g, ' ');
      s = s.replace(/\s/g, '');
      s = s.replace(',', '.');
      s = s.replace(/[^\d.]/g, '');
      const n = parseFloat(s);
      return Number.isFinite(n) ? n : 0;
    }

    function calcWell(forceReset = false) {
      if (isUserEdited && !forceReset) {
         // Optionally warn user
      }
      isUserEdited = false;

      const rawDepth = parseFloat(document.getElementById('pump_depth')?.value || 40) || 0;
      const rawDist1 = parseFloat(document.getElementById('trench_distance')?.value || 15) || 0;
      const housesCount = parseInt(document.getElementById('houses_count')?.value || '1', 10);
      const rawDist2 = (housesCount === 2) ? (parseFloat(document.getElementById('trench_distance_2')?.value || 15) || 0) : 0;

      // 1. Правило округления (<= 15 м -> 15 м; > 15 м -> вверх кратно 5)
      const depth = roundLengthCustom(rawDepth);
      const dist1 = roundLengthCustom(rawDist1);
      const dist2 = (housesCount === 2) ? roundLengthCustom(rawDist2) : 0;
      const distance = dist1 + dist2;

      // Обновляем подсказки округления в UI
      const depthHint = document.getElementById('depth_round_hint');
      if (depthHint) depthHint.innerText = `С учётом округления: ${depth} м`;
      const dist1Hint = document.getElementById('dist1_round_hint');
      if (dist1Hint) dist1Hint.innerText = `С учётом округления: ${dist1} м`;
      const dist2Hint = document.getElementById('dist2_round_hint');
      if (dist2Hint) dist2Hint.innerText = `С учётом округления: ${dist2} м (суммарная трасса: ${distance} м)`;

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

      const totalPipePnd32 = depth + distance;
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
              name: 'Монтажный набор для греющего кабеля (обязательный комплект)',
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

    function ensureMandatoryHeatCableKit() {
      const hasHeatCable = currentItems.some(it => it.item_key === 'heat_cable' && it.qty > 0);
      if (hasHeatCable) {
        const housesCount = parseInt(document.getElementById('houses_count')?.value || '1', 10);
        let kitItem = currentItems.find(it => it.item_key === 'heat_cable_kit');
        if (!kitItem) {
          currentItems.push({
            item_key: 'heat_cable_kit',
            name: 'Монтажный набор для греющего кабеля (обязательный комплект)',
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
      currentItems[idx].qty = Math.max(0, (parseFloat(currentItems[idx].qty) || 0) + delta);
      if (currentItems[idx].qty === 0) {
        if (currentItems[idx].item_key === 'heat_cable_kit' && currentItems.some(it => it.item_key === 'heat_cable' && it.qty > 0)) {
          alert('«Монтажный набор для греющего кабеля» (1 400 ₽) является обязательным при наличии греющего кабеля в смете!');
          currentItems[idx].qty = 1;
          recalcAndRender();
          return;
        }
        if (confirm(`Удалить «${currentItems[idx].name}» из сметы?`)) {
          currentItems.splice(idx, 1);
        }
      }
      ensureMandatoryHeatCableKit();
      recalcAndRender();
    }

    function setItemQtyManual(idx, val) {
      if (!currentItems[idx]) return;
      isUserEdited = true;
      const parsed = parseFloat(val);
      currentItems[idx].qty = (!isNaN(parsed) && parsed >= 0) ? parsed : 0;
      ensureMandatoryHeatCableKit();
      recalcAndRender();
    }

    function removeItem(idx) {
      if (!currentItems[idx]) return;
      if (currentItems[idx].item_key === 'heat_cable_kit' && currentItems.some(it => it.item_key === 'heat_cable' && it.qty > 0)) {
        alert('«Монтажный набор для греющего кабеля» (1 400 ₽) обязательно входит в смету при выборе греющего кабеля!');
        return;
      }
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
      if (clearBtn) clearBtn.style.display = rawQ ? 'block' : 'none';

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
        "heat_cable_kit": { name: "Монтажный набор для греющего кабеля (обязательный комплект)", price: 1400.00, unit: "шт" },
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
      ensureMandatoryHeatCableKit();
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
              <div class="spec-unit-price">${it.price.toFixed(2)} ₽ / ${displayUnit}</div>
            </div>
            <button class="del-btn" title="Убрать" onclick="removeItem(${idx})">✖</button>
          </div>
          <div class="spec-controls-row">
            <div class="qty-ctrl">
              <button class="qty-btn" type="button" onclick="modifyItemQty(${idx}, -1)">−</button>
              <input class="qty-input" type="number" min="0" step="any" value="${qtyFormatted}" oninput="setItemQtyManual(${idx}, this.value)">
              <button class="qty-btn" type="button" onclick="modifyItemQty(${idx}, 1)">+</button>
              <span style="font-size:0.82rem; color:var(--hint); margin-left:4px;">${displayUnit}</span>
            </div>
            <div class="spec-subtotal">${itemSum.toFixed(2)} ₽</div>
          </div>
        </div>`;
      });
      html += '</div>';

      document.getElementById('spec-list').innerHTML = html;
      const matDel = (currentOrderMode === 'materials') ? getActiveDeliveryPrice() : 0;
      document.getElementById('kesson-total').innerText = (currentTotal + matDel).toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';
      const matNote = document.getElementById('materialsDeliveryNote');
      if (matNote) {
        if (matDel > 0 && deliveryQuote) {
          matNote.style.display = 'block';
          matNote.innerText = `Включая доставку по дорогам (${deliveryQuote.distance_km_billed} км): +${matDel.toLocaleString('ru-RU')} ₽`;
        } else {
          matNote.style.display = 'none';
        }
      }
      updateGrandTotal();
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
        const customerPhone = (document.getElementById('customerPhone')?.value || '').trim();

        let deliveryDetails = '';
        let deliveryType = '';
        let itemsToOrder = [];
        let worksItemsPayload = [];
        let totalAmount = 0;

        const wantGoods = includeGoods && currentOrderMode !== 'works';
        const wantWorks = includeWorks && currentOrderMode !== 'materials';

        if (!wantGoods && !wantWorks) {
          alert('Выберите раздел заказа: товары, работы или объединённый заказ.');
          return;
        }

        const goodsOk = wantGoods && hasSelectedGoods();
        const worksOk = wantWorks && hasSelectedWorks();
        if (!goodsOk && !worksOk) {
          alert('Добавьте позиции в смету: выберите оборудование/товары и/или монтажные работы.');
          return;
        }

        if (wantWorks) {
          const addr = document.getElementById('deliveryAddress').value.trim();
          if (!addr) {
            alert('Укажите адрес объекта для выезда бригады / доставки.');
            document.getElementById('deliveryAddress').focus();
            return;
          }
          const dTime = document.getElementById('deliveryTime').value.trim() || 'В согласованное время';
          const worksPart = `Объект: ${addr} | Время: ${dTime}`;
          worksItemsPayload = buildWorksItemsForPayload();
          if (wantGoods && goodsOk) {
            deliveryType = 'Комплексный заказ: оборудование + выезд бригады';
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
            deliveryDetails += ` | Доставка оборудования: ${addr} (${dTime})`;
          } else {
            const pTime = document.getElementById('pickupDateTime').value.trim() || 'Самовывоз со склада';
            deliveryDetails += ` | Оборудование: самовывоз (${pTime})`;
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
          alert('Пожалуйста, поставьте точку на карте или найдите адрес, чтобы рассчитать доставку по дорогам (3 000 ₽ + 55 ₽/км).');
          return;
        }
        const activeDelPrice = chargeDelivery ? getActiveDeliveryPrice() : 0;
        const finalTotalAmount = totalAmount + activeDelPrice;
        const cleanAddrText = document.getElementById('deliveryAddress').value.trim();

        const payload = {
          mode: currentOrderMode === 'works' ? 'works' : (currentOrderMode === 'combined' ? 'combined' : activeTab),
          include_goods: wantGoods && goodsOk,
          include_works: wantWorks && worksOk,
          works_items: worksItemsPayload,
          lang: lang,
          client_name: name,
          worker_name: name,
          company: company,
          phone: phone,
          customer_phone: wantWorks ? customerPhone : '',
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
          promo_code: (document.getElementById('orderPromoCodeInput')?.value || '').trim().toUpperCase(),
          use_wallet_rub: parseFloat(document.getElementById('useWalletBonusInput')?.value || '0') || 0,
          equip_type: equipEl ? equipEl.value : 'kesson_vfd',
          chosen_kesson: kessonEl ? kessonEl.value : 'kesson_m1',
          price_tier: document.getElementById('kesson_price_tier')?.value || 'dealer',
          chosen_tank: tankEl ? tankEl.value : 'tank_100vt',
          chosen_pump: pumpEl ? pumpEl.value : 'pump_none',
          houses_count: parseInt(document.getElementById('houses_count')?.value || '1', 10),
          depth: roundLengthCustom(document.getElementById('pump_depth')?.value || 40),
          distance: roundLengthCustom(document.getElementById('trench_distance')?.value || 15),
          distances: (parseInt(document.getElementById('houses_count')?.value || '1', 10) === 2)
            ? [roundLengthCustom(document.getElementById('trench_distance')?.value || 15), roundLengthCustom(document.getElementById('trench_distance_2')?.value || 15)]
            : [roundLengthCustom(document.getElementById('trench_distance')?.value || 15)],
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
          
          const receipt = document.getElementById('receipt-modal');
          receipt.style.display = 'block';
          document.getElementById('receipt-id').innerText = 'Заказ #' + resp.order_id;
          const qrBox = document.getElementById('receiptQrBox');
          const qrImg = document.getElementById('receiptQrImg');
          if (qrBox && qrImg && resp.order_id) {
            qrImg.src = `/api/orders/${encodeURIComponent(resp.order_id)}/qr.svg`;
            qrBox.style.display = 'block';
          }
          document.getElementById('receipt-total').innerText = (resp.total || totalAmount).toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';

          let detHtml = `<p><b>👤 Контактное лицо:</b> ${name}</p><p><b>🆔 Telegram ID:</b> <code>${tgUserId || 'Не определен'}</code></p><p><b>📞 Телефон для связи:</b> ${phone}</p>`;
          if (wantWorks && customerPhone) detHtml += `<p><b>📱 Телефон заказчика (на объекте):</b> ${customerPhone}</p>`;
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

          // Сохраняем профиль и сам заказ локально, чтобы история работала мгновенно и офлайн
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

    async function openOrderHistory(fromFilterBtn = false) {
      document.getElementById('receipt-modal').style.display = 'none';
      document.getElementById('containerMaterials').style.display = 'none';
      document.getElementById('containerWorks').style.display = 'none';
      document.getElementById('cardLogistics').style.display = 'none';
      document.querySelector('.highlight-card:not(#cardLogistics)').style.display = 'none';
      document.getElementById('btnSubmit').style.display = 'none';

      const historyModal = document.getElementById('history-modal');
      historyModal.style.display = 'block';

      const listContainer = document.getElementById('history-list-box');
      listContainer.innerHTML = '<p style="text-align:center; color:#94a3b8; font-size:13px;">⏳ Загрузка ваших заказов...</p>';

      const curLang = document.getElementById('langSelect').value || 'ru';
      let serverOrders = [];
      let localOrders = [];
      try {
        localOrders = JSON.parse(localStorage.getItem('mishka_orders_history') || '[]');
      } catch (e) {
        localOrders = [];
      }

      const tgApp = window.Telegram ? window.Telegram.WebApp : null;
      const uid = getCurrentTelegramUserId() || 0;
      const initDataStr = (tgApp && tgApp.initData) ? tgApp.initData : '';

      const filterInput = document.getElementById('historyPhoneFilterInput');
      const phoneEl = document.getElementById('contactPhone');
      let savedPhone = '';
      try {
        const sc = JSON.parse(localStorage.getItem('mishka_saved_contact') || '{}');
        savedPhone = sc.phone || '';
      } catch (e) {}

      let phone = '';
      if (fromFilterBtn && filterInput) {
        phone = filterInput.value.trim();
      } else {
        phone = (filterInput && filterInput.value.trim()) || (phoneEl && phoneEl.value.trim()) || savedPhone;
        if (filterInput && phone && !filterInput.value) filterInput.value = phone;
      }

      const linkedEmails = (window.USER_LINKED_IDENTITIES && window.USER_LINKED_IDENTITIES.emails) || [];
      const email = linkedEmails[0] || '';

      try {
        const qs = new URLSearchParams({
          user_id: String(uid),
          phone: phone,
          email: email,
          init_data: initDataStr
        });
        const res = await fetch(`/api/user_orders?${qs.toString()}`);
        if (res.ok) {
          const srvData = await res.json();
          if (srvData.resolved_user_id) {
            try { localStorage.setItem('mishka_last_tg_uid', String(srvData.resolved_user_id)); } catch (e) {}
          }
          if (Array.isArray(srvData.orders)) {
            serverOrders = srvData.orders;
          }
        }
      } catch (err) {
        console.log('Сервер заказов недоступен, читаем из памяти устройства...');
      }

      // Объединяем серверные заказы (актуальные статусы) и локально сохранённые заказы без дублей
      const seenIds = new Set();
      let orders = [];
      serverOrders.forEach(o => {
        const idStr = String(o.order_id);
        if (!seenIds.has(idStr)) {
          seenIds.add(idStr);
          orders.push(o);
        }
      });
      if (!fromFilterBtn) {
        localOrders.forEach(o => {
          const idStr = String(o.order_id);
          if (!seenIds.has(idStr)) {
            seenIds.add(idStr);
            orders.push(o);
          }
        });
      }
      if (serverOrders.length > 0) {
        try {
          localStorage.setItem('mishka_orders_history', JSON.stringify(orders.slice(0, 50)));
        } catch (e) {}
      }

      if (orders.length === 0) {
        listContainer.innerHTML = '<p style="text-align:center; color:#94a3b8; font-size:13px; padding:20px 0;">У вас пока нет оформленных заказов.<br>Соберите свою первую смету!</p>';
        return;
      }

      let html = '';
      orders.forEach((ord, idx) => {
        const isCombined = ord.is_combined || (ord.has_goods && ord.has_works);
        const isWorksOnly = (ord.is_works || ord.mode === 'works') && !ord.has_goods;
        const typeLabel = isCombined
          ? '📦+🛠 Товары и работы'
          : (isWorksOnly ? '🔨 Монтажные работы' : '📦 Оборудование и материалы');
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
          statusText = isCombined ? 'Готов' : (isWorksOnly ? 'Согласован' : 'Собран');
          statusBg = '#22c55e'; 
        } else {
          statusText = isWorksOnly ? 'На согласовании' : 'В сборке';
          statusBg = isWorksOnly ? '#d97706' : '#2563eb'; 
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
          <div style="display:flex; justify-content:space-between; align-items:center; font-size:13px; font-weight:700; gap:8px;">
            <span style="color:#4ade80;">Сумма: ${totalFormatted} ₽</span>
            <div style="display:flex; gap:5px;">
              <button type="button" onclick="toggleHistoryOrderQr('${ord.order_id}')" style="background:#0f766e; border:1px solid #14b8a6; color:#99f6e4; border-radius:7px; padding:5px 9px; font-size:0.75rem; font-weight:700; cursor:pointer;">📲 QR</button>
              <button type="button" onclick="repeatOrderFromHistory(${idx})" style="background:#1e3a8a; border:1px solid #3b82f6; color:#93c5fd; border-radius:7px; padding:5px 10px; font-size:0.75rem; font-weight:700; cursor:pointer;">🔄 Повторить</button>
            </div>
          </div>
          <div id="hist_qr_${ord.order_id}" style="display:none; text-align:center; background:#fff; border-radius:8px; padding:8px; margin-top:8px;">
            <img src="/api/orders/${encodeURIComponent(ord.order_id)}/qr.svg" alt="QR" style="width:140px; height:140px; display:block; margin:0 auto;">
            <div style="color:#0f172a; font-size:0.7rem; font-weight:700; margin-top:4px;">Заказ #${ord.order_id} — для выдачи на складе</div>
          </div>
        </div>`;
      });

      window._LAST_LOADED_ORDERS = orders;
      listContainer.innerHTML = html;
    }

    function closeOrderHistory() {
      document.getElementById('history-modal').style.display = 'none';
      document.getElementById('cardLogistics').style.display = 'block';
      document.querySelector('.highlight-card:not(#cardLogistics)').style.display = 'block';
      document.getElementById('btnSubmit').style.display = 'block';
      switchOrderMode(currentOrderMode);
    }

    function resetOrder() {
      document.getElementById('receipt-modal').style.display = 'none';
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

      if (mode === 'materials') {
        if (contMat) contMat.style.display = 'block';
        if (contWorks) contWorks.style.display = 'none';
        if (matLogWrapper) matLogWrapper.style.display = 'block';
        if (tLog) tLog.innerText = '🚚 Получение заказа';
        if (lDelv) lDelv.innerText = 'Точный адрес доставки (МО / район / дом):';
        if (lTime) lTime.innerText = 'Желаемое время доставки:';
        if (hint) hint.style.display = 'none';
        toggleLogisticsFields();
        calcWell(true);
      } else if (mode === 'works') {
        if (contMat) contMat.style.display = 'none';
        if (contWorks) contWorks.style.display = 'block';
        if (matLogWrapper) matLogWrapper.style.display = 'none';
        if (tLog) tLog.innerText = '📍 Адрес проведения монтажных работ';
        if (lDelv) lDelv.innerText = 'Точный адрес проведения работ (МО / район / дом):';
        if (lTime) lTime.innerText = 'Желаемая дата и время выезда бригады:';
        if (hint) hint.style.display = 'block';
        const delBox = document.getElementById('deliveryBox');
        if (delBox) delBox.style.display = 'block';
        renderWorksList();
        setTimeout(() => initOrRefreshDeliveryMap(), 120);
      } else {
        if (contMat) contMat.style.display = 'block';
        if (contWorks) contWorks.style.display = 'block';
        if (matLogWrapper) matLogWrapper.style.display = 'block';
        if (tLog) tLog.innerText = '📦+🛠 Товары и монтажные работы';
        if (lDelv) lDelv.innerText = 'Адрес объекта (работы и доставка при необходимости):';
        if (lTime) lTime.innerText = 'Дата и время выезда бригады / доставки:';
        if (hint) hint.style.display = 'block';
        toggleLogisticsFields();
        calcWell(true);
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
        <div style="padding:10px 4px; border-bottom:1px solid rgba(255,255,255,0.06); display:flex; justify-content:space-between; align-items:center; gap:8px;">
          <input type="checkbox" style="width:20px; height:20px; margin-bottom:0;" ${isChecked} onchange="toggleWorkCheck('${w.code}', this.checked)">
          <div style="flex:1;">
            <div style="font-size:0.86rem; font-weight:600; color:#fff; line-height:1.3;">${displayName}</div>
            <div style="font-size:0.78rem; color:#94a3b8; margin-top:2px;">${w.price.toLocaleString('ru-RU')} ₽ / ${w.unit}</div>
          </div>
          <div class="qty-ctrl">
            <button class="qty-btn" type="button" onclick="modifyWorkQty('${w.code}', -1)">−</button>
            <input class="qty-input" type="number" min="0" value="${qty}" oninput="setWorkQtyManual('${w.code}', this.value)">
            <button class="qty-btn" type="button" onclick="modifyWorkQty('${w.code}', 1)">+</button>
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
      const worksDel = (currentOrderMode === 'works') ? getActiveDeliveryPrice() : 0;
      const el = document.getElementById('worksTotalSum');
      if (el) el.innerText = (sum + worksDel).toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';
      const wNote = document.getElementById('worksDeliveryNote');
      if (wNote) {
        if (worksDel > 0 && deliveryQuote) {
          wNote.style.display = 'block';
          wNote.innerText = `Включая выезд бригады по дорогам (${deliveryQuote.distance_km_billed} км): +${worksDel.toLocaleString('ru-RU')} ₽`;
        } else {
          wNote.style.display = 'none';
        }
      }
      updateGrandTotal();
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
        receiptSub: "Менеджеры завода «МИШКА» уже получили наряд в работу.",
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
          const parts = opt.text.split(' — ');
          const nm = opt.getAttribute('data-name') || parts[0] || opt.text;
          const attrPr = parseFloat(opt.getAttribute('data-price') || '');
          const pr = Number.isFinite(attrPr) && attrPr > 0
            ? attrPr
            : (parts[1] ? parseRublesFromUiText(parts[1]) : (DEFAULT_TANK_CATALOG[opt.value]?.price || 0));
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
          const idNum = parseInt(tgApp.initDataUnsafe.user.id, 10);
          if (idNum) {
            try { localStorage.setItem('mishka_last_tg_uid', String(idNum)); } catch (e) {}
            return idNum;
          }
        }
        if (tgApp && tgApp.initData) {
          const p = new URLSearchParams(tgApp.initData);
          const uRaw = p.get('user');
          if (uRaw) {
            const uObj = JSON.parse(uRaw);
            if (uObj && uObj.id) {
              const idNum = parseInt(uObj.id, 10);
              if (idNum) {
                try { localStorage.setItem('mishka_last_tg_uid', String(idNum)); } catch (e) {}
                return idNum;
              }
            }
          }
        }
      } catch (e) {}
      const urlParams = new URLSearchParams(window.location.search);
      if (urlParams.get('uid')) return parseInt(urlParams.get('uid'), 10);
      const savedDebugId = sessionStorage.getItem('mishka_owner_id');
      if (savedDebugId) return parseInt(savedDebugId, 10);
      try {
        const cachedUid = localStorage.getItem('mishka_last_tg_uid');
        if (cachedUid && /^\d+$/.test(cachedUid)) return parseInt(cachedUid, 10);
      } catch (e) {}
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

    function confirmSecretDebugAuth() {
      const inp = document.getElementById('secretDebugAdminIdInput');
      const enteredId = inp ? parseInt(inp.value.trim(), 10) : 0;
      if (enteredId === OWNER_ADMIN_ID) {
        window.FORCED_OWNER_ID = OWNER_ADMIN_ID;
        sessionStorage.setItem('mishka_owner_id', String(OWNER_ADMIN_ID));
        document.getElementById('secretDebugAuthBox').style.display = 'none';
        document.getElementById('ownerAdminTopBar').style.display = 'block';
        openOwnerAdminPanel();
      } else {
        alert('Неверный ID! Доступ разрешён только для администратора 551209811.');
      }
    }

    function getEffectiveAdminId() {
      return window.FORCED_OWNER_ID || getCurrentTelegramUserId();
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

      renderAdminPricesEditor();
      onAdmNewTargetChange();
      renderAdminSchemeEditor();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    function closeOwnerAdminPanel() {
      document.getElementById('ownerAdminModal').style.display = 'none';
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

    function switchAdminSubTab(sub) {
      ['prices', 'discounts', 'add', 'schemes', 'stock', 'dispatch', 'margin', 'backup'].forEach(k => {
        const btn = document.getElementById('admTabBtn_' + k);
        const sec = document.getElementById('admSec_' + k);
        if (btn) btn.classList.toggle('active', k === sub);
        if (sec) sec.style.display = (k === sub) ? 'block' : 'none';
      });
      if (sub === 'prices') renderAdminPricesEditor();
      if (sub === 'discounts') renderAdminDiscountsList();
      if (sub === 'schemes') renderAdminSchemeEditor();
      if (sub === 'stock') {
        loadAdminStockList();
        loadAdminRetentionStats();
      }
      if (sub === 'dispatch') loadAdminDispatchBoard();
      if (sub === 'margin') {
        loadAdminMarginReport();
        loadAdminReferralsList();
      }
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
        if (currentOrderMode === 'works') renderWorksList();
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

      // 1. Мгновенная загрузка из LTE-кэша localStorage (0 мс на слабом интернете)
      let cachedEntry = null;
      try {
        const rawCache = localStorage.getItem('mishka_lte_config_cache_v1');
        if (rawCache) {
          cachedEntry = JSON.parse(rawCache);
          if (cachedEntry && cachedEntry.config) {
            if (cachedEntry.stock_map) window.SERVER_STOCK_MAP = cachedEntry.stock_map;
            syncDOMFromServerConfig(cachedEntry.config);
          }
        }
      } catch (cacheErr) {}

      const cachedVer = (cachedEntry && cachedEntry.catalog_version) ? cachedEntry.catalog_version : 0;
      try {
        const res = await fetch(`/api/config?user_id=${uid}&version=${cachedVer}`);
        if (res.ok) {
          const data = await res.json();
          if (data.is_owner || uid === OWNER_ADMIN_ID) {
            const topBar = document.getElementById('ownerAdminTopBar');
            if (topBar) topBar.style.display = 'block';
          }
          if (data.personal_modifier !== undefined) {
            window.USER_PERSONAL_MODIFIER = parseFloat(data.personal_modifier) || 0;
          }
          if (data.stock_map) {
            window.SERVER_STOCK_MAP = data.stock_map;
          }
          if (data.linked) {
            window.USER_LINKED_IDENTITIES = data.linked;
            const emList = data.linked.emails || [];
            const lbl = document.getElementById('linkAccountStatusLabel');
            if (lbl && emList.length > 0) {
              lbl.innerHTML = `✅ Привязан: <span style="color:#4ade80;">${emList[0]}</span>`;
            }
          }
          if (!data.not_modified && data.config) {
            syncDOMFromServerConfig(data.config);
            try {
              localStorage.setItem('mishka_lte_config_cache_v1', JSON.stringify({
                catalog_version: data.catalog_version || 1,
                stock_map: data.stock_map || {},
                config: data.config,
                cached_at: Date.now(),
              }));
            } catch (e2) {}
          }
          const urlParams = new URLSearchParams(window.location.search);
          if (urlParams.get('admin') === '1' && (data.is_owner || uid === OWNER_ADMIN_ID)) {
            openOwnerAdminPanel();
          }
        }
      } catch (e) {
        console.log('Работаем в автономном LTE-режиме из кэша:', e);
      }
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
      if (!targetTgId) {
        alert('Введите Telegram ID, Email или телефон клиента!');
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

    function applyServicesConfig() {
      syncExtraCatalogMasterFromSelect();
      if (!window.SERVER_CONFIG) window.SERVER_CONFIG = buildDefaultConfigFromDOM();
      rebuildTankSelectForEquipType(document.getElementById('equip_type')?.value || 'kesson_vfd');
      calcWell(true);
      loadServerConfigAndInit();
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

    function isDeliveryFeeActive() {
      if (currentOrderMode === 'works' || currentOrderMode === 'combined') return true;
      const logSel = document.getElementById('logisticsType');
      return logSel && logSel.value === 'delivery';
    }

    function getActiveDeliveryPrice() {
      if (!isDeliveryFeeActive() || !deliveryQuote) return 0;
      const p = parseFloat(deliveryQuote.delivery_price || 0);
      return Number.isFinite(p) && p > 0 ? p : 0;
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
      const wSum = getWorksSubtotal();
      const wTot = document.getElementById('worksTotalSum');
      if (wTot) {
        wTot.innerText = (wSum + worksDel).toLocaleString('ru-RU', {minimumFractionDigits: 2}) + ' ₽';
      }
      const wNote = document.getElementById('worksDeliveryNote');
      if (wNote) {
        if (worksDel > 0 && deliveryQuote) {
          wNote.style.display = 'block';
          wNote.innerText = `Включая выезд бригады по дорогам (${deliveryQuote.distance_km_billed} км): +${worksDel.toLocaleString('ru-RU')} ₽`;
        } else {
          wNote.style.display = 'none';
        }
      }
      updateGrandTotal();
    }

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

    // === ЗАПУСК ПРИЛОЖЕНИЯ С УЧЕТОМ НАСТРОЕК ===
    applyServicesConfig();
    
    if (currentOrderMode === 'works') {
      renderWorksList();
    }
  
    // =========================================================================
    // РАСШИРЕНИЯ: УМНЫЕ ПОДСКАЗКИ, СРАВНЕНИЕ 3 СХЕМ, PDF-КП, ЧЕРНОВИКИ, EXCEL
    // =========================================================================
    function updateKessonStockBadge() {
      const badge = document.getElementById('kessonStockBadge');
      const kSel = document.getElementById('chosen_kesson');
      if (!badge || !kSel || !window.SERVER_STOCK_MAP) return;
      const st = window.SERVER_STOCK_MAP[kSel.value];
      if (!st || !st.tracked) {
        badge.style.display = 'none';
        return;
      }
      const avail = parseFloat(st.available_qty || 0);
      const resv = parseFloat(st.reserved_qty || 0);
      badge.style.display = 'block';
      if (avail > 0) {
        badge.style.background = 'rgba(34, 197, 94, 0.14)';
        badge.style.border = '1px solid rgba(34, 197, 94, 0.35)';
        badge.style.color = '#86efac';
        badge.innerHTML = `📦 На складе МИШКА: <b>${avail} шт.</b>` + (resv > 0 ? ` (в резерве: ${resv} шт.)` : '');
      } else {
        badge.style.background = 'rgba(245, 158, 11, 0.14)';
        badge.style.border = '1px solid rgba(245, 158, 11, 0.35)';
        badge.style.color = '#fde68a';
        badge.innerHTML = `⏳ Под заказ / изготовление (свободный остаток: 0 шт.)`;
      }
    }

    let _abandonedTrackTimer = null;
    function scheduleAbandonedCartPing() {
      if (_abandonedTrackTimer) clearTimeout(_abandonedTrackTimer);
      _abandonedTrackTimer = setTimeout(() => {
        const uid = getCurrentTelegramUserId();
        const phone = document.getElementById('contactPhone')?.value || '';
        const linkedEmails = (window.USER_LINKED_IDENTITIES && window.USER_LINKED_IDENTITIES.emails) || [];
        const email = linkedEmails[0] || '';
        if ((!uid || uid === 0) && !phone && !email) return;
        fetch('/api/calculate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            user_id: uid,
            email: email,
            phone: phone,
            client_name: document.getElementById('contactName')?.value || '',
            equip_type: document.getElementById('equip_type')?.value || 'kesson_vfd',
            chosen_kesson: document.getElementById('chosen_kesson')?.value || 'kesson_m1',
            chosen_tank: document.getElementById('chosen_tank')?.value || 'tank_100vt',
            chosen_pump: document.getElementById('chosen_pump')?.value || 'pump_none',
            depth: parseFloat(document.getElementById('pump_depth')?.value || 40) || 40,
            distance: parseFloat(document.getElementById('trench_distance')?.value || 15) || 15,
            track_abandoned: true,
          }),
        }).catch(() => {});
      }, 4000);
    }

    function runWellSmartChecks() {
      try { updateKessonStockBadge(); } catch(e) {}
      try { scheduleAbandonedCartPing(); } catch(e) {}
      const box = document.getElementById('wellSmartHints');
      if (!box) return;
      const warnings = [];
      const depth = parseFloat(document.getElementById('pump_depth')?.value || 40) || 0;
      const d1 = parseFloat(document.getElementById('trench_distance')?.value || 15) || 0;
      const houses = parseInt(document.getElementById('houses_count')?.value || '1', 10);
      const d2 = houses === 2 ? (parseFloat(document.getElementById('trench_distance_2')?.value || 15) || 0) : 0;
      const totalDist = d1 + d2;
      const equip = document.getElementById('equip_type')?.value || 'kesson_vfd';
      const pumpSel = document.getElementById('chosen_pump');
      const tankSel = document.getElementById('chosen_tank');

      if (pumpSel && pumpSel.value && pumpSel.value !== 'pump_none') {
        const optText = pumpSel.options[pumpSel.selectedIndex]?.text || '';
        const headMatch = optText.match(/[НH]\s*[-=]?\s*(\d+)\s*м/i);
        if (headMatch) {
          const pumpHead = parseInt(headMatch[1], 10);
          const reqHead = Math.round(depth + (totalDist / 10) + 35);
          if (pumpHead < reqHead) {
            warnings.push(`⚠️ <b>Проверка напора насоса:</b> для глубины ${depth} м и трассы ${totalDist} м требуется напор от <b>${reqHead} м</b>, а у выбранного насоса максимальный напор <b>${pumpHead} м</b>. Рекомендуем выбрать модель мощнее.`);
          }
        }
      }

      if (equip === 'kesson_vfd' && tankSel) {
        const tv = tankSel.value || '';
        if (tv.includes('100') || tv.includes('150') || tv.includes('200') || tv.includes('300')) {
          warnings.push(`💡 <b>Совет по ЧРП:</b> для системы с частотным преобразователем большой гидробак не обязателен — достаточно компактного бака на 8–24 л (экономия места и бюджета).`);
        }
      }

      if (warnings.length === 0) {
        box.style.display = 'none';
        box.innerHTML = '';
      } else {
        box.style.display = 'block';
        box.style.background = 'rgba(245, 158, 11, 0.14)';
        box.style.border = '1px solid rgba(245, 158, 11, 0.45)';
        box.style.color = '#fde68a';
        box.innerHTML = warnings.join('<br style="margin-bottom:4px;">');
      }
    }

    async function toggleCompareThreeSchemes() {
      const box = document.getElementById('compareThreeSchemesBox');
      if (!box) return;
      if (box.style.display === 'block') {
        box.style.display = 'none';
        return;
      }
      box.style.display = 'block';
      box.innerHTML = '<div style="text-align:center; color:#94a3b8; font-size:0.78rem;">⏳ Считаем 3 варианта по актуальному прайсу...</div>';

      const basePayload = {
        user_id: getCurrentTelegramUserId(),
        depth: parseFloat(document.getElementById('pump_depth')?.value || 40) || 40,
        distance: parseFloat(document.getElementById('trench_distance')?.value || 15) || 15,
        distance_2: parseFloat(document.getElementById('trench_distance_2')?.value || 15) || 15,
        houses_count: parseInt(document.getElementById('houses_count')?.value || '1', 10),
        chosen_kesson: document.getElementById('chosen_kesson')?.value || 'kesson_m1',
        price_tier: document.getElementById('kesson_price_tier')?.value || 'dealer',
        chosen_tank: document.getElementById('chosen_tank')?.value || 'tank_100vt',
        chosen_pump: document.getElementById('chosen_pump')?.value || 'pump_none',
        include_heat_cable: document.getElementById('include_heat_cable')?.checked || false,
        heat_cable_length: parseFloat(document.getElementById('heat_cable_length')?.value || 3) || 3,
      };

      const variants = [
        { key: 'adapter', title: 'Адаптер TIM', desc: 'Оборудование в тёплом доме', tank: 'tank_100vt' },
        { key: 'kesson_ga', title: 'Кессон + ГА', desc: 'Классика с реле давления', tank: 'tank_100vt' },
        { key: 'kesson_vfd', title: 'Кессон + ЧП', desc: 'Постоянное давление без скачков', tank: 'tank_8bw' },
      ];

      try {
        const results = await Promise.all(variants.map(async v => {
          const r = await fetch('/api/calculate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ...basePayload, equip_type: v.key, chosen_tank: v.tank }),
          });
          const d = await r.json();
          return { ...v, total: d.total || 0 };
        }));

        box.innerHTML = `<div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:6px;">` +
          results.map(r => `
            <div onclick="document.getElementById('equip_type').value='${r.key}'; calcWell(); document.getElementById('compareThreeSchemesBox').style.display='none';"
                 style="background:#17212b; border:1px solid rgba(56,189,248,0.3); border-radius:8px; padding:8px 6px; text-align:center; cursor:pointer;">
              <div style="font-weight:800; color:#38bdf8; font-size:0.78rem;">${r.title}</div>
              <div style="font-size:0.68rem; color:#94a3b8; margin:3px 0;">${r.desc}</div>
              <div style="font-weight:800; color:#4ade80; font-size:0.82rem; margin-top:4px;">${Math.round(r.total).toLocaleString('ru-RU')} ₽</div>
              <div style="font-size:0.66rem; color:#93c5fd; margin-top:3px;">Выбрать ➔</div>
            </div>
          `).join('') + `</div>`;
      } catch (err) {
        box.innerHTML = `<div style="color:#fca5a5; font-size:0.76rem;">Ошибка расчёта сравнения: ${err.message}</div>`;
      }
    }

    function toggleClientPdfModal(forceState) {
      const m = document.getElementById('clientPdfModal');
      if (!m) return;
      const show = (typeof forceState === 'boolean') ? forceState : (m.style.display === 'none');
      m.style.display = show ? 'block' : 'none';
      if (show) {
        const comp = document.getElementById('contactCompany')?.value || '';
        if (comp && !document.getElementById('pdfInstallerCompany').value) {
          document.getElementById('pdfInstallerCompany').value = comp;
        }
      }
    }

    async function downloadCommercialProposalPdf() {
      const items = (typeof currentItems !== 'undefined' && Array.isArray(currentItems)) ? currentItems : [];
      if (!items.length) {
        alert('Смета пуста! Выберите оборудование или работы перед формированием КП.');
        return;
      }
      const payload = {
        items: items,
        project_title: document.getElementById('pdfProjectTitle')?.value || 'Обустройство скважины под ключ',
        client_name: document.getElementById('pdfClientName')?.value || 'Заказчик',
        installer_company: document.getElementById('pdfInstallerCompany')?.value || document.getElementById('contactCompany')?.value || 'ПК «МИШКА»',
        installer_name: document.getElementById('contactName')?.value || '',
        installer_phone: document.getElementById('contactPhone')?.value || '',
        margin_mode: document.getElementById('pdfMarginMode')?.value || 'none',
        margin_value: parseFloat(document.getElementById('pdfMarginValue')?.value || '0') || 0,
      };
      try {
        const res = await fetch('/api/quote/pdf', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          alert(err.message || 'Ошибка генерации PDF');
          return;
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'KP_Mishka.pdf';
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      } catch (e) {
        alert('Ошибка скачивания PDF: ' + e.message);
      }
    }

    function toggleClientDraftsModal(forceState) {
      const m = document.getElementById('clientDraftsModal');
      if (!m) return;
      const show = (typeof forceState === 'boolean') ? forceState : (m.style.display === 'none');
      m.style.display = show ? 'block' : 'none';
      if (show) loadClientDraftsList();
    }

    async function loadClientDraftsList() {
      const box = document.getElementById('clientDraftsListBox');
      if (!box) return;
      const uid = getCurrentTelegramUserId();
      const phone = document.getElementById('contactPhone')?.value || '';
      try {
        const res = await fetch(`/api/drafts?user_id=${uid}&phone=${encodeURIComponent(phone)}`);
        const data = await res.json();
        const drafts = data.drafts || [];
        if (!drafts.length) {
          box.innerHTML = '<div style="padding:6px 0; color:#94a3b8;">У вас пока нет сохранённых черновиков.</div>';
          return;
        }
        window._CLIENT_DRAFTS_CACHE = drafts;
        box.innerHTML = drafts.map((d, idx) => `
          <div style="display:flex; justify-content:space-between; align-items:center; background:#0f172a; border:1px solid rgba(255,255,255,0.08); border-radius:8px; padding:7px 9px; margin-bottom:5px;">
            <div>
              <div style="font-weight:700; color:#f8fafc;">${d.title}</div>
              <div style="font-size:0.7rem; color:#94a3b8;">${d.updated_at} • ${(d.total_sum || 0).toLocaleString('ru-RU')} ₽</div>
            </div>
            <div style="display:flex; gap:5px;">
              <button type="button" onclick="applyClientDraft(${idx})" style="background:#16a34a; border:none; color:#fff; border-radius:6px; padding:5px 8px; font-weight:700; font-size:0.72rem; cursor:pointer;">Открыть</button>
              <button type="button" onclick="deleteClientDraftItem('${d.draft_id}')" style="background:#7f1d1d; border:none; color:#fecaca; border-radius:6px; padding:5px 7px; font-size:0.72rem; cursor:pointer;">✕</button>
            </div>
          </div>
        `).join('');
      } catch (e) {
        box.innerHTML = '<div style="color:#fca5a5;">Не удалось загрузить черновики.</div>';
      }
    }

    async function saveCurrentEstimateDraft() {
      const items = (typeof currentItems !== 'undefined' && Array.isArray(currentItems)) ? currentItems : [];
      const total = items.reduce((acc, it) => acc + (parseFloat(it.price || 0) * parseFloat(it.qty || 1)), 0);
      const state = {
        equip_type: document.getElementById('equip_type')?.value,
        chosen_kesson: document.getElementById('chosen_kesson')?.value,
        kesson_price_tier: document.getElementById('kesson_price_tier')?.value,
        chosen_tank: document.getElementById('chosen_tank')?.value,
        chosen_pump: document.getElementById('chosen_pump')?.value,
        pump_depth: document.getElementById('pump_depth')?.value,
        trench_distance: document.getElementById('trench_distance')?.value,
        trench_distance_2: document.getElementById('trench_distance_2')?.value,
        houses_count: document.getElementById('houses_count')?.value,
        include_heat_cable: document.getElementById('include_heat_cable')?.checked,
        heat_cable_length: document.getElementById('heat_cable_length')?.value,
        items: items,
      };
      const title = (document.getElementById('draftTitleInput')?.value || '').trim();
      await fetch('/api/drafts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: getCurrentTelegramUserId(),
          phone: document.getElementById('contactPhone')?.value || '',
          title: title,
          total_sum: total,
          items_count: items.length,
          state: state,
        }),
      });
      document.getElementById('draftTitleInput').value = '';
      loadClientDraftsList();
    }

    function applyClientDraft(idx) {
      const d = (window._CLIENT_DRAFTS_CACHE || [])[idx];
      if (!d || !d.state) return;
      const st = d.state;
      ['equip_type', 'chosen_kesson', 'kesson_price_tier', 'chosen_tank', 'chosen_pump', 'pump_depth', 'trench_distance', 'trench_distance_2', 'houses_count', 'heat_cable_length'].forEach(id => {
        const el = document.getElementById(id);
        if (el && st[id] !== undefined && st[id] !== null) el.value = st[id];
      });
      const hc = document.getElementById('include_heat_cable');
      if (hc && st.include_heat_cable !== undefined) hc.checked = !!st.include_heat_cable;
      calcWell(true);
      toggleClientDraftsModal(false);
    }

    async function deleteClientDraftItem(draftId) {
      await fetch(`/api/drafts/${encodeURIComponent(draftId)}`, { method: 'DELETE' });
      loadClientDraftsList();
    }

    function repeatOrderFromHistory(idx) {
      const ord = (window._LAST_LOADED_ORDERS || [])[idx];
      if (!ord || !Array.isArray(ord.items) || !ord.items.length) return;
      if (typeof currentItems !== 'undefined') {
        currentItems = ord.items.map(it => ({ ...it }));
        if (typeof recalcAndRender === 'function') recalcAndRender();
      }
      closeOrderHistory();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    function downloadAdminExcelTemplate() {
      const uid = getEffectiveAdminId();
      window.open(`/api/admin/catalog/export.xlsx?user_id=${uid}`, '_blank');
    }

    function downloadAdminExcelAnalytics() {
      const uid = getEffectiveAdminId();
      window.open(`/api/admin/analytics/export.xlsx?user_id=${uid}`, '_blank');
    }

    async function previewAdminExcelUpload(inputEl) {
      const file = inputEl.files && inputEl.files[0];
      if (!file) return;
      const uid = getEffectiveAdminId();
      const box = document.getElementById('admExcelPreviewBox');
      box.style.display = 'block';
      box.innerHTML = '⏳ Проверяем Excel-файл...';

      const fd = new FormData();
      fd.append('file', file);
      fd.append('user_id', String(uid));

      try {
        const res = await fetch('/api/admin/catalog/import/preview', { method: 'POST', body: fd });
        const data = await res.json();
        if (data.status !== 'ok') {
          const errs = (data.errors || []).map(e => `<li>${e}</li>`).join('');
          box.innerHTML = `<div style="color:#fca5a5; font-weight:700;">⚠️ ${data.message || 'Ошибка файла'}</div><ul style="margin:4px 0 0 16px; color:#fecaca;">${errs}</ul>`;
          return;
        }
        const st = data.stats;
        const warns = (data.warnings || []).map(w => `<div style="color:#fde047;">⚠️ ${w}</div>`).join('');
        const diffs = (data.changes_preview || []).slice(0, 10).map(c =>
          `<div>• [${c.sheet}] ${c.name}: ${c.action === 'Цена' ? `${c.old_price} → <b>${c.new_price} ₽</b>` : c.action}</div>`
        ).join('');
        box.innerHTML = `
          <div style="font-weight:800; color:#4ade80; margin-bottom:4px;">✅ Файл проверен: ${data.filename}</div>
          <div>Обновлено цен: <b>${st.updated_prices}</b> • Добавлено: <b>${st.added}</b> • Удалено: <b>${st.deleted}</b></div>
          ${warns ? `<div style="margin-top:5px;">${warns}</div>` : ''}
          ${diffs ? `<div style="margin-top:5px; color:#cbd5e1;">${diffs}</div>` : ''}
          <button type="button" class="btn-submit" style="background:#16a34a; margin:8px 0 0; padding:10px;" onclick="commitAdminExcelImport('${data.preview_token}')">
            ✅ Применить изменения из Excel
          </button>
        `;
      } catch (e) {
        box.innerHTML = `<div style="color:#fca5a5;">Ошибка загрузки: ${e.message}</div>`;
      }
    }

    async function commitAdminExcelImport(token) {
      const uid = getEffectiveAdminId();
      const box = document.getElementById('admExcelPreviewBox');
      try {
        const res = await fetch('/api/admin/catalog/import/commit', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: uid, preview_token: token }),
        });
        const data = await res.json();
        if (data.status !== 'ok') {
          alert(data.message || 'Ошибка применения прайса');
          return;
        }
        if (data.config) syncDOMFromServerConfig(data.config);
        box.innerHTML = `<div style="color:#4ade80; font-weight:700;">🎉 ${data.summary}</div>`;
        loadAdminSnapshotsList();
      } catch (e) {
        alert('Ошибка: ' + e.message);
      }
    }

    async function syncCloudCatalog(direction) {
      const uid = getEffectiveAdminId();
      const res = await fetch('/api/admin/catalog/sync_cloud', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: uid, direction: direction }),
      });
      const data = await res.json();
      alert(data.message || (data.status === 'ok' ? 'Готово' : 'Ошибка'));
      if (data.config) syncDOMFromServerConfig(data.config);
    }

    async function loadAdminSnapshotsList() {
      const uid = getEffectiveAdminId();
      const box = document.getElementById('admSnapshotsList');
      if (!box) return;
      const res = await fetch(`/api/admin/catalog/snapshots?user_id=${uid}`);
      const data = await res.json();
      const snaps = data.snapshots || [];
      if (!snaps.length) {
        box.innerHTML = 'Сохранённых точек отката пока нет.';
        return;
      }
      box.innerHTML = snaps.slice(0, 8).map(s => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:4px 0; border-bottom:1px solid rgba(255,255,255,0.06);">
          <span>${s.created_at} — ${s.reason}</span>
          <button type="button" onclick="rollbackCatalogToSnapshot('${s.snapshot_id}')" style="background:#b45309; border:none; color:#fff; border-radius:5px; padding:3px 7px; font-size:0.7rem; cursor:pointer;">Откатить</button>
        </div>
      `).join('');
    }

    async function rollbackCatalogToSnapshot(snapId) {
      if (!confirm('Откатить прайс-лист и каталог к этой резервной точке?')) return;
      const uid = getEffectiveAdminId();
      const res = await fetch('/api/admin/catalog/rollback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: uid, snapshot_id: snapId }),
      });
      const data = await res.json();
      if (data.status === 'ok') {
        if (data.config) syncDOMFromServerConfig(data.config);
        alert('✅ Прайс-лист успешно восстановлен из резервной копии!');
        loadAdminSnapshotsList();
      } else {
        alert(data.message || 'Ошибка отката');
      }
    }

  
    // =========================================================================
    // V3: СКВОЗНАЯ ПРИВЯЗКА EMAIL <-> TG И УПРАВЛЕНИЕ ОСТАТКАМИ СКЛАДА
    // =========================================================================
    function toggleLinkEmailBox() {
      const box = document.getElementById('linkEmailBox');
      if (!box) return;
      box.style.display = (box.style.display === 'none') ? 'block' : 'none';
    }

    async function sendMiniappLinkEmailCode() {
      const uid = getCurrentTelegramUserId();
      const email = (document.getElementById('linkEmailInput')?.value || '').trim().toLowerCase();
      if (!email || !email.includes('@')) {
        alert('Укажите корректный Email');
        return;
      }
      const res = await fetch('/api/miniapp/link_email/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: uid, email: email }),
      });
      const data = await res.json();
      if (data.status === 'ok') {
        const row = document.getElementById('linkEmailCodeRow');
        if (row) row.style.display = 'flex';
        alert('✅ Код отправлен на ' + email);
      } else {
        alert(data.message || 'Ошибка отправки кода');
      }
    }

    async function verifyMiniappLinkEmailCode() {
      const uid = getCurrentTelegramUserId();
      const email = (document.getElementById('linkEmailInput')?.value || '').trim().toLowerCase();
      const code = (document.getElementById('linkEmailCodeInput')?.value || '').trim();
      const phone = (document.getElementById('contactPhone')?.value || '').trim();
      const res = await fetch('/api/miniapp/link_email/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: uid, email: email, code: code, phone: phone }),
      });
      const data = await res.json();
      if (data.status === 'ok') {
        const lbl = document.getElementById('linkAccountStatusLabel');
        if (lbl) lbl.innerHTML = `✅ Привязан: <span style="color:#4ade80;">${email}</span>`;
        document.getElementById('linkEmailBox').style.display = 'none';
        if (data.personal_modifier !== undefined) {
          window.USER_PERSONAL_MODIFIER = parseFloat(data.personal_modifier) || 0;
          calcWell();
        }
        alert('🔗 Аккаунт успешно объединён с iOS/Android!');
      } else {
        alert(data.message || 'Неверный код');
      }
    }

    async function loadAdminStockList() {
      const uid = getEffectiveAdminId();
      const cat = document.getElementById('admStockCatFilter')?.value || '';
      const lowOnly = document.getElementById('admStockLowOnly')?.checked ? '1' : '0';
      const box = document.getElementById('admStockListBox');
      if (!box) return;
      box.innerHTML = '⏳ Загрузка остатков...';
      try {
        const res = await fetch(`/api/admin/stock?user_id=${uid}&category=${encodeURIComponent(cat)}&low_only=${lowOnly}`);
        const data = await res.json();
        const items = data.items || [];
        if (!items.length) {
          box.innerHTML = '<div style="padding:8px 0; color:#94a3b8;">Позиций по фильтру не найдено.</div>';
          return;
        }
        box.innerHTML = items.map(it => {
          const lowBadge = it.is_low ? '<span style="background:#dc2626; color:#fff; padding:1px 6px; border-radius:5px; font-size:0.66rem; margin-left:4px;">ДЕФИЦИТ</span>' : '';
          return `
            <div style="background:#0f172a; border:1px solid ${it.is_low ? 'rgba(239,68,68,0.45)' : 'rgba(255,255,255,0.08)'}; border-radius:8px; padding:7px 9px; margin-bottom:6px;">
              <div style="font-weight:700; color:#f8fafc; margin-bottom:4px;">${it.name}${lowBadge}</div>
              <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; flex-wrap:wrap;">
                <span style="font-size:0.71rem; color:#94a3b8;">Свободно: <b style="color:#4ade80;">${it.available_qty}</b> (резерв: ${it.reserved_qty})</span>
                <div style="display:flex; align-items:center; gap:4px;">
                  <input type="number" id="stk_qty_${it.sku}" value="${it.stock_qty}" title="Остаток" style="width:62px; padding:4px; margin:0; font-size:0.74rem; text-align:right;">
                  <input type="number" id="stk_min_${it.sku}" value="${it.min_stock}" title="Минимум" style="width:54px; padding:4px; margin:0; font-size:0.74rem; text-align:right;">
                  <button type="button" onclick="saveAdminStockItem('${it.sku}')" style="background:#16a34a; border:none; color:#fff; border-radius:5px; padding:4px 8px; font-size:0.72rem; font-weight:700; cursor:pointer;">OK</button>
                </div>
              </div>
            </div>
          `;
        }).join('');
      } catch (e) {
        box.innerHTML = `<div style="color:#fca5a5;">Ошибка: ${e.message}</div>`;
      }
    }

    async function saveAdminStockItem(sku) {
      const uid = getEffectiveAdminId();
      const sq = parseFloat(document.getElementById('stk_qty_' + sku)?.value || '0') || 0;
      const ms = parseFloat(document.getElementById('stk_min_' + sku)?.value || '0') || 0;
      const res = await fetch('/api/admin/stock/adjust', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: uid, sku: sku, stock_qty: sq, min_stock: ms }),
      });
      const data = await res.json();
      if (data.status === 'ok') {
        if (data.stock_map) window.SERVER_STOCK_MAP = data.stock_map;
        updateKessonStockBadge();
        loadAdminStockList();
      } else {
        alert(data.message || 'Ошибка сохранения остатка');
      }
    }

    async function loadAdminRetentionStats() {
      const uid = getEffectiveAdminId();
      const box = document.getElementById('admRetentionStatsBox');
      if (!box) return;
      try {
        const res = await fetch(`/api/admin/retention/stats?user_id=${uid}`);
        const data = await res.json();
        const s = data.stats || {};
        box.innerHTML = `
          • Незавершённых смет в очереди: <b>${s.abandoned_pending || 0}</b> (отправлено: ${s.abandoned_notified || 0})<br>
          • Напоминаний о ТО (11 мес.) в очереди: <b>${s.maintenance_pending || 0}</b> (отправлено: ${s.maintenance_notified || 0})
        `;
      } catch (e) {
        box.innerHTML = 'Не удалось загрузить статистику.';
      }
    }

    async function runAdminRetentionNow(forceAll) {
      const uid = getEffectiveAdminId();
      const res = await fetch('/api/admin/retention/run_now', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: uid, force_all: !!forceAll }),
      });
      const data = await res.json();
      if (data.status === 'ok') {
        alert(`✅ Проверка выполнена! Отправлено по брошенным сметам: ${data.result.sent_abandoned}, по ТО: ${data.result.sent_maintenance}`);
        loadAdminRetentionStats();
      }
    }

  
    // =========================================================================
    // V4: QR-КОД ВЫДАЧИ ЗАКАЗА НА СКЛАДЕ И ГОРЯЧИЙ БЭКАП БД
    // =========================================================================
    function toggleHistoryOrderQr(orderId) {
      const box = document.getElementById('hist_qr_' + orderId);
      if (!box) return;
      box.style.display = (box.style.display === 'none') ? 'block' : 'none';
    }

    async function triggerHotDbBackupNow() {
      const uid = getEffectiveAdminId();
      try {
        const res = await fetch('/api/admin/db/backup_now', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: uid, send_to_telegram: true }),
        });
        const data = await res.json();
        if (data.status === 'ok') {
          const b = data.backup || {};
          alert(`✅ Горячий бэкап SQLite создан (${b.filename}, ${b.size_kb} КБ) и отправлен в Telegram!`);
        } else {
          alert(data.message || 'Ошибка создания бэкапа');
        }
      } catch (e) {
        alert('Ошибка: ' + e.message);
      }
    }

    function _getPickupAuthHeaders(extra = {}) {
      const headers = { ...extra };
      try {
        const stTok = localStorage.getItem('mishka_staff_token') || '';
        if (stTok) headers['Authorization'] = 'Bearer ' + stTok;
      } catch (e) {}
      try {
        const tgApp = window.Telegram ? window.Telegram.WebApp : null;
        if (tgApp && tgApp.initData) headers['X-Telegram-Init-Data'] = tgApp.initData;
      } catch (e) {}
      return headers;
    }

    function _getPickupAuthBody(payload = {}) {
      const uid = getCurrentTelegramUserId() || 0;
      const tgApp = window.Telegram ? window.Telegram.WebApp : null;
      return {
        ...payload,
        user_id: uid,
        init_data: (tgApp && tgApp.initData) ? tgApp.initData : '',
      };
    }

    function renderPickupOrderCard(data) {
      const titleEl = document.getElementById('pickupQrTitle');
      const bodyEl = document.getElementById('pickupQrBody');
      if (!bodyEl) return;

      const o = data.order;
      const canManage = !!data.can_manage;
      const staffName = data.staff_name || '';
      const isClosed = (o.status === 'paid' || o.status === 'cancelled');

      if (titleEl) {
        titleEl.innerText = canManage
          ? `📦 Сборка заказа #${o.order_id} (${staffName || 'Склад'})`
          : `📦 Карточка заказа #${o.order_id}`;
      }

      const itemsHtml = (o.items || []).map(it => {
        if (canManage && it.is_physical && !isClosed) {
          const mark = it.is_collected ? '🟢' : '⚪';
          const rowBg = it.is_collected ? 'rgba(34, 197, 94, 0.14)' : 'rgba(255, 255, 255, 0.03)';
          const borderCol = it.is_collected ? 'rgba(34, 197, 94, 0.45)' : 'rgba(255, 255, 255, 0.08)';
          return `
            <div onclick="togglePickupQrItem('${o.order_id}', ${it.index}, ${!it.is_collected})"
                 style="display:flex; justify-content:space-between; align-items:center; gap:8px; padding:7px 8px; margin-bottom:5px; border-radius:8px; background:${rowBg}; border:1px solid ${borderCol}; cursor:pointer;">
              <div style="font-size:0.79rem; line-height:1.3;">
                <span>${mark}</span> <b>${it.name}</b> — <span style="color:#93c5fd; font-weight:700;">${it.qty} ${it.unit}</span>
              </div>
              <span style="font-size:0.72rem; font-weight:700; color:${it.is_collected ? '#4ade80' : '#94a3b8'}; white-space:nowrap;">
                ${it.is_collected ? 'Собрано' : 'Отметить'}
              </span>
            </div>`;
        }
        const mark = it.is_delivery ? '🚚' : (it.is_work ? '🛠' : (it.is_collected ? '🟢' : '⚪'));
        return `<div style="padding:4px 0; border-bottom:1px solid rgba(255,255,255,0.06); font-size:0.79rem;">${mark} <b>${it.name}</b> — ${it.qty} ${it.unit}</div>`;
      }).join('');

      let staffPanelHtml = '';
      if (canManage) {
        const allCollected = o.collected_goods >= o.total_goods;
        const collectAllBtn = (!isClosed && !allCollected)
          ? `<button type="button" onclick="collectAllPickupQrItems('${o.order_id}')"
                     style="width:100%; background:#0f766e; border:1px solid #14b8a6; color:#fff; border-radius:8px; padding:8px; font-size:0.8rem; font-weight:700; cursor:pointer; margin-bottom:8px;">
               ☑️ Отметить все позиции (${o.collected_goods}/${o.total_goods})
             </button>`
          : '';

        const statusControls = !isClosed ? `
          <div style="display:grid; grid-template-columns:1fr; gap:6px; margin-top:8px;">
            <button type="button" onclick="updatePickupQrOrderStatus('${o.order_id}', 'completed', '')"
                    style="background:${o.status === 'completed' ? '#15803d' : '#2563eb'}; border:none; color:#fff; border-radius:8px; padding:10px; font-size:0.82rem; font-weight:800; cursor:pointer;">
              ${o.status === 'completed' ? '✅ Заказ собран (подтверждено)' : '✅ Завершить сборку (Собран на складе)'}
            </button>
            <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px;">
              <button type="button" onclick="updatePickupQrOrderStatus('${o.order_id}', 'paid', 'Наличные')"
                      style="background:#16a34a; border:none; color:#fff; border-radius:8px; padding:9px 6px; font-size:0.78rem; font-weight:800; cursor:pointer;">
                💵 Оплачен (Наличные)
              </button>
              <button type="button" onclick="updatePickupQrOrderStatus('${o.order_id}', 'paid', 'По счёту (Безнал)')"
                      style="background:#0284c7; border:none; color:#fff; border-radius:8px; padding:9px 6px; font-size:0.78rem; font-weight:800; cursor:pointer;">
                📑 Оплачен (Безнал)
              </button>
            </div>
            <button type="button" onclick="cancelPickupQrOrder('${o.order_id}')"
                    style="background:#7f1d1d; border:1px solid #ef4444; color:#fecaca; border-radius:8px; padding:8px; font-size:0.76rem; font-weight:700; cursor:pointer;">
              ❌ Отменить заказ
            </button>
          </div>` : `
          <div style="margin-top:8px; padding:8px; border-radius:8px; background:rgba(255,255,255,0.06); font-size:0.78rem; color:#fde047;">
            Заказ закрыт (${o.status_label}${o.payment_method ? ' • ' + o.payment_method : ''}${o.cancel_reason ? ' • ' + o.cancel_reason : ''}).
          </div>`;

        staffPanelHtml = `
          <div style="margin-top:8px; padding-top:8px; border-top:1px solid rgba(255,255,255,0.12);">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
              <span style="font-size:0.74rem; color:#86efac; font-weight:700;">👷 Режим склада: ${staffName}</span>
              <button type="button" onclick="logoutPickupStaff('${o.order_id}')" style="background:none; border:none; color:#94a3b8; font-size:0.7rem; text-decoration:underline; cursor:pointer;">Выйти</button>
            </div>
            ${collectAllBtn}
            ${statusControls}
          </div>`;
      } else {
        staffPanelHtml = `
          <div style="margin-top:10px; padding-top:8px; border-top:1px dashed rgba(255,255,255,0.14);">
            <button type="button" onclick="const b=document.getElementById('pickupStaffLoginBox'); b.style.display=(b.style.display==='none'?'block':'none');"
                    style="width:100%; background:#1e293b; border:1px solid #475569; color:#93c5fd; border-radius:8px; padding:7px; font-size:0.75rem; font-weight:700; cursor:pointer;">
              🔐 Сотрудник склада? Войти для сборки и смены статуса
            </button>
            <div id="pickupStaffLoginBox" style="display:none; margin-top:8px; background:#0f172a; padding:9px; border-radius:8px; border:1px solid rgba(56,189,248,0.3);">
              <input type="text" id="pickupStaffLoginInput" placeholder="Логин или Email (напр. sklad1)" style="margin-bottom:6px; padding:7px; font-size:0.8rem;">
              <input type="password" id="pickupStaffPassInput" placeholder="Пароль / PIN склада" style="margin-bottom:6px; padding:7px; font-size:0.8rem;">
              <button type="button" onclick="loginPickupStaff('${o.order_id}')"
                      style="width:100%; background:#16a34a; border:none; color:#fff; border-radius:7px; padding:8px; font-size:0.78rem; font-weight:700; cursor:pointer;">
                Войти как сотрудник
              </button>
            </div>
          </div>`;
      }

      bodyEl.innerHTML = `
        <div style="margin-bottom:8px;">
          <b>Заказчик:</b> ${o.client_name} (<a href="tel:${o.phone}" style="color:#93c5fd;">${o.phone}</a>)<br>
          <b>Статус:</b> <span style="color:#38bdf8; font-weight:700;">${o.status_label}</span><br>
          <b>Получение:</b> ${o.delivery_type} (${o.delivery_info})<br>
          <b>Собрано позиций:</b> <b>${o.collected_goods} из ${o.total_goods}</b>
        </div>
        <div style="max-height:250px; overflow-y:auto; background:#0f172a; padding:8px; border-radius:8px; margin-bottom:8px;">
          ${itemsHtml}
        </div>
        <div style="font-weight:800; color:#4ade80; font-size:0.95rem;">Итого к оплате: ${Number(o.total_sum || 0).toLocaleString('ru-RU')} ₽</div>
        ${staffPanelHtml}
      `;
    }

    async function openPickupOrderCardFromUrl(explicitOrderId = '') {
      const params = new URLSearchParams(window.location.search);
      const pickupId = (explicitOrderId || params.get('pickup_order') || '').trim();
      if (!pickupId) return;
      const modal = document.getElementById('pickupQrModal');
      const titleEl = document.getElementById('pickupQrTitle');
      const bodyEl = document.getElementById('pickupQrBody');
      if (!modal || !bodyEl) return;
      modal.style.display = 'block';
      titleEl.innerText = `📦 Карточка заказа #${pickupId}`;
      bodyEl.innerHTML = '⏳ Загрузка состава заказа со склада...';
      try {
        const uid = getCurrentTelegramUserId() || 0;
        const res = await fetch(`/api/orders/${encodeURIComponent(pickupId)}/pickup_card?user_id=${uid}`, {
          headers: _getPickupAuthHeaders(),
        });
        const data = await res.json();
        if (data.status !== 'ok') {
          bodyEl.innerHTML = `<div style="color:#fca5a5;">${data.message || 'Заказ не найден'}</div>`;
          return;
        }
        renderPickupOrderCard(data);
      } catch (e) {
        bodyEl.innerHTML = `<div style="color:#fca5a5;">Ошибка загрузки: ${e.message}</div>`;
      }
    }

    async function loginPickupStaff(orderId) {
      const loginVal = (document.getElementById('pickupStaffLoginInput')?.value || '').trim();
      const passVal = (document.getElementById('pickupStaffPassInput')?.value || '').trim();
      if (!loginVal || !passVal) {
        alert('Введите логин и пароль сотрудника');
        return;
      }
      try {
        const res = await fetch('/api/auth/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ login: loginVal, email: loginVal, password: passVal }),
        });
        const data = await res.json();
        if (data.status === 'ok' && data.data && data.data.token) {
          localStorage.setItem('mishka_staff_token', data.data.token);
          await openPickupOrderCardFromUrl(orderId);
        } else {
          alert(data.message || 'Неверный логин или пароль');
        }
      } catch (e) {
        alert('Ошибка входа: ' + e.message);
      }
    }

    function logoutPickupStaff(orderId) {
      try { localStorage.removeItem('mishka_staff_token'); } catch (e) {}
      openPickupOrderCardFromUrl(orderId);
    }

    async function togglePickupQrItem(orderId, itemIndex, newState) {
      try {
        const res = await fetch('/api/admin/toggle_item', {
          method: 'POST',
          headers: _getPickupAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify(_getPickupAuthBody({
            order_id: orderId,
            item_index: itemIndex,
            is_collected: !!newState,
          })),
        });
        const data = await res.json();
        if (data.status !== 'ok') {
          alert(data.message || 'Не удалось обновить позицию');
          return;
        }
        await openPickupOrderCardFromUrl(orderId);
      } catch (e) {
        alert('Ошибка: ' + e.message);
      }
    }

    async function collectAllPickupQrItems(orderId) {
      try {
        const res = await fetch(`/api/orders/${encodeURIComponent(orderId)}/pickup_collect_all`, {
          method: 'POST',
          headers: _getPickupAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify(_getPickupAuthBody({})),
        });
        const data = await res.json();
        if (data.status !== 'ok') {
          alert(data.message || 'Ошибка отметки позиций');
          return;
        }
        renderPickupOrderCard(data);
      } catch (e) {
        alert('Ошибка: ' + e.message);
      }
    }

    async function updatePickupQrOrderStatus(orderId, newStatus, paymentType) {
      try {
        const res = await fetch('/api/admin/update_order', {
          method: 'POST',
          headers: _getPickupAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify(_getPickupAuthBody({
            order_id: orderId,
            status: newStatus,
            payment_type: paymentType || '',
          })),
        });
        const data = await res.json();
        if (data.status !== 'ok') {
          alert(data.message || 'Не удалось изменить статус заказа');
          return;
        }
        await openPickupOrderCardFromUrl(orderId);
      } catch (e) {
        alert('Ошибка: ' + e.message);
      }
    }

    async function cancelPickupQrOrder(orderId) {
      const reason = prompt(`Укажите причину отмены заказа #${orderId}:`);
      if (reason === null) return;
      if (!reason.trim()) {
        alert('Причина отмены обязательна');
        return;
      }
      try {
        const res = await fetch('/api/admin/update_order', {
          method: 'POST',
          headers: _getPickupAuthHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify(_getPickupAuthBody({
            order_id: orderId,
            status: 'cancelled',
            cancel_reason: reason.trim(),
          })),
        });
        const data = await res.json();
        if (data.status !== 'ok') {
          alert(data.message || 'Ошибка отмены заказа');
          return;
        }
        await openPickupOrderCardFromUrl(orderId);
      } catch (e) {
        alert('Ошибка: ' + e.message);
      }
    }

    window.addEventListener('DOMContentLoaded', () => {
      try { openPickupOrderCardFromUrl(); } catch (e) {}
    });


    window.addEventListener('DOMContentLoaded', () => {
      try {
        const sc = JSON.parse(localStorage.getItem('mishka_saved_contact') || '{}');
        if (sc.name && document.getElementById('contactName') && !document.getElementById('contactName').value) {
          document.getElementById('contactName').value = sc.name;
        }
        if (sc.company && document.getElementById('contactCompany') && !document.getElementById('contactCompany').value) {
          document.getElementById('contactCompany').value = sc.company;
        }
        if (sc.phone && document.getElementById('contactPhone') && !document.getElementById('contactPhone').value) {
          document.getElementById('contactPhone').value = sc.phone;
        }
      } catch (e) {}
    });


    // =========================================================================
    // V7: РЕФЕРАЛЬНЫЙ КОШЕЛЁК МОНТАЖНИКА, ШАХМАТКА РЕЙСОВ И КОНТРОЛЬ МАРЖИ
    // =========================================================================
    window.ACTIVE_PROMO_META = null;

    async function applyOrderPromoCode() {
      const inp = document.getElementById('orderPromoCodeInput');
      const hint = document.getElementById('promoCodeStatusHint');
      if (!inp || !hint) return;
      const code = (inp.value || '').trim().toUpperCase();
      if (!code) {
        window.ACTIVE_PROMO_META = null;
        hint.style.display = 'none';
        return;
      }
      const uid = getCurrentTelegramUserId() || 0;
      const phone = (document.getElementById('contactPhone')?.value || '').trim();
      try {
        const res = await fetch('/api/referral/validate_promo', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ promo_code: code, user_id: uid, phone: phone }),
        });
        const data = await res.json();
        hint.style.display = 'block';
        if (data.valid) {
          window.ACTIVE_PROMO_META = data;
          hint.style.color = '#4ade80';
          hint.innerHTML = `✅ Промокод <b>${data.promo_code}</b> активирован! Ваша скидка: <b>-${data.client_discount_pct}%</b>`;
          if (typeof recalcAndRender === 'function') recalcAndRender();
        } else {
          window.ACTIVE_PROMO_META = null;
          hint.style.color = '#fca5a5';
          hint.innerHTML = `⚠️ ${data.message || 'Промокод недействителен'}`;
        }
      } catch (e) {
        hint.style.display = 'block';
        hint.style.color = '#fca5a5';
        hint.innerText = 'Ошибка проверки промокода';
      }
    }

    async function toggleInstallerWalletModal() {
      const box = document.getElementById('installerWalletModal');
      if (!box) return;
      if (box.style.display === 'block') {
        box.style.display = 'none';
        return;
      }
      box.style.display = 'block';
      box.innerHTML = '⏳ Загружаем данные бонусного кошелька...';
      await loadInstallerWalletProfile();
    }

    async function loadInstallerWalletProfile() {
      const box = document.getElementById('installerWalletModal');
      if (!box) return;
      const uid = getCurrentTelegramUserId() || 0;
      const phone = (document.getElementById('contactPhone')?.value || '').trim();
      try {
        const res = await fetch(`/api/referral/profile?user_id=${uid}&phone=${encodeURIComponent(phone)}`);
        const data = await res.json();
        if (!data.activated) {
          box.innerHTML = `
            <div style="color:#cbd5e1; margin-bottom:8px; line-height:1.4;">
              Станьте партнёром ПК «МИШКА»: делитесь своим промокодом с заказчиками — клиент получит скидку <b>3%</b>, а вам начислится <b>5% кэшбэка</b> бонусными рублями после оплаты заказа!
            </div>
            <button type="button" onclick="activateInstallerWallet()" style="width:100%; background:#eab308; border:none; color:#0f172a; border-radius:8px; padding:9px; font-weight:800; font-size:0.8rem; cursor:pointer;">
              🚀 Активировать кошелёк и получить промокод
            </button>`;
          return;
        }
        const p = data.partner;
        const txs = (data.transactions || []).slice(0, 6).map(t => {
          const sign = t.amount_rub >= 0 ? '+' : '';
          const col = t.amount_rub >= 0 ? '#4ade80' : '#fca5a5';
          return `<div style="display:flex; justify-content:space-between; padding:3px 0; border-bottom:1px solid rgba(255,255,255,0.06); font-size:0.71rem;">
            <span>${t.note || t.tx_type}</span>
            <b style="color:${col};">${sign}${Number(t.amount_rub).toLocaleString('ru-RU')} ₽</b>
          </div>`;
        }).join('');

        box.innerHTML = `
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <span style="color:#94a3b8;">Баланс кэшбэка:</span>
            <strong style="color:#4ade80; font-size:1.05rem;">${Number(p.balance_rub || 0).toLocaleString('ru-RU')} ₽</strong>
          </div>
          <div style="background:#17212b; padding:7px 9px; border-radius:7px; margin-bottom:7px; display:flex; justify-content:space-between; align-items:center;">
            <span>Ваш промокод: <b style="color:#fde047;">${p.promo_code}</b></span>
            <button type="button" onclick="navigator.clipboard?.writeText('${p.referral_link || p.promo_code}'); alert('Ссылка скопирована!')" style="background:#2563eb; border:none; color:#fff; border-radius:6px; padding:4px 8px; font-size:0.71rem; cursor:pointer;">📋 Ссылка</button>
          </div>
          <div style="font-size:0.72rem; color:#94a3b8; margin-bottom:7px;">
            Скидка клиенту: <b>${p.client_discount_pct}%</b> • Ваш кэшбэк: <b>${p.cashback_pct}%</b> • Заказов: <b>${p.referred_orders_count || 0}</b>
          </div>
          ${Number(p.balance_rub || 0) > 0 ? `
            <div style="margin-bottom:7px;">
              <label style="font-size:0.73rem; color:#fde047; margin-bottom:3px;">Списать бонусы на текущий заказ (до 50% от сметы):</label>
              <input type="number" id="useWalletBonusInput" min="0" max="${p.balance_rub}" placeholder="Например: ${Math.min(5000, p.balance_rub)}" style="margin-bottom:0; padding:6px; font-size:0.78rem;">
            </div>
          ` : ''}
          ${txs ? `<div style="margin-top:6px;"><div style="font-size:0.71rem; color:#94a3b8; margin-bottom:3px;">Последние операции:</div>${txs}</div>` : ''}
        `;
      } catch (e) {
        box.innerHTML = `<div style="color:#fca5a5;">Ошибка загрузки кошелька: ${e.message}</div>`;
      }
    }

    async function activateInstallerWallet() {
      const uid = getCurrentTelegramUserId() || 0;
      const phone = (document.getElementById('contactPhone')?.value || '').trim();
      const name = (document.getElementById('contactName')?.value || '').trim();
      const res = await fetch('/api/referral/activate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: uid, phone: phone, name: name }),
      });
      const data = await res.json();
      if (data.status === 'ok') {
        await loadInstallerWalletProfile();
      } else {
        alert(data.message || 'Не удалось активировать кошелёк');
      }
    }

    // Автоподстановка ?ref=<CODE> из URL
    window.addEventListener('DOMContentLoaded', () => {
      try {
        const params = new URLSearchParams(window.location.search);
        const refCode = (params.get('ref') || '').trim().toUpperCase();
        const inp = document.getElementById('orderPromoCodeInput');
        if (refCode && inp) {
          inp.value = refCode;
          applyOrderPromoCode();
        }
      } catch (e) {}
    });

    // =========================================================================
    // АДМИН: ШАХМАТКА РЕЙСОВ, КОНТРОЛЬ МАРЖИ И ПАРТНЁРЫ
    // =========================================================================
    async function loadAdminDispatchBoard() {
      const uid = getEffectiveAdminId();
      const dateFrom = document.getElementById('admDispatchDateFrom')?.value || '';
      const unBox = document.getElementById('admDispatchUnscheduledBox');
      const daysBox = document.getElementById('admDispatchDaysBox');
      if (!daysBox) return;
      daysBox.innerHTML = '⏳ Загрузка диспетчерской шахматки...';
      try {
        const res = await fetch(`/api/admin/dispatch/board?user_id=${uid}&date_from=${encodeURIComponent(dateFrom)}&days=7`);
        const data = await res.json();
        const unsched = data.unscheduled || [];
        if (unBox) {
          if (unsched.length > 0) {
            unBox.innerHTML = `
              <div style="background:rgba(245,158,11,0.12); border:1px solid rgba(245,158,11,0.4); border-radius:8px; padding:8px;">
                <div style="font-weight:700; color:#fde047; font-size:0.76rem; margin-bottom:4px;">⏳ Нераспределённые заказы (${unsched.length}):</div>
                ${unsched.slice(0, 10).map(u => `
                  <div onclick="document.getElementById('dispOrderIdInput').value='${u.order_id}';"
                       style="display:flex; justify-content:space-between; padding:4px 6px; margin-bottom:3px; background:#0f172a; border-radius:6px; cursor:pointer; font-size:0.73rem;">
                    <span><b>#${u.order_id}</b> ${u.client_name} • <span style="color:#93c5fd;">${u.highway_zone}</span></span>
                    <span style="color:#4ade80;">Выбрать ➔</span>
                  </div>
                `).join('')}
              </div>`;
          } else {
            unBox.innerHTML = '';
          }
        }

        const days = data.days || [];
        daysBox.innerHTML = days.map(d => {
          const hintsHtml = (d.consolidation_hints || []).map(h =>
            `<div style="background:rgba(34,197,94,0.16); color:#86efac; padding:4px 7px; border-radius:6px; margin-bottom:5px; font-weight:700; font-size:0.72rem;">${h}</div>`
          ).join('');
          const slotsHtml = (d.slots || []).length > 0
            ? d.slots.map(s => `
                <div style="background:#0f172a; border-left:3px solid #38bdf8; padding:6px 8px; border-radius:6px; margin-bottom:4px;">
                  <div style="display:flex; justify-content:space-between; font-weight:700;">
                    <span>#${s.order_id} • ${s.client_name}</span>
                    <span style="color:#38bdf8;">${s.time_slot}</span>
                  </div>
                  <div style="color:#94a3b8; font-size:0.71rem;">
                    🧭 ${s.highway_zone}${s.vehicle_or_crew ? ' • 🚛 ' + s.vehicle_or_crew : ''}${s.trip_group ? ' [' + s.trip_group + ']' : ''}
                  </div>
                </div>`).join('')
            : '<div style="color:#64748b; font-size:0.72rem;">Рейсов пока нет</div>';
          return `
            <div style="background:#17212b; border:1px solid rgba(255,255,255,0.08); border-radius:8px; padding:8px; margin-bottom:7px;">
              <div style="font-weight:800; color:#f8fafc; margin-bottom:5px;">📅 ${d.date} (${d.weekday}) — рейсов: ${(d.slots || []).length}</div>
              ${hintsHtml}
              ${slotsHtml}
            </div>`;
        }).join('');
      } catch (e) {
        daysBox.innerHTML = `<div style="color:#fca5a5;">Ошибка: ${e.message}</div>`;
      }
    }

    async function saveDispatchSlotFromForm() {
      const uid = getEffectiveAdminId();
      const oid = (document.getElementById('dispOrderIdInput')?.value || '').trim();
      const sDate = (document.getElementById('dispDateInput')?.value || '').trim();
      if (!oid || !sDate) {
        alert('Укажите номер заказа и дату выезда');
        return;
      }
      const res = await fetch('/api/admin/dispatch/assign', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: uid,
          order_id: oid,
          scheduled_date: sDate,
          time_slot: document.getElementById('dispTimeSlotInput')?.value || '09:00-13:00',
          vehicle_or_crew: document.getElementById('dispCrewInput')?.value || '',
          trip_group: document.getElementById('dispTripGroupInput')?.value || '',
        }),
      });
      const data = await res.json();
      if (data.status === 'ok') {
        document.getElementById('dispOrderIdInput').value = '';
        loadAdminDispatchBoard();
      } else {
        alert(data.message || 'Ошибка назначения рейса');
      }
    }

    async function loadAdminMarginReport() {
      const uid = getEffectiveAdminId();
      const box = document.getElementById('admMarginReportBox');
      if (!box) return;
      box.innerHTML = '⏳ Анализируем себестоимость и маржу...';
      try {
        const res = await fetch(`/api/admin/margins?user_id=${uid}`);
        const data = await res.json();
        const items = data.items || [];
        if (!items.length) {
          box.innerHTML = '<div style="color:#94a3b8; padding:6px 0;">Себестоимость ещё не заполнена. Скачайте прайс Excel (.xlsx) и заполните столбец <code>cost_price</code>.</div>';
          return;
        }
        const summary = `<div style="margin-bottom:6px; font-weight:700;">Позиций с себестоимостью: ${data.tracked_count} • Ниже порога (${data.min_margin_pct}%): <span style="color:${data.low_margin_count > 0 ? '#f87171' : '#4ade80'};">${data.low_margin_count}</span></div>`;
        box.innerHTML = summary + items.map(it => `
          <div style="display:flex; justify-content:space-between; padding:5px 7px; margin-bottom:4px; border-radius:6px; background:${it.is_low ? 'rgba(239,68,68,0.16)' : '#0f172a'}; border:1px solid ${it.is_low ? 'rgba(239,68,68,0.45)' : 'rgba(255,255,255,0.06)'};">
            <span>${it.name}</span>
            <b style="color:${it.is_low ? '#fca5a5' : '#4ade80'}; white-space:nowrap;">${it.margin_pct}% (${Number(it.margin_rub).toLocaleString('ru-RU')} ₽)</b>
          </div>
        `).join('');
      } catch (e) {
        box.innerHTML = `<div style="color:#fca5a5;">Ошибка: ${e.message}</div>`;
      }
    }

    async function loadAdminReferralsList() {
      const uid = getEffectiveAdminId();
      const box = document.getElementById('admReferralsListBox');
      if (!box) return;
      try {
        const res = await fetch(`/api/admin/referrals?user_id=${uid}`);
        const data = await res.json();
        const partners = data.partners || [];
        if (!partners.length) {
          box.innerHTML = '<div style="color:#94a3b8; padding:4px 0;">Партнёров пока нет.</div>';
          return;
        }
        box.innerHTML = partners.map(p => `
          <div style="background:#0f172a; border:1px solid rgba(255,255,255,0.08); border-radius:7px; padding:6px 8px; margin-bottom:5px;">
            <div style="display:flex; justify-content:space-between; font-weight:700;">
              <span>${p.partner_name} (<code style="color:#fde047;">${p.promo_code}</code>)</span>
              <span style="color:#4ade80;">${Number(p.balance_rub || 0).toLocaleString('ru-RU')} ₽</span>
            </div>
            <div style="font-size:0.7rem; color:#94a3b8;">ID: ${p.partner_id} • Кэшбэк: ${p.cashback_pct}% • Накоплено: ${Number(p.total_earned_rub || 0).toLocaleString('ru-RU')} ₽</div>
          </div>
        `).join('');
      } catch (e) {
        box.innerHTML = `<div style="color:#fca5a5;">Ошибка: ${e.message}</div>`;
      }
    }

    async function saveAdminReferralPartner() {
      const uid = getEffectiveAdminId();
      const pid = (document.getElementById('admRefPartnerId')?.value || '').trim();
      if (!pid) {
        alert('Укажите ID партнёра');
        return;
      }
      const res = await fetch('/api/admin/referrals/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: uid,
          partner_id: pid,
          promo_code: (document.getElementById('admRefPromoCode')?.value || '').trim(),
          partner_name: (document.getElementById('admRefPartnerName')?.value || '').trim(),
          cashback_pct: parseFloat(document.getElementById('admRefCashbackPct')?.value || '5') || 5,
          adjust_balance_rub: parseFloat(document.getElementById('admRefAdjustRub')?.value || '0') || 0,
        }),
      });
      const data = await res.json();
      if (data.status === 'ok') {
        document.getElementById('admRefAdjustRub').value = '';
        loadAdminReferralsList();
      } else {
        alert(data.message || 'Ошибка сохранения партнёра');
      }
    }

/* ============================================================================
   ПК «МИШКА» — Desktop B2B Workspace Controller (/desk)
   ============================================================================ */
const Desk = (() => {
  const state = {
    actor: null,
    role: 'partner',
    view: 'dashboard',
    theme: 'light',
    chartMode: 'revenue',
    dashData: null,
    orders: [],
    foremen: [],
    clients: [],
    currentClient: null,
    clientTab: 'orders',
    stockSummary: null,
    config: null,
    calcMode: 'materials',
    calcWorksFilter: 'all',
    calcSelectedWorks: {},
    calcExtras: [],
    calcResult: null,
    deliveryQuote: null,
    deskMap: null,
    deskWarehouseMarker: null,
    deskClientMarker: null,
    deskRouteLine: null,
    addrSuggestTimer: null,
    drawerOrderId: '',
    drawerMountingCard: null,
    drawerPhotos: [],
    ordersQuickFilter: 'all',
    clientsQuickFilter: 'all',
    draftsCache: [],
    pricingConfig: null,
    pricingTab: 'editor',
    excelPreviewToken: '',
    auditEntries: [],
    photoBlobUrls: [],
    dispatchBoard: null,
  };
  const PHOTO_STAGES = [
    { key: 'stage_1', label: '1. До начала работ' },
    { key: 'stage_2', label: '2. Котлован / траншея' },
    { key: 'stage_3', label: '3. Установка и обвязка' },
    { key: 'stage_4', label: '4. Испытания и ПНР' },
    { key: 'stage_5', label: '5. Сданный объект' },
  ];
  const WAREHOUSE_ROUTE_URL = 'https://yandex.ru/maps/?rtext=~56.047416,37.538633&rtt=auto';
  const WAREHOUSE_COORDS = [56.047416, 37.538633];
  const WORKS_FREE_KM = 150;
  const WORKS_EXTRA_KM_RUB = 20;

  function esc(v) {
    return String(v ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function fmtRub(val) {
    const n = Number(val || 0);
    return Math.round(n).toLocaleString('ru-RU') + ' ₽';
  }

  function fmtCompact(val) {
    const n = Number(val || 0);
    if (Math.abs(n) >= 1_000_000) return (n / 1_000_000).toFixed(1).replace('.', ',') + 'M ₽';
    if (Math.abs(n) >= 1_000) return (n / 1_000).toFixed(1).replace('.', ',') + 'k ₽';
    return Math.round(n).toLocaleString('ru-RU') + ' ₽';
  }

  function toast(msg, isErr = false) {
    const stack = document.getElementById('toastStack');
    if (!stack) return;
    const el = document.createElement('div');
    el.className = 'toast';
    if (isErr) {
      el.style.background = '#DC2626';
      el.style.color = '#FFFFFF';
    }
    el.textContent = msg;
    stack.appendChild(el);
    setTimeout(() => el.remove(), 3400);
  }

  function authHeaders(extra = {}) {
    const h = { ...extra };
    const initData = window.Telegram?.WebApp?.initData || '';
    if (initData) h['X-Telegram-Init-Data'] = initData;
    try {
      const tok = localStorage.getItem('mishka_auth_token') || '';
      if (tok) h['Authorization'] = 'Bearer ' + tok;
    } catch (e) {}
    return h;
  }

  async function api(url, opts = {}) {
    const headers = authHeaders(opts.headers || {});
    if (opts.body && !(opts.body instanceof FormData) && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }
    const res = await fetch(url, { ...opts, headers });
    let data = {};
    try { data = await res.json(); } catch (e) {}
    if (!res.ok) {
      throw new Error(data.message || `Ошибка HTTP ${res.status}`);
    }
    return data;
  }

  function statusBadge(st) {
    const s = String(st || 'active').toLowerCase();
    if (s === 'paid') return '<span class="badge badge-green">Оплачен</span>';
    if (s === 'completed') return '<span class="badge badge-blue">Собран</span>';
    if (s === 'cancelled') return '<span class="badge badge-red">Отменён</span>';
    return '<span class="badge badge-amber">В работе</span>';
  }

  function prioBadge(p) {
    if (p === 'high') return '<span class="badge prio-high">Высокий</span>';
    if (p === 'medium') return '<span class="badge prio-medium">Средний</span>';
    return '<span class="badge prio-low">Обычный</span>';
  }

  function roleLabel(r) {
    return { admin: 'Владелец / Админ', warehouse: 'Кладовщик', foreman: 'Бригадир', partner: 'B2B-партнёр' }[r] || r;
  }

  function applyTheme(theme) {
    state.theme = theme === 'dark' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', state.theme);
    try { localStorage.setItem('mishka_desk_theme', state.theme); } catch (e) {}
    document.querySelectorAll('.theme-ico').forEach(el => {
      el.textContent = state.theme === 'dark' ? '☀️' : '🌙';
    });
    document.querySelectorAll('.theme-lbl').forEach(el => {
      el.textContent = state.theme === 'dark' ? 'Светлая' : 'Тёмная';
    });
    try {
      const tg = window.Telegram?.WebApp;
      if (tg) {
        const bg = state.theme === 'dark' ? '#090C12' : '#F4F6FA';
        tg.setHeaderColor?.(bg);
        tg.setBackgroundColor?.(bg);
      }
    } catch (e) {}
  }

  function toggleTheme() {
    applyTheme(state.theme === 'dark' ? 'light' : 'dark');
  }

  function toggleSidebar() {
    const sb = document.getElementById('deskSidebar');
    if (!sb) return;
    if (window.innerWidth <= 860) {
      sb.classList.toggle('mobile-open');
    } else {
      sb.classList.toggle('collapsed');
    }
  }

  function switchAuthTab(tab) {
    document.getElementById('authTabPass').classList.toggle('active', tab === 'password');
    document.getElementById('authTabOtp').classList.toggle('active', tab === 'otp');
    document.getElementById('authTabReset')?.classList.toggle('active', tab === 'reset');
    document.getElementById('authPassPane').classList.toggle('hidden', tab !== 'password');
    document.getElementById('authOtpPane').classList.toggle('hidden', tab !== 'otp');
    document.getElementById('authResetPane')?.classList.toggle('hidden', tab !== 'reset');
  }

  async function requestPasswordReset() {
    const email = (document.getElementById('deskResetEmail').value || '').trim();
    const msg = document.getElementById('deskResetMsg');
    msg.classList.add('hidden');
    try {
      const resp = await api('/api/auth/request_password_reset', {
        method: 'POST',
        body: JSON.stringify({ email }),
      });
      document.getElementById('deskResetStep2').classList.remove('hidden');
      document.getElementById('btnConfirmReset').classList.remove('hidden');
      msg.style.color = 'var(--emerald)';
      msg.textContent = resp.message || 'Код для сброса пароля отправлен на почту.';
      msg.classList.remove('hidden');
    } catch (e) {
      msg.style.color = 'var(--danger)';
      msg.textContent = e.message;
      msg.classList.remove('hidden');
    }
  }

  async function confirmPasswordReset() {
    const email = (document.getElementById('deskResetEmail').value || '').trim();
    const code = (document.getElementById('deskResetCode').value || '').trim();
    const password = (document.getElementById('deskResetPass').value || '').trim();
    const msg = document.getElementById('deskResetMsg');
    msg.classList.add('hidden');
    try {
      const resp = await api('/api/auth/confirm_password_reset', {
        method: 'POST',
        body: JSON.stringify({ email, code, password }),
      });
      if (resp.data?.token) {
        try { localStorage.setItem('mishka_auth_token', resp.data.token); } catch (e) {}
      }
      if (resp.data) {
        enterWorkspace(resp.data);
        toast('Пароль обновлён');
        return;
      }
      msg.style.color = 'var(--emerald)';
      msg.textContent = 'Пароль успешно обновлён. Войдите с новым паролем.';
      msg.classList.remove('hidden');
    } catch (e) {
      msg.style.color = 'var(--danger)';
      msg.textContent = e.message;
      msg.classList.remove('hidden');
    }
  }

  async function loginPassword() {
    const email = (document.getElementById('deskLoginEmail').value || '').trim();
    const password = (document.getElementById('deskLoginPass').value || '').trim();
    const errEl = document.getElementById('deskAuthErr');
    errEl.classList.add('hidden');
    try {
      const resp = await api('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      if (resp.data?.token) {
        try { localStorage.setItem('mishka_auth_token', resp.data.token); } catch (e) {}
      }
      enterWorkspace(resp.data);
    } catch (e) {
      errEl.textContent = e.message;
      errEl.classList.remove('hidden');
    }
  }

  async function sendEmailOtp() {
    const email = (document.getElementById('deskOtpEmail').value || '').trim();
    const msg = document.getElementById('deskOtpMsg');
    msg.classList.add('hidden');
    try {
      const resp = await api('/api/auth/send_email_code', {
        method: 'POST',
        body: JSON.stringify({ email }),
      });
      document.getElementById('deskOtpStep2').classList.remove('hidden');
      document.getElementById('btnVerifyOtp').classList.remove('hidden');
      msg.style.color = 'var(--emerald)';
      msg.textContent = resp.message || 'Код отправлен на указанный Email.';
      msg.classList.remove('hidden');
    } catch (e) {
      msg.style.color = 'var(--danger)';
      msg.textContent = e.message;
      msg.classList.remove('hidden');
    }
  }

  async function verifyEmailOtp() {
    const payload = {
      email: (document.getElementById('deskOtpEmail').value || '').trim(),
      code: (document.getElementById('deskOtpCode').value || '').trim(),
      name: (document.getElementById('deskOtpName').value || '').trim(),
      phone: (document.getElementById('deskOtpPhone').value || '').trim(),
      password: (document.getElementById('deskOtpPass').value || '').trim(),
    };
    const msg = document.getElementById('deskOtpMsg');
    msg.classList.add('hidden');
    try {
      const resp = await api('/api/auth/verify_email_code', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      if (resp.data?.token) {
        try { localStorage.setItem('mishka_auth_token', resp.data.token); } catch (e) {}
      }
      if (resp.pending_approval) {
        msg.style.color = 'var(--amber)';
        msg.textContent = resp.message || 'Заявка отправлена и ожидает подтверждения администратором.';
        msg.classList.remove('hidden');
        return;
      }
      enterWorkspace(resp.data);
    } catch (e) {
      msg.style.color = 'var(--danger)';
      msg.textContent = e.message;
      msg.classList.remove('hidden');
    }
  }

  async function logout() {
    try { await api('/api/auth/logout', { method: 'POST' }); } catch (e) {}
    try { localStorage.removeItem('mishka_auth_token'); } catch (e) {}
    location.reload();
  }

  async function openInFullBrowser() {
    const tg = window.Telegram?.WebApp;
    let targetUrl = window.location.origin + '/desk';
    try {
      const resp = await api('/api/desk/browser_handoff', {
        method: 'POST',
        body: JSON.stringify({}),
      });
      if (resp && resp.url) targetUrl = resp.url;
    } catch (e) {}
    if (tg && typeof tg.openLink === 'function') {
      try {
        tg.openLink(targetUrl, { try_instant_view: false });
        return;
      } catch (e) {}
    }
    const w = window.open(targetUrl, '_blank', 'noopener');
    if (!w) window.location.href = targetUrl;
  }

  async function init() {
    if (window.deskTelegramReady) await window.deskTelegramReady;
    try {
      const saved = localStorage.getItem('mishka_desk_theme');
      applyTheme(saved || 'light');
    } catch (e) {
      applyTheme('light');
    }
    try {
      const tg = window.Telegram?.WebApp;
      if (tg) {
        tg.ready?.();
        tg.expand?.();
        if (typeof tg.requestFullscreen === 'function') {
          try { tg.requestFullscreen(); } catch (e) {}
        }
        if (tg.initData) {
          document.getElementById('tgBrowserBanner')?.classList.remove('hidden');
        }
      }
    } catch (e) {}

    bindGlobalSearch();

    // Бесшовный одноразовый вход при открытии из Telegram во внешнем браузере
    try {
      const params = new URLSearchParams(window.location.search);
      const fragment = new URLSearchParams(window.location.hash.slice(1));
      const handoff = (fragment.get('handoff') || params.get('handoff') || '').trim();
      if (handoff) {
        try { window.history.replaceState(null, '', '/desk'); } catch (e) {}
        const exch = await fetch('/api/desk/browser_handoff/exchange', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ handoff }),
        });
        if (exch.ok) {
          const exchData = await exch.json();
          if (exchData?.data?.token) {
            try { localStorage.setItem('mishka_auth_token', exchData.data.token); } catch (e) {}
          }
          if (exchData?.data) {
            enterWorkspace(exchData.data);
            return;
          }
        }
      }
    } catch (e) {}

    try {
      const me = await api('/api/auth/me');
      if (me.data) {
        enterWorkspace(me.data);
        return;
      }
    } catch (e) {}

    document.getElementById('deskLoading').classList.add('hidden');
    document.getElementById('deskAuth').classList.remove('hidden');
  }

  function enterWorkspace(actor) {
    state.actor = actor;
    state.role = String(actor.role || 'partner').toLowerCase();

    document.getElementById('deskLoading').classList.add('hidden');
    document.getElementById('deskAuth').classList.add('hidden');
    document.getElementById('deskApp').classList.remove('hidden');

    const name = actor.name || actor.email || 'Пользователь';
    const hour = new Date().getHours();
    const greet = hour < 12 ? 'Доброе утро' : (hour < 18 ? 'Добрый день' : 'Добрый вечер');
    document.getElementById('topbarGreeting').textContent = `${greet}, ${name.split(' ')[0]}!`;
    document.getElementById('topUserName').textContent = name;
    document.getElementById('topUserRole').textContent = roleLabel(state.role);
    document.getElementById('topAvatar').textContent = name.trim().charAt(0).toUpperCase() || 'М';
    if (actor.company) document.getElementById('sbCompanyName').textContent = actor.company;

    if (!window.Telegram?.WebApp?.initData) {
      document.getElementById('btnDeskLogout').classList.remove('hidden');
    }

    document.querySelectorAll('[data-roles]').forEach(el => {
      const roles = (el.getAttribute('data-roles') || '').split(',').map(s => s.trim());
      el.classList.toggle('hidden', !roles.includes(state.role));
    });

    const thSum = document.getElementById('thOrdersSum');
    if (thSum) thSum.classList.toggle('hidden', state.role === 'warehouse');

    const startView = state.role === 'admin' ? 'dashboard' : 'orders';
    navigate(startView);

    loadOrders(true);
    if (state.role === 'admin') {
      loadForemen();
    }
  }

  function navigate(view) {
    state.view = view;
    document.querySelectorAll('.desk-view').forEach(sec => sec.classList.add('hidden'));
    const target = document.getElementById('view-' + view);
    if (target) target.classList.remove('hidden');

    document.querySelectorAll('.nav-item[data-view]').forEach(btn => {
      const isAct = btn.getAttribute('data-view') === view;
      btn.classList.toggle('active', isAct && view !== 'stock');
      btn.classList.toggle('active-emerald', isAct && view === 'stock');
    });

    const sb = document.getElementById('deskSidebar');
    if (sb && window.innerWidth <= 860) sb.classList.remove('mobile-open');

    if (view === 'dashboard') loadDashboard();
    else if (view === 'orders') loadOrders();
    else if (view === 'clients') { closeClientDetail(); loadClients(); }
    else if (view === 'stock') loadStockSummary();
    else if (view === 'calculator') initCalculator();
    else if (view === 'dispatch') loadDispatch();
    else if (view === 'drafts') loadDrafts();
    else if (view === 'pricing') loadPricingView();
    else if (view === 'audit') loadAuditLog();
    else if (view === 'team') loadTeam();
  }

  async function loadDashboard() {
    const period = document.getElementById('dashPeriod')?.value || 'month';
    try {
      const data = await api(`/api/desk/dashboard?period=${encodeURIComponent(period)}`);
      state.dashData = data;
      renderDashboard(data);
    } catch (e) {
      toast('Ошибка загрузки дашборда: ' + e.message, true);
    }
  }

  function renderSpark(values, colorClass) {
    const arr = Array.isArray(values) && values.length ? values : [0, 0, 0, 0];
    const maxV = Math.max(...arr, 1);
    const maxIdx = arr.indexOf(Math.max(...arr));
    return `<div class="spark-bars">${arr.map((v, i) => {
      const h = Math.max(16, Math.round((v / maxV) * 100));
      const cls = i === maxIdx && v > 0 ? colorClass : '';
      return `<div class="spark-bar ${cls}" style="height:${h}%;" title="Неделя ${i + 1}: ${v}"></div>`;
    }).join('')}</div>`;
  }

  function deltaHtml(pct, label = 'к пред. периоду') {
    const n = Number(pct || 0);
    if (n > 0) return `<div class="kpi-delta up">↑ ${n}% ${label}</div>`;
    if (n < 0) return `<div class="kpi-delta down">↓ ${Math.abs(n)}% ${label}</div>`;
    return `<div class="kpi-delta flat">• 0% ${label}</div>`;
  }

  function renderSvgDonut(segments, centerTop, centerSub) {
    const total = segments.reduce((s, x) => s + Number(x.value || 0), 0);
    const r = 68;
    const c = 2 * Math.PI * r;
    let offset = 0;
    const circles = total > 0
      ? segments.filter(s => s.value > 0).map(seg => {
          const frac = seg.value / total;
          const dash = Math.max(0, frac * c - 3);
          const el = `<circle cx="90" cy="90" r="${r}" fill="none" stroke="${seg.color}" stroke-width="22"
            stroke-dasharray="${dash} ${c - dash}" stroke-dashoffset="${-offset}" transform="rotate(-90 90 90)">
            <title>${esc(seg.label)}: ${esc(seg.titleVal || seg.value)}</title></circle>`;
          offset += frac * c;
          return el;
        }).join('')
      : `<circle cx="90" cy="90" r="${r}" fill="none" stroke="var(--chart-track)" stroke-width="22"/>`;

    return `
      <svg width="180" height="180" viewBox="0 0 180 180">
        <circle cx="90" cy="90" r="${r}" fill="none" stroke="var(--chart-track)" stroke-width="22"/>
        ${circles}
        <text x="90" y="86" text-anchor="middle" fill="var(--text)" font-size="19" font-weight="800" class="tabular">${esc(centerTop)}</text>
        <text x="90" y="106" text-anchor="middle" fill="var(--text-muted)" font-size="11.5">${esc(centerSub)}</text>
      </svg>`;
  }

  function renderDashboard(data) {
    const k = data.kpi;
    const kpiHtml = [
      { title: 'Выручка', ico: '💰', val: fmtCompact(k.revenue.value), sub: deltaHtml(k.revenue.deltaPct), spark: renderSpark(k.revenue.spark, 'hi-lime') },
      { title: 'Активные заказы', ico: '📦', val: String(k.activeOrders.value), sub: deltaHtml(k.activeOrders.deltaPct, 'за период: ' + k.activeOrders.periodTotal), spark: renderSpark(k.activeOrders.spark, 'hi-red') },
      { title: 'Конверсия смет', ico: '🎯', val: `${k.conversionRate.value}%`, sub: `<div class="kpi-delta flat">Черновиков открыто: ${k.conversionRate.openDrafts}</div>`, spark: renderSpark(k.conversionRate.spark, 'hi-lime') },
      { title: 'Сумма в работе', ico: '💼', val: fmtCompact(k.pipelineValue.value), sub: `<div class="kpi-delta up">Оплачено: ${fmtCompact(k.revenue.paid)}</div>`, spark: renderSpark(k.pipelineValue.spark, 'hi-emerald') },
    ].map(card => `
      <div class="kpi-card">
        <div class="kpi-top"><span>${card.ico} ${card.title}</span></div>
        <div class="kpi-body">
          <div>
            <div class="kpi-value tabular">${card.val}</div>
            ${card.sub}
          </div>
          ${card.spark}
        </div>
      </div>`).join('');
    document.getElementById('dashKpiGrid').innerHTML = kpiHtml;

    const bLow = document.getElementById('badgeLowStock');
    if (bLow) {
      bLow.textContent = String(data.lowStockCount || 0);
      bLow.classList.toggle('hidden', !(data.lowStockCount > 0));
    }
    const bDr = document.getElementById('badgeDrafts');
    if (bDr) {
      const cnt = Number(data.draftStats?.total || 0);
      bDr.textContent = String(cnt);
      bDr.classList.toggle('hidden', cnt <= 0);
    }
    const bPend = document.getElementById('badgePendingPartners');
    if (bPend) {
      const pcnt = Number(data.pendingPartnersCount || 0);
      bPend.textContent = String(pcnt);
      bPend.classList.toggle('hidden', pcnt <= 0);
    }

    const periodLabels = { week: '7 дней', month: '30 дней', quarter: 'Квартал', year: String(data.year), all: 'Всё время' };
    document.getElementById('dashBreakdownPeriod').textContent = periodLabels[data.period] || data.period;
    const segs = (data.breakdown?.segments || []).map(s => ({
      label: s.label,
      value: s.amount,
      color: s.color,
      titleVal: fmtRub(s.amount),
      pct: s.pct,
    }));
    const donutSvg = renderSvgDonut(segs, fmtCompact(data.breakdown?.total || 0), periodLabels[data.period] || '');
    const legendHtml = `<div class="donut-legend">${segs.map(s => `
      <div class="legend-item">
        <span class="legend-left"><span class="legend-dot" style="background:${s.color}"></span>${esc(s.label)}</span>
        <strong class="tabular">${fmtCompact(s.value)}</strong>
      </div>`).join('')}</div>`;
    document.getElementById('dashDonutBox').innerHTML = donutSvg + legendHtml;

    renderMonthlyBars();

    const rows = data.activeDeals || [];
    const tbody = document.getElementById('dashActiveDealsBody');
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="muted" style="text-align:center; padding:26px;">Активных заказов пока нет</td></tr>';
      return;
    }
    tbody.innerHTML = rows.slice(0, 12).map(d => `
      <tr class="clickable" onclick="Desk.openOrderDrawer('${esc(d.id)}')">
        <td>
          <div style="font-weight:700;">#${esc(d.id)} · ${esc(d.clientName)}</div>
          <div class="muted" style="font-size:11.5px;">${esc(d.phone || d.email || '—')}</div>
        </td>
        <td class="tabular" style="font-weight:700;">${fmtRub(d.totalSum)}</td>
        <td>
          <div>${esc(d.deliveryType)}</div>
          <div class="muted" style="font-size:11.5px;">Собрано: ${d.collectedCount} / ${d.goodsCount} поз.</div>
        </td>
        <td>
          <div>${esc(d.assignedForemanName || 'Не назначен')}</div>
          <div class="muted" style="font-size:11.5px; max-width:220px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(d.deliveryAddress || '—')}</div>
        </td>
        <td class="tabular muted" style="font-size:12px;">${esc((d.createdAt || '').slice(0, 16) || '—')}</td>
        <td>${prioBadge(d.priority)}</td>
        <td>${statusBadge(d.internalStatus)}</td>
      </tr>`).join('');
  }

  function setChartMode(mode) {
    state.chartMode = mode;
    document.getElementById('chartModeRev').classList.toggle('active', mode === 'revenue');
    document.getElementById('chartModeCnt').classList.toggle('active', mode === 'orders');
    renderMonthlyBars();
  }

  function renderMonthlyBars() {
    const box = document.getElementById('dashBarChart');
    const monthly = state.dashData?.monthly || [];
    if (!box || !monthly.length) return;
    const isRev = state.chartMode === 'revenue';
    const vals = monthly.map(m => isRev ? Number(m.revenue || 0) : Number(m.orders || 0));
    const maxV = Math.max(...vals, 1);
    const curMonthIdx = new Date().getMonth();

    const ySteps = [maxV, maxV * 0.75, maxV * 0.5, maxV * 0.25, 0];
    const gridHtml = `<div class="bar-y-grid">${ySteps.map(v =>
      `<div class="bar-y-line"><span class="tabular" style="width:38px; text-align:right;">${isRev ? fmtCompact(v).replace(' ₽', '') : Math.round(v)}</span></div>`
    ).join('')}</div>`;

    const colsHtml = monthly.map((m, idx) => {
      const val = vals[idx];
      const h = val > 0 ? Math.max(6, Math.round((val / maxV) * 100)) : 3;
      const tip = isRev ? fmtCompact(val) : `${val} зак.`;
      const active = idx === curMonthIdx ? ' active' : '';
      return `
        <div class="bar-col${active}">
          <div class="bar-tip tabular">${tip}</div>
          <div class="bar-fill" style="height:${h}%;"></div>
          <span class="bar-lbl">${m.label}</span>
        </div>`;
    }).join('');
    box.innerHTML = gridHtml + colsHtml;
  }

  function exportOrdersCsv() {
    const st = document.getElementById('ordersStatusFilter')?.value || '';
    const q = document.getElementById('ordersSearch')?.value || '';
    downloadWithAuth(`/api/desk/export/orders.csv?status=${encodeURIComponent(st)}&q=${encodeURIComponent(q)}`, 'mishka_orders.csv');
  }

  function downloadAnalyticsXlsx() {
    downloadWithAuth('/api/admin/analytics/export.xlsx', 'mishka_analytics_report.xlsx');
  }

  async function downloadWithAuth(url, fallbackName) {
    try {
      const res = await fetch(url, { headers: authHeaders() });
      if (!res.ok) {
        let msg = `Ошибка ${res.status}`;
        try { const j = await res.json(); msg = j.message || msg; } catch (e) {}
        throw new Error(msg);
      }
      const blob = await res.blob();
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = fallbackName;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      toast('Файл скачан: ' + fallbackName);
    } catch (e) {
      toast('Ошибка выгрузки: ' + e.message, true);
    }
  }

  async function downloadMountingCard(orderId, fmt = 'xlsx', view = 'admin') {
    const ext = fmt === 'pdf' ? 'pdf' : 'xlsx';
    const prefix = view === 'foreman' ? 'Карточка_бригадира' : 'Карточка_монтажа';
    const fname = `${prefix}_${orderId}.${ext}`;
    const qView = view === 'foreman' ? '?view=foreman' : '';
    const directUrl = `/api/v2/orders/${encodeURIComponent(orderId)}/mounting_card.${ext}${qView}`;

    // Если открыто внутри Telegram WebView — выдаём временную ссылку во внешний браузер
    const tg = window.Telegram?.WebApp;
    if (tg && tg.initData && typeof tg.openLink === 'function') {
      try {
        const linkResp = await api(`/api/v2/orders/${encodeURIComponent(orderId)}/mounting_card/download_link`, {
          method: 'POST',
          body: JSON.stringify({ format: ext, view }),
        });
        if (linkResp && linkResp.url) {
          tg.openLink(linkResp.url, { try_instant_view: false });
          toast('Открываю скачивание: ' + (linkResp.filename || fname));
          return;
        }
      } catch (e) {}
    }
    await downloadWithAuth(directUrl, fname);
  }

  async function loadOrders(silent = false) {
    try {
      const resp = await api('/api/ios/orders');
      state.orders = Array.isArray(resp.data) ? resp.data : [];
      const activeCnt = state.orders.filter(o => ['active', 'completed'].includes(String(o.internalStatus || '').toLowerCase())).length;
      const b = document.getElementById('badgeOrders');
      if (b) {
        b.textContent = String(activeCnt);
        b.classList.toggle('hidden', activeCnt <= 0);
      }
      if (!silent || state.view === 'orders') renderOrdersTable();
    } catch (e) {
      if (!silent) toast('Ошибка загрузки заказов: ' + e.message, true);
    }
  }

  async function loadForemen() {
    try {
      const resp = await api('/api/v2/admin/foremen');
      state.foremen = Array.isArray(resp.data) ? resp.data : [];
    } catch (e) {}
  }

  function setOrdersQuickFilter(key) {
    state.ordersQuickFilter = key || 'all';
    document.querySelectorAll('[data-oqf]').forEach(b => b.classList.toggle('active', b.getAttribute('data-oqf') === state.ordersQuickFilter));
    renderOrdersTable();
  }

  function renderOrdersTable() {
    const tbody = document.getElementById('ordersTableBody');
    if (!tbody) return;
    const q = (document.getElementById('ordersSearch')?.value || '').trim().toLowerCase();
    const stFilter = (document.getElementById('ordersStatusFilter')?.value || '').trim().toLowerCase();
    const qf = state.ordersQuickFilter || 'all';
    const hideMoney = state.role === 'warehouse';

    // Update quick filter counters
    const allOrd = state.orders || [];
    const cWh = allOrd.filter(o => String(o.internalStatus || '').toLowerCase() === 'active' && !o.warehouseConfirmed).length;
    const cFm = allOrd.filter(o => ['active', 'completed'].includes(String(o.internalStatus || '').toLowerCase()) && !o.assignedForemanName).length;
    const cUnp = allOrd.filter(o => !['paid', 'cancelled'].includes(String(o.internalStatus || '').toLowerCase())).length;
    const setC = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v); };
    setC('oqfAll', allOrd.length);
    setC('oqfWh', cWh);
    setC('oqfFm', cFm);
    setC('oqfUnpaid', cUnp);

    const rows = allOrd.filter(o => {
      const st = String(o.internalStatus || '').toLowerCase();
      if (stFilter && st !== stFilter) return false;
      if (qf === 'await_wh' && !(st === 'active' && !o.warehouseConfirmed)) return false;
      if (qf === 'no_foreman' && !(['active', 'completed'].includes(st) && !o.assignedForemanName)) return false;
      if (qf === 'unpaid' && ['paid', 'cancelled'].includes(st)) return false;
      if (!q) return true;
      return `${o.id} ${o.clientName || ''} ${o.partnerName || ''} ${o.endClientName || ''} ${o.phone || ''} ${o.deliveryAddress || ''} ${o.assignedForemanName || ''}`.toLowerCase().includes(q);
    });

    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="${hideMoney ? 6 : 7}" class="muted" style="text-align:center; padding:28px;">Заказов по фильтру не найдено</td></tr>`;
      return;
    }

    tbody.innerHTML = rows.map(o => {
      const goods = (o.items || []).filter(it => !it.isWork && it.category !== 'delivery' && it.category !== 'bonus');
      const col = goods.filter(it => it.isCollected).length;
      const sumCell = hideMoney
        ? ''
        : `<td class="tabular" style="font-weight:700;">${o.totalSum != null ? fmtRub(o.totalSum) : '—'}</td>`;
      const canCard = state.role === 'admin' || state.role === 'foreman';
      const cardRoleView = state.role === 'foreman' ? 'foreman' : 'admin';
      const endClLine = o.endClientName
        ? `<div class="muted" style="font-size:11px;">🏠 Клиент: <b>${esc(o.endClientName)}</b>${o.customerPhone ? ' · ' + esc(o.customerPhone) : ''}</div>`
        : '';
      return `
        <tr class="clickable" onclick="Desk.openOrderDrawer('${esc(o.id)}')">
          <td>
            <div style="font-weight:700;">#${esc(o.id)} · ${esc(o.partnerName || o.clientName || 'Заказчик')}</div>
            <div class="muted" style="font-size:11.5px;">${esc(o.phone || '')}${o.partnerCompany ? ' · ' + esc(o.partnerCompany) : ''}</div>
            ${endClLine}
          </td>
          <td>
            <div class="tabular">Собрано: <b>${col} / ${goods.length}</b></div>
            <div class="muted" style="font-size:11.5px;">${o.warehouseConfirmed ? '✅ Резерв подтверждён' : '⏳ Ждёт склад'}</div>
          </td>
          ${sumCell}
          <td>
            <div>${esc(o.deliveryType || 'Самовывоз')}</div>
            <div class="muted" style="font-size:11.5px; max-width:240px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(o.deliveryAddress || o.deliveryInfo || '—')}</div>
          </td>
          <td>${esc(o.assignedForemanName || '—')}</td>
          <td>${statusBadge(o.internalStatus)}</td>
          <td class="text-right" style="white-space:nowrap;">
            ${(o.repeatParams && (state.role === 'admin' || state.role === 'partner')) ? `<button type="button" class="btn btn-sm" title="Повторить заказ в калькуляторе" onclick="event.stopPropagation();Desk.repeatOrderInCalc('${esc(o.id)}')">🔁</button>` : ''}
            ${canCard ? `<button type="button" class="btn btn-sm" title="Скачать карточку монтажа PDF" onclick="event.stopPropagation();Desk.downloadMountingCard('${esc(o.id)}','pdf','${cardRoleView}')">📄</button>
            <button type="button" class="btn btn-sm" title="Скачать карточку монтажа Excel" onclick="event.stopPropagation();Desk.downloadMountingCard('${esc(o.id)}','xlsx','${cardRoleView}')">📊</button>` : ''}
            <button type="button" class="btn btn-sm">Таймлайн →</button>
          </td>
        </tr>`;
    }).join('');
  }

  function revokeDrawerPhotoBlobs() {
    (state.photoBlobUrls || []).forEach(u => { try { URL.revokeObjectURL(u); } catch (e) {} });
    state.photoBlobUrls = [];
  }

  async function openOrderDrawer(orderId) {
    revokeDrawerPhotoBlobs();
    state.drawerOrderId = orderId;
    state.drawerMountingCard = null;
    state.drawerPhotos = [];
    document.getElementById('drawerBackdrop').classList.add('open');
    document.getElementById('orderDrawer').classList.add('open');
    document.getElementById('drawerOrderTitle').textContent = `Заказ #${orderId}`;
    document.getElementById('drawerOrderMeta').textContent = 'Загрузка таймлайна…';
    document.getElementById('drawerOrderBody').innerHTML = '<div class="muted">Загрузка данных заказа…</div>';

    try {
      const needCard = state.role === 'admin' || state.role === 'foreman';
      const [data, cardResp, photosResp] = await Promise.all([
        api(`/api/desk/orders/${encodeURIComponent(orderId)}/timeline`),
        needCard ? api(`/api/v2/orders/${encodeURIComponent(orderId)}/mounting_card`).catch(() => null) : Promise.resolve(null),
        needCard ? api(`/api/v2/orders/${encodeURIComponent(orderId)}/photos`).catch(() => null) : Promise.resolve(null),
      ]);
      state.drawerMountingCard = cardResp?.data || null;
      state.drawerPhotos = Array.isArray(photosResp?.data) ? photosResp.data : [];
      renderOrderDrawer(data, state.drawerMountingCard, state.drawerPhotos);
      if (state.drawerPhotos.length) hydrateDrawerPhotos(state.drawerPhotos);
    } catch (e) {
      document.getElementById('drawerOrderBody').innerHTML = `<div style="color:var(--danger);">${esc(e.message)}</div>`;
    }
  }

  function closeOrderDrawer() {
    document.getElementById('drawerBackdrop').classList.remove('open');
    document.getElementById('orderDrawer').classList.remove('open');
    revokeDrawerPhotoBlobs();
  }

  function renderOrderDrawer(data, mc = null, photos = []) {
    const o = data.order;
    const steps = data.steps || [];
    const isAdmin = state.role === 'admin';
    const isWh = state.role === 'warehouse' || isAdmin;
    const hideMoney = state.role === 'warehouse';

    document.getElementById('drawerOrderTitle').innerHTML = `Заказ #${esc(o.id)} ${statusBadge(o.internalStatus)}`;
    document.getElementById('drawerOrderMeta').textContent = `${o.clientName || 'Клиент'} · ${o.phone || ''} · ${o.createdAt || ''}`;

    const timelineHtml = `
      <div style="margin-bottom:18px;">
        <div style="font-weight:700; margin-bottom:10px;">Прогресс выполнения заказа</div>
        <div class="timeline">
          ${steps.map(s => {
            const ico = s.state === 'done' ? '✓' : (s.state === 'cancelled' ? '✕' : (s.state === 'current' ? '●' : '○'));
            return `
              <div class="tl-item ${esc(s.state)}">
                <div class="tl-dot">${ico}</div>
                <div class="tl-title">${esc(s.title)}</div>
                <div class="tl-time">${esc(s.time || '')}</div>
                <div class="tl-sub">${esc(s.subtitle || '')}</div>
              </div>`;
          }).join('')}
        </div>
      </div>`;

    const geoCoordsTxt = (o.deliveryLat != null && o.deliveryLon != null)
      ? `${Number(o.deliveryLat).toFixed(6)}, ${Number(o.deliveryLon).toFixed(6)}`
      : '';
    const addrRaw = o.deliveryAddress || o.deliveryInfo || '—';
    const addrDisplay = (geoCoordsTxt && !addrRaw.includes(Number(o.deliveryLat).toFixed(4)))
      ? `${addrRaw} (Геоточка: ${geoCoordsTxt})`
      : addrRaw;
    const summaryHtml = `
      <div class="card" style="padding:14px; margin-bottom:16px; background:var(--surface-2);">
        <div class="kv-grid">
          <div class="kv-k">B2B-партнёр</div><div class="kv-v">${esc(o.partnerName || o.clientName || '—')}${o.partnerCompany ? ' (' + esc(o.partnerCompany) + ')' : ''} · ${esc(o.phone || '—')}</div>
          ${(o.endClientName || o.customerPhone) ? `<div class="kv-k">Клиент (объект)</div><div class="kv-v"><b>${esc(o.endClientName || '—')}</b>${o.customerPhone ? ' · ' + esc(o.customerPhone) : ''}</div>` : ''}
          <div class="kv-k">Получение</div><div class="kv-v">${esc(o.deliveryType || '—')}</div>
          <div class="kv-k">Адрес объекта</div><div class="kv-v">${esc(addrDisplay)}</div>
          ${geoCoordsTxt ? `<div class="kv-k">Геоточка</div><div class="kv-v tabular"><code>${geoCoordsTxt}</code>${o.deliveryDistanceKm ? ` (${Math.round(Number(o.deliveryDistanceKm))} км)` : ''} · <a href="${esc(o.yandexNavURL || `https://yandex.ru/maps/?pt=${Number(o.deliveryLon).toFixed(6)},${Number(o.deliveryLat).toFixed(6)}&z=16&l=map`)}" target="_blank">Навигатор ↗</a> · <a href="https://yandex.ru/maps/?pt=${Number(o.deliveryLon).toFixed(6)},${Number(o.deliveryLat).toFixed(6)}&z=16&l=map" target="_blank">Карта ↗</a></div>` : ''}
          <div class="kv-k">Бригадир</div><div class="kv-v">${esc(o.assignedForemanName || 'Не назначен')}</div>
          ${hideMoney ? '' : `<div class="kv-k">Итого</div><div class="kv-v tabular" style="font-weight:800; font-size:15px;">${fmtRub(o.totalSum)} ${o.paymentMethod ? '· ' + esc(o.paymentMethod) : ''}</div>`}
        </div>
      </div>`;

    let actionsHtml = '<div style="display:flex; flex-wrap:wrap; gap:8px; margin-bottom:16px;">';
    if (isWh && !o.warehouseConfirmed && o.internalStatus === 'active') {
      actionsHtml += `<button type="button" class="btn btn-primary btn-sm" onclick="Desk.orderConfirmWarehouse('${esc(o.id)}')">✅ Подтвердить склад (резерв)</button>`;
    }
    if (isWh && o.warehouseConfirmed && o.internalStatus === 'active') {
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.orderCollectAll('${esc(o.id)}')">☑️ Собрать всё</button>`;
      actionsHtml += `<button type="button" class="btn btn-emerald btn-sm" onclick="Desk.orderUpdateStatus('${esc(o.id)}','completed')">📦 Заказ собран</button>`;
    }
    if (isAdmin && o.internalStatus !== 'paid' && o.internalStatus !== 'cancelled') {
      actionsHtml += `<button type="button" class="btn btn-emerald btn-sm" onclick="Desk.orderMarkPaid('${esc(o.id)}')">💳 Отметить оплаченным</button>`;
      actionsHtml += `<button type="button" class="btn btn-danger btn-sm" onclick="Desk.orderCancel('${esc(o.id)}')">✕ Отменить</button>`;
    }
    if (isAdmin) {
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.downloadMountingCard('${esc(o.id)}','pdf','admin')">📄 Карточка PDF</button>`;
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.downloadMountingCard('${esc(o.id)}','xlsx','admin')">📊 Карточка Excel</button>`;
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.downloadMountingCard('${esc(o.id)}','pdf','foreman')">👷 PDF бригадиру</button>`;
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.downloadMountingCard('${esc(o.id)}','xlsx','foreman')">👷 Excel бригадиру</button>`;
    } else if (state.role === 'foreman') {
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.downloadMountingCard('${esc(o.id)}','pdf','foreman')">📄 Карточка PDF</button>`;
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.downloadMountingCard('${esc(o.id)}','xlsx','foreman')">📊 Карточка Excel</button>`;
    }
    if (isAdmin && !['cancelled'].includes(String(o.internalStatus || '').toLowerCase())) {
      actionsHtml += `<button type="button" class="btn btn-primary btn-sm" onclick="Desk.openDispatchModalForOrder('${esc(o.id)}')">🚛 Назначить рейс</button>`;
    }
    if (o.repeatParams && (isAdmin || state.role === 'partner')) {
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.repeatOrderInCalc('${esc(o.id)}')">🔁 Повторить в калькуляторе</button>`;
    }
    actionsHtml += '</div>';

    let foremanHtml = '';
    if (isAdmin && state.foremen.length) {
      foremanHtml = `
        <div style="display:flex; gap:8px; align-items:center; margin-bottom:16px;">
          <select id="drawerForemanSel" class="select" style="flex:1; height:34px;">
            <option value="">Назначить бригадира…</option>
            ${state.foremen.map(f => `<option value="${esc(f.id)}" ${String(f.id) === String(o.assignedForemanId) ? 'selected' : ''}>${esc(f.name)} (${esc(f.phone || f.email || f.id)})</option>`).join('')}
          </select>
          <button type="button" class="btn btn-sm" onclick="Desk.assignForeman('${esc(o.id)}')">Назначить</button>
        </div>`;
    }

    const items = o.items || [];
    const canEditItems = isAdmin && !['paid', 'cancelled'].includes(String(o.internalStatus || '').toLowerCase());
    const itemsHtml = `
      <div style="font-weight:700; margin-bottom:8px;">Состав заказа (${items.length})</div>
      <div class="card" style="padding:8px 12px; margin-bottom:16px;">
        ${items.map((it, idx) => {
          const isDeliv = it.category === 'delivery' || it.itemKey === 'delivery_truck_fee';
          const canCheck = isWh && !it.isWork && !isDeliv && !['market','bonus'].includes(it.category) && o.internalStatus === 'active';
          const canEditThis = canEditItems && !isDeliv && it.category !== 'bonus';
          return `
            <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; padding:8px 0; border-bottom:1px solid var(--border);">
              <label style="display:flex; align-items:center; gap:9px; cursor:${canCheck ? 'pointer' : 'default'}; flex:1; min-width:0;">
                <input type="checkbox" ${it.isCollected ? 'checked' : ''} ${canCheck ? '' : 'disabled'} onchange="Desk.toggleOrderItem('${esc(o.id)}', ${idx})">
                <span style="font-size:13px; ${it.isCollected ? 'text-decoration:line-through; opacity:0.65;' : ''}">${esc(it.name)}</span>
              </label>
              <div style="display:flex; align-items:center; gap:8px; flex-shrink:0;">
                ${canEditThis ? `
                  <div class="item-inline-qty">
                    <button type="button" title="Уменьшить" onclick="Desk.changeOrderItemQty('${esc(o.id)}', ${idx}, ${Math.max(0, Number(it.qty || 1) - 1)})">−</button>
                    <button type="button" title="Увеличить" onclick="Desk.changeOrderItemQty('${esc(o.id)}', ${idx}, ${Number(it.qty || 1) + 1})">+</button>
                    <button type="button" title="Задать количество" onclick="Desk.promptOrderItemQty('${esc(o.id)}', ${idx}, ${Number(it.qty || 1)})">✎</button>
                    ${!it.isWork ? `<button type="button" class="del" title="Удалить позицию" onclick="Desk.removeOrderItem('${esc(o.id)}', ${idx})">🗑</button>` : ''}
                  </div>` : ''}
                <div class="tabular" style="font-size:12.5px; white-space:nowrap; text-align:right; min-width:74px;">
                  <b>${it.qty} ${esc(it.unit || 'шт')}</b>
                  ${(!hideMoney && it.price != null) ? `<div class="muted" style="font-size:11px;">${fmtRub(it.price * it.qty)}</div>` : ''}
                </div>
              </div>
            </div>`;
        }).join('')}
      </div>`;

    let mcEditorHtml = '';
    if (isAdmin) {
      const cardData = mc || {};
      const pmRaw = String(cardData.payment_method || o.paymentMethod || 'Наличные').trim();
      const pmLow = pmRaw.toLowerCase();
      const pmSel = (pmLow.includes('безнал') || pmLow === 'invoice')
        ? 'Безнал'
        : ((pmLow.includes('перевод') || pmLow === 'bank_transfer') ? 'Перевод' : 'Наличные');
      const totalVal = Number(cardData.total_sum ?? o.totalSum ?? 0);
      const prepayVal = Number(cardData.prepayment ?? o.paidConfirmed ?? 0);
      const salVal = (cardData.foreman_salary !== null && cardData.foreman_salary !== undefined && cardData.foreman_salary !== '')
        ? cardData.foreman_salary : '';
      const officeVal = (cardData.to_office_manual !== null && cardData.to_office_manual !== undefined && cardData.to_office_manual !== '')
        ? cardData.to_office_manual : '';
      const clientNameVal = cardData.end_client_name || o.endClientName || '';
      const clientPhoneVal = cardData.end_client_name
        ? (cardData.client_phone === '—' ? '' : (cardData.client_phone || o.customerPhone || ''))
        : (o.customerPhone || '');
      const mountDateVal = cardData.mounting_date || '';
      const cleanAddrVal = cardData.address_clean || o.deliveryAddress || '';
      const geoVal = cardData.geopoint || geoCoordsTxt || '';
      const fmNoteVal = cardData.foreman_note || o.assignedForemanName || '';
      const partnerNameVal = o.partnerName || o.clientName || '';

      mcEditorHtml = `
        <div class="mc-editor-card">
          <div class="mc-editor-head" onclick="Desk.toggleDrawerMcEditor()">
            <div style="display:flex; align-items:center; gap:8px;">
              <span style="font-weight:800; font-size:13.5px;">✏️ Редактирование монтажной карточки</span>
              <span class="badge badge-blue">Оплата · ЗП · Клиент</span>
            </div>
            <span id="drawerMcChevron" class="muted" style="font-size:12px;">▾</span>
          </div>
          <div id="drawerMcBody" class="mc-editor-body">
            <div id="drawerMcLiveBanner" class="mc-live-banner tabular" data-total="${totalVal}"></div>

            <div class="mc-editor-grid">
              <div>
                <label class="field-label">Способ оплаты</label>
                <select id="dmcPayMethod" class="select" onchange="Desk.updateDrawerMcPreview()">
                  <option value="Наличные"${pmSel === 'Наличные' ? ' selected' : ''}>Наличные</option>
                  <option value="Безнал"${pmSel === 'Безнал' ? ' selected' : ''}>Безнал (Оплата без нал)</option>
                  <option value="Перевод"${pmSel === 'Перевод' ? ' selected' : ''}>Перевод</option>
                </select>
              </div>
              <div>
                <label class="field-label">Предоплата получена (₽)</label>
                <input id="dmcPrepayment" class="input tabular" type="number" min="0" step="100" value="${prepayVal}" oninput="Desk.updateDrawerMcPreview()">
              </div>
              <div>
                <label class="field-label">ЗП бригадира (₽)</label>
                <input id="dmcForemanSalary" class="input tabular" type="number" min="0" step="500" placeholder="Вручную" value="${esc(salVal)}">
              </div>
              <div>
                <label class="field-label">Отдать в офис вручную (₽)</label>
                <input id="dmcToOffice" class="input tabular" type="number" min="0" step="100" placeholder="Авто = остаток" value="${esc(officeVal)}" oninput="Desk.updateDrawerMcPreview()">
              </div>
            </div>

            <div class="mc-editor-grid">
              <div>
                <label class="field-label">Клиент (конечный заказчик)</label>
                <input id="dmcClientName" class="input" type="text" placeholder="Имя клиента на объекте" value="${esc(clientNameVal)}">
              </div>
              <div>
                <label class="field-label">Телефон клиента (на объекте)</label>
                <input id="dmcClientPhone" class="input" type="text" placeholder="+7 (___) ___-__-__" value="${esc(clientPhoneVal)}">
              </div>
              <div>
                <label class="field-label">Дата и время монтажа</label>
                <input id="dmcMountDate" class="input" type="text" placeholder="20.12.2026 10:00" value="${esc(mountDateVal)}">
              </div>
              <div>
                <label class="field-label">Геоточка (широта, долгота)</label>
                <input id="dmcGeopoint" class="input tabular" type="text" placeholder="56.733300, 37.166700" value="${esc(geoVal)}">
              </div>
            </div>

            <div>
              <label class="field-label">Адрес объекта</label>
              <input id="dmcAddress" class="input" type="text" style="height:34px; font-size:12.5px;" placeholder="МО, район, населённый пункт…" value="${esc(cleanAddrVal)}">
            </div>

            <div class="mc-editor-grid">
              <div>
                <label class="field-label">B2B-партнёр (кто оформил)</label>
                <input id="dmcPartnerName" class="input" type="text" value="${esc(partnerNameVal)}">
              </div>
              <div>
                <label class="field-label">Бригадир / примечание</label>
                <input id="dmcForemanNote" class="input" type="text" placeholder="Имя бригадира или заметка" value="${esc(fmNoteVal)}">
              </div>
            </div>

            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-top:4px;">
              <span class="muted" style="font-size:11.5px;">Сохранение сразу обновит PDF, Excel и карточку бригадира</span>
              <button type="button" id="btnSaveDrawerMc" class="btn btn-primary btn-sm" onclick="Desk.saveDrawerMountingCard('${esc(o.id)}')">💾 Сохранить карточку</button>
            </div>
          </div>
        </div>`;
    }

    // QR-код самовывоза и маршрут до склада (для партнёра и админа)
    let qrPickupHtml = '';
    const isPickupOrder = String(o.deliveryType || '').toLowerCase().includes('самовывоз') || !o.deliveryAddress;
    if ((state.role === 'partner' || isAdmin) && o.pickupQrURL && isPickupOrder) {
      const readyLabel = o.internalStatus === 'completed'
        ? '<span class="badge badge-green">✅ Собран и готов к выдаче</span>'
        : (o.internalStatus === 'paid'
          ? '<span class="badge badge-green">✅ Выдан и оплачен</span>'
          : '<span class="badge badge-amber">⏳ Собирается на складе</span>');
      qrPickupHtml = `
        <div class="qr-pickup-card">
          <img class="qr-pickup-img" src="${esc(o.pickupQrURL)}" alt="QR заказа #${esc(o.id)}">
          <div style="min-width:0; flex:1;">
            <div style="font-weight:800; font-size:14px; margin-bottom:4px;">QR-код самовывоза #${esc(o.id)}</div>
            <div style="margin-bottom:6px;">${readyLabel}</div>
            <div class="muted" style="font-size:12px; margin-bottom:8px;">Покажите QR-код кладовщику в п. Некрасовский для быстрой выдачи.</div>
            <a href="${WAREHOUSE_ROUTE_URL}" target="_blank" class="btn btn-sm">🗺 Маршрут до склада (Яндекс)</a>
          </div>
        </div>`;
    }

    // Отчёты по наличным от бригадира (подтверждение администратором)
    let cashReportsHtml = '';
    const cashReports = Array.isArray(mc?.cash_reports) ? mc.cash_reports : [];
    if ((isAdmin || state.role === 'foreman') && cashReports.length) {
      cashReportsHtml = `
        <div class="card" style="padding:14px; margin-bottom:16px; background:var(--surface-2);">
          <div style="font-weight:800; font-size:13.5px; margin-bottom:10px;">💵 Отчёты о получении наличных (${cashReports.length})</div>
          ${cashReports.map(r => {
            const isConf = r.status === 'confirmed';
            return `
              <div class="cash-rep-row">
                <div style="min-width:0;">
                  <div class="tabular" style="font-weight:700; font-size:13.5px;">${fmtRub(r.amount)} ${isConf ? '<span class="badge badge-green">Подтверждено</span>' : '<span class="badge badge-amber">Ждёт подтверждения</span>'}</div>
                  <div class="muted" style="font-size:11.5px; margin-top:2px;">${esc(r.reported_by || 'Бригадир')} · ${esc(r.created_at || '')}${r.comment ? ' · ' + esc(r.comment) : ''}</div>
                  ${isConf && r.confirmed_by ? `<div class="muted" style="font-size:11px;">Подтвердил: ${esc(r.confirmed_by)} (${esc(r.confirmed_at || '')})</div>` : ''}
                </div>
                ${(isAdmin && !isConf) ? `<button type="button" class="btn btn-emerald btn-sm" onclick="Desk.confirmCashReport('${esc(o.id)}', '${esc(r.report_id)}')">✅ Подтвердить</button>` : ''}
              </div>`;
          }).join('')}
        </div>`;
    }

    // Фотоотчёты бригадира (5 этапов)
    let photosHtml = '';
    if (isAdmin || state.role === 'foreman') {
      const stageBlocks = PHOTO_STAGES.map(st => {
        const list = (photos || []).filter(p => String(p.stage || '') === st.key);
        if (!list.length) {
          return `<div class="photo-stage-group"><div class="photo-stage-title"><span>${esc(st.label)}</span><span class="badge badge-gray">0 фото</span></div></div>`;
        }
        return `
          <div class="photo-stage-group">
            <div class="photo-stage-title"><span>${esc(st.label)}</span><span class="badge badge-green">${list.length} фото</span></div>
            <div class="photo-grid">
              ${list.map(p => `
                <div class="photo-thumb" onclick="Desk.openPhotoLightbox('${esc(p.media_id)}', '${esc(st.label + (p.comment ? ' · ' + p.comment : ''))}')">
                  <img id="pthumb_${esc(p.media_id)}" alt="${esc(p.filename || st.label)}" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">
                </div>`).join('')}
            </div>
          </div>`;
      }).join('');
      const otherPhotos = (photos || []).filter(p => !PHOTO_STAGES.some(st => st.key === String(p.stage || '')));
      const otherHtml = otherPhotos.length ? `
        <div class="photo-stage-group">
          <div class="photo-stage-title"><span>Прочие фото</span><span class="badge badge-blue">${otherPhotos.length}</span></div>
          <div class="photo-grid">
            ${otherPhotos.map(p => `
              <div class="photo-thumb" onclick="Desk.openPhotoLightbox('${esc(p.media_id)}', '${esc(p.comment || p.filename || 'Фото')}')">
                <img id="pthumb_${esc(p.media_id)}" alt="${esc(p.filename || 'Фото')}" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">
              </div>`).join('')}
          </div>
        </div>` : '';

      photosHtml = `
        <div class="card" style="padding:14px; margin-bottom:16px; background:var(--surface-2);">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
            <span style="font-weight:800; font-size:13.5px;">📸 Фотоотчёты бригадира (5 этапов)</span>
            <span class="badge badge-blue">${(photos || []).length} фото</span>
          </div>
          ${stageBlocks}${otherHtml}
        </div>`;
    }

    document.getElementById('drawerOrderBody').innerHTML = `
      <div class="order-layout">
        <div class="order-overview">
          <div>${summaryHtml}${qrPickupHtml}${actionsHtml}${foremanHtml}${cashReportsHtml}</div>
          <div class="order-progress">${timelineHtml}</div>
        </div>
        <div>${mcEditorHtml}${itemsHtml}${photosHtml}</div>
      </div>`;
    if (isAdmin || state.role === 'foreman') {
      orderLines(document.getElementById('drawerOrderBody'), o.id, authHeaders, async () => {
        await loadOrders(true);
        await openOrderDrawer(o.id);
      });
    }
    if (isAdmin) updateDrawerMcPreview();
  }

  function toggleDrawerMcEditor() {
    const body = document.getElementById('drawerMcBody');
    const chev = document.getElementById('drawerMcChevron');
    if (!body) return;
    const hidden = body.classList.toggle('hidden');
    if (chev) chev.textContent = hidden ? '▸' : '▾';
  }

  function updateDrawerMcPreview() {
    const banner = document.getElementById('drawerMcLiveBanner');
    if (!banner) return;
    const total = Number(banner.getAttribute('data-total') || 0);
    const pm = document.getElementById('dmcPayMethod')?.value || 'Наличные';
    const prepay = Math.max(0, Number(document.getElementById('dmcPrepayment')?.value || 0));
    const officeRaw = (document.getElementById('dmcToOffice')?.value || '').trim();
    const isCashless = pm === 'Безнал';
    const toCollect = Math.max(0, Math.round((total - prepay) * 100) / 100);
    const toOffice = officeRaw !== '' && Number.isFinite(Number(officeRaw)) ? Number(officeRaw) : toCollect;

    if (isCashless) {
      banner.innerHTML = `<span>📑 Безналичная оплата</span><span>Забрать бригадиру: Оплата без нал · В офис: Оплата без нал</span>`;
    } else {
      banner.innerHTML = `<span>💵 Забрать бригадиру: ${fmtRub(toCollect)}</span><span>🏛 Отдать в офис: ${fmtRub(toOffice)}</span>`;
    }
  }

  async function saveDrawerMountingCard(orderId) {
    const btn = document.getElementById('btnSaveDrawerMc');
    const salRaw = (document.getElementById('dmcForemanSalary')?.value || '').trim();
    const officeRaw = (document.getElementById('dmcToOffice')?.value || '').trim();
    const payload = {
      payment_method: document.getElementById('dmcPayMethod')?.value || 'Наличные',
      prepayment: Math.max(0, Number(document.getElementById('dmcPrepayment')?.value || 0)),
      foreman_salary: salRaw === '' ? '' : Number(salRaw),
      to_office_manual: officeRaw === '' ? '' : Number(officeRaw),
      end_client_name: (document.getElementById('dmcClientName')?.value || '').trim(),
      client_phone: (document.getElementById('dmcClientPhone')?.value || '').trim(),
      mounting_date: (document.getElementById('dmcMountDate')?.value || '').trim(),
      address: (document.getElementById('dmcAddress')?.value || '').trim(),
      geopoint: (document.getElementById('dmcGeopoint')?.value || '').trim(),
      partner_name: (document.getElementById('dmcPartnerName')?.value || '').trim(),
      foreman_note: (document.getElementById('dmcForemanNote')?.value || '').trim(),
    };

    if (btn) { btn.disabled = true; btn.textContent = 'Сохранение…'; }
    try {
      await api(`/api/v2/orders/${encodeURIComponent(orderId)}/mounting_card`, {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      toast('Монтажная карточка сохранена (PDF/Excel обновлены)');
      await openOrderDrawer(orderId);
      loadOrders(true);
      if (state.view === 'dashboard') loadDashboard();
    } catch (e) {
      toast('Ошибка сохранения карточки: ' + e.message, true);
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = '💾 Сохранить карточку'; }
    }
  }

  async function orderConfirmWarehouse(orderId) {
    try {
      await api('/api/admin/confirm_warehouse', { method: 'POST', body: JSON.stringify({ order_id: orderId }) });
      toast('Склад подтвердил заказ и зарезервировал позиции');
      await openOrderDrawer(orderId);
      loadOrders(true);
    } catch (e) { toast(e.message, true); }
  }

  async function toggleOrderItem(orderId, idx) {
    try {
      await api('/api/admin/toggle_item', { method: 'POST', body: JSON.stringify({ order_id: orderId, item_index: idx }) });
      await openOrderDrawer(orderId);
      loadOrders(true);
    } catch (e) { toast(e.message, true); }
  }

  async function orderCollectAll(orderId) {
    try {
      await api(`/api/orders/${encodeURIComponent(orderId)}/pickup_collect_all`, { method: 'POST', body: JSON.stringify({}) });
      toast('Все позиции отмечены собранными');
      await openOrderDrawer(orderId);
      loadOrders(true);
    } catch (e) { toast(e.message, true); }
  }

  async function orderUpdateStatus(orderId, status, extra = {}) {
    try {
      await api('/api/admin/update_order', { method: 'POST', body: JSON.stringify({ order_id: orderId, status, ...extra }) });
      toast('Статус заказа обновлён');
      await openOrderDrawer(orderId);
      loadOrders(true);
      if (state.view === 'dashboard') loadDashboard();
    } catch (e) { toast(e.message, true); }
  }

  function orderMarkPaid(orderId) {
    const pm = prompt('Способ оплаты (например: Наличные, Карта, Безнал / Счёт):', 'Безнал / Счёт');
    if (pm === null) return;
    orderUpdateStatus(orderId, 'paid', { payment_type: pm || 'Оплачено' });
  }

  function orderCancel(orderId) {
    const reason = prompt('Укажите обязательную причину отмены заказа:');
    if (!reason || !reason.trim()) return;
    orderUpdateStatus(orderId, 'cancelled', { cancel_reason: reason.trim() });
  }

  async function assignForeman(orderId) {
    const fid = document.getElementById('drawerForemanSel')?.value || '';
    if (!fid) return toast('Выберите бригадира', true);
    const fm = state.foremen.find(x => String(x.id) === String(fid));
    try {
      await api(`/api/v2/orders/${encodeURIComponent(orderId)}/assign_foreman`, {
        method: 'POST',
        body: JSON.stringify({ foreman_id: fid, foreman_name: fm?.name || '' }),
      });
      toast('Бригадир назначен');
      await openOrderDrawer(orderId);
      loadOrders(true);
    } catch (e) { toast(e.message, true); }
  }

  async function loadClients() {
    try {
      const resp = await api('/api/desk/clients');
      state.clients = Array.isArray(resp.data) ? resp.data : [];
      renderClientsTable();
    } catch (e) { toast('Ошибка загрузки клиентов: ' + e.message, true); }
  }

  function setClientsQuickFilter(key) {
    state.clientsQuickFilter = key || 'all';
    document.querySelectorAll('[data-cqf]').forEach(b => b.classList.toggle('active', b.getAttribute('data-cqf') === state.clientsQuickFilter));
    renderClientsTable();
  }

  function renderClientsTable() {
    const tbody = document.getElementById('clientsTableBody');
    if (!tbody) return;
    const q = (document.getElementById('clientsSearch')?.value || '').trim().toLowerCase();
    const cqf = state.clientsQuickFilter || 'all';
    const pendCnt = state.clients.filter(c => c.approvalStatus === 'pending').length;
    const elAll = document.getElementById('cqfAll'); if (elAll) elAll.textContent = String(state.clients.length);
    const elP = document.getElementById('cqfPending'); if (elP) elP.textContent = String(pendCnt);
    const bPend = document.getElementById('badgePendingPartners');
    if (bPend) { bPend.textContent = String(pendCnt); bPend.classList.toggle('hidden', pendCnt <= 0); }

    const rows = state.clients.filter(c => {
      if (cqf === 'pending' && c.approvalStatus !== 'pending') return false;
      if (!q) return true;
      return `${c.name} ${c.company} ${c.email} ${c.phone} ${c.id}`.toLowerCase().includes(q);
    });
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="muted" style="text-align:center; padding:26px;">Клиенты не найдены</td></tr>';
      return;
    }
    tbody.innerHTML = rows.map(c => {
      const appr = c.approvalStatus === 'pending'
        ? '<span class="badge badge-amber">Ожидает B2B</span>'
        : (c.approvalStatus === 'rejected' ? '<span class="badge badge-red">Отклонён</span>' : '<span class="badge badge-green">Активен</span>');
      const disc = c.discountPct ? `<span class="badge badge-blue tabular">${c.discountPct > 0 ? '+' : ''}${c.discountPct}%</span>` : '<span class="muted">0%</span>';
      return `
        <tr class="clickable" onclick="Desk.openClientDetail('${encodeURIComponent(c.key)}')">
          <td>
            <div style="font-weight:700;">${esc(c.name)}</div>
            <div class="muted" style="font-size:11.5px;">${esc(c.company || (c.id ? 'ID ' + c.id : 'Частный заказчик'))}</div>
          </td>
          <td>
            <div>${esc(c.phone || '—')}</div>
            <div class="muted" style="font-size:11.5px;">${esc(c.email || '—')}</div>
          </td>
          <td>${appr}</td>
          <td>${disc}</td>
          <td class="tabular"><b>${c.ordersCount}</b> ${c.draftsCount ? `<span class="muted">(+${c.draftsCount} черн.)</span>` : ''}</td>
          <td class="tabular" style="font-weight:700;">${fmtRub(c.totalRevenue)}</td>
          <td class="tabular muted" style="font-size:12px;">${esc((c.lastOrderAt || '').slice(0, 16) || '—')}</td>
        </tr>`;
    }).join('');
  }

  async function openClientDetail(encodedKey) {
    document.getElementById('clientsListMode').classList.add('hidden');
    document.getElementById('clientDetailMode').classList.remove('hidden');
    try {
      const data = await api(`/api/desk/clients/${encodedKey}`);
      state.currentClient = data;
      renderClientDetail(data);
    } catch (e) {
      toast('Ошибка загрузки карточки: ' + e.message, true);
      closeClientDetail();
    }
  }

  function closeClientDetail() {
    document.getElementById('clientDetailMode')?.classList.add('hidden');
    document.getElementById('clientsListMode')?.classList.remove('hidden');
  }

  function renderClientDetail(data) {
    const c = data.client;
    document.getElementById('cdHeaderTitle').textContent = `${c.name}${c.company ? ' · ' + c.company : ''}`;
    document.getElementById('cdName').textContent = c.name;
    document.getElementById('cdCompany').textContent = c.company || 'Без указания юрлица';
    document.getElementById('cdLogo').textContent = (c.company || c.name || 'К').trim().charAt(0).toUpperCase();
    document.getElementById('cdRoleBadge').textContent = c.approvalStatus === 'pending' ? 'Ожидает подтверждения' : 'B2B Партнёр';

    let actHtml = '';
    if (c.approvalStatus === 'pending' && c.id) {
      actHtml += `<button type="button" class="btn btn-emerald btn-sm" onclick="Desk.moderatePartner('${esc(c.id)}', true)">✓ Одобрить партнёра</button>`;
      actHtml += `<button type="button" class="btn btn-danger btn-sm" onclick="Desk.moderatePartner('${esc(c.id)}', false)">✕ Отклонить</button>`;
    }
    document.getElementById('cdHeaderActions').innerHTML = actHtml;

    document.getElementById('cdProfileKv').innerHTML = `
      <div class="kv-k">Телефон</div><div class="kv-v">${esc(c.phone || '—')}</div>
      <div class="kv-k">Email</div><div class="kv-v">${esc(c.email || '—')}</div>
      <div class="kv-k">Telegram / ID</div><div class="kv-v tabular">${esc(c.id || '—')}</div>
      <div class="kv-k">Выручка всего</div><div class="kv-v tabular" style="font-weight:700;">${fmtRub(data.totals.totalRevenue)} (оплачено ${fmtRub(data.totals.paidRevenue)})</div>
    `;

    document.getElementById('cdDiscountInput').value = c.discountPct || 0;
    document.getElementById('cdDiscountNote').value = c.discountNote || '';

    const addrs = c.addresses || [];
    document.getElementById('cdAddressesList').innerHTML = addrs.length
      ? addrs.map(a => `<div style="margin-bottom:6px;">📍 ${esc(a.address)} ${a.yandexNavURL ? `· <a href="${esc(a.yandexNavURL)}" target="_blank">Открыть на карте</a>` : ''}</div>`).join('')
      : '<span class="muted">Адреса доставки появятся после первого заказа</span>';

    switchClientTab('orders');
  }

  function switchClientTab(tab) {
    state.clientTab = tab;
    document.querySelectorAll('[data-cdtab]').forEach(b => b.classList.toggle('active', b.getAttribute('data-cdtab') === tab));
    const box = document.getElementById('cdTabContent');
    const data = state.currentClient;
    if (!box || !data) return;

    if (tab === 'orders') {
      const ords = data.orders || [];
      if (!ords.length) { box.innerHTML = '<div class="muted" style="padding:16px;">Заказов ещё нет</div>'; return; }
      box.innerHTML = `
        <div class="table-scroll">
          <table class="data-table">
            <thead><tr><th>Дата</th><th>№</th><th>Статус</th><th>Доставка / Адрес</th><th>Товары</th><th>Работы</th><th class="text-right">Итого</th></tr></thead>
            <tbody>
              ${ords.map(o => `
                <tr class="clickable" onclick="Desk.openOrderDrawer('${esc(o.id)}')">
                  <td class="tabular muted">${esc((o.createdAt || '').slice(0, 16) || '—')}</td>
                  <td style="font-weight:700;">#${esc(o.id)}</td>
                  <td>${statusBadge(o.status)}</td>
                  <td>${esc(o.deliveryAddress || o.deliveryType || '—')}</td>
                  <td class="tabular">${fmtRub(o.goodsSubtotal)}</td>
                  <td class="tabular">${fmtRub(o.worksSubtotal)}</td>
                  <td class="tabular text-right" style="font-weight:700;">${fmtRub(o.totalSum)}</td>
                </tr>`).join('')}
            </tbody>
            <tfoot>
              <tr style="background:var(--surface-2); font-weight:800;">
                <td colspan="6">Итого по контрагенту (${data.totals.ordersCount} зак., оплачено ${fmtRub(data.totals.paidRevenue)})</td>
                <td class="tabular text-right">${fmtRub(data.totals.totalRevenue)}</td>
              </tr>
            </tfoot>
          </table>
        </div>`;
    } else if (tab === 'drafts') {
      const drs = data.drafts || [];
      if (!drs.length) { box.innerHTML = '<div class="muted" style="padding:16px;">Открытых черновиков нет</div>'; return; }
      box.innerHTML = drs.map(d => `
        <div style="display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid var(--border);">
          <div><b>${esc(d.title)}</b> <span class="muted">(${d.itemsCount} поз., напоминаний: ${d.reminderStage}/3)</span></div>
          <div class="tabular" style="font-weight:700;">${fmtRub(d.totalSum)}</div>
        </div>`).join('');
    } else {
      const files = data.files || [];
      if (!files.length) { box.innerHTML = '<div class="muted" style="padding:16px;">Файлов пока нет</div>'; return; }
      box.innerHTML = files.map(f => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:9px 0; border-bottom:1px solid var(--border);">
          <div>📄 <b>${esc(f.title)}</b> <span class="muted" style="font-size:12px;">${esc((f.date || '').slice(0, 16))}</span></div>
          <button type="button" class="btn btn-sm" onclick="Desk.downloadWithAuth('${esc(f.url)}', 'order_${esc(f.orderId)}.${f.type === 'mounting_pdf' ? 'pdf' : 'xlsx'}')">Скачать</button>
        </div>`).join('');
    }
  }

  async function saveClientDiscount() {
    const c = state.currentClient?.client;
    if (!c) return;
    const target = c.id || c.email || c.phone;
    if (!target) return toast('Нет идентификатора клиента (ID / Email / Телефон)', true);
    const pct = Number(document.getElementById('cdDiscountInput').value || 0);
    const note = (document.getElementById('cdDiscountNote').value || '').trim();
    try {
      await api('/api/admin/user_discount', {
        method: 'POST',
        body: JSON.stringify({ action: 'set', target_telegram_id: target, percent: pct, note }),
      });
      toast('Персональная скидка сохранена');
      loadClients();
    } catch (e) { toast(e.message, true); }
  }

  async function moderatePartner(userId, approve) {
    try {
      const ep = approve ? `/api/v2/admin/partners/${userId}/approve` : `/api/v2/admin/partners/${userId}/reject`;
      const body = approve ? {} : { reason: prompt('Причина отклонения:') || '' };
      await api(ep, { method: 'POST', body: JSON.stringify(body) });
      toast(approve ? 'Партнёр одобрен' : 'Заявка отклонена');
      if (state.currentClient?.client?.key) openClientDetail(encodeURIComponent(state.currentClient.client.key));
      loadClients();
    } catch (e) { toast(e.message, true); }
  }

  async function loadStockSummary() {
    try {
      const data = await api('/api/desk/stock/summary');
      state.stockSummary = data;
      renderStockView(data);
    } catch (e) { toast('Ошибка загрузки склада: ' + e.message, true); }
  }

  function renderStockView(data) {
    const k = data.kpi;
    const kpiCards = [
      { ico: '📑', num: k.totalReservations, lbl: 'Всего резервов' },
      { ico: '✅', num: k.activeReservations, lbl: `Активные (${k.activeUnits} ед.)` },
      { ico: '🚛', num: k.committedReservations, lbl: 'Отгружено / списано' },
      { ico: '⚠️', num: k.lowStockCount, lbl: `Дефицит (из ${k.trackedSkus} учт.)` },
    ];
    document.getElementById('stockKpiGrid').innerHTML = kpiCards.map(c => `
      <div class="kpi-card" style="flex-direction:row; align-items:center; gap:14px;">
        <div class="stock-kpi-icon">${c.ico}</div>
        <div>
          <div class="kpi-value tabular" style="font-size:24px;">${c.num}</div>
          <div class="muted" style="font-size:12.5px; margin-top:2px;">${c.lbl}</div>
        </div>
      </div>`).join('');

    const donut = data.donut || [];
    const svg = renderSvgDonut(donut, String(k.totalReservations), 'Резервов');
    const leg = `<div class="donut-legend" style="grid-template-columns:1fr;">${donut.map(d => `
      <div class="legend-item">
        <span class="legend-left"><span class="legend-dot" style="background:${d.color}"></span>${esc(d.label)}</span>
        <strong class="tabular">${d.value}</strong>
      </div>`).join('')}</div>`;
    document.getElementById('stockDonutBox').innerHTML = svg + leg;

    document.getElementById('stockResCountBadge').textContent = String((data.reservations || []).length);
    const thAct = document.getElementById('thStockAction');
    if (thAct) thAct.classList.toggle('hidden', state.role !== 'admin');

    renderStockTables();
  }

  function renderStockTables() {
    const data = state.stockSummary;
    if (!data) return;
    const q = (document.getElementById('stockSearch')?.value || '').trim().toLowerCase();
    const cat = (document.getElementById('stockCatFilter')?.value || '').trim().toLowerCase();
    const lowOnly = !!document.getElementById('stockLowOnly')?.checked;
    const isAdmin = state.role === 'admin';

    const resRows = (data.reservations || []).filter(r => !q || `${r.orderId} ${r.sku} ${r.name} ${r.clientName}`.toLowerCase().includes(q));
    const resBody = document.getElementById('stockReservationsBody');
    resBody.innerHTML = resRows.length
      ? resRows.slice(0, 60).map(r => {
          const stBadge = r.state === 'reserved'
            ? '<span class="badge badge-green">Активен</span>'
            : (r.state === 'committed' ? '<span class="badge badge-blue">Отгружен</span>' : '<span class="badge badge-gray">Снят</span>');
          return `
            <tr class="clickable" onclick="Desk.openOrderDrawer('${esc(r.orderId)}')">
              <td><b>#${esc(r.orderId)}</b><div class="muted" style="font-size:11px;">${esc(r.clientName)}</div></td>
              <td>${esc(r.name)}<div class="muted" style="font-size:11px;">${esc(r.sku)}</div></td>
              <td class="tabular"><b>${r.qty}</b></td>
              <td>${stBadge}</td>
              <td class="tabular muted" style="font-size:11.5px;">${esc((r.updatedAt || '').slice(0, 16))}</td>
            </tr>`;
        }).join('')
      : '<tr><td colspan="5" class="muted" style="text-align:center; padding:20px;">Резервов пока нет</td></tr>';

    const items = (data.items || []).filter(it => {
      if (cat && String(it.category || '').toLowerCase() !== cat) return false;
      if (lowOnly && !it.is_low) return false;
      if (!q) return true;
      return `${it.sku} ${it.name} ${it.category}`.toLowerCase().includes(q);
    });
    const stBody = document.getElementById('stockItemsBody');
    stBody.innerHTML = items.length
      ? items.map(it => `
          <tr>
            <td class="tabular muted" style="font-size:12px;">${esc(it.sku)}</td>
            <td style="font-weight:600;">${esc(it.name)} ${it.is_low ? '<span class="badge badge-red">Мало</span>' : ''}</td>
            <td><span class="badge badge-gray">${esc(it.category || '—')}</span></td>
            <td class="tabular">${it.stock_qty}</td>
            <td class="tabular">${it.reserved_qty}</td>
            <td class="tabular" style="font-weight:700; color:${it.available_qty <= 0 && it.min_stock > 0 ? 'var(--danger)' : 'var(--emerald)'};">${it.available_qty}</td>
            <td class="tabular muted">${it.min_stock}</td>
            ${isAdmin ? `<td class="text-right" style="white-space:nowrap;">
              <button type="button" class="btn btn-sm" onclick="Desk.adjustStock('${esc(it.sku)}', {delta_qty: -1})">−1</button>
              <button type="button" class="btn btn-sm" onclick="Desk.adjustStock('${esc(it.sku)}', {delta_qty: 1})">+1</button>
              <button type="button" class="btn btn-sm" onclick="Desk.promptStockEdit('${esc(it.sku)}', ${it.stock_qty}, ${it.min_stock})">✎</button>
            </td>` : ''}
          </tr>`).join('')
      : '<tr><td colspan="8" class="muted" style="text-align:center; padding:24px;">Позиций не найдено</td></tr>';
  }

  async function adjustStock(sku, payload) {
    try {
      await api('/api/admin/stock/adjust', { method: 'POST', body: JSON.stringify({ sku, ...payload }) });
      toast('Остаток обновлён');
      loadStockSummary();
    } catch (e) { toast(e.message, true); }
  }

  function promptStockEdit(sku, curStock, curMin) {
    const ns = prompt(`Физический остаток для ${sku}:`, String(curStock));
    if (ns === null) return;
    const nm = prompt(`Неснижаемый минимум для ${sku}:`, String(curMin));
    if (nm === null) return;
    adjustStock(sku, { stock_qty: Number(ns), min_stock: Number(nm) });
  }

  async function initCalculator() {
    if (!state.config) {
      try {
        const resp = await api('/api/config');
        state.config = resp.config || {};
        populateCalcSelects(state.config);
      } catch (e) {
        toast('Ошибка загрузки каталога: ' + e.message, true);
        return;
      }
    }
    // Prefill partner contacts from saved template or authenticated actor
    applyPartnerTemplateToForm();

    setCalcMode(state.calcMode || 'materials', true);
    renderCalcWorksList();
    renderCalcExtrasChosen();
    calcRecalculate();
  }

  function populateCalcSelects(cfg) {
    const fill = (id, obj, skip = []) => {
      const sel = document.getElementById(id);
      if (!sel || !obj) return;
      sel.innerHTML = Object.entries(obj)
        .filter(([k]) => !skip.includes(k))
        .map(([k, v]) => `<option value="${esc(k)}">${esc(v.name || k)}</option>`)
        .join('');
    };
    fill('cKesson', cfg.kesson_models, ['kesson_long']);
    fill('cPump', cfg.pump_catalog, []);
    fill('cTank', cfg.tank_catalog, []);
    onCalcEquipChange(true);
    filterCalcExtras();
  }

  function onCalcEquipChange(silent = false) {
    const eq = document.getElementById('cEquipType')?.value || 'kesson_vfd';
    const tankSel = document.getElementById('cTank');
    if (tankSel && state.config?.tank_catalog) {
      const isVfd = eq === 'kesson_vfd';
      const opts = Object.entries(state.config.tank_catalog).filter(([k]) => {
        if (isVfd) return k === 'tank_8bw' || k === 'tank_18' || k === 'tank_24' || k.includes('8bw');
        return k !== 'tank_8bw';
      });
      const list = opts.length ? opts : Object.entries(state.config.tank_catalog);
      tankSel.innerHTML = list.map(([k, v]) => `<option value="${esc(k)}">${esc(v.name || k)}</option>`).join('');
      if (isVfd && state.config.tank_catalog['tank_8bw']) tankSel.value = 'tank_8bw';
      else if (!isVfd && state.config.tank_catalog['tank_100vt']) tankSel.value = 'tank_100vt';
    }
    if (!silent) calcRecalculate();
  }

  function onCalcHousesChange() {
    const h = Number(document.getElementById('cHouses')?.value || 1);
    document.getElementById('cDist2Wrap')?.classList.toggle('hidden', h < 2);
    calcRecalculate();
  }

  function onCalcHeatToggle() {
    const on = !!document.getElementById('cHeatCable')?.checked;
    document.getElementById('cHeatLenWrap')?.classList.toggle('hidden', !on);
    calcRecalculate();
  }

  function setCalcMode(mode, silent = false) {
    state.calcMode = ['materials', 'works', 'combined'].includes(mode) ? mode : 'materials';
    document.getElementById('cModeMaterials')?.classList.toggle('active', state.calcMode === 'materials');
    document.getElementById('cModeWorks')?.classList.toggle('active', state.calcMode === 'works');
    document.getElementById('cModeCombined')?.classList.toggle('active', state.calcMode === 'combined');

    document.getElementById('cGoodsCard')?.classList.toggle('hidden', state.calcMode === 'works');
    document.getElementById('cWorksCard')?.classList.toggle('hidden', state.calcMode === 'materials');

    const delModeSel = document.getElementById('cDeliveryMode');
    if (state.calcMode === 'works') {
      if (delModeSel) delModeSel.value = 'delivery';
    }
    onCalcDeliveryModeChange(true);
    if (!silent) calcRecalculate();
  }

  function onCalcDeliveryModeChange(silent = false) {
    const delMode = document.getElementById('cDeliveryMode')?.value || 'pickup';
    const showMap = state.calcMode === 'works' || state.calcMode === 'combined' || delMode === 'delivery';
    document.getElementById('cMapSection')?.classList.toggle('hidden', !showMap);
    if (showMap) {
      setTimeout(() => initDeskMap(), 80);
      setTimeout(() => { if (state.deskMap) state.deskMap.invalidateSize(); }, 300);
    }
    if (state.deliveryQuote) renderDeskQuoteBox(state.deliveryQuote);
    if (!silent) calcRecalculate();
  }

  // ---- Extra Warehouse Items ----
  function filterCalcExtras() {
    const sel = document.getElementById('cExtraSelect');
    if (!sel) return;
    const q = (document.getElementById('cExtraSearch')?.value || '').trim().toLowerCase();
    const list = (state.config?.extra_catalog || []).filter(it => !q || `${it.name || ''} ${it.code || ''}`.toLowerCase().includes(q));
    sel.innerHTML = list.slice(0, 120).map(it =>
      `<option value="${esc(it.code)}">${esc(it.name)} (${fmtRub(it.price)} / ${esc(it.unit || 'шт')})</option>`
    ).join('') || '<option value="">Ничего не найдено</option>';
  }

  function addCalcExtra() {
    const code = document.getElementById('cExtraSelect')?.value || '';
    const qty = Math.max(1, Number(document.getElementById('cExtraQty')?.value || 1));
    if (!code) return;
    const found = (state.config?.extra_catalog || []).find(it => String(it.code) === String(code));
    if (!found) return;
    const ex = state.calcExtras.find(x => x.code === code);
    if (ex) ex.qty += qty;
    else state.calcExtras.push({ code: found.code, name: found.name, price: Number(found.price || 0), unit: found.unit || 'шт', qty });
    renderCalcExtrasChosen();
    calcRecalculate();
  }

  function removeCalcExtra(idx) {
    state.calcExtras.splice(idx, 1);
    renderCalcExtrasChosen();
    calcRecalculate();
  }

  function renderCalcExtrasChosen() {
    const box = document.getElementById('cExtrasChosen');
    if (!box) return;
    box.innerHTML = state.calcExtras.map((it, i) => `
      <span class="extra-chip">
        <span>${esc(it.name)} × <b>${it.qty}</b></span>
        <button type="button" style="border:0; background:transparent; color:var(--danger); cursor:pointer; font-weight:800;" onclick="Desk.removeCalcExtra(${i})">✕</button>
      </span>`).join('');
  }

  // ---- Mounting & Earthworks Picker ----
  function setCalcWorksFilter(cat) {
    state.calcWorksFilter = cat || 'all';
    document.querySelectorAll('[data-wcat]').forEach(b => b.classList.toggle('active', b.getAttribute('data-wcat') === state.calcWorksFilter));
    renderCalcWorksList();
  }

  function changeCalcWorkQty(code, delta) {
    const cur = Number(state.calcSelectedWorks[code] || 0);
    const next = Math.max(0, Math.round((cur + delta) * 100) / 100);
    if (next <= 0) delete state.calcSelectedWorks[code];
    else state.calcSelectedWorks[code] = next;
    renderCalcWorksList();
    calcRecalculate();
  }

  function setCalcWorkQty(code, rawVal) {
    const n = Math.max(0, Number(rawVal || 0));
    if (n <= 0) delete state.calcSelectedWorks[code];
    else state.calcSelectedWorks[code] = n;
    renderCalcWorksList();
    calcRecalculate();
  }

  function renderCalcWorksList() {
    const box = document.getElementById('cWorksList');
    if (!box) return;
    const svcs = state.config?.services_catalog || [];
    const q = (document.getElementById('cWorksSearch')?.value || '').trim().toLowerCase();
    const cat = state.calcWorksFilter || 'all';
    const selCount = Object.values(state.calcSelectedWorks).filter(v => v > 0).length;
    const badge = document.getElementById('cWorksSelectedBadge');
    if (badge) badge.textContent = `Выбрано: ${selCount}`;

    const rows = svcs.filter(w => {
      if (cat !== 'all' && String(w.cat || '') !== cat) return false;
      if (!q) return true;
      return `${w.name || ''} ${w.code || ''}`.toLowerCase().includes(q);
    });
    if (!rows.length) {
      box.innerHTML = '<div class="muted" style="padding:18px; text-align:center;">Работы по фильтру не найдены</div>';
      return;
    }
    box.innerHTML = rows.map(w => {
      const qty = Number(state.calcSelectedWorks[w.code] || 0);
      return `
        <div class="desk-work-row${qty > 0 ? ' selected' : ''}">
          <div style="min-width:0; flex:1;">
            <div style="font-weight:600; font-size:13px;">${esc(w.name)}</div>
            <div class="muted tabular" style="font-size:11.5px;">${fmtRub(w.price)} / ${esc(w.unit || 'усл.')}</div>
          </div>
          <div class="qty-stepper">
            <button type="button" onclick="Desk.changeCalcWorkQty('${esc(w.code)}', -1)">−</button>
            <input type="number" class="tabular" min="0" step="1" value="${qty}" onchange="Desk.setCalcWorkQty('${esc(w.code)}', this.value)">
            <button type="button" onclick="Desk.changeCalcWorkQty('${esc(w.code)}', 1)">+</button>
          </div>
        </div>`;
    }).join('');
  }

  function buildSelectedWorksArray() {
    const svcs = state.config?.services_catalog || [];
    const out = [];
    svcs.forEach(w => {
      const qty = Number(state.calcSelectedWorks[w.code] || 0);
      if (qty > 0) {
        out.push({
          item_key: w.code,
          code: w.code,
          name: w.name,
          qty,
          unit: w.unit || 'усл.',
          price: Number(w.price || 0),
          base_price: Number(w.price || 0),
          is_work: true,
          category: 'works',
        });
      }
    });
    return out;
  }

  // ---- Interactive Leaflet Map & Road Delivery ----
  function initDeskMap() {
    if (typeof L === 'undefined') return;
    const el = document.getElementById('deskDeliveryMap');
    if (!el) return;
    if (!state.deskMap) {
      state.deskMap = L.map('deskDeliveryMap', { center: WAREHOUSE_COORDS, zoom: 10, zoomControl: true });
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18,
        attribution: '&copy; OpenStreetMap',
      }).addTo(state.deskMap);

      state.deskWarehouseMarker = L.circleMarker(WAREHOUSE_COORDS, {
        radius: 8, color: '#ffffff', weight: 2, fillColor: '#2563EB', fillOpacity: 1,
      }).addTo(state.deskMap).bindPopup('<b>Склад ПК «МИШКА»</b><br>п. Некрасовский');

      state.deskMap.on('click', ev => {
        setDeskMapPoint(ev.latlng.lat, ev.latlng.lng, true);
      });
    }
    setTimeout(() => state.deskMap?.invalidateSize(), 120);
  }

  function makeDeskPinIcon() {
    return L.divIcon({
      className: 'desk-map-pin',
      html: '<div style="width:26px;height:34px;display:flex;align-items:center;justify-content:center;filter:drop-shadow(0 3px 6px rgba(0,0,0,0.45));"><svg width="26" height="34" viewBox="0 0 28 36" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M14 1C6.82 1 1 6.82 1 14C1 23.75 14 35 14 35C14 35 27 23.75 27 14C27 6.82 21.18 1 14 1Z" fill="#EF4444" stroke="#FFFFFF" stroke-width="2"/><circle cx="14" cy="14" r="5" fill="#FFFFFF"/></svg></div>',
      iconSize: [26, 34],
      iconAnchor: [13, 34],
    });
  }

  function drawDeskRoute(lat, lon, geometry) {
    if (!state.deskMap || typeof L === 'undefined') return;
    if (state.deskRouteLine) {
      state.deskMap.removeLayer(state.deskRouteLine);
      state.deskRouteLine = null;
    }
    if (Array.isArray(geometry) && geometry.length >= 2) {
      state.deskRouteLine = L.polyline(geometry, { color: '#2563EB', weight: 4, opacity: 0.85 }).addTo(state.deskMap);
      state.deskMap.fitBounds(state.deskRouteLine.getBounds(), { padding: [26, 26] });
    } else {
      state.deskMap.setView([lat, lon], 12);
    }
  }

  async function setDeskMapPoint(lat, lon, reverseGeo = true) {
    initDeskMap();
    if (state.deskMap && typeof L !== 'undefined') {
      if (!state.deskClientMarker) {
        state.deskClientMarker = L.marker([lat, lon], { draggable: true, icon: makeDeskPinIcon() }).addTo(state.deskMap);
        state.deskClientMarker.on('dragend', ev => {
          const p = ev.target.getLatLng();
          setDeskMapPoint(p.lat, p.lng, true);
        });
      } else {
        state.deskClientMarker.setLatLng([lat, lon]);
      }
    }
    const box = document.getElementById('cDeliveryQuoteInfo');
    if (box) {
      box.className = 'desk-quote-box';
      box.textContent = '⏳ Строим маршрут по дорогам от склада и определяем адрес…';
    }
    if (reverseGeo) {
      try {
        const rev = await api('/api/geocode/reverse', { method: 'POST', body: JSON.stringify({ lat, lon }) });
        if (rev && rev.address) {
          document.getElementById('cAddress').value = rev.address;
        }
      } catch (e) {}
    }
    try {
      const q = await api('/api/calculate_delivery', { method: 'POST', body: JSON.stringify({ lat, lon }) });
      applyDeskDeliveryQuote(q);
    } catch (e) {
      state.deliveryQuote = null;
      if (box) {
        box.className = 'desk-quote-box err';
        box.textContent = 'Не удалось построить маршрут по дорогам: ' + e.message;
      }
      calcRecalculate();
    }
  }

  function applyDeskDeliveryQuote(q) {
    const lat = Number(q.delivery_lat);
    const lon = Number(q.delivery_lon);
    const kmBilled = Number(q.distance_km_billed || q.delivery_distance_km || 0);
    const kmRaw = q.distance_km_raw != null ? Number(q.distance_km_raw) : kmBilled;
    const addr = (document.getElementById('cAddress')?.value || q.address || '').trim();
    state.deliveryQuote = {
      delivery_lat: lat,
      delivery_lon: lon,
      delivery_distance_km: kmBilled,
      delivery_distance_km_billed: kmBilled,
      delivery_distance_km_raw: kmRaw,
      delivery_price: Number(q.delivery_price || 0),
      delivery_base_rub: Number(q.base_rub || 3000),
      delivery_per_km_rub: Number(q.per_km_rub || 55),
      yandex_navi_url: q.yandex_navi_url || `https://yandex.ru/navi?whatshere%5Bpoint%5D=${lon},${lat}&whatshere%5Bzoom%5D=16`,
      yandex_maps_url: q.yandex_maps_url || `https://yandex.ru/maps/?pt=${lon.toFixed(6)},${lat.toFixed(6)}&z=16&l=map`,
      works_extra_km: Number(q.works_extra_km || Math.max(0, kmBilled - WORKS_FREE_KM)),
      works_over_150_surcharge: Number(q.works_over_150_surcharge || Math.max(0, kmBilled - WORKS_FREE_KM) * WORKS_EXTRA_KM_RUB),
      delivery_address: addr,
      route_geometry: q.route_geometry || null,
    };
    initDeskMap();
    if (state.deskMap && typeof L !== 'undefined' && Number.isFinite(lat) && Number.isFinite(lon)) {
      if (!state.deskClientMarker) {
        state.deskClientMarker = L.marker([lat, lon], { draggable: true, icon: makeDeskPinIcon() }).addTo(state.deskMap);
        state.deskClientMarker.on('dragend', ev => {
          const p = ev.target.getLatLng();
          setDeskMapPoint(p.lat, p.lng, true);
        });
      } else {
        state.deskClientMarker.setLatLng([lat, lon]);
      }
      drawDeskRoute(lat, lon, q.route_geometry);
    }
    renderDeskQuoteBox(state.deliveryQuote);
    calcRecalculate();
  }

  function renderDeskQuoteBox(dq) {
    const box = document.getElementById('cDeliveryQuoteInfo');
    if (!box || !dq) return;
    const kmBilled = Number(dq.delivery_distance_km_billed || 0);
    const kmRaw = dq.delivery_distance_km_raw != null ? dq.delivery_distance_km_raw : kmBilled;
    const exKm = Math.max(0, kmBilled - WORKS_FREE_KM);
    const exRub = exKm * WORKS_EXTRA_KM_RUB;
    const overLine = exKm > 0
      ? `<div style="color:var(--amber); font-weight:700; margin-top:4px;">🛠 Монтаж свыше 150 км: +${exKm} км × ${WORKS_EXTRA_KM_RUB} ₽ = +${fmtRub(exRub)} ${state.calcMode === 'materials' ? '(применится при выборе монтажных работ)' : '(включено в смету)'}</div>`
      : '';
    box.className = 'desk-quote-box ok';
    box.innerHTML = `
      <div>🛣 <b>По дорогам от склада:</b> ${kmRaw} км (к расчёту: <b>${kmBilled} км</b>)</div>
      <div>🚛 <b>Доставка / выезд:</b> ${fmtRub(dq.delivery_base_rub)} (подача) + ${kmBilled} км × ${dq.delivery_per_km_rub} ₽ = <b>${fmtRub(dq.delivery_price)}</b></div>
      ${overLine}
      <div class="muted tabular" style="font-size:11.5px; margin-top:4px;">
        📌 Геоточка: <code>${dq.delivery_lat.toFixed(6)}, ${dq.delivery_lon.toFixed(6)}</code> ·
        <a href="${esc(dq.yandex_navi_url)}" target="_blank">Яндекс.Навигатор ↗</a> ·
        <a href="${esc(dq.yandex_maps_url)}" target="_blank">Яндекс.Карты ↗</a>
      </div>`;
  }

  function onDeskAddressInput(val) {
    const dd = document.getElementById('cAddrSuggestList');
    if (state.addrSuggestTimer) clearTimeout(state.addrSuggestTimer);
    const q = (val || '').trim();
    if (q.length < 3) { dd?.classList.add('hidden'); return; }
    state.addrSuggestTimer = setTimeout(async () => {
      try {
        const res = await api('/api/geocode/suggest', { method: 'POST', body: JSON.stringify({ query: q }) });
        const items = res.suggestions || [];
        if (!dd || !items.length) { dd?.classList.add('hidden'); return; }
        dd.innerHTML = items.map((s, i) => `<div class="addr-suggest-opt" data-sidx="${i}">📍 ${esc(s.address)}</div>`).join('');
        dd.classList.remove('hidden');
        dd.querySelectorAll('.addr-suggest-opt').forEach(el => {
          el.onclick = () => {
            const ch = items[Number(el.getAttribute('data-sidx'))];
            if (!ch) return;
            document.getElementById('cAddress').value = ch.address;
            dd.classList.add('hidden');
            setDeskMapPoint(ch.lat, ch.lon, false);
          };
        });
      } catch (e) { dd?.classList.add('hidden'); }
    }, 350);
  }

  async function calcDeliveryQuote() {
    document.getElementById('cAddrSuggestList')?.classList.add('hidden');
    const addr = (document.getElementById('cAddress')?.value || '').trim();
    if (!addr) return toast('Введите адрес объекта или поставьте точку на карте', true);
    if (state.calcMode === 'materials') {
      document.getElementById('cDeliveryMode').value = 'delivery';
      onCalcDeliveryModeChange(true);
    }
    const box = document.getElementById('cDeliveryQuoteInfo');
    if (box) { box.className = 'desk-quote-box'; box.textContent = '⏳ Ищем адрес и строим маршрут по дорогам…'; }
    try {
      const q = await api('/api/calculate_delivery', { method: 'POST', body: JSON.stringify({ address: addr }) });
      applyDeskDeliveryQuote(q);
    } catch (e) {
      if (box) { box.className = 'desk-quote-box err'; box.textContent = 'Не удалось рассчитать маршрут: ' + e.message; }
    }
  }

  function locateDeskUser() {
    if (!navigator.geolocation) return toast('Геолокация недоступна в браузере', true);
    navigator.geolocation.getCurrentPosition(
      pos => setDeskMapPoint(pos.coords.latitude, pos.coords.longitude, true),
      () => toast('Не удалось определить местоположение — поставьте точку на карте кликом', true),
      { enableHighAccuracy: true, timeout: 10000 }
    );
  }

  function buildCalcPayload() {
    const mode = state.calcMode || 'materials';
    const includeGoods = mode === 'materials' || mode === 'combined';
    const includeWorks = mode === 'works' || mode === 'combined';
    const delivMode = document.getElementById('cDeliveryMode')?.value || 'pickup';
    const chargeDelivery = includeWorks || delivMode === 'delivery';
    const houses = Number(document.getElementById('cHouses')?.value || 1);
    const d1 = Number(document.getElementById('cDistance')?.value || 0);
    const d2 = Number(document.getElementById('cDistance2')?.value || 0);
    const addr = (document.getElementById('cAddress')?.value || '').trim();
    const dTime = (document.getElementById('cDeliveryTime')?.value || '').trim();
    const partnerName = (document.getElementById('cPartnerName')?.value || state.actor?.name || 'Партнёр').trim();
    const partnerCompany = (document.getElementById('cPartnerCompany')?.value || state.actor?.company || '').trim();
    const partnerPhone = (document.getElementById('cPartnerPhone')?.value || state.actor?.phone || '').trim();
    const partnerEmail = (document.getElementById('cPartnerEmail')?.value || state.actor?.email || '').trim();
    const endClientName = (document.getElementById('cEndClientName')?.value || '').trim();
    const endClientPhone = (document.getElementById('cEndClientPhone')?.value || '').trim();
    const worksItems = includeWorks ? buildSelectedWorksArray() : [];

    let deliveryType = 'Самовывоз со склада';
    if (mode === 'combined') deliveryType = 'Комплексный заказ: материалы + монтаж и работы';
    else if (mode === 'works') deliveryType = 'Выезд монтажной бригады на объект';
    else if (delivMode === 'delivery') deliveryType = 'Доставка на объект';

    const deliveryInfo = chargeDelivery
      ? `${addr || 'Адрес уточняется'}${dTime ? ' | Время: ' + dTime : ''}`
      : (dTime || 'Самовывоз со склада');

    const payload = {
      mode: mode === 'works' ? 'works' : (mode === 'combined' ? 'combined' : 'well'),
      include_goods: includeGoods,
      include_works: includeWorks,
      works_items: worksItems,
      equip_type: document.getElementById('cEquipType')?.value || 'kesson_vfd',
      depth: Number(document.getElementById('cDepth')?.value || 40),
      distance: d1,
      distances: houses === 2 ? [d1, d2] : [d1],
      houses_count: houses,
      chosen_kesson: document.getElementById('cKesson')?.value || 'kesson_m1',
      chosen_pump: document.getElementById('cPump')?.value || 'pump_none',
      chosen_tank: document.getElementById('cTank')?.value || 'tank_8bw',
      price_tier: document.getElementById('cTier')?.value || 'dealer',
      include_heat_cable: !!document.getElementById('cHeatCable')?.checked,
      heat_cable_length: Number(document.getElementById('cHeatLen')?.value || 3),
      include_adapter_hydrants: !!document.getElementById('cHydrants')?.checked,
      client_name: partnerName,
      partner_name: partnerName,
      worker_name: partnerName,
      company: partnerCompany,
      phone: partnerPhone,
      email: partnerEmail,
      end_client_name: endClientName,
      customer_name: endClientName,
      customer_phone: endClientPhone,
      is_delivery: chargeDelivery,
      charge_delivery_fee: chargeDelivery,
      delivery_type: deliveryType,
      delivery_info: deliveryInfo,
      delivery_time: dTime,
      delivery_address: chargeDelivery ? addr : '',
      force_recalc_goods: true,
    };

    if (chargeDelivery && state.deliveryQuote) {
      const dq = state.deliveryQuote;
      payload.delivery_lat = dq.delivery_lat;
      payload.delivery_lon = dq.delivery_lon;
      payload.delivery_distance_km = dq.delivery_distance_km_billed;
      payload.delivery_distance_km_billed = dq.delivery_distance_km_billed;
      payload.delivery_distance_km_raw = dq.delivery_distance_km_raw;
      payload.delivery_price = dq.delivery_price;
      payload.delivery_base_rub = dq.delivery_base_rub;
      payload.delivery_per_km_rub = dq.delivery_per_km_rub;
      payload.yandex_navi_url = dq.yandex_navi_url;
      payload.yandex_maps_url = dq.yandex_maps_url;
      if (!payload.delivery_address && dq.delivery_address) payload.delivery_address = dq.delivery_address;
    }
    return payload;
  }

  let latestCalculation = 0;
  async function calcRecalculate() {
    const requestNumber = ++latestCalculation;
    state.calcResult = null;
    try {
      const payload = buildCalcPayload();
      const resp = await api('/api/calculate', { method: 'POST', body: JSON.stringify(payload) });
      if (requestNumber !== latestCalculation) return;
      let items = Array.isArray(resp.items) ? resp.items.slice() : [];

      // Append manually added extra warehouse items (goods mode / combined mode)
      if ((state.calcMode === 'materials' || state.calcMode === 'combined') && state.calcExtras.length) {
        const modPct = Number(resp.personal_modifier || 0);
        const factor = Math.max(0, 1 + modPct / 100);
        state.calcExtras.forEach(ex => {
          items.push({
            item_key: ex.code,
            name: ex.name,
            qty: ex.qty,
            unit: ex.unit,
            base_price: ex.price,
            price: Math.round(ex.price * factor * 100) / 100,
            is_work: false,
            category: 'goods',
            _modifier_applied: true,
          });
        });
      }

      items = groupPipes(items);
      items.forEach((it, index) => {
        const key = index + ':' + it.item_key;
        if (!it.is_work && state.manualQuantities?.has(key)) it.qty = state.manualQuantities.get(key);
      });
      priceHeatSet(items, state.config?.prices, Math.max(0, 1 + Number(resp.personal_modifier || 0) / 100));
      const total = items.reduce((s, it) => s + Number(it.price || 0) * Number(it.qty || 0), 0);
      const goodsSum = items.filter(it => !it.is_work && it.category !== 'delivery' && it.item_key !== 'delivery_truck_fee').reduce((s, it) => s + Number(it.price || 0) * Number(it.qty || 0), 0);
      const worksSum = items.filter(it => it.is_work && it.item_key !== 'work_distance_over_150km').reduce((s, it) => s + Number(it.price || 0) * Number(it.qty || 0), 0);
      const over150Sum = items.filter(it => it.item_key === 'work_distance_over_150km').reduce((s, it) => s + Number(it.price || 0) * Number(it.qty || 0), 0);
      const delivSum = items.filter(it => it.category === 'delivery' || it.item_key === 'delivery_truck_fee').reduce((s, it) => s + Number(it.price || 0) * Number(it.qty || 0), 0);

      state.calcResult = { ...resp, items, total, routes: JSON.stringify(payload.distances) };
      document.getElementById('cItemsBadge').textContent = `${items.length} поз.`;
      document.getElementById('cTotalSum').textContent = fmtRub(total);
      updateKpMarginPreview();

      const brLines = [];
      if (goodsSum > 0) brLines.push(`<div style="display:flex;justify-content:space-between;"><span>📦 Оборудование и товары:</span><b>${fmtRub(goodsSum)}</b></div>`);
      if (worksSum > 0) brLines.push(`<div style="display:flex;justify-content:space-between;"><span>🛠 Монтажные работы:</span><b>${fmtRub(worksSum)}</b></div>`);
      if (over150Sum > 0) brLines.push(`<div style="display:flex;justify-content:space-between; color:var(--amber);"><span>📍 Выезд на монтаж >150 км:</span><b>+${fmtRub(over150Sum)}</b></div>`);
      if (delivSum > 0) brLines.push(`<div style="display:flex;justify-content:space-between;"><span>🚛 Доставка / выезд:</span><b>${fmtRub(delivSum)}</b></div>`);
      document.getElementById('cBreakdownBox').innerHTML = brLines.join('');

      document.getElementById('cModifierNote').textContent = resp.personal_modifier
        ? `Применено персональное условие: ${resp.personal_modifier > 0 ? '+' : ''}${resp.personal_modifier}%`
        : 'Базовый прайс-лист ПК «МИШКА»';

      document.getElementById('cItemsList').innerHTML = items.length
        ? items.map(it => `
            <div style="display:flex; justify-content:space-between; gap:10px; padding:7px 0; border-bottom:1px solid var(--border); font-size:12.5px;">
              <div>
                <span style="font-weight:600;">${it.is_work ? '🛠 ' : (it.category === 'delivery' ? '🚛 ' : '')}${esc(it.name)}</span>
                <div class="muted" style="font-size:11px;">${it.qty} ${esc(it.unit || 'шт')} × ${fmtRub(it.price)}</div>
              </div>
              <div class="tabular" style="font-weight:700; white-space:nowrap;">${fmtRub(it.price * it.qty)}</div>
            </div>`).join('')
        : '<div class="muted" style="padding:14px 0;">Выберите товары и/или монтажные работы для расчёта сметы</div>';
      document.querySelectorAll('#cItemsList > div').forEach((el, i) => {
        const row = items[i];
        if (!row || row.is_work || row.category === 'delivery') return;
        const input = document.createElement('input');
        Object.assign(input, {type:'number', min:'0', step:'0.001', value:row.qty, className:'input'});
        input.style.width = '90px';
        input.title = 'Количество (0 — исключить из заказа)';
        input.onchange = () => {
          if (!input.reportValidity()) return;
          state.manualQuantities ??= new Map();
          state.manualQuantities.set(i + ':' + row.item_key, Number(input.value));
          calcRecalculate();
        };
        el.append(input);
      });
    } catch (e) { toast('Ошибка расчёта: ' + e.message, true); }
  }

  async function calcDownloadPdf() {
    const payload = buildCalcPayload();
    if (state.calcResult?.items) payload.items = state.calcResult.items;
    if (!payload.items || !payload.items.length) return toast('Смета пуста', true);
    // Режим дилера: наценка и реквизиты партнёра в шапке КП
    const mMode = document.getElementById('kpMarginMode')?.value || 'none';
    const mVal = Number(document.getElementById('kpMarginVal')?.value || 0);
    const kpComp = (document.getElementById('kpCompany')?.value || '').trim();
    const kpInstName = (document.getElementById('kpInstallerName')?.value || '').trim();
    const kpInstPhone = (document.getElementById('kpInstallerPhone')?.value || '').trim();
    payload.margin_mode = mMode;
    payload.margin_value = mVal;
    if (kpComp) payload.installer_company = kpComp;
    if (kpInstName) payload.installer_name = kpInstName;
    if (kpInstPhone) payload.installer_phone = kpInstPhone;
    if (payload.end_client_name) payload.client_name = payload.end_client_name;
    try {
      const res = await fetch('/api/quote/pdf', {
        method: 'POST',
        headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error('Не удалось сформировать PDF');
      const blob = await res.blob();
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'KP_Mishka.pdf';
      document.body.appendChild(a);
      a.click();
      a.remove();
      toast('Коммерческое предложение (PDF) скачано');
    } catch (e) { toast(e.message, true); }
  }

  async function calcCreateOrder() {
    const payload = buildCalcPayload();
    if (payload.include_goods) {
      for (const id of ['cDistance','cDistance2'].slice(0, payload.houses_count)) {
        const input = document.getElementById(id);
        if (!input.value || !input.reportValidity()) {
          input.focus();
          return toast('Укажите расстояние для каждого дома или введите 0', true);
        }
      }
      if (JSON.stringify(payload.distances) !== state.calcResult?.routes) {
        return toast('Дождитесь пересчёта сметы', true);
      }
    }
    if (state.calcMode === 'works' && (!payload.works_items || !payload.works_items.length)) {
      return toast('Выберите хотя бы одну монтажную работу', true);
    }
    if (payload.charge_delivery_fee && !payload.delivery_address && !state.deliveryQuote) {
      return toast('Укажите адрес объекта или поставьте точку на карте', true);
    }
    if (!payload.phone || payload.phone.length < 6) {
      return toast('Укажите телефон партнёра для связи', true);
    }
    if (state.calcResult?.items) payload.items = state.calcResult.items;
    if (!payload.items || !payload.items.length) return toast('Смета пуста', true);
    // Avoid duplicate extra items recalculation on server when extras were added manually
    if (state.calcExtras.length) payload.force_recalc_goods = false;

    try {
      const resp = await api('/api/miniapp_order', { method: 'POST', body: JSON.stringify(payload) });
      const oid = resp.order_id || resp.data?.id || '';
      savePartnerTemplate(true);
      toast(`Заказ #${oid} успешно оформлен!`);
      await loadOrders(true);
      navigate('orders');
      if (oid) openOrderDrawer(String(oid));
    } catch (e) { toast('Ошибка оформления: ' + e.message, true); }
  }

  function calcReset() {
    state.manualQuantities = new Map();
    document.getElementById('cDepth').value = 40;
    document.getElementById('cDistance').value = '';
    document.getElementById('cDistance2').value = '';
    document.getElementById('cHouses').value = '1';
    document.getElementById('cDist2Wrap')?.classList.add('hidden');
    document.getElementById('cHeatCable').checked = false;
    document.getElementById('cHeatLenWrap')?.classList.add('hidden');
    document.getElementById('cHydrants').checked = false;
    document.getElementById('cAddress').value = '';
    document.getElementById('cDeliveryTime').value = '';
    document.getElementById('cEndClientName').value = '';
    document.getElementById('cEndClientPhone').value = '';
    state.calcSelectedWorks = {};
    state.calcExtras = [];
    state.deliveryQuote = null;
    if (state.deskClientMarker && state.deskMap) { state.deskMap.removeLayer(state.deskClientMarker); state.deskClientMarker = null; }
    if (state.deskRouteLine && state.deskMap) { state.deskMap.removeLayer(state.deskRouteLine); state.deskRouteLine = null; }
    const qBox = document.getElementById('cDeliveryQuoteInfo');
    if (qBox) {
      qBox.className = 'desk-quote-box';
      qBox.textContent = 'Кликните по карте или введите адрес — рассчитаем расстояние по дорогам от склада (п. Некрасовский), стоимость доставки (3 000 ₽ + 55 ₽/км) и наценку за монтаж свыше 150 км (+20 ₽/км).';
    }
    renderCalcWorksList();
    renderCalcExtrasChosen();
    calcRecalculate();
  }

  function defaultDispatchDate() {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    return d.toISOString().slice(0, 10);
  }

  function shiftDispatchDays(deltaDays) {
    const inp = document.getElementById('dispatchDateFrom');
    const baseStr = (inp && inp.value) ? inp.value : new Date().toISOString().slice(0, 10);
    const dt = new Date(baseStr + 'T00:00:00');
    dt.setDate(dt.getDate() + Number(deltaDays || 0));
    if (inp) inp.value = dt.toISOString().slice(0, 10);
    loadDispatch();
  }

  function resetDispatchToday() {
    const inp = document.getElementById('dispatchDateFrom');
    if (inp) inp.value = new Date().toISOString().slice(0, 10);
    loadDispatch();
  }

  async function loadDispatch() {
    const box = document.getElementById('dispatchBoardBox');
    if (box) box.innerHTML = '<div class="card muted">Загрузка шахматки рейсов…</div>';
    const dateInp = document.getElementById('dispatchDateFrom');
    if (dateInp && !dateInp.value) dateInp.value = new Date().toISOString().slice(0, 10);
    const dateFrom = dateInp?.value || '';
    try {
      if (!state.foremen.length) await loadForemen();
      const data = await api(`/api/admin/dispatch/board?days=7&date_from=${encodeURIComponent(dateFrom)}`);
      state.dispatchBoard = data;
      populateDispatchZones(data.highway_zones || []);
      renderDispatchBoard();
    } catch (e) {
      if (box) box.innerHTML = `<div class="card" style="color:var(--danger);">${esc(e.message)}</div>`;
    }
  }

  function populateDispatchZones(zones) {
    const filtSel = document.getElementById('dispatchZoneFilter');
    if (filtSel && filtSel.options.length <= 1 && zones.length) {
      filtSel.innerHTML = '<option value="">Все направления / шоссе</option>' +
        zones.map(z => `<option value="${esc(z)}">${esc(z)}</option>`).join('');
    }
    const modalSel = document.getElementById('dmZone');
    if (modalSel && zones.length) {
      modalSel.innerHTML = zones.map(z => `<option value="${esc(z)}">${esc(z)}</option>`).join('');
    }
  }

  function renderDispatchBoard() {
    const data = state.dispatchBoard;
    const box = document.getElementById('dispatchBoardBox');
    if (!data || !box) return;

    const zoneFilter = (document.getElementById('dispatchZoneFilter')?.value || '').trim();
    const zones = data.highway_zones || [];
    const zoneOpps = data.zone_opportunities || {};
    const allUnsched = data.unscheduled || [];
    const allDays = data.days || [];

    const unsched = zoneFilter ? allUnsched.filter(u => u.highway_zone === zoneFilter) : allUnsched;
    let totalScheduled = 0;
    let totalConsolidatedDays = 0;
    let totalWorksTrips = 0;
    allDays.forEach(d => {
      const sl = zoneFilter ? (d.slots || []).filter(s => s.highway_zone === zoneFilter) : (d.slots || []);
      totalScheduled += sl.length;
      totalWorksTrips += sl.filter(s => s.has_works).length;
      if ((d.consolidation_hints || []).length) totalConsolidatedDays += d.consolidation_hints.length;
    });

    const kpiEl = document.getElementById('dispatchKpiGrid');
    if (kpiEl) {
      kpiEl.innerHTML = [
        { ico: '⏳', l: 'Ожидают назначения', v: allUnsched.length },
        { ico: '🚛', l: 'Рейсов на 7 дней', v: totalScheduled },
        { ico: '🔗', l: 'Объединений по шоссе', v: totalConsolidatedDays },
        { ico: '👷', l: 'Выездов с монтажом', v: totalWorksTrips },
      ].map(x => `<div class="kpi-card"><div class="kpi-top"><span>${x.ico} ${x.l}</span></div><div class="kpi-value tabular" style="font-size:24px;">${x.v}</div></div>`).join('');
    }

    const defDate = defaultDispatchDate();
    const todayStr = new Date().toISOString().slice(0, 10);

    let html = '';

    // 1. НЕРАСПРЕДЕЛЁННЫЕ ЗАКАЗЫ С БЫСТРОЙ ФОРМОЙ НАЗНАЧЕНИЯ РЕЙСА
    html += `
      <div class="card" style="margin-bottom:18px;">
        <div class="card-head">
          <div style="display:flex; align-items:center; gap:10px;">
            <h3 class="card-title">Нераспределённые заказы</h3>
            <span class="badge ${unsched.length ? 'badge-amber' : 'badge-gray'}">${unsched.length}</span>
          </div>
          <span class="muted" style="font-size:12px;">Назначьте дату, окно, шоссе и машину/бригадира прямо в карточке</span>
        </div>`;

    if (!unsched.length) {
      html += '<div class="muted" style="padding:10px 0;">Все активные заказы уже распределены по рейсам 🎉</div>';
    } else {
      html += `<div class="disp-unsched-grid">${unsched.map(u => {
        const oid = esc(u.order_id);
        const typeBadge = u.has_works
          ? (u.has_goods ? '<span class="badge badge-blue">📦+🛠 Комплекс</span>' : '<span class="badge badge-amber">🛠 Монтаж</span>')
          : '<span class="badge badge-gray">📦 Доставка</span>';
        const opps = zoneOpps[u.highway_zone] || [];
        const bestOpp = opps.length ? opps[0] : null;
        const oppBanner = bestOpp ? `
          <div class="disp-hint-banner">
            <span>💡 На этом шоссе уже есть рейс <b>${esc(bestOpp.scheduled_date)}</b> (${esc(bestOpp.time_slot)}${bestOpp.vehicle_or_crew ? ' · ' + esc(bestOpp.vehicle_or_crew) : ''})</span>
            <button type="button" class="btn btn-emerald btn-sm" style="height:26px; font-size:11.5px;"
              onclick="Desk.quickJoinDispatch('${oid}', '${esc(bestOpp.scheduled_date)}', '${esc(bestOpp.time_slot)}', '${esc(u.highway_zone)}', '${esc(bestOpp.vehicle_or_crew || '')}', '${esc(bestOpp.trip_group || '')}')">
              🔗 Присоединить
            </button>
          </div>` : '';

        const fmOpts = ['<option value="">— Экипаж / Бригада —</option>']
          .concat(state.foremen.map(f => `<option value="${esc(f.id)}" ${String(f.id) === String(u.assigned_foreman_id) ? 'selected' : ''}>👷 ${esc(f.name)}</option>`))
          .concat(['<option value="__gazel">🚛 Газель ПК МИШКА</option>', '<option value="__manip">🏗 Манипулятор</option>'])
          .join('');

        return `
          <div class="disp-unsched-card">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px;">
              <div>
                <a href="#" onclick="event.preventDefault();Desk.openOrderDrawer('${oid}')" style="font-weight:800; font-size:14px;">#${oid} · ${esc(u.client_name)}</a>
                ${u.end_client_name ? `<div class="muted" style="font-size:11.5px;">🏠 Клиент: <b>${esc(u.end_client_name)}</b></div>` : ''}
              </div>
              <div style="display:flex; gap:5px; align-items:center;">
                ${typeBadge}
                ${statusBadge(u.status)}
              </div>
            </div>

            <div style="font-size:12.5px;">
              <div>📍 ${esc(u.delivery_address || u.delivery_info || 'Адрес не указан')}${u.distance_km ? ` <span class="badge badge-gray tabular">${Math.round(Number(u.distance_km))} км</span>` : ''}</div>
              ${u.geopoint ? `<div class="muted tabular" style="font-size:11.5px; margin-top:2px;">📌 <code>${esc(u.geopoint)}</code>${u.yandex_navi_url ? ` · <a href="${esc(u.yandex_navi_url)}" target="_blank">Навигатор ↗</a>` : ''}</div>` : ''}
            </div>

            ${oppBanner}

            <div class="disp-inline-form">
              <div>
                <label class="field-label" style="font-size:11px;">Дата выезда</label>
                <input id="duDate_${oid}" type="date" class="input tabular" value="${defDate}">
              </div>
              <div>
                <label class="field-label" style="font-size:11px;">Временное окно</label>
                <select id="duSlot_${oid}" class="select">
                  <option value="09:00-13:00">09:00–13:00</option>
                  <option value="13:00-17:00">13:00–17:00</option>
                  <option value="17:00-21:00">17:00–21:00</option>
                  <option value="09:00-18:00">09:00–18:00</option>
                </select>
              </div>
              <div style="grid-column: span 2;">
                <label class="field-label" style="font-size:11px;">Направление / шоссе (определено автоматически)</label>
                <select id="duZone_${oid}" class="select">
                  ${zones.map(z => `<option value="${esc(z)}" ${z === u.highway_zone ? 'selected' : ''}>${esc(z)}</option>`).join('')}
                </select>
              </div>
              <div>
                <label class="field-label" style="font-size:11px;">Бригада / машина</label>
                <select id="duCrew_${oid}" class="select">${fmOpts}</select>
              </div>
              <div>
                <label class="field-label" style="font-size:11px;">Примечание / рейс</label>
                <input id="duNote_${oid}" type="text" class="input" placeholder="Машина № / комм.">
              </div>
              <div style="grid-column: span 2; display:flex; justify-content:space-between; align-items:center; gap:8px; margin-top:2px;">
                <span class="tabular" style="font-weight:700; font-size:12.5px;">${fmtRub(u.total_sum)}</span>
                <button type="button" class="btn btn-primary btn-sm" onclick="Desk.assignInlineDispatch('${oid}')">✅ Назначить рейс</button>
              </div>
            </div>
          </div>`;
      }).join('')}</div>`;
    }
    html += '</div>';

    // 2. 7-ДНЕВНАЯ ШАХМАТКА РЕЙСОВ
    html += `<div class="disp-days-grid">${allDays.map(d => {
      const daySlots = zoneFilter ? (d.slots || []).filter(s => s.highway_zone === zoneFilter) : (d.slots || []);
      const isToday = d.date === todayStr;
      const hints = d.consolidation_hints || [];
      const consZones = d.consolidated_zones || [];

      const hintsHtml = hints.length ? `
        <div class="disp-consolidation-box">
          ${hints.map((h, hIdx) => {
            const zName = consZones[hIdx] || '';
            return `
              <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
                <span>${esc(h)}</span>
                ${zName ? `<button type="button" class="btn btn-sm" style="height:24px; font-size:11px; padding:0 8px;" onclick="Desk.mergeDayZoneTrip('${esc(d.date)}', '${esc(zName)}')">🔗 Объединить</button>` : ''}
              </div>`;
          }).join('')}
        </div>` : '';

      const cardsHtml = daySlots.length ? daySlots.map(s => {
        const oid = esc(s.order_id);
        const isCons = Number(s.same_zone_day_count || 0) >= 2 || !!s.trip_group;
        const isPickup = s.highway_zone === 'Самовывоз со склада';
        return `
          <div class="disp-slot-card${isCons ? ' consolidated' : ''}${isPickup ? ' pickup' : ''}" onclick="Desk.openOrderDrawer('${oid}')">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:6px;">
              <div style="font-weight:800; font-size:13px;">#${oid} · ${esc(s.time_slot || '')}</div>
              <div style="display:flex; gap:4px; flex-shrink:0;" onclick="event.stopPropagation()">
                <button type="button" class="btn btn-sm" style="height:24px; padding:0 7px; font-size:11px;" title="Изменить рейс" onclick="Desk.openDispatchModal('${oid}')">✏️</button>
                <button type="button" class="btn btn-sm" style="height:24px; padding:0 7px; font-size:11px;" title="Снять с рейса" onclick="Desk.unassignDispatch('${oid}')">↩</button>
              </div>
            </div>
            <div style="font-weight:600; font-size:12.5px; margin-top:2px;">${esc(s.client_name)}${s.end_client_name ? ` → <span style="color:var(--emerald);">${esc(s.end_client_name)}</span>` : ''}</div>
            <div style="display:flex; flex-wrap:wrap; gap:4px; margin:5px 0;">
              <span class="badge ${isCons ? 'badge-green' : 'badge-blue'}" style="font-size:10.5px;">${esc(s.highway_zone || '')}</span>
              ${s.trip_group ? `<span class="badge badge-amber" style="font-size:10.5px;">🔗 ${esc(s.trip_group)}</span>` : ''}
            </div>
            ${s.vehicle_or_crew ? `<div style="font-size:12px; font-weight:600;">🚛 ${esc(s.vehicle_or_crew)}</div>` : ''}
            <div class="muted" style="font-size:11.5px; margin-top:2px;">📍 ${esc(s.delivery_address || s.delivery_info || '—')}${s.distance_km ? ` (${Math.round(Number(s.distance_km))} км)` : ''}</div>
            ${s.dispatch_note ? `<div class="muted" style="font-size:11px; margin-top:2px; font-style:italic;">💬 ${esc(s.dispatch_note)}</div>` : ''}
          </div>`;
      }).join('') : '<div class="muted" style="font-size:12.5px; padding:8px 0;">Нет запланированных рейсов</div>';

      return `
        <div class="disp-day-col${isToday ? ' today' : ''}">
          <div class="card-head" style="margin-bottom:4px;">
            <div>
              <h3 class="card-title" style="font-size:15px;">${esc(d.date)} · ${esc(d.weekday)} ${isToday ? '<span class="badge badge-blue">Сегодня</span>' : ''}</h3>
            </div>
            <span class="badge badge-blue">${daySlots.length}</span>
          </div>
          ${hintsHtml}
          ${cardsHtml}
        </div>`;
    }).join('')}</div>`;

    box.innerHTML = html;
  }

  async function assignInlineDispatch(orderId) {
    const sDate = document.getElementById('duDate_' + orderId)?.value || defaultDispatchDate();
    const tSlot = document.getElementById('duSlot_' + orderId)?.value || '09:00-13:00';
    const zone = document.getElementById('duZone_' + orderId)?.value || '';
    const crewSel = document.getElementById('duCrew_' + orderId)?.value || '';
    const note = (document.getElementById('duNote_' + orderId)?.value || '').trim();

    let foremanId = '';
    let vehicleOrCrew = '';
    if (crewSel === '__gazel') vehicleOrCrew = 'Газель ПК МИШКА';
    else if (crewSel === '__manip') vehicleOrCrew = 'Манипулятор';
    else if (crewSel) {
      foremanId = crewSel;
      const fm = state.foremen.find(x => String(x.id) === String(crewSel));
      vehicleOrCrew = fm ? fm.name : crewSel;
    }

    await postDispatchAssign({
      order_id: orderId,
      scheduled_date: sDate,
      time_slot: tSlot,
      highway_zone: zone,
      foreman_id: foremanId,
      vehicle_or_crew: vehicleOrCrew,
      dispatch_note: note,
    });
  }

  async function quickJoinDispatch(orderId, sDate, tSlot, zone, vehicleOrCrew, tripGroup) {
    await postDispatchAssign({
      order_id: orderId,
      scheduled_date: sDate,
      time_slot: tSlot,
      highway_zone: zone,
      vehicle_or_crew: vehicleOrCrew,
      trip_group: tripGroup || `Рейс ${sDate.slice(5)} · ${zone.split('(')[0].strip ? zone.split('(')[0].trim() : zone}`,
    });
  }

  async function mergeDayZoneTrip(dateStr, zoneName) {
    const dayObj = (state.dispatchBoard?.days || []).find(d => d.date === dateStr);
    if (!dayObj) return;
    const grp = (dayObj.slots || []).filter(s => s.highway_zone === zoneName);
    if (grp.length < 2) return;
    const defaultGroupName = grp.find(x => x.trip_group)?.trip_group || `Рейс ${dateStr.slice(5)} · ${zoneName.split('(')[0].trim()}`;
    const groupTitle = prompt(`Название общего рейса для ${grp.length} заказов (${zoneName}):`, defaultGroupName);
    if (groupTitle === null) return;
    const sharedCrew = grp.find(x => x.vehicle_or_crew)?.vehicle_or_crew || '';
    const sharedSlot = grp[0]?.time_slot || '09:00-13:00';
    try {
      for (const item of grp) {
        await api('/api/admin/dispatch/assign', {
          method: 'POST',
          body: JSON.stringify({
            order_id: item.order_id,
            scheduled_date: dateStr,
            time_slot: sharedSlot,
            highway_zone: zoneName,
            vehicle_or_crew: item.vehicle_or_crew || sharedCrew,
            trip_group: groupTitle.trim() || defaultGroupName,
            dispatch_note: item.dispatch_note || '',
            date_from: document.getElementById('dispatchDateFrom')?.value || '',
          }),
        });
      }
      toast(`Объединено ${grp.length} заказов в общий рейс «${groupTitle.trim() || defaultGroupName}»`);
      loadDispatch();
    } catch (e) { toast(e.message, true); }
  }

  async function postDispatchAssign(payload) {
    try {
      payload.date_from = document.getElementById('dispatchDateFrom')?.value || '';
      const data = await api('/api/admin/dispatch/assign', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      state.dispatchBoard = data;
      toast(`Рейс для заказа #${payload.order_id} назначен ✅`);
      if (state.view === 'dispatch') renderDispatchBoard();
      loadOrders(true);
    } catch (e) { toast('Ошибка назначения рейса: ' + e.message, true); }
  }

  async function unassignDispatch(orderId) {
    if (!confirm(`Снять заказ #${orderId} с рейса и вернуть в список нераспределённых?`)) return;
    try {
      const data = await api('/api/admin/dispatch/unassign', {
        method: 'POST',
        body: JSON.stringify({
          order_id: orderId,
          date_from: document.getElementById('dispatchDateFrom')?.value || '',
        }),
      });
      state.dispatchBoard = data;
      toast(`Заказ #${orderId} возвращён в нераспределённые`);
      if (state.view === 'dispatch') renderDispatchBoard();
    } catch (e) { toast(e.message, true); }
  }

  async function openDispatchModalForOrder(orderId) {
    if (!state.foremen.length) await loadForemen();
    if (!state.dispatchBoard) {
      try {
        state.dispatchBoard = await api('/api/admin/dispatch/board?days=7');
        populateDispatchZones(state.dispatchBoard.highway_zones || []);
      } catch (e) {}
    }
    openDispatchModal(orderId);
  }

  function openDispatchModal(orderId) {
    const board = state.dispatchBoard;
    let slot = null;
    if (board) {
      slot = (board.unscheduled || []).find(x => String(x.order_id) === String(orderId));
      if (!slot) {
        for (const d of (board.days || [])) {
          slot = (d.slots || []).find(x => String(x.order_id) === String(orderId));
          if (slot) break;
        }
      }
    }
    const ordFallback = state.orders.find(x => String(x.id) === String(orderId));

    document.getElementById('dmOrderId').value = String(orderId);
    document.getElementById('dmModalTitle').textContent = `Рейс по заказу #${orderId}`;
    document.getElementById('dmOrderSummary').textContent = slot
      ? `${slot.client_name} · ${slot.delivery_address || slot.delivery_info || ''}`
      : (ordFallback ? `${ordFallback.clientName || ''} · ${ordFallback.deliveryAddress || ordFallback.deliveryInfo || ''}` : '');

    document.getElementById('dmDate').value = (slot && slot.scheduled_date) ? slot.scheduled_date : defaultDispatchDate();
    document.getElementById('dmTimeSlot').value = (slot && slot.time_slot) ? slot.time_slot : '09:00-13:00';

    const zoneSel = document.getElementById('dmZone');
    if (zoneSel && slot?.highway_zone) zoneSel.value = slot.highway_zone;

    const fmSel = document.getElementById('dmForemanSel');
    if (fmSel) {
      fmSel.innerHTML = '<option value="">— Без привязки / только доставка —</option>' +
        state.foremen.map(f => `<option value="${esc(f.id)}">👷 ${esc(f.name)} (${esc(f.phone || f.id)})</option>`).join('');
      const curFmId = slot?.assigned_foreman_id || ordFallback?.assignedForemanId || '';
      if (curFmId) fmSel.value = String(curFmId);
    }

    document.getElementById('dmVehicle').value = (slot && slot.vehicle_or_crew) ? slot.vehicle_or_crew : (ordFallback?.assignedForemanName || '');
    document.getElementById('dmTripGroup').value = (slot && slot.trip_group) ? slot.trip_group : '';
    document.getElementById('dmNote').value = (slot && slot.dispatch_note) ? slot.dispatch_note : '';

    const isAlreadyScheduled = !!(slot && slot.scheduled_date);
    document.getElementById('btnDmUnassign')?.classList.toggle('hidden', !isAlreadyScheduled);
    document.getElementById('dispatchModal').classList.remove('hidden');
  }

  function closeDispatchModal() {
    document.getElementById('dispatchModal')?.classList.add('hidden');
  }

  function onDmForemanSelect() {
    const fid = document.getElementById('dmForemanSel')?.value || '';
    if (!fid) return;
    const fm = state.foremen.find(x => String(x.id) === String(fid));
    const vInp = document.getElementById('dmVehicle');
    if (fm && vInp && !vInp.value.trim()) {
      vInp.value = fm.name;
    }
  }

  async function submitDispatchModal() {
    const oid = document.getElementById('dmOrderId')?.value || '';
    const fid = document.getElementById('dmForemanSel')?.value || '';
    const fm = fid ? state.foremen.find(x => String(x.id) === String(fid)) : null;
    await postDispatchAssign({
      order_id: oid,
      scheduled_date: document.getElementById('dmDate')?.value || defaultDispatchDate(),
      time_slot: document.getElementById('dmTimeSlot')?.value || '09:00-13:00',
      highway_zone: document.getElementById('dmZone')?.value || '',
      foreman_id: fid,
      foreman_name: fm ? fm.name : '',
      vehicle_or_crew: (document.getElementById('dmVehicle')?.value || '').trim(),
      trip_group: (document.getElementById('dmTripGroup')?.value || '').trim(),
      dispatch_note: (document.getElementById('dmNote')?.value || '').trim(),
    });
    closeDispatchModal();
    if (state.drawerOrderId === oid && document.getElementById('orderDrawer')?.classList.contains('open')) {
      openOrderDrawer(oid);
    }
  }

  async function unassignDispatchFromModal() {
    const oid = document.getElementById('dmOrderId')?.value || '';
    closeDispatchModal();
    if (oid) await unassignDispatch(oid);
  }

  async function loadDrafts() {
    const isAdmin = state.role === 'admin';
    const titleEl = document.getElementById('draftsPageTitle');
    const subEl = document.getElementById('draftsPageSub');
    if (titleEl) titleEl.textContent = isAdmin ? 'Незавершённые черновики клиентов' : 'Мои черновики смет';
    if (subEl) subEl.textContent = isAdmin
      ? 'Брошенные расчёты клиентов и статус автоматических напоминаний (1ч / 3ч / 6ч)'
      : 'Сохранённые расчёты с телефона и ПК — откройте любой черновик в калькуляторе в 1 клик';

    try {
      const endpoint = isAdmin ? '/api/admin/order-drafts' : '/api/order-drafts';
      const data = await api(endpoint);
      const rows = Array.isArray(data.drafts) ? data.drafts : [];
      state.draftsCache = rows;

      if (isAdmin) {
        const st = data.stats || {};
        document.getElementById('draftsKpiGrid').innerHTML = [
          { l: 'Открытые черновики', v: st.total || 0 },
          { l: 'Потенциал суммы', v: fmtRub(st.amount || 0) },
          { l: 'Без напоминаний', v: st.untouched || 0 },
          { l: 'Сконвертировано в заказ', v: st.converted || 0 },
        ].map(x => `<div class="kpi-card"><div class="kpi-top">${x.l}</div><div class="kpi-value tabular" style="font-size:24px;">${x.v}</div></div>`).join('');
      } else {
        const totAmt = rows.reduce((s, d) => s + Number(d.total_sum || 0), 0);
        document.getElementById('draftsKpiGrid').innerHTML = [
          { l: 'Моих черновиков', v: rows.length },
          { l: 'Сумма черновиков', v: fmtRub(totAmt) },
        ].map(x => `<div class="kpi-card"><div class="kpi-top">${x.l}</div><div class="kpi-value tabular" style="font-size:24px;">${x.v}</div></div>`).join('');
      }

      const bDr = document.getElementById('badgeDrafts');
      if (bDr) { bDr.textContent = String(rows.length); bDr.classList.toggle('hidden', rows.length <= 0); }

      const tbody = document.getElementById('draftsTableBody');
      tbody.innerHTML = rows.length
        ? rows.map((d, idx) => `
            <tr>
              <td><b>${esc(d.client_name || d.email || d.user_id || 'Клиент')}</b><div class="muted" style="font-size:11.5px;">${esc(d.phone || d.email || '')}</div></td>
              <td>${esc(d.title || 'Черновик')} <span class="badge badge-gray">${esc(d.order_kind || 'client')}</span></td>
              <td class="tabular" style="font-weight:700;">${fmtRub(d.total_sum)}</td>
              <td class="tabular">${(d.state?.items || []).length}</td>
              <td><span class="badge badge-blue">${d.reminder_stage || 0} / 3</span></td>
              <td class="tabular muted" style="font-size:12px;">${d.updated_ts ? new Date(Number(d.updated_ts) * 1000).toLocaleString('ru-RU') : '—'}</td>
              <td class="text-right" style="white-space:nowrap;">
                <button type="button" class="btn btn-primary btn-sm" onclick="Desk.restoreDraftInCalc(${idx})">📂 В калькулятор</button>
                ${!isAdmin ? `<button type="button" class="btn btn-danger btn-sm" onclick="Desk.deleteMyDraft('${esc(d.draft_id)}')">🗑</button>` : ''}
              </td>
            </tr>`).join('')
        : '<tr><td colspan="7" class="muted" style="text-align:center; padding:26px;">Открытых черновиков пока нет</td></tr>';
    } catch (e) { toast('Ошибка загрузки черновиков: ' + e.message, true); }
  }

  async function restoreDraftInCalc(idx) {
    const dr = state.draftsCache[idx];
    if (!dr) return;
    const form = dr.state?.form || {};
    await applyFormParamsToCalculator(form);
    toast('Черновик загружен в калькулятор');
  }

  async function deleteMyDraft(draftId) {
    if (!confirm('Удалить этот черновик?')) return;
    try {
      await api(`/api/order-drafts/${encodeURIComponent(draftId)}`, { method: 'DELETE', body: JSON.stringify({}) });
      toast('Черновик удалён');
      loadDrafts();
    } catch (e) { toast(e.message, true); }
  }

  async function repeatOrderInCalc(orderId) {
    const ord = state.orders.find(x => String(x.id) === String(orderId));
    if (!ord || !ord.repeatParams) return toast('Параметры для повтора недоступны', true);
    const rp = ord.repeatParams;
    closeOrderDrawer();
    await applyFormParamsToCalculator({
      mode: rp.orderMode === 'combined' ? 'combined' : (rp.orderMode === 'works' ? 'works' : 'materials'),
      equip_type: rp.equipType,
      chosen_kesson: rp.chosenKesson,
      chosen_tank: rp.chosenTank,
      chosen_pump: rp.chosenPump,
      price_tier: rp.priceTier,
      depth: rp.depth,
      distance: rp.distance,
      distance_2: rp.distance2,
      houses_count: rp.housesCount,
      include_heat_cable: rp.includeHeatCable,
      heat_cable_length: rp.heatCableLength,
      include_adapter_hydrants: rp.includeAdapterHydrants,
      delivery_address: ord.deliveryAddress || '',
      end_client_name: ord.endClientName || '',
      customer_phone: ord.customerPhone || '',
      works_items: (ord.items || []).filter(it => it.isWork && it.itemKey !== 'work_distance_over_150km').map(it => ({ item_key: it.itemKey, qty: it.qty })),
    });
    toast(`Параметры заказа #${orderId} загружены в калькулятор`);
  }

  async function applyFormParamsToCalculator(form) {
    state.manualQuantities = new Map();
    navigate('calculator');
    if (!state.config) await initCalculator();
    const m = form.mode === 'combined' ? 'combined' : (form.mode === 'works' ? 'works' : 'materials');
    setCalcMode(m, true);
    const setVal = (id, v) => { const el = document.getElementById(id); if (el && v !== undefined && v !== null && v !== '') el.value = String(v); };
    setVal('cEquipType', form.equip_type);
    onCalcEquipChange(true);
    setVal('cKesson', form.chosen_kesson);
    setVal('cTank', form.chosen_tank);
    setVal('cPump', form.chosen_pump);
    setVal('cTier', form.price_tier);
    setVal('cDepth', form.depth);
    setVal('cDistance', form.distance);
    setVal('cDistance2', form.distance_2);
    setVal('cHouses', form.houses_count);
    onCalcHousesChange();
    const hc = document.getElementById('cHeatCable');
    if (hc) { hc.checked = !!form.include_heat_cable; onCalcHeatToggle(); }
    setVal('cHeatLen', form.heat_cable_length);
    const hy = document.getElementById('cHydrants');
    if (hy) hy.checked = !!form.include_adapter_hydrants;
    setVal('cAddress', form.delivery_address);
    setVal('cEndClientName', form.end_client_name);
    setVal('cEndClientPhone', form.customer_phone);

    state.calcSelectedWorks = {};
    if (Array.isArray(form.works_items)) {
      form.works_items.forEach(w => {
        const k = w.item_key || w.code;
        if (k && Number(w.qty || 0) > 0) state.calcSelectedWorks[k] = Number(w.qty);
      });
    }
    renderCalcWorksList();
    calcRecalculate();
  }

  // ---- Partner Saved Contact Template + KP Dealer Margin ----
  function savePartnerTemplate(silent = false) {
    const tpl = {
      name: (document.getElementById('cPartnerName')?.value || '').trim(),
      company: (document.getElementById('cPartnerCompany')?.value || '').trim(),
      phone: (document.getElementById('cPartnerPhone')?.value || '').trim(),
      email: (document.getElementById('cPartnerEmail')?.value || '').trim(),
      kpCompany: (document.getElementById('kpCompany')?.value || '').trim(),
      kpInstallerName: (document.getElementById('kpInstallerName')?.value || '').trim(),
      kpInstallerPhone: (document.getElementById('kpInstallerPhone')?.value || '').trim(),
    };
    try { localStorage.setItem('mishka_partner_profile', JSON.stringify(tpl)); } catch (e) {}
    if (!silent) toast('Ваши реквизиты сохранены — будут подставляться автоматически');
  }

  function applyPartnerTemplateToForm() {
    let tpl = {};
    try { tpl = JSON.parse(localStorage.getItem('mishka_partner_profile') || '{}') || {}; } catch (e) {}
    const fillIfEmpty = (id, v) => { const el = document.getElementById(id); if (el && !el.value && v) el.value = v; };
    fillIfEmpty('cPartnerName', tpl.name || state.actor?.name || '');
    fillIfEmpty('cPartnerCompany', tpl.company || state.actor?.company || '');
    fillIfEmpty('cPartnerPhone', tpl.phone || state.actor?.phone || '');
    fillIfEmpty('cPartnerEmail', tpl.email || state.actor?.email || '');
    fillIfEmpty('kpCompany', tpl.kpCompany || tpl.company || state.actor?.company || '');
    fillIfEmpty('kpInstallerName', tpl.kpInstallerName || tpl.name || state.actor?.name || '');
    fillIfEmpty('kpInstallerPhone', tpl.kpInstallerPhone || tpl.phone || state.actor?.phone || '');
  }

  function toggleKpMarginBox() {
    const body = document.getElementById('kpMarginBody');
    const chev = document.getElementById('kpMarginChevron');
    if (!body) return;
    const h = body.classList.toggle('hidden');
    if (chev) chev.textContent = h ? '▸' : '▾';
    if (!h) updateKpMarginPreview();
  }

  function updateKpMarginPreview() {
    const el = document.getElementById('kpMarginPreview');
    if (!el) return;
    const base = Number(state.calcResult?.total || 0);
    const mode = document.getElementById('kpMarginMode')?.value || 'none';
    const val = Number(document.getElementById('kpMarginVal')?.value || 0);
    let finalClient = base;
    if (mode === 'percent' && val !== 0) finalClient = base * Math.max(0, 1 + val / 100);
    else if (mode === 'fixed' && val !== 0) finalClient = Math.max(0, base + val);
    const profit = finalClient - base;
    el.textContent = mode === 'none' || val === 0
      ? `Итого в КП для клиента: ${fmtRub(base)} (без наценки)`
      : `Итого в КП для клиента: ${fmtRub(finalClient)} (ваша маржа: ${profit >= 0 ? '+' : ''}${fmtRub(profit)})`;
  }

  // ---- Order Drawer: Photos (Auth Blob Loader), Lightbox, Cash Confirm, Item Qty Edit ----
  async function hydrateDrawerPhotos(photos) {
    for (const p of photos) {
      try {
        const res = await fetch(p.url || `/api/v2/media/${encodeURIComponent(p.media_id)}`, { headers: authHeaders() });
        if (!res.ok) continue;
        const blob = await res.blob();
        const objUrl = URL.createObjectURL(blob);
        state.photoBlobUrls.push(objUrl);
        p._blobUrl = objUrl;
        const img = document.getElementById('pthumb_' + p.media_id);
        if (img) img.src = objUrl;
      } catch (e) {}
    }
  }

  function openPhotoLightbox(mediaId, caption) {
    const p = (state.drawerPhotos || []).find(x => String(x.media_id) === String(mediaId));
    if (!p || !p._blobUrl) return toast('Фото ещё загружается…');
    document.getElementById('photoLightboxImg').src = p._blobUrl;
    document.getElementById('photoLightboxCaption').textContent = caption || p.filename || '';
    document.getElementById('photoLightbox').classList.remove('hidden');
  }

  function closePhotoLightbox() {
    document.getElementById('photoLightbox')?.classList.add('hidden');
  }

  async function confirmCashReport(orderId, reportId) {
    if (!confirm('Подтвердить получение наличных и зачислить сумму в оплату заказа?')) return;
    try {
      await api(`/api/v2/orders/${encodeURIComponent(orderId)}/cash_report/${encodeURIComponent(reportId)}/confirm`, {
        method: 'POST',
        body: JSON.stringify({}),
      });
      toast('Получение наличных подтверждено');
      await openOrderDrawer(orderId);
      loadOrders(true);
      if (state.view === 'dashboard') loadDashboard();
    } catch (e) { toast(e.message, true); }
  }

  async function changeOrderItemQty(orderId, idx, newQty) {
    if (newQty <= 0 && !confirm('Удалить эту позицию из заказа?')) return;
    try {
      await api('/api/admin/update_item_qty', {
        method: 'POST',
        body: JSON.stringify({ order_id: orderId, item_index: idx, qty: newQty }),
      });
      toast('Состав заказа обновлён');
      await openOrderDrawer(orderId);
      loadOrders(true);
      if (state.view === 'dashboard') loadDashboard();
    } catch (e) { toast(e.message, true); }
  }

  function promptOrderItemQty(orderId, idx, curQty) {
    const val = prompt('Новое количество позиции (0 — удалить):', String(curQty));
    if (val === null) return;
    const n = Number(val.replace(',', '.'));
    if (!Number.isFinite(n) || n < 0) return toast('Некорректное число', true);
    changeOrderItemQty(orderId, idx, n);
  }

  async function removeOrderItem(orderId, idx) {
    if (!confirm('Удалить позицию из заказа и пересчитать резерв?')) return;
    try {
      await api('/api/admin/remove_item', {
        method: 'POST',
        body: JSON.stringify({ order_id: orderId, item_index: idx }),
      });
      toast('Позиция удалена из заказа');
      await openOrderDrawer(orderId);
      loadOrders(true);
      if (state.view === 'dashboard') loadDashboard();
    } catch (e) { toast(e.message, true); }
  }

  // ---- Admin View: Pricing, Excel Import, Snapshots, Margin Guard, SQLite Backups ----
  async function loadPricingView() {
    try {
      const resp = await api('/api/config');
      state.pricingConfig = JSON.parse(JSON.stringify(resp.config || {}));
      switchPricingTab(state.pricingTab || 'editor');
    } catch (e) { toast('Ошибка загрузки каталога: ' + e.message, true); }
  }

  function switchPricingTab(tab) {
    state.pricingTab = tab;
    document.querySelectorAll('[data-ptab]').forEach(b => b.classList.toggle('active', b.getAttribute('data-ptab') === tab));
    document.getElementById('pTabEditor')?.classList.toggle('hidden', tab !== 'editor');
    document.getElementById('pTabExcel')?.classList.toggle('hidden', tab !== 'excel');
    document.getElementById('pTabMargins')?.classList.toggle('hidden', tab !== 'margins');
    document.getElementById('pTabBackups')?.classList.toggle('hidden', tab !== 'backups');
    if (tab === 'editor') renderPricingEditor();
    else if (tab === 'excel') loadCatalogSnapshots();
    else if (tab === 'margins') loadMargins();
    else if (tab === 'backups') loadDbBackups();
  }

  function renderPricingEditor() {
    const cfg = state.pricingConfig;
    const tbody = document.getElementById('prEditorBody');
    if (!cfg || !tbody) return;
    const cat = document.getElementById('prCatSelect')?.value || 'kesson';
    const q = (document.getElementById('prSearch')?.value || '').trim().toLowerCase();
    const col1 = document.getElementById('prColPrice1');
    const col2 = document.getElementById('prColPrice2');

    let rowsHtml = '';
    let count = 0;

    if (cat === 'kesson') {
      if (col1) col1.textContent = 'Дилер (-40%), ₽';
      if (col2) { col2.textContent = 'Розница, ₽'; col2.classList.remove('hidden'); }
      Object.entries(cfg.kesson_models || {}).forEach(([k, v]) => {
        if (k === 'kesson_long') return;
        if (q && !`${k} ${v.name || ''}`.toLowerCase().includes(q)) return;
        count++;
        rowsHtml += `<tr>
          <td class="tabular muted" style="font-size:12px;">${esc(k)}</td>
          <td style="font-weight:600;">${esc(v.name || k)}</td>
          <td><input type="number" step="10" class="input tabular" style="height:32px; width:130px;" value="${Number(v.dealer_price ?? v.price ?? 0)}" oninput="Desk.updatePricingCell('kesson','${esc(k)}','dealer_price',this.value)"></td>
          <td><input type="number" step="10" class="input tabular" style="height:32px; width:130px;" value="${Number(v.retail_price ?? v.price ?? 0)}" oninput="Desk.updatePricingCell('kesson','${esc(k)}','retail_price',this.value)"></td>
        </tr>`;
      });
    } else if (cat === 'pumps' || cat === 'tanks') {
      const mapKey = cat === 'pumps' ? 'pump_catalog' : 'tank_catalog';
      if (col1) col1.textContent = 'Цена, ₽';
      if (col2) col2.classList.add('hidden');
      Object.entries(cfg[mapKey] || {}).forEach(([k, v]) => {
        if (k === 'pump_none') return;
        if (q && !`${k} ${v.name || ''}`.toLowerCase().includes(q)) return;
        count++;
        rowsHtml += `<tr>
          <td class="tabular muted" style="font-size:12px;">${esc(k)}</td>
          <td style="font-weight:600;">${esc(v.name || k)}</td>
          <td><input type="number" step="1" class="input tabular" style="height:32px; width:130px;" value="${Number(v.price ?? 0)}" oninput="Desk.updatePricingCell('${mapKey}','${esc(k)}','price',this.value)"></td>
        </tr>`;
      });
    } else if (cat === 'extras' || cat === 'works') {
      const arrKey = cat === 'extras' ? 'extra_catalog' : 'services_catalog';
      if (col1) col1.textContent = 'Цена, ₽';
      if (col2) { col2.textContent = 'Ед. изм.'; col2.classList.remove('hidden'); }
      (cfg[arrKey] || []).forEach((it, idx) => {
        if (q && !`${it.code || ''} ${it.name || ''}`.toLowerCase().includes(q)) return;
        count++;
        rowsHtml += `<tr>
          <td class="tabular muted" style="font-size:12px;">${esc(it.code || idx)}</td>
          <td style="font-weight:600;">${esc(it.name || '')}</td>
          <td><input type="number" step="1" class="input tabular" style="height:32px; width:130px;" value="${Number(it.price ?? 0)}" oninput="Desk.updatePricingCell('${arrKey}',${idx},'price',this.value)"></td>
          <td class="muted">${esc(it.unit || 'шт')}</td>
        </tr>`;
      });
    }

    const badge = document.getElementById('prCountBadge');
    if (badge) badge.textContent = `${count} поз.`;
    tbody.innerHTML = rowsHtml || '<tr><td colspan="4" class="muted" style="text-align:center; padding:24px;">Позиций не найдено</td></tr>';
  }

  function updatePricingCell(section, keyOrIdx, field, rawVal) {
    const cfg = state.pricingConfig;
    if (!cfg) return;
    const val = Number(rawVal || 0);
    if (section === 'kesson') {
      if (!cfg.kesson_models?.[keyOrIdx]) return;
      cfg.kesson_models[keyOrIdx][field] = val;
      if (field === 'dealer_price') cfg.kesson_models[keyOrIdx].price = val;
    } else if (section === 'pump_catalog' || section === 'tank_catalog') {
      if (cfg[section]?.[keyOrIdx]) cfg[section][keyOrIdx][field] = val;
    } else if (section === 'extra_catalog' || section === 'services_catalog') {
      const item = cfg[section]?.[Number(keyOrIdx)];
      if (item) {
        item[field] = val;
        if (section === 'extra_catalog' && cfg.prices && item.code) cfg.prices[item.code] = val;
      }
    }
  }

  async function savePricingConfig() {
    if (!state.pricingConfig) return;
    try {
      const resp = await api('/api/admin/save_config', {
        method: 'POST',
        body: JSON.stringify({ config: state.pricingConfig, send_backup: true }),
      });
      state.config = resp.config || state.pricingConfig;
      state.pricingConfig = JSON.parse(JSON.stringify(state.config));
      toast('Прайс сохранён и снимок для отката создан ✅');
    } catch (e) { toast('Ошибка сохранения прайса: ' + e.message, true); }
  }

  async function previewExcelImport() {
    const inp = document.getElementById('prExcelFile');
    const file = inp?.files?.[0];
    if (!file) return toast('Выберите .xlsx файл прайса', true);
    const box = document.getElementById('prExcelPreviewBox');
    box.classList.remove('hidden');
    box.innerHTML = '<div class="muted">Анализируем Excel-файл…</div>';
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await api('/api/admin/catalog/import/preview', { method: 'POST', body: fd });
      state.excelPreviewToken = res.preview_token || '';
      const st = res.stats || {};
      const warns = (res.warnings || []).map(w => `<div style="color:var(--amber); font-size:12px;">• ${esc(w)}</div>`).join('');
      const chg = (res.changes_preview || []).slice(0, 15).map(c =>
        `<div style="font-size:12px;">• [${esc(c.sheet)}] ${esc(c.name)} — ${c.action === 'Цена' ? `${fmtRub(c.old_price)} → <b>${fmtRub(c.new_price)}</b>` : esc(c.action)}</div>`
      ).join('');
      box.innerHTML = `
        <div style="font-weight:700; margin-bottom:8px;">Предпросмотр изменений: ${esc(file.name)}</div>
        <div style="display:flex; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
          <span class="badge badge-blue">Цен: ${st.updated_prices || 0}</span>
          <span class="badge badge-green">Остатков: ${st.updated_stock || 0}</span>
          <span class="badge badge-amber">Добавлено: ${st.added || 0}</span>
          <span class="badge badge-red">Удалено: ${st.deleted || 0}</span>
        </div>
        ${warns ? `<div style="margin-bottom:8px;">${warns}</div>` : ''}
        ${chg ? `<div style="margin-bottom:12px; max-height:180px; overflow-y:auto;">${chg}</div>` : ''}
        <button type="button" class="btn btn-emerald" onclick="Desk.commitExcelImport()">✅ Применить изменения из Excel</button>`;
    } catch (e) {
      box.innerHTML = `<div style="color:var(--danger);">${esc(e.message)}</div>`;
    }
  }

  async function commitExcelImport() {
    if (!state.excelPreviewToken) return;
    try {
      const res = await api('/api/admin/catalog/import/commit', {
        method: 'POST',
        body: JSON.stringify({ preview_token: state.excelPreviewToken }),
      });
      state.excelPreviewToken = '';
      document.getElementById('prExcelPreviewBox').classList.add('hidden');
      state.config = null;
      toast(res.summary || 'Прайс успешно применён из Excel ✅');
      loadPricingView();
      loadCatalogSnapshots();
    } catch (e) { toast(e.message, true); }
  }

  async function loadCatalogSnapshots() {
    const tbody = document.getElementById('prSnapshotsBody');
    if (!tbody) return;
    try {
      const res = await api('/api/admin/catalog/snapshots');
      const snaps = res.snapshots || [];
      tbody.innerHTML = snaps.length
        ? snaps.map(s => `
            <tr>
              <td class="tabular" style="font-weight:700;"><code>${esc(s.snapshot_id)}</code></td>
              <td class="tabular muted">${esc(s.created_at || '—')}</td>
              <td>${esc(s.reason || '—')}</td>
              <td class="muted">${esc(s.actor || '—')}</td>
              <td class="text-right"><button type="button" class="btn btn-sm" onclick="Desk.rollbackCatalogSnapshot('${esc(s.snapshot_id)}')">↩ Откатить</button></td>
            </tr>`).join('')
        : '<tr><td colspan="5" class="muted" style="text-align:center; padding:20px;">Снимков пока нет</td></tr>';
    } catch (e) { tbody.innerHTML = `<tr><td colspan="5" style="color:var(--danger);">${esc(e.message)}</td></tr>`; }
  }

  async function rollbackCatalogSnapshot(snapId) {
    if (!confirm(`Откатить каталог цен на снимок ${snapId}? Текущая версия будет сохранена в отдельный снимок.`)) return;
    try {
      await api('/api/admin/catalog/rollback', { method: 'POST', body: JSON.stringify({ snapshot_id: snapId }) });
      state.config = null;
      toast(`Каталог восстановлен из снимка ${snapId}`);
      loadPricingView();
    } catch (e) { toast(e.message, true); }
  }

  async function loadMargins() {
    const tbody = document.getElementById('prMarginsBody');
    const kpiBox = document.getElementById('prMarginsKpi');
    const warnBox = document.getElementById('prMarginsWarnings');
    if (!tbody) return;
    try {
      const res = await api('/api/admin/margins');
      const items = res.items || [];
      const warns = res.warnings || [];
      kpiBox.innerHTML = [
        { l: 'Порог мин. маржи', v: `${res.min_margin_pct ?? 12}%` },
        { l: 'Отслеживается SKU', v: String(res.tracked_count ?? items.length) },
        { l: 'Ниже порога (риск)', v: String(res.low_margin_count ?? 0) },
        { l: 'Предупреждений', v: String(warns.length) },
      ].map(x => `<div class="kpi-card"><div class="kpi-top">${x.l}</div><div class="kpi-value tabular" style="font-size:24px;">${x.v}</div></div>`).join('');

      warnBox.innerHTML = warns.length
        ? `<div class="card" style="background:var(--amber-soft); border-color:var(--amber); padding:12px 14px;">${warns.slice(0, 8).map(w => `<div style="font-size:12.5px; margin-bottom:4px;">${esc(w)}</div>`).join('')}</div>`
        : '';

      tbody.innerHTML = items.length
        ? items.map(it => `
            <tr>
              <td class="tabular muted" style="font-size:12px;">${esc(it.sku)}</td>
              <td><span class="badge badge-gray">${esc(it.category)}</span></td>
              <td style="font-weight:600;">${esc(it.name)}</td>
              <td class="tabular">${fmtRub(it.cost_price)}</td>
              <td class="tabular">${fmtRub(it.sell_price)}</td>
              <td class="tabular" style="font-weight:700;">${fmtRub(it.margin_rub)}</td>
              <td class="tabular" style="font-weight:700; color:${it.is_low ? 'var(--danger)' : 'var(--emerald)'};">${it.margin_pct}%</td>
              <td>${it.is_low ? '<span class="badge badge-red">Низкая</span>' : '<span class="badge badge-green">Норма</span>'}</td>
            </tr>`).join('')
        : '<tr><td colspan="8" class="muted" style="text-align:center; padding:24px;">Себестоимости ещё не заданы (заполните колонку себестоимости в Excel-шаблоне)</td></tr>';
    } catch (e) { tbody.innerHTML = `<tr><td colspan="8" style="color:var(--danger);">${esc(e.message)}</td></tr>`; }
  }

  async function loadDbBackups() {
    const tbody = document.getElementById('prBackupsBody');
    if (!tbody) return;
    try {
      const res = await api('/api/admin/db/backups');
      const bkps = res.backups || [];
      tbody.innerHTML = bkps.length
        ? bkps.map(b => `
            <tr>
              <td style="font-weight:700;"><code>${esc(b.filename)}</code></td>
              <td class="tabular muted">${esc(b.created_at || '—')}</td>
              <td class="tabular">${b.size_kb} КБ</td>
              <td class="text-right"><button type="button" class="btn btn-sm" onclick="Desk.downloadWithAuth('/api/admin/db/backups/${encodeURIComponent(b.filename)}', '${esc(b.filename)}')">⬇ Скачать .zip</button></td>
            </tr>`).join('')
        : '<tr><td colspan="4" class="muted" style="text-align:center; padding:20px;">Архивов бэкапов пока нет — нажмите «Создать бэкап сейчас»</td></tr>';
    } catch (e) { tbody.innerHTML = `<tr><td colspan="4" style="color:var(--danger);">${esc(e.message)}</td></tr>`; }
  }

  async function runDbBackupNow() {
    const btn = document.getElementById('btnRunDbBackup');
    if (btn) { btn.disabled = true; btn.textContent = 'Создание бэкапа…'; }
    try {
      const res = await api('/api/admin/db/backup_now', { method: 'POST', body: JSON.stringify({ send_to_telegram: true }) });
      toast(`Бэкап создан: ${res.backup?.filename || 'OK'} (${res.backup?.size_kb || 0} КБ)`);
      loadDbBackups();
    } catch (e) {
      toast('Ошибка бэкапа: ' + e.message, true);
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = '🗄 Создать бэкап сейчас'; }
    }
  }

  // ---- Admin View: Audit Log ----
  async function loadAuditLog() {
    const tbody = document.getElementById('auditTableBody');
    if (tbody) tbody.innerHTML = '<tr><td colspan="5" class="muted" style="text-align:center; padding:20px;">Загрузка журнала…</td></tr>';
    try {
      const res = await api('/api/admin/audit_log?limit=200');
      state.auditEntries = Array.isArray(res.entries) ? res.entries : [];
      renderAuditTable();
    } catch (e) {
      if (tbody) tbody.innerHTML = `<tr><td colspan="5" style="color:var(--danger);">${esc(e.message)}</td></tr>`;
    }
  }

  function renderAuditTable() {
    const tbody = document.getElementById('auditTableBody');
    if (!tbody) return;
    const q = (document.getElementById('auditSearch')?.value || '').trim().toLowerCase();
    const actFilter = (document.getElementById('auditActionFilter')?.value || '').trim().toLowerCase();
    const rows = (state.auditEntries || []).filter(e => {
      if (actFilter && !String(e.action || '').toLowerCase().includes(actFilter)) return false;
      if (!q) return true;
      return `${e.ts} ${e.actor} ${e.action} ${e.entity_id} ${e.summary}`.toLowerCase().includes(q);
    });
    tbody.innerHTML = rows.length
      ? rows.map(e => `
          <tr>
            <td class="tabular muted" style="font-size:12px; white-space:nowrap;">${esc(e.ts || '—')}</td>
            <td style="font-weight:600;">${esc(e.actor || '—')}</td>
            <td><span class="badge badge-gray">${esc(e.action || '—')}</span></td>
            <td class="tabular"><code>${esc(e.entity_id || '—')}</code></td>
            <td>${esc(e.summary || '—')}</td>
          </tr>`).join('')
      : '<tr><td colspan="5" class="muted" style="text-align:center; padding:24px;">Событий по фильтру не найдено</td></tr>';
  }

  async function loadTeam() {
    try {
      const [staffRes, envRes] = await Promise.all([
        api('/api/admin/staff'),
        api('/api/v2/admin/env_roles').catch(() => ({ data: {} })),
      ]);
      const staff = staffRes.data || [];
      document.getElementById('teamTableBody').innerHTML = staff.map(u => `
        <tr>
          <td style="font-weight:700;">${esc(u.name || '—')}</td>
          <td>${esc(u.email || u.login || '—')}</td>
          <td>${esc(u.phone || '—')}</td>
          <td><span class="badge badge-blue">${esc(roleLabel(u.role))}</span></td>
          <td>${u.blocked ? '<span class="badge badge-red">Заблокирован</span>' : '<span class="badge badge-green">Активен</span>'}</td>
          <td class="text-right">
            <button type="button" class="btn btn-sm" onclick="Desk.toggleStaffBlock('${esc(u.id)}', ${!u.blocked})">${u.blocked ? 'Разблокировать' : 'Заблокировать'}</button>
          </td>
        </tr>`).join('');

      const env = envRes.data || envRes || {};
      const admins = env.admins || env.admin || [];
      const wh = env.warehouse || [];
      const fm = env.foremen || env.foreman || [];
      document.getElementById('envRolesBox').innerHTML = `
        <div class="kv-grid">
          <div class="kv-k">Владельцы (admin)</div><div class="kv-v">${Array.isArray(admins) ? admins.map(x => esc(typeof x === 'object' ? `${x.name || ''} (${x.id || ''})` : x)).join(', ') || '—' : esc(JSON.stringify(admins))}</div>
          <div class="kv-k">Склад (warehouse)</div><div class="kv-v">${Array.isArray(wh) ? wh.map(x => esc(typeof x === 'object' ? `${x.name || ''} (${x.id || ''})` : x)).join(', ') || '—' : esc(JSON.stringify(wh))}</div>
          <div class="kv-k">Бригадиры (foreman)</div><div class="kv-v">${Array.isArray(fm) ? fm.map(x => esc(typeof x === 'object' ? `${x.name || ''} (${x.id || ''})` : x)).join(', ') || '—' : esc(JSON.stringify(fm))}</div>
        </div>`;
    } catch (e) { toast('Ошибка загрузки команды: ' + e.message, true); }
  }

  function openStaffModal() { document.getElementById('staffModal').classList.remove('hidden'); }
  function closeStaffModal() { document.getElementById('staffModal').classList.add('hidden'); }

  async function createStaff() {
    const payload = {
      name: (document.getElementById('smName').value || '').trim(),
      email: (document.getElementById('smEmail').value || '').trim(),
      phone: (document.getElementById('smPhone').value || '').trim(),
      role: document.getElementById('smRole').value,
      password: (document.getElementById('smPassword').value || '').trim(),
    };
    try {
      await api('/api/admin/staff', { method: 'POST', body: JSON.stringify(payload) });
      toast('Сотрудник создан — вход по Email активирован');
      closeStaffModal();
      loadTeam();
    } catch (e) { toast(e.message, true); }
  }

  async function toggleStaffBlock(userId, blocked) {
    try {
      await api(`/api/admin/staff/${encodeURIComponent(userId)}`, {
        method: 'PUT',
        body: JSON.stringify({ blocked }),
      });
      toast(blocked ? 'Учётная запись заблокирована' : 'Доступ восстановлен');
      loadTeam();
    } catch (e) { toast(e.message, true); }
  }

  function bindGlobalSearch() {
    const inp = document.getElementById('globalSearchInput');
    const dd = document.getElementById('globalSearchResults');
    if (!inp || !dd) return;

    document.addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === 'k' || e.key.toLowerCase() === 'g')) {
        e.preventDefault();
        inp.focus();
        inp.select();
      } else if (e.key === 'Escape') {
        dd.classList.add('hidden');
        closeOrderDrawer();
        closePhotoLightbox();
      }
    });

    inp.addEventListener('input', () => {
      const q = inp.value.trim().toLowerCase();
      if (!q) { dd.classList.add('hidden'); return; }
      const hits = [];
      state.orders.forEach(o => {
        if (`${o.id} ${o.clientName || ''} ${o.phone || ''} ${o.deliveryAddress || ''}`.toLowerCase().includes(q)) {
          hits.push({ type: 'Заказ', label: `#${o.id} · ${o.clientName || ''}`, sub: o.deliveryAddress || o.deliveryType || '', action: () => openOrderDrawer(String(o.id)) });
        }
      });
      state.clients.forEach(c => {
        if (`${c.name} ${c.company} ${c.email} ${c.phone}`.toLowerCase().includes(q)) {
          hits.push({ type: 'Клиент', label: c.name, sub: c.company || c.phone || c.email || '', action: () => { navigate('clients'); openClientDetail(encodeURIComponent(c.key)); } });
        }
      });
      (state.stockSummary?.items || []).forEach(it => {
        if (`${it.sku} ${it.name}`.toLowerCase().includes(q)) {
          hits.push({ type: 'Склад', label: it.name, sub: `SKU: ${it.sku} · свободно ${it.available_qty}`, action: () => { navigate('stock'); document.getElementById('stockSearch').value = it.sku; renderStockTables(); } });
        }
      });
      if (!hits.length) {
        dd.innerHTML = '<div class="muted" style="padding:10px; font-size:12.5px;">Ничего не найдено</div>';
      } else {
        dd.innerHTML = hits.slice(0, 10).map((h, i) => `
          <div class="search-hit" data-hit="${i}">
            <div><div style="font-weight:600; font-size:13px;">${esc(h.label)}</div><div class="muted" style="font-size:11.5px;">${esc(h.sub)}</div></div>
            <span class="badge badge-gray">${h.type}</span>
          </div>`).join('');
        dd.querySelectorAll('.search-hit').forEach(el => {
          el.onclick = () => {
            dd.classList.add('hidden');
            inp.value = '';
            hits[Number(el.getAttribute('data-hit'))].action();
          };
        });
      }
      dd.classList.remove('hidden');
    });

    document.addEventListener('click', e => {
      if (!e.target.closest('.global-search')) dd.classList.add('hidden');
      if (!e.target.closest('.addr-autocomplete-wrap')) document.getElementById('cAddrSuggestList')?.classList.add('hidden');
    });
  }

  document.addEventListener('DOMContentLoaded', init);

  return {
    toggleTheme, toggleSidebar, openInFullBrowser, switchAuthTab, loginPassword, sendEmailOtp, verifyEmailOtp, requestPasswordReset, confirmPasswordReset, logout,
    navigate, loadDashboard, setChartMode, exportOrdersCsv, downloadAnalyticsXlsx, downloadWithAuth, downloadMountingCard,
    loadOrders, renderOrdersTable, openOrderDrawer, closeOrderDrawer,
    orderConfirmWarehouse, toggleOrderItem, orderCollectAll, orderUpdateStatus, orderMarkPaid, orderCancel, assignForeman,
    toggleDrawerMcEditor, updateDrawerMcPreview, saveDrawerMountingCard,
    loadClients, renderClientsTable, openClientDetail, closeClientDetail, switchClientTab, saveClientDiscount, moderatePartner,
    loadStockSummary, renderStockTables, adjustStock, promptStockEdit,
    setCalcMode, onCalcEquipChange, onCalcHousesChange, onCalcHeatToggle, onCalcDeliveryModeChange,
    filterCalcExtras, addCalcExtra, removeCalcExtra,
    setCalcWorksFilter, renderCalcWorksList, changeCalcWorkQty, setCalcWorkQty,
    onDeskAddressInput, calcDeliveryQuote, locateDeskUser,
    calcRecalculate, calcDownloadPdf, calcCreateOrder, calcReset,
    setOrdersQuickFilter, setClientsQuickFilter,
    openPhotoLightbox, closePhotoLightbox, confirmCashReport,
    changeOrderItemQty, promptOrderItemQty, removeOrderItem,
    repeatOrderInCalc, restoreDraftInCalc, deleteMyDraft,
    savePartnerTemplate, toggleKpMarginBox, updateKpMarginPreview,
    loadPricingView, switchPricingTab, renderPricingEditor, updatePricingCell, savePricingConfig,
    previewExcelImport, commitExcelImport, loadCatalogSnapshots, rollbackCatalogSnapshot,
    loadMargins, loadDbBackups, runDbBackupNow,
    loadAuditLog, renderAuditTable,
    shiftDispatchDays, resetDispatchToday, loadDispatch, renderDispatchBoard,
    assignInlineDispatch, quickJoinDispatch, mergeDayZoneTrip, unassignDispatch,
    openDispatchModalForOrder, openDispatchModal, closeDispatchModal, onDmForemanSelect, submitDispatchModal, unassignDispatchFromModal,
    loadDrafts, loadTeam, openStaffModal, closeStaffModal, createStaff, toggleStaffBlock,
  };
})();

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
    calcResult: null,
    deliveryQuote: null,
    drawerOrderId: '',
  };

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
      const handoff = (params.get('handoff') || '').trim();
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

  function renderOrdersTable() {
    const tbody = document.getElementById('ordersTableBody');
    if (!tbody) return;
    const q = (document.getElementById('ordersSearch')?.value || '').trim().toLowerCase();
    const stFilter = (document.getElementById('ordersStatusFilter')?.value || '').trim().toLowerCase();
    const hideMoney = state.role === 'warehouse';

    const rows = state.orders.filter(o => {
      if (stFilter && String(o.internalStatus || '').toLowerCase() !== stFilter) return false;
      if (!q) return true;
      return `${o.id} ${o.clientName || ''} ${o.phone || ''} ${o.deliveryAddress || ''} ${o.assignedForemanName || ''}`.toLowerCase().includes(q);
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
      return `
        <tr class="clickable" onclick="Desk.openOrderDrawer('${esc(o.id)}')">
          <td>
            <div style="font-weight:700;">#${esc(o.id)} · ${esc(o.clientName || 'Заказчик')}</div>
            <div class="muted" style="font-size:11.5px;">${esc(o.phone || '')}</div>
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
          <td class="text-right"><button type="button" class="btn btn-sm">Таймлайн →</button></td>
        </tr>`;
    }).join('');
  }

  async function openOrderDrawer(orderId) {
    state.drawerOrderId = orderId;
    document.getElementById('drawerBackdrop').classList.add('open');
    document.getElementById('orderDrawer').classList.add('open');
    document.getElementById('drawerOrderTitle').textContent = `Заказ #${orderId}`;
    document.getElementById('drawerOrderMeta').textContent = 'Загрузка таймлайна…';
    document.getElementById('drawerOrderBody').innerHTML = '<div class="muted">Загрузка данных заказа…</div>';

    try {
      const data = await api(`/api/desk/orders/${encodeURIComponent(orderId)}/timeline`);
      renderOrderDrawer(data);
    } catch (e) {
      document.getElementById('drawerOrderBody').innerHTML = `<div style="color:var(--danger);">${esc(e.message)}</div>`;
    }
  }

  function closeOrderDrawer() {
    document.getElementById('drawerBackdrop').classList.remove('open');
    document.getElementById('orderDrawer').classList.remove('open');
  }

  function renderOrderDrawer(data) {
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

    const summaryHtml = `
      <div class="card" style="padding:14px; margin-bottom:16px; background:var(--surface-2);">
        <div class="kv-grid">
          <div class="kv-k">Клиент</div><div class="kv-v">${esc(o.clientName || '—')} (${esc(o.phone || '—')})</div>
          <div class="kv-k">Получение</div><div class="kv-v">${esc(o.deliveryType || '—')}</div>
          <div class="kv-k">Адрес / время</div><div class="kv-v">${esc(o.deliveryAddress || o.deliveryInfo || '—')}</div>
          ${(o.deliveryLat != null && o.deliveryLon != null) ? `<div class="kv-k">Геоточка</div><div class="kv-v tabular"><code>${Number(o.deliveryLat).toFixed(6)}, ${Number(o.deliveryLon).toFixed(6)}</code>${o.deliveryDistanceKm ? ` (${Math.round(Number(o.deliveryDistanceKm))} км)` : ''} · <a href="${esc(o.yandexNavURL || `https://yandex.ru/maps/?pt=${Number(o.deliveryLon).toFixed(6)},${Number(o.deliveryLat).toFixed(6)}&z=16&l=map`)}" target="_blank">Навигатор ↗</a> · <a href="https://yandex.ru/maps/?pt=${Number(o.deliveryLon).toFixed(6)},${Number(o.deliveryLat).toFixed(6)}&z=16&l=map" target="_blank">Карта ↗</a></div>` : ''}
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
    if (isAdmin || state.role === 'foreman') {
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.downloadWithAuth('/api/v2/orders/${esc(o.id)}/mounting_card.pdf', 'card_${esc(o.id)}.pdf')">📄 Карточка PDF</button>`;
      actionsHtml += `<button type="button" class="btn btn-sm" onclick="Desk.downloadWithAuth('/api/v2/orders/${esc(o.id)}/mounting_card.xlsx', 'card_${esc(o.id)}.xlsx')">📊 Excel</button>`;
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
    const itemsHtml = `
      <div style="font-weight:700; margin-bottom:8px;">Состав заказа (${items.length})</div>
      <div class="card" style="padding:8px 12px; margin-bottom:16px;">
        ${items.map((it, idx) => {
          const canCheck = isWh && !it.isWork && it.category !== 'delivery' && it.category !== 'bonus' && o.internalStatus === 'active';
          return `
            <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; padding:8px 0; border-bottom:1px solid var(--border);">
              <label style="display:flex; align-items:center; gap:9px; cursor:${canCheck ? 'pointer' : 'default'}; flex:1;">
                <input type="checkbox" ${it.isCollected ? 'checked' : ''} ${canCheck ? '' : 'disabled'} onchange="Desk.toggleOrderItem('${esc(o.id)}', ${idx})">
                <span style="font-size:13px; ${it.isCollected ? 'text-decoration:line-through; opacity:0.65;' : ''}">${esc(it.name)}</span>
              </label>
              <div class="tabular" style="font-size:12.5px; white-space:nowrap; text-align:right;">
                <b>${it.qty} ${esc(it.unit || 'шт')}</b>
                ${(!hideMoney && it.price != null) ? `<div class="muted" style="font-size:11px;">${fmtRub(it.price * it.qty)}</div>` : ''}
              </div>
            </div>`;
        }).join('')}
      </div>`;

    document.getElementById('drawerOrderBody').innerHTML = summaryHtml + actionsHtml + foremanHtml + timelineHtml + itemsHtml;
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

  function renderClientsTable() {
    const tbody = document.getElementById('clientsTableBody');
    if (!tbody) return;
    const q = (document.getElementById('clientsSearch')?.value || '').trim().toLowerCase();
    const rows = state.clients.filter(c => !q || `${c.name} ${c.company} ${c.email} ${c.phone} ${c.id}`.toLowerCase().includes(q));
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
    if (!state.calcResult) calcRecalculate();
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
  }

  function buildCalcPayload() {
    const delivMode = document.getElementById('cDeliveryMode').value;
    const payload = {
      mode: 'well',
      equip_type: document.getElementById('cEquipType').value,
      depth: Number(document.getElementById('cDepth').value || 40),
      distance: Number(document.getElementById('cDistance').value || 10),
      houses_count: Number(document.getElementById('cHouses').value || 1),
      chosen_kesson: document.getElementById('cKesson').value,
      chosen_pump: document.getElementById('cPump').value,
      chosen_tank: document.getElementById('cTank').value,
      price_tier: document.getElementById('cTier').value,
      include_heat_cable: document.getElementById('cHeatCable').checked,
      include_adapter_hydrants: document.getElementById('cHydrants').checked,
      client_name: (document.getElementById('cClientName').value || state.actor?.name || 'Клиент').trim(),
      phone: (document.getElementById('cClientPhone').value || state.actor?.phone || '').trim(),
      email: (document.getElementById('cClientEmail').value || state.actor?.email || '').trim(),
      is_delivery: delivMode === 'delivery',
      delivery_type: delivMode === 'delivery' ? 'Доставка ПК «МИШКА»' : 'Самовывоз со склада',
      delivery_address: (document.getElementById('cAddress').value || '').trim(),
    };
    if (state.deliveryQuote && delivMode === 'delivery') {
      Object.assign(payload, state.deliveryQuote);
    }
    return payload;
  }

  async function calcRecalculate() {
    try {
      const payload = buildCalcPayload();
      const resp = await api('/api/calculate', { method: 'POST', body: JSON.stringify(payload) });
      state.calcResult = resp;
      const items = resp.items || [];
      document.getElementById('cItemsBadge').textContent = `${items.length} поз.`;
      document.getElementById('cTotalSum').textContent = fmtRub(resp.total || 0);
      document.getElementById('cModifierNote').textContent = resp.personal_modifier
        ? `Применено персональное условие: ${resp.personal_modifier > 0 ? '+' : ''}${resp.personal_modifier}%`
        : 'Базовый прайс-лист ПК «МИШКА»';
      document.getElementById('cItemsList').innerHTML = items.length
        ? items.map(it => `
            <div style="display:flex; justify-content:space-between; gap:10px; padding:7px 0; border-bottom:1px solid var(--border); font-size:12.5px;">
              <div><b>${esc(it.name)}</b><div class="muted" style="font-size:11px;">${it.qty} ${esc(it.unit || 'шт')} × ${fmtRub(it.price)}</div></div>
              <div class="tabular" style="font-weight:700; white-space:nowrap;">${fmtRub(it.price * it.qty)}</div>
            </div>`).join('')
        : '<div class="muted">Смета пуста</div>';
    } catch (e) { toast('Ошибка расчёта: ' + e.message, true); }
  }

  async function calcDeliveryQuote() {
    const addr = (document.getElementById('cAddress').value || '').trim();
    if (!addr) return toast('Введите адрес объекта', true);
    document.getElementById('cDeliveryMode').value = 'delivery';
    const box = document.getElementById('cDeliveryQuoteInfo');
    box.textContent = 'Расчёт километража…';
    try {
      const resp = await api('/api/calculate_delivery', { method: 'POST', body: JSON.stringify({ delivery_address: addr }) });
      const q = resp.quote || resp;
      state.deliveryQuote = {
        delivery_distance_km: q.distance_km || q.delivery_distance_km,
        delivery_price: q.price || q.delivery_price,
        delivery_lat: q.lat || q.delivery_lat,
        delivery_lon: q.lon || q.delivery_lon,
        delivery_address: q.address || addr,
      };
      box.textContent = `Маршрут: ~${state.deliveryQuote.delivery_distance_km || '?'} км · доставка ${fmtRub(state.deliveryQuote.delivery_price || 0)}`;
      calcRecalculate();
    } catch (e) {
      box.textContent = 'Не удалось рассчитать маршрут: ' + e.message;
    }
  }

  async function calcDownloadPdf() {
    const payload = buildCalcPayload();
    if (state.calcResult?.items) payload.items = state.calcResult.items;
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
    if (state.calcResult?.items) payload.items = state.calcResult.items;
    if (!payload.items || !payload.items.length) return toast('Смета пуста', true);
    try {
      const resp = await api('/api/miniapp_order', { method: 'POST', body: JSON.stringify(payload) });
      const oid = resp.order_id || resp.data?.id || '';
      toast(`Заказ #${oid} успешно оформлен!`);
      await loadOrders(true);
      navigate('orders');
      if (oid) openOrderDrawer(String(oid));
    } catch (e) { toast('Ошибка оформления: ' + e.message, true); }
  }

  function calcReset() {
    document.getElementById('cDepth').value = 40;
    document.getElementById('cDistance').value = 10;
    document.getElementById('cHouses').value = '1';
    document.getElementById('cHeatCable').checked = false;
    document.getElementById('cHydrants').checked = false;
    state.deliveryQuote = null;
    document.getElementById('cDeliveryQuoteInfo').textContent = '';
    calcRecalculate();
  }

  async function loadDispatch() {
    const box = document.getElementById('dispatchBoardBox');
    box.innerHTML = '<div class="card muted">Загрузка шахматки рейсов…</div>';
    try {
      const data = await api('/api/admin/dispatch/board?days=7');
      const days = data.days || [];
      const unassigned = data.unassigned || [];
      let html = '';
      if (unassigned.length) {
        html += `
          <div class="card" style="margin-bottom:16px;">
            <div class="card-head"><h3 class="card-title">Нераспределённые заказы (${unassigned.length})</h3></div>
            <div style="display:flex; flex-wrap:wrap; gap:10px;">
              ${unassigned.map(u => `
                <div class="card" style="padding:12px 14px; background:var(--surface-2); min-width:240px; flex:1; max-width:340px; cursor:pointer;" onclick="Desk.openOrderDrawer('${esc(u.order_id || u.id)}')">
                  <div style="font-weight:700;">#${esc(u.order_id || u.id)} · ${esc(u.client_name || '')}</div>
                  <div class="muted" style="font-size:12px; margin-top:3px;">${esc(u.highway_zone || u.delivery_type || '')}</div>
                  <div class="muted" style="font-size:11.5px;">${esc(u.delivery_address || u.delivery_info || '—')}</div>
                </div>`).join('')}
            </div>
          </div>`;
      }
      html += `<div style="display:grid; grid-template-columns:repeat(auto-fill, minmax(280px, 1fr)); gap:14px;">
        ${days.map(d => `
          <div class="card">
            <div class="card-head"><h3 class="card-title">${esc(d.label || d.date)}</h3><span class="badge badge-blue">${(d.slots || []).length}</span></div>
            ${(d.slots || []).length
              ? d.slots.map(s => `
                  <div style="padding:10px; border-radius:10px; background:var(--surface-2); border:1px solid var(--border); margin-bottom:8px; cursor:pointer;" onclick="Desk.openOrderDrawer('${esc(s.order_id)}')">
                    <div style="font-weight:700;">#${esc(s.order_id)} · ${esc(s.time_slot || '')}</div>
                    <div style="font-size:12px;">${esc(s.client_name || '')}</div>
                    <div class="muted" style="font-size:11.5px;">${esc(s.highway_zone || '')} · ${esc(s.vehicle_or_crew || '')}</div>
                  </div>`).join('')
              : '<div class="muted" style="font-size:12.5px;">Нет запланированных рейсов</div>'}
          </div>`).join('')}
      </div>`;
      box.innerHTML = html;
    } catch (e) {
      box.innerHTML = `<div class="card" style="color:var(--danger);">${esc(e.message)}</div>`;
    }
  }

  async function loadDrafts() {
    try {
      const data = await api('/api/admin/order-drafts');
      const st = data.stats || {};
      document.getElementById('draftsKpiGrid').innerHTML = [
        { l: 'Открытые черновики', v: st.total || 0 },
        { l: 'Потенциал суммы', v: fmtRub(st.amount || 0) },
        { l: 'Без напоминаний', v: st.untouched || 0 },
        { l: 'Сконвертировано в заказ', v: st.converted || 0 },
      ].map(x => `<div class="kpi-card"><div class="kpi-top">${x.l}</div><div class="kpi-value tabular" style="font-size:24px;">${x.v}</div></div>`).join('');

      const rows = data.drafts || [];
      const tbody = document.getElementById('draftsTableBody');
      tbody.innerHTML = rows.length
        ? rows.map(d => `
            <tr>
              <td><b>${esc(d.client_name || d.email || d.user_id || 'Клиент')}</b><div class="muted" style="font-size:11.5px;">${esc(d.phone || d.email || '')}</div></td>
              <td>${esc(d.title || 'Черновик')} <span class="badge badge-gray">${esc(d.order_kind || 'client')}</span></td>
              <td class="tabular" style="font-weight:700;">${fmtRub(d.total_sum)}</td>
              <td class="tabular">${(d.state?.items || []).length}</td>
              <td><span class="badge badge-blue">${d.reminder_stage || 0} / 3</span></td>
              <td class="tabular muted" style="font-size:12px;">${d.updated_ts ? new Date(Number(d.updated_ts) * 1000).toLocaleString('ru-RU') : '—'}</td>
            </tr>`).join('')
        : '<tr><td colspan="6" class="muted" style="text-align:center; padding:26px;">Незавершённых черновиков нет</td></tr>';
    } catch (e) { toast('Ошибка загрузки черновиков: ' + e.message, true); }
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
    });
  }

  document.addEventListener('DOMContentLoaded', init);

  return {
    toggleTheme, toggleSidebar, openInFullBrowser, switchAuthTab, loginPassword, sendEmailOtp, verifyEmailOtp, requestPasswordReset, confirmPasswordReset, logout,
    navigate, loadDashboard, setChartMode, exportOrdersCsv, downloadAnalyticsXlsx, downloadWithAuth,
    loadOrders, renderOrdersTable, openOrderDrawer, closeOrderDrawer,
    orderConfirmWarehouse, toggleOrderItem, orderCollectAll, orderUpdateStatus, orderMarkPaid, orderCancel, assignForeman,
    loadClients, renderClientsTable, openClientDetail, closeClientDetail, switchClientTab, saveClientDiscount, moderatePartner,
    loadStockSummary, renderStockTables, adjustStock, promptStockEdit,
    calcRecalculate, calcDeliveryQuote, calcDownloadPdf, calcCreateOrder, calcReset,
    loadDispatch, loadDrafts, loadTeam, openStaffModal, closeStaffModal, createStaff, toggleStaffBlock,
  };
})();

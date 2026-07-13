import { useMutation, useQuery } from "@tanstack/react-query";
import { FormEvent, useMemo, useState } from "react";

import { api } from "../api";
import { ErrorState, LoadingState } from "../components/State";
import { queryClient } from "../queryClient";
import type { Account, CashflowEvent, DailyBalance, FlowType } from "../types";
import { formatMoney, todayISO } from "../utils";

type Frequency = "once" | "daily" | "weekly" | "monthly";

interface EntryDraft {
  name: string;
  amount: string;
  date: string;
  frequency: Frequency;
  accountId: string;
  note: string;
}

const weekLabels = ["一", "二", "三", "四", "五", "六", "日"];
const frequencyLabels: Record<Frequency, string> = {
  once: "仅一次",
  daily: "每天",
  weekly: "每周",
  monthly: "每月"
};

function parseISO(value: string) {
  const [year, month, day] = value.split("-").map(Number);
  return new Date(year, month - 1, day);
}

function toISO(value: Date) {
  return `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, "0")}-${String(value.getDate()).padStart(2, "0")}`;
}

function addDaysISO(value: string, days: number) {
  const date = parseISO(value);
  date.setDate(date.getDate() + days);
  return toISO(date);
}

function daysBetween(from: string, to: string) {
  return Math.max(0, Math.round((parseISO(to).getTime() - parseISO(from).getTime()) / 86_400_000));
}

function Icon({ name }: { name: "plus" | "minus" | "wallet" | "left" | "right" | "close" | "trash" | "repeat" }) {
  const paths = {
    plus: <path d="M12 5v14M5 12h14" />,
    minus: <path d="M5 12h14" />,
    wallet: <><path d="M4 7.5h15a1 1 0 0 1 1 1v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2h11" /><path d="M15 12h5v4h-5a2 2 0 0 1 0-4Z" /></>,
    left: <path d="m15 18-6-6 6-6" />,
    right: <path d="m9 18 6-6-6-6" />,
    close: <path d="m6 6 12 12M18 6 6 18" />,
    trash: <><path d="M4 7h16M9 7V4h6v3m3 0-1 13H7L6 7M10 11v5m4-5v5" /></>,
    repeat: <><path d="m17 2 4 4-4 4" /><path d="M3 11V9a3 3 0 0 1 3-3h15M7 22l-4-4 4-4" /><path d="M21 13v2a3 3 0 0 1-3 3H3" /></>
  };
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>;
}

function invalidateMoneyData() {
  return Promise.all([
    queryClient.invalidateQueries({ queryKey: ["forecast"] }),
    queryClient.invalidateQueries({ queryKey: ["events"] }),
    queryClient.invalidateQueries({ queryKey: ["rules"] }),
    queryClient.invalidateQueries({ queryKey: ["accounts"] })
  ]);
}

export function WorkbenchPage() {
  const forecastQuery = useQuery({ queryKey: ["forecast"], queryFn: api.getForecast });
  const eventsQuery = useQuery({ queryKey: ["events"], queryFn: api.getEvents });
  const rulesQuery = useQuery({ queryKey: ["rules"], queryFn: api.getRules });
  const accountsQuery = useQuery({ queryKey: ["accounts"], queryFn: api.getAccounts });

  const today = todayISO();
  const [rangeDays, setRangeDays] = useState<7 | 30 | 90>(30);
  const [startDate, setStartDate] = useState(today);
  const [flowType, setFlowType] = useState<FlowType | null>(null);
  const [showSchedules, setShowSchedules] = useState(false);
  const [showAccounts, setShowAccounts] = useState(false);
  const [toast, setToast] = useState("");
  const [draft, setDraft] = useState<EntryDraft>({
    name: "",
    amount: "",
    date: today,
    frequency: "once",
    accountId: "",
    note: ""
  });

  const createEntry = useMutation({
    mutationFn: async () => {
      if (!flowType) return;
      const common = {
        name: draft.name.trim(),
        flow_type: flowType,
        amount: draft.amount,
        account_id: draft.accountId || null,
        note: draft.note.trim() || null
      };
      if (draft.frequency === "once") {
        return api.createEvent({ ...common, event_date: draft.date });
      }
      const start = parseISO(draft.date);
      const recurrence_config = draft.frequency === "monthly"
        ? { day_of_month: start.getDate(), month_end_strategy: "last_day", interval: 1 }
        : draft.frequency === "weekly"
          ? { weekdays: [(start.getDay() + 6) % 7], interval: 1 }
          : { interval: 1 };
      return api.createRule({
        ...common,
        start_date: draft.date,
        recurrence_type: draft.frequency,
        recurrence_config
      });
    },
    onSuccess: async () => {
      await invalidateMoneyData();
      setFlowType(null);
      setToast(`${draft.frequency === "once" ? "记录" : "周期项目"}已创建`);
      window.setTimeout(() => setToast(""), 2400);
    }
  });

  const deleteEvent = useMutation({
    mutationFn: api.deleteEvent,
    onSuccess: invalidateMoneyData
  });
  const deleteRule = useMutation({
    mutationFn: api.deleteRule,
    onSuccess: invalidateMoneyData
  });

  const openEntry = (type: FlowType, date = today) => {
    setDraft({ name: "", amount: "", date, frequency: "once", accountId: accountsQuery.data?.[0]?.id ?? "", note: "" });
    setFlowType(type);
  };

  const changeRange = (days: 7 | 30 | 90) => {
    setRangeDays(days);
    const latestStart = addDaysISO(today, Math.max(0, 365 - days));
    if (startDate > latestStart) setStartDate(latestStart);
  };

  if (forecastQuery.isLoading || eventsQuery.isLoading || rulesQuery.isLoading || accountsQuery.isLoading) return <LoadingState />;
  const failed = forecastQuery.error || eventsQuery.error || rulesQuery.error || accountsQuery.error;
  if (failed) return <ErrorState error={failed} />;

  const forecast = forecastQuery.data!;
  const accounts = accountsQuery.data!;
  const events = eventsQuery.data!.filter((event) => event.status !== "cancelled");
  const rules = rulesQuery.data!.filter((rule) => rule.is_active);
  const startOffset = Math.min(daysBetween(today, startDate), Math.max(forecast.timeline.length - 1, 0));
  const rangeRows = forecast.timeline.slice(startOffset, startOffset + rangeDays);
  const rangeIncome = rangeRows.reduce((sum, day) => sum + Number(day.income), 0);
  const rangeExpense = rangeRows.reduce((sum, day) => sum + Number(day.expense), 0);
  const rangeEndBalance = rangeRows.at(-1)?.ending_balance ?? forecast.summary.current_balance;
  const upcoming = forecast.timeline
    .flatMap((day) => day.events.map((event) => ({ ...event, date: day.date })))
    .filter((event) => event.date >= startDate)
    .slice(0, 7);

  return (
    <div className="workbench-shell">
      <header className="topbar">
        <div className="wordmark"><span>流</span><strong>现金日历</strong></div>
        <div className="top-actions">
          <button className="button secondary" onClick={() => setShowSchedules(true)}><Icon name="repeat" />周期项目 <em>{rules.length}</em></button>
          <button className="button secondary" onClick={() => setShowAccounts(true)}><Icon name="wallet" />账户</button>
          <button className="button income-button" onClick={() => openEntry("income")}><Icon name="plus" />记收入</button>
          <button className="button expense-button" onClick={() => openEntry("expense")}><Icon name="minus" />记支出</button>
        </div>
      </header>

      <main className="workbench">
        <section className="intro-row">
          <div><p className="eyebrow">MY CASHFLOW</p><h1>未来余额，一条线看清</h1><p className="intro-copy">曲线展示已安排收支对余额的影响，点击日期节点可快速记支出。</p></div>
          <div className="balance-hero"><span>当前总余额</span><strong>{formatMoney(forecast.summary.current_balance)}</strong><small>{accounts.length} 个账户计入预测</small></div>
        </section>

        <section className="stat-strip">
          <div><span>起点后 {rangeDays} 天收入</span><strong className="income">+{formatMoney(rangeIncome)}</strong></div>
          <div><span>起点后 {rangeDays} 天支出</span><strong className="expense">-{formatMoney(rangeExpense)}</strong></div>
          <div><span>期间净变化</span><strong>{formatMoney(rangeIncome - rangeExpense)}</strong></div>
          <div><span>{rangeDays} 天后余额</span><strong>{formatMoney(rangeEndBalance)}</strong></div>
        </section>

        <div className="workspace-grid">
          <section className="curve-card">
            <div className="curve-toolbar">
              <div><span>余额预测 · {startDate === today ? "从今天" : `从 ${startDate}`}</span><h2>未来 {rangeDays} 天</h2></div>
              <div className="curve-toolbar-actions">
                <label className="start-date-control"><span>起始日期</span><input aria-label="起始日期" type="date" min={today} max={addDaysISO(today, Math.max(0, 365 - rangeDays))} value={startDate} onChange={(event) => setStartDate(event.target.value || today)} /></label>
                {startDate !== today && <button className="reset-date-button" onClick={() => setStartDate(today)}>今天</button>}
                <div className="range-switch" aria-label="预测范围">{([7, 30, 90] as const).map((days) => <button className={rangeDays === days ? "active" : ""} key={days} onClick={() => changeRange(days)}>{days} 天</button>)}</div>
              </div>
            </div>
            <BalanceCurve rows={rangeRows} onDateClick={(date) => openEntry("expense", date)} />
            <div className="curve-legend"><span><i className="balance-line" />预计余额</span><span><i className="income-dot" />收入</span><span><i className="expense-dot" />支出</span><em>点击任意节点快速记支出</em></div>
          </section>

          <aside className="upcoming-card">
            <div className="aside-header"><div><span>接下来</span><h3>近期收支</h3></div><span className="count-badge">{upcoming.length}</span></div>
            <div className="upcoming-list">
              {upcoming.length === 0 && <p className="empty-copy">还没有安排。点击日历中的一天开始记录。</p>}
              {upcoming.map((event, index) => {
                const date = parseISO(event.date);
                return <div className="upcoming-row" key={`${event.date}-${event.name}-${index}`}>
                  <div className="date-tile"><strong>{date.getDate()}</strong><span>{date.getMonth() + 1}月</span></div>
                  <div className="event-name"><strong>{event.name}</strong><span>{event.date === today ? "今天" : weekLabels[(date.getDay() + 6) % 7] + "曜日"}</span></div>
                  <strong className={event.flow_type}>{event.flow_type === "income" ? "+" : "-"}{formatMoney(event.amount)}</strong>
                </div>;
              })}
            </div>
            <button className="aside-action" onClick={() => setShowSchedules(true)}>管理全部周期项目 <Icon name="right" /></button>
          </aside>
        </div>
      </main>

      {flowType && (
        <div className="modal-backdrop" onMouseDown={() => setFlowType(null)}>
          <section className="modal entry-modal" onMouseDown={(event) => event.stopPropagation()} aria-modal="true" role="dialog">
            <div className="modal-header">
              <div className={`modal-icon ${flowType}`}><Icon name={flowType === "income" ? "plus" : "minus"} /></div>
              <div><span>{draft.date === today ? "今天" : draft.date}</span><h2>{flowType === "income" ? "记录一笔收入" : "记录一笔支出"}</h2></div>
              <button className="icon-button close-button" aria-label="关闭" onClick={() => setFlowType(null)}><Icon name="close" /></button>
            </div>
            <form onSubmit={(event: FormEvent) => { event.preventDefault(); createEntry.mutate(); }}>
              <label className="field-label">名称<input autoFocus required placeholder={flowType === "income" ? "例如：工资、奖金" : "例如：房租、聚餐"} value={draft.name} onChange={(event) => setDraft({ ...draft, name: event.target.value })} /></label>
              <label className="field-label amount-field">金额<div><span>¥</span><input required min="0.01" step="0.01" type="number" inputMode="decimal" placeholder="0.00" value={draft.amount} onChange={(event) => setDraft({ ...draft, amount: event.target.value })} /></div></label>
              <div className="form-row">
                <label className="field-label">日期<input required type="date" value={draft.date} onChange={(event) => setDraft({ ...draft, date: event.target.value })} /></label>
                <label className="field-label">账户<select value={draft.accountId} onChange={(event) => setDraft({ ...draft, accountId: event.target.value })}><option value="">不指定</option>{accounts.map((account) => <option value={account.id} key={account.id}>{account.name}</option>)}</select></label>
              </div>
              <fieldset className="frequency-field"><legend>重复</legend><div className="segment-control">{(Object.keys(frequencyLabels) as Frequency[]).map((frequency) => <button className={draft.frequency === frequency ? "active" : ""} type="button" key={frequency} onClick={() => setDraft({ ...draft, frequency })}>{frequencyLabels[frequency]}</button>)}</div>{draft.frequency !== "once" && <p><Icon name="repeat" />从 {draft.date} 开始，{frequencyLabels[draft.frequency]}自动记一笔</p>}</fieldset>
              <label className="field-label">备注（选填）<input placeholder="补充说明" value={draft.note} onChange={(event) => setDraft({ ...draft, note: event.target.value })} /></label>
              {createEntry.isError && <p className="form-error">保存失败：{String(createEntry.error)}</p>}
              <div className="modal-actions"><button type="button" className="button ghost" onClick={() => setFlowType(null)}>取消</button><button type="submit" className={`button ${flowType}-button`} disabled={createEntry.isPending}>{createEntry.isPending ? "保存中…" : `保存${flowType === "income" ? "收入" : "支出"}`}</button></div>
            </form>
          </section>
        </div>
      )}

      {showSchedules && <ScheduleModal rules={rules} events={events} onClose={() => setShowSchedules(false)} onDeleteRule={(id) => deleteRule.mutate(id)} onDeleteEvent={(id) => deleteEvent.mutate(id)} />}
      {showAccounts && <AccountModal accounts={accounts} onClose={() => setShowAccounts(false)} />}
      {toast && <div className="toast">✓ {toast}</div>}
    </div>
  );
}

function BalanceCurve({ rows, onDateClick }: { rows: DailyBalance[]; onDateClick: (date: string) => void }) {
  const [activeIndex, setActiveIndex] = useState<number | null>(null);
  if (rows.length === 0) return <div className="curve-empty">暂无可展示的预测数据</div>;

  const values = rows.map((row) => Number(row.ending_balance));
  const rawMin = Math.min(...values);
  const rawMax = Math.max(...values);
  const padding = Math.max((rawMax - rawMin) * 0.18, Math.abs(rawMax) * 0.05, 100);
  const min = rawMin - padding;
  const max = rawMax + padding;
  const left = 68;
  const right = 970;
  const top = 28;
  const bottom = 286;
  const xAt = (index: number) => left + (index / Math.max(rows.length - 1, 1)) * (right - left);
  const yAt = (value: number) => top + ((max - value) / (max - min)) * (bottom - top);
  const points = values.map((value, index) => ({ x: xAt(index), y: yAt(value) }));
  const linePath = points.map((point, index) => `${index === 0 ? "M" : "L"}${point.x.toFixed(2)},${point.y.toFixed(2)}`).join(" ");
  const areaPath = `${linePath} L${points.at(-1)!.x},${bottom} L${points[0].x},${bottom} Z`;
  const labelIndexes = new Set(Array.from({ length: Math.min(6, rows.length) }, (_, index) => Math.round((index / Math.max(Math.min(6, rows.length) - 1, 1)) * (rows.length - 1))));
  const yTicks = Array.from({ length: 4 }, (_, index) => max - (index / 3) * (max - min));
  const active = activeIndex === null ? null : rows[activeIndex];
  const activePoint = activeIndex === null ? null : points[activeIndex];

  return <div className="curve-wrap" onMouseLeave={() => setActiveIndex(null)}>
    <svg className="balance-curve" viewBox="0 0 1000 340" preserveAspectRatio="xMidYMid meet" aria-label="未来余额折线图">
      <defs>
        <linearGradient id="curveArea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#2b765c" stopOpacity=".2" />
          <stop offset="100%" stopColor="#2b765c" stopOpacity="0" />
        </linearGradient>
      </defs>
      {yTicks.map((tick, index) => {
        const y = top + (index / 3) * (bottom - top);
        return <g key={tick}><line className="curve-grid-line" x1={left} x2={right} y1={y} y2={y} /><text className="curve-y-label" x={left - 12} y={y + 4} textAnchor="end">{formatCompactMoney(tick)}</text></g>;
      })}
      <path className="curve-area" d={areaPath} />
      <path className="curve-line" d={linePath} />
      {rows.map((row, index) => {
        const point = points[index];
        const hasIncome = Number(row.income) > 0;
        const hasExpense = Number(row.expense) > 0;
        const date = parseISO(row.date);
        const activate = () => onDateClick(row.date);
        return <g
          className="curve-point-group"
          key={row.date}
          onMouseEnter={() => setActiveIndex(index)}
          onFocus={() => setActiveIndex(index)}
          onClick={activate}
        >
          <circle className="curve-hit-area" cx={point.x} cy={point.y} r={rows.length > 30 ? 9 : 13} onPointerDown={activate} onMouseDown={activate} onClick={activate} />
          <circle className={`curve-point ${activeIndex === index ? "active" : ""}`} cx={point.x} cy={point.y} r={activeIndex === index ? 5 : 3.2} onPointerDown={activate} onMouseDown={activate} onClick={activate} />
          {hasIncome && <circle className="cash-marker income-marker" cx={point.x - (hasExpense ? 4 : 0)} cy={bottom + 18} r={3} />}
          {hasExpense && <circle className="cash-marker expense-marker" cx={point.x + (hasIncome ? 4 : 0)} cy={bottom + 18} r={3} />}
          {labelIndexes.has(index) && <text className="curve-x-label" x={point.x} y={bottom + 42} textAnchor="middle">{date.getMonth() + 1}/{date.getDate()}</text>}
        </g>;
      })}
      {activePoint && <line className="curve-guide" x1={activePoint.x} x2={activePoint.x} y1={top} y2={bottom} />}
    </svg>
    <div className="curve-hit-layer" aria-label="选择日期">
      {rows.map((row, index) => {
        const point = points[index];
        return <button
          className="curve-node-button"
          key={`hit-${row.date}`}
          type="button"
          aria-label={`${row.date}，预计余额 ${formatMoney(row.ending_balance)}，点击记支出`}
          style={{ left: `${point.x / 10}%`, top: `${point.y / 3.4}%` }}
          onMouseEnter={() => setActiveIndex(index)}
          onFocus={() => setActiveIndex(index)}
          onClick={() => onDateClick(row.date)}
        />;
      })}
    </div>
    {active && activePoint && <div className="curve-tooltip" style={{ left: `${Math.min(91, Math.max(9, activePoint.x / 10))}%`, top: `${Math.max(8, activePoint.y / 3.4 - 8)}%` }}>
      <span>{active.date}</span><strong>{formatMoney(active.ending_balance)}</strong>
      <div><em className="income">+{formatMoney(active.income)}</em><em className="expense">-{formatMoney(active.expense)}</em></div>
      {active.events.slice(0, 2).map((event, index) => <small key={`${event.name}-${index}`}>{event.name} · {formatMoney(event.amount)}</small>)}
      <b>点击记支出</b>
    </div>}
  </div>;
}

function formatCompactMoney(value: number) {
  return new Intl.NumberFormat("zh-CN", { notation: "compact", maximumFractionDigits: 1 }).format(value);
}

function ScheduleModal({ rules, events, onClose, onDeleteRule, onDeleteEvent }: { rules: ReturnType<typeof api.getRules> extends Promise<infer T> ? T : never; events: CashflowEvent[]; onClose: () => void; onDeleteRule: (id: string) => void; onDeleteEvent: (id: string) => void }) {
  const futureEvents = events.filter((event) => event.event_date >= todayISO());
  return <div className="modal-backdrop" onMouseDown={onClose}><section className="modal manage-modal" onMouseDown={(event) => event.stopPropagation()}><div className="modal-header"><div className="modal-icon neutral"><Icon name="repeat" /></div><div><span>所有安排</span><h2>管理收支项目</h2></div><button className="icon-button close-button" onClick={onClose}><Icon name="close" /></button></div><div className="manage-section"><h3>周期项目 <span>{rules.length}</span></h3>{rules.length === 0 && <p className="empty-copy">暂无周期项目</p>}{rules.map((rule) => <div className="manage-row" key={rule.id}><div className={`flow-dot ${rule.flow_type}`} /><div><strong>{rule.name}</strong><span>{frequencyLabels[rule.recurrence_type]} · {rule.start_date} 起</span></div><strong className={rule.flow_type}>{rule.flow_type === "income" ? "+" : "-"}{formatMoney(rule.amount)}</strong><button className="icon-button delete-button" title="删除周期项目" onClick={() => onDeleteRule(rule.id)}><Icon name="trash" /></button></div>)}</div><div className="manage-section"><h3>未来单次记录 <span>{futureEvents.length}</span></h3>{futureEvents.slice(0, 12).map((event) => <div className="manage-row" key={event.id}><div className={`flow-dot ${event.flow_type}`} /><div><strong>{event.name}</strong><span>{event.event_date}</span></div><strong className={event.flow_type}>{event.flow_type === "income" ? "+" : "-"}{formatMoney(event.amount)}</strong><button className="icon-button delete-button" title="删除记录" onClick={() => onDeleteEvent(event.id)}><Icon name="trash" /></button></div>)}</div></section></div>;
}

function AccountModal({ accounts, onClose }: { accounts: Account[]; onClose: () => void }) {
  const initial = useMemo(() => Object.fromEntries(accounts.map((account) => [account.id, account.current_balance])), [accounts]);
  const [balances, setBalances] = useState<Record<string, string>>(initial);
  const save = useMutation({
    mutationFn: () => Promise.all(accounts.map((account) => api.updateAccount(account.id, { current_balance: balances[account.id] }))),
    onSuccess: async () => { await invalidateMoneyData(); onClose(); }
  });
  return <div className="modal-backdrop" onMouseDown={onClose}><section className="modal account-modal" onMouseDown={(event) => event.stopPropagation()}><div className="modal-header"><div className="modal-icon neutral"><Icon name="wallet" /></div><div><span>预测起点</span><h2>更新账户余额</h2></div><button className="icon-button close-button" onClick={onClose}><Icon name="close" /></button></div><p className="modal-description">余额是日历预测的起点。这里只调整当前余额，不会创建收支记录。</p><div className="account-list">{accounts.map((account) => <label className="account-row" key={account.id}><span><strong>{account.name}</strong><small>{account.include_in_forecast ? "计入预测" : "不计入预测"}</small></span><div><span>¥</span><input type="number" step="0.01" value={balances[account.id]} onChange={(event) => setBalances({ ...balances, [account.id]: event.target.value })} /></div></label>)}</div>{save.isError && <p className="form-error">保存失败：{String(save.error)}</p>}<div className="modal-actions"><button className="button ghost" onClick={onClose}>取消</button><button className="button" onClick={() => save.mutate()} disabled={save.isPending}>{save.isPending ? "保存中…" : "保存余额"}</button></div></section></div>;
}

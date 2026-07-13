export function formatMoney(value: string | number): string {
  const amount = Number(value);
  if (!Number.isFinite(amount)) return "¥0.00";
  return new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency: "CNY",
    minimumFractionDigits: 2
  }).format(amount);
}

export function riskText(level: string): string {
  const map: Record<string, string> = {
    safe: "安全",
    buffer_warning: "低于安全线",
    deficit: "资金缺口",
    needs_calibration: "需要校准"
  };
  return map[level] ?? level;
}

export function todayISO(): string {
  return new Date().toISOString().slice(0, 10);
}


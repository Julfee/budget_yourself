export type FlowType = "income" | "expense";
export type RiskLevel = "safe" | "buffer_warning" | "deficit" | "needs_calibration";

export interface Account {
  id: string;
  name: string;
  account_type: string;
  current_balance: string;
  include_in_forecast: boolean;
  sort_order: number;
  is_active: boolean;
}

export interface BudgetSettings {
  id: string;
  payday: number;
  salary_amount: string;
  forecast_days: number;
  safety_balance: string;
  cycle_saving_target: string;
  cycle_variable_budget: string;
  timezone: string;
}

export interface DailyEvent {
  name: string;
  flow_type: FlowType;
  amount: string;
  certainty: string;
  status: string;
}

export interface DailyBalance {
  date: string;
  income: string;
  expense: string;
  variable_expense: string;
  ending_balance: string;
  events: DailyEvent[];
}

export interface Forecast {
  summary: {
    current_balance: string;
    next_payday: string;
    days_until_payday: number;
    disposable_amount: string;
    suggested_daily_amount: string;
    minimum_balance: string;
    minimum_balance_date: string;
    risk_level: RiskLevel;
    first_risk_date: string | null;
    risk_reason: string;
  };
  timeline: DailyBalance[];
  explanation: {
    opening_balance: string;
    income_before_payday: string;
    fixed_expenses_before_payday: string;
    remaining_variable_budget: string;
    safety_balance: string;
    saving_target: string;
    raw_disposable_amount: string;
  };
}

export interface CashflowEvent {
  id: string;
  name: string;
  flow_type: FlowType;
  amount: string;
  event_date: string;
  account_id: string | null;
  status: string;
  certainty: string;
  note: string | null;
}

export interface CashflowRule {
  id: string;
  name: string;
  flow_type: FlowType;
  amount: string;
  start_date: string;
  end_date: string | null;
  recurrence_type: "daily" | "weekly" | "monthly";
  recurrence_config: Record<string, unknown>;
  certainty: string;
  is_active: boolean;
  note: string | null;
}

export interface BalanceSnapshot {
  id: string;
  account_id: string;
  snapshot_date: string;
  actual_balance: string;
  predicted_balance: string;
  difference: string;
  note: string | null;
  created_at: string;
}


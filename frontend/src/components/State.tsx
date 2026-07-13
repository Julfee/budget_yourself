export function LoadingState() {
  return <div className="state-card">加载中…</div>;
}

export function ErrorState({ error }: { error: unknown }) {
  return <div className="state-card error">{error instanceof Error ? error.message : "请求失败"}</div>;
}

export function EmptyState({ text }: { text: string }) {
  return <div className="state-card">{text}</div>;
}


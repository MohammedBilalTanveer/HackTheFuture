export function ErrorBanner({ message, requestId, onRetry, onDismiss }: {
  message: string;
  requestId?: string;
  onRetry?: () => void;
  onDismiss?: () => void;
}) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-xl border border-rose-300 bg-rose-50 p-3 text-sm text-rose-900">
      <p className="flex-1">
        {message}
        {requestId && <span className="ml-1 text-xs text-rose-700">(ref {requestId})</span>}
      </p>
      {onRetry && <button type="button" className="btn-secondary" onClick={onRetry}>Retry</button>}
      {onDismiss && <button type="button" className="btn-ghost" onClick={onDismiss}>Dismiss</button>}
    </div>
  );
}

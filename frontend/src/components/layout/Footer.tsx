/** Site footer: aligned to the shared page container; storage statements match the implementation. */
export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white/70">
      <div className="page-container grid gap-x-10 gap-y-3 py-6 text-xs text-ink-600 md:grid-cols-[auto_minmax(0,1fr)_minmax(0,1fr)]">
        <p className="font-medium text-ink-800">BriefReady · Team Gryffindors · HackTheFuture</p>
        <p className="max-w-prose">Your draft lives in this browser tab. Nothing is stored on the server unless you share it with a client.</p>
        <p className="max-w-prose">Request text goes only to the AI provider you choose. Nothing is sent to your client automatically.</p>
      </div>
    </footer>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white/70">
      <div className="mx-auto flex max-w-7xl flex-wrap gap-x-6 gap-y-1 px-4 py-4 text-xs text-ink-600 sm:px-6">
        <p>BriefReady · Team Gryffindors · HackTheFuture</p>
        <p>Your draft lives in this browser tab. Nothing is stored on the server unless you share it with a client.</p>
        <p>Request text goes only to the AI provider you choose. Nothing is sent to your client automatically.</p>
      </div>
    </footer>
  );
}

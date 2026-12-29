import { Component, type ErrorInfo, type ReactNode } from "react";

import { EmptyState } from "../../design-system/primitives";

/** The owner's tab-scoped stores, cleared when the user starts again. A client's review-link key
 * (briefready.invite.v1) is kept so the client does not lose access. */
const STORES = ["briefready.session.v1", "briefready.history.v1", "briefready.share.v1"];

/**
 * Last line of defence: an unexpected rendering error shows a message and a way out instead of a
 * blank page. Nothing about the error (or the client's text) is sent anywhere.
 */
export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("BriefReady could not show this page", error.name, info.componentStack?.split("\n")[1]);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    const restart = () => {
      for (const key of STORES) { try { sessionStorage.removeItem(key); } catch { /* storage disabled */ } }
      window.location.reload();
    };
    return (
      <main id="main" className="mx-auto max-w-2xl px-4 py-16" role="alert">
        <EmptyState page icon="alert" title="This page could not be shown"
          action={<button type="button" className="btn-primary" onClick={restart}>Start again</button>}>
          Something unexpected went wrong. Starting again clears this tab’s saved draft and history
          and reloads the page; shared workspaces on the server are not affected.
        </EmptyState>
      </main>
    );
  }
}

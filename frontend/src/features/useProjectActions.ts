import { navigate } from "../lib/router";
import type { History, Snapshot } from "./useHistory";
import type { ImportedProject } from "./useProjectImport";
import type { Workspace } from "./useWorkspace";

/** Save, restore and import: each one records the version history so every step can be undone. */
export function useProjectActions(ws: Workspace, history: History, announce: (message: string) => void) {
  /** Import a verified backup: older versions join the history, the file's current state
   *  becomes the workspace and the one it replaces stays undoable. */
  const importProject = (p: ImportedProject) => {
    if (ws.result) history.record("Before import", ws.result);
    for (const h of [...p.history].reverse()) history.record(`Imported: ${h.label}`, h.result, h.at);
    ws.replaceWithUndo(p.current.result);
    history.record("Imported project", p.current.result);
    const lost = p.current.integrity.demoted.length;
    announce(lost ? `Project imported. ${lost} findings could not be verified and need review.` : "Project imported and verified.");
    navigate("/");
  };

  const saveVersion = () => {
    if (!ws.result) return;
    history.record(`Saved ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`, ws.result);
    announce("Version saved to history.");
  };

  /** Restoring adds a new version; the state it replaces is recorded first. */
  const restoreSnapshot = async (s: Snapshot) => {
    if (ws.result) history.record("Before restore", ws.result);
    const data = await ws.restore(s.state, `Restored “${s.label}”.`);
    if (data) history.record(`Restored “${s.label}”`, data);
  };

  return { importProject, saveVersion, restoreSnapshot };
}

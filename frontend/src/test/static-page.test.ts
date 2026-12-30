/** index.html carries a readable summary for tools that do not run JavaScript; React replaces it. */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const html = readFileSync(resolve(__dirname, "../../index.html"), "utf8");
const doc = new DOMParser().parseFromString(html, "text/html");

describe("static page summary (no JavaScript)", () => {
  it("puts a heading, the product summary and the source link inside #root", () => {
    const root = doc.getElementById("root");
    expect(root?.querySelector("h1")?.textContent).toBe("BriefReady");
    expect(root?.textContent).toMatch(/Evidence Ledger/);
    expect(root?.textContent).toMatch(/sleeps when idle/);
    const link = root?.querySelector("a");
    expect(link?.getAttribute("href")).toBe("https://github.com/MohammedBilalTanveer/HackTheFuture");
  });

  it("uses no inline styles or scripts, which the site's CSP would block", () => {
    expect(doc.querySelectorAll("[style]")).toHaveLength(0);
    expect([...doc.querySelectorAll("script")].every((s) => s.getAttribute("src"))).toBe(true);
  });

  it("has link-preview tags", () => {
    expect(doc.querySelector('meta[property="og:title"]')).not.toBeNull();
    expect(doc.querySelector('meta[property="og:description"]')).not.toBeNull();
  });
});

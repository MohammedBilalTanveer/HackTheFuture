import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import App from "../App";

/** Render the app and run the labelled sample walkthrough; resolves once the workspace shows. */
export async function analyseSample() {
  const user = userEvent.setup();
  render(<App />);
  await user.click(await screen.findByRole("button", { name: "Load sample request" }));
  await user.click(screen.getByRole("button", { name: "Run sample walkthrough" }));
  await screen.findByRole("heading", { name: "Analysis workspace" });
  return user;
}

export const nav = () => within(screen.getByRole("navigation", { name: "Primary" }));

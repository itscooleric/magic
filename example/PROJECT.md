# Magic Calculator · project brief

**Goal** — Build a calculator you can open in a browser, do everyday arithmetic with, and reuse earlier results without writing any files.

**People** — A fictional Wizard accepts each task. The Mage records changes. Two Wrens can work at once when they own separate files.

## Agreed behavior

- Use a keypad or keyboard for addition, subtraction, multiplication and division. Calculate left to right. Include decimal input, sign change, backspace and AC.
- History means multiple completed equations, newest first. Tap a row to recall its result. Keep it only in memory. AC resets the current line. Clear empties history. Reload starts over.
- Example — `12 + 3 = 15`, then `× 2 = 30`. Tap the earlier 15 and subtract 4 to get 11.
- Keep the theme selector and its three names stable after the history task. The choices are Synthwave, Tokyo Night and Winter Is Coming. Switching colors preserves the current calculation and history.
- Deliver a one-page operator manual. Leave accounts, file access, persistence and external services out of scope.

## Working agreement

Use the project copy's records branch for the [plan](PLAN.md) and tasks. The app lives in `app/`. Run it by opening `app/index.html`. No installation or build step is required. Keep the final pair of changes separate. The theme Wren owns `app/themes.css` and the manual Wren owns `MANUAL.md`.

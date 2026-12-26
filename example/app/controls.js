/** Connect the keypad, keyboard and session history to the calculator. */
(() => {
  const calc = new Calculator();
  const result = document.getElementById("result");
  const caption = document.getElementById("caption");
  const tape = document.getElementById("tape");
  const clear = document.getElementById("clear");
  const theme = document.getElementById("theme");
  const keys = new Map([...document.querySelectorAll("[data-key]")].map(b => [b.dataset.key, b]));

  /** Keep old rows stable so selecting one never moves keyboard focus. */
  function paint() {
    result.textContent = calc.value.replace(/^-/, "−");
    result.style.setProperty("--digits", Math.max(8, calc.value.length));
    caption.textContent = calc.caption;
    for (const button of keys.values()) {
      button.classList.toggle("pending", button.dataset.key === calc.op);
    }
    if (calc.history.length > tape.childElementCount) {
      const { expression, value } = calc.history[0];
      const row = document.createElement("li");
      const recall = document.createElement("button");
      const answer = document.createElement("strong");
      recall.textContent = expression + " = ";
      answer.textContent = value;
      recall.append(answer);
      recall.setAttribute("aria-label", expression + ". Reuse result " + value);
      recall.onclick = () => { calc.recall(value); paint(); };
      row.append(recall);
      tape.prepend(row);
      tape.scrollTop = 0;
    }
    clear.disabled = !calc.history.length;
  }

  for (const [key, button] of keys) {
    button.onclick = () => { calc.press(key); paint(); };
  }
  clear.onclick = () => {
    calc.history.length = 0;
    tape.replaceChildren();
    paint();
  };
  theme.onchange = () => { document.documentElement.dataset.theme = theme.value; };
  theme.onchange();

  // A pointer tap should not leave Enter bound to that key. Tab navigation still works.
  document.addEventListener("click", event => {
    if (event.detail) event.target.closest("button")?.blur();
  });
  document.addEventListener("keydown", event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return;
    const key = event.key;
    if (event.target === theme && !/^[0-9.+*/=-]$/.test(key)) return;
    if (key === "Enter" && event.target.matches("button:focus-visible")) return;
    const button = keys.get(({ Enter: "=", Escape: "AC" })[key] || key);
    if (!button) return;
    event.preventDefault();
    // Numeric input resumes calculation after a theme or keyboard selection.
    if (event.target.matches("select, button")) event.target.blur();
    button.click();
    button.classList.add("pressed");
    setTimeout(() => button.classList.remove("pressed"), 110);
  });
})();

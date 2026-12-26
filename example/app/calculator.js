/** Four-function calculator. Open index.html, or run node --test tests/calculator.test.cjs. */
"use strict";

const operators = { "+": "+", "-": "−", "*": "×", "/": "÷" };

/** An immediate-execution calculator with one pending operation. */
class Calculator {
  constructor() {
    this.history = [];
    this.reset();
  }

  /** AC affects the working line only. */
  reset() {
    this.value = "0";
    this.left = null;
    this.op = "";
    this.caption = "";
    this.fresh = true;
    this.error = false;
  }

  /** Complete one step and record the exact displayed operands and answer. */
  evaluate() {
    const a = Number(this.left), b = Number(this.value);
    const raw = { "+": a + b, "-": a - b, "*": a * b, "/": a / b }[this.op];
    const expression = this.left + " " + operators[this.op] + " " + this.value;
    this.reset();
    if (!Number.isFinite(raw)) {
      this.error = true;
      this.caption = b === 0 ? "Cannot divide by zero" : "Number out of range";
      this.value = "Error";
      return;
    }
    this.value = String(Number(raw.toPrecision(12)));
    this.caption = expression + " =";
    this.history.unshift({ expression, value: this.value });
  }

  /** A recalled answer can also supply the right operand of a pending step. */
  recall(value) {
    if (!this.op) this.reset();
    this.value = value;
    this.fresh = !this.op;
  }

  /** Accept the same input from either the keypad or the keyboard. */
  press(key) {
    if (key === "AC") return this.reset();
    if (this.error) {
      if (!/^[0-9.]$/.test(key) && key !== "Backspace") return;
      this.reset();
    }
    if (/^[0-9.]$/.test(key)) {
      if (this.fresh) this.value = "0";
      if (!this.op) this.caption = "";
      this.fresh = false;
      if (key === ".") {
        if (!/[.e]/.test(this.value)) this.value += ".";
      } else if (!this.value.includes("e") && this.value.replace(/\D/g, "").length < 12) {
        this.value = this.value.replace(/^(-?)0$/, "$1") + key;
      }
    } else if (key === "Backspace") {
      if (this.fresh || this.value.includes("e")) return;
      const shortened = this.value.slice(0, -1);
      this.value = shortened && shortened !== "-" ? shortened : "0";
    } else if (key === "sign") {
      if (this.op && this.fresh) this.value = "0";
      if (!this.op) this.caption = "";
      this.value = this.value.startsWith("-") ? this.value.slice(1) : "-" + this.value;
      this.fresh = false;
    } else if (Object.hasOwn(operators, key)) {
      if (this.op && !this.fresh) this.evaluate();
      if (this.error) return;
      this.left = this.value;
      this.op = key;
      this.caption = this.left + " " + operators[key];
      this.fresh = true;
    } else if (key === "=" && this.op && !this.fresh) {
      this.evaluate();
    }
  }
}

if (typeof module !== "undefined") module.exports = Calculator;

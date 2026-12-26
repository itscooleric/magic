/** Run from the kit root with node --test tests/calculator.test.cjs. No packages needed. */
const assert = require("node:assert/strict");
const test = require("node:test");
const Calculator = require("../example/app/calculator.js");

/** Enter a sequence of ordinary calculator keys. */
function enter(keys, calc = new Calculator()) {
  for (const key of keys) calc.press(key);
  return calc;
}

test("all operations, negative answers and decimal entry", () => {
  for (const [keys, result] of [["12+3=", "15"], ["2-7=", "-5"], ["3*4=", "12"],
                                ["7/2=", "3.5"], [".1+.2=", "0.3"], ["1..2+3=", "4.2"]]) {
    assert.equal(enter(keys).value, result);
  }
});

test("replace an operator, change sign and erase a digit", () => {
  const calc = enter("3+-21");
  calc.press("Backspace");
  calc.press("sign");
  assert.equal(enter("=", calc).value, "5");
  calc.press("AC");
  assert.equal(calc.value, "0");
});

test("history records each completed step, newest first, without duplicate equals", () => {
  const calc = enter("12+3=*2==");
  assert.deepEqual(calc.history, [
    { expression: "15 × 2", value: "30" }, { expression: "12 + 3", value: "15" },
  ]);
  assert.equal(enter("12+3*2=").value, "30");
  calc.press("AC");
  assert.equal(calc.history.length, 2);
  calc.recall(calc.history[1].value);
  assert.equal(enter("-4=", calc).value, "11");
  calc.press("+");
  calc.recall("30");
  assert.equal(enter("=", calc).value, "41");
  assert.equal(new Calculator().history.length, 0);
});

test("division by zero never enters history and a digit recovers", () => {
  const calc = enter("9/0=");
  assert.equal(calc.value, "Error");
  assert.equal(calc.history.length, 0);
  assert.equal(enter("2+3=", calc).value, "5");
  assert.equal(calc.history.length, 1);
});

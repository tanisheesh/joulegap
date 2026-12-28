"use strict";

const $$ = (id) => document.getElementById(id);

$$("year").textContent = String(new Date().getFullYear());

/** Same log scale as web/charts.py: values outside the range sit on the edge. */
function scale(text) {
  const [low, high, start, end] = text.split(",").map(Number);
  return (value) => {
    const inside = Math.min(Math.max(value, low), high);
    return start + (Math.log(inside / low) / Math.log(high / low)) * (end - start);
  };
}

function setUpFilters(maps, rows) {
  const pattern = $$("pattern");
  const state = $$("state");
  const apply = () => {
    for (const map of maps) {
      for (const group of map.querySelectorAll(".marks")) {
        group.toggleAttribute("hidden", group.dataset.state !== state.value);
      }
      for (const mark of map.querySelectorAll("[data-row]")) {
        const other = pattern.value && rows[mark.dataset.row].dataset.pattern !== pattern.value;
        mark.classList.toggle("dim", Boolean(other));
      }
      const note = map.querySelector(".note");
      if (note) note.toggleAttribute("hidden", state.value !== "default");
    }
    for (const row of rows) {
      const fits = !pattern.value || row.dataset.pattern === pattern.value;
      row.hidden = !fits || row.dataset.state !== state.value;
    }
  };
  pattern.addEventListener("change", apply);
  state.addEventListener("change", apply);
  pattern.form.hidden = false;
  apply();
}

/** Show the table row of the nearest mark within reach of the pointer. */
function setUpTooltip(maps, rows) {
  const tip = document.querySelector(".tip");
  const box = tip.parentElement;
  let active = null;
  const clear = () => {
    if (active) active.classList.remove("active");
    active = null;
    tip.hidden = true;
  };
  const show = (mark, spot) => {
    if (mark === active) return;
    clear();
    active = mark;
    mark.classList.add("active");
    const [name, change, , speedup, power, energy, result] = rows[mark.dataset.row].cells;
    const lines = [
      ["strong", name.textContent],
      ["span", change.textContent],
      ["span", `Speed ${speedup.textContent}, power ${power.textContent}`],
      ["span", `Energy ${energy.textContent}`],
      ["em", result.textContent],
    ];
    tip.replaceChildren(
      ...lines.map(([tag, text]) => Object.assign(document.createElement(tag), { textContent: text })),
    );
    tip.hidden = false;
    const area = box.getBoundingClientRect();
    const left = spot.x - area.left + 14;
    const flipped = left + tip.offsetWidth > area.width ? left - tip.offsetWidth - 28 : left;
    tip.style.left = `${Math.max(0, flipped)}px`;
    tip.style.top = `${Math.max(0, spot.y - area.top - tip.offsetHeight / 2)}px`;
  };
  const move = (event) => {
    let best = null;
    let reach = 24;
    for (const mark of event.currentTarget.querySelectorAll(".marks:not([hidden]) .mark:not(.dim)")) {
      const r = mark.getBoundingClientRect();
      const spot = { x: r.left + r.width / 2, y: r.top + r.height / 2 };
      const distance = Math.hypot(spot.x - event.clientX, spot.y - event.clientY);
      if (distance < reach) {
        reach = distance;
        best = { mark, spot };
      }
    }
    if (best) show(best.mark, best.spot);
    else clear();
  };
  for (const map of maps) {
    map.addEventListener("pointermove", move);
    map.addEventListener("pointerdown", move);
    map.addEventListener("pointerleave", clear);
  }
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") clear();
  });
}

function describe(speedup, power) {
  const change = Math.round((power / speedup - 1) * 100);
  const pace = speedup > 1 ? "Faster" : speedup < 1 ? "Slower" : "Same speed";
  if (change === 0) return `${pace}, and about the same energy.`;
  const size = `${Math.abs(change)}% ${change > 0 ? "more" : "less"} energy`;
  const against = (speedup > 1 && change > 0) || (speedup < 1 && change < 0);
  return `${pace}, ${against ? "but" : "and"} ${size}.`;
}

function setUpForm(maps) {
  const form = $$("yours");
  const inputs = [$$("speedup"), $$("power")];
  const answer = $$("answer");
  const apply = () => {
    const [speedup, power] = inputs.map((input) => input.valueAsNumber);
    const valid = inputs.every((input) => input.value !== "" && input.validity.valid);
    for (const input of inputs) {
      input.setAttribute("aria-invalid", String(input.value === "" || !input.validity.valid));
    }
    answer.textContent = valid
      ? describe(speedup, power)
      : "Enter two numbers between 0.01 and 1000.";
    for (const map of maps) {
      const mark = map.querySelector(".yours");
      mark.toggleAttribute("hidden", !valid);
      if (!valid) continue;
      const x = scale(map.dataset.x)(speedup);
      const y = scale(map.dataset.y)(power);
      mark.setAttribute("d", `M${x - 9} ${y}H${x + 9}M${x} ${y - 9}V${y + 9}`);
    }
  };
  for (const input of inputs) input.addEventListener("input", apply);
  form.addEventListener("submit", (event) => event.preventDefault());
  form.hidden = false;
  apply();
}

function setUpCopy() {
  if (!navigator.clipboard) return;
  for (const block of document.querySelectorAll("pre:not(.result)")) {
    const button = Object.assign(document.createElement("button"), {
      type: "button",
      className: "copy",
      textContent: "Copy",
    });
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(block.textContent);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Press Ctrl+C";
        getSelection().selectAllChildren(block);
      }
      setTimeout(() => (button.textContent = "Copy"), 2000);
    });
    const frame = Object.assign(document.createElement("div"), { className: "codebox" });
    block.replaceWith(frame);
    frame.append(block, button);
  }
}

const table = $$("rows");
if (table) {
  const maps = [...document.querySelectorAll("svg.map")];
  const rows = [...table.tBodies[0].rows];
  setUpFilters(maps, rows);
  setUpTooltip(maps, rows);
  setUpForm(maps);
}
setUpCopy();

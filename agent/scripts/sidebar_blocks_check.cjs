const fs = require("fs");
const path = require("path");

require(path.join(__dirname, "..", "web", "palette.js"));

const palette = globalThis.StudiumPalette;
const css = fs.readFileSync(path.join(__dirname, "..", "web", "style.css"), "utf8");

function ruleOf(selector) {
  const start = css.indexOf(selector);
  if (start < 0) throw new Error(`missing rule: ${selector}`);
  const open = css.indexOf("{", start);
  const end = css.indexOf("}", open);
  return css.slice(open, end);
}

function tokenOf(rule, property) {
  const match = rule.match(new RegExp(`${property}:\\s*var\\((--[a-z0-9-]+)\\)`));
  if (!match) throw new Error(`missing ${property} token in rule`);
  return match[1];
}

function channels(hex) {
  return [1, 3, 5].map((index) => Number.parseInt(hex.slice(index, index + 2), 16));
}

function distance(left, right) {
  const a = channels(left);
  const b = channels(right);
  return Math.round(Math.sqrt(a.reduce((sum, value, index) => sum + (value - b[index]) ** 2, 0)));
}

const blockToken = tokenOf(ruleOf(".side-block"), "background");
const hoverToken = tokenOf(ruleOf(".session-item:hover"), "background");

const rows = [];
for (const item of palette.PALETTES) {
  for (const face of ["light", "dark"]) {
    const scheme = palette.schemeOf(item[face], face === "dark");
    const sidebar = scheme["--sidebar"];
    const block = scheme[blockToken];
    const hover = scheme[hoverToken];
    rows.push({
      id: item.id,
      face,
      block: distance(sidebar, block),
      hover: distance(block, hover),
    });
  }
}

const minBlock = Math.min(...rows.map((row) => row.block));
const minHover = Math.min(...rows.map((row) => row.hover));

console.log(JSON.stringify({ blockToken, hoverToken, minBlock, minHover, rows }, null, 2));

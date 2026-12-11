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

function luminance(hex) {
  const [r, g, b] = channels(hex).map((value) => {
    const scaled = value / 255;
    return scaled <= 0.03928 ? scaled / 12.92 : ((scaled + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(left, right) {
  const first = luminance(left);
  const second = luminance(right);
  const high = Math.max(first, second);
  const low = Math.min(first, second);
  return (high + 0.05) / (low + 0.05);
}

const rule = ruleOf(".dot.solve");
const token = tokenOf(rule, "background");
const blockToken = tokenOf(ruleOf(".side-block"), "background");

const rows = [];
for (const item of palette.PALETTES) {
  for (const face of ["light", "dark"]) {
    const scheme = palette.schemeOf(item[face], face === "dark");
    const dot = scheme[token];
    const [r, g, b] = channels(dot);
    rows.push({
      id: item.id,
      face,
      dot,
      ratio: Number(contrast(dot, scheme[blockToken]).toFixed(2)),
      greenness: g - Math.max(r, b),
      spread: Math.max(r, g, b) - Math.min(r, g, b),
    });
  }
}

const colored = rows.filter((row) => row.id !== "default");
const minRatio = Math.min(...colored.map((row) => row.ratio));
const minGreenness = Math.min(...colored.map((row) => row.greenness));
const neutralSpread = Math.max(...rows.filter((row) => row.id === "default").map((row) => row.spread));

console.log(
  JSON.stringify({ token, blockToken, minRatio, minGreenness, neutralSpread, rows }, null, 2),
);

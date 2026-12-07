const path = require("path");

const denied = () => {
  throw new Error("storage denied");
};

globalThis.localStorage = { getItem: denied, setItem: denied, removeItem: denied };
globalThis.window = {
  matchMedia: () => ({ matches: false, addEventListener() {} }),
};
globalThis.document = {
  documentElement: {
    dataset: {},
    style: { setProperty() {}, removeProperty() {} },
    setAttribute() {},
    removeAttribute() {},
  },
  querySelector: () => null,
};

require(path.join(__dirname, "..", "web", "palette.js"));
require(path.join(__dirname, "..", "web", "prefs.js"));

const palette = globalThis.StudiumPalette;
const prefs = globalThis.StudiumPrefs;

const result = { ok: true, errors: [] };

for (const [name, run] of [
  ["readPreference", () => palette.readPreference()],
  ["readPaletteId", () => palette.readPaletteId()],
  ["apply", () => palette.apply("dark", "sky")],
  ["prefs.read", () => prefs.read()],
  ["prefs.update", () => prefs.update({ reading: "roomy" })],
]) {
  try {
    run();
  } catch (error) {
    result.ok = false;
    result.errors.push(`${name}: ${error.message}`);
  }
}

result.preference = palette.readPreference();
result.paletteId = palette.readPaletteId();
result.current = palette.current;

console.log(JSON.stringify(result, null, 2));

const path = require("path");

require(path.join(__dirname, "..", "web", "palette.js"));

const palette = globalThis.StudiumPalette;

const rows = [];
for (const item of palette.PALETTES) {
  for (const face of ["light", "dark"]) {
    const spec = item[face];
    const band = item.band || palette.DEFAULT_BAND;
    const scheme = palette.schemeOf(spec, face === "dark");
    const tokens = Object.entries(scheme);
    const invalid = tokens.filter(([, value]) => !/^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(value)).map(([key]) => key);
    rows.push({
      id: item.id,
      face,
      band,
      values: {
        text: palette.contrast(spec.text, spec.s0),
        secondary: palette.contrast(spec.dim, spec.s0),
        tertiary: palette.contrast(spec.faint, spec.s0),
        code: palette.contrast(spec.text, spec.code),
        accent: palette.contrast(spec.accent, spec.s0),
        link: palette.contrast(spec.link, spec.s0),
      },
      tokens: tokens.length,
      invalid,
    });
  }
}

const missing = palette.PALETTES.filter((item) => {
  const fields = ["s0", "s1", "s2", "s3", "sidebar", "text", "dim", "faint", "accent", "link", "code", "add", "del", "warn"];
  return ["light", "dark"].some((face) => fields.some((field) => !item[face][field]));
}).map((item) => item.id);

console.log(JSON.stringify({ count: palette.PALETTES.length, default: palette.DEFAULT_PALETTE, order: palette.PALETTES.map((item) => item.id), missing, rows }, null, 2));

import deckyPlugin from '@decky/rollup';
import { existsSync, readFileSync } from 'node:fs';

// Lot 3 (19/11/2026): the third-party notices travel at the top of the bundle itself.
const thirdPartyNotices = {
  name: "third-party-notices",
  banner() {
    const file = new URL("../THIRD_PARTY_NOTICES.md", import.meta.url);
    if (!existsSync(file)) return "";
    return "/*!\n" + readFileSync(file, "utf8").replace(/\*\//g, "* /") + "\n*/";
  },
};

// Decky's preset handles assets, but does not transform CSS imports.
export default deckyPlugin({
  plugins: [thirdPartyNotices, {
    name: 'romdeck-css-text',
    transform(code, id) {
      if (id.endsWith('.css')) return { code: `export default ${JSON.stringify(code)};`, map: { mappings: '' } };
    },
  }],
});

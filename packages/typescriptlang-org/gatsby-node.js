const { createPages } = require("./lib/bootup/createPages");
const {
  addPathToSite,
  writeAllPathsToFixture,
} = require("./lib/bootup/pathsOnSiteTracker");

/** @type { import("gatsby").GatsbyNode } */
const config = {};
exports.config = config;

config.createPages = createPages;

// So we don't need to query for all pages
config.onCreatePage = p => addPathToSite(p.page.path);
config.onPostBootstrap = () => writeAllPathsToFixture();

// goatly bundles with Vite. Browser code here uses Node's `global` (e.g. `global.require`, the
// AMD loader of the playground's Monaco), which webpack 5 pointed at the global object: do the
// same (in Node, `globalThis` is `global`).
config.onCreateViteConfig = () => ({
  define: { global: "globalThis" },
});

module.exports = config;

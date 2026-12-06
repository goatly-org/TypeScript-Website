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

// In `gatsby develop`, Gatsby's runtime followed the browser redirects (src/redirects) on any URL
// it served. goatly's develop server answers a URL without a page with a plain 404 page, which
// doesn't run the site, so follow them here. (Builds write a redirect page for each of them.)
config.onCreateDevServer = ({ app, store }) => {
  app.use((req, res, next) => {
    if (req.method !== "GET" && req.method !== "HEAD") return next();
    const url = req.url || "/";
    const pathname = url.split("?")[0];
    const search = url.slice(pathname.length);
    const alt = pathname.endsWith("/") ? pathname.slice(0, -1) : `${pathname}/`;
    const matches = r => p =>
      r.ignoreCase ? p.toLowerCase() === r.fromPath.toLowerCase() : p === r.fromPath;
    const redirect = store
      .getState()
      .redirects.find(r => r.redirectInBrowser && [pathname, alt].some(matches(r)));
    if (!redirect) return next();
    res.redirect(302, redirect.toPath + search);
  });
};

module.exports = config;

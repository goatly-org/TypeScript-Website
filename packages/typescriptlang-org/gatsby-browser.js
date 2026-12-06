// Gatsby put the CSS of every page into one stylesheet, and pages rely on rules from other pages'
// SCSS files (e.g. the cheat sheets' sub-nav uses .navbar-sub from play.scss). goatly (Vite)
// gives a page only the CSS that its own modules import, so every SCSS file the site imports is
// imported here as well: it becomes the site-wide stylesheet, which every page gets (inlined into
// its <head>: see inlineCss in gatsby-config.js). The order is the order of Gatsby's stylesheet,
// which decides between rules of the same specificity.
import "./src/components/layout/TopNav.scss"
import "./src/components/layout/Sidebar.scss"
import "./src/components/layout/SiteFooter.scss"
import "./src/components/layout/main.scss"
import "./src/components/layout/cookie.scss"
import "./src/pages/branding.scss"
import "./src/templates/play.scss"
import "./src/pages/dev/dev.scss"
import "./src/templates/pages/css/cheatsheets.scss"
import "./src/templates/pages/css/community.scss"
import "./src/templates/pages/css/index.scss"
import "./src/templates/pages/css/documentation.scss"
import "./src/templates/documentation.scss"
import "./src/templates/markdown.scss"
import "./src/templates/glossary.scss"
import "./src/templates/pages/css/tools.scss"
import "./src/components/ShowExamples.scss"
import "./src/templates/tsconfig.scss"

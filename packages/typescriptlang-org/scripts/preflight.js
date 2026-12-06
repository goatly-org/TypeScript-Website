// Runs before the site is built or served: the "build" and "start" scripts are
// `node scripts/preflight.js || gatsby build` and `node scripts/preflight.js || gatsby develop`.
// It exits with 0, after printing the next step, when the gatsby command must not run, and with 1
// when it should:
//
// - `pnpm bootstrap` runs every package's build script with BOOTSTRAPPING set, but the site itself
//   is built later (`pnpm build-site`, `pnpm start`);
// - the site's local dependencies are not built yet, or src/lib/release-info.json is missing
//   (scripts/ensureDepsAreBuilt.js).
//
// These checks used to run at the top of gatsby-config.js, but goatly loads gatsby-config.js from a
// bundled temp file that an exit while it is loading leaves behind.

const chalk = require("chalk")
const readline = require("readline")

if (process.env.BOOTSTRAPPING) {
  const blank = "\n".repeat(process.stdout.rows)
  console.log(blank)
  readline.cursorTo(process.stdout, 0, 0)
  readline.clearScreenDown(process.stdout)

  // prettier-ignore
  console.log(`
  Bootstrapped. You can now run the site with ${chalk.greenBright.bold("pnpm start")}.`)
  process.exit(0)
}

const ensureDepsAreBuilt = require("./ensureDepsAreBuilt")
process.exit(ensureDepsAreBuilt() ? 1 : 0)

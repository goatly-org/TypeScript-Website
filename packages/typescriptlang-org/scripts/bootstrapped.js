// `pnpm bootstrap` runs every package's build script with BOOTSTRAPPING set, but the site
// itself is built later (`pnpm build-site`, `pnpm start`). So during bootstrap this prints the
// next step and exits with 0, which skips `gatsby build` (the "build" script is
// `node scripts/bootstrapped.js || gatsby build`). Otherwise it exits with 1 and the site builds.
//
// This used to happen at the top of gatsby-config.js, but goatly loads gatsby-config.js from a
// bundled temp file that an exit while it is loading leaves behind.

if (!process.env.BOOTSTRAPPING) process.exit(1)

const chalk = require("chalk")
const readline = require("readline")
const blank = "\n".repeat(process.stdout.rows)
console.log(blank)
readline.cursorTo(process.stdout, 0, 0)
readline.clearScreenDown(process.stdout)

// prettier-ignore
console.log(`
  Bootstrapped. You can now run the site with ${chalk.greenBright.bold("pnpm start")}.`)

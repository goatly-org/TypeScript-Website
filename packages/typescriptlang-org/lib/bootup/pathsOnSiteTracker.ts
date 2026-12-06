import { existsSync, mkdirSync, writeFileSync } from "fs"
import { join } from "path"

// A Set: a page can be reported twice. gatsby-plugin-i18n replaces each page of src/pages with a
// new page at the same path, and goatly runs the site's onCreatePage for both the old and the new
// page (Gatsby skipped the deleted one).
const paths = new Set<string>()
export const addPathToSite = (path: string) => paths.add(path)

export const writeAllPathsToFixture = () => {
  const generated = join(__dirname, "..", "..", "src", "__generated__")
  if (!existsSync(generated)) {
    mkdirSync(generated)
  }

  const allPagesPath = join(generated, "allPages.ts")
  writeFileSync(
    allPagesPath,
    `
// Generated during bootstapping via pathsOnSiteTracker.ts
  
export const allFiles = [${[...paths]
      .map(item => '"' + item.replace(/\\/g, "/") + '",')
      .join("\n")}]`
  )
}

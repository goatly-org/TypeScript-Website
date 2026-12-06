// The site is bundled by Vite (through goatly), which replaces `import.meta.glob(...)` calls with
// the modules they match. Types for the eager form the site uses:
// https://vite.dev/guide/features#glob-import
interface ImportMeta {
  glob<T = Record<string, unknown>>(
    pattern: string | string[],
    options: {
      eager: true
      import?: string
      query?: string | Record<string, string>
    }
  ): Record<string, T>
}

// Importing an image gives its URL: Vite emits the file with a hashed name (or inlines a small one
// as a data URI). https://vite.dev/guide/assets#importing-asset-as-url
declare module "*.png" {
  const url: string
  export default url
}
declare module "*.jpg" {
  const url: string
  export default url
}

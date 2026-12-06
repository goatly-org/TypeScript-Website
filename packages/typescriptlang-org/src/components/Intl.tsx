import * as React from "react"
import { IntlProvider } from 'react-intl';

type IntlProps = {
  locale: string
  children: any
}

// The site copy of every locale: src/copy/<locale>/<locale>.ts has a locale's messages (the
// non-English ones come from `pnpm docs-sync pull`).
const copy = import.meta.glob<{ lang: Record<string, string> }>("../copy/*/*.ts", { eager: true })

export const Intl = (props: IntlProps) => {
  const { children, locale } = props
  const messages = (copy[`../copy/${locale}/${locale}.ts`] ?? copy["../copy/en/en.ts"]).lang
  return (
    <IntlProvider locale={locale || "en"} messages={messages} >
      {children}
    </IntlProvider>
  )
}

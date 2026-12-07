// utils/sanitize.ts
import sanitizeHtml from 'sanitize-html'

export const RICH_TEXT_ALLOWED_TAGS = [
  'p', 'br',
  'strong', 'b', 'em', 'i', 'u', 's', 'strike',
  'h1', 'h2', 'h3', 'h4',
  'ul', 'ol', 'li',
  'blockquote', 'a', 'code', 'pre', 'hr', 'span', 'mark',
]

const alignment = { 'text-align': [/^(left|center|right|justify)$/] }

export const sanitizeRichText = (html: string | null | undefined, siteTheme = false): string => {
  const preserveAlignment = (tagName: string, attributes: Record<string, string>) => {
    if (!siteTheme) return { tagName, attribs: attributes }
    const cssAlignment = attributes.style?.match(/(?:^|;)\s*text-align\s*:\s*(left|center|right|justify)\s*(?:;|$)/i)?.[1]
    const dataAlignment = attributes['data-text-align']
    const alignmentValue = cssAlignment ?? dataAlignment
    const attribs = /^(left|center|right|justify)$/i.test(alignmentValue ?? '')
      ? { 'data-text-align': alignmentValue!.toLowerCase() }
      : {}
    return { tagName, attribs }
  }

  return sanitizeHtml(html || '', {
    allowedTags: RICH_TEXT_ALLOWED_TAGS,
    allowedAttributes: {
      a: ['href', 'target', 'rel'],
      span: siteTheme ? [] : ['data-text-color', 'style'],
      p:siteTheme ? ['data-text-align'] : ['style'],
      h1:siteTheme ? ['data-text-align'] : ['style'],
      h2:siteTheme ? ['data-text-align'] : ['style'],
      h3:siteTheme ? ['data-text-align'] : ['style'],
      h4:siteTheme ? ['data-text-align'] : ['style'],
    },
    allowedStyles: {
      span: { color: [/^#[0-9a-f]{6}$/i] },
      p: alignment, h1: alignment, h2: alignment, h3: alignment, h4: alignment,
    },
    allowedSchemes: ['http', 'https', 'mailto', 'tel'],
    transformTags: {
      a: sanitizeHtml.simpleTransform('a', { rel: 'noopener noreferrer' }),
      p: preserveAlignment,
      h1: preserveAlignment,
      h2: preserveAlignment,
      h3: preserveAlignment,
      h4: preserveAlignment,
      span: (tagName, attributes) => {
        const color = attributes['data-text-color']
        const attribs: Record<string, string> = {}
        if (/^#[0-9a-f]{6}$/i.test(color ?? '')) {
          attribs['data-text-color'] = color
          attribs.style = `color:${color}`
        }
        return { tagName, attribs }
      },
    },
  })
}

export const EMPTY_RICH_TEXT = '<p></p>'

export function resolveRichText(html?: string | null, plain?: string | null): string {
  if (typeof html === 'string') return sanitizeRichText(html)
  if (typeof plain !== 'string' || !plain) return EMPTY_RICH_TEXT
  const escaped = plain.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
  return '<p>' + escaped.replace(/\r\n?|\n/g, '<br>') + '</p>'
}

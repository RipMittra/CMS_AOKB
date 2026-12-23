import { EMPTY_RICH_TEXT } from '~/utils/sanitize'

export const textBlockDefaults = {
  title: '',
  descriptionHtml: EMPTY_RICH_TEXT,
  align: 'left' as 'left' | 'center' | 'right',
}

export type TextBlockSettings = typeof textBlockDefaults & { description?: string; presentation?: string; accent?: boolean }

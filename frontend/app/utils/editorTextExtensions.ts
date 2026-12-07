import { Extension, Mark, textInputRule } from '@tiptap/core'

export const TextHighlight = Mark.create({
  name: 'highlight',
  parseHTML: () => [{ tag: 'mark' }],
  renderHTML: () => ['mark', 0],
})

export const RussianTypography = Extension.create({
  name: 'russianTypography',
  addInputRules() {
    return [
      textInputRule({ find: /(?<=\s)--$/, replace: '—' }),
      textInputRule({ find: /\.\.\.$/, replace: '…' }),
      textInputRule({ find: /(?<!\S)"$/, replace: '«' }),
      textInputRule({ find: /(?<=[\p{L}\p{N}.!?])"$/u, replace: '»' }),
    ]
  },
})

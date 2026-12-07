import { Mark } from '@tiptap/core'

export const inlineColorPattern = /^#[0-9a-f]{6}$/i

export const InlineTextColor = Mark.create({
  name: 'inlineTextColor',
  addAttributes() {
    return {
      color: {
        default: null,
        parseHTML: element => element.getAttribute('data-text-color'),
        renderHTML: ({ color }) => inlineColorPattern.test(color)
          ? { 'data-text-color': color, style: `color: ${color}` }
          : {},
      },
    }
  },
  parseHTML() {
    return [{
      tag: 'span[data-text-color]',
      getAttrs: element => inlineColorPattern.test(element.getAttribute('data-text-color') ?? '') ? {} : false,
    }]
  },
  renderHTML({ HTMLAttributes }) {
    return ['span', HTMLAttributes, 0]
  },
})

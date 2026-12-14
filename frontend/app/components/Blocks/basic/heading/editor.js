import { BASIC_BLOCK_DEFINITIONS } from '../../../../shared/blocks/basic.js'
import HeadingSettings from './HeadingSettings.vue'
export const headingEditor = Object.freeze({ type: BASIC_BLOCK_DEFINITIONS.heading.editorKey, component: HeadingSettings, getProps: ({ documentBlocks }) => ({ documentBlocks }) })

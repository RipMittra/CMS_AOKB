import { VISUAL_BLOCK_DEFINITIONS } from '../../../../shared/blocks/visual.js'
import ContentSlider from './ContentSlider.vue'
export const sliderRenderer = Object.freeze({ type: VISUAL_BLOCK_DEFINITIONS.slider.rendererKey, component: ContentSlider, getProps: (block) => ({ slides: block.settings?.slides ?? [] }) })

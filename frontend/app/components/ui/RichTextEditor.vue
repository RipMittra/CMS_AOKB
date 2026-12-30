<script setup lang="ts">
import { computed, inject, nextTick, onBeforeUnmount, ref, watch, type ShallowRef } from 'vue'
import type { Editor } from '@tiptap/core'
import { getMarkRange } from '@tiptap/core'
import TextAlign from '@tiptap/extension-text-align'
import type { EditorToolbarItem, EditorSuggestionMenuItem } from '@nuxt/ui'
import LinkPicker from './LinkPicker.vue'
import { RussianTypography, TextHighlight } from '~/utils/editorTextExtensions'
import { InlineTextColor } from '~/utils/inlineTextColor'

interface Props {
  placeholder?: string
  minHeight?: string
  toolbarItems?: EditorToolbarItem[][]
  suggestionItems?: EditorSuggestionMenuItem[][]
  compact?: boolean
  toolbarSticky?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  placeholder: 'Начните печать или / для команд',
  minHeight: '12rem',
  toolbarSticky: true,
})

const model = defineModel<string>({ default: '<p></p>' })
const emit = defineEmits<{ edit: [value: string, group: symbol | undefined] }>()
const root = ref<HTMLElement | null>(null)
const builderToolbar = inject<{
  target: ShallowRef<HTMLElement | null>
  active: ShallowRef<HTMLElement | null>
}>('builderTextToolbar', undefined)
const toolbarTarget = computed(() => builderToolbar?.target.value)
const toolbarVisible = computed(() => !builderToolbar || Boolean(root.value && builderToolbar.active.value === root.value))
let editGroup: symbol | undefined

function activateToolbar(event: FocusEvent | MouseEvent) {
  if (builderToolbar && event.target instanceof Element && event.target.closest('[contenteditable="true"]')) {
    if (builderToolbar.active.value !== root.value) editGroup = Symbol('rich-text edit')
    builderToolbar.active.value = root.value
  }
}

function updateContent(value: string) {
  model.value = value
  emit('edit', value, toolbarVisible.value ? editGroup : undefined)
}

function focusToolbar(event: KeyboardEvent) {
  if (!event.altKey || event.key !== 'F10') return
  const toolbar = (toolbarTarget.value ?? root.value)?.querySelector<HTMLElement>('[data-text-toolbar] button:not(:disabled)')
  if (toolbar) {
    event.preventDefault()
    toolbar.focus()
  }
}

function onToolbarKeydown(event: KeyboardEvent, editor: Editor) {
  if (!(event.ctrlKey || event.metaKey) || event.altKey) return
  if (event.target instanceof Element && event.target.closest('input, textarea, select')) return
  const key = event.key.toLowerCase()
  if (key !== 'z' && key !== 'y') return
  event.stopPropagation()
  event.preventDefault()
  const command = editor.chain().focus(undefined, { scrollIntoView: false })
  if (key === 'y' || event.shiftKey) command.redo().run()
  else command.undo().run()
}

onBeforeUnmount(() => {
  if (builderToolbar && builderToolbar.active.value === root.value) builderToolbar.active.value = null
})
const extensions = [InlineTextColor, TextHighlight, RussianTypography, TextAlign.configure({ types: ['paragraph', 'heading'] })]
const linkOpen = ref(false)
const linkUrl = ref('')
const linkText = ref('')
let linkRange: {from:number;to:number} | undefined
const linkForm = ref<HTMLFormElement | null>(null)
let linkSelection: Editor['state']['selection'] | undefined
const toolbarStatus = ref('')

watch(toolbarVisible, (visible) => {
  if (visible) return
  linkOpen.value = false
  toolbarStatus.value = ''
})

async function openLink(editor: Editor) {
  linkUrl.value = editor.getAttributes('link').href ?? ''
  linkOpen.value = !linkOpen.value
  toolbarStatus.value = ''
  if (!linkOpen.value) return
  linkSelection = editor.state.selection
  const markRange=linkSelection.empty && editor.isActive('link')
    ? getMarkRange(linkSelection.$from,editor.schema.marks.link) : undefined
  linkRange=markRange ?? {from:linkSelection.from,to:linkSelection.to}
  linkText.value=editor.state.doc.textBetween(linkRange.from,linkRange.to,' ')
  await nextTick()
  linkForm.value?.querySelector('input')?.focus()
}

function saveLink(editor: Editor) {
  const href = linkUrl.value.trim()
  if (href && !/^(https?:\/\/|mailto:|tel:|\/(?![\\/])|#)/i.test(href)) {
    toolbarStatus.value = 'Укажите адрес страницы, почты или телефона.'
    return
  }
  if (!linkSelection || linkSelection.$from.doc !== editor.state.doc) {
    toolbarStatus.value = 'Текст изменился. Выделите фрагмент и откройте ссылку снова.'
    return
  }
  const { from, to } = linkRange ?? linkSelection
  if(href && !linkText.value.trim()) {
    toolbarStatus.value='Укажите понятный текст ссылки, например «Контакты регистратуры».'
    return
  }
  const chain = editor.chain().focus(undefined, { scrollIntoView: false })
    .setTextSelection({ from, to })
  if (href && editor.state.doc.textBetween(from,to,' ')!==linkText.value) {
    chain.insertContent({type:'text',text:linkText.value,marks:[{type:'link',attrs:{href}}]}).run()
  }
  else if (href) chain.setLink({ href }).run()
  else chain.unsetLink().run()
  linkOpen.value = false
  toolbarStatus.value = ''
}

async function pastePlainText(editor: Editor) {
  const selection = editor.state.selection
  try {
    const text = await navigator.clipboard.readText()
    if (editor.isDestroyed || !toolbarVisible.value || !editor.state.selection.eq(selection)) return
    editor.commands.focus(undefined, { scrollIntoView: false })
    editor.view.pasteText(text)
    toolbarStatus.value = ''
  } catch {
    if (toolbarVisible.value) toolbarStatus.value = 'Для вставки обычного текста используйте Ctrl+Shift+V или Cmd+Shift+V.'
  }
}

const DEFAULT_TOOLBAR: EditorToolbarItem[][] = [
  [
    { kind: 'undo', icon: 'i-lucide-undo-2', tooltip: { text: 'Отменить' }, size: 'xs' },
    { kind: 'redo', icon: 'i-lucide-redo-2', tooltip: { text: 'Повторить' }, size: 'xs' },
  ],
  [
    {
      icon: 'i-lucide-type',
      tooltip: { text: 'Форматирование' },
      content: { align: 'start' },
      size: 'xs',
      items: [
        { kind: 'mark', mark: 'bold', icon: 'i-lucide-bold', label: 'Жирный' },
        { kind: 'mark', mark: 'italic', icon: 'i-lucide-italic', label: 'Курсив' },
        { kind: 'mark', mark: 'underline', icon: 'i-lucide-underline', label: 'Подчеркнутый' },
        { kind: 'mark', mark: 'strike', icon: 'i-lucide-strikethrough', label: 'Зачеркнутый' },
      ]
    }
  ],
  [
    {
      icon: 'i-lucide-heading',
      tooltip: { text: 'Структура' },
      content: { align: 'start' },
      size: 'xs',
      items: [
        { kind: 'paragraph', icon: 'i-lucide-pilcrow', label: 'Абзац' },
        { kind: 'heading', level: 2, icon: 'i-lucide-heading-2', label: 'Заголовок H2' },
        { kind: 'heading', level: 3, icon: 'i-lucide-heading-3', label: 'Заголовок H3' },
        { kind: 'heading', level: 4, icon: 'i-lucide-heading-4', label: 'Заголовок H4' },
        { kind: 'bulletList', icon: 'i-lucide-list', label: 'Маркированный список' },
        { kind: 'orderedList', icon: 'i-lucide-list-ordered', label: 'Нумерованный список' },
      ]
    }
  ],
  [
    {
      icon: 'i-lucide-align-justify',
      tooltip: { text: 'Выравнивание текста' },
      content: { align: 'start' },
      size: 'xs',
      items: [
        { kind: 'textAlign', align: 'left', icon: 'i-lucide-align-left', label: 'По левому краю' },
        { kind: 'textAlign', align: 'center', icon: 'i-lucide-align-center', label: 'По центру' },
        { kind: 'textAlign', align: 'right', icon: 'i-lucide-align-right', label: 'По правому краю' },
        { kind: 'textAlign', align: 'justify', icon: 'i-lucide-align-justify', label: 'По ширине' },
      ],
    },
  ],
  [
    { slot: 'text-highlight', icon: 'i-lucide-highlighter', tooltip: { text: 'Выделить маркером' }, size: 'xs' },
    { kind: 'blockquote', icon: 'i-lucide-text-quote', tooltip: { text: 'Цитата' }, size: 'xs' },
    { kind: 'link', slot: 'link-picker', icon: 'i-lucide-link', tooltip: { text: 'Ссылка' }, size: 'xs' },
    { kind: 'horizontalRule', icon: 'i-lucide-separator-horizontal', tooltip: { text: 'Разделитель' }, size: 'xs' },
    { kind: 'clearFormatting', icon: 'i-lucide-remove-formatting', tooltip: { text: 'Очистить формат' }, size: 'xs' },
    { slot: 'paste-plain', icon: 'i-lucide-clipboard-paste', tooltip: { text: 'Вставить обычный текст' }, size: 'xs' },
  ],
]

const DEFAULT_SUGGESTIONS: EditorSuggestionMenuItem[][] = [
  [
    { type: 'label', label: 'Форматирование' },
    { kind: 'mark', mark: 'bold', label: 'Жирный', icon: 'i-lucide-bold' },
    { kind: 'mark', mark: 'italic', label: 'Курсив', icon: 'i-lucide-italic' },
    { kind: 'mark', mark: 'strike', label: 'Зачеркнутый', icon: 'i-lucide-strikethrough' },
  ],
  [
    { type: 'label', label: 'Структура' },
    { kind: 'paragraph', label: 'Абзац', icon: 'i-lucide-pilcrow' },
    { kind: 'heading', level: 2, label: 'Заголовок H2', icon: 'i-lucide-heading-2' },
    { kind: 'heading', level: 3, label: 'Заголовок H3', icon: 'i-lucide-heading-3' },
    { kind: 'heading', level: 4, label: 'Заголовок H4', icon: 'i-lucide-heading-4' },
    { kind: 'bulletList', label: 'Маркированный список', icon: 'i-lucide-list' },
    { kind: 'orderedList', label: 'Нумерованный список', icon: 'i-lucide-list-ordered' },
  ],
  [
    { type: 'label', label: 'Дополнительно' },
    { kind: 'blockquote', label: 'Цитата', icon: 'i-lucide-text-quote', description: 'Оформить блок как цитату' },
    { kind: 'horizontalRule', label: 'Разделитель', icon: 'i-lucide-separator-horizontal' },
  ],
]

const compactToolbar = [DEFAULT_TOOLBAR[0]!, DEFAULT_TOOLBAR[1]!, DEFAULT_TOOLBAR[3]!, DEFAULT_TOOLBAR[4]!.filter(item =>
  !('kind' in item) || !['blockquote', 'horizontalRule'].includes(item.kind))]
const toolbar = computed(() => props.toolbarItems ?? (props.compact ? compactToolbar : DEFAULT_TOOLBAR))
const suggestions = computed(() => props.suggestionItems ?? DEFAULT_SUGGESTIONS)

const fixedToolbarClasses = computed(() => [
  'border-b border-gray-200 dark:border-gray-700 pb-1 mb-2',
  !builderToolbar && props.toolbarSticky && 'sticky top-0 z-10 bg-default/80 backdrop-blur',
])
</script>

<template>
  <div ref="root" class="rich-text-editor" :style="{ '--rich-text-min-height': minHeight }" @focusin="activateToolbar" @click="activateToolbar" @keydown="focusToolbar">
    <UEditor
      v-slot="{ editor }"
      :model-value="model"
      @update:model-value="updateContent"
      content-type="html"
      :image="false"
      :mention="false"
      :extensions="extensions"
      :placeholder="placeholder"
      :ui="{ base: 'min-h-0' }"
      class="w-full max-w-none"
    >
      <Teleport v-if="toolbarVisible" :to="toolbarTarget" :disabled="!toolbarTarget">
        <div data-text-toolbar role="group" aria-label="Форматирование активного текста"
          @keydown="onToolbarKeydown($event, editor)" @keydown.esc.stop="editor.commands.focus()">
          <UEditorToolbar
            :editor="editor"
            :items="toolbar"
            layout="fixed"
            :class="fixedToolbarClasses"
            :ui="{ base: 'flex-wrap gap-1', group: 'flex-wrap gap-1', separator: 'hidden' }"
          >
            <template #link-picker="{ isActive, isDisabled, item }">
              <UButton type="button" icon="i-lucide-link" size="xs" color="neutral" variant="ghost"
                aria-label="Ссылка" title="Ссылка" :aria-expanded="linkOpen"
                :aria-pressed="isActive(item)" :disabled="isDisabled(item)"
                @mousedown.prevent @click="openLink(editor)" />
            </template>
            <template #text-highlight>
              <UButton type="button" icon="i-lucide-highlighter" size="xs" color="neutral"
                :variant="editor.isActive('highlight') ? 'soft' : 'ghost'"
                aria-label="Выделить маркером" title="Выделить маркером"
                :aria-pressed="editor.isActive('highlight')"
                @mousedown.prevent @click="editor.chain().focus().toggleMark('highlight').run()" />
            </template>
            <template #paste-plain>
              <UButton type="button" icon="i-lucide-clipboard-paste" size="xs" color="neutral" variant="ghost"
                aria-label="Вставить обычный текст" title="Вставить обычный текст"
                @mousedown.prevent @click="pastePlainText(editor)" />
            </template>
          </UEditorToolbar>
          <form v-if="linkOpen" ref="linkForm" class="text-appearance" @submit.prevent="saveLink(editor)"
            @keydown.esc.stop="linkOpen = false; editor.commands.focus()">
            <LinkPicker v-model="linkUrl" @select-contact="contact => { if (!linkText.trim()) linkText = contact.label }" />
            <label>Текст ссылки<input v-model="linkText" type="text" placeholder="Например, контакты регистратуры" /></label>
            <button type="submit">Применить</button>
            <button v-if="editor.isActive('link')" type="button" @click="linkUrl = ''; saveLink(editor)">Удалить ссылку</button>
          </form>
          <p v-if="toolbarStatus" class="text-hint" role="status">{{ toolbarStatus }}</p>

        </div>
      </Teleport>

      <UEditorSuggestionMenu
        v-if="!compact"
        :editor="editor"
        :items="suggestions"
        :options="{ placement: 'bottom-start', offset: 8 }"
      />
    </UEditor>
  </div>
</template>

<style scoped>
.rich-text-editor :deep([contenteditable="true"]) { min-height: var(--rich-text-min-height, 12rem); }
.text-appearance { margin: 0 0 8px; padding: 6px 8px; border: 1px solid #dbe0e8; border-radius: 6px; }
.text-appearance summary { cursor: pointer; font-size: 12px; font-weight: 600; }
.text-appearance summary + * { margin-top: 6px; }
.text-appearance button:not([aria-label]) { margin-top: 5px; padding: 3px 7px; border: 1px solid #dbe0e8; border-radius: 4px; font-size: 12px; }
.text-appearance button[aria-pressed="true"] { background: #fff0e5; border-color: #ff6f15; }
.text-hint { margin: 4px 0; font-size: 12px; color: #526373; }

</style>

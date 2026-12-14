import { ref, watch } from 'vue'
import { writeDocument, toEditorBlocks } from '../../../shared/pageDocument.js'

export function usePageImportExport({ page, blocks, currentPageId, selectedId, structureError, notice, runCommand }) {
  const importInput = ref(null)
  const pendingImport = ref(null)

  function confirmImport() {
    if (!pendingImport.value || pendingImport.value.pageId !== currentPageId.value) {
      pendingImport.value = null
      structureError.value = 'Выбранная страница изменилась. Выберите файл повторно.'
      return
    }
    runCommand(() => { blocks.value = pendingImport.value.blocks })
    if (!structureError.value) { selectedId.value = null; notice.value = 'Страница импортирована. Изменение можно отменить.' }
    pendingImport.value = null
  }
  watch(currentPageId, () => { pendingImport.value = null })

  function exportPage() {
    if (!page.value) {
      structureError.value = 'Сначала выберите страницу'
      return
    }

    const exportedPage = {
      ...writeDocument(blocks.value),
      id: page.value.id,
      title: page.value.title,
      slug: page.value.slug || page.value.id,
      parent: page.value.parent ?? null,
      seoTitle: page.value.seoTitle || '',
      seoDescription: page.value.seoDescription || '',
      exportedAt: new Date().toISOString(),
    }

    const blob = new Blob(
      [JSON.stringify(exportedPage, null, 2)],
      { type: 'application/json;charset=utf-8' },
    )

    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')

    const safeName =
      page.value.title
        .toLowerCase()
        .replace(/[^a-zа-яё0-9]+/gi, '-')
        .replace(/^-|-$/g, '') || 'page'

    link.href = url
    link.download = `${safeName}.json`

    document.body.appendChild(link)
    link.click()
    link.remove()

    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  function importPage(event) {
    const input = event.target
    const file = input.files?.[0]

    if (!file) return

    const importPageId = currentPageId.value
    const reader = new FileReader()

    reader.onload = () => {
      try {
        const importedBlocks = toEditorBlocks(JSON.parse(reader.result))

        if (!page.value) {
          throw new Error('Текущая страница не найдена')
        }

        if (currentPageId.value !== importPageId) throw new Error('Страница изменилась во время чтения файла')
        pendingImport.value = { pageId:importPageId, blocks:importedBlocks }
      } catch (error) {
        structureError.value = `Ошибка импорта: ${error.message}`
      } finally {
        input.value = ''
      }
    }

    reader.onerror = () => {
      structureError.value = 'Не удалось прочитать файл'
      input.value = ''
    }

    reader.readAsText(file, 'UTF-8')
  }

  return { importInput, pendingImport, exportPage, importPage, confirmImport }
}

import { register } from 'node:module'
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
register('./basic-sfc-loader.mjs', import.meta.url)
const { default: Catalog } = await import('../app/components/Blocks/catalog/NavigationCatalog.vue')
globalThis.useRouter = () => ({})

async function render(query, settings) {
  globalThis.useRoute = () => ({query})
  const block = {
    id: 'perinatal-import-2', settings: {preset:'centers'},
    children: [{type:'catalogEntry',id:'a',settings:{title:'Центр',unitHours:'Круглосуточно'},
      children:[{type:'catalogDetail',id:'b',settings:{title:'Отделение',...settings}}]}]
  }
  const app = createSSRApp({render:()=>h(Catalog,{block})})
  app.component('UIcon', {render:()=>null})
  return renderToString(app)
}

test('center, department list and department card display hours', async () => {
  assert.match(await render({},{}), /<dd[^>]*>Круглосуточно/)
  for (const q of [{'center-tab':'items'},{'center-detail':'b'}]) {
    assert.match(await render(q,{unitHours:'Пн-пт 8:00 - 15:40'}), /По будням с 8:00 до 15:40/)
    assert.match(await render(q,{pageHours:'По записи'}), /По записи/)
    assert.doesNotMatch(await render(q,{}), /Режим работы/)
    assert.doesNotMatch(await render(q,{unitHours:'Круглосуточно',pageHours:'По записи'}), /По записи/)
  }
})

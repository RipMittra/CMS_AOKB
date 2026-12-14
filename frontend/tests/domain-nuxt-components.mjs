import { h } from 'vue'
export const NuxtLink={props:['to','external'],setup:(p,{slots})=>()=>h('a',{href:typeof p.to==='string'?p.to:p.to?.path},slots.default?.())}

import {readFileSync,existsSync} from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {createRequire,stripTypeScriptTypes} from 'node:module'
import path from 'node:path'
const cwd=process.cwd(), req=createRequire(path.join(cwd,'package.json'))
const {parse,compileScript}=req('@vue/compiler-sfc')
export async function resolve(specifier,context,next){
  if(specifier.startsWith('~/')||specifier.startsWith('@/'))specifier=pathToFileURL(path.join(cwd,'app',specifier.slice(2))).href
  if(specifier.startsWith('file:')||specifier.startsWith('.')){
    const f=fileURLToPath(new URL(specifier,context.parentURL??pathToFileURL(cwd+'/').href));
    if(existsSync(f)&&f.endsWith('.vue'))return {url:pathToFileURL(f).href,shortCircuit:true}
    if(!existsSync(f)){for(const ext of ['.ts','.js','.vue'])if(existsSync(f+ext))return next(pathToFileURL(f+ext).href,context)}
  }
  return next(specifier,context)
}
export async function load(url,context,next){
  if(!url.endsWith('.vue'))return next(url,context)
  const filename=fileURLToPath(url);const {descriptor}=parse(readFileSync(filename,'utf8'),{filename});
  const script=compileScript(descriptor,{id:'isolated',inlineTemplate:true});
  let source=script.content;
  if(filename.replaceAll('\\', '/').endsWith('/RichTextContent.vue'))source="import {inject,computed} from 'vue'\n"+source;
  if(descriptor.scriptSetup?.lang==='ts'||descriptor.script?.lang==='ts')source=stripTypeScriptTypes(source,{mode:'transform'});
  return {format:'module',source,shortCircuit:true}
}

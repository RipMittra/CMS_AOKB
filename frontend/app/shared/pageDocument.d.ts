import type { PageDocument, BlockType, JsonValue } from '../types/document'
export interface EditorBlock { id:string;type:BlockType;name?:string;settings:Record<string,JsonValue>;children?:EditorBlock[];hidden?:boolean;locked?:boolean }
export const DOCUMENT_VERSION:2
export const STYLE_KEYS:string[]
export function readDocument(input:unknown):PageDocument
export function writeDocument(blocks:EditorBlock[]):PageDocument
export function toEditorBlocks(input:unknown):EditorBlock[]

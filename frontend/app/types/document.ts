export type JsonValue = string | number | boolean | null | JsonValue[] | { [key:string]:JsonValue }
export type Device = 'desktop'|'tablet'|'mobile'
export type Size = number | 'auto' | `${number}${'px'|'%'|'rem'|'vh'|'vw'}`
export interface BlockStyle {
 width?:Size; minWidth?:Size; maxWidth?:Size; height?:Size; minHeight?:Size; maxHeight?:Size
 padding?:number; paddingTop?:number; paddingRight?:number; paddingBottom?:number; paddingLeft?:number
 marginTop?:number; marginRight?:number; marginBottom?:number; marginLeft?:number
 fontSize?:number; textColor?:string; backgroundColor?:string; borderColor?:string; borderWidth?:number; borderRadius?:number
 borderStyle?:'none'|'solid'|'dashed'|'dotted'; shadow?:'none'|'soft'|'strong'; align?:'left'|'center'|'right'|'justify'
 columns?:number; gap?:number; layout?:{columns?:number;gap?:number;mode?:'grid'|'flex'}
}
export type LayoutType = 'container'|'section'|'columns2'|'columns3'|'textImage'|'cardGroup'|'card'|'tabs'
export type BasicType = 'heading'|'text'|'image'|'list'|'button'|'divider'|'table'
export type MedicalType = 'infoTiles'|'hero'|'demoBanner'|'services'|'news'|'departments'|'contacts'|'slider'|'employees'|'organizations'|'infpanel'|'statistic'|'awards'|'contactDirectory'|'contactMap'
type DataFor<T> = T extends 'heading' ? {text?:string;level?:'h1'|'h2'|'h3'|'h4'|'h5'|'h6'} : T extends 'table' ? {rows:string[][];header?:boolean;caption?:string} : T extends 'image' ? {src?:string;alt?:string;caption?:string;mediaId?:number|null} : T extends 'button' ? {text?:string;url?:string} : T extends 'text' ? {title?:string;description?:string;descriptionHtml?:string} : { [key:string]:JsonValue }
export type BlockType = BasicType|LayoutType|MedicalType
interface BlockBase<T extends BlockType> {id:string;type:T;name:string;data:DataFor<T>;style:BlockStyle;responsive:Partial<Record<Device,BlockStyle>>;hidden?:boolean;locked?:boolean}
interface LayoutNode extends BlockBase<LayoutType> {children:Block[]}
export type Block = LayoutNode | { [T in BasicType|MedicalType]: BlockBase<T> & {children?:never} }[BasicType|MedicalType]
export interface PageDocument {schemaVersion:2;blocks:Block[]}
export interface Page {id:string;title:string;slug:string;content:PageDocument}

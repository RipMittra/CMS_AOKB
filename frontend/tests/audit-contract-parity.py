#!/usr/bin/env python3
"""Read-only contract audit. Run: python frontend/tests/audit-contract-parity.py PATH_TO_PROJECT
Requires Python and Node; no Django server/database or node_modules needed.
Uses synthetic records and committed fixtures, never working DB data.
"""
import argparse
import collections
import json
from pathlib import Path
import subprocess
import sys

JS = r'''
import fs from 'node:fs'
import {getBlockContract,getCoreBlockDefinition,createContractDefaults} from './app/shared/blocks/definitions.js'
import {getAvailableBlocks} from './app/shared/blocks/palette.js'
import {createBlockFromContract} from './app/shared/blocks/factory.js'
import {LAYOUTS,allowedChildren} from './app/shared/blocks/layouts.js'
import {ALLOWED_TYPES} from './app/shared/blocks/tree.js'
import {readDocument} from './app/shared/pageDocument.js'
import {validationParityCases} from './tests/validation-parity-cases.mjs'
const rows=[]; const palette=getAvailableBlocks(true);
const wrap=(type,block)=> type==='catalogEntry'?[{id:'root',type:'catalog',settings:{},children:[block]}]:type==='catalogDetail'?[{id:'root',type:'catalog',settings:{},children:[{id:'entry',type:'catalogEntry',settings:{},children:[block]}]}]:[block];
function probe(group,key,type,settings,extra={},expected){const b={id:'probe',type,...extra};if(settings!==undefined)b.settings=settings; push(group,key,{schemaVersion:1,blocks:wrap(type,b)},expected)}
function push(group,key,document,expected){try{const normalized=readDocument(document);rows.push({group,key,document,expected,js:true,normalized})}catch(e){rows.push({group,key,document,expected,js:false,jsError:e.message})}}
for(const {type,title} of palette){const b=createBlockFromContract(type,'probe',{title});push('factory',type,{schemaVersion:1,blocks:wrap(type,b)},true);probe('defaults',type,type,createContractDefaults(type),{},true);}
for(const file of fs.readdirSync('tests/fixtures').filter(f=>f.endsWith('-contract-baseline.json'))){const j=JSON.parse(fs.readFileSync('tests/fixtures/'+file));for(const b of Array.isArray(j)?j:j.blocks??[])for(const [i,c] of b.cases.entries())probe('fixture',`${file}:${b.type}:${i}`,b.type,c.settings,LAYOUTS[b.type]?{children:[]}:{});}
for(const parent of Object.keys(LAYOUTS))for(const child of ALLOWED_TYPES){const c=createBlockFromContract(child,'child',{title:child});const b={id:'probe',type:parent,settings:{},children:[c]};push('nesting',`${parent}/${child}`,{schemaVersion:1,blocks:wrap(parent,b)})}
probe('target','documents-null','documents',{items:null});probe('target','documents-extra','documents',{items:[{title:'X',url:'/x.pdf',extra:1}]});probe('target','table-emoji','table',{rows:[['😀'.repeat(5001)]]});probe('target','catalog-revision','catalogEntry',{directoryId:'b95f78e8-fb47-4a56-bc72-4fdb2d45c511',directoryRevision:9007199254740992});probe('target','heading-emoji','heading',{text:'😀'.repeat(501)});
const unknown={};for(const type of ['constructor','toString','__proto__','unknown-block-type']){const c=getBlockContract(type);unknown[type]=c===null?'null':typeof c;probe('unknown',type,type,{})}
for(const row of validationParityCases())push('boundary',row.name,row.document,row.accepted)
for(const group of ['section-overviews','section-catalogs'])for(const file of fs.readdirSync('../docs/examples/'+group).filter(f=>f.endsWith('.json')))push('examples',`${group}/${file}`,JSON.parse(fs.readFileSync('../docs/examples/'+group+'/'+file)),true)
process.stdout.write(JSON.stringify({rows,types:ALLOWED_TYPES,palette:palette.map(x=>x.type),allowed:Object.fromEntries(ALLOWED_TYPES.map(t=>[t,allowedChildren(t)])),factory:palette.map(({type})=>({type,defaults:typeof getBlockContract(type).createDefaults,validator:getBlockContract(type).validateSettings.name,legacy:!!getCoreBlockDefinition(type)})),unknown:Object.fromEntries(['constructor','toString','__proto__','unknown-block-type'].map(t=>[t,getBlockContract(t)===null?'null':typeof getBlockContract(t)]))}))
'''

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('project', type=Path)
p.add_argument('--json', type=Path, help='Write a compact machine-readable report (no document bodies)')
p.add_argument('--strict', action='store_true', help='Exit nonzero on parity, normalization, or expected-outcome failures')
args = p.parse_args()
root = args.project.resolve()
frontend = root / 'frontend'
if not (frontend / 'app/shared/blocks/definitions.js').is_file():
    p.error('Pass the project root containing frontend and backend.')
sys.path.insert(0, str(root / 'backend'))
sys.dont_write_bytecode = True
from pages.page_document import normalize_document
from pages.block_validation import ALLOWED_TYPES, allowed_children
result = subprocess.run(['node', '--input-type=module', '-e', JS], cwd=frontend, check=True, capture_output=True, encoding='utf-8')
j = json.loads(result.stdout)
counts = collections.defaultdict(collections.Counter)
diffs = []
normalization_diffs = []
invalid_defaults = []
normalized_matches = 0
expected_mismatches = []
for row in j['rows']:
    try:
        normalized = normalize_document(row['document'])
        py = True
        err = None
    except (ValueError, TypeError) as e:
        py = False
        err = str(e)
    js = row['js']
    if 'expected' in row and (row['expected'] != js or row['expected'] != py):
        expected_mismatches.append(dict(group=row['group'], case=row['key'], expected=row['expected'], js=js, py=py, js_error=row.get('jsError'), py_error=err))
    counts[row['group']][f'js_{js}_py_{py}'] += 1
    if js != py:
        diffs.append(dict(group=row['group'], case=row['key'], js=js, py=py, js_error=row.get('jsError'), py_error=err))
    if js and py:
        if normalized == row['normalized']:
            normalized_matches += 1
        else:
            normalization_diffs.append(row['key'])
    if row['group']=='defaults' and (not js or not py):
        invalid_defaults.append(dict(type=row['key'], js=js, py=py))
report = {
    'cases': len(j['rows']), 'acceptance_mismatches': len(diffs),
    'normalized_matches': normalized_matches, 'normalization_differences': normalization_diffs,
    'type_sets_equal': set(j['types']) == ALLOWED_TYPES == set(j['palette']),
    'palette_count': len(j['palette']), 'palette_unique_count': len(set(j['palette'])),
    'allowed_children_differences': {t: sorted(set(c)^allowed_children(t)) for t,c in j['allowed'].items() if set(c)!=allowed_children(t)},
    'counts': {k:dict(v) for k,v in counts.items()}, 'invalid_direct_defaults': invalid_defaults,
    'unknown_contract_lookup': j['unknown'],
    'shape_only_section_validators': [r['type'] for r in j['factory'] if r['validator']=='validBasicSettings'],
    'mismatches': diffs, 'expected_outcome_mismatches': expected_mismatches,
}
text = json.dumps(report, ensure_ascii=False, indent=2)
if args.json:
    args.json.write_text(text+'\n', encoding='utf-8')
print(text)
if args.strict and (diffs or normalization_diffs or expected_mismatches or invalid_defaults
                    or not report['type_sets_equal'] or report['palette_count'] != report['palette_unique_count']
                    or report['allowed_children_differences']
                    or any(v != 'null' for v in report['unknown_contract_lookup'].values())):
    sys.exit(1)

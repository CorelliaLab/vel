import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from vjtag.importer import children, load, parse
from vjtag.runner import read_spec, run
from .logic import serial, two_frames, campaign
from .kicad import inspect


def parts(pcb):
    refs, errors, holes = {}, [], []
    for fp in children(parse(pcb.read_text(encoding='utf-8-sig')), 'footprint'):
        props={p[1]:p[2] for p in children(fp,'property')}
        ref=props.get('Reference','')
        if not ref or '?' in ref or ref in refs:
            errors.append('Missing or duplicate reference '+ref)
        refs[ref]=(props.get('Value',''),fp[1])
        if not refs[ref][0]:
            errors.append(ref+' missing value')
        if fp[1]=='MountingHole:MountingHole_3.2mm_M3' and not any(list(children(p,'net')) for p in children(fp,'pad')):
            holes.append(ref)
    if not refs:
        raise ValueError('no modern KiCad footprints')
    return refs,errors,holes


def inventory(path,refs,holes):
    bom, errors = {}, []
    with path.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            group=row['References'].split()
            if len(group)!=int(row['Qty']):
                errors.append('Quantity mismatch '+row['References'])
            for ref in group:
                if ref in bom:
                    errors.append('Duplicate BOM '+ref)
                bom[ref]=(row['Value or part'],row['Footprint'])
    for ref in sorted((refs.keys()-set(holes))|bom.keys()):
        if refs.get(ref)!=bom.get(ref):
            errors.append(f'{ref} PCB {refs.get(ref)} vs BOM {bom.get(ref)}')
    return errors,len(bom)


def verify(folder, quick=False, cli=None, fault='', stress=False):
    folder=Path(folder)
    generic=folder.suffix=='.kicad_pcb'
    if generic:
        pcb=folder.resolve()
        folder=pcb.parent
        plan=dict(name=pcb.stem,scan=None,limits=['BOM and device requirements','Pin intent and behavioral tests require a board plan'])
        if fault or stress:
            raise ValueError('A scan model is required for faults')
    else:
        plan=json.loads((folder/'plan.json').read_text(encoding='utf8'))
        pcb=folder/(plan['board']+'.kicad_pcb')
    base=pcb
    pins=load(pcb)
    rows=[]
    report=dict(name=plan['name'],fault=fault,checks=rows,limits=plan['limits'],
                inputs={p.relative_to(folder).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted(folder.glob('*') if generic else folder.rglob('*')) if p.is_file() and
                        (p.suffix in ('.kicad_pcb','.kicad_pro','.kicad_sch','.kicad_sym','.kicad_mod','.kicad_dru','.bsdl','.csv') or p.name in ('plan.json',plan['scan'],'fp-lib-table','sym-lib-table'))})
    def record(layer,name,state,**data):
        rows.append(dict(layer=layer,name=name,status=state,evidence=data))
    def test(layer,name,errors,**data):
        record(layer,name,'FAIL' if errors else 'PASS',errors=errors,**data)
    refs,errors,holes=parts(pcb)
    test(1,'Footprint references and values',errors,count=len(refs))
    if plan.get('bom'):
        err,n=inventory(folder/plan['bom'],refs,holes)
        test(1,'BOM matching',err,listed=n,mechanical=sorted(holes))
    if plan.get('parts'):
        err=[f'{p} expected {v}, found {refs.get(p)}' for p,v in plan['parts'].items() if refs.get(p,(None,))[0]!=v]
        test(1,'Specified component values',err,count=len(plan['parts']))
    if plan.get('nets'):
        expected=[(p,n) for n,ps in plan['nets'].items() for p in ps.split()]
        err=[f'{p} expected {n}, found {pins.get(p)}' for p,n in expected if pins.get(p)!=n]
        test(2,'Declared pin assignments',err,assignments=len(expected))
    for kind,keys in [('erc',['ERC']),('drc',['DRC','Copper','Parity'])]:
        try:
            if quick:
                raise ValueError('Quick mode omits KiCad')
            for name,state,details in inspect(base,kind,cli or shutil.which('kicad-cli')):
                record(1 if name in ('ERC','DRC') else 2,name,state,**details)
        except (ValueError,OSError,KeyError,subprocess.SubprocessError) as exc:
            for name in keys:
                record(1 if name in ('ERC','DRC') else 2,name,'UNVERIFIED',reason=str(exc))
    physical=next(r for r in rows if r['name']=='Copper')['status']
    try:
        if generic:
            raise ValueError('No declared board profile')
        ref=read_spec(folder/plan['scan'])
        missing=sorted(set(ref['pins'])-pins.keys())
        if missing:
            record(2,'Scan endpoints','FAIL',missing=missing)
            raise ValueError('missing scan endpoints')
        spec=read_spec(folder/plan['scan'],pcb)
        external=fault if fault and all(x in set(spec['pins'])|set(spec['pins'].values()) for x in fault.split(':')[1:]) else ''
        if fault and not external:
            raise ValueError('Use a fault within the scan profile')
        groups={}
        for pad,net in ref['pins'].items():
            groups.setdefault(net,set()).add(pad)
        err=[n for n,g in groups.items() if len({pins[p] for p in g})!=1]
        if len(set(spec['pins'].values()))!=len(groups):
            err.append('Unexpected signal merge or split')
        test(2,'Scan endpoint groups',err,nets=len(groups))
        if spec['test']=='links':
            r=run(spec,external)[0]
            test(2,'EXTEST path patterns',r['errors'],paths=r['paths'],failed=r['failed_paths'],patterns=r['patterns'],clocks=r['clocks'])
            record(3,'Application behavior','UNVERIFIED',reason='Passive breakout only')
        elif spec['test']=='version':
            first=run(spec,external)[0]
            repeat=run(spec,external,two_frames(ref))[0]
            test(2,'Virtual scan header and chain',[x for x in first['errors'] if x.startswith('JTAG') or x in ('IDCODE','BYPASS')],ids=first.get('idcodes',[]))
            if first.get('skipped'):
                record(3,'SPI repeated read','UNVERIFIED',reason=first['skipped'])
            else:
                test(3,'SPI repeated read',repeat['errors'],first=first['version'],expected='0x04 twice',scans=repeat['scans'],clock_cycles=repeat['clocks'],edges=len(repeat.get('trace',[])))
            if stress and not fault and first['passed'] and repeat['passed']:
                report['campaign']=campaign(spec,ref)
        else:
            raise ValueError('unknown scan plan')
    except (ValueError,KeyError,IndexError,OSError) as exc:
        record(2,'Scan execution','UNVERIFIED',reason=str(exc))
        record(3,'Device behavior','UNVERIFIED',reason='No valid scan model')
    if plan.get('uart'):
        err,trace=serial(pins,plan['uart'])
        test(3,'UART 8N1 both directions',err,frames=trace)
    for item in rows:
        if item['layer']==3 or item['name'].startswith(('EXTEST','Virtual')):
            item['evidence']['basis']='Logical pins only. KiCad copper status '+physical
    states={x['status'] for x in rows}
    report['status']='FAIL' if 'FAIL' in states else 'UNVERIFIED' if 'UNVERIFIED' in states else 'PASS'
    return report

"""Run KiCad on disposable copies. Keep warnings, ignored rules and errors separate."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def inspect(base, kind, cli):
    erc = kind=='erc'
    ext = '.kicad_sch' if erc else '.kicad_pcb'
    if not cli or not base.with_suffix(ext).exists():
        raise ValueError('Missing KiCad CLI or '+ext)
    with tempfile.TemporaryDirectory() as temp:
        dst = Path(temp)
        for path in base.parent.iterdir():
            if path.is_symlink():
                continue
            if path.is_file() and (path.suffix in {'.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_sym','.kicad_dru'} or path.name in {'fp-lib-table','sym-lib-table'}):
                shutil.copyfile(path,dst/path.name)
            elif path.is_dir() and path.name.endswith('.pretty'):
                shutil.copytree(path,dst/path.name)
        target=dst/(base.stem+ext)
        out=dst/'report.json'
        parity=base.with_suffix('.kicad_sch').exists()
        flags=[] if erc else ['--refill-zones']+(['--schematic-parity'] if parity else [])
        cmd=[cli,'sch' if erc else 'pcb',kind,*flags,'--format','json','--severity-all','-o',str(out),str(target)]
        p=subprocess.run(cmd,capture_output=True,timeout=120)
        if p.returncode or not out.exists():
            raise ValueError('KiCad returned '+str(p.returncode)+' '+p.stderr.decode(errors='replace')[:240].replace(temp,'<temp>'))
        data=json.loads(out.read_text(encoding='utf8'))
        ignored=sorted(x['key'] for x in data.get('ignored_checks',[]))
        if erc:
            if not data['sheets']:
                raise ValueError('empty schematic report')
            groups={'ERC':[v for s in data['sheets'] for v in s['violations']]}
        else:
            groups={'DRC':data['violations'],'Copper':data['unconnected_items'],'Parity':data['schematic_parity'] if parity else []}
        report=[]
        for name,items in groups.items():
            if name=='Parity' and not parity:
                report.append((name,'UNVERIFIED',dict(reason='No matching schematic')))
                continue
            failures=sorted(x['type']+' • '+x['description']+' '+', '.join(y['description'] for y in x.get('items',[])) for x in items if x['severity']=='error' or name in ('Copper','Parity'))
            warnings=sorted(x['type']+' • '+x['description'] for x in items if x['severity']!='error' and name not in ('Copper','Parity'))
            missing=name=='Copper' and 'unconnected_items' in ignored
            state='FAIL' if failures else 'UNVERIFIED' if missing or warnings else 'PASS'
            report.append((name,state,dict(errors=failures,warnings=warnings,version=data['kicad_version'],ignored=ignored if name in ('ERC','DRC') else [])))
        return report

"""Board-independent pin stimulus and scan-level checks."""
from bisect import bisect_right
from fractions import Fraction
from vjtag.runner import run
from vjtag.models import Board


def serial(pins, target, fault=''):
    """Ideal UART, independently clocked 8N1 sender and receiver, idle high."""
    tx, rx, xt, xr = [target[k] for k in ('tx','rx','peer_tx','peer_rx')]
    lines = [tx, rx, xt, xr]
    if len(set(lines)) != 4 or any(p not in pins for p in lines):
        raise ValueError('UART requires four populated endpoints')
    spec = dict(pins={p:pins[p] for p in lines}, pulls={p:1 for p in lines})
    board = Board(spec, fault)
    payload = target['bytes']
    if not payload or not all(isinstance(x,int) and 0<=x<=255 for x in payload):
        raise ValueError('UART payload requires bytes')
    period = Fraction(10**9,target['sender_baud'])
    sample = Fraction(10**9,target['receiver_baud'])
    if min(period,sample)<=0:
        raise ValueError('Baud rate must be positive')
    errors, traces = [], []
    for src,dst,values in [(tx,xr,payload),(xt,rx,[v^255 for v in payload])]:
        times, levels = [], []
        for value in values:
            for bit in [0]+[(value>>i)&1 for i in range(8)]+[1]:
                times.append(len(times)*period)
                levels.append(board.resolve({src:bit})[dst])
        times.append(len(times)*period)
        levels.append(board.resolve({src:1})[dst])
        decoded = []
        ready = 0
        for i,t in enumerate(times):
            if t<ready or levels[i] or (i and not levels[i-1]):
                continue
            def get(j):
                return levels[bisect_right(times,t+(2*j+1)*sample/2)-1]
            if get(0):
                continue
            decoded.append(sum(get(j+1)<<j for j in range(8)))
            if not get(9):
                errors.append(f'{src} framing error at {int(t)} ns')
            ready = t+19*sample/2
        traces.append(dict(source=src,sink=dst,sent=values,received=decoded))
        if values!=decoded:
            errors.append(f'{src} → {dst} data mismatch')
    return errors,traces


def two_frames(ref):
    """Duplicate one Atlas transaction with no intervening IR change or reset."""
    lines = run(ref)[1].splitlines()
    start = lines.index('SIR 4 TDI (0);')+1
    end = lines.index('SIR 4 TDI (F);',start)
    frame = lines[start:end]
    if len(frame)!=98 or frame[-1]!='SDR 6 TDI (11);':
        raise ValueError('unsupported SPI frame layout')
    return '\n'.join(lines[:end]+frame+lines[end:])+'\n'


def campaign(spec, ref):
    nets=sorted(set(spec['pins'].values()))
    faults=['open:'+p for p in spec['pins']]
    faults += [k+':'+n for n in nets for k in ('high','low')]
    faults += ['bridge:'+a+':'+b for a,b in zip(nets,nets[1:])]
    stats={}
    for key,seq in [('single',run(ref)[1]),('double',two_frames(ref))]:
        if not run(spec,svf=seq)[0]['passed']:
            raise ValueError('need passing baseline')
        missed=[f for f in faults if run(spec,f,seq)[0]['passed']]
        stats[key]=dict(detected=len(faults)-len(missed),total=len(faults),missed=missed)
    return stats

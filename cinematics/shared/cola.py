#!/usr/bin/env python3
"""Cola central de render. TODO trabajo que use el procesador más de 5 segundos pasa por aquí.

  cola.py rapido  -n nombre -- comando ...    pruebas de hasta 90 s (se cortan a los 120 s)
  cola.py pesado  -n nombre [-p 1] -- comando ...   placas, capas y finales; un trabajo a la vez, menor -p sale antes
  cola.py estado

Hay un turno pesado y dos rápidos; mientras corre un pesado, solo uno rápido. El rápido tiene algo más de prioridad.
Cada trabajo queda anotado en renders/cola.log con duración y memoria."""
import os, sys, time, json, subprocess, signal, resource
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'renders'); C = os.path.join(D, 'cola'); os.makedirs(C, exist_ok=True)
def vivo(p):
    try: os.kill(p, 0); return True
    except OSError: return False
def turnos(t):
    o = []
    for f in sorted(os.listdir(C)):
        if not f.startswith(t + '-'): continue
        try: d = json.load(open(os.path.join(C, f)))
        except Exception: continue
        if vivo(d['pid']): o.append((d['p'], d['t'], f, d))
        else:
            try: os.remove(os.path.join(C, f))
            except OSError: pass
    return sorted(o)
def libre_gb(): return int(next(l for l in open('/proc/meminfo') if l.startswith('MemAvailable')).split()[1]) / 1e6
def main():
    a = sys.argv[1:]
    if not a or a[0] == 'estado':
        for t in ('rapido', 'pesado'):
            for i, (p, q, f, d) in enumerate(turnos(t)): print(t, 'EN CURSO' if d.get('ini') else 'espera', d['n'], f"p{p}", f"{time.time() - (d.get('ini') or q):.0f} s")
        print(f'memoria libre {libre_gb():.1f} GB'); os.system(f'tail -8 {D}/cola.log 2>/dev/null'); return
    t = a[0]; assert t in ('rapido', 'pesado'), __doc__
    k = a.index('--'); o, cmd = a[1:k], a[k + 1:]; n = o[o.index('-n') + 1] if '-n' in o else cmd[-1]; p = float(o[o.index('-p') + 1]) if '-p' in o else 5
    q = time.time(); f = os.path.join(C, f'{t}-{q:.3f}-{os.getpid()}.json'); d = {'pid': os.getpid(), 'p': p, 't': q, 'n': n}
    def pon(): json.dump(d, open(f + '.tmp', 'w')); os.replace(f + '.tmp', f)
    pon(); cod = 1; h = None
    def fin(*_):
        if h and h.poll() is None: os.killpg(h.pid, signal.SIGTERM)
        sys.exit(143)
    signal.signal(signal.SIGPIPE, signal.SIG_DFL) if hasattr(signal, 'SIGPIPE') and a[0] == 'estado' else None; signal.signal(signal.SIGTERM, fin); signal.signal(signal.SIGINT, fin)
    try:
        while True:
            l = turnos(t); act = [x for x in l if x[3].get('ini')]
            esp = [x for x in l if not x[3].get('ini')]; cupo = 2 if t == 'rapido' and not any(x[3].get('ini') for x in turnos('pesado')) else 1
            if len(act) < cupo and esp and esp[0][3]['pid'] == os.getpid() and libre_gb() > (6 if t == 'pesado' else 4):
                d['ini'] = time.time(); pon(); time.sleep(.3)
                if sorted(x[3]['ini'] for x in turnos(t) if x[3].get('ini')).index(d['ini']) < cupo: break
                d.pop('ini'); pon()
            time.sleep(.7)
        if t == 'rapido': cmd = ['timeout', '-k', '5', '120'] + cmd
        h = subprocess.Popen((['nice', '-n', '4'] if t == 'pesado' else []) + cmd, start_new_session=True); cod = h.wait()
        s = time.time() - d['ini']; mb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss // 1024
        open(os.path.join(D, 'cola.log'), 'a').write(f"{time.strftime('%H:%M:%S')} {t} {n} espera {d['ini'] - q:.0f} s, duró {s:.0f} s, {mb} MB, código {cod}\n")
    finally:
        try: os.remove(f)
        except OSError: pass
    sys.exit(cod)
main()

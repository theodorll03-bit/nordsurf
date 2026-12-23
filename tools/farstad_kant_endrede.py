import sys,runpy
sys.argv=['x',sys.argv[1],'--lav','305','--hoy','340']
import io,contextlib
buf=io.StringIO()
with contextlib.redirect_stdout(buf):
    g=runpy.run_path('tools/farstad_kant.py')
rate=g['rate'];bi=g['backtest_inputs'];ROT=g['ROT']
for stamp, files in bi.snapshot_files(ROT/'data'/'backtest'/'inputs'):
    d=bi.read_snapshot(files[0])
    if not d.get('time_axis_verified'): continue
    for t,h in (d['spots'].get('farstadsanden') or {}).items():
        dd=h.get('dir_offshore')
        if dd is None or not (305<=dd<=340) or not h.get('daylight'): continue
        r0=rate(h,'i dag')
        for n in ('tak320','sperre320'):
            r1=rate(h,n)
            if r1['stars']!=r0['stars']: print(n,stamp,t,dd,r0['height_source'],r0['stars'],'->',r1['stars'])

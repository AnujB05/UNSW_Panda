import json
v4=open('v4lib.py').read()
cells=[("markdown",open('c13_00.md').read())]
srcs=[]
for i in range(1,9):
    s=open(f'c13_{i:02d}.py').read()
    if i==1: s=s.replace('__V4__',v4)
    srcs.append(s); cells.append(("code",s))
def mk(t,s): 
    d=dict(cell_type=t,metadata={},source=s.splitlines(True))
    if t=="code": d.update(execution_count=None,outputs=[])
    return d
nb=dict(cells=[mk(t,s) for t,s in cells],metadata={"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python"}},nbformat=4,nbformat_minor=5)
json.dump(nb,open('confirm13.ipynb','w'),indent=1)
runner='''import sys, time, traceback, os
G = globals()
def _run(i, src):
    print(f"\\n######## CELL {i} ########", flush=True); t0=time.time()
    try: exec(compile(src, f"cell{i}", "exec"), G)
    except Exception: traceback.print_exc(); print(f"!!!! CELL {i} FAILED", flush=True); sys.exit(1)
    print(f"-------- cell {i} ok in {time.time()-t0:.0f}s", flush=True)
'''
for i,s in enumerate(srcs,1): runner+=f"_run({i}, {s!r})\n"
runner+='print("ALL CELLS OK", flush=True)\n'
open('run_confirm13.py','w').write(runner)
open('run_confirm13.bat','w').write('@echo off\r\ncd /d "%~dp0"\r\ncall "%USERPROFILE%\\panda_env\\Scripts\\activate.bat"\r\nif not exist results_confirm13 mkdir results_confirm13\r\npython -u run_confirm13.py > results_confirm13\\run.log 2>&1\r\n')
print('built', len(nb['cells']))

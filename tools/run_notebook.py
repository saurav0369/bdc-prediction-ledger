"""Run one of the repository's Kaggle notebooks as a plain script (used by GitHub Actions).

Usage: python tools/run_notebook.py notebooks/09_disjoint_check_R1.ipynb out/
Code cells are run in order in the output folder; the Kaggle working path is replaced by it.
"""
import json, os, sys, runpy
nb_path, out = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(out, exist_ok=True)
nb = json.load(open(nb_path))
cells = [c['source'] if isinstance(c['source'], str) else ''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
code = '\n\n'.join(cells).replace("os.chdir('/kaggle/working')", "pass")
script = os.path.join(out, '_run.py'); open(script, 'w').write(code)
os.chdir(out); runpy.run_path('_run.py', run_name='__main__')

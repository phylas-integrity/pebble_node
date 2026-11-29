import sys, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.orphans import orphans
H = os.path.join(ROOT, 'measurement', 'r3_2')
ex = open(os.path.join(ROOT, 'measurement', 'refs', 'NABIELEK_2018_extract.md'), encoding='utf-8').read()
js = [p for p in glob.glob(os.path.join(H, '*.json'))]
for f in sys.argv[1:]:
    t = open(f, encoding='utf-8').read()
    print(f, 'emdash' if '—' in t else 'no emdash', orphans(t, js, allowed_texts=[ex]))

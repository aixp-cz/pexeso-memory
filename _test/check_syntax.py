"""Vytáhne inline skript z docs/index.html do _test/page_script.js pro `node --check`."""
import os, re
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
html = open(os.path.join(root, 'docs', 'index.html'), encoding='utf-8').read()
scripts = re.findall(r'<script>(.*?)</script>', html, re.S)
open(os.path.join(root, '_test', 'page_script.js'), 'w', encoding='utf-8').write('\n'.join(scripts))
print('skriptů:', len(scripts), 'placeholderů „…“ v textových prvcích:', len(re.findall(r'>…<', html)))

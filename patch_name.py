import io

pairs = [
    ('pyproject.toml', 'name = "candlekit"', 'name = "candlekit-can"'),
    ('pyproject.toml', 'Homepage = "https://github.com/JohnatanLivingston/candlekit"', 'Homepage = "https://github.com/JohnatanLivingston/candlekit"'),
    ('README.md', '# candlekit', '# candlekit-can'),
    ('README.md', 'pip install candlekit', 'pip install candlekit-can'),
]

for path, old, new in pairs:
    s = io.open(path, encoding='utf-8').read()
    if old in s and old != new:
        s = s.replace(old, new, 1)
        io.open(path, 'w', encoding='utf-8').write(s)
        print('patched', path, flush=True)

note = 'The import name is `candlekit`.\n'
s = io.open('README.md', encoding='utf-8').read()
if note not in s:
    s = s.replace('# candlekit-can\n', '# candlekit-can\n\n' + note, 1)
    io.open('README.md', 'w', encoding='utf-8').write(s)
    print('note added', flush=True)

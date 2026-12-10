import re, sys, pathlib

BS = chr(92)  # backslash, avoids escaping issues
root = pathlib.Path(sys.argv[1])
main = (root / 'main.tex').read_text(encoding='utf-8')


def brace(s, i):
    """s[i] is '{'; return the balanced content and the closing index."""
    d = 0
    for j in range(i, len(s)):
        if s[j] == '{':
            d += 1
        elif s[j] == '}':
            d -= 1
            if d == 0:
                return s[i + 1:j], j
    raise ValueError('unbalanced')


def clean(t):
    t = t.replace(BS + 'textbullet{}', '·')
    t = t.replace(BS + '&', '&').replace(BS + '%', '%').replace('--', '–')
    return t.strip()


body = main.split(BS + 'begin{document}')[1]
out = ['# Speaker notes: Observability on AWS', '',
       'Generated from the `' + BS + 'note{}` text in the slide sources. Edit the `.tex` files, then regenerate this file.', '']
n = 0
k = body.index(BS + 'note{')
n += 1
out += [f'## Slide {n}: Title', '', brace(body, k + 5)[0].strip(), '']
for inp in re.findall(r'\\input\{(content/[^}]+)\}', body):
    src = (root / (inp + '.tex')).read_text(encoding='utf-8')
    tokens = sorted([(m.start(), 'sec', m) for m in re.finditer(r'\\section\{', src)] +
                    [(m.start(), 'frame', m) for m in re.finditer(r'\\begin\{frame\}', src)], key=lambda x: x[0])
    for p, kind, m in tokens:
        if kind == 'sec':
            title = brace(src, m.end() - 1)[0]
            n += 1
            out += [f'## Slide {n}: {clean(title)} (section divider)', '',
                    'Introduce this section and connect it with the previous one.', '']
        else:
            fr = src[p:src.index(BS + 'end{frame}', p)]
            t = fr.find(BS + 'frametitle{')
            title = brace(fr, t + 11)[0] if t >= 0 else 'Outline'
            k = fr.find(BS + 'note{')
            note = brace(fr, k + 5)[0].strip() if k >= 0 else ''
            n += 1
            out += [f'## Slide {n}: {clean(title)}', '', note, '']
(root / 'SPEAKER_NOTES.md').write_text('\n'.join(out), encoding='utf-8')
print(n)

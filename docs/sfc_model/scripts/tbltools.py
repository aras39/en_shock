import re
def cell_markup(c):
    rr=re.findall(r'<w:r>(.*?)</w:r>',c,re.S)
    seg=[]
    for q in rr:
        t=''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>',q))
        if not t: continue
        if 'superscript' in q: t='^{'+t+'}'
        elif 'subscript' in q: t='_{'+t+'}'
        seg.append(t)
    return ''.join(seg)
def grid(T):
    rows=re.findall(r'<w:tr[ >].*?</w:tr>',T,re.S)
    return [[cell_markup(c) for c in re.findall(r'<w:tc>.*?</w:tc>',r,re.S)] for r in rows]

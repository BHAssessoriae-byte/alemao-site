#!/usr/bin/env python3
"""Fotos em vários ângulos (giro) · Alemão Afiação.
Lê as fotos originais (PNG com fundo transparente, nomes alemao-NNNN-cor.png), corrige o laranja que saiu
avermelhado e grava WebP leves em public/catalogo/img/ang/<produto>/<cor>-<n>.webp, conforme tools/fotos-angulos.json.
Uso: python3 tools/fotos-angulos.py <pasta-com-os-png>
"""
import json, sys, os, glob, hashlib
import numpy as np, cv2
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALVO = 10.0      # tom do laranja da marca (OpenCV, 0-180)
LIMITE = 9.0     # abaixo disso a foto está avermelhada
LADO = 900       # tamanho máximo (px)

def tom_mediano(bgr, a):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV); h, s, v = hsv[..., 0].astype(int), hsv[..., 1], hsv[..., 2]
    m = (a > 200) & (s > 150) & (v > 120) & ((h <= 25) | (h >= 170))
    hh = np.where(h >= 170, h - 180, h)[m]
    return float(np.median(hh)) if hh.size > 500 else None

def corrige_laranja(bgr, a):
    med = tom_mediano(bgr, a)
    if med is None or med >= LIMITE: return bgr, med, 0.0
    desloc = ALVO - med
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s = hsv[..., 0], hsv[..., 1]
    hc = np.where(h >= 160, h - 180, h)                  # vermelho perto de 180 vira negativo
    perto = np.clip(1 - np.abs(hc - med) / 6.0, 0, 1)    # só o tom da pintura avermelhada (o rebolo, de outro tom, fica)
    peso = np.clip((s - 160) / 50.0, 0, 1) * perto       # e só cor bem saturada (preto, cinza e branco não mudam)
    hn = hc + desloc * peso
    hsv[..., 0] = np.mod(hn, 180)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR), med, desloc

def junta(pngs, cor, horizontal=None):
    """Foto combinada ("1611+1616"): as peças lado a lado ou uma sobre a outra (o que ficar mais quadrado)."""
    partes = []; fatores = []
    for png in pngs:
        fator = 1.0
        if isinstance(png, tuple): png, fator = png
        fatores.append(fator)
        im = cv2.imread(png, cv2.IMREAD_UNCHANGED)
        if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
        bgr, a = im[..., :3], im[..., 3]
        if cor == 'laranja': bgr = corrige_laranja(bgr, a)[0]
        img = Image.fromarray(cv2.cvtColor(np.dstack([bgr, a]), cv2.COLOR_BGRA2RGBA))
        bbox = img.getchannel('A').point(lambda x: 255 if x > 8 else 0).getbbox()
        partes.append(img.crop(bbox) if bbox else img)
    def monta(horiz):
        if horiz:
            h = max(p.height for p in partes)
            ps = [p.resize((round(p.width * h * f / p.height), round(h * f)), Image.LANCZOS) for p, f in zip(partes, fatores)]
            gap = round(h * 0.06); W = sum(p.width for p in ps) + gap * (len(ps) - 1); c = Image.new('RGBA', (W, h), (0, 0, 0, 0)); x = 0
            for p in ps: c.paste(p, (x, h - p.height), p); x += p.width + gap   # todas apoiadas na mesma linha do chão
        else:
            w = max(p.width for p in partes); ps = [p.resize((w, round(p.height * w / p.width)), Image.LANCZOS) for p in partes]
            gap = round(w * 0.05); H = sum(p.height for p in ps) + gap * (len(ps) - 1); c = Image.new('RGBA', (w, H), (0, 0, 0, 0)); y = 0
            for p in ps: c.paste(p, (0, y), p); y += p.height + gap
        return c
    if horizontal is not None: return monta(horizontal)
    op = [monta(True), monta(False)]
    return min(op, key=lambda c: abs(np.log(c.width / c.height)))

KIT_FOTO = '1611'   # mancal com o kit completo: correia, polia, parafusos e saquinho (as peças soltas são recortadas daqui)
_kit = {}
def pecas_do_kit(origem):
    """Recorta da foto 1611 as peças soltas (tudo que não é o mancal) e guarda a posição delas em relação ao mancal."""
    if origem in _kit: return _kit[origem]
    png = (glob.glob(os.path.join(origem, f'alemao-{KIT_FOTO}-laranja.png')) or glob.glob(os.path.join(origem, f'alemao-{KIT_FOTO}-*.png')))[0]
    im = cv2.imread(png, cv2.IMREAD_UNCHANGED); a = im[..., 3]
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 20).astype(np.uint8), 8)
    ordem = sorted(range(1, n), key=lambda i: -st[i, 4])
    mx, my, mw, mh, _ = st[ordem[0]]                       # a maior parte é o mancal
    rgba = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA))
    pecas = []
    for i in ordem[1:]:
        x, y, w, h, area = st[i]
        if area < 2000: continue
        masc = Image.fromarray(((lab == i) * 255).astype(np.uint8))
        pedaco = Image.new('RGBA', rgba.size, (0, 0, 0, 0)); pedaco.paste(rgba, (0, 0), masc)
        pedaco = pedaco.crop((x, y, x + w, y + h))
        centro = x + w / 2
        lado = 'esq' if centro < mx + mw / 2 else 'dir'
        ref = mx if lado == 'esq' else mx + mw              # preso à borda esquerda ou direita do mancal
        pecas.append(dict(img=pedaco, lado=lado, dx=(x - ref) / mh, dy=(y + h - (my + mh)) / mh, w=w / mh, h=h / mh))
    _kit[origem] = pecas
    return pecas

def faixa_do_kit(origem):
    """As peças soltas da 1611 numa faixa só, na mesma arrumação da foto original (polia e parafusos à esquerda, saquinho e correia à direita)."""
    pecas = pecas_do_kit(origem)
    # posições originais (em unidades da altura do mancal); o mancal da 1611 tem largura ~1,69 alturas
    larg_mancal = 892 / 527
    caixas = []
    for p in pecas:
        x = p['dx'] if p['lado'] == 'esq' else larg_mancal + p['dx']
        caixas.append((p, x, p['dy'] - p['h']))
    x0 = min(x for _, x, _ in caixas); x1 = max(x + p['w'] for p, x, _ in caixas)
    y0 = min(y for _, _, y in caixas); y1 = max(y + p['h'] for p, _, y in caixas)
    esc = 600 / (x1 - x0)
    tela = Image.new('RGBA', (600, max(1, round((y1 - y0) * esc))), (0, 0, 0, 0))
    for p, x, y in caixas:
        w, h = max(1, round(p['w'] * esc)), max(1, round(p['h'] * esc))
        im = p['img'].resize((w, h), Image.LANCZOS); tela.paste(im, (round((x - x0) * esc), round((y - y0) * esc)), im)
    return tela

def com_kit(img, origem, altura_mancal=None):
    """Põe as peças do kit embaixo do mancal, sem encostar nele, no tamanho proporcional real:
    a escala vem da altura do mancal (na foto 1611 as peças estão na mesma foto do mancal, então a proporção é a verdadeira)."""
    pecas = pecas_do_kit(origem)
    mh = altura_mancal or img.height                         # altura de UM mancal nesta foto
    larg_mancal = 892 / 527                                  # largura do mancal da 1611 em alturas (para a arrumação original)
    caixas = []
    for p in pecas:
        x = p['dx'] if p['lado'] == 'esq' else larg_mancal + p['dx']
        caixas.append((p, x * mh, (p['dy'] - p['h']) * mh, max(1, round(p['w'] * mh)), max(1, round(p['h'] * mh))))
    x0 = min(c[1] for c in caixas); x1 = max(c[1] + c[3] for c in caixas)
    y0 = min(c[2] for c in caixas); y1 = max(c[2] + c[4] for c in caixas)
    fw, fh = round(x1 - x0), round(y1 - y0)
    faixa = Image.new('RGBA', (fw, fh), (0, 0, 0, 0))
    for p, x, y, w, h in caixas:
        im = p['img'].resize((w, h), Image.LANCZOS); faixa.paste(im, (round(x - x0), round(y - y0)), im)
    vao = round(mh * 0.04)                                   # espaço entre o mancal e as peças (não ficam por cima)
    W = max(img.width, fw); H = img.height + vao + fh
    tela = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    tela.paste(img, ((W - img.width) // 2, 0), img)
    tela.paste(faixa, ((W - fw) // 2, img.height + vao), faixa)
    return tela

def embaixo(img, peca, fator):
    """"A/B%85": a peça B deitada embaixo da máquina A, sem encostar.
    A largura de B é fator × altura de A (TF2: 0,85, medido na foto do conjunto feita pelo Bruno, onde os dois estão na mesma foto)."""
    w = round(img.height * fator); peca = peca.resize((w, round(peca.height * w / peca.width)), Image.LANCZOS)
    vao = round(img.height * 0.04)
    W = max(img.width, peca.width); H = img.height + vao + peca.height
    tela = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    tela.paste(img, ((W - img.width) // 2, 0), img)
    tela.paste(peca, ((W - peca.width) // 2, img.height + vao), peca)
    return tela

def recorta(png, cor):
    im = cv2.imread(png, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    bgr, a = im[..., :3], im[..., 3]
    if cor == 'laranja': bgr = corrige_laranja(bgr, a)[0]
    img = Image.fromarray(cv2.cvtColor(np.dstack([bgr, a]), cv2.COLOR_BGRA2RGBA))
    bbox = img.getchannel('A').point(lambda x: 255 if x > 8 else 0).getbbox()
    return img.crop(bbox) if bbox else img

def salva_quadrado(img, destino):
    w, h = img.size; lado = int(max(w, h) * 1.08)
    q = Image.new('RGBA', (lado, lado), (0, 0, 0, 0)); q.paste(img, ((lado - w) // 2, (lado - h) // 2), img)
    q.thumbnail((LADO, LADO), Image.LANCZOS)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    q.save(destino, 'WEBP', quality=80, method=4)

def processa(png, destino, cor):
    if isinstance(png, list):
        img = junta(png, cor)
        w, h = img.size; lado = int(max(w, h) * 1.08)
        q = Image.new('RGBA', (lado, lado), (0, 0, 0, 0)); q.paste(img, ((lado - w) // 2, (lado - h) // 2)); img = q
        img.thumbnail((LADO, LADO), Image.LANCZOS)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        img.save(destino, 'WEBP', quality=80, method=4)
        return ' (foto combinada)'
    im = cv2.imread(png, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    bgr, a = im[..., :3], im[..., 3]
    info = ''
    if cor == 'laranja':
        bgr, med, d = corrige_laranja(bgr, a)
        if d: info = f' (laranja corrigido {med:.0f}→{ALVO:.0f})'
    rgba = cv2.cvtColor(np.dstack([bgr, a]), cv2.COLOR_BGRA2RGBA)
    img = Image.fromarray(rgba)
    bbox = img.getchannel('A').point(lambda x: 255 if x > 8 else 0).getbbox()
    if bbox:  # recorta a sobra e deixa a peça centralizada num quadrado com margem
        img = img.crop(bbox); w, h = img.size; lado = int(max(w, h) * 1.08)
        q = Image.new('RGBA', (lado, lado), (0, 0, 0, 0)); q.paste(img, ((lado - w) // 2, (lado - h) // 2)); img = q
    img.thumbnail((LADO, LADO), Image.LANCZOS)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    img.save(destino, 'WEBP', quality=80, method=4)
    return info

def atualiza_dados(cfg):
    """Grava giro.json (lista do visualizador) e põe a 1ª foto de cada cor como foto principal no produtos.json."""
    giro = {}
    def foto(pid, cor, i):
        a = glob.glob(os.path.join(RAIZ, 'public', 'catalogo', 'img', 'ang', pid, f'{cor}-{i}-*.webp'))
        return f'img/ang/{pid}/{os.path.basename(a[0])}' if a else None
    for pid, cores in cfg['produtos'].items():
        giro[pid] = {}
        for cor, nums in cores.items():
            urls = [f'/catalogo/{r}' for r in (foto(pid, cor, i) for i in range(1, len(nums) + 1)) if r]
            if urls: giro[pid][cor] = urls
    with open(os.path.join(RAIZ, 'public', 'catalogo', 'img', 'ang', 'giro.json'), 'w', encoding='utf8') as f:
        json.dump(giro, f, ensure_ascii=False, separators=(',', ':'))
    pj = os.path.join(RAIZ, 'public', 'catalogo', 'produtos.json')
    D = json.load(open(pj, encoding='utf8'))
    for p in D['produtos']:
        g = cfg['produtos'].get(p['id'])
        if not g: continue
        p['giro'] = True
        if p.get('cores'):
            for c in p['cores']:
                k = c['nome'].lower()
                if k in g and foto(p['id'], k, 1): c['img'] = foto(p['id'], k, 1)
            p['imgs'] = [c['img'] for c in p['cores']]
        else:
            k = next(iter(g))
            p['imgs'] = [r for r in (foto(p['id'], k, i) for i in range(1, len(g[k]) + 1)) if r][:2]
    with open(pj, 'w', encoding='utf8') as f:
        json.dump(D, f, ensure_ascii=False, indent=1); f.write('\n')
    print('giro.json e produtos.json atualizados:', ', '.join(giro))

def main():
    cfg = json.load(open(os.path.join(RAIZ, 'tools', 'fotos-angulos.json'), encoding='utf8'))
    if sys.argv[1] == '--so-dados': return atualiza_dados(cfg)
    origem = sys.argv[1]
    for pid, cores in cfg['produtos'].items():
        for cor, nums in cores.items():
            for i, n in enumerate(nums, 1):
                acha = lambda k: (glob.glob(os.path.join(origem, f'alemao-{k}-{cor}.png')) or sorted(glob.glob(os.path.join(origem, f'alemao-{k}-*.png'))) or [None])[0]
                if '/' in n:                                             # "1702/1706%85" = máquina com o acessório embaixo
                    a, b = n.split('/'); fb = int(b.split('%')[1]) / 100 if '%' in b else 0.85
                    fa, fb_png = acha(a), acha(b.split('%')[0])
                    if None in (fa, fb_png): print('FALTA', pid, cor, n); continue
                    pasta = os.path.join(RAIZ, 'public', 'catalogo', 'img', 'ang', pid)
                    for velho in glob.glob(os.path.join(pasta, f'{cor}-{i}-*.webp')): os.remove(velho)
                    tmp = os.path.join(pasta, f'{cor}-{i}.tmp.webp')
                    salva_quadrado(embaixo(recorta(fa, cor), recorta(fb_png, cor), fb), tmp)
                    h = hashlib.md5(open(tmp, 'rb').read()).hexdigest()[:8]
                    dest = os.path.join(pasta, f'{cor}-{i}-{h}.webp'); os.replace(tmp, dest)
                    print(f'{pid}/{cor}-{i}.webp ← {n} (com o acessório) {os.path.getsize(dest)//1024} KB', flush=True); continue
                kit = n.endswith('*kit')                         # "1604*kit" = foto do mancal + peças soltas do kit (correia, polia, parafusos, saquinho)
                partes = n.replace('*kit', '').split('+')                 # "1611+1616" = duas peças na mesma foto
                fontes = [acha(k.split('%')[0]) for k in partes]
                fat = [int(k.split('%')[1]) / 100 if '%' in k else 1.0 for k in partes]
                if None in fontes: print('FALTA', pid, cor, n); continue
                pasta = os.path.join(RAIZ, 'public', 'catalogo', 'img', 'ang', pid)
                for velho in glob.glob(os.path.join(pasta, f'{cor}-{i}-*.webp')) + glob.glob(os.path.join(pasta, f'{cor}-{i}.webp')): os.remove(velho)
                tmp = os.path.join(pasta, f'{cor}-{i}.tmp.webp')
                if kit:
                    if None in fontes: print('FALTA', pid, cor, n); continue
                    base = junta(fontes, cor, horizontal=True) if len(fontes) > 1 else recorta(fontes[0], cor)
                    salva_quadrado(com_kit(base, origem), tmp); info = ' (com as peças do kit)'
                else:
                    info = processa([(f, x) for f, x in zip(fontes, fat)] if len(fontes) > 1 else fontes[0], tmp, cor)
                # o nome leva a "impressão digital" da foto: foto nova = endereço novo (o navegador não mostra a antiga do cache)
                h = hashlib.md5(open(tmp, 'rb').read()).hexdigest()[:8]
                dest = os.path.join(pasta, f'{cor}-{i}-{h}.webp'); os.replace(tmp, dest)
                print(f'{pid}/{cor}-{i}.webp ← {n}{info} {os.path.getsize(dest)//1024} KB', flush=True)
    atualiza_dados(cfg)

if __name__ == '__main__':
    main()

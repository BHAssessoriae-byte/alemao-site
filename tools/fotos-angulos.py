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

def junta(pngs, cor):
    """Foto combinada ("1611+1616"): as peças lado a lado ou uma sobre a outra (o que ficar mais quadrado)."""
    partes = []
    for png in pngs:
        im = cv2.imread(png, cv2.IMREAD_UNCHANGED)
        if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
        bgr, a = im[..., :3], im[..., 3]
        if cor == 'laranja': bgr = corrige_laranja(bgr, a)[0]
        img = Image.fromarray(cv2.cvtColor(np.dstack([bgr, a]), cv2.COLOR_BGRA2RGBA))
        bbox = img.getchannel('A').point(lambda x: 255 if x > 8 else 0).getbbox()
        partes.append(img.crop(bbox) if bbox else img)
    def monta(horiz):
        if horiz:
            h = max(p.height for p in partes); ps = [p.resize((round(p.width * h / p.height), h), Image.LANCZOS) for p in partes]
            gap = round(h * 0.06); W = sum(p.width for p in ps) + gap * (len(ps) - 1); c = Image.new('RGBA', (W, h), (0, 0, 0, 0)); x = 0
            for p in ps: c.paste(p, (x, 0), p); x += p.width + gap
        else:
            w = max(p.width for p in partes); ps = [p.resize((w, round(p.height * w / p.width)), Image.LANCZOS) for p in partes]
            gap = round(w * 0.05); H = sum(p.height for p in ps) + gap * (len(ps) - 1); c = Image.new('RGBA', (w, H), (0, 0, 0, 0)); y = 0
            for p in ps: c.paste(p, (0, y), p); y += p.height + gap
        return c
    op = [monta(True), monta(False)]
    return min(op, key=lambda c: abs(np.log(c.width / c.height)))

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
                fontes = [acha(k) for k in n.split('+')]          # "1611+1616" = duas peças na mesma foto
                if None in fontes: print('FALTA', pid, cor, n); continue
                pasta = os.path.join(RAIZ, 'public', 'catalogo', 'img', 'ang', pid)
                for velho in glob.glob(os.path.join(pasta, f'{cor}-{i}-*.webp')) + glob.glob(os.path.join(pasta, f'{cor}-{i}.webp')): os.remove(velho)
                tmp = os.path.join(pasta, f'{cor}-{i}.tmp.webp')
                info = processa(fontes if len(fontes) > 1 else fontes[0], tmp, cor)
                # o nome leva a "impressão digital" da foto: foto nova = endereço novo (o navegador não mostra a antiga do cache)
                h = hashlib.md5(open(tmp, 'rb').read()).hexdigest()[:8]
                dest = os.path.join(pasta, f'{cor}-{i}-{h}.webp'); os.replace(tmp, dest)
                print(f'{pid}/{cor}-{i}.webp ← {n}{info} {os.path.getsize(dest)//1024} KB', flush=True)
    atualiza_dados(cfg)

if __name__ == '__main__':
    main()

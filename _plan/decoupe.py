# -*- coding: utf-8 -*-
"""Sort les hachures des murs du plan dans un fichier à part.

    python3 _plan/decoupe.py          (depuis la racine du site)

Les ~1 000 traits de hachure pèsent les deux tiers du HTML de la page d'accueil.
Ce script les déplace dans photos/plan-hachures.svg, que le plan affiche par une
balise <image> : la page est plus légère, et le fichier est mis en cache.
Le reste du plan (murs, textes, zones cliquables) reste dans index.html.

gen.py l'appelle tout seul ; on peut aussi le lancer sur index.html directement.
"""
import os, re, sys

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.join(ICI, '..')
FICHIER = 'photos/plan-hachures.svg'

CLIP = re.compile(r'\s*<clipPath id="murs"[^>]*>.*?</clipPath>', re.S)
GROUPE = re.compile(r'<g clip-path="url\(#murs\)">.*?</g>', re.S)
VB = re.compile(r'viewBox="0 0 (\d+) (\d+)"')

def decouper(svg):
    """Renvoie (svg allégé, svg des hachures). Sans hachures : (svg, None)."""
    g = GROUPE.search(svg)
    if not g:
        return svg, None
    clip = CLIP.search(svg).group(0).strip()
    w, h = VB.search(svg).groups()
    hachures = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
                f'width="{w}" height="{h}">\n<defs>{clip}</defs>\n{g.group(0)}\n</svg>\n')
    image = (f'<image href="/{FICHIER}" x="0" y="0" width="{w}" height="{h}" '
             f'preserveAspectRatio="none"/>')
    leger = svg[:g.start()] + image + svg[g.end():]
    leger = CLIP.sub('', leger, count=1)
    return leger, hachures

if __name__ == '__main__':
    page = os.path.join(RACINE, 'index.html')
    html = open(page, encoding='utf-8').read()
    m = re.search(r'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 \d+ \d+" role="img".*?</svg>', html, re.S)
    leger, hachures = decouper(m.group(0))
    if hachures is None:
        sys.exit('Plan déjà découpé : rien à faire.')
    open(os.path.join(RACINE, FICHIER), 'w', encoding='utf-8').write(hachures)
    open(page, 'w', encoding='utf-8').write(html[:m.start()] + leger + html[m.end():])
    print(f'{FICHIER} : {len(hachures)} octets ; index.html : {len(html)} → '
          f'{len(html) - len(m.group(0)) + len(leger)} octets')

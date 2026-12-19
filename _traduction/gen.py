# -*- coding: utf-8 -*-
"""Fabrique la version anglaise du site : /en/index.html.

    cd _traduction && python3 gen.py

Le français reste la page de référence (index.html, écrite à la main).
Ce script lit en.py — un dictionnaire dont chaque clé est une phrase
française EXACTE de index.html — et écrit en/index.html, une vraie page
anglaise que Google peut lire et indexer (balises hreflang de part et
d'autre). Relancez-le après chaque modification de index.html.

Il remplace aussi, dans index.html, le bloc entre TRADUCTION:DEBUT et
TRADUCTION:FIN par un petit script qui renvoie les anciennes adresses
anglaises (?lang=en, #en) vers /en/.

En fin de course, il liste les phrases françaises que le dictionnaire ne
connaît pas encore : ajoutez-les dans en.py puis relancez.
"""
import html, json, os, re, sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from en import EN, META, UI, LD

RACINE = os.path.join(ICI, '..')
# LPV_PAGE / LPV_SORTIE : pour fabriquer une autre paire de pages (un aperçu, par exemple)
PAGE = os.environ.get('LPV_PAGE') or os.path.join(RACINE, 'index.html')
SORTIE = os.environ.get('LPV_SORTIE') or os.path.join(RACINE, 'en', 'index.html')
SITE = 'https://lapetitevague85.com'

DEBUT = '<!-- TRADUCTION:DEBUT — bloc produit par _traduction/gen.py, ne pas modifier à la main -->'
FIN = '<!-- TRADUCTION:FIN -->'

# Noms propres et libellés déjà en anglais : rien à traduire.
NOMS = {'English', 'Read this page in English', 'La petite', 'la petite vague', 'vague',
        'La petite vague — 55 m²', 'Saint-Hilaire-de-Riez', 'Saint-Gilles-Croix-de-Vie',
        '85270 Saint-Hilaire-de-Riez', '223 bis rue Georges Clemenceau', 'haloconcierge.fr',
        '© Google', '— © Google', '46.7046, -1.9509 ·', '55 m²', '110 m²', '15 min'}

TITRE_EN = 'Holiday rental for two in Saint-Hilaire-de-Riez (Vendée) | La petite vague'

RENVOI = f'''{DEBUT}
<script>
/* La version anglaise est une vraie page : /en/. Les anciens liens
   (?lang=en ou #en) y sont renvoyés. Pour régénérer : cd _traduction && python3 gen.py */
(function(){{
  try {{
    var p = new URLSearchParams(location.search).get('lang');
    if (p === 'en' || location.hash === '#en')
      location.replace('/en/' + (location.hash === '#en' ? '' : location.hash));
  }} catch (e) {{}}
}})();
</script>
{FIN}'''


def clef(v):
    return re.sub(r'\s+', ' ', v or '').strip()


def traduire_texte(brut, manquants):
    k = clef(html.unescape(brut))
    if not k:
        return brut
    if k in EN:
        avant = re.match(r'^\s*', brut).group(0)
        apres = re.search(r'\s*$', brut).group(0)
        return avant + html.escape(EN[k], quote=False) + apres
    if len(k) > 3 and k not in NOMS and not re.fullmatch(r'[\d\s.,:°+/×–—-]+', k):
        manquants.add(k)
    return brut


def traduire_balise(balise, manquants):
    def attr(m):
        v = html.unescape(m.group(3))
        k = clef(v)
        if k in EN:
            return m.group(1) + m.group(2) + '="' + html.escape(EN[k], quote=True) + '"'
        if len(k) > 3 and k not in NOMS:
            manquants.add(k)
        return m.group(0)
    balise = re.sub(r'(\s)(alt|aria-label|title)="([^"]*)"', attr, balise)
    # chemins relatifs des photos et vidéos : la page vit un dossier plus bas
    balise = re.sub(r'(\s(?:src|data-src|poster|href|srcset)=")(photos|media)/', r'\1/\2/', balise)
    balise = re.sub(r'(,\s*)(photos|media)/', r'\1/\2/', balise)  # srcset multiples
    return balise


def traduire_corps(s, manquants):
    morceaux = re.split(r'(<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)', s, flags=re.S)
    sortie = []
    for i, m in enumerate(morceaux):
        if i % 2 == 0:
            sortie.append(traduire_texte(m, manquants))
        elif m.startswith('<!--') or m.startswith('<style'):
            sortie.append(m)
        elif m.startswith('<script'):
            # libellé posé par la visionneuse photo
            sortie.append(m.replace("'Agrandir : '", "'" + UI['agrandir'] + "'"))
        else:
            sortie.append(traduire_balise(m, manquants))
    return ''.join(sortie)


FAQ_DEBUT = '<!-- FAQ-LD:DEBUT — bloc produit par _traduction/gen.py à partir de la FAQ de la page, ne pas modifier à la main -->'
FAQ_FIN = '<!-- FAQ-LD:FIN -->'


def texte_brut(fragment):
    # un lien dans une réponse laisse un blanc avant le point qui le suit : on le retire
    return re.sub(r' ([.,)])', r'\1', clef(html.unescape(re.sub(r'<[^>]+>', ' ', fragment))))


def faq_ld(page, langue):
    """FAQPage JSON-LD tiré des <details> de la section .faq : les moteurs et
    les assistants IA lisent les questions-réponses telles qu'elles sont affichées."""
    bloc = re.search(r'<div class="faq"[^>]*>(.*?)</div>\s*</div>\s*</section>', page, flags=re.S)
    zone = bloc.group(1) if bloc else page
    questions = []
    for q, r in re.findall(r'<summary>(.*?)</summary>\s*<div class="reponse">(.*?)</details>', zone, flags=re.S):
        questions.append({'@type': 'Question', 'name': texte_brut(q),
                          'acceptedAnswer': {'@type': 'Answer', 'text': texte_brut(r)}})
    donnees = {'@context': 'https://schema.org', '@type': 'FAQPage', 'inLanguage': langue,
               'about': {'@id': SITE + '/#logement'}, 'mainEntity': questions}
    return (FAQ_DEBUT + '\n<script type="application/ld+json">\n'
            + json.dumps(donnees, ensure_ascii=False, indent=2) + '\n</script>\n' + FAQ_FIN), len(questions)


def poser_faq(page, bloc):
    if FAQ_DEBUT in page:
        return re.sub(re.escape(FAQ_DEBUT) + r'.*?' + re.escape(FAQ_FIN), lambda _: bloc, page, flags=re.S)
    return page.replace('</head>', bloc + '\n</head>', 1)


def traduire_ld(tete):
    """Traduit les valeurs du JSON-LD VacationRental (description, équipements…)."""
    def un_bloc(m):
        try:
            d = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        if d.get('@type') != 'VacationRental':
            return m.group(0)
        def parcourir(v):
            if isinstance(v, dict):
                return {k: parcourir(x) for k, x in v.items()}
            if isinstance(v, list):
                return [parcourir(x) for x in v]
            if isinstance(v, str) and v in LD:
                return LD[v]
            return v
        d = parcourir(d)
        d['url'] = SITE + '/en/'
        return m.group(1) + json.dumps(d, ensure_ascii=False, indent=2) + m.group(3)
    return re.sub(r'(<script type="application/ld\+json">\n)(.*?)(\n</script>)', un_bloc, tete, flags=re.S)


def meta(s, sel, valeur):
    motif = r'(<meta ' + sel + r' content=")[^"]*(")'
    return re.sub(motif, lambda m: m.group(1) + html.escape(valeur, quote=True) + m.group(2), s, count=1)


# 1. Page française : renvoi des anciennes adresses anglaises
fr = open(PAGE, encoding='utf-8').read()
if DEBUT in fr:
    fr = re.sub(re.escape(DEBUT) + r'.*?' + re.escape(FIN), lambda _: RENVOI, fr, flags=re.S)
else:
    fr = fr.replace('\n</body>', '\n' + RENVOI + '\n</body>', 1)
bloc_fr, n_fr = faq_ld(fr, 'fr')
fr = poser_faq(fr, bloc_fr)
open(PAGE, 'w', encoding='utf-8').write(fr)

# 2. Page anglaise
fin_tete = fr.index('</head>')
tete, corps = fr[:fin_tete], fr[fin_tete:]
corps = re.sub(re.escape(RENVOI), '', corps)
manquants = set()
corps = traduire_corps(corps, manquants)

# lien de langue : vers le français
corps = corps.replace(
    '<a class="langue" href="/en/" hreflang="en" lang="en" aria-label="Read this page in English" title="English">',
    '<a class="langue" href="/" hreflang="fr" lang="fr" aria-label="Lire cette page en français" title="Français">')
# ancres internes : rester sur la page anglaise
corps = corps.replace('href="/#', 'href="#')

tete = tete.replace('<html lang="fr">', '<html lang="en">', 1)
tete = re.sub(r'<title>.*?</title>', '<title>' + html.escape(TITRE_EN, quote=False) + '</title>', tete, count=1)
tete = meta(tete, 'name="description"', META['description'])
tete = meta(tete, 'property="og:title"', META['og_titre'])
tete = meta(tete, 'property="og:description"', META['og_description'])
tete = meta(tete, 'name="twitter:title"', META['og_titre'])
tete = meta(tete, 'name="twitter:description"', META['og_description'])
tete = meta(tete, 'property="og:url"', SITE + '/en/')
tete = re.sub(r'<meta property="og:locale" content="fr_FR">',
              '<meta property="og:locale" content="en_GB">\n<meta property="og:locale:alternate" content="fr_FR">', tete)
alt = re.search(r'<meta property="og:image:alt" content="([^"]*)"', tete)
if alt and clef(html.unescape(alt.group(1))) in EN:
    tete = meta(tete, 'property="og:image:alt"', EN[clef(html.unescape(alt.group(1)))])
tete = tete.replace('<link rel="canonical" href="https://lapetitevague85.com/">',
                    '<link rel="canonical" href="https://lapetitevague85.com/en/">')
tete = tete.replace('<meta charset="utf-8">',
                    '<meta charset="utf-8">\n<script>window.LPV_LANGUE = \'en\';</script>', 1)

tete = traduire_ld(tete)
bloc_en, n_en = faq_ld(corps, 'en')
en = poser_faq(tete + corps, bloc_en)
en = en.replace('<html lang="en">', '<html lang="en">\n<!-- Page produite par _traduction/gen.py à partir de index.html : ne pas modifier à la main. -->', 1)
os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
open(SORTIE, 'w', encoding='utf-8').write(en)

print('FAQ balisée :', n_fr, 'questions (fr),', n_en, '(en)')
print('en/index.html écrite :', round(len(en) / 1024), 'Ko,', len(EN), 'phrases au dictionnaire')
if manquants:
    print(len(manquants), 'phrase(s) française(s) sans traduction :')
    for k in sorted(manquants):
        print('  -', k)

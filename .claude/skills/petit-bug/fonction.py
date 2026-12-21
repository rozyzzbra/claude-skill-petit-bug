#!/usr/bin/env python3
"""Affiche une seule fonction d'un gros fichier, pour ne pas le lire en entier.

  fonction.py <fichier|dossier> <nom>    affiche la fonction
  fonction.py <fichier>:<ligne>          affiche la fonction autour de la ligne
  fonction.py --plan <fichier> [mot]     liste les fonctions (nom contenant le mot)
  option : --max N                       lignes affichees au plus (200 par defaut)
"""
import ast
import bisect
import os
import re
import sys

ACCOLADES = {'.java', '.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx', '.as', '.cs', '.php',
             '.go', '.rs', '.kt', '.c', '.h', '.cc', '.cpp', '.hpp'}
LANGAGES = ACCOLADES | {'.py', '.lua'}
JS = {'.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx', '.as'}
IGNORES = {'.git', '.svn', '.idea', '.vscode', 'node_modules', 'target', 'build', 'dist',
           'out', 'bin', 'obj', 'vendor', '__pycache__', '.venv', 'venv'}
MOTS = {'if', 'else', 'while', 'for', 'foreach', 'switch', 'catch', 'return', 'new', 'do', 'try',
        'synchronized', 'function', 'func', 'fn', 'fun',
        'elseif', 'super', 'this', 'sizeof', 'typeof', 'await', 'throw', 'case'}
MOTS_EXT = {'.cs': {'using', 'lock', 'fixed'}, '.kt': {'when'}, '.php': {'match'}}
MAX_PLAN = 150


def lire(chemin):
    with open(chemin, 'rb') as f:
        brut = f.read()
    try:
        return brut.decode('utf-8-sig')
    except UnicodeDecodeError:
        return brut.decode('latin-1')


def masquer(t, ext):
    """Remplace chaines et commentaires par des espaces, sans changer les positions."""
    motifs = []
    if ext == '.lua':
        motifs += [r'--\[(?P<c>=*)\[.*?\](?P=c)\]', r'--[^\n]*', r'\[(?P<s>=*)\[.*?\](?P=s)\]']
    elif ext == '.py':
        motifs += [r'""".*?"""', r"'''.*?'''", r'#[^\n]*']
    else:
        motifs += [r'/\*.*?\*/', r'//[^\n]*']
        if ext == '.php':
            motifs += [r'#(?!\[)[^\n]*']
        if ext in ('.java', '.cs', '.kt'):
            motifs += [r'""".*?"""']
        if ext == '.cs':
            motifs += [r'\$?@\$?"(?:[^"]|"")*"']
        if ext in JS:
            motifs += [r'(?<=[(,=:\[!&|?{};])[ \t]*/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/']
        if ext in JS or ext == '.go':
            motifs += [r'`(?:\\.|[^`\\])*`']
    if ext in ('.php', '.rs'):
        motifs += [r'"(?:\\.|[^"\\])*"']
    else:
        motifs += [r'"(?:\\.|[^"\\\n])*"']
    if ext == '.php':
        motifs += [r"'(?:\\.|[^'\\])*'"]
    elif ext == '.rs':
        motifs += [r"'(?:\\[^\n]{1,8}?|[^'\\\n])'"]
    else:
        motifs += [r"'(?:\\.|[^'\\\n])*'"]
    return re.sub('|'.join(motifs), lambda m: re.sub(r'[^\n]', ' ', m.group()), t, flags=re.S)


def fermer(t, i, ouvre, ferme):
    """Position du signe fermant celui place en i, ou -1."""
    n = 0
    for m in re.compile('[' + re.escape(ouvre + ferme) + ']').finditer(t, i):
        n += 1 if m.group() == ouvre else -1
        if n == 0:
            return m.start()
    return -1


# Entre la parenthese fermante et l'accolade : type de retour, throws, const, =>...
SUITE = re.compile(r'\s*(?:=>\s*|(?:throws|where|const|override|noexcept|final)\b[^;{}=]*'
                   r'|(?:->|:)[^;{}=]*(?:=>\s*)?|[\w*\[\]., ()]*)?\{')
NOM = re.compile(r'([A-Za-z_$][\w$]*)\s*(?:<[^<>;(){}]*>\s*)?\(')
AFFECTE = re.compile(r'([A-Za-z_$][\w$]*)\s*[=:]\s*(?:async\s+)?'
                     r'(?:function\b\s*\*?\s*[\w$]*\s*\(|\(|[\w$]+\s*=>\s*\{)')


def def_accolades(t, ext):
    trouves = {}

    def ajouter(nom, debut, accolade):
        fin = fermer(t, accolade, '{', '}')
        if fin > 0:
            trouves.setdefault(accolade, (nom, debut, fin))

    if ext in JS:
        for m in AFFECTE.finditer(t):
            if m.group().endswith('{'):
                ajouter(m.group(1), m.start(), m.end() - 1)
                continue
            p = fermer(t, m.end() - 1, '(', ')')
            s = SUITE.match(t, p + 1) if p > 0 else None
            if s and ('function' in m.group() or '=>' in s.group()):
                ajouter(m.group(1), m.start(), s.end() - 1)
    for m in NOM.finditer(t):
        nom = m.group(1)
        if nom in MOTS or nom in MOTS_EXT.get(ext, ()) or (ext in JS and nom == 'with'):
            continue
        ligne = t[t.rfind('\n', 0, m.start()) + 1:m.start()]
        avant = ligne.rstrip()
        if avant.endswith(('.', '->', '@', '=', '(')) or re.search(r'\b(new|return|throw|else)$', avant):
            continue
        if ext == '.kt' and not re.search(r'\bfun\b', ligne):
            continue
        if ext == '.go' and not re.search(r'\bfunc\b', ligne):
            continue
        if ext in ('.c', '.h', '.cc', '.cpp', '.hpp') and re.search(r'(?<!:):$|,$', avant):
            continue
        p = fermer(t, m.end() - 1, '(', ')')
        s = SUITE.match(t, p + 1) if p > 0 else None
        if s:
            ajouter(nom, m.start(), s.end() - 1)
    return list(trouves.values())


def def_python(t):
    res = []
    lignes = t.split('\n')
    debuts = [0]
    for l in lignes:
        debuts.append(debuts[-1] + len(l) + 1)
    for m in re.finditer(r'^([ \t]*)(?:async[ \t]+)?def[ \t]+(\w+)[ \t]*\(', t, re.M):
        retrait = len(m.group(1).expandtabs())
        p = fermer(t, m.end() - 1, '(', ')')
        if p < 0:
            continue
        fin = n = bisect.bisect_right(debuts, p) - 1
        for k in range(n + 1, len(lignes)):
            l = lignes[k]
            if not l.strip():
                continue
            if len(l.expandtabs()) - len(l.expandtabs().lstrip()) <= retrait:
                break
            fin = k
        res.append((m.group(2), m.start(), debuts[fin]))
    return res


def def_lua(t):
    res = []
    for m in re.finditer(r'\bfunction\s+([\w.:]+)\s*\(|([\w.]+)\s*=\s*function\s*\(', t):
        n = 0
        depart = t.index('function', m.start())
        for k in re.compile(r'\b(function|do|if|repeat|end|until)\b').finditer(t, depart):
            n += -1 if k.group() in ('end', 'until') else 1
            if n == 0:
                nom = re.split(r'[.:]', m.group(1) or m.group(2))[-1]
                res.append((nom, m.start(), k.start()))
                break
    return res


def fonctions(texte, ext):
    """[(nom, premiere ligne, derniere ligne)], lignes comptees a partir de 1."""
    t = masquer(texte, ext)
    if ext == '.py':
        try:
            return sorted((n.name, n.lineno, n.end_lineno) for n in ast.walk(ast.parse(texte))
                          if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
        except (SyntaxError, ValueError):
            trouves = def_python(t)
    elif ext == '.lua':
        trouves = def_lua(t)
    else:
        trouves = def_accolades(t, ext)
    fins = [m.start() for m in re.finditer('\n', texte)]
    return sorted(((nom, bisect.bisect_left(fins, a) + 1, bisect.bisect_left(fins, b) + 1)
                   for nom, a, b in trouves), key=lambda f: (f[1], -f[2]))


def fichiers(chemin):
    if os.path.isfile(chemin):
        yield chemin
        return
    for d, sous, noms in os.walk(chemin):
        sous[:] = sorted(s for s in sous if s not in IGNORES)
        for n in sorted(noms):
            if os.path.splitext(n)[1].lower() in LANGAGES:
                yield os.path.join(d, n)


def afficher(chemin, lignes, f, maxi, cible=None):
    nom, a, b = f
    # Reprend les annotations et commentaires colles au-dessus.
    haut = a
    while haut > 1 and a - haut < 15 and re.match(r'\s*(@|//|/\*|\*|#|--)', lignes[haut - 2]):
        haut -= 1
    print('== %s:%d-%d  %s (%d lignes)' % (chemin.replace(os.sep, '/'), a, b, nom, b - a + 1))
    if cible and cible > haut + maxi - 1:
        # Fonction trop longue : garder la signature, puis centrer sur la ligne demandee.
        print('%d\t%s' % (a, lignes[a - 1].rstrip('\r')))
        haut = max(a + 1, min(cible - maxi // 2, b - maxi + 1))
        print('... lignes %d-%d non affichees' % (a + 1, haut - 1))
    fin = min(b, haut + maxi - 1)
    for i in range(haut, fin + 1):
        print('%d\t%s' % (i, lignes[i - 1].rstrip('\r')))
    if fin < b:
        print('... coupe : suite lignes %d-%d (--max N pour en voir plus)' % (fin + 1, b))


def main():
    for flux in (sys.stdout, sys.stderr):
        flux.reconfigure(encoding='utf-8', errors='replace')
    args = sys.argv[1:]
    maxi = 200
    if '--max' in args:
        i = args.index('--max')
        try:
            maxi = max(1, int(args[i + 1]))
        except (IndexError, ValueError):
            sys.exit('--max attend un nombre')
        del args[i:i + 2]
    plan = '--plan' in args
    if plan:
        args.remove('--plan')
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)

    chemin, ligne = args[0], None
    m = re.match(r'(.+):(\d+)$', chemin)
    if m and not os.path.exists(chemin):
        chemin, ligne = m.group(1), int(m.group(2))
    if not os.path.exists(chemin):
        sys.exit('Introuvable : ' + chemin)
    if (plan or ligne) and not os.path.isfile(chemin):
        sys.exit('Il faut un fichier, pas un dossier.')
    ext = os.path.splitext(chemin)[1].lower()
    if os.path.isfile(chemin) and ext not in LANGAGES:
        sys.exit('Langage non gere : ' + (ext or 'sans extension'))

    if plan:
        mot = args[1].lower() if len(args) > 1 else ''
        liste = [f for f in fonctions(lire(chemin), ext) if mot in f[0].lower()]
        for nom, a, b in liste[:MAX_PLAN]:
            print('%d-%d %s' % (a, b, nom))
        if len(liste) > MAX_PLAN:
            print('... %d autres : ajouter un mot pour filtrer' % (len(liste) - MAX_PLAN))
        if not liste:
            sys.exit('Aucune fonction trouvee.')
        return

    if ligne:
        texte = lire(chemin)
        autour = [f for f in fonctions(texte, ext) if f[1] <= ligne <= f[2]]
        if not autour:
            sys.exit('Aucune fonction autour de la ligne %d.' % ligne)
        afficher(chemin, texte.split('\n'), min(autour, key=lambda f: f[2] - f[1]), maxi, ligne)
        return

    if len(args) < 2:
        sys.exit(__doc__)
    nom = args[1]
    trouves = []
    for c in fichiers(chemin):
        texte = lire(c)
        if nom not in texte:
            continue
        for f in fonctions(texte, os.path.splitext(c)[1].lower()):
            if f[0] == nom:
                trouves.append((c, texte.split('\n'), f))
    if not trouves:
        sys.exit('Aucune fonction « %s ».' % nom)
    if len(trouves) > 1 and sum(f[2] - f[1] + 1 for _, _, f in trouves) > maxi:
        print('%d fonctions « %s » : choisir avec fichier:ligne' % (len(trouves), nom))
        for c, _, (_, a, b) in trouves[:40]:
            print('%s:%d (%d lignes)' % (c.replace(os.sep, '/'), a, b - a + 1))
        if len(trouves) > 40:
            print('... %d autres' % (len(trouves) - 40))
        return
    for c, lignes, f in trouves:
        afficher(c, lignes, f, maxi)


if __name__ == '__main__':
    main()

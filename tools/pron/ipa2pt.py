"""Converte a pronúncia do espeak-ng (IPA) em uma "pronúncia do jeito que se fala em português".
Ex.: fr "Au revoir" -> "ô rrevuár"; en "Thank you" -> "thênk iu"; de "Guten Abend" -> "gúten ábent"."""
import subprocess, os, re, unicodedata

ESP = os.environ.get('ESPEAK_DIR', '/usr/lib/espeak-ng')  # pasta com o binário espeak-ng e espeak-ng-data
VOICE = {'en': 'en-us', 'fr': 'fr', 'de': 'de'}

def espeak1(t, lang):
    t = re.sub(r"[,;:!?.¡¿()\"“”«»…–—]+", ' ', t.replace('\n', ' ')).strip() or 'a'
    r = subprocess.run([ESP + '/espeak-ng', '--path=' + ESP, '-q', '--ipa', '-v', VOICE[lang], t],
                       capture_output=True, env=dict(os.environ, LD_LIBRARY_PATH=ESP, LANG='C.UTF-8', LC_ALL='C.UTF-8'))
    return ' '.join(re.sub(r'\([a-z-]+\)', '', r.stdout.decode()).split())

def espeak_many(texts, lang):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        return list(ex.map(lambda t: espeak1(t, lang), texts))

def espeak(texts, lang):
    """IPA para uma lista de frases (uma por linha)."""
    inp = '\n'.join(re.sub(r"[,;:!?.¡¿()\"“”«»…]+", ' ', t.replace('\n', ' ')).strip() or 'a' for t in texts) + '\n'
    r = subprocess.run([ESP + '/espeak-ng', '--path=' + ESP, '-q', '--ipa', '-v', VOICE[lang]],
                       input=inp.encode(), capture_output=True, env=dict(os.environ, LD_LIBRARY_PATH=ESP))
    out = r.stdout.decode().strip('\n').split('\n')
    return out

# símbolos IPA de vários caracteres primeiro
MULTI = ['t͡ʃ', 'd͡ʒ', 't͡s', 'p͡f', 'tʃ', 'dʒ', 'ts', 'pf', 'aɪ̯', 'aʊ̯', 'ɔʏ̯', 'aɪ', 'aʊ', 'ɔɪ', 'ɔʏ', 'eɪ', 'oʊ', 'əʊ',
         'ɑ̃', 'ɛ̃', 'ɔ̃', 'œ̃', 'ɜː', 'ɑː', 'iː', 'uː', 'ɔː', 'eː', 'oː', 'aː', 'yː', 'øː', 'ɛː', 'ɪə', 'ɛə', 'ʊə', 'ɚ', 'ɝ', 'ᵻ']
VOW = {
 'en': {'ɜ': 'âr', 'i': 'i', 'iː': 'i', 'ɪ': 'i', 'ᵻ': 'i', 'e': 'é', 'eɪ': 'ei', 'ɛ': 'é', 'æ': 'é', 'a': 'a', 'ɑ': 'á', 'ɑː': 'á', 'ɒ': 'ó',
        'ɔ': 'ó', 'ɔː': 'ó', 'oʊ': 'ou', 'əʊ': 'ou', 'o': 'ô', 'ʊ': 'u', 'u': 'u', 'uː': 'u', 'ʌ': 'â', 'ə': 'a', 'ɐ': 'a',
        'ɜː': 'âr', 'ɝ': 'âr', 'ɚ': 'âr', 'aɪ': 'ai', 'aʊ': 'au', 'ɔɪ': 'ói', 'ɪə': 'ia', 'ɛə': 'é', 'ʊə': 'ua'},
 'fr': {'ɑː': 'á', 'i': 'i', 'y': 'ü', 'u': 'u', 'e': 'ê', 'ɛ': 'é', 'ɛː': 'é', 'a': 'a', 'ɑ': 'á', 'o': 'ô', 'ɔ': 'ó', 'ø': 'ê', 'œ': 'é',
        'ə': 'ê', 'ɑ̃': 'ã', 'ɛ̃': 'ẽ', 'ɔ̃': 'õ', 'œ̃': 'ẽ', 'ɐ': 'a'},
 'de': {'ɑ': 'a', 'ɑː': 'a', 'ɜ': 'a', 'ɔː': 'ó', 'a': 'a', 'aː': 'a', 'e': 'ê', 'eː': 'ê', 'ɛ': 'é', 'ɛː': 'é', 'i': 'i', 'iː': 'i', 'ɪ': 'i', 'o': 'ô', 'oː': 'ô', 'ɔ': 'ó',
        'u': 'u', 'uː': 'u', 'ʊ': 'u', 'y': 'ü', 'yː': 'ü', 'ʏ': 'ü', 'ø': 'ö', 'øː': 'ö', 'œ': 'ö', 'ə': 'e', 'ɐ': 'a',
        'aɪ': 'ai', 'aɪ̯': 'ai', 'aʊ': 'au', 'aʊ̯': 'au', 'ɔʏ': 'ói', 'ɔʏ̯': 'ói', 'ɔɪ': 'ói', 'ɜː': 'ér'},
}
CONS = {'p': 'p', 'b': 'b', 't': 't', 'd': 'd', 'k': 'k', 'g': 'g', 'ɡ': 'g', 'f': 'f', 'v': 'v', 's': 's', 'z': 'z', 'm': 'm',
        'n': 'n', 'l': 'l', 'ɫ': 'l', 'ʃ': 'ch', 'ʒ': 'j', 'tʃ': 'tch', 't͡ʃ': 'tch', 'dʒ': 'dj', 'd͡ʒ': 'dj', 'ts': 'ts',
        't͡s': 'ts', 'pf': 'pf', 'p͡f': 'pf', 'θ': 'th', 'ð': 'dh', 'ŋ': 'ng', 'ɲ': 'nh', 'j': 'i', 'w': 'u', 'ɥ': 'ü', 'h': 'rr',
        'ɹ': 'r', 'r': 'r', 'ɾ': 'r', 'ʁ': 'R', 'ʀ': 'R', 'x': 'rr', 'ç': 'ch', 'ʔ': '', 'ɬ': 'l', 'n̩': 'en', 'l̩': 'el', 'm̩': 'em'}
ACUTE = {'a': 'á', 'e': 'é', 'i': 'í', 'o': 'ó', 'u': 'ú'}
VOWEL_CHARS = 'aeiouáéíóúâêôãõẽüöà'

def tokens(w):
    out, i = [], 0
    while i < len(w):
        for m in MULTI:
            if w.startswith(m, i):
                out.append(m); i += len(m); break
        else:
            c = w[i]; i += 1
            if c in '\u0329\u032f\u0303' and out:  # marcas que se juntam ao anterior
                out[-1] += c; continue
            out.append(c)
    return out

def word_pt(w, lang):
    w = w.replace('-', '')
    toks = tokens(w)
    V = dict(VOW['en']); V.update(VOW[lang])
    syl = []  # (texto, acentuada)
    cur, stress_next, stressed_idx, nsyl = '', False, None, 0
    parts = []  # lista de (txt, is_vowel, stressed)
    for t in toks:
        if t in ('ˈ', 'ˌ'):
            if t == 'ˈ': stress_next = True
            continue
        if t in ('ː', '.', '|', 'ˑ'): continue
        if t in V:
            parts.append([V[t], True, stress_next]); stress_next = False
        elif t in CONS:
            parts.append([CONS[t], False, False])
        else:
            base = t.replace('\u0329', '').replace('\u032f', '')
            if base in V: parts.append([V[base], True, stress_next]); stress_next = False
            elif base in CONS: parts.append([CONS[base], False, False])
    if not parts: return ''
    # R francês/alemão: forte ("rr") entre vogais, senão "r"
    for i, p in enumerate(parts):
        if p[0] == 'R':
            prevv = i > 0 and parts[i - 1][1]; nextv = i + 1 < len(parts) and parts[i + 1][1]
            p[0] = 'rr' if (prevv and nextv) else 'r'
        if p[0] == 'rr' and i == 0: p[0] = 'r'
    # "s" entre vogais vira "ss"; "g" antes de e/i vira "gu"
    for i, p in enumerate(parts):
        if p[0] == 's' and 0 < i < len(parts) - 1 and parts[i - 1][1] and parts[i + 1][1]: p[0] = 'ss'
        if p[0] == 'g' and i + 1 < len(parts) and parts[i + 1][1] and parts[i + 1][0][:1] in 'eéêiíẽ': p[0] = 'gu'
        if p[0] == 'k' and i + 1 < len(parts) and parts[i + 1][1] and parts[i + 1][0][:1] in 'eéêiíẽ': p[0] = 'k'
    # acento tônico: só marca se o português leria a sílaba errada
    vidx = [i for i, p in enumerate(parts) if p[1]]
    if vidx:
        st = [k for k, i in enumerate(vidx) if parts[i][2]]
        if len(vidx) > 1 and st:
            s = st[0]
            txt = ''.join(p[0] for p in parts)
            ends = re.sub(r'[^a-zãõẽáéíóúâêôüö]', '', txt)
            last = ends[-1:] if ends else ''
            paroxy = (last in 'aeo' or ends.endswith(('as', 'es', 'os', 'em', 'ens', 'am')))
            default = len(vidx) - 2 if paroxy else len(vidx) - 1
            if s != default:
                p = parts[vidx[s]]
                if not any(ch in p[0] for ch in 'áéíóúâêôãõẽ'):
                    first = p[0][0]
                    if first in ACUTE: p[0] = ACUTE[first] + p[0][1:]
                    elif first == 'ü': pass
    out = ''.join(p[0] for p in parts)
    out = re.sub(r'([bcdfgjklmnptvz])\1', r'\1', out)
    return out

def sent_pt(ipa, lang, orig=None):
    words = re.split(r'[\s]+', ipa.strip())
    ow = orig.split() if orig else []
    out = []
    for i, w in enumerate(words):
        if not w: continue
        if '?' in w:
            out.append(ow[i] if i < len(ow) and len(ow) == len(words) else w.replace('?', ''))
        else:
            out.append(word_pt(w, lang))
    return ' '.join(o for o in out if o)

if __name__ == '__main__':
    import sys
    tests = {'fr': ["Au revoir.", "Bonjour, je suis brésilien.", "Ils parlent français.", "J'ai quarante-trois ans.", "Où sont les toilettes ?", "Je vais à l'église le dimanche."],
             'en': ["Thank you very much.", "Where is the church?", "I am a pastor.", "How are you?", "I live in Brazil with my family.", "Good morning!"],
             'de': ["Guten Abend.", "Entschuldigung, wo ist die Toilette?", "Ich möchte Wasser.", "Ich bin Pastor.", "Wir gehen am Sonntag in die Kirche.", "Danke schön!"]}
    for lg, ts in tests.items():
        for t, ipa in zip(ts, espeak(ts, lg)):
            print(lg, '|', t, '|', ipa, '|', sent_pt(ipa, lg))

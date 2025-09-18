#!/usr/bin/env python3

import os
import subprocess
from pathlib import Path
from datetime import datetime

ROOT = Path('.')
DOCS = ROOT / 'docs'
BUILD = ROOT / 'build'

# Vyčistí a připraví složky
if DOCS.exists():
    for p in DOCS.glob('*'):
        if p.is_file():
            p.unlink()
        else:
            # safe recursive remove
            for sub in p.rglob('*'):
                if sub.is_file():
                    sub.unlink()
            try:
                p.rmdir()
            except Exception:
                pass
else:
    DOCS.mkdir(parents=True)

if BUILD.exists():
    for f in BUILD.glob('*'):
        if f.is_file():
            f.unlink()
else:
    BUILD.mkdir(parents=True)


def find_main_tex():
    """Najde všechny main.tex v podsložce */prednasky/main.tex"""
    found = []
    for predmet_dir in ROOT.iterdir():
        if not predmet_dir.is_dir():
            continue
        prednasky = predmet_dir / 'prednasky'
        main = prednasky / 'main.tex'
        if main.exists():
            found.append((predmet_dir.name, main))
    return sorted(found)


def git_last_changed(filepath: Path) -> str:
    """Vrátí datum posledního commitu (UTC) pro daný soubor. Pokud git není dostupný, vrátí mftime souboru."""
    try:
        out = subprocess.check_output(['git', 'log', '-1', "--format=%ci", '--', str(filepath)], stderr=subprocess.DEVNULL)
        s = out.decode().strip()
        # Git vrací např. '2025-09-18 12:34:56 +0200'
        # Vrátíme to čitelně česky: 18. září 2025 12:34
        dt = datetime.strptime(s[:19], '%Y-%m-%d %H:%M:%S')
        return dt.strftime('%-d. %B %Y %H:%M')
    except Exception:
        ts = filepath.stat().st_mtime
        dt = datetime.utcfromtimestamp(ts)
        return dt.strftime('%-d. %B %Y %H:%M')


def compile_tex(main_tex: Path, out_dir: Path) -> Path:
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        'latexmk',
        '-pdf',
        '-interaction=nonstopmode',
        '-halt-on-error',
        f'-output-directory={out_dir}',
        main_tex.name,
    ]
    print('\nSpouštím:', ' '.join(cmd), 'v adresáři', main_tex.parent)
    subprocess.check_call(cmd, cwd=main_tex.parent)

    pdf_path = out_dir / (main_tex.stem + '.pdf')
    if pdf_path.exists():
        return pdf_path
    pdfs = list(out_dir.glob('*.pdf'))
    if pdfs:
        return max(pdfs, key=lambda p: p.stat().st_mtime)
    raise FileNotFoundError(f'PDF nebyl nalezen ani v {out_dir}')


def make_subject_page(predmet: str, pdf_rel_path: str, last_changed: str) -> str:
    """Vytvoří HTML stránku pro předmět (obsah jako string)."""
    safe_title = predmet
    html = f"""
<!doctype html>
<html lang="cs">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{safe_title} — Přednášky</title>
  <style>
    body{{font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial; margin:0; padding:0; background:#f7f7fb; color:#111}}
    header{{background:#1f2937; color:white; padding:1rem 1.2rem}}
    main{{padding:1rem}}
    .container{{max-width:1100px; margin:0 auto}}
    .meta{{color:#666; font-size:0.9rem; margin-bottom:0.5rem}}
    .viewer{{border:1px solid #ddd; height:80vh}}
    a.button{{display:inline-block; margin-top:0.6rem; padding:0.45rem 0.75rem; background:#111827; color:white; text-decoration:none; border-radius:6px}}
    footer{{padding:1rem; text-align:center; color:#666; font-size:0.9rem}}
  </style>
</head>
<body>
  <header>
    <div class="container">
      <h1 style="margin:0">{safe_title} — přednášky</h1>
    </div>
  </header>
  <main>
    <div class="container">
      <p class="meta">Poslední změna: {last_changed}</p>
      <p><a class="button" href="/zapisky/index.html">Zpět na seznam předmětů</a></p>

      <div class="viewer">
        <iframe src="/zapisky/{pdf_rel_path}" title="{safe_title} PDF" width="100%" height="100%"></iframe>
      </div>

    </div>
  </main>
  <footer>
    Generováno automaticky z repozitáře — při každém pushi.
  </footer>
</body>
</html>
"""
    return html


def make_index(subjects):
    """subjects = list of dictů: {{'predmet':, 'pdf_path':, 'page':, 'last_changed':}}"""
    items_html = ''
    for s in subjects:
        items_html += f"<li style=\"margin-bottom:1rem\"><a href=\"{s['page']}\">{s['predmet']}</a> — <span style='color:#666'>{s['last_changed']}</span></li>\n"

    html = f"""
<!doctype html>
<html lang="cs">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Seznam předmětů — Přednášky</title>
  <style>
    body{{font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial; margin:0; padding:0; background:#f7f7fb; color:#111}}
    header{{background:#111827; color:white; padding:1rem 1.2rem}}
    main{{padding:1rem}}
    .container{{max-width:900px; margin:0 auto}}
    ul{{padding-left:1.2rem}}
    li a{{font-weight:600; color:#111827; text-decoration:none}}
    li a:hover{{text-decoration:underline}}
    footer{{padding:1rem; text-align:center; color:#666; font-size:0.9rem}}
  </style>
</head>
<body>
  <header>
    <div class="container">
      <h1 style="margin:0">Archiv přednášek</h1>
    </div>
  </header>
  <main>
    <div class="container">
      <p>Seznam všech předmětů, PDF jsou generována automaticky po pushi.</p>
      <ul>
        {items_html}
      </ul>
    </div>
  </main>
  <footer>
    Poslední sestavení: {datetime.utcnow().strftime('%-d. %B %Y %H:%M UTC')}
  </footer>
</body>
</html>
"""
    return html


def main():
    found = find_main_tex()
    if not found:
        print('Nenalezen žádný main.tex v strukturu <predmet>/prednasky/main.tex')
        return

    subjects = []
    for predmet, main_tex in found:
        print('\n=== Zpracovávám předmět:', predmet)
        try:
            out = BUILD / predmet
            pdf = compile_tex(main_tex, out)
            # Ulož PDF do docs/pdfs/<predmet>.pdf
            pdfs_dir = DOCS / 'pdfs'
            pdfs_dir.mkdir(parents=True, exist_ok=True)
            dest_pdf = pdfs_dir / (predmet + '.pdf')
            # kopíruj
            with open(pdf, 'rb') as r, open(dest_pdf, 'wb') as w:
                w.write(r.read())

            last_changed = git_last_changed(main_tex)

            # vytvoř stránku předmětu
            page_name = f'{predmet}.html'
            page_path = DOCS / page_name
            pdf_rel = f'pdfs/{predmet}.pdf'
            page_html = make_subject_page(predmet, pdf_rel, last_changed)
            page_path.write_text(page_html, encoding='utf-8')

            subjects.append({'predmet': predmet, 'pdf_path': pdf_rel, 'page': page_name, 'last_changed': last_changed})

            print('Hotovo:', dest_pdf)
        except subprocess.CalledProcessError as e:
            print('Chyba při kompilaci', main_tex, e)
        except Exception as e:
            print('Neočekávaná chyba:', e)

    # vytvoř index
    index_html = make_index(subjects)
    (DOCS / 'index.html').write_text(index_html, encoding='utf-8')
    print('\nWeb v docs/ vytvořen. Hotovo.')

if __name__ == '__main__':
    main()



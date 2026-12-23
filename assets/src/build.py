"""Rebuild every image used by the READMEs.

    pip install numpy opencv-python-headless fonttools brotli uharfbuzz
    PML_FONTS=/path/to/fonts python assets/src/build.py

Fonts (SIL Open Font License, https://github.com/google/fonts, variable files renamed):
Archivo.ttf, JetBrainsMono.ttf, NotoSansSC.ttf, NotoSansJP.ttf.
Text is converted to outlines, so readers need no fonts. Wording lives in STR (arch.py),
LINES (hero.py) and NAMES (parts.py). The painting is set by SEED in hero.py.

The rendered process figure (process-<lang>.svg) is built separately because it needs Blender:
see the top of process.py.
"""
import os
import arch, hero, parts

if __name__ == '__main__':
    assets = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.makedirs(assets+'/readme', exist_ok=True)
    arch.build_all(assets+'/readme'); hero.build(assets+'/readme/hero.svg'); parts.build(assets)
    print('built', assets)

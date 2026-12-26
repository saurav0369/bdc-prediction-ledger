"""A small SVG canvas for the README figures.

Text is drawn as outlines, so a figure looks the same on every machine and needs no web font. Each figure is written
twice, for light and dark pages. The still picture is always the finished one: animation only hides parts for a while,
and it is off for readers who ask for reduced motion.

Needs the Inter font (https://rsms.me/inter, free licence). Set INTER_DIR if it is not in the usual system folder."""
import os
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
INTER = os.environ.get('INTER_DIR', '/usr/share/fonts/opentype/inter')
THEMES = {'light': dict(ink='#1F2328', soft='#59636E', faint='#C9D1D9', mark='#B5471B'), 'dark': dict(ink='#F0F6FC', soft='#9198A1', faint='#3D444D', mark='#F0804A')}
_fonts = {}


def font(face):
    import uharfbuzz as hb; from fontTools.ttLib import TTFont      # only needed to draw, not to read the numbers
    if face not in _fonts:
        path = os.path.join(INTER, f'Inter{face}.otf')
        if not os.path.exists(path): raise SystemExit(f'{path} not found: install Inter or set INTER_DIR')
        _fonts[face] = (hb.Font(hb.Face(hb.Blob.from_file_path(path))), TTFont(path))
    return _fonts[face]


class Canvas:
    def __init__(self, w, h, theme, title, desc, css=''):
        self.w, self.h, self.c, self.title, self.desc, self.css = w, h, THEMES[theme], title, desc, css
        self.body, self.defs, self.glyphs = [], [], {}

    def add(self, x): self.body.append(x)

    def text(self, x, y, s, size=20, fill='ink', face='-Regular', anchor='start', cls='', track=0.0, style=''):
        """One line of text with its baseline at y. Returns its width."""
        import uharfbuzz as hb
        shaper, tt = font(face); buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties()
        hb.shape(shaper, buf, {'kern': True, 'calt': True, 'tnum': any(ch.isdigit() for ch in s)}); upem = tt['head'].unitsPerEm; k = size / upem
        pen, places = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            name = tt.getGlyphName(info.codepoint); places.append((self._glyph(face, name, tt), pen + pos.x_offset)); pen += pos.x_advance + track * upem
        width = (pen - track * upem) * k; x -= {'start': 0, 'middle': width / 2, 'end': width}[anchor]
        uses = ''.join(f'<use href="#{g}" x="{round(px)}"/>' for g, px in places if g)
        self.add(f'<g{_cls(cls)} fill="{self.c[fill]}"{_style(style)}><g transform="translate({x:.1f} {y:.1f}) scale({k:.5f})">{uses}</g></g>')
        return width

    def _glyph(self, face, name, tt):
        from fontTools.pens.svgPathPen import SVGPathPen; from fontTools.pens.transformPen import TransformPen
        if (face, name) not in self.glyphs:
            glyphs = tt.getGlyphSet(); p = SVGPathPen(glyphs, ntos=lambda v: str(round(v))); glyphs[name].draw(TransformPen(p, (1, 0, 0, -1, 0, 0))); d = p.getCommands()
            gid = f'g{len(self.glyphs)}' if d else None; self.glyphs[face, name] = gid
            if d: self.defs.append(f'<path id="{gid}" d="{d}"/>')
        return self.glyphs[face, name]

    def path(self, d, stroke='ink', width=1.5, cls='', style='', extra=''):
        self.add(f'<path{_cls(cls)} d="{d}" fill="none" stroke="{self.c[stroke]}" stroke-width="{width}"{_style(style)}{extra}/>')

    def dot(self, x, y, r, fill='ink', ring=None, cls='', style='', width=1.6):
        paint = f'fill="{self.c[fill]}"' if fill else 'fill="none"'
        if ring: paint += f' stroke="{self.c[ring]}" stroke-width="{width}"'
        self.add(f'<circle{_cls(cls)} cx="{x:.1f}" cy="{y:.1f}" r="{r}" {paint}{_style(style)}/>')

    def save(self, name):
        css = f'<style>{self.css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>' if self.css else ''
        # Content starts at x = 20; the view starts just before it, so figures line up with the page's text.
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="18 0 {self.w - 36} {self.h}" width="{self.w - 36}" height="{self.h}" role="img" aria-labelledby="t d">'
               f'<title id="t">{escape(self.title)}</title><desc id="d">{escape(self.desc)}</desc>{css}<defs>{"".join(self.defs)}</defs>' + '\n'.join([''] + self.body) + '\n</svg>\n')
        open(os.path.join(HERE, name), 'w').write(out)


def _cls(c): return f' class="{c}"' if c else ''
def _style(s): return f' style="{s}"' if s else ''


def both(draw, name):
    """Write a figure for light and dark pages. draw(theme) returns a Canvas."""
    for theme in THEMES: draw(theme).save(f'{name}-{theme}.svg')

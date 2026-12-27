"""The 3D figures: one pillar for every loan, rendered with Blender.

    pip install bpy pillow                                     # ARCHIVO is a folder with archivo-400.ttf and archivo-500.ttf, free on Google Fonts
    python figures/spiral.py stills               # comparison discs, sealed field, still banner
    python figures/spiral.py banner               # the animated banner; slow on a laptop

What is drawn, and nothing else is:
  - Loans valued at 90% of cost or more when the LLM test was run (cases without a usable answer are left out of that disc).
  - Pillars are placed on a sunflower spiral in the order of one forecaster's risk: riskiest at the centre, safest at the rim.
    Every pillar takes the same area, so the inner fifth of the disc holds the riskiest fifth of the loans.
  - A pillar's height is the average lender mark. Loans that fell below 70% drop to their mark of the next quarter and light up.
  - Forecasters often give many loans the same risk. Within such a group the loans that fell are spread evenly.
  - The sealed field shows only how many forecasts round 3 holds. Its pillars are all the same height.
"""
import csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); WORK = os.environ.get('SPIRAL_WORK', '/tmp/spiral')
ANSWERS = {'committee': 'llm2/out/openai__gpt-oss-120b/committee_br.jsonl', 'analyst': 'llm2/out/openai__gpt-oss-120b/single.jsonl'}
QUESTION = ['Can LLM analysts forecast', 'private-credit losses?']
STEP, HEIGHT = 0.565, 2.2                                   # spacing of the spiral; height of a pillar at 100% of cost
STILL = ('#c9cbe8', .32, .3)                               # colour, roughness and coat of a pillar that holds
FRAMES, FALL = 28, 0.42                                     # frames of the animation; share of it that one fall takes


def path(p): return os.path.join(ROOT, p)


def loans():
    """The healthy-looking loans: case, mark, whether it fell, and the mark one quarter later if it did."""
    later = {(r['borrower_key'], r['quarter']): float(r['mean_t1']) for f in ('results/audit/both_quarters/events_audit.csv', 'results/audit/events_audit.csv') for r in csv.DictReader(open(path(f)))}
    rows = [r for r in csv.DictReader(open(path('llm2/labels.csv'))) if float(r['mark_mean']) >= 0.90]
    return [dict(case=r['case_id'], mark=float(r['mark_mean']), fell=r['y'] == '1', later=later[r['borrower_key'], r['quarter']] if r['y'] == '1' else None, model=float(r['boosting'])) for r in rows]


def order(who):
    """Loans from riskiest to safest according to one forecaster."""
    data = loans()
    if who == 'model': risk = {x['case']: x['model'] for x in data}
    else: risk = {r['case_id']: float(r['final']['p1']) for r in map(json.loads, open(path(ANSWERS[who]))) if r['final'].get('ok') and r['final'].get('p1') is not None}
    out = []
    for value in sorted({risk[x['case']] for x in data if x['case'] in risk}, reverse=True):
        group = [x for x in data if risk.get(x['case']) == value]; fell = [x for x in group if x['fell']]; rest = iter([x for x in group if not x['fell']])
        slot = {int((i + 0.5) * len(group) / len(fell)): x for i, x in enumerate(fell)}
        out += [slot.get(i) or next(rest) for i in range(len(group))]
    return out


def counts(who):
    """Loans shown, how many fell, and how many of those the forecaster put in its riskiest fifth."""
    o = order(who); return len(o), sum(x['fell'] for x in o), sum(x['fell'] for x in o[:len(o) // 5])


# ---------------------------------------------------------------- scene

def linear(h): return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def material(name, color, rough=.35, coat=0., glow=None):
    """glow = (strength as a lamp, strength as seen by the camera), so that the light is strong and the colour stays deep.
    A glowing pillar that has not fallen yet (object alpha 0) looks exactly like the others."""
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; tree = m.node_tree; b = tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*linear(color), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    if glow:
        b.inputs['Emission Color'].default_value = (*linear(color), 1); ray, mix, info, mul = (tree.nodes.new(n) for n in ('ShaderNodeLightPath', 'ShaderNodeMapRange', 'ShaderNodeObjectInfo', 'ShaderNodeMath'))
        mix.inputs['To Min'].default_value, mix.inputs['To Max'].default_value = glow; mul.operation = 'MULTIPLY'
        tree.links.new(ray.outputs['Is Camera Ray'], mix.inputs['Value']); tree.links.new(mix.outputs['Result'], mul.inputs[0]); tree.links.new(info.outputs['Alpha'], mul.inputs[1]); tree.links.new(mul.outputs[0], b.inputs['Emission Strength'])
        tint = tree.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; plain, tinted = [x for x in tint.inputs if x.type == 'RGBA']; plain.default_value, tinted.default_value = (*linear(STILL[0]), 1), (*linear(color), 1)
        tree.links.new(info.outputs['Alpha'], tint.inputs[0]); tree.links.new(next(x for x in tint.outputs if x.type == 'RGBA'), b.inputs['Base Color'])
        for socket, before, after in [('Roughness', STILL[1], rough), ('Coat Weight', STILL[2], coat)]:
            turn = tree.nodes.new('ShaderNodeMapRange'); turn.inputs['To Min'].default_value, turn.inputs['To Max'].default_value = before, after
            tree.links.new(info.outputs['Alpha'], turn.inputs['Value']); tree.links.new(turn.outputs['Result'], b.inputs[socket])
    return m


def pillar(mat, radius=.43, depth=6, bevel=.05, sides=40):
    import bpy
    ring = [(radius, -depth), (radius, -bevel)] + [(radius - bevel + bevel * math.cos(t), -bevel + bevel * math.sin(t)) for t in (math.pi / 2 * k / 5 for k in range(1, 6))]
    v = [(r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), z) for r, z in ring for i in range(sides)]
    f = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for k in range(len(ring) - 1) for i in range(sides)] + [tuple((len(ring) - 1) * sides + i for i in range(sides))]
    m = bpy.data.meshes.new('pillar'); m.from_pydata(v, [], f); m.update(); m.materials.append(mat)
    for p in m.polygons: p.use_smooth = len(p.vertices) == 4
    return m


def spot(i): r, a = STEP * math.sqrt(i + .5), i * math.pi * (3 - math.sqrt(5)); return r * math.cos(a), r * math.sin(a)


def scene(size, samples, light=1.):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles
    c.device, c.samples, c.use_denoising, c.max_bounces, c.use_adaptive_sampling, c.seed = 'CPU', samples, True, 6, True, 1
    s.render.resolution_x, s.render.resolution_y = size; s.render.use_persistent_data = True; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Punchy'; s.render.image_settings.file_format = 'PNG'
    bpy.ops.mesh.primitive_plane_add(size=900); bpy.context.object.data.materials.append(material('floor', '#0a0a18', .55))
    w = bpy.data.worlds.new('world'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*linear('#05050d'), 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
    for place, color, power, width in [((-14, 4, 9), '#4b6bff', 1500, 9), ((15, 2, 7), '#ff3d9a', 1150, 8), ((0, 16, 14), '#ffffff', 90, 12)]:
        l = bpy.data.lights.new('l', 'AREA'); l.energy, l.color, l.size = power * light, linear(color), width; o = bpy.data.objects.new('l', l); o.location = place; o.rotation_euler = (-Vector(place)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o)
    return s


def camera(s, height, distance, lens, shift=(0, 0), aim=(0, 0, 1.2)):
    import bpy
    from mathutils import Vector
    cam = bpy.data.cameras.new('camera'); o = bpy.data.objects.new('camera', cam); s.collection.objects.link(o); s.camera = o; cam.lens = lens; cam.shift_x, cam.shift_y = shift; cam.clip_end = 2000; t = math.radians(height)
    o.location = Vector(aim) + Vector((0, -distance * math.cos(t), distance * math.sin(t))); o.rotation_euler = (Vector(aim) - o.location).to_track_quat('-Z', 'Y').to_euler()


def plant(s, who):
    """Put the pillars in place and return those that fall as (object, height before, height after)."""
    import bpy
    still, lit = pillar(material('still', *STILL)), pillar(material('lit', '#ff3a0a', .5, glow=(8, 1.4))); falls = []
    for i, x in enumerate(order(who)):
        o = bpy.data.objects.new(x['case'], lit if x['fell'] else still); z = x['mark'] * HEIGHT; o.location = (*spot(i), z); s.collection.objects.link(o)
        if x['fell']: falls.append((o, z, max(x['later'] * HEIGHT, .03)))
    return falls


def fall(falls, t):
    """Set the falls to time t of the animation, from 0 (all standing) to 1 (all fallen). The centre goes first."""
    for i, (o, before, after) in enumerate(falls):
        u = min(max((t - (1 - FALL) * i / (len(falls) - 1)) / FALL, 0), 1); u = u * u * (3 - 2 * u); o.location.z = before + (after - before) * u; o.color = (1, 1, 1, u)


def render(s, name):
    import bpy
    os.makedirs(WORK, exist_ok=True); s.render.filepath = os.path.join(WORK, name + '.png'); bpy.ops.render.render(write_still=True); return s.render.filepath


def disc(who, size=900, samples=64):
    import bpy
    s = scene((size, size), samples, 1.5); camera(s, 62, 60, 96); fall(plant(s, who), 1)
    bpy.ops.mesh.primitive_torus_add(major_radius=STEP * math.sqrt(len(order(who)) // 5), minor_radius=.035, major_segments=200, location=(0, 0, 1.15 * HEIGHT))
    ring = bpy.data.materials.new('ring'); ring.use_nodes = True; b = ring.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = 1; bpy.context.object.data.materials.append(ring)
    return render(s, 'disc_' + who)


def sealed(size=(1600, 560), samples=48):
    import bpy
    n = json.load(open(path('ledger/round3/manifest.json')))['rows']; s = scene(size, samples, 26); m = pillar(material('still', *STILL), sides=20)
    for o in s.objects:
        if o.type == 'LIGHT': o.location *= 5; o.data.size *= 5
    for i in range(n): o = bpy.data.objects.new('p', m); o.location = (*spot(i), HEIGHT); s.collection.objects.link(o)
    camera(s, 13, 92, 40, (0, -.02), (0, 6, 0)); return render(s, 'sealed')


VIEW = dict(height=40, distance=44, lens=60, shift=(-.07, .17))


def title(file, scale=1.):
    from PIL import Image, ImageDraw, ImageFont
    font = os.path.join(os.environ.get('ARCHIVO', '.'), 'archivo-500.ttf'); im = Image.open(file).convert('RGB').resize((round(1280 * scale), round(720 * scale)), Image.LANCZOS); d = ImageDraw.Draw(im); f = ImageFont.truetype(font, round(92 * scale))
    for i, line in enumerate(QUESTION): d.text((54 * scale, (118 + 98 * i) * scale), line, font=f, fill='#ffffff', anchor='ls')
    return im


def compare():
    """The three discs side by side, each with its name and the number of falls inside its ring."""
    from PIL import Image, ImageDraw, ImageFont
    face = lambda weight, size: ImageFont.truetype(os.path.join(os.environ.get('ARCHIVO', '.'), f'archivo-{weight}.ttf'), size); im = Image.new('RGB', (2400, 1120), '#000000'); d = ImageDraw.Draw(im)
    fade = Image.new('L', (800, 1)); fade.putdata([round(255 * min(1, x / 34, (799 - x) / 34)) for x in range(800)])         # no seams between the discs
    for i, (who, name) in enumerate([('model', 'Data model'), ('committee', 'LLM committee'), ('analyst', 'Single LLM')]):
        pic = Image.open(os.path.join(WORK, f'disc_{who}.png')).convert('RGB').resize((800, 800), Image.LANCZOS).crop((0, 40, 800, 780)); im.paste(pic, (800 * i, 0), fade.resize(pic.size)); _, fell, ring = counts(who)
        d.text((800 * i + 70, 830), name, font=face(400, 74), fill='#c9cbe8', anchor='ls'); d.text((800 * i + 62, 1040), str(ring), font=face(500, 220), fill='#ffffff', anchor='ls')
        d.text((800 * i + 62 + d.textlength(str(ring), font=face(500, 220)) + 26, 1040), f'of {fell}', font=face(400, 74), fill='#c9cbe8', anchor='ls')
    im.save(os.path.join(HERE, 'risk.webp'), quality=90, method=6)


def plain(file, scale=1.):
    """The banner itself: no words, and without the empty sky."""
    from PIL import Image
    return Image.open(file).convert('RGB').resize((round(1280 * scale), round(720 * scale)), Image.LANCZOS).crop((0, round(190 * scale), round(1280 * scale), round(720 * scale)))


def stills():
    from PIL import Image
    for who in ('model', 'committee', 'analyst'): disc(who); print(who, counts(who))
    compare(); Image.open(sealed()).convert('RGB').save(os.path.join(HERE, 'sealed.webp'), quality=90, method=6)


def still_banner(samples=64):
    s = scene((1920, 1080), samples, 1.5); camera(s, **VIEW); fall(plant(s, 'model'), 1); render(s, 'banner_still'); covers()


def covers():
    """The banner for readers who ask for no motion, and the social preview, which carries the question as its title."""
    still = os.path.join(WORK, 'banner_still.png'); plain(still, 1.5).save(os.path.join(HERE, 'banner_still.webp'), quality=92, method=6)
    title(still, 1.5).crop((0, 0, 1920, 960)).resize((1280, 640)).save(os.path.join(HERE, 'social_preview.png'))


def banner(samples=20):
    s = scene((1024, 576), samples, 1.5); camera(s, **VIEW); falls = plant(s, 'model')
    for k in range(1, FRAMES): fall(falls, k / FRAMES); render(s, f'frame_{k:02d}')
    s.render.resolution_x, s.render.resolution_y, s.cycles.samples = 1280, 720, 48; fall(falls, 0); render(s, 'frame_00'); assemble()


def assemble():
    """Standing, then the falls, then a long look at the result, and quickly back to the start."""
    names = [f'frame_{k:02d}' for k in range(FRAMES)] + ['banner_still']; frames = [plain(os.path.join(WORK, n + '.png')) for n in names]; back = frames[-2:0:-3]
    frames[0].save(os.path.join(HERE, 'banner.webp'), save_all=True, append_images=frames[1:] + back, duration=[1400] + [80] * (FRAMES - 1) + [6000] + [60] * len(back), loop=0, quality=80, method=6)


if __name__ == '__main__':
    for name in sys.argv[1:] or ['stills', 'banner']: {'stills': lambda: (still_banner(), stills()), 'banner': banner, 'compare': compare, 'covers': covers, 'assemble': assemble, 'counts': lambda: print({w: counts(w) for w in ('model', 'committee', 'analyst')})}[name]()

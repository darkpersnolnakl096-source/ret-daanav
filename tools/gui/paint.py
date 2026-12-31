"""Paints every GUI texture in an old medieval style.

usage: python3 paint.py <vanilla textures/gui> <mod resources dir> <Cinzel .ttf>
The vanilla pictures are read only for their layout (where the slots and panels are)."""
import os, sys, shutil, glob, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VAN, RES, FONT = sys.argv[1:4]
MC = os.path.join(RES, 'assets/minecraft/textures/gui')
OURS = os.path.join(RES, 'assets/retdaanav/textures/gui/medieval')
os.makedirs(OURS, exist_ok=True)
rng = np.random.default_rng(12)

INK, IRON_D, IRON, IRON_L = (26, 17, 10), (48, 46, 48), (92, 88, 88), (150, 142, 134)
WOOD_D, WOOD, WOOD_L = (54, 33, 18), (92, 58, 30), (128, 86, 46)
GOLD_D, GOLD, GOLD_L = (120, 86, 30), (196, 156, 68), (244, 214, 128)
PAPER_D, PAPER, PAPER_L = (170, 138, 92), (214, 188, 142), (236, 216, 170)


def smooth(w, h, cell, seed):
    r = np.random.default_rng(seed)
    a = (r.random((max(2, h // cell + 2), max(2, w // cell + 2))) * 255).astype(np.uint8)
    im = Image.fromarray(a).resize(((w // cell + 2) * cell, (h // cell + 2) * cell), Image.BICUBIC)
    return np.asarray(im)[:h, :w].astype(float) / 255 - .5


def paper_array(w, h, seed=3):
    n = smooth(w, h, 24, seed) * .55 + smooth(w, h, 7, seed + 1) * .3 + (rng.random((h, w)) - .5) * .22
    a = np.array(PAPER, float)[None, None] + n[..., None] * np.array((52, 48, 40))
    stain = np.clip(smooth(w, h, 40, seed + 5) - .12, 0, 1)
    a -= stain[..., None] * np.array((60, 62, 55))
    return np.clip(a, 0, 255).astype(np.uint8)


def wood_array(w, h, plank=10, seed=8, dark=1.0):
    y, x = np.mgrid[0:h, 0:w]
    grain = smooth(w * 1, h, 3, seed) * .5 + np.sin((y + smooth(w, h, 16, seed + 1) * 9) * 1.7) * .16
    a = np.array(WOOD, float)[None, None] + grain[..., None] * np.array((60, 42, 26))
    a[(y % plank) == 0] *= .55
    a[(y % plank) == 1] *= 1.18
    joint = ((x + (y // plank) * 23) % 47) == 0
    a[joint] *= .6
    return np.clip(a * dark, 0, 255).astype(np.uint8)


def rgba(a, alpha=255):
    im = Image.fromarray(a).convert('RGBA')
    im.putalpha(alpha)
    return im


def save(im, *path):
    p = os.path.join(*path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p)


def rivet(d, x, y):
    d.rectangle([x, y, x + 2, y + 2], fill=INK)
    d.point([(x + 1, y + 1)], fill=GOLD_L)
    d.point([(x + 1, y), (x, y + 1)], fill=GOLD)


def corner(d, x, y, sx, sy, n=7):
    """an L of gilded iron laid over a corner"""
    for i in range(n):
        for j in range(n):
            if i < 3 or j < 3:
                c = GOLD_L if (i == 0 or j == 0) else GOLD if (i == 1 or j == 1) else GOLD_D
                d.point((x + sx * i, y + sy * j), fill=c)
    d.point((x + sx * 1, y + sy * 1), fill=INK)


# ------------------------------------------------------------- containers: same layout, new skin
def reskin(path, out, corners):
    im = Image.open(path).convert('RGBA')
    a = np.array(im).astype(int)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    grey = (np.abs(r - g) < 9) & (np.abs(g - b) < 9) & (al > 0)
    lum = r
    h, w = lum.shape
    paper = paper_array(w, h).astype(int)
    stops = [(0, INK), (55, (66, 42, 22)), (85, WOOD), (120, (112, 80, 48)), (139, (150, 118, 80)),
             (170, (180, 150, 104)), (198, PAPER), (225, (226, 204, 158)), (255, (246, 224, 170))]
    lut = np.stack([np.interp(np.arange(256), [s[0] for s in stops], [s[1][k] for s in stops]) for k in range(3)], 1)
    new = lut[lum].astype(int)
    flat = (lum >= 190) & (lum <= 205)
    new[flat] = paper[flat]
    slot = (lum >= 134) & (lum <= 144)
    new[slot] += ((rng.random((h, w)) - .5) * 14).astype(int)[slot][:, None]
    a[..., :3][grey] = np.clip(new, 0, 255)[grey]
    out_im = Image.fromarray(a.astype(np.uint8))
    if corners and al[10, 8] > 0:
        pw = 8
        while pw + 1 < w and al[10, pw + 1] > 0:
            pw += 1
        ph = 10
        while ph + 1 < h and al[ph + 1, 8] > 0:
            ph += 1
        d = ImageDraw.Draw(out_im)
        if pw > 100 and ph > 60:
            wood = rgba(wood_array(pw, ph, plank=64, seed=17, dark=.95))
            ring = Image.new('L', (pw, ph), 0)
            rd = ImageDraw.Draw(ring)
            rd.rectangle([1, 1, pw - 2, ph - 2], fill=255)
            rd.rectangle([5, 5, pw - 6, ph - 6], fill=0)
            out_im.paste(wood, (0, 0), ring)
            d.rectangle([4, 4, pw - 5, ph - 5], outline=GOLD_D)
            corner(d, 1, 1, 1, 1); corner(d, pw - 1, 1, -1, 1)
            corner(d, 1, ph - 1, 1, -1); corner(d, pw - 1, ph - 1, -1, -1)
    save(out_im, out)


for p in glob.glob(VAN + '/container/**/*.png', recursive=True):
    rel = os.path.relpath(p, VAN)
    reskin(p, os.path.join(MC, rel), corners='tab' not in rel)
for folder in ('sprites/container', 'sprites/recipe_book'):
    for p in glob.glob(f'{VAN}/{folder}/**/*.png', recursive=True):
        if 'highlight' in os.path.basename(p) and 'slot' in os.path.basename(p):
            continue
        rel = os.path.relpath(p, VAN)
        reskin(p, os.path.join(MC, rel), corners=False)
        if os.path.exists(p + '.mcmeta'):
            shutil.copy(p + '.mcmeta', os.path.join(MC, rel) + '.mcmeta')
for folder in ('sprites/toast', 'sprites/popup', 'sprites/advancements', 'sprites/statistics',
               'sprites/social_interactions', 'sprites/gamemode_switcher', 'sprites/dialog'):
    for p in glob.glob(f'{VAN}/{folder}/**/*.png', recursive=True):
        if Image.open(p).size[0] < 18:
            continue
        rel = os.path.relpath(p, VAN)
        reskin(p, os.path.join(MC, rel), corners=False)
        if os.path.exists(p + '.mcmeta'):
            shutil.copy(p + '.mcmeta', os.path.join(MC, rel) + '.mcmeta')
reskin(VAN + '/advancements/window.png', os.path.join(MC, 'advancements/window.png'), False)
# boss bars keep their colour and gain a gilded rim
for p in glob.glob(VAN + '/sprites/boss_bar/*.png'):
    a = np.array(Image.open(p).convert('RGBA')).astype(float)
    if 'notched' not in p:
        a[0, :, :3] = GOLD
        a[-1, :, :3] = INK
        a[1, :, :3] = a[1, :, :3] * 1.25
        a[:, 0, :3] = GOLD_L
        a[:, -1, :3] = GOLD_D
    save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), MC, os.path.relpath(p, VAN))
reskin(VAN + '/recipe_book.png', os.path.join(MC, 'recipe_book.png'), False)


# ------------------------------------------------------------- widgets
def like(name):
    """a new picture the size of the vanilla one, keeping its stretching rules"""
    p = f'{VAN}/sprites/{name}.png'
    w, h = Image.open(p).size
    if os.path.exists(p + '.mcmeta'):
        os.makedirs(os.path.dirname(f'{MC}/sprites/{name}.png'), exist_ok=True)
        shutil.copy(p + '.mcmeta', f'{MC}/sprites/{name}.png.mcmeta')
    return w, h


def plank(name, trim, light=1.0, iron=True):
    w, h = like(name)
    im = rgba(wood_array(w, h, plank=40, seed=21, dark=light))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=INK)
    d.rectangle([1, 1, w - 2, h - 2], outline=trim)
    d.line([2, h - 3, w - 3, h - 3], fill=(40, 24, 12))
    if iron and w > 20:
        for x0 in (2, w - 7):
            d.rectangle([x0, 2, x0 + 4, h - 3], fill=IRON_D)
            d.line([x0, 2, x0 + 4, 2], fill=IRON_L)
            rivet(d, x0 + 1, 4); rivet(d, x0 + 1, h - 7)
    save(im, MC, 'sprites', name + '.png')


plank('widget/button', GOLD_D)
plank('widget/button_highlighted', GOLD_L, 1.3)
plank('widget/button_disabled', IRON, .55)
plank('widget/slider', (60, 40, 22), .55, False)
plank('widget/slider_highlighted', GOLD_D, .65, False)
plank('widget/slider_handle', GOLD, 1.15, False)
plank('widget/slider_handle_highlighted', GOLD_L, 1.4, False)
for name, trim, light in (('widget/tab', IRON, .5), ('widget/tab_highlighted', GOLD, .7),
                          ('widget/tab_selected', GOLD, 1.0), ('widget/tab_selected_highlighted', GOLD_L, 1.15)):
    plank(name, trim, light, False)


def box(name, fill, edge, inner=None):
    w, h = like(name)
    im = Image.new('RGBA', (w, h), fill)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=edge)
    if inner:
        d.rectangle([1, 1, w - 2, h - 2], outline=inner)
    save(im, MC, 'sprites', name + '.png')


box('widget/text_field', (34, 22, 13, 255), GOLD_D)
box('widget/text_field_highlighted', (44, 29, 17, 255), GOLD_L)
box('widget/scroller', GOLD_D + (255,), INK, GOLD)
box('widget/scroller_background', (36, 24, 14, 230), INK)


def tooltip(name, is_frame):
    w, h = like('tooltip/' + name)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # the picture has an empty margin of nine pixels around the box
    if is_frame:
        d.rectangle([9, 9, w - 10, h - 10], outline=GOLD + (255,))
        d.rectangle([10, 10, w - 11, h - 11], outline=GOLD_D + (255,))
        for x, y in ((8, 8), (w - 11, 8), (8, h - 11), (w - 11, h - 11)):
            rivet(d, x, y)
    else:
        a = wood_array(w, h, plank=100, seed=31, dark=.42)
        im.paste(rgba(a, 244).crop((8, 8, w - 8, h - 8)), (8, 8))
    save(im, MC, 'sprites', f'tooltip/{name}.png')


tooltip('background', False)
tooltip('frame', True)


# ------------------------------------------------------------- hotbar and experience
def hotbar():
    w, h = like('hud/hotbar')
    im = rgba(wood_array(w, h, plank=30, seed=41, dark=.9))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=INK)
    d.line([1, 1, w - 2, 1], fill=GOLD)
    d.line([1, h - 2, w - 2, h - 2], fill=GOLD_D)
    for i in range(9):
        x = 3 + i * 20
        d.rectangle([x - 1, 2, x + 16, 19], fill=(46, 31, 19), outline=(24, 15, 8))
        d.line([x, 19, x + 16, 19], fill=WOOD_L)
    for i in range(1, 9):
        x = 1 + i * 20
        rivet(d, x - 1, 1); rivet(d, x - 1, h - 4)
    corner(d, 1, 1, 1, 1, 4); corner(d, w - 2, 1, -1, 1, 4)
    corner(d, 1, h - 2, 1, -1, 4); corner(d, w - 2, h - 2, -1, -1, 4)
    save(im, MC, 'sprites/hud/hotbar.png')
    w, h = like('hud/hotbar_selection')
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, c in enumerate((INK, GOLD_L, GOLD, GOLD_D)):
        d.rectangle([i, i, w - 1 - i, h - 1 - i], outline=c)
    for x, y in ((0, 0), (w - 3, 0), (0, h - 3), (w - 3, h - 3)):
        rivet(d, x, y)
    save(im, MC, 'sprites/hud/hotbar_selection.png')
    for side in ('left', 'right'):
        w, h = like('hud/hotbar_offhand_' + side)
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        x0 = 0 if side == 'left' else 7
        im.paste(rgba(wood_array(22, 22, 30, 43, .9)), (x0, 1))
        d = ImageDraw.Draw(im)
        d.rectangle([x0, 1, x0 + 21, 22], outline=INK)
        d.rectangle([x0 + 2, 3, x0 + 19, 20], fill=(46, 31, 19), outline=GOLD_D)
        save(im, MC, f'sprites/hud/hotbar_offhand_{side}.png')
    for name, fill in (('experience_bar_background', (44, 30, 18)), ('experience_bar_progress', (190, 214, 82))):
        w, h = like('hud/' + name)
        im = Image.new('RGBA', (w, h), fill + (255,))
        d = ImageDraw.Draw(im)
        if name.endswith('progress'):
            d.line([0, 1, w, 1], fill=(236, 250, 150))
            d.line([0, h - 2, w, h - 2], fill=(116, 140, 40))
        d.line([0, 0, w, 0], fill=GOLD_D); d.line([0, h - 1, w, h - 1], fill=INK)
        for x in range(0, w, 18):
            d.line([x, 0, x, h], fill=INK)
        save(im, MC, f'sprites/hud/{name}.png')


hotbar()


# ------------------------------------------------------------- menu backgrounds
def backing(name, dark, alpha):
    w, h = Image.open(f'{VAN}/{name}.png').size
    save(rgba(wood_array(w, h, plank=16, seed=51, dark=dark), alpha), MC, name + '.png')


backing('menu_background', .5, 225)
backing('inworld_menu_background', .34, 170)
backing('menu_list_background', .3, 150)
backing('inworld_menu_list_background', .3, 140)
backing('tab_header_background', .55, 255)
for name in ('header_separator', 'footer_separator', 'inworld_header_separator', 'inworld_footer_separator'):
    w, h = Image.open(f'{VAN}/{name}.png').size
    im = Image.new('RGBA', (w, h), GOLD_D + (255,))
    ImageDraw.Draw(im).line([0, h - 1, w, h - 1], fill=INK + (255,))
    save(im, MC, name + '.png')

# ------------------------------------------------------------- the mod's own pieces
save(rgba(paper_array(512, 320, 61)), OURS, 'paper.png')
save(rgba(wood_array(512, 320, 12, 62)), OURS, 'wood.png')


def disc(size, outer, mid, inner):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size - 1, size - 1], fill=INK)
    d.ellipse([1, 1, size - 2, size - 2], fill=outer)
    d.ellipse([3, 3, size - 4, size - 4], fill=mid)
    d.ellipse([4, 4, size - 5, size - 5], fill=inner)
    d.arc([1, 1, size - 2, size - 2], 190, 300, fill=GOLD_L)
    return im, d


# the health medallion: a gilded boss with a red heart
im, d = disc(26, GOLD, GOLD_D, (58, 24, 20))
heart = ["..##...##..", ".#**#.#rr#.", "#**rr#rrrr#", "#*rrrrrrrr#", "#rrrrrrrrr#", ".#rrrrrrr#.",
         "..#rrrrr#..", "...#rrr#...", "....#r#....", ".....#....."]
for y, row in enumerate(heart):
    for x, c in enumerate(row):
        if c != '.':
            d.point((7 + x, 8 + y), fill={'#': INK, 'r': (206, 36, 40), '*': (255, 150, 140)}[c])
for x, y in ((11, 1), (11, 22), (1, 11), (22, 11)):
    rivet(d, x, y)
save(im, OURS, 'medallion.png')
# the wax seal that shows unspent points
im, d = disc(30, (140, 28, 26), (108, 18, 18), (158, 34, 30))
for k in range(12):
    a = k / 12 * math.tau
    d.ellipse([14 + 13 * math.cos(a) - 2, 14 + 13 * math.sin(a) - 2, 14 + 13 * math.cos(a) + 2,
               14 + 13 * math.sin(a) + 2], fill=(128, 24, 22))
save(im, OURS, 'seal.png')


def liquid(name, light, body, shade, h):
    a = np.zeros((h, 160, 3), float) + np.array(body)
    a[0] = light
    if h > 3:
        a[1] = (np.array(light) + body) / 2
        a[-2:] = shade
    a += ((smooth(160, h, 4, 71) * 34) + (rng.random((h, 160)) - .5) * 12)[..., None]
    save(rgba(np.clip(a, 0, 255).astype(np.uint8)), OURS, name + '.png')


liquid('fill_health', (255, 128, 106), (186, 30, 36), (108, 12, 20), 9)
liquid('fill_trail', (246, 222, 168), (214, 164, 100), (168, 122, 72), 9)
liquid('fill_hunger', (255, 206, 112), (206, 126, 36), (140, 78, 20), 4)
liquid('fill_saturation', (255, 246, 170), (240, 208, 60), (200, 164, 40), 2)
liquid('fill_stamina', (196, 244, 232), (70, 170, 156), (40, 108, 104), 3)

ICONS = {
    'icon_health': (["..##.##..", ".#rr#rr#.", "#r*rrrrr#", "#rrrrrrr#", ".#rrrrr#.", "..#rrr#..", "...#r#...", "....#...."],
                    {'r': (170, 30, 34), '*': (240, 130, 120)}),
    'icon_melee': (["......##.", ".....#ss#", "....#ss#.", "...#ss#..", ".##ss#...", ".#g##....", "..#g#....", ".#b#g#...", "#b#.##..."],
                   {'s': (170, 176, 186), 'g': (196, 156, 68), 'b': (110, 70, 36)}),
    'icon_ability': (["....#....", "...#v#...", "...#v#...", ".##v*v##.", "#vvv*vvv#", ".##vvv##.", "..#v#v#..", "..##.##.."],
                     {'v': (132, 70, 190), '*': (232, 200, 255)}),
    'icon_cooldown': (["#########", "#ggggggg#", ".#sssss#.", "..#sss#..", "...#s#...", "..# s #..", ".#  s  #.", "#gsssssg#", "#########"],
                      {'g': (196, 156, 68), 's': (226, 190, 110), ' ': (150, 196, 200)}),
}
for name, (rows, pal) in ICONS.items():
    im = Image.new('RGBA', (9, 9), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row[:9]):
            if c != '.':
                im.putpixel((x, y), tuple(INK if c == '#' else pal[c]) + (255,))
    save(im, OURS, name + '.png')

# headings in Roman capitals, painted at twice the size they are drawn
sizes = {}
for name, text, px, colour in (('title_character', 'CHARACTER', 30, (74, 36, 18)),
                               ('title_quest', 'QUEST', 20, (110, 30, 20)),
                               ('title_map', 'DRAGONREACH', 28, (250, 220, 140))):
    f = ImageFont.truetype(FONT, px)
    x0, y0, x1, y1 = f.getbbox(text)
    w, h = x1 - x0 + 4, y1 - y0 + 4
    w += w % 2; h += h % 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((2 - x0 + 1, 2 - y0 + 1), text, font=f, fill=(20, 10, 4, 120))
    d.text((2 - x0, 2 - y0), text, font=f, fill=colour + (255,), stroke_width=0)
    a = np.array(im)
    a[..., 3] = np.where(a[..., 3] > 96, 255, 0)
    save(Image.fromarray(a), OURS, name + '.png')
    sizes[name] = (w, h)
print(sizes)

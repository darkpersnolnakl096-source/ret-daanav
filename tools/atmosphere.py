"""Writes the biome overrides (sky, fog, water and plant colours) on top of the vanilla 1.21.11 biomes.
Usage: python3 tools/atmosphere.py <path to mcmeta 1.21.11-data checkout>"""
import json, os, sys
SRC = sys.argv[1] + '/data/minecraft/worldgen/biome/'
OUT = 'src/main/resources/data/minecraft/worldgen/biome/'

# name: sky, fog, fog start, fog end, water, underwater fog, grass, leaves
SNOW = ('#8fb6e8', '#dcebf8', 30, 320, '#3d7fd6', '#0b2b55', None, None)
LOOK = {
    'desert':        ('#86b7ea', '#ecd29a', 24, 300, '#36b9c6', '#0a5566', None, None),
    'badlands':      ('#86b0e4', '#dd9f73', 24, 320, '#3a9fb0', '#0a4450', None, None),
    'plains':        ('#66a3ff', '#cbe2ff', 80, 600, '#3a8ee6', None, '#84c447', '#5fae32'),
    'meadow':        ('#63b0ff', '#d2ecff', 80, 600, '#31b8e0', None, '#7ecb5a', '#62b848'),
    'savanna':       ('#8ab4ee', '#ead9ae', 50, 460, None, None, None, None),
    'forest':        ('#72a6ee', '#a9c9ae', 16, 260, '#2f86b0', None, '#5fa83a', '#479a2c'),
    'birch_forest':  ('#72a8f0', '#cfe0b4', 20, 300, None, None, '#8fbd55', '#86b345'),
    'flower_forest': ('#7ab0ff', '#e8dcef', 24, 320, None, None, '#72c24c', '#54b03c'),
    'cherry_grove':  ('#8fb8ff', '#f6d5e8', 24, 300, '#5db7ef', None, None, None),
    'dark_forest':   ('#7095c4', '#55735c', 4, 130, '#2c6470', '#0c2b2c', '#3d6b28', '#2f5c20'),
    'old_growth_spruce_taiga': ('#7b9fc8', '#8ea79d', 10, 180, '#2e6f86', None, '#5c8652', '#46704a'),
    'swamp':         ('#8399a8', '#7f9068', 0, 100, '#50683a', '#1f2b12', '#5c6b32', '#4f5f2a'),
    'snowy_slopes': SNOW, 'jagged_peaks': SNOW, 'grove': SNOW, 'frozen_river': SNOW,
    'river':         ('#72a8ff', '#c9e0f5', 60, 480, '#2f9fd8', '#0a3f66', None, None),
    'beach':         ('#6cb0ff', '#d4ecfa', 60, 520, '#2cc3cf', None, None, None),
    'ocean':         ('#69a6ff', '#c2dcf8', 60, 560, '#2486cc', '#083559', None, None),
    'lukewarm_ocean':('#66b4ff', '#cdeef8', 60, 560, '#27cdbd', '#0a6472', None, None),
    'deep_ocean':    ('#5f8fd8', '#a9c3e0', 40, 420, '#1a4f94', '#020f2a', None, None),
}
os.makedirs(OUT, exist_ok=True)
for name, (sky, fog, start, end, water, deep, grass, leaves) in LOOK.items():
    b = json.load(open(SRC + name + '.json'))
    a = b.setdefault('attributes', {})
    a['minecraft:visual/sky_color'] = sky
    a['minecraft:visual/fog_color'] = fog
    a['minecraft:visual/fog_start_distance'] = float(start)
    a['minecraft:visual/fog_end_distance'] = float(end)
    if deep:
        a['minecraft:visual/water_fog_color'] = deep
    e = b['effects']
    if water:
        e['water_color'] = water
    if grass:
        e['grass_color'] = grass
        e.pop('grass_color_modifier', None)
    if leaves:
        e['foliage_color'] = leaves
    json.dump(b, open(OUT + name + '.json', 'w'), indent=1)
print(len(LOOK), 'biomes written')

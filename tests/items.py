from pathlib import Path

ROOT=Path(__file__).parent/'fixtures'
SAMPLES = (ROOT/'samples.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')
DEMOS=SAMPLES+(ROOT/'examples.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')

TOPAZ=(ROOT/'topaz.txt').read_text(encoding='utf-8-sig')
WAND='''Item Class: Wands
Rarity: Magic
Withered Wand
--------
Item Level: 82
--------
{ Prefix Modifier (Tier: 1) }
+3 to Level of all Spell Skills
{ Suffix Modifier (Tier: 1) }
29% increased Cast Speed'''
SPECIAL=(ROOT/'special.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')
DROPS=(ROOT/'drops.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')
CRAFT=(ROOT/"craft_examples.txt").read_text(encoding="utf-8-sig").strip().split("\n\n")
JEWELLERY=(ROOT/'jewellery.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')
RARES=(ROOT/'advanced.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')
BOW=(ROOT/'bowcase.txt').read_text(encoding='utf-8-sig').strip()
MERCILESS='''Item Class: Bows
Rarity: Magic
Merciless Warmonger Bow
--------
Item Level: 82
--------
{ Prefix Modifier "Merciless" (Tier: 1) — Damage, Physical, Attack }
177(170-179)% increased Physical Damage'''
SWORD=(ROOT/'sword.txt').read_text(encoding='utf-8-sig').strip()
SCALPEL=(ROOT/'scalpel.txt').read_text(encoding='utf-8-sig').strip()
WEAK_PREFIX=SCALPEL[:SCALPEL.index('{ Prefix Modifier "Shocking"')]+SCALPEL[SCALPEL.index('{ Suffix Modifier'):]
WEAK_PREFIX=WEAK_PREFIX.replace('Elemental Damage: 18-34 (fire), 4-107 (lightning)','Fire Damage: 18-34 (fire)')
# Historical clipboard fixtures for regression tests only.
REGRESSION_ITEMS=DEMOS[:3]+[SPECIAL[0],DEMOS[4],TOPAZ,WAND,SPECIAL[1],SPECIAL[2]]+DROPS+CRAFT+JEWELLERY+RARES+[BOW,MERCILESS,SWORD,WEAK_PREFIX,SCALPEL]

"""Synthetic clipboard examples. All decisions use the live appraisal engine."""
CASES = (
    ("Normal   /   Low-ranked gloves", """Item Class: Gloves
Rarity: Normal
Adorned Gloves
--------
Energy Shield: 48
--------
Item Level: 82"""),
    ("Normal   /   Endgame bow", """Item Class: Bows
Rarity: Normal
Warmonger Bow
--------
Physical Damage: 82-123
Critical Hit Chance: 5.00%
Attacks per Second: 1.20
--------
Item Level: 82"""),
    ("Normal   /   Chance belt", """Item Class: Belts
Rarity: Normal
Utility Belt
--------
Item Level: 82"""),
    ("Magic   /   One weak suffix", """Item Class: Sceptres
Rarity: Magic
Stoic Sceptre of Recuperation
--------
Spirit: 100
--------
Item Level: 82
--------
{ Suffix Modifier "of Recuperation" (Tier: 3) }
Allies in your Presence Regenerate 19.6 Life per second"""),
    ("Magic   /   Hard-to-replace pair", """Item Class: Amulets
Rarity: Magic
Countess' Solar Amulet of the Sharpshooter
--------
Item Level: 82
--------
{ Implicit Modifier }
+13 to Spirit
--------
{ Prefix Modifier "Countess'" (Tier: 1) }
+50 to Spirit
{ Suffix Modifier "of the Sharpshooter" (Tier: 1) }
+3 to Level of all Projectile Skills"""),
    ("Magic   /   Matching defences", """Item Class: Helmets
Rarity: Magic
Unassailable Kamasan Tiara of Magma
--------
Energy Shield: 176
--------
Item Level: 82
--------
{ Prefix Modifier "Unassailable" (Tier: 1) }
97% increased Energy Shield
{ Suffix Modifier "of Magma" (Tier: 2) }
+40% to Fire Resistance"""),
    ("Magic   /   Open suffix", """Item Class: Bows
Rarity: Magic
Merciless Obliterator Bow
--------
Physical Damage: 211-354
Attacks per Second: 1.10
--------
Item Level: 82
--------
{ Prefix Modifier "Merciless" (Tier: 1) }
175% increased Physical Damage"""),
    ("Rare   /   No strong rolls", """Item Class: Rings
Rarity: Rare
Ember Loop
Ruby Ring
--------
Item Level: 82
--------
{ Implicit Modifier }
+26% to Fire Resistance
--------
{ Prefix Modifier "Sanguine" (Tier: 6) }
+39 to maximum Life
{ Prefix Modifier "Aqua" (Tier: 7) }
+79 to maximum Mana
{ Suffix Modifier "of the Yeti" (Tier: 5) }
+25% to Cold Resistance
{ Suffix Modifier "of the Falcon" (Tier: 5) }
+20 to Dexterity"""),
    ("Rare   /   Five strong rolls", """Item Class: Rings
Rarity: Rare
Night Spiral
Amethyst Ring
--------
Item Level: 82
--------
{ Implicit Modifier }
+10% to Chaos Resistance
--------
{ Prefix Modifier "Flaring" (Tier: 1) }
Adds 17 to 29 Physical Damage to Attacks
{ Prefix Modifier "Virile" (Tier: 1) }
+131 to maximum Life
{ Prefix Modifier "Aqua" (Tier: 7) }
+79 to maximum Mana
{ Suffix Modifier "of Bameth" (Tier: 1) }
+27% to Chaos Resistance
{ Suffix Modifier "of Tzteosh" (Tier: 1) }
+43% to Fire Resistance
{ Suffix Modifier "of the Phantom" (Tier: 1) }
+33 to Dexterity"""),
    ("Rare   /   Possible repair", """Item Class: Rings
Rarity: Rare
Dawn Knot
Gold Ring
--------
Item Level: 82
--------
{ Implicit Modifier }
13% increased Rarity of Items found
--------
{ Prefix Modifier "Flaring" (Tier: 1) }
Adds 17 to 29 Physical Damage to Attacks
{ Prefix Modifier "Virile" (Tier: 1) }
+131 to maximum Life
{ Suffix Modifier "of the Narwhal" (Tier: 6) }
+20% to Cold Resistance
{ Suffix Modifier "of the Phantom" (Tier: 1) }
+33 to Dexterity"""),
)

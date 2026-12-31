# Touchstone Reimagined · PoE 2 appraisal

To pin Touchstone on Windows, launch it with Launch Reimagined.cmd and pin the running window. Unpin any old Python shortcut first. Re-pin after moving the project or changing Python installations.

## Item icons

Equipment, the current Roll Guide item, crafting materials, plan costs and rates use a local URL index in **data/icons.tsv**. Only visible icons are fetched. Requests go to web.poecdn.com or, for missing artwork, cdn.poe2db.tw. The requested URL identifies the artwork. Touchstone sends no clipboard text or trade query with an icon request. Touchstone reads existing thumbnails in **cache/icons** without modifying them. Downloads and repairs go to **cache/local-icons**. Git ignores new files throughout **cache/**, including currency snapshots. Previously tracked thumbnails remain available on a fresh checkout. Set **TOUCHSTONE_OFFLINE_ICONS=1** to use cached images only. The offline smoke test skips icons entirely.

For smooth resizing and WebP support on a fresh checkout, run **python -m pip install --target .deps -r requirements.txt**. Tk can display PNGs without Pillow. See [artwork sources](docs/TRADE_NOTICE.txt).

## Project layout

Run **Launch Reimagined.cmd** or use **python app.py** from this folder. The secondary launchers are in **GearCollector** and **InfiltratorPilot**. Run **python -m unittest discover** and **python app.py --smoke** for offline checks.

- **touchstone/ui** contains the desktop interface, interactive examples and typography.
- **touchstone/appraisal** parses gear, evaluates rolls and matches equipped gear.
- **touchstone/crafting** contains plans, pivots, recovery and saved sessions.
- **touchstone/services** handles rates, trade checks and Craft of Exile links.
- **data** holds reference tables and the anonymous equipped snapshot. **cache** stores local market rates.
- **assets/fonts/Jost** bundles [Jost Book and Bold](https://github.com/indestructible-type/Jost) under the [SIL Open Font License](assets/fonts/Jost/OFL.txt). Windows loads them privately. Rates use Consolas for column alignment.
- **tests** contains the regression suite and clipboard fixtures. **docs** holds attribution.
- **GearCollector** and **InfiltratorPilot** are standalone companion tools with their own launchers.

## Equipped gear evidence

Use advanced item text. **High value base** on magic gear and **High value** on rares flag preservation priorities. Open **Details** and expand **Why these rolls matter** for the pair, tier counts, base frequency and build fit. A badge suggests checking comparable listings before committing currency. Prices, profitability and the probability of rolling a modifier are unknown.

The Roll guide has an ascendancy picker. Expand **More pairs** for defence variants and weapon set II. Ascendancy selection only filters the guide. Appraisal uses shared equipment and set I across all ascendancies.

The 30 December 2026 Conquerors of Wraeclast snapshot has 100 characters per ascendancy. A pair needs both natural families on one item. Each character counts once per pair and equipment pool. Support requires 20 rare wearers, 10 matching wearers excluding mirrored and extra-pool gear, and 5 with both T1–T2 under the same exclusions. Equipped totals can include finished crafts. Unlabelled weapon sets, untiered Fists of Stone and unresolved modifiers are excluded from natural pairs. Skill labels describe the most frequent first reported skill among matches.

High-value magic bases require an A/B endgame base, explicit tiers and a hard-to-replace roll such as Spirit, movement speed or skill levels. A standalone T1 of those kinds can qualify. Rare equipment needs corroboration from other rolls. Family depth matters. Easier additions such as resistances alone cannot earn the badge. These are conservative heuristics and do not assume any modifier is impossible to craft.

In Craft plans, build targets use other effects observed on matching items without mirror or extra-pool markers. Counts here are item counts. Recopy after each completed group. A newly supported pair can change the target and offer a shorter Premium finish. Prices, slot checks, stop conditions and the existing weapon checkpoints still apply. Reveal choices depend on what the game offers.

The bundled aggregate in `data/equipped.json.gz` contains no character identifiers. Rebuild from local Gear Collector profiles with `python GearCollector/build_equipped.py` from each project, then restart the app. Rebuilding replaces the snapshot with the currently saved sample. Keep the bundled snapshot if you have no collector records.


Launch with Launch Reimagined.cmd. This directory has its own code, reference data and rate cache. Run one clipboard watcher at a time to avoid duplicate updates.

## Last prefix or stop

Try Examples → Loath Scalpel at either checkpoint or copy a matching rare directly. On preferred endgame weapons with verified high elemental damage with attacks, attack speed and local crit chance (all T1–T2, at least one T1), a T4–T5 damage prefix can leave one last chance. The app prices one Omen of Sinistral Exaltation and one Greater Exalted Orb. The suggested ceiling is the lowest of 30 ex, 0.1 div and your remaining limit. Missing or stale rates pause the recommendation. This is a spending heuristic, not a profit forecast.

Two weak damage prefixes alongside the elemental scaling fill all three prefixes. Vendor and leave the suffix alone. A stronger hit calls for comparing DPS instead. After a final attempt the guided plan ends. Undo only rewinds local history.

## Adaptive weapon plans

Try Examples → Molten Shortsword → Craft plans. A preferred high-level magic weapon with explicit T1–T2 elemental damage with attacks and local crit chance can start with Greater Essence of Haste on supported weapon types. Budget stops after one forced prefix. Switch to Premium to carry the confirmed steps forward. Copy the full item after each group.

A strong flat element changes the next target to a different element. A physical hit instead suggests the complementary physical roll if your build can use it. Both use a prefix omen, which cannot force a stat. You can instead leave the last prefix open and try one suffix, or end the plan without spending more. Unknown or weak results pause. Costs use current rates per planned attempt and exclude the base and repairs. Save and resume include the route choice.

An attack ring that gains a second strong attack damage type or a Spirit and skill-level amulet that gains strong energy shield can also pivot. Check the early reveal price at the four-roll checkpoint. Restore full route remains available before committing.

## Reference tabs

Roll guide starts with example prefix and suffix pairs for the gear type. The current defence type can narrow the options. Existing rolls do not determine these examples. Equipped pairs show usage across the collected builds.

Search Crafting library across all families or click a family to browse it. Right-click a slot and filter the natural pool, then click a family to expand its levels. Roll details, possible rolls and Why? close on focus loss. Copy and save confirmations are temporary. Rates shows the market timestamp.

## Reading an appraisal

**Why?** opens the full decision, restrictions and roll explanations. Click the verdict to copy it. Click a roll to inspect the original affix and range, or right-click a slot to browse natural rolls. Properties and implicit effects follow the roll grid.

Gold **Exceptional** marks a standout. Mint **Strong** marks a desirable high tier and **Combo** identifies a contributing roll in a recognised combination. **Useful** marks a relevant supporting tier. **Off target** depends on the equipment profile. **Low tier** and **Mismatch** flag weak or conflicting rolls. **Verify** means more evidence is needed. Labels describe contribution only. They never indicate a safe removal or a guaranteed sale.


## From drop to decision

* **Equipment** keeps the verdict and roll inspection together. Other tabs use the space for the task at hand.
* **Craft plans** compares the first action, estimated total and stopping point. Open **Full plan** to inspect all groups or adjust materials before starting.
* **During crafting**, the next group and its cost come first. Remaining cost includes that group. The optional guided limit is a manual remaining allowance. Update it after spending. Advanced instead deducts confirmed tracked costs from its total cap.
* **After copying**, a weak result brings recovery forward. Full plan remains available for reference. On a mismatched copy, verify the item before doing anything else.
* **Advanced** keeps eligible actions and risks visible. Expand cost breakdowns for retry scenarios or refills and Show risks to inspect blocked operations.

## Roll guide

Open **Roll guide** next to Crafting library, or choose Roll guide from Why? to inspect the copied class. Select **All types** to search across equipment. Search by class, modifier, affix name or build. Try **Merciless bow** and **Golem Thirst** in Examples.

The guide and appraisal share one rule table. Each entry checks the class, side, T1, actual effect and natural item level. A natural unlock is independent of the A/B and level 75 crafting cutoff. Advanced needs explicit tier information for a single-roll exception. Unverified exceptional values should be checked in game. Restricted items remain subject to the normal safeguards.

**Magic + rare** means the roll can justify checking either item by itself. **Magic • rare if fractured** requires the rare roll to be locked to qualify alone. **Magic only** requires a supporting combination on a rare. A weak second magic affix can make resale preferable. Normal recipes and strong combinations can still qualify without a listed exception.

## Advanced crafting on existing rares

Choose **Examples → Fractured gloves • repair** or **Rare ring • whittling**, then **Craft plans → Start Advanced**. For real items use English advanced modifier descriptions. New rare equipment plans require an A or B base at item level 75+ and either an exceptional roll for that slot or at least three relevant T1–T2 rolls with a compatible combination. These are conservative preferences for this filter. A finished item may still be worth a price check on a lower-ranked base. A lone T1 utility roll does not justify repairs. Try **Examples → Golem Thirst • vendor**. The stricter entry filter does not cancel a pinned Advanced session after a miss.

1. Set a total limit in Exalted Orbs. For profit, use the smaller of your available funds and a conservative estimate of the finished sale price minus what you could sell the base for now. Reserve a margin for failure. Prices are replacement costs from the league exchange.
2. Read P1–P3 and S1–S3. Locked means fractured. Keep is your preference only. Release only rolls you accept losing. Slot numbers follow the current copy, and all preferences reset to Keep after each change.
3. **Repair** compares random and side-specific removal, targeted desecration removal and Whittling. **Replace** compares Chaos Orbs, supported essences and one selected Forgemark. **Finish** compares additions and reveals. **Catalysts** estimates weighting from zero quality on rings and amulets. **Fracture** is a random, irreversible lock on eligible ordinary rares. Compare a pre-fractured base first.
4. Choose **Track this step** before spending. Follow the selected group once in game. Copy again after the full operation with advanced descriptions. For a reforge, copy after the bench. For a reveal, copy after choosing. A mismatch pauses tracking. Recopy the correct result. End the plan and inspect separately if a real outcome differs from the preview.
5. Check History and remaining funds. Save writes local item text, selections and estimates. Resume replays the changes. Cancel selection and Undo affect local tracking only. If a replacement looks identical or cannot be verified, its cost is missing. Reduce your cap for untracked attempts and extras such as Omen of Abyssal Echoes.

An isolated removal means a single candidate under the displayed assumptions. Verify actual eligibility, crafted capacity, modifier levels, active omens and preview in game. Whittling uses the lowest eligible modifier level from uniquely matched local natural names, sides, descriptions and tiers. Tied rolls are all exposed. Unknown levels disable it. The snapshot can lag patches. The app cannot detect your inventory, activation, distinct identical items, sale values, actual purchases or success probabilities. Attempt multiples are scenarios only.

Try releasing P1 on the glove example. A plain Orb of Annulment risks critical chance. The prefix-only option isolates life. Compare **Replace** for a guaranteed critical damage suffix if the crafted slot is available. On the ring, release S1 to see why Whittling can isolate a low-level modifier where suffix annulment cannot.

References for advanced planning include [Omens](https://poe2db.tw/us/Omen), [Fractures](https://poe2db.tw/us/Fractured_Modifiers), [Hysteria](https://poe2db.tw/us/Essence_of_Hysteria), [Breach](https://poe2db.tw/us/Essence_of_the_Breach), [Forgemarks](https://poe2db.tw/us/Stackable_Currency) and the [attack glove discussion](https://www.reddit.com/r/pathofexile2crafting/comments/1ytfcbu/attack_gloves_crafting/).

## Guided crafting

1. Copy your starting item with advanced descriptions enabled. Open Craft plans and choose Start Budget or Start Premium before changing it. The ilvl 81 Ancestral Tiara is also in Examples.
2. Leave Watch clipboard on or use Paste update. Complete each numbered group together in game. For example, activate 2a, use 2b, then copy once. Touchstone never performs the craft. It infers the outcome from one new explicit modifier and cannot see which currency or omen you used.
3. Keep the plan pinned while inspecting updated Equipment. The starting route, completed rolls and remaining estimate stay available. Unrelated or conflicting copies pause advancement. Undo update only rewinds local history. End plan returns to ordinary appraisal.
4. Save writes a local JSON file containing the starting item and accepted copies, including any notes in the text. Resume in Craft plans rechecks those copies against the current rules. Save again after changes. Unsaved sessions close with the app. No file is saved automatically.

The budget tiara route stops after the resistance essence. Switch route continues the same item on Premium without counting the essence twice. The helmet guide distinguishes a weak roll that blocks a family from an unrelated miss that leaves flat ES possible. Open **Bad roll** inside a step for recovery costs, what to protect and when to stop. Hover over a currency name to see its effect and unit price. Try the attack ring and skill amulet under Examples.

* Set remaining budget to the smaller of your spare funds and plausible increase in value. Leave room for failure. This manual comparison resets on resume or a new appraisal. Update it after spending. Totals estimate one pass through the selected materials. They exclude optional repairs and repeated attempts.
* Compare the premium route with and without life catalysts when available. Choose Preserved or Ancient on eligible gear, or Altered for a ring, belt or amulet. Ancient sets minimum modifier level 40. The available tiers depend on the family.
* After a premium checkpoint on an eligible three- or four-mod rare with room on both sides, Bad roll offers an early prefix or suffix reveal. Restore full route remains available until the reveal is recorded. Save includes the selected materials and early finish.
* Copy after a targeted removal of a desecrated modifier to reopen that step. An ordinary removal can destroy the starting combination. Stop and reappraise separately if any original roll changes. The guide cannot verify activation, odds or the price of your finished item. No guided routes for flasks or charms.

Material details at https://poe2db.tw/us/Stackable_Currency .

Use Copy for the current view, verdict or original item text. Choose Select text for a selectable version of the card. Clicking the verdict text copies it. In plans, rates and the library, select text and use Ctrl+C. Granted skills are equipment properties and do not consume affix slots.

Recovery references include https://poe2db.tw/us/Omen and https://poe2db.tw/us/Desecrated_Modifiers .

## New in 3.2

The three main decisions are Vendor, Price-check and Craft. Review, Identify first and Excluded handle uncertain or unsupported cases. This is a high-selectivity filter. It cannot enforce a numeric sale threshold without reliable sale data. A lonely high tier or an open slot no longer qualifies a rare for resale by itself. A combination such as skill levels, Spirit and supporting stats can justify a check even with lower tiers. Listing notes are ignored.

Right-click a filled or vacant Equipment slot to inspect its side. Search by effect, family or name. All levels expands the ordinary roll ranges. Escape closes the window. Preferred reflects build preferences, not sales or odds. Occupied uses an unambiguous English affix name within that side and class. Unmatched, special or unnamed rolls may block additional families. The displayed values are reference ranges, not predictions. Full or locked slots are for comparison only.

The offline pools.json snapshot contains 63 PoE2DB tables. Body armour, helmets, gloves and boots use the defence lines to select the attribute variant, falling back to requirements when necessary. Incomplete text, unusual bases or modified defences can yield the wrong variant. Check the table identifier in the window. Flask and charm availability is unverified. Special-only sources such as essences and desecration are excluded. Table source https://poe2db.tw/us/Modifiers . Individual source pages use https://poe2db.tw/us/ followed by the table identifier.

Corruption enhancements and implicits are displayed outside the six explicit slots. Budget and Premium exclude restricted starting items. Advanced handles verified fractured, crafted and revealed desecrated rolls on supported rares. Fracture locks the affected roll. A current desecration prevents repeat desecration and that roll cannot be fractured. Ordinary modification is restricted on corrupted, sanctified and mirrored items. Check special exceptions in game before using currency.

References include https://poe2db.tw/us/Corrupted_Items , https://poe2db.tw/us/Fractured_Modifiers , https://poe2db.tw/us/Desecrated_Modifiers , https://poe2db.tw/us/Mirrored_Items and https://poe2db.tw/us/Sanctified_Items .

Close any running copy and double-click Launch Reimagined.cmd. Python 3.10+ and Tk are required. Pillow is optional for icon rendering. Start with python app.py for diagnostics. Run python -m unittest -v for engine and route tests, or python app.py --smoke for a hidden interface check.

## Mapping

Pin the panel and select Watch clipboard. Copy a single English item in game with Ctrl+C. Pause stops watching. Paste item or Ctrl+V also works while paused. Use advanced item descriptions so the game supplies the slots, tiers, names and roll ranges. Exclusive fullscreen may obscure a pinned window. The Examples menu includes your Topaz Ring, a synthetic caster wand, a tiara, your first two drops and the supplied ilvl 81 Storm Locket, a screenshot-based Fang Talisman, a sample minion amulet and the reconstructed Maelstrom Guardian (assumed ilvl 82).

Equipment shows core stats, implicits, blue prefixes and violet suffixes. T? means the tier could not be verified or is not applicable. “game” uses the copied tier and “range” uses a local table. Basic text may merge multiple modifiers or split a hybrid. Unassigned lines and uncertain slots warrant a fresh advanced copy. Blank slots on restricted items do not imply that crafting is allowed.

## Verdicts

The app reads Documents/My Games/Path of Exile 2/Shadow 1.0 starter.filter on startup without modifying it. Explicit rare equipment and jewellery lists become A through D in order of endgame base tier. Economy lists can promote plain or magic items by item level. The tool does not emulate every filter condition. Class-wide fallback entries remain unranked. bases.json is a fallback snapshot of 423 named bases. Run python -m touchstone.appraisal.ranking to regenerate it when the filter has the same format.

* A/B bases get priority. C/D generally skip new investment. Finished equipment can still merit a price check.
* Vendor means skip for these crafting targets. On understood, ranked magic equipment a T5 or weaker affix normally disqualifies the item. Standout T1 movement, levels, projectile or spirit combinations may deserve a resale check. An attack roll plus cast speed on a ring fails the strict compatibility test. Check sockets, salvage and niche uses before selling. Nothing is sold automatically.
* Craft includes starting, augmenting and budget routes. Price-check means compare the item as-is before spending. Review remains for insufficient evidence, unusual modifiers, restricted items or uncertain combos. Confidence refers to interpretation only. Unique items are excluded.

## Spending

Craft plans compares two alternatives when supported. Each price includes one attempt through the listed steps, counting owned materials at replacement cost. Costs exclude the base, repairs, retries, finishing and failed attempts beyond this path. One-roll routes stop when the next decision depends on the result. Recopy after each change. Confirm the preview before spending. The plan does not know your build, sale prices or probabilities.

For a decision, subtract the as-is sale value from the plausible finished sale value. Skip if even that difference falls short of remaining costs. Allow extra margin for misses. Do not follow a premium plan merely because it is available. If premium catalyst advice appears, it budgets 20 units on a zero-quality rare. Check actual quality gain and stop at 20%. Catalysing consumes the quality.

Plans cover supported ordinary weapons, armour, off-hands and jewellery, selected open rares and basic jewels. Full or restricted items, flasks, charms and uncertain cases do not receive speculative repair plans. Crafting library offers 388 searchable summaries. Examples of slot-dependent effects are selective. Special event items, every socketable variant and every crafting system are not exhaustively covered. Check seasonal changes against in-game text.

## Rates and privacy

Touchstone checks the official GGG PoE 2 hourly digest at launch and every hour. Rates has a single refresh button. A completed hour is reused until the next digest. Times are local. Failed requests retain cache/market.json. Old snapshots are flagged in the pricing tabs. Older manual.json and exchange.json files are ignored. The hourly currency refresh never sends equipment or searches for listings.

The market uses the exact league in rules.json, independent of Amsterdam or other gateways. Each number is the traded Exalted volume divided by the traded volume of the other currency. Only direct pairs from that hour are shown. Missing values are flagged. The 83 tracked materials are a subset of the reference. The displayed averages are not executable quotes.

Clipboard watching starts paused. While enabled it checks the Windows sequence number every 350 ms and reads changed text locally. Only explicit copy actions write to the clipboard. Craft history stays in memory unless you choose Save.

## Editing and sources

Edit equipment.json for general priorities, rules.json for specialist recipes, profiles.py for combinations, plans.py for stricter verdicts and recipes, and library.json for material descriptions. Restart after edits. English-only matching and selected tier ranges cannot cover every variant. The target is 1.0.1 with some tables from 1.0.0b.

* https://www.pathofexile.com/developer/docs/reference#currencyexchange and https://web.poecdn.com/api/currency-exchange/poe2/ for hourly data.
* https://kvan7.github.io/Exiled-Exchange-2/quick-start explains interactive trade filters. See docs/TRADE_NOTICE.txt for attribution of the English stat mapping.
* Build targets and crafting examples from https://brandon-van-zyl.github.io/poe2-crafting-guide/recipes/weapon-caster/ , https://brandon-van-zyl.github.io/poe2-crafting-guide/recipes/jewellery/ , https://brandon-van-zyl.github.io/poe2-crafting-guide/recipes/jewels/ and https://mobalytics.gg/poe-2/builds/resurrect-chayula-ice-shot .
* Equipment data from https://metabot.gg/en/path-of-exile-2/mods/ including sceptres, boots, helmets, rings, amulets and chest armour. The initial brief provides additional preferences. These are heuristics, not measurements of completed sales.
* Currency and material checks from https://poe2db.tw/us/Stackable_Currency , https://poe2db.tw/us/Essence , https://poe2db.tw/us/Omen , https://poe2db.tw/us/Rune and https://poe2db.tw/us/Soul_Core .

## Equipment view in 3.1

Properties, requirements, sockets, enhancements and implicits appear in separate groups. Magic equipment still has only one prefix and one suffix. Rare only indicates future capacity. Open indicates a current vacancy. The app recognises Fractured, Desecrated and Sanctified markers in English modifier headers and item states. A global state does not identify a particular affected affix. Special gear receives no automatic spending plan. Sanctified cases were tested with synthetic copies only.

For ordinary amulets, +3 to all melee, minion, spell, projectile or trap skills is a top natural roll at ilvl 75+. Sceptres can naturally reach +4 to minion skills at ilvl 78+. Compare the blue base before adding a roll. References include https://metabot.gg/en/path-of-exile-2/mods/amulets and https://metabot.gg/en/path-of-exile-2/mods/sceptres .

## Market Check

Choose Market Check in the sidebar or under a Price-check verdict. The league comes from data/rules.json. Adjust the base, rarity and minimum item level. Only checked affixes use the optional Min and Max fields. Minimums start near 90% for single values or at the exact value for small rolls. Blank fields leave that bound open. Unmapped lines are disabled. The preview keeps the original item until you reopen it for another item.

Arrows compare numerical rolls on each listing with the original item. Added damage uses the average of its endpoints. An equals sign means equal values and a dash means there is no direct comparison. The countdown on Search uses the shared cooldown. HTTP errors identify whether the search or the listing fetch failed.

For rings, Any ring searches across bases with different implicit modifiers. Leave it off to match the named base.

When selected rolls expand to more than seven trade filters, Touchstone matches one source per roll. It prefers the copied source when mapped and otherwise uses ordinary explicit rolls where available. This keeps all selected minimums and maximums but may omit items with equivalent rolls from other sources. Reduce the selection to include more variants. Seven is a local threshold, not a guaranteed server limit.

Only Search sends the selected filters. One click makes one anonymous search and at most one fetch of ten price-sorted matches. The browser link opens that result separately. No background trade polling, credentials, whispers or automatic retries. Asking prices can be stale and do not establish sale value. The website interface is undocumented and may reject requests or change. See https://www.pathofexile.com/developer/docs before distribution.

Reimagined sets a 5-second local search cooldown. Both editions share deadlines and a three-minute result cache under %LOCALAPPDATA%/Touchstone/trade.sqlite. Server limits and Retry-After can extend the wait. Other tools and browser traffic may also use your IP quota. Results include item data and prices, excluding seller identities and contact tokens.

### Comparing market rolls

The listing cards use the copied item's natural modifier pool. A tilde marks an estimate from the affix name or value range. A question mark means the source, side or tier could not be resolved. Trade listings can combine multiple modifiers into a single stat. Treat inferred tiers as estimates. The trade preview uses the copied item's own tiers when available.

## Base Buying

Select Weapons, Armour or Jewellery, then choose Search trade on a card to run that one preset. The search uses the same manual request, cooldown, result cache and Open on trade link as Market Check. Opening a category makes no trade requests. The presets use A/B bases, an item level of at least 80 and two natural modifiers. Skill levels target T1, other rolls generally target T2 or higher. Added damage uses the average of the displayed lower endpoints. Numerical thresholds cannot guarantee the listing tier. Usage counts refer to the modifier pair across that rare equipment pool, regardless of base or tier.

## Six-affix references

Craft plans ranks observed combinations by the rolls they preserve, then reference completeness, weapon set and sample support. A blue **Craft** row is a matched essence outcome. A green **Well** row is a possible desecration reveal. Missing natural rolls show the best tier available at the copied item level. Five-roll references leave the sixth unknown and cannot be pinned as six-roll goals. Secondary weapons are labelled. The target is an example, not a promise that every roll can be forced.

[Coverage by equipment and source](docs/CraftingTargets.md) includes the limits of the sample. Rebuild the anonymous targets and report with `python GearCollector/build_targets.py` from the local profiles. The offline source table in `GearCollector/target_sources.tsv` links observed effects to equipment-compatible [essences](https://poe2db.tw/us/Essence) and [Well effects](https://poe2db.tw/us/Desecrated_Modifiers). Check these rules again after balance changes. A C-number marker identifies a crafted effect. A bare C, rune, allocation or implicit is never promoted to an explicit roll. Fracture alone does not grant another affix.

When a special target needs a destructive replacement or an uncertain reveal, the path can end after the first verifiable step. The estimate covers the steps shown only. Reappraise the result before spending more.

### Working with a target

Use the left and right arrows to browse targets before starting a plan. Copy source preserves the clipboard item text. Copy target exports the intended rare with kept rolls and new ranges labelled. Choose Copy > Copy both in the sidebar for a single comparison to share. Market Check above either card opens an editable search for that item. Repeated stats such as two sources of increased Energy Shield use a combined minimum. Review the filters and press Search manually.

Starting Budget or Premium remembers the displayed target. After a complete numbered group, copy the changed item in game and choose Paste result. Clipboard watching and Ctrl+V also work. Touchstone checks the item identity and expected change, then compares the accepted rolls with the selected goal and other observed combinations. View alternative lets you inspect another compatible target. Use target updates the comparison goal and does not change the crafting steps. Follow the route and budget warnings before spending. A matching sample does not predict resale value. Save the plan to retain your goal and checkpoints between sessions.

## Relative modifier tiers

Equipment and Possible rolls use the same local pools.json snapshot. T2/8 means second best out of eight natural tiers, including tiers above the item's level. Shared exclusion groups can contain several distinct effects. The roll you have is Occupied and incompatible alternatives are Blocked.

For general appraisal, T1 is strong on a multi-tier family. T2 counts as strong with four or more tiers, useful with three and low with two. T3 can support a combination if a weaker tier exists. A single tier gives no automatic strength bonus. Build priorities, exceptional modifiers and specific combinations still apply. These are crafting heuristics, not probabilities or sale prices.

The game tier is preserved. Unmatched or ambiguous effects have no denominator. Existing appraisal rules still apply to recognised special rolls. Unknown high-tier effects and missing information can still require Review. The database does not guarantee coverage of new patches, crafted effects or every special source.

## Craft of Exile

Click Craft of Exile to open the displayed item or current crafting checkpoint in your browser. This sends the item text in the URL to beta.craftofexile.com and can leave it in browser history. The trade Note and subsequent lines are omitted. No background requests or changes to the clipboard. Check the imported modifiers before simulating. [Import documentation](https://beta.craftofexile.com/developers)

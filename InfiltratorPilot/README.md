# Touchstone · Infiltrator pilot

Run **Launch Infiltrator.cmd** in either project. Both versions use the same local sample. The pilot opens the Conquerors of Wraeclast Infiltrator leaderboard in an isolated WebView2 window. Stay signed out and keep the site in English. If a privacy prompt appears, use your preferred settings.

- Click **Next** on the Touchstone bar. It opens the first unsaved link in the displayed list, one user click per profile. No automatic navigation or extra API requests. The site's own profile navigation also works if present.
- Leave the pointer off the gear for a few seconds. Wait for **Saved** or **Updated**. The reader temporarily displays tooltips and waits for tiers. **Retry** reads the current page again. **List** returns to the filtered leaderboard. The list can change over time.
- Click **Report** for the current snapshot, including individual item text and same-item combinations. Click Report again after more profiles. Review 3–5 characters before expanding. Neither edition's appraisal rules are changed.

The pilot saves up to 100 distinct character paths using hashed filenames. It does not distinguish two characters belonging to the same player. Only the displayed equipment grid is inspected. Jewels, charms, flasks and alternate weapon sets are outside the pilot. A profile needs at least five readable main slots. The report keeps only rare items and matches tier-labelled effects to the local pool. It skips ambiguous, unlabelled, merged or special effects where identifiable. Some crafted sources can look like normal tiers. This is observational data from equipped items. It does not prove a pair was rolled on a magic item, which item sold, or its price.

Local folder is %LOCALAPPDATA%\Touchstone\Infiltrator. Profiles contains JSON snapshots with level, skill labels and equipment, without raw character or account names. The isolated Browser directory may contain normal browsing history and site storage. Infiltrator.html is a local report. No uploads or shared server.

This Windows pilot uses the WebView2 runtime and existing x86 Microsoft Office Power Query WebView2 assemblies on this computer, plus Python and the parent Touchstone natural.py and pools.json. The launcher compiles Pilot.cs locally with .NET Framework when Pilot.exe is absent. Re-run build.cmd to recompile. No Office DLLs are distributed. Offline navigation checks use node test_reader.cjs.

[poe.ninja's published desktop app guidelines](https://poe.ninja/docs/api)

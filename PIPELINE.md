# Pipeline notes (for contributors)

Working files, not needed to play. Everything player-facing is in the README and the Releases page.

## Layout

| Path | What |
|---|---|
| `localization_workspace/00_file_audit.md` | Recon: pak layout, locres/locmeta locations, fonts, gate risks |
| `localization_workspace/04_game_context.md`, `04b_corpus_speaker_notes.md`, `character_cards.yaml` | World, cast, voices, gender evidence |
| `localization_workspace/05_glossary.csv` | Frozen terminology (200+ terms) |
| `localization_workspace/06_arabic_style_guide.md` | Split-register decision (elevated lore فصحى vs plainer UI/tutorial), locked rules |
| `localization_workspace/04_final_corpus.jsonl` | Final merged Arabic corpus, 9,751 rows, per-row provenance |
| `localization_workspace/review_findings/` | Dual-model semantic review findings |
| `localization_workspace/scripts/` | Numbered pipeline scripts (corpus → batches → QA → fonts → patches) |
| `localization_workspace/installer/` | .NET 8 WinForms installer source |
| `localization_workspace/release/payload/` | The six shipped mod files |
| `localization_workspace/release/dist/` | Nexus texts and media |

## Facts

- Game: Mortal Shell II, Steam AppID `2584270`, install dir `Sparta`, UE5 cook, legacy unencrypted paks (no AES).
- Text: `MortalShell2/Content/Localization/Game/<culture>/Game.locres` — 9,751 keys, 15 shipped cultures; Arabic added as the 16th via a `Game.locmeta` append (`60_patch_locmeta.py`).
- Delivery: six loose files in `MortalShell2\Content\Paks\` — `pakchunk9998-Windows_P.{pak,ucas,utoc}` + `zzz_ArabicLang_P.{pak,ucas,utoc}`. No original file modified.
- Fonts: SST Arabic merged as Arabic-only sub-typeface routing (no base font replaced); vertical metrics restored and descender clipping fixed (`80–85_*.py`).
- Language persistence: `92_patch_settings_save_languages.py` patches the settings save object so the Arabic choice survives restarts.
- RTL: menus/inventory mirrored; tab bars pinned LTR (`93_pin_tab_bars_ltr.py`).

## Stages (numbered scripts)

1. `01_build_corpus.py` tag corpus (English source; fr/es/it exports cross-referenced for gender/number)
2. `100_build_batches.py` context-rich batches → primary draft → editorial pass
3. `140_build_review_chunks.py` → dual-model semantic review → `150_apply_findings.py`
4. `50_mechanical_fix.py` deterministic sweep · `40_qa_validate.py` blocking validator
5. `130_assemble_final.py` merge with provenance (`120_provenance_audit.py`)
6. Fonts `80–85`, locmeta `60`, language BP/save patches `90–93`, glossary enforcement `91`
7. Pack + installer: `installer/` (.NET 8, self-contained single file; payload = the six mod files)

## Rebuilding

Needs the game installed (Steam), `repak`, UnrealLocres, UAssetGUI, Python 3 with `fontTools`. Game files, extracted assets and built binaries are not committed.

Installer: `cd localization_workspace/installer && dotnet publish -c Release -r win-x64 --self-contained -p:PublishSingleFile=true -p:EnableCompressionInSingleFile=true -o publish` after regenerating `payload.zip` from `release/payload/` (without compression the exe is ~139 MB instead of ~65 MB).

## Updating after a game patch

The mod overrides two compiled packages (`BP_UIO_Language`, `SpartaSettingsSaveObject`) and ships a copy of `DefaultEngine.ini` (v1.0-v1.4 also overrode up to 16 widget packages to undo layout mirroring; see "No layout mirroring" below). A game patch can change any of them, and a stale copy crashes the game. Last rebased onto build 27142411 (2026-12-08 Hotfix 3, v1.7) with `173_update_b27142411.py` (build 26640691, 2026-11-17, was rebased with `172_update_b26640691.py` but never released on its own): both patches left `BP_UIO_Language`, `SpartaSettingsSaveObject`, `scriptobjects.bin` and `Game.locmeta` byte-identical, so the zzz container is reused unchanged and only `pakchunk9998` is rebuilt (new ar-MA locres + `DefaultEngine.ini`, whose only stock change was the BugSplat `DataRouterUrl`). The two patches added 330 keys (Solomon shell, Overlevel stats, HDR, lute stone, endgame/NG+ Ruk lines); 292 were translated fresh into `b26640691_inputs/` and `b27142411_inputs/new_strings_*.json`. Before that, build 26315250 (2026-10-31, v1.6, `171_update_b26315250.py`): that patch added `GetSaturationValue` to `SpartaSettingsSaveObject`, so the v1.5 copy crashed with `Failed to find function GetSaturationValue`; `BP_UIO_Language` and `Game.locmeta` were unchanged; 400 new strings (photo mode, Ruk map dialogue, Solomon's notes) were translated into `b26315250_inputs/new_strings_b26315250.json`. The previous payload (build 25005568) is kept in `release/payload/`.

1. Hardlink the stock `global`/`pakchunk*` `.utoc/.ucas/.pak` into a scratch folder (so the mod's own files are excluded) and `retoc to-legacy -f <asset> --version UE5_6 --no-shaders` the five assets into `src_<build>/`; the whole folder is needed so `scriptobjects.bin` is produced.
2. Diff stock vs previous: assets, `Game.locmeta`, `DefaultEngine.ini`, English `Game.locres` keys.
3. Re-patch from the new sources: `90` (Language BP, byte splice, check its offsets), `94_swap_settings_save_ptbr.py` (settings save: same-length in-place `pt-BR`→`ar-MA` key swap; NEVER grow that bytecode, a 16th map entry crashes the game in `execLocalVariable`, verified on 25478144). Mappings `MS2` still round-trips new builds byte-for-byte; check that first.
4. `170_update_b25478144.py`: new strings/overrides, tag-parity check, locres import, corpus sync. `DefaultEngine.ini` = new stock + the text/layout block after `t.Streamline.Reflex.Enable=0` (`Slate.DefaultTextFlowDirection=0`, `Slate.EnableLayoutLocalization=0`, `Slate.ShouldFollowCultureByDefault=0`, with comments; source `localization_workspace/b25478144_inputs/DefaultEngine.ini`).
5. `retoc to-zen --version UE5_6 <stage> zzz_ArabicLang_P.utoc` (stage root holds the new `scriptobjects.bin`), `repak pack --version V11 -p 97545662` for the loose pak (give a full `.pak` output path). `pakchunk9998-Windows_P.pak` (19 files: config, locmeta, ar-MA locres, fonts) is packed the same way from `pak9998_stage_b25478144/` (v1.5 stage: the v1.4.4 pak unpacked + the new `DefaultEngine.ini`).
6. Test by launching the game with the full mod (it crashed ~15 s after launch when broken; fixed builds stay up). Bisect crashes by parking `pakchunk9998_*`/`zzz_*` files and by building partial containers with `retoc to-zen -f <asset>`.

## No layout mirroring (v1.5)

v1.0-v1.4 turned on `Slate.EnableLayoutLocalization=1` + `Slate.ShouldFollowCultureByDefault=1`, which mirrors every Inherit panel under ar-MA (menus, HUD, map, prompts). Each mirrored screen then needed its own patch to undo the parts that broke (scripts `93b`, `96`-`99`, `101`-`104`, documented in the sections below). The owner's requirement is Arabic text, right-aligned, on the English layout, so v1.5 sets both to 0 and drops all 16 widget packages (each was verified to contain only `FlowDirectionPreference` pins or button swaps, which would now point the wrong way). Arabic still right-aligns: `Slate.DefaultTextFlowDirection=0` (Auto) gives Arabic lines an RTL base direction, and `FTextLayout::CalculateLineViewVisualJustification` turns `Left` into visual right for those lines (UE 5.6). Trade-off: sentences assembled from several widgets (e.g. a prompt `[HOLD] (A) : text`) follow the English widget order. The container is back to 2 packages (`zen_stage_v15_b25478144/`). The sections from "Map pans backwards" to "In-game HUD" describe the retired mirrored design.

## Cutscene subtitles (engine canvas path)

Cutscene VO lines are SoundWave `Subtitles` cues (StringTable text), drawn by Unreal's canvas subtitle renderer, not by any widget (`SubtitleFontName` = `Trajan_Pro_SemiBold_Font_Subtitles`). It lays text out left-to-right with no bidi, so logical Arabic comes out mirrored. Only two tables feed it: `ST_WakeUpLevelSequence` and `ST_ShellKeeperIntroLevelSequence` (15 short lines). `scripts/170_update_b25478144.py` ships those strings pre-shaped (Presentation Forms-B) in visual order via `scripts/arabic_visual.py`; the corpus stays logical. Needs `pip install arabic-reshaper` (use a venv). Animatic subtitles (`ST_InitialAnimatic`/`ST_EndingAnimatic`) use `WBP_Subtitle_Base` (a normal TextBlock) and are left alone. Other widgets (`WBP_HUD_Dialogue` rich text) render normally.

## Map pans backwards under Arabic (render-transform mirroring)

Slate negates a widget's render-transform X translation (and rotation) when it is arranged under a right-to-left flow. The shipped `Slate.ShouldFollowCultureByDefault=1` makes default-flow widgets RTL under ar-MA, so anything moved with `SetRenderTranslation` pans/slides backwards horizontally. The world map pans `WBP_MapBase.Overlay_Root` that way (`WBP_MGT_WorldMap.UpdateOffset`). `scripts/96_pin_map_pan_ltr.py` pins `Overlay_Root` and its parent `ScaleBox_Root` to LeftToRight (property-only; adds the `WBP_MapBase` package to the zzz container). Other widgets that animate via render transforms (rotating markers, sliders) may need the same pin if reported.

## Level-up screen: overlap, reversed brackets, arrows (mirrored layouts built for LTR)

Under RTL flow Slate mirrors panel arrangement but not images or glyphs. `WBP_Tooltip_Requirement` (the "Gloom (owned/required)" bar) overlays a Fill-aligned name box and a right-aligned numbers box, built for LTR, so mirroring stacks them on one side (overlap) and the separate `(` / `)` TextBlocks come out as `)4360(`. In `WBP_Progression_Harbinger`, row `HorizontalBox_98` (Level 10 > [< 11 >]) uses static arrow images, so mirrored they point at the old level and the buttons point inward. `scripts/97_pin_levelup_ltr.py` pins `WBP_Tooltip_Requirement.ScaleBox_Main` and `WBP_Progression_Harbinger.HorizontalBox_98` to LeftToRight (property-only). Rule of thumb: any widget that mixes arrows/brackets/fixed-side alignment and was designed LTR is a candidate for the same pin.

## Inventory filter strip

**Final v1.4 design.** Do not pin `ScrollBox_InventoryFilter` or its wrappers (`Overlay_InventoryFilter`, `RetainerBox_InventoryFilter`): the strip then scrolls the wrong way, the selected tab leaves the view and no highlight shows (video test 2026-10-07). Left mirrored, the tabs run right to left (All at the right) and scrolling/highlight work. Only `HorizontalBox_0` (the `[LT][strip][RT]` icon row) is pinned (`scripts/98_pin_inventory_filter_ltr.py`) so LT sits on the left and RT on the right. With a mirrored strip LT would step right, so `scripts/99_swap_inventory_filter_shoulders.py` byte-patches `BP_HorizontalBoxContainer.HandleInput` (same length) to swap the deltas for the inventory-top legend only. Gotcha: `EInterfaceInput` entries are not in numeric order; `NewEnumerator6/7` (what `WBP_IL_Inventory_Top` listens to) are values 11/12, so read the enum asset's Names tuples. Main/Options tab bars use values 9/10 and are untouched. UAssetGUI re-saving `BP_HorizontalBoxContainer` drops class-level data, so patch its stock `.uexp` bytes directly. The container is 9 packages (the 8 above plus `BP_HorizontalBoxContainer`); `retoc to-zen` output is not byte-reproducible.

## Retainer boxes, mask materials and per-screen input remaps (v1.4.1)

- **Retainer boxes reset flow direction.** A `RetainerBox` is a Slate invalidation root; an invalidation root whose root widget is `Inherit` restarts at the culture direction when `Slate.ShouldFollowCultureByDefault` is on (UE 5.6 `SlateInvalidationRoot.cpp`, `PaintInvalidationRoot`), so a `FlowDirectionPreference` set above a retainer does not reach inside it (the inventory and fast-travel tab rows stay right-to-left whatever their parents say). Pin inside the retainer only if you accept that horizontal `ScrollBox` scroll-into-view then misbehaves (v1.4 inventory test).
- **Mask materials are not mirrored.** `WBP_MGT_FastTravel.RB_Map` overlaps the panel by design and hides the overlap with its `EffectMaterial` fade (`MI_FastTravelMapMask`). Mirrored, the hard edge landed on the menu. `scripts/101_pin_fasttravel_ltr.py` pins the root (`ScaleBox_Main`) LTR so frame, slides (`Anim_FadeIn`, `Anim_ToggleMapMode`) and mask match English (panel left, map right). v1.4.2 then handed only the list back to `Culture`, and the test still showed the map over the menu: the map's faded edge covers the panel's right ~200 units, and English nudges the header and list 90 units toward it (`ScaleBox_UserScale_Header/_Content` X=+90) because left-aligned text leaves that edge empty. Right-aligned Arabic starts there. v1.4.3 sets the whole column `VerticalBox_Main_Left` to `Culture`, so the nudge mirrors to -90 (list 180 units clear of the map), pins the region-tab icon row `HorizontalBox_0` LTR directly (LB left), and keeps `ScaleBox_UserScale_Prompts` on `Culture`. Root pins do propagate in game: the v1.4 video shows `WBP_Tooltip_Requirement` (root-pinned by 97) in LTR order.
- **Per-screen LB/RB remap.** The fast-travel region tabs (RTL inside `RetainerBox_Filters`) use values 9/10, shared with the Main/Options tab bars, so the shared delta table cannot change. Instead the screen's own listener `WBP_IL_FastTravel_Filter` gets an `InterfaceInputs` override `{NewEnumerator4: IA_Menu_Right_Secondary, NewEnumerator5: IA_Menu_Left_Secondary}`; `WBP_InputListener` broadcasts the map key whose value is the triggered action, so LB sends +1 (next tab, leftwards). The instance is a RawExport: unversioned header fragments `0x0207 0x0201 0x031F` (#7 AcceptedInputs, #9 InterfaceInputs, #41 unchanged), map = NumKeysToRemove 0, Num 2, (FName key, FPackageIndex) pairs; two InputAction imports added and listed in the export's CreateBeforeSerialization deps.
- **Two-panel screens and confirmation prompts.** `scripts/102_pin_progression_and_prompts_ltr.py`: `WBP_MGT_Progression.HB_Menu` LTR (Harbinger/LB panel left, Shell/RB panel right; panel contents back to `Culture`, `Overlay_Left/Right` stay LTR for their slide-in), and `ScaleBox_Options` LTR in `WBP_ConfirmationPrompt_Default/_Requirement/_ShellStory` (d-pad left/right were reversed). `_MultiOptions` is handled by `scripts/103_multioptions_arrows.py`: its strip stays RTL inside `RB_Options`, so the arrows' mirrored positions already match their meaning (LeftArrow = previous = rightwards); only their images (`Direction`, rotation-based, not mirrored by Slate) are swapped, and its listener gets the same per-window map override (left/right primary) so the d-pad moves the way it is pressed.
- **UAssetGUI and BP-class instances.** It decodes an instance of a Blueprint widget class (listeners, arrow buttons) only when that class asset and its dependencies sit beside the file under the same `Content` tree (missing ones are listed in `OtherAssetsFailedToAccess`); alone, those exports load as `RawExport`. It cannot write them back once decoded, so edit them raw and use a decode beside the class assets as the check. Unversioned layout: uint16 fragments (skip | 0x100 last | values << 9), the values, then a 4-byte trailer.
- The container is 18 packages. Game-extracted sources: `ft_b25478144/`, `ui2_b25478144/`, `hud_b25478144/` (not committed).

## In-game HUD (v1.4.4)

`WBP_Player_HUD` places its groups on `CanvasPanel_Player_HUD_Primary`. Canvas anchors are not mirrored (`SConstraintCanvas` has no flow handling), so each group stays in its corner under Arabic, but the render-translation nudges flip: `ScaleBox_AbilityIndicators` X=+120, `ScaleBox_Currency` X=+100, and `WBP_AbilityIndicators` adds +400/+300/+200/+100 per slot, so the item slots slid toward the middle and ran reversed. `ProgressBar` also flips its fill under RTL, and the status icons sat at the bars' far end. `scripts/104_pin_hud_ltr.py` pins `CanvasPanel_Player_HUD_Primary` LTR and hands `ScaleBox_BossHealth`, `ScaleBox_EffectBars` and `ScaleBox_ContexualPrompt` back to `Culture` (unchanged from before). `WBP_AbilityIndicator` and `WBP_Player_HUD_Currency` have an `InvalidationBox` at the root; a caching invalidation panel is an invalidation root and restarts at the culture direction unless its first child has its own preference (`SInvalidationPanel::GetRootWidget` is child 0), so `SizeBox_AbilityIndicator` and `VerticalBox_0` are pinned LTR directly. `CanvasPanel_Player_HUD_Secondary` (dialogue, notifications, prompts) is untouched; its `ScaleBox_NotifySmallContainer` has X=-370, which RTL turns into +370 (check small notifications if reported). Parse each target alone: with another target's class asset beside it, UAssetGUI decodes that instance and cannot write it back.

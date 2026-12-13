# Third-party assets

Every downloaded free asset is logged here: name | URL | licence | author | files used.

| Name | URL | Licence | Author | Used for |
|---|---|---|---|---|
| Sparse Grass (Poly Haven `sparse_grass`, 1k diffuse JPG -> 1024 8-bit RGB PNG) | https://polyhaven.com/a/sparse_grass | CC0 | Amal Kumar | Content/Textures/T_GrassLawn.png - area material `grass` (Yard_Lawn, Front_Lawn) and `pasture` (Ground), tiling 200 cm (R25) |
| Sand 01 (Poly Haven `sand_01`, 1k diffuse JPG -> 1024 8-bit RGB PNG) | https://polyhaven.com/a/sand_01 | CC0 | Rob Tuytel | Content/Textures/T_SandRing.png - area material `sand` (SandRing), tiling 150 cm (R25) |
| Dark Planks (Poly Haven `dark_planks`, 1k diffuse JPG -> 1024 8-bit RGB PNG, rotated 90 deg so the boards run vertical) | https://polyhaven.com/a/dark_planks | CC0 | Rob Tuytel | Content/Textures/T_CabinSiding.png - area material `wood_cabin` (Cabin_Body, both gables, Gable_Wall_R), tiling 200 cm = the 2 m scan (R26) |
| Roofing Tiles 015 A (ambientCG `RoofingTiles015A`, 1K-JPG zip, Color map -> 1024 8-bit RGB PNG) | https://ambientcg.com/view?id=RoofingTiles015A | CC0 | Lennart Demes (ambientCG) | Content/Textures/T_RoofShingle.png - area material `shingle` (Cabin_Roof_L/R, Cabin_SidePorch_Roof), tiling 290 cm = the 2.9 m asset size (R26) |
| Weathered Brown Planks (Poly Haven `weathered_brown_planks`, 1k diffuse JPG -> GREY luminance, high-passed (48 px wrap-padded Gaussian removed) -> 1024 8-bit RGB PNG) | https://polyhaven.com/a/weathered_brown_planks | CC0 | Dimitrios Savva (photography), Rico Cilliers (processing) | Content/Textures/T_DeckPlanks.png - area material `wood_deck` (Deck, Deck_Steps, Porch_Floor, Porch_Steps), tiling 180 cm = the 1.8 m scan (R27) |
| Old Planks 02 (Poly Haven `old_planks_02`, 1k diffuse JPG -> 1024 8-bit RGB PNG; T_FenceRail is the same image rotated 90 deg) | https://polyhaven.com/a/old_planks_02 | CC0 | Rob Tuytel | Content/Textures/T_FencePost.png - materials `fence_wood` (all fence posts) + `wood_post` (StrikePost_1-3); Content/Textures/T_FenceRail.png - `fence_rail` (all fence rails, grain along the rail); tiling 200 cm = the 2 m scan (R27) |
| Gravel (Poly Haven `gravel`, 1k diffuse JPG -> 1024 8-bit RGB PNG) | https://polyhaven.com/a/gravel | CC0 | Dimitrios Savva (photography), Rico Cilliers (processing) | Content/Textures/T_GravelDrive.png - area material `gravel` (GravelDrive), tiling 200 cm = the 2 m scan (R28) |
| Rock Wall (Poly Haven `rock_wall`, 1k diffuse JPG -> 1024 8-bit RGB PNG) | https://polyhaven.com/a/rock_wall | CC0 | Charlotte Baglioni (photography), Dario Barresi (processing) | Content/Textures/T_ChimneyStone.png - area material `fieldstone` (Chimney, Chimney_Base), tiling 200 cm = the 2 m scan (R28) |
| Weathered Planks (Poly Haven `weathered_planks`, 1k diffuse JPG -> 1024 8-bit RGB PNG, used raw) | https://polyhaven.com/a/weathered_planks | CC0 | Dario Barresi (processing), Dimitrios Savva (photography) | Content/Textures/T_PorchWood.png - area materials `wood`, `wood_sun`, `wood_porch` (all porch/pergola timber, gate, plum stumps, dummy arms, bag frame), tiling 200 cm = the 2 m scan (R29) |
| Clean Pebbles (Poly Haven `clean_pebbles`, 1k diffuse JPG -> 1024 8-bit RGB PNG, used raw) | https://polyhaven.com/a/clean_pebbles | CC0 | Charlotte Baglioni (photography), Dario Barresi (processing) | Content/Textures/T_RingPebbles.png - area material `stone_ring` (RingStone_1-56, the sand-ring pebble band), tiling 200 cm = the 2 m scan (R32) |
| Ultimate Stylized Nature Pack (Quaternius; NormalTree_1/2/3.fbx + Bush.fbx + Bush_Large.fbx imported headless to /Game/Meshes/Nature/SM_*; pack leaf/bark PNGs kept under Content/ThirdParty but UNUSED - flat calibrated tints preferred) | https://quaternius.com/packs/ultimatestylizednature.html | CC0 | Quaternius | Content/ThirdParty/QuaterniusStylizedNature/ - mesh objects: orchard rows + big trees (SM_NormalTree_1/2/3 cycled), willows (SM_NormalTree_2), fence-line bushes + lobes (SM_Bush); replaces sphere crowns (R30) |
| Brawler Animations (Free) | Fab, SainDeveloper (owner downloaded as Unity package) | verify licence on the Fab listing | SainDeveloper | assets_src/brawler_animations: 24 FBX fight clips (Atk_P_1/2, Atk_K_1/2, Fight_Idle, Guard_Idle/Hit, Hit_F/B, Quickstep_F/B, Walk_F/B, Grab_* set) + Armature.fbx mesh |
| Tom Hollow low-poly character | owner downloaded (tomhollow_glb.zip) | see assets_src/tomhollow/TomHollow_GLB/TomHollow_ReadMe.txt | Tom Hollow | assets_src/tomhollow: 1.8 m, UE5 Mannequin bone names, 3482 tris, 11 anims, Manny-retarget ready |
| Rigged stick man | owner downloaded (free_pack_stick_man_rigged.glb) | unknown, check | unknown | assets_src/misc: placeholder rigged figure |
| MetaHuman Creator base (female) | owner downloaded, 482 MB, left in C:/Users/Ubermoc/Downloads/mhc_base.mhpkg (not copied) | Epic MetaHuman licence | Epic | import through the MetaHuman plugin, not by hand |

## Tools, plugins, MCP servers, apps

| Name | Source | Licence/cost | What it does |
|---|---|---|---|

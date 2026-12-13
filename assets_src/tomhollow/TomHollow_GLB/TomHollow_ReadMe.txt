TomHollow - low poly character

CONTENTS
- Unreal Engine project (5.4+, content only): Content/TomHollow
  Meshes, Materials, Textures, Animations, Rig: SK_TomHollow (LOD0-LOD2), SKEL_/PA_ (skeleton, physics asset),
  11 animations (A_TomHollow_*), M_PaletteCharacter + MI_TomHollow_V01, MI_TomHollow_V02, MI_TomHollow_V03, textures.
  Maps/Overview: every animation, LOD and color variant laid out with labels.
- FBX: SK_TomHollow.fbx (LOD0), SK_TomHollow_LOD1/LOD2.fbx, A_TomHollow.fbx (all animations), PNG textures.
- GLB: TomHollow.glb (LOD0, all animations, textures embedded).

LODs: LOD0 3482 tris, LOD1 1740 tris, LOD2 869 tris
Height: 1.8 m. Animations (30 fps): Attack_01, Death, Hit, Idle, Jump_Land, Jump_Loop, Jump_Start, Run, Run_InPlace, Walk, Walk_InPlace.
Clips with an _InPlace pair have Enable Root Motion on.

SKELETON
UE5 Mannequin bone names, A-pose, IK bones (ik_foot_*, ik_hand_*) included and unweighted.
Extra bones: weapon_r, weapon_l (prop holders in the palms; the character comes without a weapon).

RETARGETING FROM UE5 MANNY
Rig/IK_TomHollow and Rig/RTG_Manny_to_TomHollow are ready. The source side uses Demo/Mannequin (a copy of SKM_Manny_Simple with IK_Mannequin), so the retargeter works without other content.
To retarget your Manny animations: right-click them > Retarget Animations, pick RTG_Manny_to_TomHollow, or set your own Manny mesh as the source preview mesh.

MATERIAL
3 color variants, one material instance each over M_PaletteCharacter: MI_TomHollow_V01, MI_TomHollow_V02, MI_TomHollow_V03. V01 is the base palette T_TomHollow_Palette, V02.. use T_TomHollow_Palette_V02.. with the same layout. To switch a variant, set its instance on the skeletal mesh. The palette textures are 32 px: each cell is one color zone, recolor by painting a cell.

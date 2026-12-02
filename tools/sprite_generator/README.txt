ENEMY SPRITE GENERATOR (skeletal animation)
===========================================
Draws and animates the 9 enemies/boss: skeleton, zombie, ghoul, bone_archer, wraith, undead_knight,
necromancer, grave_king, slime. Every frame is posed from a real skeleton (legs swing, arms and weapons
swing, bodies lean/lunge/fall), so walk and attack animations genuinely move.

  pip install pillow numpy
  python build.py ../../assets/sprites_out        # writes *_sheet.png + _defs_enemies.json
  copy the sheets over assets/sprites/ and the JSON entries into scripts/sprite_defs.gd

specs.py = colours / gear of each character      anims.py = every walk / attack / death motion
Player and NPC sheets are NOT made here (see tools/reference_sheet).

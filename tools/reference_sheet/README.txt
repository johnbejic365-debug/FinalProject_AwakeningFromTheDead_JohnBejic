REFERENCE SHEET -> GODOT SPRITE SHEETS
=====================================
assets/reference/character_sheet.png is the character sheet all characters were built from.
These scripts cut every character out of it and rebuild assets/sprites/*_sheet.png and scripts/sprite_defs.gd.

  pip install pillow numpy scipy
  python build_sheets.py

Player: every frame (idle, walk, run, light/heavy attack incl. slash, dodge, hurt, defeat, jump) is the real
        frame from the reference sheet.
NPCs / enemies / boss: the reference sheet only has ONE pose of each, so their idle / walk / attack / hurt /
        death animations are made from that pose (breathing, bobbing, leaning, flash, falling over).
        To use hand-drawn frames later: paint them into the same *_sheet.png (same rows/frame size) or
        edit scripts/sprite_defs.gd - no code changes needed.
NOTE: the 9 enemies/boss are no longer cut from the reference. They are drawn and skeleton-animated by
      tools/sprite_generator/ (build_sheets.py skips them). The old reference-cut enemy sheets are kept in
      assets/sprites/old_reference_cut/ in case you want them back.

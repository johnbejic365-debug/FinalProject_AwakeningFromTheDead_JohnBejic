extends RefCounted
## Loads data/game_config.json - gameplay numbers and story text that used to be hard-coded.
## Edit the JSON in any text editor (or Godot's script editor). Missing keys fall back to the defaults in the scripts,
## so you can delete anything you don't want to change. A broken JSON file is reported in the Output panel and ignored.

const PATH := "res://data/game_config.json"
static var _cfg: Dictionary = {}
static var _loaded := false


static func _load() -> void:
    _loaded = true
    _cfg = {}
    if not FileAccess.file_exists(PATH):
        return
    var f := FileAccess.open(PATH, FileAccess.READ)
    if f == null:
        return
    var parsed = JSON.parse_string(f.get_as_text())
    if parsed is Dictionary:
        _cfg = parsed
    else:
        push_warning("game_config.json is not valid JSON - using built-in defaults")


## A whole section of the file (e.g. "player"), or {} when absent.
static func section(name: String) -> Dictionary:
    if not _loaded:
        _load()
    var v = _cfg.get(name, {})
    return v if v is Dictionary else {}


## One value of a section, or `fallback` when the key is missing.
static func value(sec: String, key: String, fallback):
    var s := section(sec)
    return s[key] if s.has(key) else fallback


## A text line. `fallback` is used when the key is missing or empty.
static func text(key: String, fallback: String) -> String:
    var s := str(section("text").get(key, ""))
    return s if s != "" else fallback


## Merge per-key overrides from the JSON into a defaults table (used for the enemy KINDS table).
static func merged_table(sec: String, defaults: Dictionary) -> Dictionary:
    var over := section(sec)
    var out := {}
    for k in defaults.keys():
        var row: Dictionary = defaults[k].duplicate()
        if over.has(k) and over[k] is Dictionary:
            for kk in over[k].keys():
                row[kk] = over[k][kk]
        out[k] = row
    return out


## ---- Final scene (Undead Warrior <-> Elder Marlock) - data/final_dialogue.json ----
const DIALOGUE_PATH := "res://data/final_dialogue.json"
static var _dlg: Dictionary = {}
static var _dlg_loaded := false


## The whole final_dialogue.json, or {} when missing / broken (the scripts then use their built-in lines).
static func final_dialogue() -> Dictionary:
    if not _dlg_loaded:
        _dlg_loaded = true
        _dlg = {}
        if FileAccess.file_exists(DIALOGUE_PATH):
            var f := FileAccess.open(DIALOGUE_PATH, FileAccess.READ)
            if f != null:
                var parsed = JSON.parse_string(f.get_as_text())
                if parsed is Dictionary:
                    _dlg = parsed
                else:
                    push_warning("final_dialogue.json is not valid JSON - using built-in lines")
    return _dlg


## One text value of final_dialogue.json; `fallback` when the key is missing or empty.
static func final_text(key: String, fallback: String) -> String:
    var v := str(final_dialogue().get(key, ""))
    return v if v != "" else fallback

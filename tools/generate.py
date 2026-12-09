"""Generates every file of SCSAB Foreign Investment (add-on for Supply Chain Semi-Auto Builder).

Run from anywhere:  C:\\Python313\\python.exe tools\\generate.py
Building types match the ones Supply Chain Semi-Auto Builder expands at home.
Every planned building gets its own per-type state variables, so several buildings in one
foreign state can be expanded at once (like the domestic expansion does).
"""
from pathlib import Path
import hashlib
import os
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
# Source files that exist only where the game / SCSAB are installed. When they are missing the
# generator falls back to the copies already embedded in the generated files.
VIC3_GAME_DIR = os.environ.get("VIC3_GAME_DIR", "C:/Program Files (x86)/Steam/steamapps/common/Victoria 3/game")
SCSAB_DIR = os.environ.get("SCSAB_DIR", "C:/Program Files (x86)/Steam/steamapps/workshop/content/529340/3357811223")
BOM = "\ufeff"
NL = "\\n"  # a literal backslash-n for .yml strings

TYPES = """food_industry textile_mill furniture_manufactory glassworks tooling_workshop paper_mill
shipyard chemical_plant explosives_factory synthetics_plant steel_mill motor_industry
automotive_industry electrics_industry arms_industry artillery_foundry munition_plant
rye_farm wheat_farm rice_farm maize_farm millet_farm vineyard livestock_ranch
coffee_plantation cotton_plantation dye_plantation opium_plantation tea_plantation
tobacco_plantation sugar_plantation banana_plantation silk_plantation rubber_plantation
coal_mine iron_mine lead_mine sulfur_mine gold_mine logging_camp fishing_wharf
whaling_station oil_rig art_academy port railway""".split()
TYPES = ["building_" + t for t in TYPES]
# Version + local time of the last change, shown in the panel so a hot reload is easy to spot.
# A literal (edit it with every change): regenerating does not rewrite the .yml by itself.
BUILD = "v1.20.1 8 Dec 16:20"


# ---------------------------------------------------------------- SCSAB dependency guard
# This add-on REPLACEs / copies parts of Supply Chain Semi-Auto Builder. When SCSAB_DIR exists,
# hash the SCSAB files we depend on and compare with the pinned hashes below, so a workshop
# update that changes them is noticed before the copied railway effect or the replaced planner
# silently drifts. Paste the printed dict here (only possible where SCSAB is installed).
# Pass --accept-scsab to continue after reviewing a change.
SCSAB_SHA256 = {
    "common/journal_entries/zw_scsab_je.txt": "21e3acf6f9d3033bda9f14733a893663cfb8c23cfce61a674b76b97bacf2eb1c",
    "common/script_values/zw_scsab_values.txt": "7d401e8bf7ef411e14def735b68f2c841899a62791271112cc5499c4ced6c02d",
    "common/scripted_effects/zw_scsab_effects_3_railway.txt": "a10999a70f34c396428a36d8e16d997878c324615c870fa414362afb16cc733e",
    "common/scripted_effects/zw_scsab_effects_5_supply_chains.txt": "a60a80bf41540ff1c542c26ff6ef6667d1d03657972555fbab27f4ea79ab25f6",
    "common/scripted_triggers/zw_scsab_triggers_building_type.txt": "0ec4b722d0f3192bff7e0a392a457a95a1c745510f8830efba4c5d63295b7346",
}
SCSAB_IDENTIFIERS = ("zw_effect_scsab_expand_building", "zw_trigger_scsab_building_type",
                     "zw_value_scsab_wanted_construction_num", "zw_value_scsab_state_available_labor")


def _scsab_hashes(base):
    files = {"common/scripted_effects/zw_scsab_effects_3_railway.txt"}
    for f in sorted(base.glob("common/**/*.txt")):
        try:
            text = f.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            continue
        if any(re.search(r"^[ \t]*(?:\w+:)?" + re.escape(i) + r"\s*=", text, re.M) for i in SCSAB_IDENTIFIERS):
            files.add(f.relative_to(base).as_posix())
    out = {}
    for rel_name in sorted(files):
        f = base / rel_name
        if f.is_file():
            out[rel_name] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def _scsab_guard():
    base = Path(SCSAB_DIR)
    if not base.is_dir():
        return
    found = _scsab_hashes(base)
    if not SCSAB_SHA256:
        print("SCSAB_SHA256 = {")
        for k, v in found.items():
            print(f'    "{k}": "{v}",')
        print("}")
        print("SCSAB_SHA256 not pinned yet: paste the dict above into tools/generate.py")
        return
    changed = sorted(k for k in set(found) | set(SCSAB_SHA256) if found.get(k) != SCSAB_SHA256.get(k))
    if changed:
        print("SCSAB files differ from the pinned hashes:")
        for k in changed:
            state = "missing" if k not in found else ("new" if k not in SCSAB_SHA256 else "changed")
            print(f"  {k} ({state})")
        if "--accept-scsab" not in sys.argv:
            print("Review the change, then re-run with --accept-scsab (and update SCSAB_SHA256).")
            sys.exit(2)
        print("--accept-scsab given: continuing")


_scsab_guard()


def short(t):
    return t[len("building_"):]


WRITTEN = set()


# PROD = True strips every debug_log line (the prod branch sets this).
PROD = False


def write(rel, text, bom=True):
    # Rewrite in place and only when the content changed, never delete and recreate:
    # the game's debug-mode file watcher reloads modified files but not new ones.
    p = ROOT / rel
    WRITTEN.add(p.resolve())
    if PROD and rel.endswith(".txt"):
        # prod build: no zwfit log lines
        text = "".join(l for l in text.splitlines(True) if not l.lstrip().startswith("debug_log ="))
    p.parent.mkdir(parents=True, exist_ok=True)
    data = ((BOM if bom else "") + text).encode("utf-8")
    if p.exists() and p.read_bytes() == data:
        return
    p.write_bytes(data)
    print("updated", rel)


def each(fmt, sep="\n"):
    return sep.join(fmt.format(t=t, s=short(t)) for t in TYPES)


# ---------------------------------------------------------------- metadata
write(".metadata/metadata.json", """{
  "name": "SCSAB Foreign Investment",
  "id": "raymond.scsab_foreign_test",
  "version": "1.20.1",
  "supported_game_version": "1.15.*",
  "short_description": "Adds foreign investment to Supply Chain Semi-Auto Builder's Supply Chains Management.",
  "tags": ["Utilities"],
  "relationships": [ { "rel_type": "load_after", "id": "3357811223", "display_name": "Supply Chain Semi-Auto Builder", "resource_type": "mod" } ],
  "game_custom_data": { "multiplayer_synchronized": false }
}
""", bom=False)

# ---------------------------------------------------------------- journal entry inject + button
write("common/journal_entries/zwfit_je_inject.txt", """# Adds the foreign scope selector and status list to Supply Chain Semi-Auto
# Builder's "Supply Chains Management" journal entry, without editing that mod's files.
INJECT:je_zw_expand_buildings = {

	widget = {
		gui = "gui/zwfit_widgets.gui"
		name = "widget_zwfit_workers"
		container = "custom_widget_container_2"
	}

	# Planning runs once a month, on SCSAB's own monthly pulse (it calls the replaced
	# zw_effect_scsab_expand_building). No extra pulse here.
}
""")

write("common/scripted_buttons/zwfit_buttons.txt", """# Six mutually exclusive buttons for the whole expansion:
# Off, Domestic only, Subjects only, My market, Outside my market, Everywhere.
# Every setting but Off turns SCSAB's own toggle (zw_var_expand_building) on so its labor and
# building-type options apply; zwfit_nodom leaves domestic buildings out; zwfit_mode picks the
# foreign countries (1 subjects, 2 my market, 3 outside my market, 4 everywhere).
zwfit_set0_button = {
	name = "zwfit_set0_button"
	desc = "zwfit_set0_button_desc"
	selected = { zwfit_combo = 0 }
	possible = { NOT = { zwfit_combo = 0 } }
	effect = {
		custom_tooltip = zwfit_set0_button_desc
		hidden_effect = {
			# any switch drops the current foreign plans; the next monthly run replans for the new setting
			zwfit_clear = yes
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] SETTING Off (before: [THIS.GetCountry.MakeScope.ScriptValue('zwfit_combo')|0])"
			if = { limit = { has_variable = zwfit_set } remove_variable = zwfit_set }
			if = { limit = { has_variable = zw_var_expand_building } remove_variable = zw_var_expand_building }
			if = { limit = { has_variable = zwfit_mode } remove_variable = zwfit_mode }
			if = { limit = { has_variable = zwfit_nodom } remove_variable = zwfit_nodom }
		}
	}
}

zwfit_set1_button = {
	name = "zwfit_set1_button"
	desc = "zwfit_set1_button_desc"
	selected = { zwfit_combo = 1 }
	possible = { NOT = { zwfit_combo = 1 } }
	effect = {
		custom_tooltip = zwfit_set1_button_desc
		hidden_effect = {
			# any switch drops the current foreign plans; the next monthly run replans for the new setting
			zwfit_clear = yes
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] SETTING Domestic only (before: [THIS.GetCountry.MakeScope.ScriptValue('zwfit_combo')|0])"
			set_variable = { name = zwfit_set value = 1 }
			set_variable = { name = zw_var_expand_building value = 0 }
			if = { limit = { has_variable = zwfit_mode } remove_variable = zwfit_mode }
			if = { limit = { has_variable = zwfit_nodom } remove_variable = zwfit_nodom }
		}
	}
}

zwfit_set2_button = {
	name = "zwfit_set2_button"
	desc = "zwfit_set2_button_desc"
	selected = { zwfit_combo = 2 }
	possible = { NOT = { zwfit_combo = 2 } }
	effect = {
		custom_tooltip = zwfit_set2_button_desc
		hidden_effect = {
			# any switch drops the current foreign plans; the next monthly run replans for the new setting
			zwfit_clear = yes
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] SETTING Subjects only (before: [THIS.GetCountry.MakeScope.ScriptValue('zwfit_combo')|0])"
			set_variable = { name = zwfit_set value = 2 }
			set_variable = { name = zw_var_expand_building value = 0 }
			set_variable = { name = zwfit_mode value = 1 }
			set_variable = zwfit_nodom
		}
	}
}

zwfit_set3_button = {
	name = "zwfit_set3_button"
	desc = "zwfit_set3_button_desc"
	selected = { zwfit_combo = 3 }
	possible = { NOT = { zwfit_combo = 3 } }
	effect = {
		custom_tooltip = zwfit_set3_button_desc
		hidden_effect = {
			# any switch drops the current foreign plans; the next monthly run replans for the new setting
			zwfit_clear = yes
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] SETTING My market (before: [THIS.GetCountry.MakeScope.ScriptValue('zwfit_combo')|0])"
			set_variable = { name = zwfit_set value = 3 }
			set_variable = { name = zw_var_expand_building value = 0 }
			set_variable = { name = zwfit_mode value = 2 }
			if = { limit = { has_variable = zwfit_nodom } remove_variable = zwfit_nodom }
		}
	}
}

zwfit_set4_button = {
	name = "zwfit_set4_button"
	desc = "zwfit_set4_button_desc"
	selected = { zwfit_combo = 4 }
	possible = { NOT = { zwfit_combo = 4 } }
	effect = {
		custom_tooltip = zwfit_set4_button_desc
		hidden_effect = {
			# any switch drops the current foreign plans; the next monthly run replans for the new setting
			zwfit_clear = yes
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] SETTING Outside my market (before: [THIS.GetCountry.MakeScope.ScriptValue('zwfit_combo')|0])"
			set_variable = { name = zwfit_set value = 4 }
			set_variable = { name = zw_var_expand_building value = 0 }
			set_variable = { name = zwfit_mode value = 3 }
			set_variable = zwfit_nodom
		}
	}
}

zwfit_set5_button = {
	name = "zwfit_set5_button"
	desc = "zwfit_set5_button_desc"
	selected = { zwfit_combo = 5 }
	possible = { NOT = { zwfit_combo = 5 } }
	effect = {
		custom_tooltip = zwfit_set5_button_desc
		hidden_effect = {
			# any switch drops the current foreign plans; the next monthly run replans for the new setting
			zwfit_clear = yes
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] SETTING Everywhere (before: [THIS.GetCountry.MakeScope.ScriptValue('zwfit_combo')|0])"
			set_variable = { name = zwfit_set value = 5 }
			set_variable = { name = zw_var_expand_building value = 0 }
			set_variable = { name = zwfit_mode value = 4 }
			if = { limit = { has_variable = zwfit_nodom } remove_variable = zwfit_nodom }
		}
	}
}

zwfit_rset0_button = {
	name = "zwfit_rset0_button"
	desc = "zwfit_rset0_button_desc"
	selected = { zwfit_rcombo = 0 }
	possible = { NOT = { zwfit_rcombo = 0 } }
	effect = {
		custom_tooltip = zwfit_rset0_button_desc
		hidden_effect = {
			# drops current foreign plans; the next monthly run replans with the new setting
			zwfit_clear = yes
			set_variable = { name = zwfit_rset value = 0 }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILWAY SETTING Off"
		}
	}
}

zwfit_rset1_button = {
	name = "zwfit_rset1_button"
	desc = "zwfit_rset1_button_desc"
	selected = { zwfit_rcombo = 1 }
	possible = { NOT = { zwfit_rcombo = 1 } }
	effect = {
		custom_tooltip = zwfit_rset1_button_desc
		hidden_effect = {
			# drops current foreign plans; the next monthly run replans with the new setting
			zwfit_clear = yes
			set_variable = { name = zwfit_rset value = 1 }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILWAY SETTING Domestic only"
		}
	}
}

zwfit_rset2_button = {
	name = "zwfit_rset2_button"
	desc = "zwfit_rset2_button_desc"
	selected = { zwfit_rcombo = 2 }
	possible = { NOT = { zwfit_rcombo = 2 } }
	effect = {
		custom_tooltip = zwfit_rset2_button_desc
		hidden_effect = {
			# drops current foreign plans; the next monthly run replans with the new setting
			zwfit_clear = yes
			set_variable = { name = zwfit_rset value = 2 }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILWAY SETTING Subjects only"
		}
	}
}

zwfit_rset3_button = {
	name = "zwfit_rset3_button"
	desc = "zwfit_rset3_button_desc"
	selected = { zwfit_rcombo = 3 }
	possible = { NOT = { zwfit_rcombo = 3 } }
	effect = {
		custom_tooltip = zwfit_rset3_button_desc
		hidden_effect = {
			# drops current foreign plans; the next monthly run replans with the new setting
			zwfit_clear = yes
			set_variable = { name = zwfit_rset value = 3 }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILWAY SETTING My market"
		}
	}
}

zwfit_rset4_button = {
	name = "zwfit_rset4_button"
	desc = "zwfit_rset4_button_desc"
	selected = { zwfit_rcombo = 4 }
	possible = { NOT = { zwfit_rcombo = 4 } }
	effect = {
		custom_tooltip = zwfit_rset4_button_desc
		hidden_effect = {
			# drops current foreign plans; the next monthly run replans with the new setting
			zwfit_clear = yes
			set_variable = { name = zwfit_rset value = 4 }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILWAY SETTING Outside my market"
		}
	}
}

zwfit_rset5_button = {
	name = "zwfit_rset5_button"
	desc = "zwfit_rset5_button_desc"
	selected = { zwfit_rcombo = 5 }
	possible = { NOT = { zwfit_rcombo = 5 } }
	effect = {
		custom_tooltip = zwfit_rset5_button_desc
		hidden_effect = {
			# drops current foreign plans; the next monthly run replans with the new setting
			zwfit_clear = yes
			set_variable = { name = zwfit_rset value = 5 }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILWAY SETTING Everywhere"
		}
	}
}

# Hide Supply Chain Semi-Auto Builder's own on/off button: the button above replaces it.
REPLACE:zw_expand_building_button = {
	name = "zw_expand_building_button"
	desc = "zw_expand_building_button_desc"
	visible = { always = no }
	effect = {
		custom_tooltip = {
			text = zw_expand_building_button_effect
			if = {
				limit = { has_variable = zw_var_expand_building }
				remove_variable = zw_var_expand_building
			}
			else = {
				set_variable = {
					name = zw_var_expand_building
					value = 0
				}
			}
		}
	}
}
""")

# v1.20: the "Railways on profit" row (pset), copied from the railway buttons (rset, now
# "Railways for infrastructure"). Both rows drop the current plans when clicked.
_btn = (ROOT / "common/scripted_buttons/zwfit_buttons.txt").read_text(encoding="utf-8-sig")
if "zwfit_pset0_button" not in _btn:
    _rblocks = re.findall(r"^zwfit_rset\d_button = \{.*?^\}\n", _btn, re.S | re.M)
    assert len(_rblocks) == 6, len(_rblocks)
    _pblocks = [b.replace("zwfit_rset", "zwfit_pset").replace("zwfit_rcombo", "zwfit_pcombo").replace("RAILWAY SETTING", "PROFIT RAILWAY SETTING") for b in _rblocks]
    _at = _btn.index("# Hide Supply Chain Semi-Auto Builder's own on/off button")
    _btn = _btn[:_at] + "\n".join(_pblocks) + "\n" + _btn[_at:]
    write("common/scripted_buttons/zwfit_buttons.txt", _btn)
# The panel's chips call these scripted GUIs; their effects are copied from the buttons above.
_picks = []
for _m in re.finditer(r"^zwfit_([rp]?)set(\d)_button = \{.*?hidden_effect = \{\n(.*?)\n\t\t\}\n\t\}\n\}", _btn, re.S | re.M):
    # is_valid: a click on the chip that is already selected does nothing (the scripted buttons
    # have the same rule as "possible"); otherwise it would wipe this month's foreign plans.
    _picks.append("zwfit_pick_%s_%s = {\n\tscope = country\n\tis_valid = { NOT = { %s = %s } }\n\teffect = {\n%s\n\t}\n}\n" % (_m.group(1) or "b", _m.group(2), {"r": "zwfit_rcombo", "p": "zwfit_pcombo", "": "zwfit_combo"}[_m.group(1)], _m.group(2), _m.group(3)))
assert len(_picks) == 18, len(_picks)
write("common/scripted_guis/zwfit_pick_guis.txt", "# Setting chips in the Supply Chains Management panel (scope = the player).\n" + "\n".join(_picks))

# ---------------------------------------------------------------- script values
missing_values = each("""# State scope: levels of {s} still missing versus the plan.
zwfit_missing_{s} = {{
	value = 0
	if = {{
		limit = {{
			has_variable = zwfit_b_{s}
			has_variable = zwfit_target_{s}
			exists = var:zwfit_b_{s}
		}}
		add = var:zwfit_target_{s}
		subtract = var:zwfit_b_{s}.level_after_queued_constructions
		min = 0
	}}
}}
""")
state_left = each("""	if = {{ limit = {{ has_variable = zwfit_left_{s} }} add = var:zwfit_left_{s} }}""")

total_missing = each("""	every_in_list = {{
		variable = zwfit_q_{s}
		if = {{ limit = {{ has_variable = zwfit_left_{s} }} add = var:zwfit_left_{s} }}
	}}""")
write("common/script_values/zwfit_values.txt", f"""{missing_values}
# State scope: presses still planned in this state, all building types.
zwfit_state_left = {{
	value = 0
{state_left}
}}

# Country scope: the one-button setting. 0 off, 1 domestic only, 2 subjects only, 3 my market,
# 4 outside my market, 5 everywhere. Older saves without zwfit_set map from zwfit_mode.
zwfit_combo = {{
	value = 0
	if = {{
		limit = {{ has_variable = zwfit_set }}
		value = var:zwfit_set
	}}
	else_if = {{
		limit = {{
			OR = {{
				has_variable = zw_var_expand_building
				zwfit_mode >= 1
			}}
		}}
		value = 1
		add = zwfit_mode
	}}
}}

# Country scope: reason code for the panel (set by the monthly run).
zwfit_dwhy = {{
	value = 0
	if = {{
		limit = {{ has_variable = zwfit_dbg_dwhy }}
		value = var:zwfit_dbg_dwhy
	}}
}}

# Country scope: reason code for the panel (set by the monthly run).
zwfit_fwhy = {{
	value = 0
	if = {{
		limit = {{ has_variable = zwfit_dbg_fwhy }}
		value = var:zwfit_dbg_fwhy
	}}
}}

# Country scope: reason code for the panel (set by the monthly run).
zwfit_rwhy = {{
	value = 0
	if = {{
		limit = {{ has_variable = zwfit_dbg_rwhy }}
		value = var:zwfit_dbg_rwhy
	}}
}}

# Country scope: the railway setting, separate from the building setting.
# 0 off, 1 domestic only (default, like SCSAB), 2 subjects only, 3 my market,
# 4 outside my market, 5 everywhere.
zwfit_rcombo = {{
	value = 1
	if = {{
		limit = {{ has_variable = zwfit_rset }}
		value = var:zwfit_rset
	}}
}}

# Country scope: foreign railway scope from the railway setting. 0 none, 1 subjects,
# 2 my market, 3 outside my market, 4 everywhere.
zwfit_rmode = {{
	value = 0
	if = {{ limit = {{ zwfit_rcombo = 2 }} value = 1 }}
	else_if = {{ limit = {{ zwfit_rcombo = 3 }} value = 2 }}
	else_if = {{ limit = {{ zwfit_rcombo = 4 }} value = 3 }}
	else_if = {{ limit = {{ zwfit_rcombo = 5 }} value = 4 }}
}}

# State scope (v1.19): infrastructure one STAFFED railway level adds here, from the railway's
# active production method (production_methods/11_private_infrastructure.txt, workforce-scaled),
# times the state's infrastructure multiplier. 25 when the method is unknown; at least 5.
zwfit_rail_per_level = {{
	value = 25
	if = {{
		limit = {{ exists = b:building_railway }}
		if = {{ limit = {{ b:building_railway = {{ has_active_production_method = pm_early_trains }} }} value = 20 }}
		else_if = {{ limit = {{ b:building_railway = {{ has_active_production_method = pm_steam_trains }} }} value = 25 }}
		else_if = {{ limit = {{ b:building_railway = {{ has_active_production_method = pm_steam_trains_principle_transport_3 }} }} value = 30 }}
		else_if = {{ limit = {{ b:building_railway = {{ has_active_production_method = pm_electric_trains }} }} value = 30 }}
		else_if = {{ limit = {{ b:building_railway = {{ has_active_production_method = pm_electric_trains_principle_transport_3 }} }} value = 40 }}
		else_if = {{ limit = {{ b:building_railway = {{ has_active_production_method = pm_diesel_trains }} }} value = 40 }}
		else_if = {{ limit = {{ b:building_railway = {{ has_active_production_method = pm_diesel_trains_principle_transport_3 }} }} value = 55 }}
	}}
	multiply = {{
		value = 1
		add = modifier:state_infrastructure_mult
	}}
	min = 5
}}

# State scope (v1.19): 1 when the railway's production method is one of the seven known ones.
zwfit_rail_pm_known = {{
	value = 0
	if = {{
		limit = {{
			exists = b:building_railway
			b:building_railway = {{
				OR = {{
					has_active_production_method = pm_early_trains
					has_active_production_method = pm_steam_trains
					has_active_production_method = pm_steam_trains_principle_transport_3
					has_active_production_method = pm_electric_trains
					has_active_production_method = pm_electric_trains_principle_transport_3
					has_active_production_method = pm_diesel_trains
					has_active_production_method = pm_diesel_trains_principle_transport_3
				}}
			}}
		}}
		value = 1
	}}
}}

# Building scope (v1.19): levels of this building waiting in the queue or under construction.
zwfit_rail_queued = {{
	value = level_after_queued_constructions
	subtract = level
}}

# Country scope (v1.19): the railway cap per state per month: SCSAB's Construct Railways amount,
# 20 when it is set to no cap (11).
zwfit_rail_cap = {{
	value = 20
	if = {{
		limit = {{
			has_variable = zw_var_scsab_construct_railway
			var:zw_var_scsab_construct_railway < 11
		}}
		value = var:zw_var_scsab_construct_railway
	}}
}}

# Country scope (v1.19): 1 when the railway setting includes your own states.
zwfit_rdom = {{
	value = 0
	if = {{ limit = {{ OR = {{ zwfit_rcombo = 1 zwfit_rcombo = 3 zwfit_rcombo = 5 }} }} value = 1 }}
}}

# Country scope (v1.20): the "Railways on profit" row (Rule B), same six positions as the railway
# row. Saves from before v1.20 start on the railway chip they already had.
zwfit_pcombo = {{
	value = zwfit_rcombo
	if = {{
		limit = {{ has_variable = zwfit_pset }}
		value = var:zwfit_pset
	}}
}}

# Country scope (v1.20): foreign scope of the profit row. 0 none, 1 subjects, 2 my market,
# 3 outside my market, 4 everywhere.
zwfit_pmode = {{
	value = 0
	if = {{ limit = {{ zwfit_pcombo = 2 }} value = 1 }}
	else_if = {{ limit = {{ zwfit_pcombo = 3 }} value = 2 }}
	else_if = {{ limit = {{ zwfit_pcombo = 4 }} value = 3 }}
	else_if = {{ limit = {{ zwfit_pcombo = 5 }} value = 4 }}
}}

# Country scope (v1.20): 1 when the profit row includes your own states.
zwfit_pdom = {{
	value = 0
	if = {{ limit = {{ OR = {{ zwfit_pcombo = 1 zwfit_pcombo = 3 zwfit_pcombo = 5 }} }} value = 1 }}
}}

# Country scope: foreign investment scope. 0 = off, 1 = my subjects, 2 = my market,
# 3 = outside my market, 4 = everywhere.
zwfit_mode = {{
	value = 0
	if = {{
		limit = {{ has_variable = zwfit_mode }}
		value = var:zwfit_mode
	}}
}}

# Country scope: 1 while the government construction queue is shorter than the size
# Supply Chain Semi-Auto Builder wants (zw_value_scsab_wanted_construction_num), else 0.
zwfit_queue_room = {{
	value = 0
	if = {{
		limit = {{ has_variable = zwfit_gui_queue }}
		if = {{
			limit = {{ var:zwfit_gui_queue < zw_value_scsab_wanted_construction_num }}
			value = 1
		}}
	}}
	else_if = {{
		limit = {{
			construction_queue_num_queued_government_levels < {{ value = zw_value_scsab_wanted_construction_num }}
		}}
		value = 1
	}}
}}

# Country scope: total presses still planned across every foreign state (for the JE text).
zwfit_total_missing = {{
	value = 0
{total_missing}
}}
""")

# ---------------------------------------------------------------- triggers
write("common/scripted_triggers/zwfit_triggers.txt", f"""# Country scope, root = the player: a foreign country the current setting lets you invest in.
zwfit_country_ok = {{
		NOT = {{ this = root }}
		# only countries where the game lets you invest: same market, your subject, or a
		# foreign investment rights treaty in your favour, or same power bloc. The HUD also checks
		# the game's own expand-button validity before every press.
		OR = {{
			# the game itself says you may invest here (checked by the HUD)
			has_variable = zwfit_rights
			# not checked yet: fall back to the script's own guess
			AND = {{
				NOT = {{ has_variable = zwfit_rchk }}
				OR = {{
					market = root.market
					is_direct_subject_of = root
					any_scope_treaty = {{
						binds = root
						any_scope_article = {{
							has_type = foreign_investment_rights
							source_country = root
						}}
					}}
					is_in_same_power_bloc = root
				}}
			}}
		}}
	
}}

zwfit_supported_type = {{
	OR = {{
{each("		is_building_type = {t}")}
	}}
}}

# Building scope: this building already has a plan running in its state.
zwfit_building_pending = {{
	OR = {{
{each("		AND = {{ is_building_type = {t} state = {{ has_variable = zwfit_left_{s} }} }}")}
	}}
}}
""")

# ---------------------------------------------------------------- effects
clear_state = each("""	if = {{ limit = {{ has_variable = zwfit_left_{s} }} remove_variable = zwfit_left_{s} }}
	if = {{ limit = {{ has_variable = zwfit_why_{s} }} remove_variable = zwfit_why_{s} }}
	if = {{ limit = {{ has_variable = zwfit_target_{s} }} remove_variable = zwfit_target_{s} }}
	if = {{ limit = {{ has_variable = zwfit_b_{s} }} remove_variable = zwfit_b_{s} }}""")
clear_lists = each("\tclear_variable_list = zwfit_q_{s}")
domestic_dispatch = each("""		if = {{
			limit = {{ scope:zwfit_d = {{ is_building_type = {t} }} }}
			while = {{
				count = local_var:zwfit_levels
				start_building_construction = {t}
			}}
		}}""")
mark_types = each("""		if = {{
			limit = {{
				scope:zwfit_b = {{ is_building_type = {t} }}
				has_variable = zwfit_left_{s}
			}}
			# already planned in an earlier pass: add to it
			change_variable = {{ name = zwfit_left_{s} add = local_var:zwfit_levels }}
			change_variable = {{ name = zwfit_target_{s} add = local_var:zwfit_levels }}
		}}
		else_if = {{
			limit = {{ scope:zwfit_b = {{ is_building_type = {t} }} }}
			set_variable = {{ name = zwfit_left_{s} value = local_var:zwfit_levels }}
			set_variable = {{ name = zwfit_b_{s} value = scope:zwfit_b }}
			# the HUD and the panel walk this list instead of every state x every type
			root = {{ add_to_variable_list = {{ name = zwfit_q_{s} target = scope:zwfit_s }} }}
			set_variable = {{
				name = zwfit_target_{s}
				value = {{
					value = scope:zwfit_b.level_after_queued_constructions
					add = local_var:zwfit_levels
				}}
			}}
		}}""")

# The ranking pass (SCSAB's order: profit per level, no foreign bias) is written once and emitted
# three times: pass 1 as is, passes 2 and 3 wrapped in a guard (only while budget is left) and
# indented one more tab.
RANK_PASS = '''			ordered_in_list = {
				list = zwfit_cands
				order_by = {
					value = weekly_profit
					divide = level
					multiply = {
						add = 1
						add = state.modifier:state_construction_mult
					}
					if = {
						limit = {
							OR = {
								is_under_construction = yes
								state.market_access < 1
								building_has_goods_shortage = yes
							}
						}
						subtract = 1000
					}
				}
				min = 0
				max = local_var:zwfit_wanted
				check_range_bounds = no
				# spend the budget: each building takes at most what is left
				if = {
					limit = {
						local_var:zwfit_room >= 1
						# SCSAB's own filter line, checked again right before queueing: an earlier
						# building of this run may have used the last free land / resource slot (and
						# passes 2 and 3 reuse the list). A refused level is skipped, not charged.
						can_queue_building_levels = 1
					}
					zwfit_calc_levels = yes
					if = {
						limit = { state = { owner = root } }
							set_local_variable = { name = zwfit_lvb value = level_after_queued_constructions }
							zwfit_queue_domestic = yes
							# diagnostic: levels the game really added (planned minus refused)
							if = {
								limit = { is_building_type = building_railway }
								change_local_variable = { name = zwfit_nrdp add = 1 }
								change_local_variable = { name = zwfit_nrdl add = { value = level_after_queued_constructions subtract = local_var:zwfit_lvb } }
							}
							else = {
								change_local_variable = { name = zwfit_ndoma add = { value = level_after_queued_constructions subtract = local_var:zwfit_lvb } }
								change_local_variable = { name = zwfit_ndom add = local_var:zwfit_levels }
							}
							state = { set_variable = { name = zwfit_dbg_lv value = local_var:zwfit_levels } }
							debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] DOMESTIC +[THIS.GetBuilding.GetState.MakeScope.Var('zwfit_dbg_lv').GetValue|0] levels: [THIS.GetBuilding.GetName] in [THIS.GetBuilding.GetState.GetName] ([THIS.GetBuilding.GetState.GetOwner.GetNameNoFormatting])"
					}
					else = {
						zwfit_mark_building = yes
						if = {
							limit = { is_building_type = building_railway }
							change_local_variable = { name = zwfit_nrps add = 1 }
							change_local_variable = { name = zwfit_nrpl add = local_var:zwfit_levels }
						}
						else = {
							change_local_variable = { name = zwfit_nfor add = local_var:zwfit_levels }
						}
						state = { set_variable = { name = zwfit_dbg_lv value = local_var:zwfit_levels } }
						debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] FOREIGN +[THIS.GetBuilding.GetState.MakeScope.Var('zwfit_dbg_lv').GetValue|0] levels: [THIS.GetBuilding.GetName] in [THIS.GetBuilding.GetState.GetName] ([THIS.GetBuilding.GetState.GetOwner.GetNameNoFormatting])"
					}
					if = {
						limit = { is_building_type = building_railway }
						# checks the inference that weekly_profit > 0 means profitable before any subsidy
						set_local_variable = { name = zwfit_rp value = weekly_profit }
						set_local_variable = { name = zwfit_rocc value = occupancy }
						state = {
							set_variable = { name = zwfit_dbg_rp value = local_var:zwfit_rp }
							set_variable = { name = zwfit_dbg_rsub value = 0 }
							set_variable = { name = zwfit_dbg_rocc value = local_var:zwfit_rocc }
						}
						if = { limit = { is_subsidized = yes } state = { set_variable = { name = zwfit_dbg_rsub value = 1 } } }
						debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAIL PROFIT [THIS.GetBuilding.GetState.GetName] ([THIS.GetBuilding.GetState.GetOwner.GetNameNoFormatting]) profit [THIS.GetBuilding.GetState.MakeScope.Var('zwfit_dbg_rp').GetValue|1] subsidized [THIS.GetBuilding.GetState.MakeScope.Var('zwfit_dbg_rsub').GetValue|0] staffed [THIS.GetBuilding.GetState.MakeScope.Var('zwfit_dbg_rocc').GetValue|2] +[THIS.GetBuilding.GetState.MakeScope.Var('zwfit_dbg_lv').GetValue|0]"
						state = { remove_variable = zwfit_dbg_rp remove_variable = zwfit_dbg_rsub remove_variable = zwfit_dbg_rocc }
					}
					state = { if = { limit = { has_variable = zwfit_dbg_lv } remove_variable = zwfit_dbg_lv } }
					change_local_variable = { name = zwfit_room subtract = local_var:zwfit_levels }
				}
			}
'''
RANK_GUARDED = "\t\t\tif = {\n\t\t\t\tlimit = { local_var:zwfit_room >= 1 }\n" + "".join(("\t" + l if l.strip() else l) for l in RANK_PASS.splitlines(True)) + "\t\t\t}\n"
rank_pass = RANK_PASS  # substituted into an f-string: the value keeps its single braces
rank_guarded = RANK_GUARDED

# Part B (v1.19): railways join the profit ranking like any other building. Plain string (single
# braces), substituted into PLANNER_BODY like rank_pass.
_LABOUR_OK = """trigger_if = {
	limit = { exists = root.var:zw_var_labor_threshold }
	zw_value_scsab_state_available_labor >= root.var:zw_var_labor_threshold
}"""
def _mkt(v):
    return """trigger_if = {
	limit = { root = { %s = 2 } }
	market = root.market
}
trigger_if = {
	limit = { root = { %s = 3 } }
	NOT = { market = root.market }
}""" % (v, v)


def _ind(text, n):
    return "\n".join(("\t" * n + l) if l.strip() else l for l in text.split("\n"))


def _rail_funnel(count):
    # State scope (a state with a railway). Cumulative funnel + each check alone; the last
    # step adds the railway to the ranking list.
    return """change_local_variable = { name = zwfit_fs add = 1 }
if = { limit = { b:building_railway = { occupancy >= 0.95 } } change_local_variable = { name = zwfit_fo add = 1 } }
if = { limit = { b:building_railway = { weekly_profit > 0 } } change_local_variable = { name = zwfit_fp add = 1 } }
if = { limit = { b:building_railway = { can_queue_building_levels = 1 } } change_local_variable = { name = zwfit_fq add = 1 } }
if = {
	limit = { b:building_railway = { occupancy >= 0.95 } }
	change_local_variable = { name = zwfit_f1 add = 1 }
	if = {
		limit = { b:building_railway = { weekly_profit > 0 } }
		change_local_variable = { name = zwfit_f2 add = 1 }
		if = {
			limit = { b:building_railway = { can_queue_building_levels = 1 } }
			change_local_variable = { name = zwfit_f3 add = 1 }
			if = {
				limit = {
""" + _ind(_LABOUR_OK, 5) + """
				}
				change_local_variable = { name = zwfit_f4 add = 1 }
				b:building_railway = { add_to_temporary_list = zwfit_cands }
				set_local_variable = { name = zwfit_found value = 1 }
""" + _ind(count, 4) + """
			}
		}
	}
}"""


RAIL_PART_B = """		# --- country lists (v1.20), rebuilt every run: your subjects, and foreign countries that are not
		# your subjects; only countries you may invest in (zwfit_country_ok); at most 30 rows each
		clear_variable_list = zwfit_rsub
		clear_variable_list = zwfit_rfor
		set_variable = { name = zwfit_rsub_n value = 0 }
		set_variable = { name = zwfit_rsub_on value = 0 }
		set_variable = { name = zwfit_rfor_n value = 0 }
		set_variable = { name = zwfit_rfor_on value = 0 }
		set_variable = { name = zwfit_rinf_fs value = 0 }
		set_variable = { name = zwfit_rinf_fl value = 0 }
		if = { limit = { NOT = { has_variable = zwfit_rinf_s } } set_variable = { name = zwfit_rinf_s value = 0 } }
		if = {
			limit = {
				OR = { zwfit_rmode >= 1 zwfit_pmode >= 1 }
				has_technology_researched = railways
			}
			every_country = {
				limit = { zwfit_country_ok = yes }
				# railways here that either rule could grow now (shown in the row)
				set_variable = { name = zwfit_rcan value = 0 }
				every_scope_state = {
					limit = {
						exists = b:building_railway
						b:building_railway = {
							occupancy >= 0.95
							can_queue_building_levels = 1
						}
						OR = {
							b:building_railway = { weekly_profit > 0 }
							AND = {
								infrastructure_delta < 3
								b:building_railway = { zwfit_rail_queued < 1 }
							}
						}
					}
					owner = { change_variable = { name = zwfit_rcan add = 1 } }
				}
			}
			ordered_country = {
				limit = {
					zwfit_country_ok = yes
					is_direct_subject_of = root
				}
				order_by = var:zwfit_rcan
				min = 0
				max = 30
				check_range_bounds = no
				save_scope_as = zwfit_rc
				root = {
					add_to_variable_list = { name = zwfit_rsub target = scope:zwfit_rc }
					change_variable = { name = zwfit_rsub_n add = 1 }
				}
				if = {
					limit = { NOT = { has_variable = zwfit_rail_off } }
					root = { change_variable = { name = zwfit_rsub_on add = 1 } }
				}
			}
			ordered_country = {
				limit = {
					zwfit_country_ok = yes
					NOT = { is_direct_subject_of = root }
				}
				order_by = var:zwfit_rcan
				min = 0
				max = 30
				check_range_bounds = no
				save_scope_as = zwfit_rc
				root = {
					add_to_variable_list = { name = zwfit_rfor target = scope:zwfit_rc }
					change_variable = { name = zwfit_rfor_n add = 1 }
				}
				if = {
					limit = { NOT = { has_variable = zwfit_rail_off } }
					root = { change_variable = { name = zwfit_rfor_on add = 1 } }
				}
			}
		}

		# --- Rule A abroad (v1.20): railways for infrastructure in the subjects' and foreign states the
		# "Railways for infrastructure" row covers, whatever the profit. Same rule as at home: under 3
		# spare infrastructure, railway 95% staffed, nothing queued. Abroad only railways that exist
		# (the HUD presses the game's own expand button), only ticked countries you may invest in.
		# SCSAB's state count (a quarter of the queue target, at least 1) covers home and abroad.
		if = {
			limit = {
				zwfit_rmode >= 1
				has_variable = zw_var_scsab_construct_railway
				has_technology_researched = railways
				local_var:zwfit_room >= 1
			}
			set_local_variable = {
				name = zwfit_rinfmax
				value = {
					value = local_var:zwfit_wanted
					multiply = 0.25
					min = 1
					floor = yes
					subtract = var:zwfit_rinf_s
					min = 0
				}
			}
			every_country = {
				limit = {
					zwfit_country_ok = yes
					NOT = { has_variable = zwfit_rail_off }
					trigger_if = {
						limit = { root = { zwfit_rmode = 1 } }
						is_direct_subject_of = root
					}
				}
				every_scope_state = {
					limit = {
						exists = b:building_railway
""" + _ind(_mkt("zwfit_rmode"), 6) + """
						infrastructure_delta < 3
						b:building_railway = {
							occupancy >= 0.95
							is_under_construction = no
							zwfit_rail_queued < 1
							can_queue_building_levels = 1
						}
					}
					add_to_temporary_list = zwfit_rinfc
					set_local_variable = { name = zwfit_rinfany value = 1 }
				}
			}
			if = {
				limit = { has_local_variable = zwfit_rinfany }
				ordered_in_list = {
					list = zwfit_rinfc
					order_by = {
						value = infrastructure_usage
						if = {
							limit = { infrastructure_delta < 0 }
							add = 200
						}
					}
					min = 0
					max = local_var:zwfit_rinfmax
					check_range_bounds = no
					if = {
						limit = { local_var:zwfit_room >= 1 }
						set_local_variable = {
							name = zwfit_levels
							value = {
								value = 3
								subtract = infrastructure_delta
								divide = zwfit_rail_per_level
								ceiling = yes
								min = 1
								max = local_var:zwfit_rcap
								max = local_var:zwfit_room
							}
						}
						b:building_railway = {
							# never more levels than the game accepts
							set_local_variable = { name = zwfit_capn value = 0 }
							while = {
								limit = {
									local_var:zwfit_levels > 1
									local_var:zwfit_capn < 200
									NOT = { can_queue_building_levels = local_var:zwfit_levels }
								}
								change_local_variable = { name = zwfit_levels subtract = 1 }
								change_local_variable = { name = zwfit_capn add = 1 }
							}
							zwfit_mark_building = yes
						}
						# Rule B skips this railway this month
						set_variable = { name = zwfit_rinf_m days = 20 }
						change_local_variable = { name = zwfit_room subtract = local_var:zwfit_levels }
						root = {
							change_variable = { name = zwfit_rinf_fs add = 1 }
							change_variable = { name = zwfit_rinf_fl add = local_var:zwfit_levels }
						}
						set_variable = { name = zwfit_dbg_rsp value = infrastructure_delta }
						set_variable = { name = zwfit_dbg_rpl value = zwfit_rail_per_level }
						set_variable = { name = zwfit_dbg_rl value = local_var:zwfit_levels }
						debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAIL INFRA ABROAD [THIS.GetState.GetName] ([THIS.GetState.GetOwner.GetNameNoFormatting]) spare [THIS.GetState.MakeScope.Var('zwfit_dbg_rsp').GetValue|1] per-level [THIS.GetState.MakeScope.Var('zwfit_dbg_rpl').GetValue|1] +[THIS.GetState.MakeScope.Var('zwfit_dbg_rl').GetValue|0]"
						remove_variable = zwfit_dbg_rsp
						remove_variable = zwfit_dbg_rpl
						remove_variable = zwfit_dbg_rl
					}
				}
			}
		}

		# --- Rule B (v1.20): railways in the profit ranking, like any other building, for the states the
		# "Railways on profit" row covers. Same filter as every other building (95% staffed,
		# weekly_profit > 0, can add a level, labour threshold, incorporated option at home). Abroad
		# only ticked countries you may invest in. A railway Rule A picked this month is skipped.
		if = {
			limit = {
				zwfit_pcombo >= 1
				has_technology_researched = railways
			}
			if = {
				limit = { zwfit_pdom = 1 }
				every_scope_state = {
					limit = {
						exists = b:building_railway
						NOT = { has_variable = zwfit_rinf_m }
						trigger_if = {
							limit = { exists = root.var:zw_var_develop_incorporated_states }
							is_incorporated = yes
						}
					}
""" + _ind(_rail_funnel("change_local_variable = { name = zwfit_nrdc add = 1 }"), 5) + """
				}
			}
			if = {
				limit = { zwfit_pmode >= 1 }
				every_country = {
					limit = {
						zwfit_country_ok = yes
						NOT = { has_variable = zwfit_rail_off }
						trigger_if = {
							limit = { root = { zwfit_pmode = 1 } }
							is_direct_subject_of = root
						}
					}
					every_scope_state = {
						limit = {
							exists = b:building_railway
							NOT = { has_variable = zwfit_rinf_m }
""" + _ind(_mkt("zwfit_pmode"), 7) + """
						}
""" + _ind(_rail_funnel("change_local_variable = { name = zwfit_nrfc add = 1 }"), 6) + """
					}
				}
			}
		}
"""
rail_part_b = RAIL_PART_B

# Planner body, shared by nothing: emitted ONLY into the scripted GUI zwfit_run (single braces,
# because an f-string has already collapsed the doubled ones). Indented for effect = { ... }.
PLANNER_BODY = f"""		# Last month's unfinished foreign plans are dropped and planned again from scratch.
		zwfit_clear = yes

		# Runs as the scripted GUI zwfit_run (see zwfit_scripted_guis.txt), executed by the HUD
		# worker zwfit_run_go with scope:gq = the game's exact government queue count.
		remove_variable = zwfit_run_req
		set_local_variable = {{ name = zwfit_wanted value = var:zwfit_run_wanted }}
		# Queue budget = wanted - levels already queued (own-country and foreign alike, read live
		# by the HUD), rounded down. Replaces the old script-side count plus stale estimate.
		set_local_variable = {{
			name = zwfit_room
			value = {{
				value = local_var:zwfit_wanted
				subtract = scope:gq
				min = 0
				floor = yes
			}}
		}}
		set_local_variable = {{ name = zwfit_room0 value = local_var:zwfit_room }}
		set_local_variable = {{ name = zwfit_ndomc value = 0 }}
		set_local_variable = {{ name = zwfit_ncap value = 0 }}
		set_local_variable = {{ name = zwfit_bxuc value = 0 }}
		set_local_variable = {{ name = zwfit_bxman value = 0 }}
		set_local_variable = {{ name = zwfit_bxland value = 0 }}
		set_local_variable = {{ name = zwfit_ndoma value = 0 }}
		set_local_variable = {{ name = zwfit_nforc value = 0 }}
		set_local_variable = {{ name = zwfit_ndom value = 0 }}
		set_local_variable = {{ name = zwfit_nfor value = 0 }}
		set_local_variable = {{ name = zwfit_nrdc value = 0 }}
		# railway level cap per state (Construct Railways amount, 20 when no cap), read by zwfit_calc_levels
		set_local_variable = {{ name = zwfit_rcap value = zwfit_rail_cap }}
		set_local_variable = {{ name = zwfit_nrfc value = 0 }}
		set_local_variable = {{ name = zwfit_nrdp value = 0 }}
		set_local_variable = {{ name = zwfit_nrdl value = 0 }}
		set_local_variable = {{ name = zwfit_fs value = 0 }}
		set_local_variable = {{ name = zwfit_nrps value = 0 }}
		set_local_variable = {{ name = zwfit_nrpl value = 0 }}
		set_local_variable = {{ name = zwfit_bd0 value = 0 }}
		set_local_variable = {{ name = zwfit_bd1 value = 0 }}
		set_local_variable = {{ name = zwfit_bd2 value = 0 }}
		set_local_variable = {{ name = zwfit_bd3 value = 0 }}
		set_local_variable = {{ name = zwfit_bd4 value = 0 }}
		set_local_variable = {{ name = zwfit_bf0 value = 0 }}
		set_local_variable = {{ name = zwfit_bf1 value = 0 }}
		set_local_variable = {{ name = zwfit_bf2 value = 0 }}
		set_local_variable = {{ name = zwfit_bf3 value = 0 }}
		set_local_variable = {{ name = zwfit_bf4 value = 0 }}
		set_local_variable = {{ name = zwfit_f1 value = 0 }}
		set_local_variable = {{ name = zwfit_f2 value = 0 }}
		set_local_variable = {{ name = zwfit_f3 value = 0 }}
		set_local_variable = {{ name = zwfit_f4 value = 0 }}
		set_local_variable = {{ name = zwfit_fo value = 0 }}
		set_local_variable = {{ name = zwfit_fq value = 0 }}
		set_local_variable = {{ name = zwfit_fp value = 0 }}

		# countries the HUD asks the game about (GetPlayer.HasForeignInvestmentRights); the
		# answer comes back as country variables zwfit_rchk (checked) and zwfit_rights (allowed)
		if = {{
			limit = {{ OR = {{ zwfit_mode >= 1 zwfit_rmode >= 1 zwfit_pmode >= 1 }} }}
			clear_variable_list = zwfit_ctry
			# opens the HUD's rights scanner; the HUD closes it again after 6 real seconds
			set_variable = zwfit_scan
			every_country = {{
				limit = {{
					NOT = {{ this = root }}
					any_scope_building = {{ zwfit_supported_type = yes }}
				}}
				save_scope_as = zwfit_c
				root = {{ add_to_variable_list = {{ name = zwfit_ctry target = scope:zwfit_c }} }}
			}}
		}}

{rail_part_b}
		# --- reasons for the panel (v1.10): cumulative counts, same checks as the candidate filters below
		if = {{
			limit = {{
				has_variable = zw_var_expand_building
				NOT = {{ has_variable = zwfit_nodom }}
			}}
			every_scope_building = {{
				limit = {{ zw_trigger_scsab_building_type = yes }}
				change_local_variable = {{ name = zwfit_bd0 add = 1 }}
				if = {{
					limit = {{ occupancy >= 0.95 }}
					change_local_variable = {{ name = zwfit_bd1 add = 1 }}
					if = {{
						limit = {{ weekly_profit > 0 }}
						change_local_variable = {{ name = zwfit_bd2 add = 1 }}
						# diagnostic: why staffed, profitable buildings cannot take one more level
						if = {{
							limit = {{ NOT = {{ can_queue_building_levels = 1 }} }}
							if = {{ limit = {{ is_under_construction = yes }} change_local_variable = {{ name = zwfit_bxuc add = 1 }} }}
							if = {{ limit = {{ is_building_group = bg_manufacturing }} change_local_variable = {{ name = zwfit_bxman add = 1 }} }}
							if = {{ limit = {{ state = {{ free_arable_land < 1 }} }} change_local_variable = {{ name = zwfit_bxland add = 1 }} }}
						}}
						if = {{
							limit = {{ can_queue_building_levels = 1 }}
							change_local_variable = {{ name = zwfit_bd3 add = 1 }}
							if = {{
								limit = {{
									state = {{
										trigger_if = {{
											limit = {{ exists = root.var:zw_var_develop_incorporated_states }}
											is_incorporated = yes
										}}
										trigger_if = {{
											limit = {{ exists = root.var:zw_var_labor_threshold }}
											zw_value_scsab_state_available_labor >= root.var:zw_var_labor_threshold
										}}
									}}
								}}
								change_local_variable = {{ name = zwfit_bd4 add = 1 }}
							}}
						}}
					}}
				}}
			}}
		}}
		if = {{
			limit = {{
				zwfit_mode >= 1
				has_variable = zw_var_expand_building
			}}
			every_country = {{
				limit = {{
					zwfit_country_ok = yes
					trigger_if = {{
						limit = {{ root = {{ zwfit_mode = 1 }} }}
						is_direct_subject_of = root
					}}
				}}
				every_scope_building = {{
					limit = {{
						zwfit_supported_type = yes
						NOT = {{ is_building_type = building_railway }}
						zw_trigger_scsab_building_type = yes
						state = {{
							trigger_if = {{
								limit = {{ root = {{ zwfit_mode = 2 }} }}
								market = root.market
							}}
							trigger_if = {{
								limit = {{ root = {{ zwfit_mode = 3 }} }}
								NOT = {{ market = root.market }}
							}}
						}}
					}}
					change_local_variable = {{ name = zwfit_bf0 add = 1 }}
					if = {{
						limit = {{ occupancy >= 0.95 }}
						change_local_variable = {{ name = zwfit_bf1 add = 1 }}
						if = {{
							limit = {{ weekly_profit > 0 }}
							change_local_variable = {{ name = zwfit_bf2 add = 1 }}
							if = {{
								limit = {{ can_queue_building_levels = 1 }}
								change_local_variable = {{ name = zwfit_bf3 add = 1 }}
								if = {{
									limit = {{
										state = {{
											trigger_if = {{
												limit = {{ exists = root.var:zw_var_labor_threshold }}
												zw_value_scsab_state_available_labor >= root.var:zw_var_labor_threshold
											}}
										}}
									}}
									change_local_variable = {{ name = zwfit_bf4 add = 1 }}
								}}
							}}
						}}
					}}
				}}
			}}
		}}

		# --- domestic candidates: exactly zw_effect_scsab_expand_building_sub's filter
		# (left out for the Subjects only and Outside my market settings)
		if = {{
			limit = {{
				has_variable = zw_var_expand_building
				NOT = {{ has_variable = zwfit_nodom }}
			}}
			every_scope_building = {{
				limit = {{
					zw_trigger_scsab_building_type = yes
					occupancy >= 0.95
					weekly_profit > 0
					can_queue_building_levels = 1
					state = {{
						trigger_if = {{
							limit = {{ exists = root.var:zw_var_develop_incorporated_states }}
							is_incorporated = yes
						}}
						trigger_if = {{
							limit = {{ exists = root.var:zw_var_labor_threshold }}
							zw_value_scsab_state_available_labor >= root.var:zw_var_labor_threshold
						}}
					}}
				}}
				add_to_temporary_list = zwfit_cands
				set_local_variable = {{ name = zwfit_found value = 1 }}
				change_local_variable = {{ name = zwfit_ndomc add = 1 }}
			}}
		}}

		# --- foreign candidates: same rules as domestic (no ownership requirement, like SCSAB)
		if = {{
			limit = {{
				zwfit_mode >= 1
				has_variable = zw_var_expand_building
			}}
			# countries the HUD asks the game about (GetPlayer.HasForeignInvestmentRights); the
			# answer comes back as country variables zwfit_rchk (checked) and zwfit_rights (allowed)
			every_country = {{
				limit = {{
					zwfit_country_ok = yes
					# building setting "Subjects only"
					trigger_if = {{
						limit = {{ root = {{ zwfit_mode = 1 }} }}
						is_direct_subject_of = root
					}}
				}}
				every_scope_building = {{
					limit = {{
						zwfit_supported_type = yes
						NOT = {{ is_building_type = building_railway }}
						trigger_if = {{
							limit = {{ root = {{ has_variable = zw_var_expand_building }} }}
							zw_trigger_scsab_building_type = yes
						}}
						occupancy >= 0.95
						weekly_profit > 0
						can_queue_building_levels = 1
						state = {{
							# mode 2 = my market only; subjects and everywhere may be outside it
							trigger_if = {{
								limit = {{ root = {{ zwfit_mode = 2 }} }}
								market = root.market
							}}
							# mode 3 = only states outside my market (subjects there included)
							trigger_if = {{
								limit = {{ root = {{ zwfit_mode = 3 }} }}
								NOT = {{ market = root.market }}
							}}
							trigger_if = {{
								limit = {{ exists = root.var:zw_var_labor_threshold }}
								zw_value_scsab_state_available_labor >= root.var:zw_var_labor_threshold
							}}
						}}
					}}
					add_to_temporary_list = zwfit_cands
					set_local_variable = {{ name = zwfit_found value = 1 }}
					change_local_variable = {{ name = zwfit_nforc add = 1 }}
				}}
			}}
		}}

		# --- one ranking over all pools: SCSAB's own order (profit per level), no foreign bias
		if = {{
			limit = {{ has_local_variable = zwfit_found }}
{rank_pass}			# extra passes: if budget is left (few candidates, small per-building counts), go
			# down the same ranking again; each building's count shrinks as its queued levels grow
			# pass 2
{rank_guarded}			# pass 3
{rank_guarded}		}}
		# last-run report for the status text
		# next queue copy about 10 days from now, after this run's presses have landed
		set_variable = {{ name = zwfit_sync_cd days = 10 }}
		set_variable = {{ name = zwfit_dbg_room0 value = local_var:zwfit_room0 }}
		set_variable = {{ name = zwfit_dbg_ncap value = local_var:zwfit_ncap }}
		set_variable = {{ name = zwfit_dbg_bxuc value = local_var:zwfit_bxuc }}
		set_variable = {{ name = zwfit_dbg_bxman value = local_var:zwfit_bxman }}
		set_variable = {{ name = zwfit_dbg_bxland value = local_var:zwfit_bxland }}
		set_variable = {{ name = zwfit_dbg_ndoma value = local_var:zwfit_ndoma }}
		if = {{ limit = {{ NOT = {{ has_variable = zwfit_runs }} }} set_variable = {{ name = zwfit_runs value = 0 }} }}
		change_variable = {{ name = zwfit_runs add = 1 }}
		set_variable = {{ name = zwfit_dbg_ndomc value = local_var:zwfit_ndomc }}
		set_variable = {{ name = zwfit_dbg_nforc value = local_var:zwfit_nforc }}
		set_variable = {{ name = zwfit_dbg_ndom value = local_var:zwfit_ndom }}
		set_variable = {{ name = zwfit_dbg_nfor value = local_var:zwfit_nfor }}
		set_variable = {{ name = zwfit_dbg_room1 value = local_var:zwfit_room }}
		set_variable = {{ name = zwfit_dbg_date value = 1 }}
		set_variable = {{ name = zwfit_dbg_wanted value = local_var:zwfit_wanted }}
		set_variable = {{ name = zwfit_dbg_pts value = modifier:country_construction_add }}
		set_variable = {{ name = zwfit_dbg_maxp value = modifier:country_max_weekly_construction_progress_add }}
		set_variable = {{ name = zwfit_dbg_priv value = modifier:country_private_construction_allocation_mult }}
		set_variable = {{
			name = zwfit_dbg_weight
			value = {{
				value = 1
				if = {{
					limit = {{ has_variable = zw_var_added_constructions }}
					value = var:zw_var_added_constructions
				}}
			}}
		}}
		# --- reasons for the panel (v1.10)
		set_variable = {{ name = zwfit_dbg_bd0 value = local_var:zwfit_bd0 }}
		set_variable = {{ name = zwfit_dbg_bd1 value = local_var:zwfit_bd1 }}
		set_variable = {{ name = zwfit_dbg_bd2 value = local_var:zwfit_bd2 }}
		set_variable = {{ name = zwfit_dbg_bd3 value = local_var:zwfit_bd3 }}
		set_variable = {{ name = zwfit_dbg_bd4 value = local_var:zwfit_bd4 }}
		set_variable = {{ name = zwfit_dbg_bf0 value = local_var:zwfit_bf0 }}
		set_variable = {{ name = zwfit_dbg_bf1 value = local_var:zwfit_bf1 }}
		set_variable = {{ name = zwfit_dbg_bf2 value = local_var:zwfit_bf2 }}
		set_variable = {{ name = zwfit_dbg_bf3 value = local_var:zwfit_bf3 }}
		set_variable = {{ name = zwfit_dbg_bf4 value = local_var:zwfit_bf4 }}
		set_variable = {{ name = zwfit_dbg_nrps value = local_var:zwfit_nrps }}
		set_variable = {{ name = zwfit_dbg_fs value = local_var:zwfit_fs }}
		set_variable = {{ name = zwfit_dbg_f1 value = local_var:zwfit_f1 }}
		set_variable = {{ name = zwfit_dbg_f2 value = local_var:zwfit_f2 }}
		set_variable = {{ name = zwfit_dbg_f3 value = local_var:zwfit_f3 }}
		set_variable = {{ name = zwfit_dbg_f4 value = local_var:zwfit_f4 }}
		set_variable = {{ name = zwfit_dbg_fo value = local_var:zwfit_fo }}
		set_variable = {{ name = zwfit_dbg_fq value = local_var:zwfit_fq }}
		set_variable = {{ name = zwfit_dbg_fp value = local_var:zwfit_fp }}
		set_variable = {{ name = zwfit_dbg_nrdp value = local_var:zwfit_nrdp }}
		set_variable = {{ name = zwfit_dbg_nrdl value = local_var:zwfit_nrdl }}
		set_variable = {{ name = zwfit_dbg_nrdc value = local_var:zwfit_nrdc }}
		set_variable = {{ name = zwfit_dbg_nrfc value = local_var:zwfit_nrfc }}
		set_variable = {{ name = zwfit_dbg_rset value = zwfit_rcombo }}
		set_variable = {{ name = zwfit_dbg_rmode value = zwfit_rmode }}
		set_variable = {{ name = zwfit_dbg_pset value = zwfit_pcombo }}
		set_variable = {{ name = zwfit_dbg_pmode value = zwfit_pmode }}
		set_variable = {{ name = zwfit_dbg_nrpl value = local_var:zwfit_nrpl }}
		if = {{ limit = {{ OR = {{ NOT = {{ has_variable = zw_var_expand_building }} has_variable = zwfit_nodom }} }} set_variable = {{ name = zwfit_dbg_dwhy value = 1 }} }}
		else_if = {{ limit = {{ local_var:zwfit_room0 < 1 }} set_variable = {{ name = zwfit_dbg_dwhy value = 2 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bd0 < 1 }} set_variable = {{ name = zwfit_dbg_dwhy value = 3 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bd1 < 1 }} set_variable = {{ name = zwfit_dbg_dwhy value = 4 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bd2 < 1 }} set_variable = {{ name = zwfit_dbg_dwhy value = 5 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bd3 < 1 }} set_variable = {{ name = zwfit_dbg_dwhy value = 6 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bd4 < 1 }} set_variable = {{ name = zwfit_dbg_dwhy value = 7 }} }}
		else_if = {{ limit = {{ local_var:zwfit_ndom < 1 }} set_variable = {{ name = zwfit_dbg_dwhy value = 8 }} }}
		else = {{ set_variable = {{ name = zwfit_dbg_dwhy value = 10 }} }}
		if = {{ limit = {{ OR = {{ zwfit_mode < 1 NOT = {{ has_variable = zw_var_expand_building }} }} }} set_variable = {{ name = zwfit_dbg_fwhy value = 1 }} }}
		else_if = {{ limit = {{ local_var:zwfit_room0 < 1 }} set_variable = {{ name = zwfit_dbg_fwhy value = 2 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bf0 < 1 }} set_variable = {{ name = zwfit_dbg_fwhy value = 3 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bf1 < 1 }} set_variable = {{ name = zwfit_dbg_fwhy value = 4 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bf2 < 1 }} set_variable = {{ name = zwfit_dbg_fwhy value = 5 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bf3 < 1 }} set_variable = {{ name = zwfit_dbg_fwhy value = 6 }} }}
		else_if = {{ limit = {{ local_var:zwfit_bf4 < 1 }} set_variable = {{ name = zwfit_dbg_fwhy value = 7 }} }}
		else_if = {{ limit = {{ local_var:zwfit_nfor < 1 }} set_variable = {{ name = zwfit_dbg_fwhy value = 8 }} }}
		else = {{ set_variable = {{ name = zwfit_dbg_fwhy value = 10 }} }}
		# railway reason = the profit row (Rule B); Rule A has its own panel line (zwfit_ra)
		if = {{ limit = {{ zwfit_pcombo < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 1 }} }}
		else_if = {{ limit = {{ NOT = {{ has_technology_researched = railways }} }} set_variable = {{ name = zwfit_dbg_rwhy value = 3 }} }}
		else_if = {{ limit = {{ local_var:zwfit_fs < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 4 }} }}
		else_if = {{ limit = {{ local_var:zwfit_f1 < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 5 }} }}
		else_if = {{ limit = {{ local_var:zwfit_f2 < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 6 }} }}
		else_if = {{ limit = {{ local_var:zwfit_f3 < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 7 }} }}
		else_if = {{ limit = {{ local_var:zwfit_f4 < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 8 }} }}
		else_if = {{ limit = {{ local_var:zwfit_nrps < 1 local_var:zwfit_nrdp < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 9 }} }}
		else = {{ set_variable = {{ name = zwfit_dbg_rwhy value = 10 }} }}
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILRUN infraRow [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rset').GetValue|0] (foreign [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rmode').GetValue|0]) profitRow [THIS.GetCountry.MakeScope.Var('zwfit_dbg_pset').GetValue|0] (foreign [THIS.GetCountry.MakeScope.Var('zwfit_dbg_pmode').GetValue|0]) | infrastructure home states [THIS.GetCountry.MakeScope.Var('zwfit_rinf_s').GetValue|0] levels [THIS.GetCountry.MakeScope.Var('zwfit_rinf_l').GetValue|0] abroad states [THIS.GetCountry.MakeScope.Var('zwfit_rinf_fs').GetValue|0] levels [THIS.GetCountry.MakeScope.Var('zwfit_rinf_fl').GetValue|0] | profit candidates own [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrdc').GetValue|0] foreign [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrfc').GetValue|0] | funnel railways [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fs').GetValue|0] > staffed [THIS.GetCountry.MakeScope.Var('zwfit_dbg_f1').GetValue|0] > profitable [THIS.GetCountry.MakeScope.Var('zwfit_dbg_f2').GetValue|0] > canAdd [THIS.GetCountry.MakeScope.Var('zwfit_dbg_f3').GetValue|0] > labour [THIS.GetCountry.MakeScope.Var('zwfit_dbg_f4').GetValue|0] | alone: staffed [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fo').GetValue|0] profitable [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fp').GetValue|0] canAdd [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fq').GetValue|0] | planned own [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrdp').GetValue|0] railways +[THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrdl').GetValue|0] levels, foreign [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrps').GetValue|0] railways +[THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrpl').GetValue|0] levels | subjects [THIS.GetCountry.MakeScope.Var('zwfit_rsub_on').GetValue|0] of [THIS.GetCountry.MakeScope.Var('zwfit_rsub_n').GetValue|0] on, foreign [THIS.GetCountry.MakeScope.Var('zwfit_rfor_on').GetValue|0] of [THIS.GetCountry.MakeScope.Var('zwfit_rfor_n').GetValue|0] on"
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] REASONS domestic [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd0').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd1').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd2').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd3').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd4').GetValue|0] why [THIS.GetCountry.MakeScope.Var('zwfit_dbg_dwhy').GetValue|0] | foreign [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf0').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf1').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf2').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf3').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf4').GetValue|0] why [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fwhy').GetValue|0] | railways why [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rwhy').GetValue|0] planned [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrps').GetValue|0] states [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrpl').GetValue|0] levels"
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RUN target [THIS.GetCountry.MakeScope.Var('zwfit_dbg_wanted').GetValue|0] budget [THIS.GetCountry.MakeScope.Var('zwfit_dbg_room0').GetValue|0] candidates dom [THIS.GetCountry.MakeScope.Var('zwfit_dbg_ndomc').GetValue|0] for [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nforc').GetValue|0] planned dom [THIS.GetCountry.MakeScope.Var('zwfit_dbg_ndom').GetValue|0] for [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nfor').GetValue|0] left [THIS.GetCountry.MakeScope.Var('zwfit_dbg_room1').GetValue|0] points [THIS.GetCountry.MakeScope.Var('zwfit_dbg_pts').GetValue|0] maxprogress [THIS.GetCountry.MakeScope.Var('zwfit_dbg_maxp').GetValue|2] private [THIS.GetCountry.MakeScope.Var('zwfit_dbg_priv').GetValue|2] weight [THIS.GetCountry.MakeScope.Var('zwfit_dbg_weight').GetValue|2] domesticReallyAdded [THIS.GetCountry.MakeScope.Var('zwfit_dbg_ndoma').GetValue|0] cannotAdd: underConstruction [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bxuc').GetValue|0] manufacturing [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bxman').GetValue|0] noFreeArableLand [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bxland').GetValue|0] levelsCappedByGame [THIS.GetCountry.MakeScope.Var('zwfit_dbg_ncap').GetValue|0] inactiveAtSync [THIS.GetCountry.MakeScope.Var('zwfit_gui_idle').GetValue|0]"
"""

write("common/scripted_effects/zwfit_effects.txt", f"""# Root = the player's country.
# Replaces Supply Chain Semi-Auto Builder's monthly expansion step with one planner that ranks
# domestic and foreign buildings together (SCSAB's filters, ordering and levels formula).
# Domestic levels are queued directly. Foreign levels are only marked on the state (per
# building type); the HUD widget (gui/0000_zwfit_hud.gui) then presses the game's own expand
# button as the player until the marked levels are queued or the queue reaches the target.

# State scope.
zwfit_clear_state = {{
{clear_state}
	if = {{ limit = {{ has_variable = zwfit_any }} remove_variable = zwfit_any }}
}}

zwfit_clear = {{
{clear_lists}
	# every country, the player included: a planned state he has since annexed is cleaned too
	every_country = {{
		every_scope_state = {{
			limit = {{ has_variable = zwfit_any }}
			zwfit_clear_state = yes
		}}
	}}
}}

# One planner for domestic AND foreign expansion. Replaces Supply Chain Semi-Auto Builder's
# own step (called once a month from its journal entry's pulse), so both halves share one
# ranking and one queue budget instead of racing each other.
# Requires scope:zw_scope_wanted_construction_num, which SCSAB's pulse sets. This effect only
# records the request; the planner itself is the scripted GUI zwfit_run.
REPLACE:zw_effect_scsab_expand_building = {{
	# one button: any setting other than Off means domestic expansion (SCSAB's toggle) is on.
	# Older saves could have foreign on with SCSAB's toggle off; turn the toggle on for them.
	if = {{
		limit = {{
			zwfit_mode >= 1
			NOT = {{ has_variable = zw_var_expand_building }}
		}}
		set_variable = {{ name = zw_var_expand_building value = 0 }}
	}}
	# saves from before the six settings: store the setting the button shows
	if = {{
		limit = {{
			NOT = {{ has_variable = zwfit_set }}
			zwfit_combo >= 1
		}}
		set_variable = {{ name = zwfit_set value = zwfit_combo }}
		if = {{
			limit = {{ OR = {{ zwfit_combo = 2 zwfit_combo = 4 }} }}
			set_variable = zwfit_nodom
		}}
	}}
	# Request only. The planning itself runs as the scripted GUI zwfit_run, because only the HUD
	# can read the game's exact government queue count (foreign levels included).
	# Corner cases: (1) HUD not visible when this pulse fires (menus, map modes): the flag
	# persists and the run happens when the HUD shows. If a second pulse arrives first,
	# zwfit_run_wanted is overwritten and one run happens. (2) Save/load with the flag set: runs
	# once on load. (3) Hot reload mid-month: nothing to handle, no new files. (4) The setting
	# buttons still call zwfit_clear directly.
	if = {{
		limit = {{
			OR = {{
				has_variable = zw_var_expand_building
				AND = {{
					zwfit_rcombo >= 1
					has_variable = zw_var_scsab_construct_railway
				}}
				zwfit_pcombo >= 1
			}}
		}}
		set_variable = {{ name = zwfit_run_wanted value = {{ value = scope:zw_scope_wanted_construction_num }} }}
		set_variable = zwfit_run_req
	}}
}}

# Building scope (own state). Queues local_var:zwfit_levels levels of this building's type in
# the government queue. Same dispatch as SCSAB's zw_effect_scsab_start_building_construction.
zwfit_queue_domestic = {{
	save_scope_as = zwfit_d
	state = {{
{domestic_dispatch}
	}}
}}

# Building scope. Sets local_var:zwfit_levels = SCSAB's levels-per-building formula
# (zw_effect_scsab_start_building_construction_sub), capped at the queue budget left.
zwfit_calc_levels = {{
	set_local_variable = {{
		name = zwfit_levels
		value = {{
			add = weekly_profit
			divide = level_after_queued_constructions
			multiply = {{
				add = local_var:zwfit_wanted
				divide = 25000
				min = 0.002
				max = 0.010
			}}
			if = {{
				limit = {{ NOT = {{ is_building_type = building_railway }} }}
				max = {{
					add = state.infrastructure_delta
					divide = 3
				}}
			}}
			else = {{
				# railways add infrastructure instead of using it (v1.19)
				max = local_var:zwfit_rcap
			}}
			min = 1
		}}
	}}
	state = {{
		if = {{
			limit = {{ exists = root.var:zw_var_labor_threshold }}
			set_local_variable = {{
				name = zwfit_levels
				value = {{
					value = local_var:zwfit_levels
					max = {{
						add = zw_value_scsab_state_available_labor
						divide = 3000
					}}
					min = 1
				}}
			}}
		}}
	}}
	set_local_variable = {{
		name = zwfit_levels
		value = {{
			value = local_var:zwfit_levels
			max = local_var:zwfit_room
			min = 1
			floor = yes
		}}
	}}
	# Never plan more levels than the game accepts (resource, arable land and level caps).
	# Refused levels used to be charged to the budget anyway. can_queue_building_levels = N is
	# the game's own check for N more levels; step down until it passes (1 passed the filter).
	set_local_variable = {{ name = zwfit_capn value = 0 }}
	while = {{
		limit = {{
			local_var:zwfit_levels > 1
			local_var:zwfit_capn < 200
			NOT = {{ can_queue_building_levels = local_var:zwfit_levels }}
		}}
		change_local_variable = {{ name = zwfit_levels subtract = 1 }}
		change_local_variable = {{ name = zwfit_capn add = 1 }}
		change_local_variable = {{ name = zwfit_ncap add = 1 }}
	}}
}}

# Country scope (v1.20): drops this country's pending railway plans (a country switched off).
zwfit_rail_drop_plans = {{
	every_scope_state = {{
		limit = {{
			OR = {{
				has_variable = zwfit_left_railway
				has_variable = zwfit_target_railway
				has_variable = zwfit_b_railway
			}}
		}}
		if = {{ limit = {{ has_variable = zwfit_left_railway }} remove_variable = zwfit_left_railway }}
		if = {{ limit = {{ has_variable = zwfit_target_railway }} remove_variable = zwfit_target_railway }}
		if = {{ limit = {{ has_variable = zwfit_b_railway }} remove_variable = zwfit_b_railway }}
		if = {{ limit = {{ has_variable = zwfit_why_railway }} remove_variable = zwfit_why_railway }}
		save_scope_as = zwfit_s
		# scope:player = you (saved by the scripted GUI that calls this)
		scope:player = {{ remove_list_variable = {{ name = zwfit_q_railway target = scope:zwfit_s }} }}
	}}
}}

# Country scope (v1.20, you): recounts how many countries in each railway list are on.
zwfit_rsel_count = {{
	save_scope_as = zwfit_pl
	set_variable = {{ name = zwfit_rsub_on value = 0 }}
	set_variable = {{ name = zwfit_rfor_on value = 0 }}
	if = {{
		limit = {{ has_variable_list = zwfit_rsub }}
		every_in_list = {{
			variable = zwfit_rsub
			limit = {{ NOT = {{ has_variable = zwfit_rail_off }} }}
			scope:zwfit_pl = {{ change_variable = {{ name = zwfit_rsub_on add = 1 }} }}
		}}
	}}
	if = {{
		limit = {{ has_variable_list = zwfit_rfor }}
		every_in_list = {{
			variable = zwfit_rfor
			limit = {{ NOT = {{ has_variable = zwfit_rail_off }} }}
			scope:zwfit_pl = {{ change_variable = {{ name = zwfit_rfor_on add = 1 }} }}
		}}
	}}
}}

# Building scope, after zwfit_calc_levels. Stores the plan on the foreign state for the HUD.
zwfit_mark_building = {{
	save_scope_as = zwfit_b
	state = {{ save_scope_as = zwfit_s }}
	# The state goes on the player's list for this building type (zwfit_q_<type>), which is
	# all the HUD looks at. In-market and outside-market states are handled the same way.
	scope:zwfit_s = {{
		set_variable = zwfit_any
{mark_types}
	}}
}}
""")

# Part A (v1.19): railways for infrastructure in your own states, regardless of profit.
# Replaces SCSAB's railway step (zw_effect_scsab_construct_railway), which still runs first in
# SCSAB's monthly pulse, only while the government queue is below SCSAB's target size.
# Rules (approved 8 Dec): a state short on infrastructure (under 3 spare) gets railway levels;
# the railway must be 95% staffed (infrastructure comes only from staffed levels) and must
# have no levels waiting or under construction (also covers a railway you queued yourself).
# Pricey transport and profit no longer count here: Part B (the planner) ranks railways on profit.
_RAIL_EFFECT = """# Generated by tools/generate.py (v1.19). Root = the player's country, called from SCSAB's pulse.
# Part A: railways for infrastructure in your own states, regardless of profit.
REPLACE:zw_effect_scsab_construct_railway = {
	# panel counters for this month (reset even when the rule does not run)
	set_variable = { name = zwfit_rinf_s value = 0 }
	set_variable = { name = zwfit_rinf_l value = 0 }
	if = {
		limit = {
			has_variable = zw_var_scsab_construct_railway
			has_technology_researched = railways
			# railway setting includes your own states: Domestic only, My market, Everywhere
			zwfit_rdom = 1
		}
		set_local_variable = { name = zwfit_rcap value = zwfit_rail_cap }
		ordered_scope_state = {
			limit = {
				infrastructure_delta < 3
				trigger_if = {
					limit = { exists = b:building_railway }
					b:building_railway = {
						occupancy >= 0.95
						is_under_construction = no
						zwfit_rail_queued < 1
					}
				}
				trigger_else = {
					# hard stop: one first railway per state per 90 days (the game has no
					# "railway queued in this state" check for a state without one)
					NOT = { has_variable = zwfit_rail_new }
				}
				trigger_if = {
					limit = { exists = root.var:zw_var_develop_incorporated_states }
					is_incorporated = yes
				}
			}
			# SCSAB's order and state count: busiest infrastructure first, at most 25% of the target
			order_by = {
				value = infrastructure_usage
				if = {
					limit = { infrastructure_delta < 0 }
					add = 200
				}
			}
			min = 0
			max = {
				value = scope:zw_scope_wanted_construction_num
				multiply = 0.25
				min = 1
			}
			check_range_bounds = no
			if = {
				limit = { exists = b:building_railway }
				# levels to reach +3 spare, from the exact infrastructure per staffed level
				set_local_variable = {
					name = zwfit_rl
					value = {
						value = 3
						subtract = infrastructure_delta
						divide = zwfit_rail_per_level
						ceiling = yes
						min = 1
						max = local_var:zwfit_rcap
					}
				}
			}
			else = {
				# first railway in the state: 1 level
				set_local_variable = { name = zwfit_rl value = 1 }
				set_variable = { name = zwfit_rail_new days = 90 }
			}
			set_variable = { name = zwfit_dbg_rsp value = infrastructure_delta }
			set_variable = { name = zwfit_dbg_rpl value = zwfit_rail_per_level }
			set_variable = { name = zwfit_dbg_rpk value = zwfit_rail_pm_known }
			set_variable = { name = zwfit_dbg_rl value = local_var:zwfit_rl }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAIL INFRA [THIS.GetState.GetName] spare [THIS.GetState.MakeScope.Var('zwfit_dbg_rsp').GetValue|1] per-level [THIS.GetState.MakeScope.Var('zwfit_dbg_rpl').GetValue|1] methodKnown [THIS.GetState.MakeScope.Var('zwfit_dbg_rpk').GetValue|0] +[THIS.GetState.MakeScope.Var('zwfit_dbg_rl').GetValue|0]"
			remove_variable = zwfit_dbg_rsp
			remove_variable = zwfit_dbg_rpl
			remove_variable = zwfit_dbg_rpk
			remove_variable = zwfit_dbg_rl
			while = {
				count = local_var:zwfit_rl
				start_building_construction = building_railway
			}
			# Rule B (the planner, later this month) skips this railway
			set_variable = { name = zwfit_rinf_m days = 20 }
			root = {
				change_variable = { name = zwfit_rinf_s add = 1 }
				change_variable = { name = zwfit_rinf_l add = local_var:zwfit_rl }
			}
		}
	}
}
"""
write("common/scripted_effects/zwfit_railway.txt", _RAIL_EFFECT)

# ---------------------------------------------------------------- scripted GUIs (one per type)
ZWFIT_RUN = """# The planner. Requested by the monthly pulse (zwfit_run_req, set in zwfit_effects.txt) and
# executed by the HUD worker zwfit_run_go, which passes the game's exact government queue count
# (own-country AND foreign levels) as scope:gq. Scope = the player; root = the player.
zwfit_run = {
	scope = country
	is_valid = { has_variable = zwfit_run_req }
	effect = {
""" + PLANNER_BODY + """
	}
}

"""

write("common/scripted_guis/zwfit_scripted_guis.txt", """# Called by the HUD every second: copies the game's government construction queue count
# (which includes levels you invest abroad) for the planner. Scope = the player.
zwfit_sync = {
	scope = country
	effect = {
		if = {
			limit = {
				OR = {
					NOT = { has_variable = zwfit_sync_hb }
					NOT = { has_variable = zwfit_gui_queue }
					NOT = { var:zwfit_gui_queue = scope:gq }
				}
			}
			set_variable = { name = zwfit_gui_queue value = scope:gq }
			set_variable = { name = zwfit_sync_hb days = 30 }
			# no further copy for 10 game days (the planner only needs it once a month)
			set_variable = { name = zwfit_sync_cd days = 10 }
			set_variable = { name = zwfit_gui_idle value = scope:gi }
			if = { limit = { has_variable = zwfit_runs } set_variable = { name = zwfit_sync_run value = var:zwfit_runs } }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] QUEUE government queue now [THIS.GetCountry.MakeScope.Var('zwfit_gui_queue').GetValue|0] inactiveOrNotShown [THIS.GetCountry.MakeScope.Var('zwfit_gui_idle').GetValue|0] (target [THIS.GetCountry.MakeScope.ScriptValue('zw_value_scsab_wanted_construction_num')|0])"
		}
	}
}

""" + ZWFIT_RUN + """# Railway country lists (v1.20). A tick in a panel row. Scope = that country, scope:player = you.
# Switching a country off also drops its pending railway plans (both railway rows).
zwfit_rail_toggle = {
	scope = country
	saved_scopes = { player }
	effect = {
		if = {
			limit = { has_variable = zwfit_rail_off }
			remove_variable = zwfit_rail_off
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAIL SELECT on: [THIS.GetCountry.GetNameNoFormatting]"
		}
		else = {
			set_variable = zwfit_rail_off
			zwfit_rail_drop_plans = yes
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAIL SELECT off: [THIS.GetCountry.GetNameNoFormatting] (its pending railway plans dropped)"
		}
		scope:player = { zwfit_rsel_count = yes }
	}
}

# "All on" for one list. Scope = you.
zwfit_rail_allon_sub = {
	scope = country
	is_valid = { has_variable_list = zwfit_rsub }
	effect = {
		every_in_list = {
			variable = zwfit_rsub
			limit = { has_variable = zwfit_rail_off }
			remove_variable = zwfit_rail_off
		}
		zwfit_rsel_count = yes
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAIL SELECT all subjects on"
	}
}

zwfit_rail_allon_for = {
	scope = country
	is_valid = { has_variable_list = zwfit_rfor }
	effect = {
		every_in_list = {
			variable = zwfit_rfor
			limit = { has_variable = zwfit_rail_off }
			remove_variable = zwfit_rail_off
		}
		zwfit_rsel_count = yes
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAIL SELECT all foreign countries on"
	}
}

# Folds / unfolds one list. Scope = you.
zwfit_rsub_fold = {
	scope = country
	effect = {
		if = { limit = { has_variable = zwfit_rsub_open } remove_variable = zwfit_rsub_open }
		else = { set_variable = zwfit_rsub_open }
	}
}

zwfit_rfor_fold = {
	scope = country
	effect = {
		if = { limit = { has_variable = zwfit_rfor_open } remove_variable = zwfit_rfor_open }
		else = { set_variable = zwfit_rfor_open }
	}
}

# Called by the HUD 6 real seconds after the monthly run opened the rights scanner.
zwfit_scan_done = {
	scope = country
	effect = {
		if = { limit = { has_variable = zwfit_scan } remove_variable = zwfit_scan }
	}
}

# Called by the HUD when the game's answer to "may I invest in this country?" differs from what
# script last stored. Scope = that country.
zwfit_rights = {
	scope = country
	effect = {
		set_variable = zwfit_rchk
		if = {
			limit = { scope:ok > 0 }
			set_variable = zwfit_rights
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RIGHTS yes: you may invest in [THIS.GetCountry.GetNameNoFormatting]"
		}
		else = {
			if = { limit = { has_variable = zwfit_rights } remove_variable = zwfit_rights }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RIGHTS no: you may not invest in [THIS.GetCountry.GetNameNoFormatting]"
		}
	}
}

# Called by the HUD ticker after each expand press. Scope = the foreign state.
""" + each("""zwfit_tick_{s} = {{
	scope = state
	is_valid = {{ has_variable = zwfit_left_{s} }}
	effect = {{
		set_variable = {{ name = zwfit_f_valid value = scope:valid }}
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] PRESS {s} in [THIS.GetState.GetName] ([THIS.GetState.GetOwner.GetNameNoFormatting]) left [THIS.GetState.MakeScope.Var('zwfit_left_{s}').GetValue|0] target [THIS.GetState.MakeScope.Var('zwfit_target_{s}').GetValue|0] missing [THIS.GetState.MakeScope.ScriptValue('zwfit_missing_{s}')|0] guiValid [THIS.GetState.MakeScope.Var('zwfit_f_valid').GetValue|0]"
		# marks the state for 7 days so the queue-order fixer only touches levels the mod pressed
		set_variable = {{ name = zwfit_pressed days = 7 }}
		# keeps the queue-order fixer alive for two weeks after the last press
		if = {{ limit = {{ exists = scope:player }} scope:player = {{ set_variable = {{ name = zwfit_pressing days = 14 }} }} }}
		change_variable = {{ name = zwfit_left_{s} subtract = 1 }}
		if = {{
			limit = {{ var:zwfit_left_{s} < 1 }}
			remove_variable = zwfit_left_{s}
		}}
	}}
}}

# Called by the 10-press ticker after each batch of 10 expand presses.
zwfit_tick10_{s} = {{
	scope = state
	is_valid = {{ has_variable = zwfit_left_{s} }}
	effect = {{
		set_variable = {{ name = zwfit_f_valid value = scope:valid }}
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] PRESS10 {s} in [THIS.GetState.GetName] ([THIS.GetState.GetOwner.GetNameNoFormatting]) left [THIS.GetState.MakeScope.Var('zwfit_left_{s}').GetValue|0] target [THIS.GetState.MakeScope.Var('zwfit_target_{s}').GetValue|0] missing [THIS.GetState.MakeScope.ScriptValue('zwfit_missing_{s}')|0] guiValid [THIS.GetState.MakeScope.Var('zwfit_f_valid').GetValue|0]"
		# marks the state for 7 days so the queue-order fixer only touches levels the mod pressed
		set_variable = {{ name = zwfit_pressed days = 7 }}
		# keeps the queue-order fixer alive for two weeks after the last press
		if = {{ limit = {{ exists = scope:player }} scope:player = {{ set_variable = {{ name = zwfit_pressing days = 14 }} }} }}
		change_variable = {{ name = zwfit_left_{s} subtract = 10 }}
		if = {{
			limit = {{ var:zwfit_left_{s} < 1 }}
			remove_variable = zwfit_left_{s}
		}}
	}}
}}

# Called once per plan by the HUD when a plan exists but no press happens. Logs why.
zwfit_why_{s} = {{
	scope = state
	saved_scopes = {{ player valid room missing }}
	is_valid = {{
		has_variable = zwfit_left_{s}
		NOT = {{ has_variable = zwfit_why_{s} }}
	}}
	effect = {{
		set_variable = zwfit_why_{s}
		set_variable = {{ name = zwfit_f_valid value = scope:valid }}
		set_variable = {{ name = zwfit_f_room value = scope:room }}
		set_variable = {{ name = zwfit_f_missing value = scope:missing }}
		set_variable = {{ name = zwfit_f_mkt value = 0 }}
		set_variable = {{ name = zwfit_f_sub value = 0 }}
		set_variable = {{ name = zwfit_f_treaty value = 0 }}
		set_variable = {{ name = zwfit_f_bloc value = 0 }}
		set_variable = {{ name = zwfit_f_own value = 0 }}
		set_variable = {{ name = zwfit_f_canq value = 0 }}
		set_variable = {{ name = zwfit_f_bexists value = 0 }}
		if = {{ limit = {{ owner = {{ market = scope:player.market }} }} set_variable = {{ name = zwfit_f_mkt value = 1 }} }}
		if = {{ limit = {{ owner = {{ is_direct_subject_of = scope:player }} }} set_variable = {{ name = zwfit_f_sub value = 1 }} }}
		if = {{
			limit = {{
				owner = {{
					any_scope_treaty = {{
						binds = scope:player
						any_scope_article = {{
							has_type = foreign_investment_rights
							source_country = scope:player
						}}
					}}
				}}
			}}
			set_variable = {{ name = zwfit_f_treaty value = 1 }}
		}}
		if = {{ limit = {{ owner = {{ is_in_same_power_bloc = scope:player }} }} set_variable = {{ name = zwfit_f_bloc value = 1 }} }}
		if = {{
			limit = {{ exists = var:zwfit_b_{s} }}
			set_variable = {{ name = zwfit_f_bexists value = 1 }}
			if = {{
				limit = {{ var:zwfit_b_{s} = {{ levels_owned_by_country = {{ target = scope:player value >= 1 }} }} }}
				set_variable = {{ name = zwfit_f_own value = 1 }}
			}}
			if = {{
				limit = {{ var:zwfit_b_{s} = {{ can_queue_building_levels = 1 }} }}
				set_variable = {{ name = zwfit_f_canq value = 1 }}
			}}
		}}
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] WAIT {s} in [THIS.GetState.GetName] ([THIS.GetState.GetOwner.GetNameNoFormatting]) left [THIS.GetState.MakeScope.Var('zwfit_left_{s}').GetValue|0] guiValid [THIS.GetState.MakeScope.Var('zwfit_f_valid').GetValue|0] queueRoom [THIS.GetState.MakeScope.Var('zwfit_f_room').GetValue|0] missing [THIS.GetState.MakeScope.Var('zwfit_f_missing').GetValue|0] | sameMarket [THIS.GetState.MakeScope.Var('zwfit_f_mkt').GetValue|0] subject [THIS.GetState.MakeScope.Var('zwfit_f_sub').GetValue|0] rightsTreaty [THIS.GetState.MakeScope.Var('zwfit_f_treaty').GetValue|0] bloc [THIS.GetState.MakeScope.Var('zwfit_f_bloc').GetValue|0] ownLevels [THIS.GetState.MakeScope.Var('zwfit_f_own').GetValue|0] buildingExists [THIS.GetState.MakeScope.Var('zwfit_f_bexists').GetValue|0] canQueue [THIS.GetState.MakeScope.Var('zwfit_f_canq').GetValue|0]"
	}}
}}

# Called by the HUD when the game would refuse the expand press (e.g. no investment rights):
# drops this plan (replanned next month). Driven by the zwfit_drop worker in the HUD: it waits
# 60 real seconds of the button staying invalid (it is destroyed if the button turns valid first).
zwfit_drop_{s} = {{
	scope = state
	is_valid = {{ has_variable = zwfit_left_{s} }}
	effect = {{
		remove_variable = zwfit_left_{s}
		if = {{ limit = {{ has_variable = zwfit_target_{s} }} remove_variable = zwfit_target_{s} }}
		if = {{ limit = {{ has_variable = zwfit_b_{s} }} remove_variable = zwfit_b_{s} }}
		if = {{ limit = {{ has_variable = zwfit_why_{s} }} remove_variable = zwfit_why_{s} }}
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] DROP {s} in [THIS.GetState.GetName] ([THIS.GetState.GetOwner.GetNameNoFormatting]): the game refuses the investment"
	}}
}}
"""))

# ---------------------------------------------------------------- GUI
# One ticker per (state, building type). Its datamodel holds 1 item only while
# queue has room AND the per-type counter >= 1 AND levels are still missing, so the ticker is
# destroyed (and stops) the moment any of those fails. Each cycle presses expand once, then the
# scripted GUI takes 1 off the counter whether or not the press succeeded.
# The 1-press ticker also runs whenever the 10-press ticker cannot (left >= 10 and missing >= 10
# but fewer than 10 free queue slots), otherwise 1-9 free slots would stay unused until the next run.
hud_workers = each("""		flowcontainer = {{
			direction = vertical
			ignoreinvisible = yes
			datamodel = "[GetPlayer.MakeScope.GetList('zwfit_q_{s}')]"
			item = {{
				flowcontainer = {{
					direction = vertical
					ignoreinvisible = yes
					datacontext = "[Scope.GetState]"
					flowcontainer = {{
						datamodel = "[DataModelRepeatedItem(Select_int32(And3(GreaterThanOrEqualTo_CFixedPoint(Subtract_CFixedPoint(GetPlayer.MakeScope.Var('zwfit_run_wanted').GetValue, IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)), '(CFixedPoint)10'), IsValid(State.GetBuilding('{t}').QueueConstruction), And3(State.MakeScope.Var('zwfit_left_{s}').IsSet, GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.Var('zwfit_left_{s}').GetValue, '(CFixedPoint)10'), GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue('zwfit_missing_{s}'), '(CFixedPoint)10'))), '(int32)1', '(int32)0'))]"
						item = {{
							widget = {{
								size = {{ 1 1 }}
								state = {{
									name = zwfit_tick10_a
									trigger_on_create = yes
									duration = 0.25
									next = zwfit_tick10_b
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[GetScriptedGui('zwfit_tick10_{s}').Execute(GuiScope.SetRoot(State.MakeScope).AddScope('player', GetPlayer.MakeScope).AddScope('valid', MakeScopeValue(Select_CFixedPoint(IsValid(State.GetBuilding('{t}').QueueConstruction), '(CFixedPoint)1', '(CFixedPoint)0'))).End)]"
								}}
								state = {{
									name = zwfit_tick10_b
									duration = 0.25
									next = zwfit_tick10_a
								}}
							}}
						}}
					}}

					flowcontainer = {{
						datamodel = "[DataModelRepeatedItem(Select_int32(And3(GreaterThanOrEqualTo_CFixedPoint(Subtract_CFixedPoint(GetPlayer.MakeScope.Var('zwfit_run_wanted').GetValue, IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)), '(CFixedPoint)1'), IsValid(State.GetBuilding('{t}').QueueConstruction), And3(State.MakeScope.Var('zwfit_left_{s}').IsSet, GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue('zwfit_missing_{s}'), '(CFixedPoint)1'), And(GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.Var('zwfit_left_{s}').GetValue, '(CFixedPoint)1'), Not(And3(GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.Var('zwfit_left_{s}').GetValue, '(CFixedPoint)10'), GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue('zwfit_missing_{s}'), '(CFixedPoint)10'), GreaterThanOrEqualTo_CFixedPoint(Subtract_CFixedPoint(GetPlayer.MakeScope.Var('zwfit_run_wanted').GetValue, IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)), '(CFixedPoint)10')))))), '(int32)1', '(int32)0'))]"
						item = {{
							widget = {{
								size = {{ 1 1 }}
								state = {{
									name = zwfit_tick_a
									trigger_on_create = yes
									duration = 0.25
									next = zwfit_tick_b
									on_start = "[Execute(State.GetBuilding('{t}').QueueConstruction)]"
									on_start = "[GetScriptedGui('zwfit_tick_{s}').Execute(GuiScope.SetRoot(State.MakeScope).AddScope('player', GetPlayer.MakeScope).AddScope('valid', MakeScopeValue(Select_CFixedPoint(IsValid(State.GetBuilding('{t}').QueueConstruction), '(CFixedPoint)1', '(CFixedPoint)0'))).End)]"
								}}
								state = {{
									name = zwfit_tick_b
									duration = 0.25
									next = zwfit_tick_a
								}}
							}}
						}}
					}}
					flowcontainer = {{
						datamodel = "[DataModelRepeatedItem(Select_int32(And3(State.MakeScope.Var('zwfit_left_{s}').IsSet, Not(State.MakeScope.Var('zwfit_why_{s}').IsSet), Not(And3(GreaterThanOrEqualTo_CFixedPoint(Subtract_CFixedPoint(GetPlayer.MakeScope.Var('zwfit_run_wanted').GetValue, IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)), '(CFixedPoint)1'), IsValid(State.GetBuilding('{t}').QueueConstruction), GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue('zwfit_missing_{s}'), '(CFixedPoint)1')))), '(int32)1', '(int32)0'))]"
						item = {{
							widget = {{
								size = {{ 1 1 }}
								state = {{
									name = zwfit_why
									trigger_on_create = yes
									duration = 2
									on_finish = "[GetScriptedGui('zwfit_why_{s}').Execute(GuiScope.SetRoot(State.MakeScope).AddScope('player', GetPlayer.MakeScope).AddScope('valid', MakeScopeValue(Select_CFixedPoint(IsValid(State.GetBuilding('{t}').QueueConstruction), '(CFixedPoint)1', '(CFixedPoint)0'))).AddScope('room', MakeScopeValue(Subtract_CFixedPoint(GetPlayer.MakeScope.Var('zwfit_run_wanted').GetValue, IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)))).AddScope('missing', MakeScopeValue(State.MakeScope.ScriptValue('zwfit_missing_{s}'))).End)]"
								}}
							}}
						}}
					}}
					flowcontainer = {{
						datamodel = "[DataModelRepeatedItem(Select_int32(And(State.MakeScope.Var('zwfit_left_{s}').IsSet, Not(IsValid(State.GetBuilding('{t}').QueueConstruction))), '(int32)1', '(int32)0'))]"
						item = {{
							widget = {{
								size = {{ 1 1 }}
								state = {{
									name = zwfit_drop
									trigger_on_create = yes
									duration = 60
									on_finish = "[GetScriptedGui('zwfit_drop_{s}').Execute(GuiScope.SetRoot(State.MakeScope).End)]"
								}}
							}}
						}}
					}}
				}}
			}}
		}}""")

ZWFIT_HEAD_RAW = '# SCSAB Foreign Investment: status shown in Supply Chains Management.\n\nflowcontainer = {\n\tname = "widget_zwfit_workers"\n\tdirection = vertical\n\tignoreinvisible = yes\n\tspacing = 6\n\tmargin_top = 8\n\n\tdivider_clean = {}\n\n\t# ---- settings\n\ttextbox = {\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_build"\n\t}\n\tflowcontainer = {\n\t\tdirection = vertical\n\t\tspacing = 4\n\t\tmargin_left = 12\n\t\tflowcontainer = {\n\t\t\tdirection = horizontal\n\t\t\tspacing = 6\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)0\')]"\n\t\t\t\ttooltip = "zwfit_set0_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_0\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)0\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_0"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)0\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_0"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)1\')]"\n\t\t\t\ttooltip = "zwfit_set1_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_1\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)1\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_1"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)1\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_1"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)2\')]"\n\t\t\t\ttooltip = "zwfit_set2_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_2\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)2\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_2"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)2\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_2"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t\tflowcontainer = {\n\t\t\tdirection = horizontal\n\t\t\tspacing = 6\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)3\')]"\n\t\t\t\ttooltip = "zwfit_set3_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_3\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)3\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_3"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)3\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_3"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)4\')]"\n\t\t\t\ttooltip = "zwfit_set4_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_4\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)4\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_4"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)4\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_4"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)5\')]"\n\t\t\t\ttooltip = "zwfit_set5_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_5\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)5\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_5"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)5\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_5"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t}\n\n\ttextbox = {\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_rail"\n\t}\n\tflowcontainer = {\n\t\tdirection = vertical\n\t\tspacing = 4\n\t\tmargin_left = 12\n\t\tflowcontainer = {\n\t\t\tdirection = horizontal\n\t\t\tspacing = 6\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)0\')]"\n\t\t\t\ttooltip = "zwfit_rset0_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_0\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)0\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_0"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)0\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_0"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)1\')]"\n\t\t\t\ttooltip = "zwfit_rset1_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_1\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)1\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_1"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)1\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_1"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)2\')]"\n\t\t\t\ttooltip = "zwfit_rset2_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_2\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)2\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_2"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)2\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_2"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t\tflowcontainer = {\n\t\t\tdirection = horizontal\n\t\t\tspacing = 6\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)3\')]"\n\t\t\t\ttooltip = "zwfit_rset3_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_3\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)3\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_3"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)3\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_3"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)4\')]"\n\t\t\t\ttooltip = "zwfit_rset4_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_4\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)4\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_4"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)4\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_4"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)5\')]"\n\t\t\t\ttooltip = "zwfit_rset5_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_5\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)5\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_5"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)5\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_5"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t}\n\n\tdivider_clean = {}\n\n\t# ---- status\n\ttextbox = {\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_status"\n\t}\n\tflowcontainer = {\n\t\tdirection = vertical\n\t\tignoreinvisible = yes\n\t\tspacing = 3\n\t\tmargin_left = 12\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 520\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_st_queue"\n\t\t}\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 520\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_st_queue2"\n\t\t}\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 520\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_st_invest"\n\t\t}\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 520\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_st_left"\n\t\t}\n\t}\n\n\t# ---- last monthly run\n\tdivider_clean = {\n\t\tvisible = "[GetPlayer.MakeScope.Var(\'zwfit_dbg_date\').IsSet]"\n\t}\n\ttextbox = {\n\t\tvisible = "[GetPlayer.MakeScope.Var(\'zwfit_dbg_date\').IsSet]"\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_run"\n\t\ttooltip = "zwfit_report2"\n\t}\n\tflowcontainer = {\n\t\tvisible = "[GetPlayer.MakeScope.Var(\'zwfit_dbg_date\').IsSet]"\n\t\tdirection = vertical\n\t\tignoreinvisible = yes\n\t\tspacing = 3\n\t\tmargin_left = 12\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_l_budget"\n\t\t\ttooltip = "zwfit_report2"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)1\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_1"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)2\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_2"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_3"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)4\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_4"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)5\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_5"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)6\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_6"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)7\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_7"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)8\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_8"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)10\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_10"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\tflowcontainer = {\n\t\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tdirection = vertical\n\t\t\tspacing = 1\n\t\t\tmargin_left = 16\n\t\t\tmargin_bottom = 4\n\t\t\ttextbox = {\n\t\t\t\tautoresize = yes\n\t\t\t\tmax_width = 500\n\t\t\t\tmultiline = yes\n\t\t\t\talign = nobaseline\n\t\t\t\ttext = "zwfit_dd"\n\t\t\t\ttooltip = "zwfit_dtip"\n\t\t\t}\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)1\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_1"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)2\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_2"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_3"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)4\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_4"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)5\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_5"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)6\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_6"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)7\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_7"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)8\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_8"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)10\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_10"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\tflowcontainer = {\n\t\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tdirection = vertical\n\t\t\tspacing = 1\n\t\t\tmargin_left = 16\n\t\t\tmargin_bottom = 4\n\t\t\ttextbox = {\n\t\t\t\tautoresize = yes\n\t\t\t\tmax_width = 500\n\t\t\t\tmultiline = yes\n\t\t\t\talign = nobaseline\n\t\t\t\ttext = "zwfit_fd"\n\t\t\t\ttooltip = "zwfit_ftip"\n\t\t\t}\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)1\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_1"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)2\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_2"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_3"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)4\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_4"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)5\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_5"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)6\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_6"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)7\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_7"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)8\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_8"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)9\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_9"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)10\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_10"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\tflowcontainer = {\n\t\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)4\')]"\n\t\t\tdirection = vertical\n\t\t\tspacing = 1\n\t\t\tmargin_left = 16\n\t\t\tmargin_bottom = 4\n\t\t\ttextbox = {\n\t\t\t\tautoresize = yes\n\t\t\t\tmax_width = 500\n\t\t\t\tmultiline = yes\n\t\t\t\talign = nobaseline\n\t\t\t\ttext = "zwfit_rd"\n\t\t\t\ttooltip = "zwfit_rtip"\n\t\t\t}\n\t\t\ttextbox = {\n\t\t\t\tautoresize = yes\n\t\t\t\tmax_width = 500\n\t\t\t\tmultiline = yes\n\t\t\t\talign = nobaseline\n\t\t\t\ttext = "zwfit_ra"\n\t\t\t\ttooltip = "zwfit_rtip"\n\t\t\t}\n\t\t}\n\t}\n\n\t# ---- planned investments\n\tdivider_clean = {\n\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_total_missing\'), \'(CFixedPoint)1\')]"\n\t}\n\ttextbox = {\n\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_total_missing\'), \'(CFixedPoint)1\')]"\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_plans"\n\t}\n\tflowcontainer = {\n\t\tdirection = vertical\n\t\tignoreinvisible = yes\n\t\tspacing = 2\n\t\tmargin_left = 12\n\t\tflowcontainer = {\n\t\t\tdirection = vertical\n\t\t\tignoreinvisible = yes\n\t\t\tspacing = 2\n\t\t\tdatacontext = "[AccessPlayer.AccessFirstMarket]"\n\t\t\tdatamodel = "[Market.AccessMarketStates]"\n\t\t\titem = {\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue(\'zwfit_state_left\'), \'(CFixedPoint)1\')]"\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_row"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n'
# v1.19: railway country selector, under the six Railways chips
_rsel_anchor = '\t}\n\n\tdivider_clean = {}\n\n\t# ---- status'
assert ZWFIT_HEAD_RAW.count(_rsel_anchor) == 1
ZWFIT_HEAD_RAW = ZWFIT_HEAD_RAW.replace(_rsel_anchor, '\n\t\t# ---- railway country selector (v1.19): foreign countries in the Railways setting\'s scope\n\t\t# with a railway. Shown only while the setting covers foreign states and the list is not\n\t\t# empty. Folded by default (player variable zwfit_rsel_open). At most 30 rows (planner).\n\t\tflowcontainer = {\n\t\t\tdirection = vertical\n\t\t\tignoreinvisible = yes\n\t\t\tspacing = 2\n\t\t\tmargin_top = 2\n\t\t\tvisible = "[And(GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rmode\'), \'(CFixedPoint)1\'), GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.Var(\'zwfit_rsel_n\').GetValue, \'(CFixedPoint)1\'))]"\n\t\t\tbutton = {\n\t\t\t\tsize = { 420 22 }\n\t\t\t\ttooltip = "zwfit_rsel_fold_tip"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_rsel_fold\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\tflowcontainer = {\n\t\t\t\t\tdirection = horizontal\n\t\t\t\t\tignoreinvisible = yes\n\t\t\t\t\tspacing = 4\n\t\t\t\t\tbutton = {\n\t\t\t\t\t\tvisible = "[Not(GetPlayer.MakeScope.Var(\'zwfit_rsel_open\').IsSet)]"\n\t\t\t\t\t\tsize = { 18 18 }\n\t\t\t\t\t\talwaystransparent = yes\n\t\t\t\t\t\tusing = expand_arrow\n\t\t\t\t\t}\n\t\t\t\t\tbutton = {\n\t\t\t\t\t\tvisible = "[GetPlayer.MakeScope.Var(\'zwfit_rsel_open\').IsSet]"\n\t\t\t\t\t\tsize = { 18 18 }\n\t\t\t\t\t\talwaystransparent = yes\n\t\t\t\t\t\tusing = expand_arrow_expanded\n\t\t\t\t\t}\n\t\t\t\t\ttextbox = {\n\t\t\t\t\t\tvisible = "[Not(GetPlayer.MakeScope.Var(\'zwfit_rsel_open\').IsSet)]"\n\t\t\t\t\t\tautoresize = yes\n\t\t\t\t\t\talign = nobaseline\n\t\t\t\t\t\ttext = "zwfit_rsel_head_closed"\n\t\t\t\t\t}\n\t\t\t\t\ttextbox = {\n\t\t\t\t\t\tvisible = "[GetPlayer.MakeScope.Var(\'zwfit_rsel_open\').IsSet]"\n\t\t\t\t\t\tautoresize = yes\n\t\t\t\t\t\talign = nobaseline\n\t\t\t\t\t\ttext = "zwfit_rsel_head_open"\n\t\t\t\t\t}\n\t\t\t\t}\n\t\t\t}\n\t\t\tflowcontainer = {\n\t\t\t\tvisible = "[GetPlayer.MakeScope.Var(\'zwfit_rsel_open\').IsSet]"\n\t\t\t\tdirection = vertical\n\t\t\t\tignoreinvisible = yes\n\t\t\t\tspacing = 2\n\t\t\t\tmargin_left = 22\n\t\t\t\tdatamodel = "[GetPlayer.MakeScope.GetList(\'zwfit_rctry\')]"\n\t\t\t\titem = {\n\t\t\t\t\tflowcontainer = {\n\t\t\t\t\t\tdirection = horizontal\n\t\t\t\t\t\tignoreinvisible = yes\n\t\t\t\t\t\tspacing = 6\n\t\t\t\t\t\tdatacontext = "[Scope.GetCountry]"\n\t\t\t\t\t\tbutton = {\n\t\t\t\t\t\t\tusing = default_button\n\t\t\t\t\t\t\tsize = { 48 24 }\n\t\t\t\t\t\t\tenabled = "[GetPlayer.HasForeignInvestmentRights(Country.Self)]"\n\t\t\t\t\t\t\ttooltip = "zwfit_rsel_tip"\n\t\t\t\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_rail_toggle\').Execute(GuiScope.SetRoot(Country.MakeScope).AddScope(\'player\', GetPlayer.MakeScope).End)]"\n\t\t\t\t\t\t\ttextbox = {\n\t\t\t\t\t\t\t\tvisible = "[Not(Country.MakeScope.Var(\'zwfit_rail_off\').IsSet)]"\n\t\t\t\t\t\t\t\tparentanchor = center\n\t\t\t\t\t\t\t\tautoresize = yes\n\t\t\t\t\t\t\t\talign = nobaseline\n\t\t\t\t\t\t\t\ttext = "zwfit_rsel_on"\n\t\t\t\t\t\t\t}\n\t\t\t\t\t\t\ttextbox = {\n\t\t\t\t\t\t\t\tvisible = "[Country.MakeScope.Var(\'zwfit_rail_off\').IsSet]"\n\t\t\t\t\t\t\t\tparentanchor = center\n\t\t\t\t\t\t\t\tautoresize = yes\n\t\t\t\t\t\t\t\talign = nobaseline\n\t\t\t\t\t\t\t\ttext = "zwfit_rsel_off"\n\t\t\t\t\t\t\t}\n\t\t\t\t\t\t}\n\t\t\t\t\t\ttextbox = {\n\t\t\t\t\t\t\tsize = { 170 24 }\n\t\t\t\t\t\t\telide = right\n\t\t\t\t\t\t\talign = left|nobaseline\n\t\t\t\t\t\t\traw_text = "[Country.GetName]"\n\t\t\t\t\t\t}\n\t\t\t\t\t\ttextbox = {\n\t\t\t\t\t\t\tvisible = "[Not(GetPlayer.HasForeignInvestmentRights(Country.Self))]"\n\t\t\t\t\t\t\tautoresize = yes\n\t\t\t\t\t\t\talign = nobaseline\n\t\t\t\t\t\t\ttext = "zwfit_rsel_norights"\n\t\t\t\t\t\t}\n\t\t\t\t\t\ttextbox = {\n\t\t\t\t\t\t\tvisible = "[And(GetPlayer.HasForeignInvestmentRights(Country.Self), GreaterThanOrEqualTo_CFixedPoint(Country.MakeScope.Var(\'zwfit_rcan\').GetValue, \'(CFixedPoint)1\'))]"\n\t\t\t\t\t\t\tautoresize = yes\n\t\t\t\t\t\t\talign = nobaseline\n\t\t\t\t\t\t\ttext = "zwfit_rsel_can"\n\t\t\t\t\t\t}\n\t\t\t\t\t\ttextbox = {\n\t\t\t\t\t\t\tvisible = "[And(GetPlayer.HasForeignInvestmentRights(Country.Self), Not(GreaterThanOrEqualTo_CFixedPoint(Country.MakeScope.Var(\'zwfit_rcan\').GetValue, \'(CFixedPoint)1\')))]"\n\t\t\t\t\t\t\tautoresize = yes\n\t\t\t\t\t\t\talign = nobaseline\n\t\t\t\t\t\t\ttext = "zwfit_rsel_none"\n\t\t\t\t\t\t}\n\t\t\t\t\t}\n\t\t\t\t}\n\t\t\t}\n\t\t}\n' + _rsel_anchor)
# v1.20: second chip row ("Railways on profit") and two country lists (subjects / foreign countries
# with investment rights) in place of the one v1.19 selector. Built from the generated blocks.
_sel0 = ZWFIT_HEAD_RAW.index("\n\t\t# ---- railway country selector (v1.19)")
_sel1 = ZWFIT_HEAD_RAW.index(_rsel_anchor, _sel0)
_old_sel = ZWFIT_HEAD_RAW[_sel0:_sel1]
_hr = ZWFIT_HEAD_RAW.index('text = "zwfit_h_rail"')
_rw0 = ZWFIT_HEAD_RAW.index("\t\tflowcontainer = {\n\t\t\tdirection = horizontal", _hr)
_rows = ZWFIT_HEAD_RAW[_rw0:_sel0]
assert _rows.count("zwfit_rcombo") == 18, _rows.count("zwfit_rcombo")
_prow = _rows.replace("zwfit_rcombo", "zwfit_pcombo").replace("zwfit_pick_r_", "zwfit_pick_p_").replace("zwfit_rset", "zwfit_pset")
# the title sits outside the indented row container, like "Railways for infrastructure" (v1.20.1)
_ptitle = ('\t}\n\ttextbox = {\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_railp"\n\t}\n'
           '\tflowcontainer = {\n\t\tdirection = vertical\n\t\tspacing = 4\n\t\tmargin_left = 12\n')
_vis_old = "GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zwfit_rmode'), '(CFixedPoint)1')"
assert _old_sel.count(_vis_old) == 1
_open_old = "\t\t\tflowcontainer = {\n\t\t\t\tvisible = \"[GetPlayer.MakeScope.Var('zwfit_rsel_open').IsSet]\""
assert _old_sel.count(_open_old) == 1


def _sel_list(x, k, title):
    t = _old_sel.replace(_vis_old, "Or(GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zwfit_rmode'), '(CFixedPoint)%d'), GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zwfit_pmode'), '(CFixedPoint)%d'))" % (k, k))
    allon = ("\t\t\tflowcontainer = {\n\t\t\t\tvisible = \"[GetPlayer.MakeScope.Var('zwfit_rsel_open').IsSet]\"\n\t\t\t\tmargin_left = 22\n"
             "\t\t\t\tbutton = {\n\t\t\t\t\tusing = default_button\n\t\t\t\t\tsize = { 110 24 }\n\t\t\t\t\ttooltip = \"zwfit_rsel_all_tip\"\n"
             "\t\t\t\t\tonclick = \"[GetScriptedGui('zwfit_rail_allon_%s').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]\"\n"
             "\t\t\t\t\ttextbox = {\n\t\t\t\t\t\tparentanchor = center\n\t\t\t\t\t\tautoresize = yes\n\t\t\t\t\t\talign = nobaseline\n\t\t\t\t\t\ttext = \"zwfit_rsel_all\"\n\t\t\t\t\t}\n\t\t\t\t}\n\t\t\t}\n") % x
    t = t.replace(_open_old, allon + _open_old)
    t = (t.replace("zwfit_rsel_fold_tip", "zwfit_r%s_fold_tip" % x).replace("zwfit_rsel_fold", "zwfit_r%s_fold" % x)
          .replace("zwfit_rsel_open", "zwfit_r%s_open" % x).replace("zwfit_rsel_head_closed", "zwfit_r%s_head_closed" % x)
          .replace("zwfit_rsel_head_open", "zwfit_r%s_head_open" % x).replace("'zwfit_rsel_n'", "'zwfit_r%s_n'" % x)
          .replace("zwfit_rctry", "zwfit_r%s" % x))
    lines = t.split("\n")
    # replace the three v1.19 comment lines
    assert lines[1].startswith("\t\t# ---- railway country selector")
    return "\n".join([lines[0], "\t\t# ---- railway country list (v1.20): " + title] + [l for l in lines[1:] if not l.startswith("\t\t#")])


ZWFIT_HEAD_RAW = (ZWFIT_HEAD_RAW[:_sel0] + "\n" + _ptitle + _prow.rstrip("\n") + "\n"
                  + _sel_list("sub", 1, "your subjects you may invest in")
                  + _sel_list("for", 2, "foreign countries (not your subjects) you may invest in")
                  + ZWFIT_HEAD_RAW[_sel1:])
_m = '\t\tflowcontainer = {\n\t\t\tdirection = vertical\n\t\t\tignoreinvisible = yes\n\t\t\tspacing = 2\n\t\t\tdatacontext = "[AccessPlayer.AccessFirstMarket]"'
assert ZWFIT_HEAD_RAW.count(_m) == 1
ZWFIT_HEAD = ZWFIT_HEAD_RAW[:ZWFIT_HEAD_RAW.index(_m)]
PANEL_ROWS = "\n".join(f"""		flowcontainer = {{
			direction = vertical
			ignoreinvisible = yes
			spacing = 2
			datamodel = "[GetPlayer.MakeScope.GetList('zwfit_q_{short(t)}')]"
			item = {{
				flowcontainer = {{
					direction = vertical
					ignoreinvisible = yes
					datacontext = "[Scope.GetState]"
					textbox = {{
						visible = "[State.MakeScope.Var('zwfit_left_{short(t)}').IsSet]"
						autoresize = yes
						align = nobaseline
						raw_text = "[State.GetName] ([State.GetOwner.GetNameNoFormatting]) #g {short(t).replace('_', ' ')}#!: #v [State.MakeScope.Var('zwfit_left_{short(t)}').GetValue|0]#! levels to go"
					}}
					textbox = {{
						visible = "[And(State.MakeScope.Var('zwfit_left_{short(t)}').IsSet, Not(IsValid(State.GetBuilding('{t}').QueueConstruction)))]"
						autoresize = yes
						align = nobaseline
						margin_left = 16
						raw_text = "#R Can't invest#! (hover for the reason)"
						tooltip = "[State.GetBuilding('{t}').GetQueueConstructionTooltip]"
					}}
				}}
			}}
		}}""" for t in TYPES)
write("gui/zwfit_widgets.gui", ZWFIT_HEAD + PANEL_ROWS + "\n\t}\n}\n", bom=False)
VANILLA = Path(VIC3_GAME_DIR) / "gui/timemanip.gui"
if VANILLA.exists():
    lines = VANILLA.read_text(encoding="utf-8-sig").split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("\ttype pause_border = widget {"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i] == "\t}")
    pause_border = "\n".join(lines[start:end])
else:
    # No game install here: cut the vanilla block out of the existing generated HUD file (it is
    # followed by the mod's own children, starting at the queue-count sync comment).
    print("note: pause_border taken from existing gui/0000_zwfit_hud.gui")
    lines = (ROOT / "gui/0000_zwfit_hud.gui").read_text(encoding="utf-8-sig").split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("\ttype pause_border = widget {"))
    end = next(i for i in range(start + 1, len(lines)) if "# ---- zwfit: queue-count sync" in lines[i])
    while lines[end - 1].strip() == "":
        end -= 1
    pause_border = "\n".join(lines[start:end])
write("gui/0000_zwfit_hud.gui", f"""# SCSAB Foreign Investment: always-on investor.
# Copy of vanilla pause_border (gui/timemanip.gui, 1.15.3) with one extra child. GUI types are
# first-loaded-wins and this file sorts first, so this copy replaces the vanilla one.
# pause_border is part of the in-game HUD, so the workers below run whenever you are in game.

types zwfit_hud_types
{{
{pause_border}

		# ---- zwfit: queue-count sync (sets a variable only, never builds) ----
		# Exists only while the stored count differs from the game's, so it fires on every change
		# (a looping timer stopped firing after a while in 1.15.3).
		flowcontainer = {{
			datamodel = "[DataModelRepeatedItem(Select_int32(Or(Not(GetPlayer.MakeScope.Var('zwfit_gui_queue').IsSet), And(Not(GetPlayer.MakeScope.Var('zwfit_sync_cd').IsSet), Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.Var('zwfit_gui_queue').GetValue, IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue))))), '(int32)1', '(int32)0'))]"
			item = {{
				widget = {{
					size = {{ 1 1 }}
					state = {{
						name = zwfit_sync_a
						trigger_on_create = yes
						duration = 0.2
						next = zwfit_sync_b
						on_start = "[GetScriptedGui('zwfit_sync').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).AddScope('gq', MakeScopeValue(IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue))).AddScope('gi', MakeScopeValue(IntToFixedPoint(GetPlayer.GetNumInactiveAndNonShownGovernmentConstructionQueueElements))).End)]"
					}}
					state = {{
						name = zwfit_sync_b
						duration = 1
						next = zwfit_sync_a
					}}
				}}
			}}
		}}

		# ---- zwfit: queue-order fixer ----
		# The expand press is the game's own invest button, which queues at the top while Alt is
		# held (and 5/10 levels with Shift/Ctrl). If the top of the queue is a brand-new (0%)
		# foreign investment of yours while a started construction sits behind it, it was put on
		# top: move it to the bottom. One worker per started element among the next 30.
		# Exists only for two game weeks after the mod's last press (player variable zwfit_pressing).
		flowcontainer = {{
			direction = vertical
			datamodel = "[DataModelRepeatedItem(Select_int32(GetPlayer.MakeScope.Var('zwfit_pressing').IsSet, '(int32)1', '(int32)0'))]"
			item = {{
		flowcontainer = {{
			direction = vertical
			datamodel = "[DataModelFirst(DataModelSkipFirst(AccessPlayer.AccessGovernmentConstructionQueue, '(int32)1'), '(int32)30')]"
			item = {{
				flowcontainer = {{
					direction = vertical
					datamodel = "[DataModelRepeatedItem(Select_int32(And(GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zwfit_mode'), '(CFixedPoint)1'), GreaterThan_float(ConstructionQueueElement.CalcPercentComplete, '(float)0')), '(int32)1', '(int32)0'))]"
					item = {{
						flowcontainer = {{
							direction = vertical
							datamodel = "[DataModelFirst(AccessPlayer.AccessGovernmentConstructionQueue, '(int32)1')]"
							item = {{
								flowcontainer = {{
									direction = vertical
									datamodel = "[DataModelRepeatedItem(Select_int32(And3(And(Not(ConstructionQueueElement.GetState.GetOwner.IsLocalPlayer), ConstructionQueueElement.GetState.MakeScope.Var('zwfit_pressed').IsSet), And(ConstructionQueueElement.GetInvestorCountry.IsLocalPlayer, Not(ConstructionQueueElement.IsPrivatelyFundedConstruction)), And(LessThanOrEqualTo_float(ConstructionQueueElement.CalcPercentComplete, '(float)0'), ConstructionQueueElement.IsValidConstruction)), '(int32)1', '(int32)0'))]"
									item = {{
										widget = {{
											size = {{ 1 1 }}
											state = {{
												name = zwfit_fix_a
												trigger_on_create = yes
												duration = 0.3
												next = zwfit_fix_b
												on_finish = "[Execute(ConstructionQueueElement.MoveToBottom)]"
											}}
											state = {{
												name = zwfit_fix_b
												duration = 0.3
												next = zwfit_fix_a
											}}
										}}
									}}
								}}
							}}
						}}
					}}
				}}
			}}
		}}
			}}
		}}

		# ---- zwfit: planner run ----
		# The monthly pulse only sets the flag zwfit_run_req; this worker runs the planner (scripted
		# GUI zwfit_run) with the game's exact government queue count. The effect removes the flag
		# first, so the widget is destroyed and cannot run twice.
		# Corner cases: if the HUD is not visible when the pulse fires (menus, map modes) the flag
		# persists and the run happens when the HUD shows; a second pulse before that overwrites
		# zwfit_run_wanted and still gives one run. A save loaded with the flag set runs once.
		flowcontainer = {{
			datamodel = "[DataModelRepeatedItem(Select_int32(GetPlayer.MakeScope.Var('zwfit_run_req').IsSet, '(int32)1', '(int32)0'))]"
			item = {{
				widget = {{
					size = {{ 1 1 }}
					state = {{
						name = zwfit_run_go
						trigger_on_create = yes
						duration = 0.1
						on_finish = "[GetScriptedGui('zwfit_run').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).AddScope('gq', MakeScopeValue(IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue))).End)]"
					}}
				}}
			}}
		}}

		# ---- zwfit: investment-rights scanner ----
		# For every foreign country on the planner's list, asks the game whether you may invest
		# there and stores the answer when it is new or has changed.
		# Exists only while the planner's flag zwfit_scan is set (once a month, 6 real seconds).
		flowcontainer = {{
			direction = vertical
			datamodel = "[DataModelRepeatedItem(Select_int32(GetPlayer.MakeScope.Var('zwfit_scan').IsSet, '(int32)1', '(int32)0'))]"
			item = {{
				flowcontainer = {{
				direction = vertical
				widget = {{
					size = {{ 1 1 }}
					state = {{
						name = zwfit_scan_close
						trigger_on_create = yes
						duration = 6
						on_finish = "[GetScriptedGui('zwfit_scan_done').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"
					}}
				}}
		flowcontainer = {{
			direction = vertical
			datamodel = "[GetPlayer.MakeScope.GetList('zwfit_ctry')]"
			item = {{
				flowcontainer = {{
				direction = vertical
				datacontext = "[Scope.GetCountry]"
				flowcontainer = {{
					direction = vertical
					datamodel = "[DataModelRepeatedItem(Select_int32(Or(Not(Country.MakeScope.Var('zwfit_rchk').IsSet), Or(And(GetPlayer.HasForeignInvestmentRights(Country.Self), Not(Country.MakeScope.Var('zwfit_rights').IsSet)), And(Not(GetPlayer.HasForeignInvestmentRights(Country.Self)), Country.MakeScope.Var('zwfit_rights').IsSet))), '(int32)1', '(int32)0'))]"
					item = {{
						widget = {{
							size = {{ 1 1 }}
							state = {{
								name = zwfit_rights_a
								trigger_on_create = yes
								duration = 0.5
								next = zwfit_rights_b
								on_finish = "[GetScriptedGui('zwfit_rights').Execute(GuiScope.SetRoot(Country.MakeScope).AddScope('ok', MakeScopeValue(Select_CFixedPoint(GetPlayer.HasForeignInvestmentRights(Country.Self), '(CFixedPoint)1', '(CFixedPoint)0'))).End)]"
							}}
							state = {{
								name = zwfit_rights_b
								duration = 1
								next = zwfit_rights_a
							}}
						}}
					}}
				}}
				}}
			}}
		}}
				}}
			}}
		}}

		# ---- zwfit: foreign investment workers (invisible, 1x1) ----
		# One list of planned states per building type; three workers per list entry.
{hud_workers}
	}}
}}
""", bom=False)

# ---------------------------------------------------------------- localization
write("localization/english/zwfit_l_english.yml", f"""l_english:
 zwfit_set0_button: "{BUILD} - Expansion: Off"
 zwfit_set0_button_desc: "Stops all automatic expansion, domestic and foreign."
 zwfit_set1_button: "Expansion: Domestic only"
 zwfit_set1_button_desc: "Expands only your own buildings."
 zwfit_set2_button: "Expansion: Subjects only"
 zwfit_set2_button_desc: "Invests only in your subjects' buildings (no domestic expansion)."
 zwfit_set3_button: "Expansion: My market"
 zwfit_set3_button_desc: "Expands your own buildings and invests in foreign buildings inside your market, subjects in your market included."
 zwfit_set4_button: "Expansion: Outside my market"
 zwfit_set4_button_desc: "Invests only in foreign buildings outside your market (no domestic expansion)."
 zwfit_set5_button: "Expansion: Everywhere"
 zwfit_set5_button_desc: "Expands your own buildings and invests in foreign buildings everywhere you have investment rights."
 zwfit_rset0_button: "Railways: Off"
 zwfit_rset0_button_desc: "No railways for infrastructure. Railways can still grow on profit (row below)."
 zwfit_rset1_button: "Railways: Domestic only"
 zwfit_rset1_button_desc: "Your own states short on infrastructure (under 3 spare) get railway levels, whatever the profit."
 zwfit_rset2_button: "Railways: Subjects only"
 zwfit_rset2_button_desc: "Your subjects' states short on infrastructure get railway levels, whatever the profit. Only railways that already exist, only subjects you may invest in."
 zwfit_rset3_button: "Railways: My market"
 zwfit_rset3_button_desc: "Your own states and foreign states inside your market that are short on infrastructure get railway levels, whatever the profit. Abroad only railways that already exist."
 zwfit_rset4_button: "Railways: Outside my market"
 zwfit_rset4_button_desc: "Foreign states outside your market that are short on infrastructure get railway levels, whatever the profit. Only railways that already exist."
 zwfit_rset5_button: "Railways: Everywhere"
 zwfit_rset5_button_desc: "Your own states and every foreign state you may invest in that is short on infrastructure get railway levels, whatever the profit. Abroad only railways that already exist."
 zwfit_h_build: "#bold Buildings#!"
 zwfit_h_rail: "#bold Railways for infrastructure#!"
 zwfit_chip_0: "Off"
 zwfit_chip_sel_0: "#v Off#!"
 zwfit_chip_1: "Domestic"
 zwfit_chip_sel_1: "#v Domestic#!"
 zwfit_chip_2: "Subjects"
 zwfit_chip_sel_2: "#v Subjects#!"
 zwfit_chip_3: "My market"
 zwfit_chip_sel_3: "#v My market#!"
 zwfit_chip_4: "Outside market"
 zwfit_chip_sel_4: "#v Outside market#!"
 zwfit_chip_5: "Everywhere"
 zwfit_chip_sel_5: "#v Everywhere#!"
 zwfit_h_status: "#bold Automatic expansion#! #g ({BUILD})#!"
 zwfit_st_queue: "Construction queue: #v [GetPlayer.GetNumGovernmentConstructionsInQueue]#! of #v [GetPlayer.MakeScope.ScriptValue('zw_value_scsab_wanted_construction_num')|0]#! target"
 zwfit_st_queue2: "#g Last copy taken by the interface: [GetPlayer.MakeScope.Var('zwfit_gui_queue').GetValue|0] in the queue.#!"
 zwfit_st_invest: "Adding more: #v [Select_CString(GreaterThanOrEqualTo_CFixedPoint(Subtract_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zw_value_scsab_wanted_construction_num'), IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)), '(CFixedPoint)1'), 'yes', 'no, the queue is full')]#!"
 zwfit_st_left: "Foreign levels still to invest: #v [GetPlayer.MakeScope.ScriptValue('zwfit_total_missing')|0]#!"
 zwfit_h_run: "#bold Last monthly run#! #g (hover a line for details)#!"
 zwfit_l_budget: "Free queue slots: #v [GetPlayer.MakeScope.Var('zwfit_dbg_room0').GetValue|0]#! at the start of the run, #v [GetPlayer.MakeScope.Var('zwfit_dbg_room1').GetValue|0]#! still unused at the end"
 zwfit_d_1: "Domestic buildings: #g not part of the current setting#!"
 zwfit_d_2: "Domestic buildings: nothing new, the construction queue was already at its target size"
 zwfit_d_3: "Domestic buildings: nothing new, you own none of the building types SCSAB expands"
 zwfit_d_4: "Domestic buildings: nothing new, none of them is at least 95% staffed"
 zwfit_d_5: "Domestic buildings: nothing new, the 95% staffed ones all make a loss"
 zwfit_d_6: "Domestic buildings: nothing new, those buildings cannot add more levels right now"
 zwfit_d_7: "Domestic buildings: nothing new, their states have too little free labor"
 zwfit_d_8: "Domestic buildings: nothing new, eligible ones exist but more profitable buildings used up the free queue slots"
 zwfit_d_10: "Domestic buildings: queued #v [GetPlayer.MakeScope.Var('zwfit_dbg_ndoma').GetValue|0]#! new levels"
 zwfit_dd: "#g Checks:#! #v [GetPlayer.MakeScope.Var('zwfit_dbg_bd0').GetValue|0]#! of the types #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_bd1').GetValue|0]#! 95% staffed #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_bd2').GetValue|0]#! profitable #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_bd3').GetValue|0]#! can add levels #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_bd4').GetValue|0]#! enough labor"
 zwfit_f_1: "Foreign buildings: #g not part of the current setting#!"
 zwfit_f_2: "Foreign buildings: nothing new, the construction queue was already at its target size"
 zwfit_f_3: "Foreign buildings: nothing new, there are none of the building types SCSAB expands where you may invest"
 zwfit_f_4: "Foreign buildings: nothing new, none of them is at least 95% staffed"
 zwfit_f_5: "Foreign buildings: nothing new, the 95% staffed ones all make a loss"
 zwfit_f_6: "Foreign buildings: nothing new, those buildings cannot add more levels right now"
 zwfit_f_7: "Foreign buildings: nothing new, their states have too little free labor"
 zwfit_f_8: "Foreign buildings: nothing new, eligible ones exist but more profitable buildings used up the free queue slots"
 zwfit_f_10: "Foreign buildings: queued #v [GetPlayer.MakeScope.Var('zwfit_dbg_nfor').GetValue|0]#! new levels"
 zwfit_fd: "#g Checks:#! #v [GetPlayer.MakeScope.Var('zwfit_dbg_bf0').GetValue|0]#! of the types #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_bf1').GetValue|0]#! 95% staffed #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_bf2').GetValue|0]#! profitable #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_bf3').GetValue|0]#! can add levels #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_bf4').GetValue|0]#! enough labor"
 zwfit_dtip: "Each number counts the buildings that also passed every check before it:\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bd0').GetValue|0]#! of the building types SCSAB expands\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bd1').GetValue|0]#! of them at least 95% staffed\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bd2').GetValue|0]#! also profitable\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bd3').GetValue|0]#! also able to add levels now\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bd4').GetValue|0]#! also in a state with enough free labor (and incorporated, if that option is on)\\n\\nThose are ranked by profit per level and share the free queue slots with foreign buildings."
 zwfit_ftip: "Each number counts the buildings that also passed every check before it, in countries this setting covers and you may invest in:\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bf0').GetValue|0]#! of the building types SCSAB expands\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bf1').GetValue|0]#! of them at least 95% staffed\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bf2').GetValue|0]#! also profitable\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bf3').GetValue|0]#! also able to add levels now\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_bf4').GetValue|0]#! also in a state with enough free labor\\n\\nThose are ranked together with domestic buildings by profit per level."
 zwfit_r_1: "Railways on profit: #g off#!"
 zwfit_r_2: "Railways: nothing new, SCSAB's railway option is off"
 zwfit_r_3: "Railways: nothing new, Railways is not researched yet"
 zwfit_r_4: "Railways for profit: nothing new, no railway in the states this setting covers"
 zwfit_r_5: "Railways for profit: nothing new, none of those railways is at least 95% staffed"
 zwfit_r_6: "Railways for profit: nothing new, the 95% staffed ones all make a loss"
 zwfit_r_7: "Railways for profit: nothing new, those railways cannot add more levels right now"
 zwfit_r_8: "Railways for profit: nothing new, their states have too little free labor"
 zwfit_r_9: "Railways for profit: nothing new, eligible railways exist but more profitable buildings used up the free queue slots"
 zwfit_r_10: "Railways for profit: queued #v [GetPlayer.MakeScope.Var('zwfit_dbg_nrdl').GetValue|0]#! levels on #v [GetPlayer.MakeScope.Var('zwfit_dbg_nrdp').GetValue|0]#! of your railways and #v [GetPlayer.MakeScope.Var('zwfit_dbg_nrpl').GetValue|0]#! levels on #v [GetPlayer.MakeScope.Var('zwfit_dbg_nrps').GetValue|0]#! foreign railways"
 zwfit_rd: "#g Checks:#! #v [GetPlayer.MakeScope.Var('zwfit_dbg_fs').GetValue|0]#! railways #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_f1').GetValue|0]#! 95% staffed #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_f2').GetValue|0]#! profitable #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_f3').GetValue|0]#! can add levels #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_f4').GetValue|0]#! enough free labor"
 zwfit_ra: "Railways for infrastructure: #v [GetPlayer.MakeScope.Var('zwfit_rinf_s').GetValue|0]#! of your states got #v [GetPlayer.MakeScope.Var('zwfit_rinf_l').GetValue|0]#! levels, #v [GetPlayer.MakeScope.Var('zwfit_rinf_fs').GetValue|0]#! states abroad got #v [GetPlayer.MakeScope.Var('zwfit_rinf_fl').GetValue|0]#!"
 zwfit_rtip: "Railways for infrastructure: each of your states with under 3 spare infrastructure gets railway levels whatever the profit, if its railway is at least 95% staffed and has no levels waiting in the queue. At most a quarter of the queue target in states each month, busiest first.\\n\\nRailways for profit: your railways and the foreign ones this setting covers compete with your other buildings on profit per level. Each number counts the railways that also passed every check before it:\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_fs').GetValue|0]#! railways in the covered states\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_f1').GetValue|0]#! at least 95% staffed\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_f2').GetValue|0]#! also profitable\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_f3').GetValue|0]#! also able to add levels now\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_f4').GetValue|0]#! also with enough free labor\\n\\nEach check alone: 95% staffed #v [GetPlayer.MakeScope.Var('zwfit_dbg_fo').GetValue|0]#!, profitable #v [GetPlayer.MakeScope.Var('zwfit_dbg_fp').GetValue|0]#!, able to add levels #v [GetPlayer.MakeScope.Var('zwfit_dbg_fq').GetValue|0]#!."
 zwfit_rsel_head_closed: "Foreign countries: #v [GetPlayer.MakeScope.Var('zwfit_rsel_on').GetValue|0]#! of #v [GetPlayer.MakeScope.Var('zwfit_rsel_n').GetValue|0]#! on #g (click to unfold)#!"
 zwfit_rsel_head_open: "Foreign countries: #v [GetPlayer.MakeScope.Var('zwfit_rsel_on').GetValue|0]#! of #v [GetPlayer.MakeScope.Var('zwfit_rsel_n').GetValue|0]#! on #g (click to fold)#!"
 zwfit_rsel_fold_tip: "Choose which foreign countries get railways. A country you have not touched is on, and new countries join on."
 zwfit_rsel_on: "#v On#!"
 zwfit_rsel_off: "Off"
 zwfit_rsel_tip: "Include or skip this country's railways (both railway rows). Skipping also drops its railway plans for this month."
 zwfit_rsel_can: "#v [Country.MakeScope.Var('zwfit_rcan').GetValue|0]#! railways can grow"
 zwfit_rsel_none: "no railway ready now"
 zwfit_rsel_norights: "#g no investment rights#!"
 zwfit_h_railp: "#bold Railways on profit#!"
 zwfit_pset0_button: "Railways on profit: Off"
 zwfit_pset0_button_desc: "Railways never join the profit ranking."
 zwfit_pset1_button: "Railways on profit: Domestic only"
 zwfit_pset1_button_desc: "Your own railways compete on profit with all your other buildings."
 zwfit_pset2_button: "Railways on profit: Subjects only"
 zwfit_pset2_button_desc: "Your subjects' railways compete on profit with the other buildings."
 zwfit_pset3_button: "Railways on profit: My market"
 zwfit_pset3_button_desc: "Your own railways and foreign railways inside your market compete on profit with the other buildings."
 zwfit_pset4_button: "Railways on profit: Outside my market"
 zwfit_pset4_button_desc: "Foreign railways outside your market compete on profit with the other buildings."
 zwfit_pset5_button: "Railways on profit: Everywhere"
 zwfit_pset5_button_desc: "Your own railways and foreign railways everywhere you may invest compete on profit with the other buildings."
 zwfit_rsub_head_closed: "Subjects: #v [GetPlayer.MakeScope.Var('zwfit_rsub_on').GetValue|0]#! of #v [GetPlayer.MakeScope.Var('zwfit_rsub_n').GetValue|0]#! on #g (click to unfold)#!"
 zwfit_rsub_head_open: "Subjects: #v [GetPlayer.MakeScope.Var('zwfit_rsub_on').GetValue|0]#! of #v [GetPlayer.MakeScope.Var('zwfit_rsub_n').GetValue|0]#! on #g (click to fold)#!"
 zwfit_rsub_fold_tip: "Choose which of your subjects get railways. All are on unless you switch one off; new subjects join on."
 zwfit_rfor_head_closed: "Foreign countries: #v [GetPlayer.MakeScope.Var('zwfit_rfor_on').GetValue|0]#! of #v [GetPlayer.MakeScope.Var('zwfit_rfor_n').GetValue|0]#! on #g (click to unfold)#!"
 zwfit_rfor_head_open: "Foreign countries: #v [GetPlayer.MakeScope.Var('zwfit_rfor_on').GetValue|0]#! of #v [GetPlayer.MakeScope.Var('zwfit_rfor_n').GetValue|0]#! on #g (click to fold)#!"
 zwfit_rfor_fold_tip: "Choose which foreign countries you may invest in (not your subjects) get railways. All are on unless you switch one off; new countries join on."
 zwfit_rsel_all: "All on"
 zwfit_rsel_all_tip: "Switch every country in this list back on."
 zwfit_run_cands: "Candidates: #v [GetPlayer.MakeScope.Var('zwfit_dbg_ndomc').GetValue|0]#! domestic, #v [GetPlayer.MakeScope.Var('zwfit_dbg_nforc').GetValue|0]#! foreign"
 zwfit_run_planned: "Planned: #v [GetPlayer.MakeScope.Var('zwfit_dbg_ndom').GetValue|0]#! domestic and #v [GetPlayer.MakeScope.Var('zwfit_dbg_nfor').GetValue|0]#! foreign, from a budget of #v [GetPlayer.MakeScope.Var('zwfit_dbg_room0').GetValue|0]#! levels (#v [GetPlayer.MakeScope.Var('zwfit_dbg_room1').GetValue|0]#! left)"
 zwfit_h_plans: "#bold Planned foreign investments#!"
 zwfit_row: "[State.GetName] ([State.GetOwner.GetNameNoFormatting]): #v [State.MakeScope.ScriptValue('zwfit_state_left')|0]#! levels to go"
 zwfit_report2: "Target formula: gov points #v [GetPlayer.MakeScope.Var('zwfit_dbg_pts').GetValue|0]#! x (1 - private share #v [GetPlayer.MakeScope.Var('zwfit_dbg_priv').GetValue|2]#!) / max progress per construction #v [GetPlayer.MakeScope.Var('zwfit_dbg_maxp').GetValue|2]#! x 2 x added constructions #v [GetPlayer.MakeScope.Var('zwfit_dbg_weight').GetValue|2]#! = target #v [GetPlayer.MakeScope.Var('zwfit_dbg_wanted').GetValue|0]#! levels. Queued at run start: about #v [GetPlayer.MakeScope.Var('zwfit_dbg_wanted').GetValue|0]#! - #v [GetPlayer.MakeScope.Var('zwfit_dbg_room0').GetValue|0]#!. Per-building lines: logs/game.log, search zwfit."
""")

write("README.md", """# SCSAB Foreign Investment

Add-on for Supply Chain Semi-Auto Builder (workshop 3357811223). Adds two six-way settings to
its Supply Chains Management journal entry:

- Buildings: Off / Domestic only / Subjects only / My market / Outside my market / Everywhere.
- Railways: the same six choices, for railways only.

Railways (v1.19): in your own states, a state short on infrastructure (under 3 spare) gets
railway levels whatever the profit, if its railway is 95% staffed and has no levels waiting
(REPLACE:zw_effect_scsab_construct_railway, levels from the railway's production method).
Otherwise every railway, yours and the foreign ones the setting covers, joins the profit
ranking like any other building. Abroad railways are profit only, and a folded country list
under the Railways chips lets you skip single countries.

Any Buildings setting except Off turns SCSAB's own expand toggle on (so its labor and
building-type options apply). Domestic only expands your own buildings and nothing abroad;
Subjects only and Outside my market invest abroad without expanding your own buildings; My
market and Everywhere do both.

- Replaces SCSAB's monthly expansion step (REPLACE:zw_effect_scsab_expand_building) with one
  planner: domestic buildings and foreign buildings are filtered with SCSAB's rules and ranked
  together by SCSAB's profit-per-level order, with no foreign bias. Foreign targets need no
  ownership: you do not have to own levels in a foreign state first, only the game's own
  investment rights apply.
- One queue budget: wanted - levels already in the government queue. The planner runs from the
  HUD (scripted GUI zwfit_run, worker zwfit_run_go) a moment after SCSAB's monthly pulse, with
  the game's exact queue count (foreign levels included). Each building takes SCSAB's
  levels-per-building count, capped at what is left of the budget.
- Each monthly run first drops last month's unfinished foreign plans, then replans.
- Domestic levels are queued directly. Foreign levels are marked on the state; an invisible
  HUD widget (copy of vanilla pause_border in gui/0000_zwfit_hud.gui) presses the game's own
  expand button as you, one press every 0.5 seconds. When room in the queue, presses left and
  missing levels are all 10 or more, a second ticker presses 10 times per 0.5 seconds instead.
- The game checks each press itself: a ticker only runs while the invest button is valid (that
  check includes your investment rights), and stops as soon as the game says no.
- Hard caps per ticker: per-type counter decremented by a scripted GUI each press, the
  levels-missing check, and the queue-length check. Any one failing destroys the ticker.
- Refused plans: if the game keeps refusing a plan's button for 60 seconds, the plan is dropped
  and planned again next month.
- Investment-rights scanner: for a few seconds after each monthly run, the HUD asks the game
  which foreign countries you may invest in and keeps the answers for the planner.
- Queue-order fixer: a brand-new foreign investment of yours that lands at the top of the queue
  ahead of an already started construction is moved to the bottom.
- Subjects only: your direct subjects, in any market. My market: any foreign owner in your
  market. Outside my market: only states outside your market. Everywhere: anywhere.
- Every planned state sits on a per-type list on the player (zwfit_q_<type>); the HUD walks
  only those lists, in or outside your market alike.

Single player only (multiplayer_synchronized is false): plans are stored on states without an
owner tag.

Does not edit the workshop mod; it INJECTs into je_zw_expand_buildings and REPLACEs its
expansion step (zw_effect_scsab_expand_building).

Tools (Python 3, standard library only)
- tools/generate.py writes every game file. Run: python3 tools/generate.py
  (Windows: C:\\Python313\\python.exe tools\\generate.py). It reads the vanilla pause_border
  from VIC3_GAME_DIR (default: the Steam Victoria 3 game folder) and SCSAB's railway effect
  from SCSAB_DIR (default: the Steam workshop folder of mod 3357811223; only for the hash pin since v1.19). When those folders do
  not exist it falls back to the copies already embedded in the generated files, so it also
  runs without the game installed.
- tools/check.py checks the generated files (brace balance, localization keys, scripted GUIs,
  scripted effects, per-type workers, no debug_log in prod). Run: python3 tools/check.py
""", bom=False)

# files from older versions that this generator no longer writes
for d in ("common", "gui", "localization"):
    for f in (ROOT / d).rglob("*"):
        if f.is_file() and f.resolve() not in WRITTEN:
            f.unlink()
            print("removed stale", f.relative_to(ROOT))
print("done:", ROOT)

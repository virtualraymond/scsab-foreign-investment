"""Generates every file of SCSAB Foreign Investment (add-on for Supply Chain Semi-Auto Builder).

Run from anywhere:  C:\\Python313\\python.exe tools\\generate.py
Building types match the ones Supply Chain Semi-Auto Builder expands at home.
Every planned building gets its own per-type state variables, so several buildings in one
foreign state can be expanded at once (like the domestic expansion does).
"""
from pathlib import Path
import os
import re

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
SLOTS = 16
import datetime
BUILD = "v1.16 " + datetime.datetime.now().strftime("%H:%M")  # shown in labels to spot hot reloads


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
  "version": "1.17.0",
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

# The panel's chips call these scripted GUIs; their effects are copied from the buttons above.
_btn = (ROOT / "common/scripted_buttons/zwfit_buttons.txt").read_text(encoding="utf-8-sig")
_picks = []
for _m in re.finditer(r"^zwfit_(r?)set(\d)_button = \{.*?hidden_effect = \{\n(.*?)\n\t\t\}\n\t\}\n\}", _btn, re.S | re.M):
    _picks.append("zwfit_pick_%s_%s = {\n\tscope = country\n\teffect = {\n%s\n\t}\n}\n" % ("r" if _m.group(1) else "b", _m.group(2), _m.group(3)))
assert len(_picks) == 12, len(_picks)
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
clear_slots = "\n".join(f"\tif = {{ limit = {{ has_variable = zwfit_slot_{k} }} remove_variable = zwfit_slot_{k} }}" for k in range(1, SLOTS + 1))
take_slot = "\n".join(f"""\t{'if' if k == 1 else 'else_if'} = {{
\t\tlimit = {{ NOT = {{ has_variable = zwfit_slot_{k} }} }}
\t\tset_variable = {{ name = zwfit_slot_{k} value = scope:zwfit_s }}
\t\tscope:zwfit_s = {{ set_variable = zwfit_slotted }}
\t}}""" for k in range(1, SLOTS + 1))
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
	if = {{ limit = {{ has_variable = zwfit_slotted }} remove_variable = zwfit_slotted }}
}}

zwfit_clear = {{
	every_country = {{
		limit = {{ has_variable = zwfit_refused }}
		remove_variable = zwfit_refused
	}}
{clear_slots}
{clear_lists}
	every_country = {{
		limit = {{ NOT = {{ this = root }} }}
		every_scope_state = {{
			limit = {{ has_variable = zwfit_any }}
			zwfit_clear_state = yes
		}}
	}}
}}

# Country scope. 0 = foreign off, 1 = my market, 2 = everywhere.
# (zwfit_mode is a script value, see zwfit_values.txt: 0 off, 1 my subjects, 2 my market, 3 everywhere)

# One planner for domestic AND foreign expansion. Replaces Supply Chain Semi-Auto Builder's
# own step (called once a month from its journal entry's pulse), so both halves share one
# ranking and one queue budget instead of racing each other.
# Requires scope:zw_scope_wanted_construction_num, which SCSAB's pulse sets.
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
	if = {{
		limit = {{
			OR = {{
				has_variable = zw_var_expand_building
				AND = {{
					zwfit_rmode >= 1
					has_variable = zw_var_scsab_construct_railway
				}}
			}}
		}}
		# Last month's unfinished foreign plans are dropped and planned again from scratch.
		zwfit_clear = yes

		set_local_variable = {{ name = zwfit_wanted value = {{ value = scope:zw_scope_wanted_construction_num }} }}
		# Queue budget left = wanted - levels already queued, rounded down.
		# Own-country levels are counted by script right now (the count is only available as a
		# comparison trigger, so count up until the comparison fails). That is always fresh and
		# already holds what Supply Chain Semi-Auto Builder queued earlier in this monthly run.
		set_local_variable = {{ name = zwfit_domnow value = 0 }}
		# counted by halving steps (14 comparisons, up to 16383): a while loop stops after 1000
		# rounds, which froze this count at 1000 once the queue grew past it
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 8192 }} }} change_local_variable = {{ name = zwfit_domnow add = 8192 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 4096 }} }} change_local_variable = {{ name = zwfit_domnow add = 4096 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 2048 }} }} change_local_variable = {{ name = zwfit_domnow add = 2048 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 1024 }} }} change_local_variable = {{ name = zwfit_domnow add = 1024 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 512 }} }} change_local_variable = {{ name = zwfit_domnow add = 512 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 256 }} }} change_local_variable = {{ name = zwfit_domnow add = 256 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 128 }} }} change_local_variable = {{ name = zwfit_domnow add = 128 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 64 }} }} change_local_variable = {{ name = zwfit_domnow add = 64 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 32 }} }} change_local_variable = {{ name = zwfit_domnow add = 32 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 16 }} }} change_local_variable = {{ name = zwfit_domnow add = 16 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 8 }} }} change_local_variable = {{ name = zwfit_domnow add = 8 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 4 }} }} change_local_variable = {{ name = zwfit_domnow add = 4 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 2 }} }} change_local_variable = {{ name = zwfit_domnow add = 2 }} }}
		if = {{ limit = {{ construction_queue_num_queued_government_levels >= {{ value = local_var:zwfit_domnow add = 1 }} }} change_local_variable = {{ name = zwfit_domnow add = 1 }} }}
		# Levels you invest abroad are invisible to script. Estimate them from the HUD's last copy
		# of the game's own queue count: (queue count - own-country levels) at that same moment.
		# v1.13 subtracted the stored queue count itself; when the HUD copy went stale (810 stored
		# while the real queue had drained to about 110) the budget froze at target - 810. Now a
		# stale copy can only affect this foreign part, never the own-country part.
		set_local_variable = {{ name = zwfit_extra value = 0 }}
		if = {{
			limit = {{ has_variable = zwfit_gui_queue has_variable = zwfit_sync_dom }}
			set_local_variable = {{
				name = zwfit_extra
				value = {{
					value = var:zwfit_gui_queue
					subtract = var:zwfit_sync_dom
					min = 0
				}}
			}}
		}}
		set_local_variable = {{
			name = zwfit_room
			value = {{
				value = local_var:zwfit_wanted
				subtract = local_var:zwfit_domnow
				subtract = local_var:zwfit_extra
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
		set_local_variable = {{ name = zwfit_nrailall value = 0 }}
		set_local_variable = {{ name = zwfit_nrailc value = 0 }}
		set_local_variable = {{ name = zwfit_nrin value = 0 }}
		set_local_variable = {{ name = zwfit_nrout value = 0 }}
		set_local_variable = {{ name = zwfit_nrinf value = 0 }}
		set_local_variable = {{ name = zwfit_nrocc value = 0 }}
		set_local_variable = {{ name = zwfit_nrq value = 0 }}
		set_local_variable = {{ name = zwfit_nrprof value = 0 }}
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
			limit = {{ OR = {{ zwfit_mode >= 1 zwfit_rmode >= 1 }} }}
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

		# --- foreign railways: SCSAB's railway rule (zw_effect_scsab_construct_railway) applied to
		# foreign states the railway setting covers (separate from the building setting). Only states that already have a railway,
		# since the expand press needs an existing building. Uses the same queue budget.
		if = {{
			limit = {{
				zwfit_rmode >= 1
				has_variable = zw_var_scsab_construct_railway
				has_technology_researched = railways
			}}
			every_country = {{
				limit = {{
					zwfit_country_ok = yes
					# railway setting "Subjects only"
					trigger_if = {{
						limit = {{ root = {{ zwfit_rmode = 1 }} }}
						is_direct_subject_of = root
					}}
				}}
				every_scope_state = {{
					limit = {{ exists = b:building_railway }}
					change_local_variable = {{ name = zwfit_nrailall add = 1 }}
					# stage counters for the RAILRUN line
					if = {{
						limit = {{ market = root.market }}
						change_local_variable = {{ name = zwfit_nrin add = 1 }}
					}}
					else = {{
						change_local_variable = {{ name = zwfit_nrout add = 1 }}
					}}
					if = {{
						limit = {{
							OR = {{
								infrastructure_delta < 3
								AND = {{
									sg:transportation.state_goods_pricier >= 0.20
									b:building_railway = {{ building_has_goods_shortage = no }}
								}}
							}}
						}}
						change_local_variable = {{ name = zwfit_nrinf add = 1 }}
					}}
					if = {{
						limit = {{ b:building_railway = {{ occupancy >= 0.95 }} }}
						change_local_variable = {{ name = zwfit_nrocc add = 1 }}
					}}
					if = {{
						limit = {{ b:building_railway = {{ is_under_construction = no can_queue_building_levels = 1 }} }}
						change_local_variable = {{ name = zwfit_nrq add = 1 }}
					}}
					if = {{
						limit = {{ b:building_railway = {{ OR = {{ is_subsidized = yes weekly_profit > 0 }} }} }}
						change_local_variable = {{ name = zwfit_nrprof add = 1 }}
					}}
					# cumulative funnel over the states this railway setting covers (v1.9)
					if = {{
						limit = {{
							trigger_if = {{
								limit = {{ root = {{ zwfit_rmode = 2 }} }}
								market = root.market
							}}
							trigger_if = {{
								limit = {{ root = {{ zwfit_rmode = 3 }} }}
								NOT = {{ market = root.market }}
							}}
						}}
						change_local_variable = {{ name = zwfit_fs add = 1 }}
						if = {{
							limit = {{ b:building_railway = {{ occupancy >= 0.95 }} }}
							change_local_variable = {{ name = zwfit_fo add = 1 }}
						}}
						if = {{
							limit = {{ b:building_railway = {{ is_under_construction = no can_queue_building_levels = 1 }} }}
							change_local_variable = {{ name = zwfit_fq add = 1 }}
						}}
						if = {{
							limit = {{ b:building_railway = {{ OR = {{ is_subsidized = yes weekly_profit > 0 }} }} }}
							change_local_variable = {{ name = zwfit_fp add = 1 }}
						}}
						if = {{
							limit = {{
								OR = {{
									infrastructure_delta < 3
									AND = {{
										sg:transportation.state_goods_pricier >= 0.20
										b:building_railway = {{ building_has_goods_shortage = no }}
									}}
								}}
							}}
							change_local_variable = {{ name = zwfit_f1 add = 1 }}
							if = {{
								limit = {{ b:building_railway = {{ occupancy >= 0.95 }} }}
								change_local_variable = {{ name = zwfit_f2 add = 1 }}
								if = {{
									limit = {{ b:building_railway = {{ is_under_construction = no can_queue_building_levels = 1 }} }}
									change_local_variable = {{ name = zwfit_f3 add = 1 }}
									if = {{
										limit = {{ b:building_railway = {{ OR = {{ is_subsidized = yes weekly_profit > 0 }} }} }}
										change_local_variable = {{ name = zwfit_f4 add = 1 }}
									}}
								}}
							}}
						}}
					}}
				}}
				every_scope_state = {{
					limit = {{
						exists = b:building_railway
						trigger_if = {{
							limit = {{ root = {{ zwfit_rmode = 2 }} }}
							market = root.market
						}}
						trigger_if = {{
							limit = {{ root = {{ zwfit_rmode = 3 }} }}
							NOT = {{ market = root.market }}
						}}
						OR = {{
							infrastructure_delta < 3
							AND = {{
								sg:transportation.state_goods_pricier >= 0.20
								b:building_railway = {{ building_has_goods_shortage = no }}
							}}
						}}
						b:building_railway = {{
							occupancy >= 0.95
							is_under_construction = no
							can_queue_building_levels = 1
							OR = {{
								is_subsidized = yes
								weekly_profit > 0
							}}
						}}
					}}
					add_to_temporary_list = zwfit_rail
					change_local_variable = {{ name = zwfit_nrailc add = 1 }}
				}}
			}}
			ordered_in_list = {{
				list = zwfit_rail
				order_by = {{
					value = infrastructure_usage
					if = {{
						limit = {{ infrastructure_delta < 0 }}
						add = 200
					}}
				}}
				min = 0
				max = {{
					value = local_var:zwfit_wanted
					multiply = 0.25
					min = 1
				}}
				check_range_bounds = no
				if = {{
					limit = {{ local_var:zwfit_room >= 1 }}
					# SCSAB's railway level count
					set_local_variable = {{
						name = zwfit_levels
						value = {{
							subtract = sg:transportation.state_goods_delta
							b:building_railway = {{
								multiply = level
								divide = modifier:goods_output_transportation_add
								multiply = 0.80
								min = {{
									subtract = prev.infrastructure_delta
									multiply = level
									divide = prev.modifier:state_infrastructure_add
								}}
							}}
							min = 1
							if = {{
								limit = {{ root.var:zw_var_scsab_construct_railway < 11 }}
								max = root.var:zw_var_scsab_construct_railway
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
					b:building_railway = {{ zwfit_mark_building = yes }}
					if = {{
						limit = {{ local_var:zwfit_levels >= 1 }}
						set_variable = {{ name = zwfit_dbg_rl value = local_var:zwfit_levels }}
						debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILWAY FOREIGN [THIS.GetState.GetName] ([THIS.GetState.GetOwner.GetNameNoFormatting]) +[THIS.GetState.MakeScope.Var('zwfit_dbg_rl').GetValue|0] levels"
						change_local_variable = {{ name = zwfit_room subtract = local_var:zwfit_levels }}
						change_local_variable = {{ name = zwfit_nrps add = 1 }}
						change_local_variable = {{ name = zwfit_nrpl add = local_var:zwfit_levels }}
					}}
				}}
			}}
		}}

		# --- railway diagnostics for the log
		set_variable = {{ name = zwfit_dbg_rset value = zwfit_rcombo }}
		set_variable = {{ name = zwfit_dbg_rmode value = zwfit_rmode }}
		set_variable = {{ name = zwfit_dbg_rhas value = 0 }}
		if = {{ limit = {{ has_variable = zw_var_scsab_construct_railway }} set_variable = {{ name = zwfit_dbg_rhas value = 1 }} }}
		set_variable = {{ name = zwfit_dbg_rtech value = 0 }}
		if = {{ limit = {{ has_technology_researched = railways }} set_variable = {{ name = zwfit_dbg_rtech value = 1 }} }}
		set_variable = {{ name = zwfit_dbg_rall value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_nrailall }} set_variable = {{ name = zwfit_dbg_rall value = local_var:zwfit_nrailall }} }}
		set_variable = {{ name = zwfit_dbg_rcand value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_nrailc }} set_variable = {{ name = zwfit_dbg_rcand value = local_var:zwfit_nrailc }} }}
		set_variable = {{ name = zwfit_dbg_nrin value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_nrin }} set_variable = {{ name = zwfit_dbg_nrin value = local_var:zwfit_nrin }} }}
		set_variable = {{ name = zwfit_dbg_nrout value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_nrout }} set_variable = {{ name = zwfit_dbg_nrout value = local_var:zwfit_nrout }} }}
		set_variable = {{ name = zwfit_dbg_nrinf value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_nrinf }} set_variable = {{ name = zwfit_dbg_nrinf value = local_var:zwfit_nrinf }} }}
		set_variable = {{ name = zwfit_dbg_nrocc value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_nrocc }} set_variable = {{ name = zwfit_dbg_nrocc value = local_var:zwfit_nrocc }} }}
		set_variable = {{ name = zwfit_dbg_nrq value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_nrq }} set_variable = {{ name = zwfit_dbg_nrq value = local_var:zwfit_nrq }} }}
		set_variable = {{ name = zwfit_dbg_nrprof value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_nrprof }} set_variable = {{ name = zwfit_dbg_nrprof value = local_var:zwfit_nrprof }} }}
		set_variable = {{ name = zwfit_dbg_fs value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_fs }} set_variable = {{ name = zwfit_dbg_fs value = local_var:zwfit_fs }} }}
		set_variable = {{ name = zwfit_dbg_f1 value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_f1 }} set_variable = {{ name = zwfit_dbg_f1 value = local_var:zwfit_f1 }} }}
		set_variable = {{ name = zwfit_dbg_f2 value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_f2 }} set_variable = {{ name = zwfit_dbg_f2 value = local_var:zwfit_f2 }} }}
		set_variable = {{ name = zwfit_dbg_f3 value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_f3 }} set_variable = {{ name = zwfit_dbg_f3 value = local_var:zwfit_f3 }} }}
		set_variable = {{ name = zwfit_dbg_f4 value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_f4 }} set_variable = {{ name = zwfit_dbg_f4 value = local_var:zwfit_f4 }} }}
		set_variable = {{ name = zwfit_dbg_fo value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_fo }} set_variable = {{ name = zwfit_dbg_fo value = local_var:zwfit_fo }} }}
		set_variable = {{ name = zwfit_dbg_fq value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_fq }} set_variable = {{ name = zwfit_dbg_fq value = local_var:zwfit_fq }} }}
		set_variable = {{ name = zwfit_dbg_fp value = 0 }}
		if = {{ limit = {{ has_local_variable = zwfit_fp }} set_variable = {{ name = zwfit_dbg_fp value = local_var:zwfit_fp }} }}
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILFUNNEL covered states [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fs').GetValue|0] > need infrastructure or pricey transport [THIS.GetCountry.MakeScope.Var('zwfit_dbg_f1').GetValue|0] > and occupancy 95%+ [THIS.GetCountry.MakeScope.Var('zwfit_dbg_f2').GetValue|0] > and can queue [THIS.GetCountry.MakeScope.Var('zwfit_dbg_f3').GetValue|0] > and subsidized or profitable [THIS.GetCountry.MakeScope.Var('zwfit_dbg_f4').GetValue|0] | covered states alone: occupancy 95%+ [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fo').GetValue|0], can queue [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fq').GetValue|0], subsidized or profitable [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fp').GetValue|0]"
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RAILRUN railway setting [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rset').GetValue|0] (foreign scope [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rmode').GetValue|0]) SCSAB railway button on [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rhas').GetValue|0] railways tech [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rtech').GetValue|0] | foreign railway states in allowed countries [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rall').GetValue|0], passing SCSAB's railway rule [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rcand').GetValue|0] | of all: in my market [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrin').GetValue|0], outside [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrout').GetValue|0], need more infrastructure or pricey transport [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrinf').GetValue|0], occupancy 95%+ [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrocc').GetValue|0], can queue [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrq').GetValue|0], subsidized or profitable [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrprof').GetValue|0]"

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
			ordered_in_list = {{
				list = zwfit_cands
				order_by = {{
					value = weekly_profit
					divide = level
					multiply = {{
						add = 1
						add = state.modifier:state_construction_mult
					}}
					if = {{
						limit = {{
							OR = {{
								is_under_construction = yes
								state.market_access < 1
								building_has_goods_shortage = yes
							}}
						}}
						subtract = 1000
					}}
				}}
				min = 0
				max = local_var:zwfit_wanted
				check_range_bounds = no
				# spend the budget: each building takes at most what is left
				if = {{
					limit = {{ local_var:zwfit_room >= 1 }}
					zwfit_calc_levels = yes
					if = {{
						limit = {{ state = {{ owner = root }} }}
							set_local_variable = {{ name = zwfit_lvb value = level_after_queued_constructions }}
							zwfit_queue_domestic = yes
							# diagnostic: levels the game really added (planned minus refused)
							change_local_variable = {{ name = zwfit_ndoma add = {{ value = level_after_queued_constructions subtract = local_var:zwfit_lvb }} }}
							change_local_variable = {{ name = zwfit_ndom add = local_var:zwfit_levels }}
							root = {{ set_variable = {{ name = zwfit_dbg_lv value = local_var:zwfit_levels }} }}
							debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] DOMESTIC +[ROOT.GetCountry.MakeScope.Var('zwfit_dbg_lv').GetValue|0] levels: [THIS.GetBuilding.GetName] in [THIS.GetBuilding.GetState.GetName] ([THIS.GetBuilding.GetState.GetOwner.GetNameNoFormatting])"
					}}
					else = {{
						zwfit_mark_building = yes
						change_local_variable = {{ name = zwfit_nfor add = local_var:zwfit_levels }}
						root = {{ set_variable = {{ name = zwfit_dbg_lv value = local_var:zwfit_levels }} }}
						debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] FOREIGN +[ROOT.GetCountry.MakeScope.Var('zwfit_dbg_lv').GetValue|0] levels: [THIS.GetBuilding.GetName] in [THIS.GetBuilding.GetState.GetName] ([THIS.GetBuilding.GetState.GetOwner.GetNameNoFormatting])"
					}}
					change_local_variable = {{ name = zwfit_room subtract = local_var:zwfit_levels }}
				}}
			}}
			# extra passes: if budget is left (few candidates, small per-building counts), go
			# down the same ranking again; each building's count shrinks as its queued levels grow
			# pass 2
			if = {{
				limit = {{ local_var:zwfit_room >= 1 }}
				ordered_in_list = {{
					list = zwfit_cands
					order_by = {{
						value = weekly_profit
						divide = level
						multiply = {{
							add = 1
							add = state.modifier:state_construction_mult
						}}
						if = {{
							limit = {{
								OR = {{
									is_under_construction = yes
									state.market_access < 1
									building_has_goods_shortage = yes
								}}
							}}
							subtract = 1000
						}}
					}}
					min = 0
					max = local_var:zwfit_wanted
					check_range_bounds = no
					# spend the budget: each building takes at most what is left
					if = {{
						limit = {{ local_var:zwfit_room >= 1 }}
						zwfit_calc_levels = yes
						if = {{
							limit = {{ state = {{ owner = root }} }}
								set_local_variable = {{ name = zwfit_lvb value = level_after_queued_constructions }}
								zwfit_queue_domestic = yes
								# diagnostic: levels the game really added (planned minus refused)
								change_local_variable = {{ name = zwfit_ndoma add = {{ value = level_after_queued_constructions subtract = local_var:zwfit_lvb }} }}
								change_local_variable = {{ name = zwfit_ndom add = local_var:zwfit_levels }}
								root = {{ set_variable = {{ name = zwfit_dbg_lv value = local_var:zwfit_levels }} }}
								debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] DOMESTIC +[ROOT.GetCountry.MakeScope.Var('zwfit_dbg_lv').GetValue|0] levels: [THIS.GetBuilding.GetName] in [THIS.GetBuilding.GetState.GetName] ([THIS.GetBuilding.GetState.GetOwner.GetNameNoFormatting])"
						}}
						else = {{
							zwfit_mark_building = yes
							change_local_variable = {{ name = zwfit_nfor add = local_var:zwfit_levels }}
							root = {{ set_variable = {{ name = zwfit_dbg_lv value = local_var:zwfit_levels }} }}
							debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] FOREIGN +[ROOT.GetCountry.MakeScope.Var('zwfit_dbg_lv').GetValue|0] levels: [THIS.GetBuilding.GetName] in [THIS.GetBuilding.GetState.GetName] ([THIS.GetBuilding.GetState.GetOwner.GetNameNoFormatting])"
						}}
						change_local_variable = {{ name = zwfit_room subtract = local_var:zwfit_levels }}
					}}
				}}
			}}
			# pass 3
			if = {{
				limit = {{ local_var:zwfit_room >= 1 }}
				ordered_in_list = {{
					list = zwfit_cands
					order_by = {{
						value = weekly_profit
						divide = level
						multiply = {{
							add = 1
							add = state.modifier:state_construction_mult
						}}
						if = {{
							limit = {{
								OR = {{
									is_under_construction = yes
									state.market_access < 1
									building_has_goods_shortage = yes
								}}
							}}
							subtract = 1000
						}}
					}}
					min = 0
					max = local_var:zwfit_wanted
					check_range_bounds = no
					# spend the budget: each building takes at most what is left
					if = {{
						limit = {{ local_var:zwfit_room >= 1 }}
						zwfit_calc_levels = yes
						if = {{
							limit = {{ state = {{ owner = root }} }}
								set_local_variable = {{ name = zwfit_lvb value = level_after_queued_constructions }}
								zwfit_queue_domestic = yes
								# diagnostic: levels the game really added (planned minus refused)
								change_local_variable = {{ name = zwfit_ndoma add = {{ value = level_after_queued_constructions subtract = local_var:zwfit_lvb }} }}
								change_local_variable = {{ name = zwfit_ndom add = local_var:zwfit_levels }}
								root = {{ set_variable = {{ name = zwfit_dbg_lv value = local_var:zwfit_levels }} }}
								debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] DOMESTIC +[ROOT.GetCountry.MakeScope.Var('zwfit_dbg_lv').GetValue|0] levels: [THIS.GetBuilding.GetName] in [THIS.GetBuilding.GetState.GetName] ([THIS.GetBuilding.GetState.GetOwner.GetNameNoFormatting])"
						}}
						else = {{
							zwfit_mark_building = yes
							change_local_variable = {{ name = zwfit_nfor add = local_var:zwfit_levels }}
							root = {{ set_variable = {{ name = zwfit_dbg_lv value = local_var:zwfit_levels }} }}
							debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] FOREIGN +[ROOT.GetCountry.MakeScope.Var('zwfit_dbg_lv').GetValue|0] levels: [THIS.GetBuilding.GetName] in [THIS.GetBuilding.GetState.GetName] ([THIS.GetBuilding.GetState.GetOwner.GetNameNoFormatting])"
						}}
						change_local_variable = {{ name = zwfit_room subtract = local_var:zwfit_levels }}
					}}
				}}
			}}
		}}
		# last-run report for the status text
		# next queue copy about 10 days from now, after this run's presses have landed
		set_variable = {{ name = zwfit_sync_cd days = 10 }}
		set_variable = {{ name = zwfit_dbg_room0 value = local_var:zwfit_room0 }}
		set_variable = {{ name = zwfit_dbg_domnow value = local_var:zwfit_domnow }}
		set_variable = {{ name = zwfit_dbg_extra value = local_var:zwfit_extra }}
		set_variable = {{ name = zwfit_dbg_ncap value = local_var:zwfit_ncap }}
		set_variable = {{ name = zwfit_dbg_bxuc value = local_var:zwfit_bxuc }}
		set_variable = {{ name = zwfit_dbg_bxman value = local_var:zwfit_bxman }}
		set_variable = {{ name = zwfit_dbg_bxland value = local_var:zwfit_bxland }}
		set_variable = {{ name = zwfit_dbg_ndoma value = local_var:zwfit_ndoma }}
		if = {{ limit = {{ NOT = {{ has_variable = zwfit_runs }} }} set_variable = {{ name = zwfit_runs value = 0 }} }}
		change_variable = {{ name = zwfit_runs add = 1 }}
		if = {{ limit = {{ has_variable = zwfit_gui_queue }} set_variable = {{ name = zwfit_dbg_gq value = var:zwfit_gui_queue }} }}
		if = {{ limit = {{ has_variable = zwfit_sync_dom }} set_variable = {{ name = zwfit_dbg_sd value = var:zwfit_sync_dom }} }}
		if = {{ limit = {{ has_variable = zwfit_sync_n }} set_variable = {{ name = zwfit_dbg_syncn value = var:zwfit_sync_n }} }}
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
		if = {{ limit = {{ zwfit_rmode < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 1 }} }}
		else_if = {{ limit = {{ NOT = {{ has_variable = zw_var_scsab_construct_railway }} }} set_variable = {{ name = zwfit_dbg_rwhy value = 2 }} }}
		else_if = {{ limit = {{ NOT = {{ has_technology_researched = railways }} }} set_variable = {{ name = zwfit_dbg_rwhy value = 3 }} }}
		else_if = {{ limit = {{ local_var:zwfit_fs < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 4 }} }}
		else_if = {{ limit = {{ local_var:zwfit_f1 < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 5 }} }}
		else_if = {{ limit = {{ local_var:zwfit_f2 < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 6 }} }}
		else_if = {{ limit = {{ local_var:zwfit_f3 < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 7 }} }}
		else_if = {{ limit = {{ local_var:zwfit_f4 < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 8 }} }}
		else_if = {{ limit = {{ local_var:zwfit_nrps < 1 }} set_variable = {{ name = zwfit_dbg_rwhy value = 9 }} }}
		else = {{ set_variable = {{ name = zwfit_dbg_rwhy value = 10 }} }}
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] REASONS domestic [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd0').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd1').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd2').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd3').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bd4').GetValue|0] why [THIS.GetCountry.MakeScope.Var('zwfit_dbg_dwhy').GetValue|0] | foreign [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf0').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf1').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf2').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf3').GetValue|0]>[THIS.GetCountry.MakeScope.Var('zwfit_dbg_bf4').GetValue|0] why [THIS.GetCountry.MakeScope.Var('zwfit_dbg_fwhy').GetValue|0] | railways why [THIS.GetCountry.MakeScope.Var('zwfit_dbg_rwhy').GetValue|0] planned [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrps').GetValue|0] states [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nrpl').GetValue|0] levels"
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] RUN target [THIS.GetCountry.MakeScope.Var('zwfit_dbg_wanted').GetValue|0] budget [THIS.GetCountry.MakeScope.Var('zwfit_dbg_room0').GetValue|0] candidates dom [THIS.GetCountry.MakeScope.Var('zwfit_dbg_ndomc').GetValue|0] for [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nforc').GetValue|0] planned dom [THIS.GetCountry.MakeScope.Var('zwfit_dbg_ndom').GetValue|0] for [THIS.GetCountry.MakeScope.Var('zwfit_dbg_nfor').GetValue|0] left [THIS.GetCountry.MakeScope.Var('zwfit_dbg_room1').GetValue|0] points [THIS.GetCountry.MakeScope.Var('zwfit_dbg_pts').GetValue|0] maxprogress [THIS.GetCountry.MakeScope.Var('zwfit_dbg_maxp').GetValue|2] private [THIS.GetCountry.MakeScope.Var('zwfit_dbg_priv').GetValue|2] weight [THIS.GetCountry.MakeScope.Var('zwfit_dbg_weight').GetValue|2] guiQueue [THIS.GetCountry.MakeScope.Var('zwfit_gui_queue').GetValue|0] ownNow [THIS.GetCountry.MakeScope.Var('zwfit_dbg_domnow').GetValue|0] ownAtSync [THIS.GetCountry.MakeScope.Var('zwfit_sync_dom').GetValue|0] foreignEstimate [THIS.GetCountry.MakeScope.Var('zwfit_dbg_extra').GetValue|0] domesticReallyAdded [THIS.GetCountry.MakeScope.Var('zwfit_dbg_ndoma').GetValue|0] cannotAdd: underConstruction [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bxuc').GetValue|0] manufacturing [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bxman').GetValue|0] noFreeArableLand [THIS.GetCountry.MakeScope.Var('zwfit_dbg_bxland').GetValue|0] levelsCappedByGame [THIS.GetCountry.MakeScope.Var('zwfit_dbg_ncap').GetValue|0] syncCount [THIS.GetCountry.MakeScope.Var('zwfit_sync_n').GetValue|0] guiRows [THIS.GetCountry.MakeScope.Var('zwfit_gui_rows').GetValue|0] inactiveAtSync [THIS.GetCountry.MakeScope.Var('zwfit_gui_idle').GetValue|0]"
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

# Diagnostic for "Everywhere": remember one foreign state outside your market where you own
# levels, so the status line can show whether the interface can reach it through a variable.
zwfit_probe = {{
	if = {{ limit = {{ has_variable = zwfit_probe_state }} remove_variable = zwfit_probe_state }}
	random_country = {{
		limit = {{
			NOT = {{ this = root }}
			any_scope_building = {{
				levels_owned_by_country = {{ target = root value >= 1 }}
				NOT = {{ state = {{ market = root.market }} }}
			}}
		}}
		random_scope_building = {{
			limit = {{
				levels_owned_by_country = {{ target = root value >= 1 }}
				NOT = {{ state = {{ market = root.market }} }}
			}}
			state = {{ save_scope_as = zwfit_probe_s }}
		}}
	}}
	if = {{
		limit = {{ exists = scope:zwfit_probe_s }}
		set_variable = {{ name = zwfit_probe_state value = scope:zwfit_probe_s }}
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
			max = {{
				add = state.infrastructure_delta
				divide = 3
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

# SCSAB's own domestic railway step, unchanged except that it follows the railway setting
# (skipped for Off, Subjects only and Outside my market).
_rail_src = Path(SCSAB_DIR) / "common/scripted_effects/zw_scsab_effects_3_railway.txt"
if _rail_src.exists():
    _rail = _rail_src.read_text(encoding="utf-8-sig")
    assert _rail.count("\t\t\thas_variable = zw_var_scsab_construct_railway\n") == 1
    _rail = _rail.replace("\t\t\thas_variable = zw_var_scsab_construct_railway\n", "\t\t\thas_variable = zw_var_scsab_construct_railway\n\t\t\t# railway setting includes domestic: Domestic only, My market, Everywhere\n\t\t\tOR = { zwfit_rcombo = 1 zwfit_rcombo = 3 zwfit_rcombo = 5 }\n")
    _rail = _rail.replace("zw_effect_scsab_construct_railway = {", "REPLACE:zw_effect_scsab_construct_railway = {", 1)
else:
    # No SCSAB install here: reuse the body of the existing generated file (it already carries
    # the OR = { zwfit_rcombo ... } edit and the REPLACE: prefix).
    print("note: SCSAB railway effect taken from existing common/scripted_effects/zwfit_railway.txt")
    _rail = (ROOT / "common/scripted_effects/zwfit_railway.txt").read_text(encoding="utf-8-sig").split("\n", 1)[1]
write("common/scripted_effects/zwfit_railway.txt", "# Copied from Supply Chain Semi-Auto Builder (zw_scsab_effects_3_railway.txt) at build time.\n" + _rail)

# ---------------------------------------------------------------- scripted GUIs (one per type)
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
			# Same moment, the script's own count (own-country government levels only).
			set_local_variable = { name = zwfit_d value = 0 }
			# counted by halving steps (14 comparisons, up to 16383): a while loop stops after 1000
			# rounds, which froze this count at 1000 once the queue grew past it
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 8192 } } change_local_variable = { name = zwfit_d add = 8192 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 4096 } } change_local_variable = { name = zwfit_d add = 4096 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 2048 } } change_local_variable = { name = zwfit_d add = 2048 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 1024 } } change_local_variable = { name = zwfit_d add = 1024 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 512 } } change_local_variable = { name = zwfit_d add = 512 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 256 } } change_local_variable = { name = zwfit_d add = 256 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 128 } } change_local_variable = { name = zwfit_d add = 128 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 64 } } change_local_variable = { name = zwfit_d add = 64 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 32 } } change_local_variable = { name = zwfit_d add = 32 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 16 } } change_local_variable = { name = zwfit_d add = 16 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 8 } } change_local_variable = { name = zwfit_d add = 8 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 4 } } change_local_variable = { name = zwfit_d add = 4 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 2 } } change_local_variable = { name = zwfit_d add = 2 } }
			if = { limit = { construction_queue_num_queued_government_levels >= { value = local_var:zwfit_d add = 1 } } change_local_variable = { name = zwfit_d add = 1 } }
			set_variable = { name = zwfit_sync_dom value = local_var:zwfit_d }
			set_variable = { name = zwfit_gui_idle value = scope:gi }
			if = { limit = { NOT = { has_variable = zwfit_sync_n } } set_variable = { name = zwfit_sync_n value = 0 } }
			change_variable = { name = zwfit_sync_n add = 1 }
			if = { limit = { has_variable = zwfit_runs } set_variable = { name = zwfit_sync_run value = var:zwfit_runs } }
			debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] QUEUE government queue now [THIS.GetCountry.MakeScope.Var('zwfit_gui_queue').GetValue|0] ownCountryLevels [THIS.GetCountry.MakeScope.Var('zwfit_sync_dom').GetValue|0] inactiveOrNotShown [THIS.GetCountry.MakeScope.Var('zwfit_gui_idle').GetValue|0] (target [THIS.GetCountry.MakeScope.ScriptValue('zw_value_scsab_wanted_construction_num')|0])"
		}
	}
}

# Called by the HUD 6 real seconds after the monthly run opened the rights scanner.
zwfit_scan_done = {
	scope = country
	effect = {
		if = { limit = { has_variable = zwfit_scan } remove_variable = zwfit_scan }
	}
}

# Diagnostic, called next to zwfit_sync: number of rows in the government queue as the
# interface lists them (to tell rows from levels). Scope = the player.
zwfit_sync_rows = {
	scope = country
	effect = {
		set_variable = { name = zwfit_gui_rows value = scope:gr }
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

# Called by the HUD queue-order fixer just before it moves one of your foreign investments
# from the top of the queue to the bottom. Scope = that building's state. Logging only.
zwfit_moved = {
	scope = state
	effect = {
		set_variable = { name = zwfit_f_idx value = scope:idx }
		set_variable = { name = zwfit_f_qn value = scope:qn }
		debug_log = "zwfit [TimeKeeper.GetCurrentDate.GetString] MOVED a new foreign level in [THIS.GetState.GetName] ([THIS.GetState.GetOwner.GetNameNoFormatting]) from queue position [THIS.GetState.MakeScope.Var('zwfit_f_idx').GetValue|0] to the bottom (queue [THIS.GetState.MakeScope.Var('zwfit_f_qn').GetValue|0])"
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
						datamodel = "[DataModelRepeatedItem(Select_int32(And3(GreaterThanOrEqualTo_CFixedPoint(Subtract_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zw_value_scsab_wanted_construction_num'), IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)), '(CFixedPoint)10'), IsValid(State.GetBuilding('{t}').QueueConstruction), And3(State.MakeScope.Var('zwfit_left_{s}').IsSet, GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.Var('zwfit_left_{s}').GetValue, '(CFixedPoint)10'), GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue('zwfit_missing_{s}'), '(CFixedPoint)10'))), '(int32)1', '(int32)0'))]"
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
						datamodel = "[DataModelRepeatedItem(Select_int32(And3(GreaterThanOrEqualTo_CFixedPoint(Subtract_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zw_value_scsab_wanted_construction_num'), IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)), '(CFixedPoint)1'), IsValid(State.GetBuilding('{t}').QueueConstruction), And3(State.MakeScope.Var('zwfit_left_{s}').IsSet, GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue('zwfit_missing_{s}'), '(CFixedPoint)1'), And(GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.Var('zwfit_left_{s}').GetValue, '(CFixedPoint)1'), Not(And3(GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.Var('zwfit_left_{s}').GetValue, '(CFixedPoint)10'), GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue('zwfit_missing_{s}'), '(CFixedPoint)10'), GreaterThanOrEqualTo_CFixedPoint(Subtract_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zw_value_scsab_wanted_construction_num'), IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)), '(CFixedPoint)10')))))), '(int32)1', '(int32)0'))]"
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
						datamodel = "[DataModelRepeatedItem(Select_int32(And3(State.MakeScope.Var('zwfit_left_{s}').IsSet, Not(State.MakeScope.Var('zwfit_why_{s}').IsSet), Not(And3(GreaterThanOrEqualTo_CFixedPoint(Subtract_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zw_value_scsab_wanted_construction_num'), IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)), '(CFixedPoint)1'), IsValid(State.GetBuilding('{t}').QueueConstruction), GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue('zwfit_missing_{s}'), '(CFixedPoint)1')))), '(int32)1', '(int32)0'))]"
						item = {{
							widget = {{
								size = {{ 1 1 }}
								state = {{
									name = zwfit_why
									trigger_on_create = yes
									duration = 2
									on_finish = "[GetScriptedGui('zwfit_why_{s}').Execute(GuiScope.SetRoot(State.MakeScope).AddScope('player', GetPlayer.MakeScope).AddScope('valid', MakeScopeValue(Select_CFixedPoint(IsValid(State.GetBuilding('{t}').QueueConstruction), '(CFixedPoint)1', '(CFixedPoint)0'))).AddScope('room', MakeScopeValue(Subtract_CFixedPoint(GetPlayer.MakeScope.ScriptValue('zw_value_scsab_wanted_construction_num'), IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue)))).AddScope('missing', MakeScopeValue(State.MakeScope.ScriptValue('zwfit_missing_{s}'))).End)]"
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

# Diagnostic: for each planned type the game would refuse, show the game's own reason.
REASONS = "\n".join(f"""		textbox = {{
			visible = "[And(State.MakeScope.Var('zwfit_left_{short(t)}').IsSet, Not(IsValid(State.GetBuilding('{t}').QueueConstruction)))]"
			autoresize = yes
			align = nobaseline
			margin_left = 16
			raw_text = "#R Can't invest#! in {short(t).replace('_', ' ')} (hover for the reason)"
			tooltip = "[State.GetBuilding('{t}').GetQueueConstructionTooltip]"
		}}""" for t in TYPES)
ZWFIT_HEAD_RAW = '# SCSAB Foreign Investment: status shown in Supply Chains Management.\n\nflowcontainer = {\n\tname = "widget_zwfit_workers"\n\tdirection = vertical\n\tignoreinvisible = yes\n\tspacing = 6\n\tmargin_top = 8\n\n\tdivider_clean = {}\n\n\t# ---- settings\n\ttextbox = {\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_build"\n\t}\n\tflowcontainer = {\n\t\tdirection = vertical\n\t\tspacing = 4\n\t\tmargin_left = 12\n\t\tflowcontainer = {\n\t\t\tdirection = horizontal\n\t\t\tspacing = 6\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)0\')]"\n\t\t\t\ttooltip = "zwfit_set0_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_0\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)0\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_0"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)0\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_0"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)1\')]"\n\t\t\t\ttooltip = "zwfit_set1_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_1\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)1\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_1"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)1\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_1"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)2\')]"\n\t\t\t\ttooltip = "zwfit_set2_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_2\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)2\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_2"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)2\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_2"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t\tflowcontainer = {\n\t\t\tdirection = horizontal\n\t\t\tspacing = 6\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)3\')]"\n\t\t\t\ttooltip = "zwfit_set3_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_3\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)3\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_3"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)3\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_3"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)4\')]"\n\t\t\t\ttooltip = "zwfit_set4_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_4\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)4\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_4"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)4\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_4"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)5\')]"\n\t\t\t\ttooltip = "zwfit_set5_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_b_5\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)5\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_5"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_combo\'), \'(CFixedPoint)5\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_5"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t}\n\n\ttextbox = {\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_rail"\n\t}\n\tflowcontainer = {\n\t\tdirection = vertical\n\t\tspacing = 4\n\t\tmargin_left = 12\n\t\tflowcontainer = {\n\t\t\tdirection = horizontal\n\t\t\tspacing = 6\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)0\')]"\n\t\t\t\ttooltip = "zwfit_rset0_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_0\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)0\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_0"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)0\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_0"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)1\')]"\n\t\t\t\ttooltip = "zwfit_rset1_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_1\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)1\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_1"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)1\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_1"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)2\')]"\n\t\t\t\ttooltip = "zwfit_rset2_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_2\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)2\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_2"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)2\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_2"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t\tflowcontainer = {\n\t\t\tdirection = horizontal\n\t\t\tspacing = 6\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)3\')]"\n\t\t\t\ttooltip = "zwfit_rset3_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_3\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)3\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_3"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)3\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_3"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)4\')]"\n\t\t\t\ttooltip = "zwfit_rset4_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_4\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)4\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_4"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)4\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_4"\n\t\t\t\t}\n\t\t\t}\n\t\t\tbutton = {\n\t\t\t\tusing = default_button\n\t\t\t\tsize = { 148 30 }\n\t\t\t\tdown = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)5\')]"\n\t\t\t\ttooltip = "zwfit_rset5_button_desc"\n\t\t\t\tonclick = "[GetScriptedGui(\'zwfit_pick_r_5\').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).End)]"\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[Not(EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)5\'))]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_5"\n\t\t\t\t}\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rcombo\'), \'(CFixedPoint)5\')]"\n\t\t\t\t\tparentanchor = center\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_chip_sel_5"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t}\n\n\tdivider_clean = {}\n\n\t# ---- status\n\ttextbox = {\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_status"\n\t}\n\tflowcontainer = {\n\t\tdirection = vertical\n\t\tignoreinvisible = yes\n\t\tspacing = 3\n\t\tmargin_left = 12\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 520\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_st_queue"\n\t\t}\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 520\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_st_queue2"\n\t\t}\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 520\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_st_invest"\n\t\t}\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 520\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_st_left"\n\t\t}\n\t}\n\n\t# ---- last monthly run\n\tdivider_clean = {\n\t\tvisible = "[GetPlayer.MakeScope.Var(\'zwfit_dbg_date\').IsSet]"\n\t}\n\ttextbox = {\n\t\tvisible = "[GetPlayer.MakeScope.Var(\'zwfit_dbg_date\').IsSet]"\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_run"\n\t\ttooltip = "zwfit_report2"\n\t}\n\tflowcontainer = {\n\t\tvisible = "[GetPlayer.MakeScope.Var(\'zwfit_dbg_date\').IsSet]"\n\t\tdirection = vertical\n\t\tignoreinvisible = yes\n\t\tspacing = 3\n\t\tmargin_left = 12\n\t\ttextbox = {\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_l_budget"\n\t\t\ttooltip = "zwfit_report2"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)1\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_1"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)2\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_2"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_3"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)4\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_4"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)5\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_5"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)6\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_6"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)7\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_7"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)8\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_8"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)10\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_d_10"\n\t\t\ttooltip = "zwfit_dtip"\n\t\t}\n\t\tflowcontainer = {\n\t\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_dwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tdirection = vertical\n\t\t\tspacing = 1\n\t\t\tmargin_left = 16\n\t\t\tmargin_bottom = 4\n\t\t\ttextbox = {\n\t\t\t\tautoresize = yes\n\t\t\t\tmax_width = 500\n\t\t\t\tmultiline = yes\n\t\t\t\talign = nobaseline\n\t\t\t\ttext = "zwfit_dd"\n\t\t\t\ttooltip = "zwfit_dtip"\n\t\t\t}\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)1\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_1"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)2\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_2"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_3"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)4\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_4"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)5\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_5"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)6\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_6"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)7\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_7"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)8\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_8"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)10\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_f_10"\n\t\t\ttooltip = "zwfit_ftip"\n\t\t}\n\t\tflowcontainer = {\n\t\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_fwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tdirection = vertical\n\t\t\tspacing = 1\n\t\t\tmargin_left = 16\n\t\t\tmargin_bottom = 4\n\t\t\ttextbox = {\n\t\t\t\tautoresize = yes\n\t\t\t\tmax_width = 500\n\t\t\t\tmultiline = yes\n\t\t\t\talign = nobaseline\n\t\t\t\ttext = "zwfit_fd"\n\t\t\t\ttooltip = "zwfit_ftip"\n\t\t\t}\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)1\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_1"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)2\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_2"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)3\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_3"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)4\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_4"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)5\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_5"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)6\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_6"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)7\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_7"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)8\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_8"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)9\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_9"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\ttextbox = {\n\t\t\tvisible = "[EqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)10\')]"\n\t\t\tautoresize = yes\n\t\t\tmax_width = 500\n\t\t\tmultiline = yes\n\t\t\talign = nobaseline\n\t\t\ttext = "zwfit_r_10"\n\t\t\ttooltip = "zwfit_rtip"\n\t\t}\n\t\tflowcontainer = {\n\t\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_rwhy\'), \'(CFixedPoint)4\')]"\n\t\t\tdirection = vertical\n\t\t\tspacing = 1\n\t\t\tmargin_left = 16\n\t\t\tmargin_bottom = 4\n\t\t\ttextbox = {\n\t\t\t\tautoresize = yes\n\t\t\t\tmax_width = 500\n\t\t\t\tmultiline = yes\n\t\t\t\talign = nobaseline\n\t\t\t\ttext = "zwfit_rd"\n\t\t\t\ttooltip = "zwfit_rtip"\n\t\t\t}\n\t\t\ttextbox = {\n\t\t\t\tautoresize = yes\n\t\t\t\tmax_width = 500\n\t\t\t\tmultiline = yes\n\t\t\t\talign = nobaseline\n\t\t\t\ttext = "zwfit_ra"\n\t\t\t\ttooltip = "zwfit_rtip"\n\t\t\t}\n\t\t}\n\t}\n\n\t# ---- planned investments\n\tdivider_clean = {\n\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_total_missing\'), \'(CFixedPoint)1\')]"\n\t}\n\ttextbox = {\n\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(GetPlayer.MakeScope.ScriptValue(\'zwfit_total_missing\'), \'(CFixedPoint)1\')]"\n\t\tautoresize = yes\n\t\talign = nobaseline\n\t\ttext = "zwfit_h_plans"\n\t}\n\tflowcontainer = {\n\t\tdirection = vertical\n\t\tignoreinvisible = yes\n\t\tspacing = 2\n\t\tmargin_left = 12\n\t\tflowcontainer = {\n\t\t\tdirection = vertical\n\t\t\tignoreinvisible = yes\n\t\t\tspacing = 2\n\t\t\tdatacontext = "[AccessPlayer.AccessFirstMarket]"\n\t\t\tdatamodel = "[Market.AccessMarketStates]"\n\t\t\titem = {\n\t\t\t\ttextbox = {\n\t\t\t\t\tvisible = "[GreaterThanOrEqualTo_CFixedPoint(State.MakeScope.ScriptValue(\'zwfit_state_left\'), \'(CFixedPoint)1\')]"\n\t\t\t\t\tautoresize = yes\n\t\t\t\t\talign = nobaseline\n\t\t\t\t\ttext = "zwfit_row"\n\t\t\t\t}\n\t\t\t}\n\t\t}\n'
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
_unused = ("\n".join(f"""		flowcontainer = {{
			visible = "[GetPlayer.MakeScope.Var('zwfit_slot_{k}').IsSet]"
			datacontext = "[GetPlayer.MakeScope.Var('zwfit_slot_{k}').GetState]"
			direction = vertical
			ignoreinvisible = yes
			spacing = 2
			textbox = {{
				autoresize = yes
				align = nobaseline
				text = "zwfit_row_outside"
			}}
""" + REASONS + """
		}""" for k in range(1, SLOTS + 1)))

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
						on_start = "[GetScriptedGui('zwfit_sync_rows').Execute(GuiScope.SetRoot(GetPlayer.MakeScope).AddScope('gr', MakeScopeValue(IntToFixedPoint(GetDataModelSize(AccessPlayer.AccessGovernmentConstructionQueue)))).End)]"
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
												on_start = "[GetScriptedGui('zwfit_moved').Execute(GuiScope.SetRoot(ConstructionQueueElement.GetState.MakeScope).AddScope('idx', MakeScopeValue(IntToFixedPoint(ConstructionQueueElement.GetIndex))).AddScope('qn', MakeScopeValue(IntToFixedPoint(GetPlayer.GetNumGovernmentConstructionsInQueue))).End)]"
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
 zwfit_rset0_button_desc: "No automatic railways, domestic or foreign."
 zwfit_rset1_button: "Railways: Domestic only"
 zwfit_rset1_button_desc: "Railways in your own states only (the original behaviour)."
 zwfit_rset2_button: "Railways: Subjects only"
 zwfit_rset2_button_desc: "Railways in your subjects' states only."
 zwfit_rset3_button: "Railways: My market"
 zwfit_rset3_button_desc: "Railways in your own states and in foreign states inside your market."
 zwfit_rset4_button: "Railways: Outside my market"
 zwfit_rset4_button_desc: "Railways in foreign states outside your market only."
 zwfit_rset5_button: "Railways: Everywhere"
 zwfit_rset5_button_desc: "Railways in your own states and in foreign states everywhere you have investment rights."
 zwfit_h_build: "#bold Buildings#!"
 zwfit_h_rail: "#bold Railways#!"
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
 zwfit_st_queue2: "#g Last copy taken by the interface: [GetPlayer.MakeScope.Var('zwfit_gui_queue').GetValue|0] in the queue, [GetPlayer.MakeScope.Var('zwfit_sync_dom').GetValue|0] of them in your own country. If the first number differs from the line above for long, the copy is stuck (the budget no longer depends on it).#!"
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
 zwfit_d_10: "Domestic buildings: queued #v [GetPlayer.MakeScope.Var('zwfit_dbg_ndom').GetValue|0]#! new levels"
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
 zwfit_r_1: "Foreign railways: #g not part of the current setting (your own railways follow SCSAB's rule)#!"
 zwfit_r_2: "Foreign railways: nothing new, SCSAB's railway option is off"
 zwfit_r_3: "Foreign railways: nothing new, Railways is not researched yet"
 zwfit_r_4: "Foreign railways: nothing new, no state with a railway in the countries this setting covers"
 zwfit_r_5: "Foreign railways: nothing new, no covered state is short on infrastructure or has pricey transport"
 zwfit_r_6: "Foreign railways: nothing new, where infrastructure is short the railway is under 95% staffed"
 zwfit_r_7: "Foreign railways: nothing new, those railways cannot add more levels right now"
 zwfit_r_8: "Foreign railways: nothing new, those railways make a loss and are not subsidized"
 zwfit_r_9: "Foreign railways: nothing new, railways qualified but the free queue slots were used up"
 zwfit_r_10: "Foreign railways: queued #v [GetPlayer.MakeScope.Var('zwfit_dbg_nrpl').GetValue|0]#! new levels in #v [GetPlayer.MakeScope.Var('zwfit_dbg_nrps').GetValue|0]#! states"
 zwfit_rd: "#g Checks:#! #v [GetPlayer.MakeScope.Var('zwfit_dbg_fs').GetValue|0]#! states #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_f1').GetValue|0]#! short on infrastructure #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_f2').GetValue|0]#! 95% staffed #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_f3').GetValue|0]#! can add levels #g > #!#v [GetPlayer.MakeScope.Var('zwfit_dbg_f4').GetValue|0]#! not losing money"
 zwfit_ra: "#g Each check alone: 95% staffed#! #v [GetPlayer.MakeScope.Var('zwfit_dbg_fo').GetValue|0]#!#g , can add levels#! #v [GetPlayer.MakeScope.Var('zwfit_dbg_fq').GetValue|0]#!#g , not losing money#! #v [GetPlayer.MakeScope.Var('zwfit_dbg_fp').GetValue|0]#!"
 zwfit_rtip: "SCSAB's railway rule. Each number counts the states that also passed every check before it:\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_fs').GetValue|0]#! foreign states with a railway in the countries this setting covers\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_f1').GetValue|0]#! of them short on infrastructure (under 3 spare) or with transport 20%+ above base price\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_f2').GetValue|0]#! also with the railway at least 95% staffed\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_f3').GetValue|0]#! also able to add levels now\\n#v [GetPlayer.MakeScope.Var('zwfit_dbg_f4').GetValue|0]#! also subsidized or profitable\\n\\nEach check alone on all covered states: 95% staffed #v [GetPlayer.MakeScope.Var('zwfit_dbg_fo').GetValue|0]#!, able to add levels #v [GetPlayer.MakeScope.Var('zwfit_dbg_fq').GetValue|0]#!, subsidized or profitable #v [GetPlayer.MakeScope.Var('zwfit_dbg_fp').GetValue|0]#!.\\nAt most a quarter of the queue target goes to railways, busiest infrastructure first."
 zwfit_run_cands: "Candidates: #v [GetPlayer.MakeScope.Var('zwfit_dbg_ndomc').GetValue|0]#! domestic, #v [GetPlayer.MakeScope.Var('zwfit_dbg_nforc').GetValue|0]#! foreign"
 zwfit_run_planned: "Planned: #v [GetPlayer.MakeScope.Var('zwfit_dbg_ndom').GetValue|0]#! domestic and #v [GetPlayer.MakeScope.Var('zwfit_dbg_nfor').GetValue|0]#! foreign, from a budget of #v [GetPlayer.MakeScope.Var('zwfit_dbg_room0').GetValue|0]#! levels (#v [GetPlayer.MakeScope.Var('zwfit_dbg_room1').GetValue|0]#! left)"
 zwfit_h_plans: "#bold Planned foreign investments#!"
 zwfit_row: "[State.GetName] ([State.GetOwner.GetNameNoFormatting]): #v [State.MakeScope.ScriptValue('zwfit_state_left')|0]#! levels to go"
 zwfit_row_outside: "[State.GetName] ([State.GetOwner.GetNameNoFormatting]) #g outside your market#!: #v [State.MakeScope.ScriptValue('zwfit_state_left')|0]#! levels to go"
 zwfit_probe: "Everywhere test (send this line to Claude): state outside your market = '[GetPlayer.MakeScope.Var('zwfit_probe_state').GetState.GetName]'"
 zwfit_report2: "Target formula: gov points #v [GetPlayer.MakeScope.Var('zwfit_dbg_pts').GetValue|0]#! x (1 - private share #v [GetPlayer.MakeScope.Var('zwfit_dbg_priv').GetValue|2]#!) / max progress per construction #v [GetPlayer.MakeScope.Var('zwfit_dbg_maxp').GetValue|2]#! x 2 x added constructions #v [GetPlayer.MakeScope.Var('zwfit_dbg_weight').GetValue|2]#! = target #v [GetPlayer.MakeScope.Var('zwfit_dbg_wanted').GetValue|0]#! levels. Queued at run start: about #v [GetPlayer.MakeScope.Var('zwfit_dbg_wanted').GetValue|0]#! - #v [GetPlayer.MakeScope.Var('zwfit_dbg_room0').GetValue|0]#!. Per-building lines: logs/game.log, search zwfit."
""")

write("README.md", """# SCSAB Foreign Investment

Add-on for Supply Chain Semi-Auto Builder (workshop 3357811223). Adds a
"Foreign investment: Off / My subjects / My market / Outside my market / Everywhere" button to its Supply Chains Management
journal entry. Works whether or not SCSAB's general expand toggle is on.

- Replaces SCSAB's monthly expansion step (REPLACE:zw_effect_scsab_expand_building) with one
  planner: domestic buildings (if SCSAB's toggle is on) and foreign buildings you already own
  levels in (if this mode is on) are filtered with SCSAB's rules and ranked together by
  SCSAB's profit-per-level order, with no foreign bias.
- One queue budget: wanted - queued government levels. Each building takes SCSAB's
  levels-per-building count, capped at what is left of the budget.
- Each monthly run first drops last month's unfinished foreign plans, then replans.
- Domestic levels are queued directly. Foreign levels are marked on the state; an invisible
  HUD widget (copy of vanilla pause_border in gui/0000_zwfit_hud.gui) presses the game's own
  expand button as you, about once per second.
- Hard caps per ticker: per-type counter decremented by a scripted GUI each press, the
  levels-missing check, and the queue-length check. Any one failing destroys the ticker.
- "Outside my market": only states outside your market.
- "My subjects": only your direct subjects, in any market. "My market": any foreign owner in
  your market. "Everywhere": anywhere.
- Every planned state sits on a per-type list on the player (zwfit_q_<type>); the HUD walks
  only those lists, in or outside your market alike.

Single player only: plans are stored on states without an owner tag.

Does not edit the workshop mod; it INJECTs into je_zw_expand_buildings and REPLACEs its
expansion step (zw_effect_scsab_expand_building).
Regenerate: C:\\Python313\\python.exe tools\\generate.py
""", bom=False)

# files from older versions that this generator no longer writes
for d in ("common", "gui", "localization"):
    for f in (ROOT / d).rglob("*"):
        if f.is_file() and f.resolve() not in WRITTEN:
            f.unlink()
            print("removed stale", f.relative_to(ROOT))
print("done:", ROOT)

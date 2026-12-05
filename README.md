# SCSAB Foreign Investment

Add-on for Supply Chain Semi-Auto Builder (workshop 3357811223). Adds two six-way settings to
its Supply Chains Management journal entry:

- Buildings: Off / Domestic only / Subjects only / My market / Outside my market / Everywhere.
- Railways: the same six choices, for railways only.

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
  expand button as you, about once per second.
- Hard caps per ticker: per-type counter decremented by a scripted GUI each press, the
  levels-missing check, and the queue-length check. Any one failing destroys the ticker.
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
  (Windows: C:\Python313\python.exe tools\generate.py). It reads the vanilla pause_border
  from VIC3_GAME_DIR (default: the Steam Victoria 3 game folder) and SCSAB's railway effect
  from SCSAB_DIR (default: the Steam workshop folder of mod 3357811223). When those folders do
  not exist it falls back to the copies already embedded in the generated files, so it also
  runs without the game installed.
- tools/check.py checks the generated files (brace balance, localization keys, scripted GUIs,
  scripted effects, per-type workers, no debug_log in prod). Run: python3 tools/check.py

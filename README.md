# SCSAB Foreign Investment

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
  (Windows: C:\Python313\python.exe tools\generate.py). It reads the vanilla pause_border
  from VIC3_GAME_DIR (default: the Steam Victoria 3 game folder) and SCSAB's railway effect
  from SCSAB_DIR (default: the Steam workshop folder of mod 3357811223; only for the hash pin since v1.19). When those folders do
  not exist it falls back to the copies already embedded in the generated files, so it also
  runs without the game installed.
- tools/check.py checks the generated files (brace balance, localization keys, scripted GUIs,
  scripted effects, per-type workers, no debug_log in prod). Run: python3 tools/check.py

# SCSAB Foreign Investment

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
- States outside your market are served through 16 slot variables on the player
  (zwfit_slot_N); further out-of-market buildings are skipped that month.

Single player only: plans are stored on states without an owner tag.

Does not edit the workshop mod; it INJECTs into je_zw_expand_buildings and REPLACEs its
expansion step (zw_effect_scsab_expand_building).
Regenerate: C:\Python313\python.exe tools\generate.py

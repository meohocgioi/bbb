import ast, re
"""Dựng bbb/app.py: code BabyBB (lấy nguyên văn theo AST, trừ DENY) + phần Binance (head.py, tail*.py) + EDITS.
Chạy: python tools/port/build.py /đường/dẫn/babybb/bybit_copy.py   (BabyBB 1.41.0)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', '..', 'babybb', 'bybit_copy.py')
src = open(SRC, encoding='utf-8').read()
lines = src.split('\n')
tree = ast.parse(src)
DENY = set('''VERSION CHANGELOG BASE_DIR CONFIG_PATH PORT RESTART_CODE DEFAULT_UPDATE_URL SAFETY SIGNAL_MAX_AGE ENVS DEFAULT_CFG
cfg logs status instruments clients http order_lanes lane_busy lane_t lane_trace order_session FAST_PATHS order_ack lane_stat
order_stat ALT_BASE fast_base margin_mode hedge_accs time_offset seen_msgs prices lev_cache risk_tiers RISK_ROOM PRICE_MAX_AGE
hide_secrets log load_cfg save_cfg CMD_RE parse_command plan_from_command FEE_RESERVE allin_plan calc_leverage Bybit public_client
rebuild_clients is_time_error _sync sync_time _store_instrument _store_tiers load_tiers risk_loop tier_cap risk_fits risk_maxlev
risk_reject qty_reject limit_reject split_qty risk_plan load_instruments resolve_err coin_cands near_names resolve_symbol
margin_mode_loop set_lev ORDER_WARM_EVERY _route pick_route order_lane_loop WS_TRADE WS_PONG_WAIT WS_PING_EVERY WS_ORDER_TIMEOUT
WS_WARM_EVERY WS_GATEWAY_ERR ws_trade ws_http ws_on WsFail WsTrade ws_order is_dup NET_ERR ORDER_TIMEOUT SERVER_ERR server_err
rest_order send_order ws_trade_loop FILL_FINAL TOPUP_MAX order_state unsure late_check confirm_fill price_loop ORDER_PRICE_AGE
STALE_PRICE_OK get_price avail_of open_one close_watch_loop set_tpsl_one trail_native MARGIN_CODES short_margin TRANSIENT_CODES
TRANSIENT_WORDS transient UNSURE PERMANENT_CODES permanent min_reject fix_tpsl execute_signal close_one sym_events listen
POLL_INTERVAL chan_norm handle_channel_text parse_preview web_listen_loop margin_mode_note parse_allin HELP_ITEMS parse_buy
FILL_TTL FILL_PCT_MAX MIN_SIZE ORDER_CMDS PLAIN_NUM GROUP_NUM COIN_TOK FILL_LBL FILL_EX FILL_CANCEL read_num group_reads
group_note order_tok num_roles order_bad parse_order parse_partial fill_names fill_format fill_example fill_line fill_apply
fill_title fill_cancel order_why BOT_MAX_AGE tg_http bot_api tg_reconnect _set_tpsl_all debug_text CHART_RESET chart_reset_once
fetch_candles fetch_closed _REASON reason_of _reason_cache order_reasons bot_form handle_update public_cfg h_index h_state
h_get_cfg h_save_cfg h_start h_stop h_close h_manual busy PENDING _api_url fetch_latest _selftest_file do_update h_update
selftest restart guard main HTML BAL_LOG'''.split())
out, prev_end = [], 0
for n in tree.body:
    start = n.lineno
    if getattr(n, 'decorator_list', None):
        start = min(d.lineno for d in n.decorator_list)
    end = n.end_lineno
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        names = [n.name]
    elif isinstance(n, ast.Assign):
        names = []
        for t in n.targets:
            names += [e.id for e in ast.walk(t) if isinstance(e, ast.Name)]
    else:
        names = []
    pair = any(x.lower().startswith("pair_") for x in names)    # /buyb /sellb /closeb: BBB co ban rieng o tail6.py
    keep = bool(names) and not (set(names) & DENY) and not pair and n.lineno >= 213
    if keep:
        lead = [l for l in lines[prev_end:start-1]]
        while lead and not lead[0].strip():
            lead.pop(0)
        lead = [l for l in lead if l.strip().startswith('#')] if all((not l.strip()) or l.strip().startswith('#') for l in lead) else []
        seg = lead + lines[start-1:end]
        out.append('\n'.join(seg))
    prev_end = end
body = '\n\n\n'.join(out)
from edits import EDITS
for e in EDITS:
    cu, moi, n = (e + (1,))[:3]
    k = body.count(cu)
    assert (k >= 1 if n is None else k == n), (k, cu[:90])
    body = body.replace(cu, moi)
head = open(os.path.join(HERE, 'head.py'), encoding='utf-8').read()
import glob
tail = ''.join(open(f, encoding='utf-8').read() for f in sorted(glob.glob(os.path.join(HERE, 'tail[0-9].py'))))
open(os.path.join(HERE, '..', '..', 'bbb', 'app.py'), 'w', encoding='utf-8').write(head.rstrip('\n') + '\n\n\n' + body + '\n\n\n' + tail)
print(len(out), 'items', body.count('\n'), 'lines')

"""Đọc lệnh /buy /sell /buyall /sellall — theo BabyBB 1.41.0.

Nguyên tắc: KHÔNG ĐOÁN. Chỉ vào lệnh khi lệnh chỉ có 1 cách hiểu; còn lại thì hỏi lại đúng phần
chưa rõ (nút điền) hoặc báo rõ lý do.
 - Từ chỉ gồm chữ số = SỐ, không bao giờ là coin. Coin tên toàn số (vd 4USDT) phải gõ #4.
 - Số: chỉ chữ số 0-9 + 1 dấu thập phân. Không nhận dấu +/-, 1e3, 1_000. Kiểu 1.000 / 1,000
   (1000 hay 1?) -> hỏi lại.
 - Lệnh THIẾU số: số <= 5 không thể là size (lệnh tối thiểu của Binance từ 5 USDT trở lên),
   số > 100 không phải TP/SL. Còn đúng 1 cách hiểu -> hỏi phần thiếu; còn nhiều cách hiểu ->
   hỏi lại tất cả các số, không tự chọn.
"""
from __future__ import annotations

import itertools
import re
import unicodedata

BOT_MAX_AGE = 120          # bỏ qua lệnh bot cũ hơn 120 giây (vd gửi lúc bot đang tắt)
FILL_TTL = 120             # giây: lệnh đang điền dở quá 2 phút thì huỷ (giá đã khác lúc gõ lệnh)
FILL_PCT_MAX = 100         # lệnh thiếu số: số > 100 không thể là TP/SL (tính bằng %)
MIN_SIZE = 5               # lệnh thiếu số: số <= 5 không thể là size
ORDER_CMDS = ("/buy", "/sell", "/buyall", "/sellall")
PLAIN_NUM = re.compile(r"^[0-9]+(?:[.,][0-9]+)?$", re.A)
GROUP_NUM = re.compile(r"^[1-9][0-9]{0,2}(?:[.,][0-9]{3})+$", re.A)      # 1.000 · 1,000 · 12.500 · 1.000.000
COIN_TOK = re.compile(r"^[A-Za-z0-9]+$", re.A)
FILL_LBL = {"coin": "coin", "size": "size", "tp": "TP", "sl": "SL"}
FILL_EX = {"coin": "btc", "size": "1000", "tp": "5", "sl": "3"}
FILL_CANCEL = ("ko", "k", "no", "khong", "không", "huy", "hủy", "huỷ", "thoi", "thôi", "bo", "bỏ", "cancel", "stop")

# Tên các hợp đồng đang có trên sàn (vd "BTCUSDT"). Market.load() cập nhật tập này.
SYMBOLS: set[str] = set()


def side_vn(side: str) -> str:
    return "Long" if side == "Buy" else "Short"


# ---------------------------------------------------------------- tên coin
def coin_cands(coin) -> list[str]:
    """Tên coin -> các tên hợp đồng có thể, theo thứ tự ưu tiên: ĐÚNG TÊN trước, rồi các kiểu Binance thêm số
    cho coin giá nhỏ (1000PEPE, 1000000MOG, 1MBABYDOGE — vẫn là chính coin đó). Coin tên toàn số (#4): chỉ đúng tên."""
    c = str(coin).upper()
    if re.match(r"^[0-9]+$", c):
        return [c + "USDT"]
    return [c + "USDT", "1000" + c + "USDT", "1000000" + c + "USDT", "1M" + c + "USDT"]


def near_names(coin, k: int = 3) -> list[str]:
    """Không thấy hợp đồng -> vài tên gần giống đang có trên sàn. Chỉ để GỢI Ý, bot không tự chọn thay người dùng."""
    c = str(coin).upper()
    if len(c) < 2:
        return []
    names = {s[:-4] for s in SYMBOLS if s.endswith("USDT") and len(s) > 4}
    return sorted((n for n in names if n != c and (n.startswith(c) or n.endswith(c))), key=lambda n: (len(n), n))[:k]


# ---------------------------------------------------------------- đọc số
def read_num(t):
    """1 số người dùng gõ -> (giá trị, None) | (None, 'group'): kiểu 1.000 / 1,000 không rõ 1000 hay 1 | (None, 'bad').
    Chỉ nhận chữ số 0-9 và 1 dấu thập phân (. hoặc ,) — không nhận dấu +/-, 1e3, inf, nan, 1_000."""
    t = (t or "").strip()
    if GROUP_NUM.match(t):
        return None, "group"
    if not PLAIN_NUM.match(t):
        return None, "bad"
    return float(t.replace(",", ".")), None


def group_reads(raw):
    """Số kiểu 1.000 -> các cách đọc có thể: [1000.0, 1.0] (nhiều dấu ngăn: chỉ còn cách đọc hàng nghìn)."""
    out = [float(re.sub(r"[.,]", "", raw))]
    if len(re.findall(r"[.,]", raw)) == 1:
        out.append(float(raw.replace(",", ".")))
    return out


def group_note(raw):
    """Câu giải thích vì sao không nhận số kiểu 1.000 / 1,000 / 1.000.000."""
    r = group_reads(raw)
    if len(r) == 2:
        return (f"Số {raw} không rõ là {r[0]:g} hay {r[1]:g} — gõ lại chỉ bằng chữ số, "
                f"không dùng dấu chấm / phẩy ngăn hàng nghìn (vd {r[0]:.0f})")
    return f"Số {raw}: gõ lại chỉ bằng chữ số, không dùng dấu ngăn hàng nghìn (vd {r[0]:.0f})"


def order_tok(t):
    """1 từ trong lệnh vào -> ('coin', TÊN) | ('num', giá trị, đơn vị '' / 'pct' / 'usdt', nguyên văn)
    | ('group', nguyên văn) | ('bad', lý do).
    Từ chỉ gồm chữ số (có thể kèm % / usdt) LUÔN là số; coin tên toàn số phải gõ #4 (hoặc 4usdt.p)."""
    raw, mark, body = t, t.startswith("#"), t.lstrip("#")
    if body.lower().endswith(".p") and len(body) > 2:       # BTCUSDT.P — cách viết của TradingView
        body, mark = body[:-2], True
    if not mark:
        core, unit = body, ""
        if body.endswith("%"):
            core, unit = body[:-1], "pct"
        elif body.lower().endswith("usdt") and re.match(r"^[0-9.,]+$", body[:-4], re.A):
            core, unit = body[:-4], "usdt"
        v, why = read_num(core)
        if why == "group":
            return ("group", raw)
        if v is not None:
            return ("num", v, unit, raw)
        if re.match(r"^[+\-−–][0-9]", body):
            return ("bad", f"“{raw}”: không gõ dấu + / −. TP và SL chỉ gõ số (vd 5 3), bot tự hiểu chiều theo Long / Short")
    if COIN_TOK.match(body) and (mark or re.search(r"[A-Za-z]", body)):
        name = body.upper()
        if name.endswith("USDT") and len(name) > 4 and name + "USDT" not in SYMBOLS:
            name = name[:-4]                                # gõ cả tên hợp đồng: BTCUSDT -> BTC
        return ("coin", name)
    if any(ord(ch) > 127 for ch in body):
        return ("bad", f"“{raw}” có dấu tiếng Việt hoặc ký tự lạ — tắt bộ gõ tiếng Việt (Telex / VNI) rồi gõ lại; "
                       "bot không tự đoán tên coin")
    return ("bad", f"“{raw}” không phải tên coin cũng không phải số")


def num_roles(x, side):
    """Lệnh THIẾU số: số này có thể là trường nào? (số <= 5 không thể là size; số > 100 không thể là TP/SL)"""
    v, unit, r = x["v"], x["unit"], set()
    if unit in ("", "usdt") and v > MIN_SIZE:
        r.add("size")
    if unit in ("", "pct") and v <= FILL_PCT_MAX:
        if not (side == "Sell" and v >= 100):
            r.add("tp")
        if not (side == "Buy" and v >= 100):
            r.add("sl")
    return r


def order_bad(side, allin, v):
    """Giá trị không thể đặt được -> [(trường, lý do)]."""
    out, seq = [], ("TP SL" if allin else "size TP SL")
    if not allin and v.get("size") is not None and not v["size"] > 0:
        out.append(("size", "Size phải lớn hơn 0"))
    if side == "Buy" and v.get("sl") is not None and v["sl"] >= 100:
        out.append(("sl", f"Long: SL phải nhỏ hơn 100% (bạn gõ {v['sl']:g}) — SL 100% nghĩa là giá về 0. Thứ tự các số: {seq}"))
    if side == "Sell" and v.get("tp") is not None and v["tp"] >= 100:
        out.append(("tp", f"Short: TP phải nhỏ hơn 100% (bạn gõ {v['tp']:g}) — giá không thể giảm quá 100%. Thứ tự các số: {seq}"))
    return out


# ---------------------------------------------------------------- đọc lệnh
def parse_order(text):
    """Đọc 1 lệnh /buy /sell /buyall /sellall -> None (không phải lệnh vào) hoặc dict:
      err is not None -> sai cú pháp; err = lý do cụ thể ('' = không có gì để nói thêm)
      missing != []   -> thiếu / chưa rõ: hỏi lại đúng các phần đó (warn = vì sao phải gõ lại, hint = gợi ý thêm)
      còn lại         -> đủ và chỉ có 1 cách hiểu: vào lệnh ngay với coin / size / tp / sl"""
    parts = (text or "").strip().split()
    cmd = parts[0].split("@")[0].lower() if parts else ""
    if cmd not in ORDER_CMDS:
        return None
    allin, side = cmd.endswith("all"), ("Buy" if cmd in ("/buy", "/buyall") else "Sell")
    fields = ["tp", "sl"] if allin else ["size", "tp", "sl"]
    eg, seq = ("5 3" if allin else "1000 5 3"), " ".join(FILL_LBL[f] for f in fields)
    p = {"cmd": cmd, "side": side, "allin": allin, "coin": None, "size": None, "tp": None, "sl": None,
         "missing": [], "dropped": None, "warn": None, "hint": None, "err": None, "redo": False}
    raws = [t for t in parts[1:] if t.lower() != "usdt"]             # "100 usdt": đơn vị gõ rời -> bỏ
    toks = [order_tok(t) for t in raws]
    bad = next((t for t in toks if t[0] == "bad"), None)
    if bad:
        p["err"] = bad[1]
        return p
    coins = [(i, t[1]) for i, t in enumerate(toks) if t[0] == "coin"]
    nums = [{"v": t[1], "unit": t[2], "raw": t[3]} if t[0] == "num" else {"v": None, "unit": "group", "raw": t[1]}
            for t in toks if t[0] != "coin"]
    d = re.match(r"^([0-9]+)(?:usdt)?$", raws[0], re.I | re.A) if raws and not coins else None
    if d and d.group(1) + "USDT" in SYMBOLS:      # số đầu tiên trùng tên 1 hợp đồng toàn số (4USDT): chỉ cách gõ coin đó
        d = d.group(1)
        p["hint"] = f"Nếu ý bạn là coin {d} ({d}USDT) thì gõ lại cả lệnh với #{d} — vd {cmd} #{d} {eg}"
    if len(coins) > 1:
        p["err"] = (f"Lệnh có {len(coins)} chữ ({', '.join(n for _, n in coins[:3])}) — mỗi lệnh chỉ 1 coin, "
                    "phần còn lại phải là số")
        if not allin and any(n in ("ALL", "MAX") for _, n in coins[1:]):
            p["err"] += f". Muốn vào toàn bộ vốn thì dùng {cmd}all"
        return p
    if coins and coins[0][0] != 0:
        p["err"] = f"Tên coin ({coins[0][1]}) phải đứng ngay sau lệnh — vd {cmd} {coins[0][1].lower()} {eg}"
        return p
    p["coin"] = coins[0][1] if coins else None
    k, n = len(nums), len(fields)
    if k > n:
        other = "/buy" if side == "Buy" else "/sell"
        if allin and coins:
            p["err"] = (f"{cmd} vào toàn bộ vốn nên không có size — chỉ cần 2 số: TP SL (bạn gõ {k} số). "
                        f"Muốn tự đặt size thì dùng {other}")
        elif allin:
            p["err"] = (f"Chưa có tên coin (số thì bot luôn hiểu là số, không phải coin). {cmd} cần: coin TP SL — "
                        f"không có size; muốn tự đặt size thì dùng {other}")
        elif coins:
            p["err"] = f"Thừa số: {cmd} chỉ cần 3 số (size TP SL), bạn gõ {k} số"
        else:
            p["err"] = f"Chưa có tên coin: bạn gõ {k} số, mà số thì bot luôn hiểu là số, không phải coin"
        return p
    known, warn, redo = {}, None, False
    grp = next((x for x in nums if x["unit"] == "group"), None)
    typed, need = " ".join(x["raw"] for x in nums), ("2 số (TP SL)" if allin else "3 số (size TP SL)")
    if k == n:                             # đủ số -> theo đúng thứ tự size TP SL
        if any(x["unit"] not in (("", "usdt", "group") if f == "size" else ("", "pct", "group")) for f, x in zip(fields, nums)):
            warn, redo = f"Các số bạn gõ ({typed}) không khớp thứ tự {seq}", True
        else:
            known = {f: x["v"] for f, x in zip(fields, nums) if x["unit"] != "group"}
            if grp:
                warn, redo = group_note(grp["raw"]), True
            for f, why in order_bad(side, allin, known):
                known.pop(f)
                warn, redo = warn or why, True
    elif grp:                              # thiếu số + có số kiểu 1.000 -> không suy ra được gì
        warn, redo = group_note(grp["raw"]), True
    elif k:                                # thiếu số -> xét MỌI cách gán các số vào các trường (giữ thứ tự) mà hợp lệ
        ways = [c for c in itertools.combinations(range(n), k) if all(fields[j] in num_roles(x, side) for j, x in zip(c, nums))]
        used = {}
        for j, f in enumerate(fields):
            at = {c.index(j) if j in c else None for c in ways}
            if len(at) == 1 and None not in at:        # mọi cách hiểu đều gán CÙNG 1 số vào trường này -> chắc chắn
                used[f] = at.pop()
        known = {f: nums[i]["v"] for f, i in used.items()}
        left = [(i, x) for i, x in enumerate(nums) if i not in used.values()]
        if not ways:
            warn, redo = f"Các số bạn gõ ({typed}) không khớp thứ tự {seq}", True
        elif left:                         # còn số chưa biết là trường nào -> không đoán
            i0, x = left[0]                # số này có thể rơi vào những trường nào (xét trên các cách hiểu hợp lệ)
            amb = [f for j, f in enumerate(fields) if f not in known and any(j in c and c.index(j) == i0 for c in ways)]
            if amb == ["tp", "sl"] and (allin or "size" in known):
                p["dropped"] = x["v"]
                warn = f"Mới có 1 số cho TP/SL ({x['raw']}) nên bot không biết đó là TP hay SL — gõ lại cả hai"
            elif k == 1:
                lb = [FILL_LBL[f] for f in amb]
                what = (", ".join(lb[:-1]) + " hay " + lb[-1]) if len(lb) > 1 else lb[0]
                warn, redo = f"Lệnh cần {need} nhưng mới có 1 số ({x['raw']}); bot không chắc đó là {what} nên không đoán", True
            else:
                warn, redo = (f"Lệnh cần {need} nhưng mới có {k} số ({' và '.join(y['raw'] for y in nums)}). Số {x['raw']} "
                              f"có thể là {' hoặc '.join(FILL_LBL[f] for f in amb)} nên bot không đoán"), True
    p.update(known)
    p["missing"] = ([] if p["coin"] else ["coin"]) + [f for f in fields if f not in known]
    if not p["coin"] and not known:        # không có gì dùng được
        p["err"] = ("Thiếu tên coin. " + warn) if warn else ""
        return p
    p["warn"], p["redo"] = warn, redo
    return p


def parse_partial(text):
    """Lệnh vào gõ THIẾU / chưa rõ -> dict để hỏi lại (có 'missing'); lệnh đủ, sai kiểu khác, không phải lệnh vào -> None."""
    p = parse_order(text)
    return p if p and p["err"] is None and p["missing"] else None


def parse_buy(text):
    """/buy | /sell ĐẦY ĐỦ và chỉ có 1 cách hiểu -> {coin, size, tp, sl}; còn lại None."""
    p = parse_order(text)
    if not p or p["allin"] or p["err"] is not None or p["missing"]:
        return None
    return {"coin": p["coin"], "size": p["size"], "tp": p["tp"], "sl": p["sl"]}


def parse_allin(text):
    """/buyall | /sellall ĐẦY ĐỦ và chỉ có 1 cách hiểu -> {coin, tp, sl}; còn lại None."""
    p = parse_order(text)
    if not p or not p["allin"] or p["err"] is not None or p["missing"]:
        return None
    return {"coin": p["coin"], "tp": p["tp"], "sl": p["sl"]}


def order_why(p):
    """Dòng đầu của tin báo sai cú pháp: 'Sai cú pháp — <lý do>.' + gợi ý (nếu có)."""
    return (("Sai cú pháp — " + p["err"] + ".\n") if p["err"] else "Sai cú pháp. ") + (f"💡 {p['hint']}.\n" if p.get("hint") else "")


# ---------------------------------------------------------------- điền phần còn thiếu
def fill_names(miss):
    """['size'] -> 'size' · ['tp','sl'] -> 'TP và SL' · ['size','tp','sl'] -> 'size, TP và SL'"""
    names = [FILL_LBL[k] for k in miss]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " và " + names[-1]


def fill_format(miss):
    return " ".join(FILL_LBL[k] for k in miss)


def fill_example(p):
    return " ".join(FILL_EX[k] for k in p["missing"])


def fill_line(p, v=None):
    """Mô tả lệnh theo những gì đã có, vd 'Long BTC · 100 USDT · TP +3% · SL -2%' (v = giá trị sau khi điền)."""
    v = v or p
    sg = ("+", "-") if p["side"] == "Buy" else ("-", "+")
    bits = [f"{side_vn(p['side'])}" + (f" {v['coin']}" if v.get("coin") else "")]
    if p["allin"]:
        bits.append("toàn bộ vốn")
    elif v.get("size") is not None:
        bits.append(f"{v['size']:g} USDT")
    if v.get("tp") is not None:
        bits.append(f"TP {sg[0]}{v['tp']:g}%")
    if v.get("sl") is not None:
        bits.append(f"SL {sg[1]}{v['sl']:g}%")
    return " · ".join(bits)


def fill_apply(p, text):
    """Ghép câu trả lời vào lệnh đang thiếu -> ({coin, size, tp, sl}, None) hoặc (None, lý do chưa đúng)."""
    toks = [t for t in (text or "").split() if t.lower() not in ("usdt", "%")]
    miss = p["missing"]
    if len(toks) != len(miss):
        return None, f"Cần gõ đúng {len(miss)} phần: {fill_format(miss)} — vd {fill_example(p)}"
    out = {k: p[k] for k in ("coin", "size", "tp", "sl")}
    for k, t in zip(miss, toks):
        tk = order_tok(t)
        if tk[0] == "bad":
            return None, tk[1]
        if k == "coin":
            if tk[0] != "coin":
                d = re.match(r"^([0-9]+)(?:usdt)?$", t, re.I | re.A)
                if d and d.group(1) + "USDT" in SYMBOLS:
                    return None, f"{d.group(1)} là số. Nếu ý bạn là coin {d.group(1)} ({d.group(1)}USDT) thì gõ #{d.group(1)}"
                return None, f"Coin phải là tên coin (có chữ cái) — vd {fill_example(p)}"
            out["coin"] = tk[1]
        elif tk[0] == "group":
            return None, group_note(tk[1])
        elif tk[0] != "num" or tk[2] not in (("", "usdt") if k == "size" else ("", "pct")):
            return None, f"{FILL_LBL[k]} phải là số — vd {fill_example(p)}"
        else:
            out[k] = tk[1]
    bad = order_bad(p["side"], p["allin"], out)
    return (None, bad[0][1]) if bad else (out, None)


def fill_title(p):
    names = fill_names(p["missing"])
    return f"✏️ {p['cmd']}: " + (f"cần gõ lại {names}" if p.get("redo") else f"bạn chưa điền {names}")


def fill_cancel(text):
    """Đang điền dở mà gõ ko / no / huỷ / thôi / cancel... -> huỷ, không coi là tên coin."""
    w = unicodedata.normalize("NFC", (text or "").strip().lower()).rstrip(".!")
    return w in FILL_CANCEL


def fill_text(p, warn=None):
    """Tin hỏi lại phần còn thiếu / chưa rõ."""
    warn = warn or p.get("warn")
    return ((f"⚠️ {warn}\n" if warn else "") + fill_title(p) + "\n"
            f"Đang có: {fill_line(p)}\n"
            + (f"💡 {p['hint']}\n" if p.get("hint") else "")
            + f"Gõ {fill_format(p['missing'])} vào ô chat (vd {fill_example(p)}) hoặc bấm nút bên dưới. "
              f"Hết hạn sau {FILL_TTL // 60} phút; bấm ✖️ Huỷ hoặc gõ lệnh khác để huỷ.")

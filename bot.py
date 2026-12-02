import telebot
import json
import os
import math
import time
import hmac
import hashlib
import threading
import html
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl
from telebot.types import LabeledPrice, InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = "9174710090:AAF1Kh-JGQZi0TsET0echFKutsskw5kX1aQ"
ADMIN_ID = 8834515141
APP_SHORT_NAME = "app"
BOT_USERNAME = "MishkaRunGame_bot"

TOPUP_MIN = 10
TOPUP_MAX = 200
DUEL_TIMEOUT = 45
MARKET_FEE = 0.05
SEASON_PRIZES = [50, 15, 10, 5, 5, 3, 3, 3, 3, 3]
CLAN_WAR_PRIZE = 200
LEVEL_GIFTS = {30: "tg15", 35: "tg15", 40: "tg15", 45: "tg15", 50: "tg100"}
WAGER_MULT = 5  # множитель отыгрыша бонуса промокода (x5)

bot = telebot.TeleBot(BOT_TOKEN)

PLAYERS_FILE = "/data/players.json"
REQUESTS_FILE = "/data/requests.json"
CLANS_FILE = "/data/clans.json"
MARKET_FILE = "/data/market.json"
SEASON_FILE = "/data/season.json"
PROMOS_FILE = "/data/promos.json"

PLAYERS = {}
REQUESTS = []
CLANS = {}
MARKET = []
SEASON = {"num": "", "paid": False}
PROMOS = {}
QUEUE = []
DUELS = {}
RESULTS = {}
LOCK = threading.Lock()
ONLINE_SEC = 180

AVATAR_IDS = ["snow", "star", "bear", "gift", "rocket", "crown", "fire", "gem", "santa", "tree"]

CRASH_EPOCH = 1767225600000
CRASH_BET_MS = 10000
CRASH_GROWTH = 0.06
CRASH_MAXX = 10.0
CRASH_AUTO_MAX = 9.99
CRASH_MIN_AMT = 10
CRASH_MAX_AMT = 5000
CRASH_BETS = {}

MINES_CELL = 49
MINES_MIN = 1
MINES_MAX = 48
MINES_BET_MIN = 10
MINES_BET_MAX = 5000
MINES_GAMES = {}

GIFT_CATALOG = {
    "tg15": {"name": "Мишка", "coins": 3000},
    "tg25": {"name": "Подарочек", "coins": 5000},
}


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
    except Exception as e:
        print("save error:", path, e)


def load_all():
    global PLAYERS, REQUESTS, CLANS, MARKET, SEASON, PROMOS
    PLAYERS = load_json(PLAYERS_FILE, {})
    REQUESTS = load_json(REQUESTS_FILE, [])
    CLANS = load_json(CLANS_FILE, {})
    MARKET = load_json(MARKET_FILE, [])
    SEASON = load_json(SEASON_FILE, {"num": "", "paid": False})
    PROMOS = load_json(PROMOS_FILE, {})
    _promo_changed = False
    for legacy in ("MISHKA10",):
        if legacy in PROMOS:
            PROMOS.pop(legacy, None)
            _promo_changed = True
    if "MISHKAMAX" not in PROMOS:
        PROMOS["MISHKAMAX"] = {"uses": 1, "used": [], "reward": 1000}
        PROMOS["MOONBOOST26"] = {"uses": 1, "used": [], "reward": 1000}
        PROMOS["BEARPOWER"] = {"uses": 1, "used": [], "reward": 1000}
        _promo_changed = True
    if _promo_changed:
        save_json(PROMOS_FILE, PROMOS)


def save_players():
    save_json(PLAYERS_FILE, PLAYERS)


def save_all():
    save_players()
    save_json(REQUESTS_FILE, REQUESTS)
    save_json(CLANS_FILE, CLANS)
    save_json(MARKET_FILE, MARKET)
    save_json(SEASON_FILE, SEASON)
    save_json(PROMOS_FILE, PROMOS)


def week_num():
    return time.strftime("%G-%V")


def cr_hash(n):
    h = n & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 3266489917) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    return h / 4294967296.0


def cr_mult_of(idx):
    r = cr_hash((idx * 2654435761) % 4294967296)
    m = 1.01 + (r ** 3.4) * (CRASH_MAXX - 1.01)
    return round(max(1.01, min(CRASH_MAXX, m)), 2)


def cr_fly_ms(m):
    if m <= 1.0:
        return 0
    return int(math.log(m) / CRASH_GROWTH * 1000)


def cr_rate_of(idx):
    m = cr_mult_of(idx)
    fly = cr_fly_ms(m)
    if fly <= 0:
        return CRASH_GROWTH
    return math.log(m) / (fly / 1000.0)


def cr_round_dur(idx):
    return CRASH_BET_MS + cr_fly_ms(cr_mult_of(idx))


CRASH_ANCHOR = {"idx": None, "start": 0}


def cr_anchor(ms):
    if CRASH_ANCHOR["idx"] is not None and ms >= CRASH_ANCHOR["start"] - 2000:
        idx = CRASH_ANCHOR["idx"]
        start = CRASH_ANCHOR["start"]
    else:
        idx = int((ms - CRASH_EPOCH) / (CRASH_BET_MS + 20000))
        start = CRASH_EPOCH + idx * (CRASH_BET_MS + 20000)
    while start > ms:
        idx -= 1
        start -= cr_round_dur(idx)
    while ms >= start + cr_round_dur(idx):
        start += cr_round_dur(idx)
        idx += 1
    CRASH_ANCHOR["idx"] = idx
    CRASH_ANCHOR["start"] = start
    return idx, start


def cr_phase(ms):
    idx, start = cr_anchor(ms)
    off = ms - start
    fly = cr_fly_ms(cr_mult_of(idx))
    if off < CRASH_BET_MS:
        return idx, "bet", off, CRASH_BET_MS - off, idx
    return idx, "fly", off - CRASH_BET_MS, CRASH_BET_MS + fly - off, idx


def cr_mult_at(ms):
    idx, ph, t, left, _prev = cr_phase(ms)
    if ph == "bet":
        return 1.0
    rate = cr_rate_of(idx)
    return round(min(cr_mult_of(idx), math.exp(rate * t / 1000.0)), 2)


def cr_auto_cross_ms(idx, auto):
    cap = cr_mult_of(idx)
    if auto is None or auto <= 1.0 or auto >= cap:
        return None
    fly = cr_fly_ms(cap)
    rate = math.log(cap) / (fly / 1000.0)
    return int(math.log(auto) / rate * 1000)


def cr_settle_auto(idx, ms):
    with LOCK:
        rd = CRASH_BETS.get(idx)
        if not rd:
            return
        _i, start = cr_anchor(ms)
        t_fly = (ms - start) - CRASH_BET_MS
        if t_fly < 0:
            return
        changed = False
        for uid, b in rd.items():
            if b.get("cash") is not None:
                continue
            auto = b.get("auto")
            if not auto:
                continue
            cross = cr_auto_cross_ms(idx, auto)
            if cross is None:
                continue
            if t_fly >= cross:
                mx = round(auto, 2)
                win = int(b["amt"] * mx)
                p = PLAYERS.get(uid)
                if p:
                    p["wallet"] = int(p.get("wallet", 0) or 0) + win
                    p["ts"] = time.time()
                b["cash"] = mx
                changed = True
        if changed:
            save_players()


def crash_auto_loop():
    while True:
        try:
            ms = int(time.time() * 1000)
            idx, ph, t, left, _prev = cr_phase(ms)
            if ph == "fly":
                cr_settle_auto(idx, ms)
        except Exception:
            pass
        time.sleep(0.1)


def cr_state_response(user, ms):
    idx, ph, t, left, prev_idx = cr_phase(ms)
    if ph == "fly":
        cr_settle_auto(idx, ms)
        rate = cr_rate_of(idx)
        m = round(min(cr_mult_of(idx), math.exp(rate * t / 1000.0)), 2)
        phase = "fly"
    else:
        phase = "bet"
        m = 1.0
        rate = cr_rate_of(idx)
    _, start = cr_anchor(ms)
    sched = []
    s_idx, s_start = idx, start
    for _ in range(8):
        m2 = cr_mult_of(s_idx)
        fly2 = cr_fly_ms(m2)
        sched.append({"idx": s_idx, "start": s_start, "fly": fly2, "mult": m2})
        s_start += CRASH_BET_MS + fly2
        s_idx += 1
    with LOCK:
        rd = dict(CRASH_BETS.get(idx, {}))
        online = sum(1 for p in PLAYERS.values()
                     if time.time() - float(p.get("ts", 0) or 0) < ONLINE_SEC)
    bets = []
    for uid, b in rd.items():
        p = PLAYERS.get(uid) or {}
        bets.append({"uid": uid, "name": b.get("name") or "Игрок",
                     "avatar": p.get("avatar") or "snow",
                     "amt": b["amt"],
                     "cash": bool(b.get("cash")),
                     "mult": float(b["cash"]) if b.get("cash") else (m if ph == "fly" else 0.0)})
    my = None
    my_wallet = None
    if user:
        uid = str(user.get("id", ""))
        b = rd.get(uid)
        if b:
            my = {"amt": b["amt"], "auto": b.get("auto"), "cash": bool(b.get("cash")),
                  "mult": float(b["cash"]) if b.get("cash") else (m if ph == "fly" else 0.0)}
        p = PLAYERS.get(uid)
        if p:
            my_wallet = int(p.get("wallet", 0) or 0)
    hist = [cr_mult_of(idx - 1 - k) for k in range(20) if idx - 1 - k >= 0]
    return {"ok": True, "now": ms, "idx": idx, "phase": phase, "t": t, "left": left,
            "mult": m, "rate": rate, "crashAt": cr_mult_of(idx),
            "nextMs": left, "bets": bets, "me": my, "wallet": my_wallet,
            "hist": hist, "online": online,
            "start": start, "schedule": sched}


def mn_positions(seed, n_mines):
    arr = list(range(MINES_CELL))
    pos = []
    k = 0
    while len(pos) < n_mines and arr:
        h = int(hashlib.sha256(f"{seed}:{k}".encode()).hexdigest()[:12], 16)
        c = h % len(arr)
        pos.append(arr.pop(c))
        k += 1
    return pos


def mn_mult_of(mines, picks):
    """Честная лестница: 0.99 * произведение шансов.
    Потолок иксов зависит от числа мин: 1 мина -> x10, 3 -> x30,
    5 -> x50, 10 -> x100, 15 -> x150, 24 -> x240, 36 -> x360, 48 -> x480."""
    if picks <= 0:
        return 1.0
    m = 0.99
    for j in range(picks):
        m *= (MINES_CELL - j) / (MINES_CELL - mines - j)
    m = min(m, float(mines) * 10.0)
    return math.floor(m * 100) / 100.0


def player_level(p):
    return min(50, 1 + int(p.get("best", 0) or 0) // 300)


def ensure_season():
    global SEASON
    wk = week_num()
    with LOCK:
        if SEASON.get("num") == wk:
            return
        prev = SEASON.get("num", "")
        if prev:
            ranked = []
            for uid, p in PLAYERS.items():
                if p.get("seasonNum") == prev:
                    pts = int(p.get("seasonPts", 0) or 0)
                    if pts > 0:
                        ranked.append((uid, pts, p))
            ranked.sort(key=lambda x: x[1], reverse=True)
            if ranked:
                winner = ranked[0][2].get("name") or "игрок"
                for i, (uid, pts, p) in enumerate(ranked[:10]):
                    if i < len(SEASON_PRIZES):
                        p["sdelta"] = int(p.get("sdelta", 0) or 0) + SEASON_PRIZES[i]
                save_players()
                try:
                    bot.send_message(ADMIN_ID, f"🏆 Сезон {prev} завершён! Победитель: {winner}. Топ-10 получил звёзды.")
                except Exception:
                    pass
            if CLANS:
                powers = {}
                for name, cl in CLANS.items():
                    powers[name] = sum(int(PLAYERS[m].get("best", 0) or 0) for m in cl.get("members", []) if m in PLAYERS)
                if powers and max(powers.values()) > 0:
                    win_clan = max(powers, key=powers.get)
                    for m in CLANS[win_clan].get("members", []):
                        if m in PLAYERS:
                            PLAYERS[m]["delta"] = int(PLAYERS[m].get("delta", 0) or 0) + CLAN_WAR_PRIZE
                    save_players()
                    try:
                        bot.send_message(ADMIN_ID, f"⚔️ Война кланов: победил «{win_clan}»! Участникам +{CLAN_WAR_PRIZE} 🪙")
                    except Exception:
                        pass
        SEASON = {"num": wk, "paid": True}
        for p in PLAYERS.values():
            p["seasonNum"] = wk
            p["seasonStart"] = int(p.get("best", 0) or 0)
            p["seasonPts"] = 0
        save_json(SEASON_FILE, SEASON)


def validate_init_data(init_data):
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        given_hash = pairs.pop("hash", None)
        if not given_hash:
            return None
        dcs = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()
        if calc != given_hash:
            return None
        return json.loads(pairs.get("user", "{}"))
    except Exception:
        return None


def display_name(p):
    if p is None:
        return "Игрок"
    if isinstance(p, dict):
        uname = p.get("username")
        fname = p.get("first_name")
    else:
        uname = getattr(p, "username", None)
        fname = getattr(p, "first_name", None)
    if uname:
        return "@" + uname
    return fname or "Игрок"


def esc(s):
    return html.escape(str(s or ""), quote=False)


def add_request(req):
    if not isinstance(req, dict):
        return None
    req["time"] = req.get("time") or int(time.time() * 1000)
    req["id"] = req.get("id") or f"{req.get('uid')}_{req['time']}"
    with LOCK:
        if any(r.get("id") == req["id"] for r in REQUESTS):
            return req["id"]
        REQUESTS.append(req)
        save_json(REQUESTS_FILE, REQUESTS)
    return req["id"]


def remove_request(rid):
    with LOCK:
        REQUESTS[:] = [r for r in REQUESTS if r.get("id") != rid]
        save_json(REQUESTS_FILE, REQUESTS)


def merge_user(user, data):
    uid = str(user.get("id", ""))
    if not uid:
        return None
    wk = week_num()
    with LOCK:
        old = PLAYERS.get(uid, {})
        delta = int(old.get("delta", 0) or 0)
        sdelta = int(old.get("sdelta", 0) or 0)
        grants = old.get("grants", [])
        skins = sorted(set(old.get("skins", []) or []) | set(data.get("skins", []) or []))
        if grants:
            for g in grants:
                if g.get("type") == "skin" and g.get("id") and g["id"] not in skins:
                    skins.append(g["id"])
            grants = []
        best_new = max(int(old.get("best", 0) or 0), int(data.get("best", 0) or 0))
        inv = list(data.get("gifts", []) or []) if isinstance(data.get("gifts"), list) else list(old.get("inv", []) or [])
        if old.get("seasonNum") == wk:
            season_start = int(old.get("seasonStart", 0) or 0)
            if season_start <= 0:
                season_start = best_new
                if old.get("best", 0):
                    season_start = int(old.get("best", 0) or 0)
        else:
            season_start = int(old.get("best", 0) or 0) if old else best_new
        pts = max(0, best_new - season_start)
        av = data.get("avatar")
        avatar = av if av in AVATAR_IDS else (old.get("avatar") or "snow")
        rec = {
            "id": uid,
            "username": (user.get("username") or "").lstrip("@"),
            "name": user.get("first_name") or "Игрок",
            "wallet": int(data.get("wallet", old.get("wallet", 0)) or 0) + delta,
            "stars": int(data.get("stars", old.get("stars", 0)) or 0) + sdelta,
            "best": best_new,
            "inv": inv,
            "skins": skins,
            "currentSkin": data.get("currentSkin") if data.get("currentSkin") in skins else old.get("currentSkin") or "bear",
            "avatar": avatar,
            "boostUntil": max(int(old.get("boostUntil", 0) or 0), int(data.get("boostUntil", 0) or 0)),
            "wager": int(old.get("wager", 0) or 0),
            "wagerLeft": int(old.get("wagerLeft", 0) or 0),
            "passUntil": max(int(old.get("passUntil", 0) or 0), int(data.get("passUntil", 0) or 0)),
            "clan": old.get("clan"),
            "gifted": old.get("gifted", []) or [],
            "delta": 0, "sdelta": 0, "grants": [],
            "seasonNum": wk, "seasonStart": season_start, "seasonPts": pts,
            "ts": time.time(),
        }
        PLAYERS[uid] = rec
        save_players()
        out = dict(rec)
        return out


def grant_or_create(uid, kind, n):
    with LOCK:
        p = PLAYERS.get(uid)
        if not p:
            PLAYERS[uid] = {"id": uid, "username": "", "name": "Игрок",
                            "wallet": 0, "stars": 0, "best": 0, "inv": [], "skins": [],
                            "currentSkin": "bear", "avatar": "snow", "boostUntil": 0, "passUntil": 0,
                            "clan": None, "gifted": [],
                            "wager": 0, "wagerLeft": 0,
                            "delta": 0, "sdelta": 0, "grants": [],
                            "seasonNum": week_num(), "seasonStart": 0, "seasonPts": 0, "ts": 0}
            p = PLAYERS[uid]
        if kind == "stars":
            p["sdelta"] = int(p.get("sdelta", 0) or 0) + n
        elif kind == "coins":
            p["delta"] = int(p.get("delta", 0) or 0) + n
        elif kind == "wager":
            p["wager"] = int(p.get("wager", 0) or 0) + n
            p["wagerLeft"] = int(p.get("wagerLeft", 0) or 0) + n * WAGER_MULT
        elif kind == "skin":
            if n not in (p.get("skins") or []):
                p.setdefault("skins", []).append(n)
        elif kind == "boost":
            base = int(p.get("boostUntil", 0) or 0)
            p["boostUntil"] = max(base, int(time.time() * 1000)) + n * 86400000
        elif kind == "pass":
            base = int(p.get("passUntil", 0) or 0)
            p["passUntil"] = max(base, int(time.time() * 1000)) + 30 * 86400000
        save_players()
        return True


def notify_admin(text):
    try:
        bot.send_message(ADMIN_ID, text, parse_mode="HTML")
    except Exception:
        pass


def notify_admin_request(req):
    try:
        name = esc(req.get("name") or "игрок")
        uid = str(req.get("uid") or "?")
        uname = (req.get("username") or "").strip()
        markup = InlineKeyboardMarkup()
        if uname:
            markup.add(InlineKeyboardButton(f"💬 Написать @{uname}", url=f"https://t.me/{uname}"))
        if req.get("type") == "stars":
            n = req.get("n", 0)
            markup.add(
                InlineKeyboardButton("✅ Отправил", callback_data=f"wd_ok_{uid}_{n}"),
                InlineKeyboardButton("❌ Отклонить", callback_data=f"wd_no_{uid}_{n}"))
            bot.send_message(ADMIN_ID,
                             f"💸💸💸 ВЫВОД ЗВЁЗД!\n\nИгрок: {name}\nID: <code>{uid}</code>\nСумма: {n} ⭐\n\n"
                             f"👉 Переведи игроку {n} звёзд и нажми «Отправил».",
                             parse_mode="HTML", reply_markup=markup)
        elif req.get("type") == "buy":
            gift = esc(req.get("gift", "?"))
            coins = req.get("n", 0)
            markup.add(InlineKeyboardButton("✅ Уведомление получено", callback_data=f"buy_ok_{uid}"))
            bot.send_message(ADMIN_ID,
                             f"🛒🛒🛒 ПОКУПКА ПОДАРКА!\n\nИгрок: {name}\nID: <code>{uid}</code>\n"
                             f"Подарок: {gift}\nСписано: {coins} 🌙\n\n"
                             f"👉 Отправь подарок игроку в Telegram и нажми «Уведомление получено».",
                             parse_mode="HTML", reply_markup=markup)
        else:
            gift = esc(req.get("gift", "?"))
            stars = req.get("stars", 0)
            markup.add(
                InlineKeyboardButton("🎁 Подарить автоматически", callback_data=f"gft_auto_{uid}"),
                InlineKeyboardButton("✅ Отправил", callback_data=f"gft_ok_{uid}"),
                InlineKeyboardButton("❌ Отклонить", callback_data=f"gft_no_{uid}"))
            bot.send_message(ADMIN_ID,
                             f"🔔🔔🔔 ЗАЯВКА НА ВЫВОД ПОДАРКА!\n\nИгрок: {name}\nID: <code>{uid}</code>\nПодарок: {gift} ({stars} ⭐)\n\n"
                             f"👉 Жми «Подарить автоматически», чтобы бот сам выдал подарок.",
                             parse_mode="HTML", reply_markup=markup)
    except Exception as e:
        print("notify_admin_request error:", e)


@bot.message_handler(commands=['data'])
def cmd_data(message):
    if message.from_user.id != ADMIN_ID:
        return
    now = time.time()
    online = sum(1 for p in PLAYERS.values() if now - float(p.get("ts", 0) or 0) < ONLINE_SEC)
    named = sum(1 for p in PLAYERS.values() if p.get("username"))
    wagering = sum(1 for p in PLAYERS.values() if int(p.get("wager", 0) or 0) > 0)
    txt = (f"📊 <b>Данные сервера</b>\n\n"
           f"Игроков всего: <b>{len(PLAYERS)}</b>\n"
           f"С юзернеймом: <b>{named}</b>\n"
           f"Онлайн (посл. {ONLINE_SEC // 60} мин): <b>{online}</b>\n"
           f"Заявок на вывод: <b>{len(REQUESTS)}</b>\n"
           f"Лотов на обмене: <b>{len(MARKET)}</b>\n"
           f"Кланов: <b>{len(CLANS)}</b>\n"
           f"Активных раундов мин: <b>{len(MINES_GAMES)}</b>\n"
           f"Играют бонус (отыгрыш): <b>{wagering}</b>\n"
           f"Сезон: <b>{SEASON.get('num', '—')}</b>")
    bot.send_message(message.chat.id, txt, parse_mode="HTML")


@bot.message_handler(commands=['promocode'])
def cmd_promocode(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) >= 3 and parts[1].lower() == "del":
        code = parts[2].upper()
        with LOCK:
            if code in PROMOS:
                PROMOS.pop(code, None)
                save_json(PROMOS_FILE, PROMOS)
                bot.send_message(message.chat.id, f"🗑 Промокод «{code}» удалён — больше не работает")
            else:
                bot.send_message(message.chat.id, f"Промокода «{code}» нет")
        return
    if len(parts) < 2:
        lines = []
        for c, p in PROMOS.items():
            left = max(0, int(p.get("uses", 0)) - len(p.get("used", []) or []))
            lines.append(f"«{c}» — {p.get('reward', 0)} 🌙, осталось {left}/{p.get('uses', 0)}")
        txt = "🎟 Промокоды:\n" + ("\n".join(lines) if lines else "пока нет")
        bot.send_message(message.chat.id, txt)
        return
    code = parts[1].upper()
    try:
        uses = int(parts[2]) if len(parts) > 2 else 10
    except Exception:
        uses = 10
    try:
        reward = int(parts[3]) if len(parts) > 3 else 500
    except Exception:
        reward = 500
    with LOCK:
        PROMOS[code] = {"uses": uses, "used": [], "reward": reward}
        save_json(PROMOS_FILE, PROMOS)
    bot.send_message(message.chat.id, f"✅ Промокод «{code}» создан: {uses} активаций по {reward} 🌙 (бонус с отыгрышем x{WAGER_MULT})")


@bot.message_handler(content_types=['successful_payment'])
def got_payment(message):
    payload = message.successful_payment.invoice_payload
    amount = message.successful_payment.total_amount
    uid = str(message.from_user.id)
    name = display_name(message.from_user)

    if payload.startswith("pay_"):
        item_id = payload.split('_', 1)[1]
        if item_id.startswith("boost"):
            days = {"boost1": 1, "boost2": 2, "boost3": 5}.get(item_id, 1)
            grant_or_create(uid, "boost", days)
            text = "✅ Оплата прошла: буст x3!\nОткрой игру — буст активируется автоматически:"
        elif item_id == "pass":
            grant_or_create(uid, "pass", 1)
            text = "✅ Оплата прошла: Пропуск активирован!\nОткрой игру — он включится автоматически:"
        else:
            text = "✅ Оплата прошла!\nОткрой игру:"
        notify_admin(f"💰 ПОКУПКА! Игрок {esc(name)} купил {esc(item_id)}.")
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🎮 Открыть игру",
                                        url=f"https://t.me/{BOT_USERNAME}/{APP_SHORT_NAME}?startapp=menu"))
        bot.send_message(message.chat.id, text, reply_markup=markup)
        return

    grant_or_create(uid, "stars", amount)
    notify_admin(f"💰 ПОПОЛНЕНИЕ! Игрок {esc(name)} купил {amount} звёзд — начислено на сервере.")
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🎮 Открыть игру",
                                    url=f"https://t.me/{BOT_USERNAME}/{APP_SHORT_NAME}?startapp=menu"))
    bot.send_message(message.chat.id,
                     f"✅ Оплата прошла! {amount} ⭐ уже зачислены.\n"
                     "Открой игру — звёзды будут на месте (перезайди, если она уже открыта):",
                     reply_markup=markup)


@bot.callback_query_handler(func=lambda c: c.data.startswith(("wd_ok_", "wd_no_", "gft_ok_", "gft_no_", "gft_auto_", "buy_ok_")))
def cb_requests(c):
    try:
        d = c.data
        if d.startswith("buy_ok_"):
            parts = d.split("_")
            uid = parts[2]
            with LOCK:
                rids = [r["id"] for r in REQUESTS if r.get("uid") == uid and r.get("type") == "buy"]
            for rid in rids:
                remove_request(rid)
            try:
                bot.edit_message_text("🛒 Отмечено: уведомление о покупке получено.", c.message.chat.id, c.message.message_id)
            except Exception:
                pass
            bot.answer_callback_query(c.id)
            return
        if d.startswith("gft_auto_"):
            parts = d.split("_")
            uid = parts[2]
            with LOCK:
                rids = [r["id"] for r in REQUESTS if r.get("uid") == uid and r.get("type") == "gift"]
            for rid in rids:
                req = next((r for r in REQUESTS if r.get("id") == rid), None)
                if req:
                    gid = req.get("id_gift") or req.get("gid")
                    if gid:
                        grant_to(uid, "gift", gid)
                    try:
                        bot.send_message(int(uid), "🎁 Подарок отправлен тебе!\nОт @MishkaRunGame_bot ❤️")
                    except Exception:
                        pass
                    remove_request(rid)
            try:
                bot.edit_message_text("🎁 Подарок выдан автоматически.", c.message.chat.id, c.message.message_id)
            except Exception:
                pass
            bot.answer_callback_query(c.id)
            return
        if d.startswith("wd_ok_") or d.startswith("wd_no_"):
            parts = d.split("_")
            uid, n = parts[2], int(parts[3])
            rid = None
            with LOCK:
                for r in REQUESTS:
                    if r.get("uid") == uid and r.get("type") == "stars" and int(r.get("n", 0)) == n:
                        rid = r["id"]
                        break
            if d.startswith("wd_ok_"):
                if rid:
                    remove_request(rid)
                try:
                    bot.send_message(int(uid), f"✅ Админ перевёл тебе {n} ⭐! Проверь баланс Telegram.")
                except Exception:
                    pass
                try:
                    bot.edit_message_text("✅ Отмечено: звёзды переведены.", c.message.chat.id, c.message.message_id)
                except Exception:
                    pass
            else:
                if rid:
                    remove_request(rid)
                try:
                    bot.send_message(int(uid), "❌ Твоя заявка на вывод отклонена админом.")
                except Exception:
                    pass
                try:
                    bot.edit_message_text("❌ Заявка отклонена.", c.message.chat.id, c.message.message_id)
                except Exception:
                    pass
        else:
            parts = d.split("_")
            uid = parts[2]
            with LOCK:
                rids = [r["id"] for r in REQUESTS if r.get("uid") == uid and r.get("type") not in ("stars", "buy")]
            for rid in rids:
                remove_request(rid)
            if d.startswith("gft_ok_"):
                try:
                    bot.send_message(int(uid), "✅ Подарок отправлен! Проверь свои подарки в Telegram.")
                except Exception:
                    pass
                try:
                    bot.edit_message_text("✅ Отмечено: подарок выдан.", c.message.chat.id, c.message.message_id)
                except Exception:
                    pass
            else:
                try:
                    bot.send_message(int(uid), "❌ Твоя заявка на вывод отклонена админом.")
                except Exception:
                    pass
                try:
                    bot.edit_message_text("❌ Заявка отклонена.", c.message.chat.id, c.message.message_id)
                except Exception:
                    pass
        bot.answer_callback_query(c.id)
    except Exception as e:
        print("callback error:", e)
        try:
            bot.answer_callback_query(c.id)
        except Exception:
            pass


def grant_to(uid, kind, n):
    with LOCK:
        p = PLAYERS.get(uid)
        if not p:
            return False
        if kind == "coins":
            p["delta"] = int(p.get("delta", 0) or 0) + n
        elif kind == "stars":
            p["sdelta"] = int(p.get("sdelta", 0) or 0) + n
        elif kind == "wager":
            p["wager"] = int(p.get("wager", 0) or 0) + n
            p["wagerLeft"] = int(p.get("wagerLeft", 0) or 0) + n * WAGER_MULT
        elif kind == "skin":
            if n not in (p.get("skins") or []):
                p.setdefault("skins", []).append(n)
        elif kind == "gift":
            if n not in (p.get("inv") or []):
                p.setdefault("inv", []).append(n)
        save_players()
        return True


def duel_join(uid, stake):
    with LOCK:
        if any(q["uid"] == uid for q in QUEUE):
            return {"ok": True}
        for q in list(QUEUE):
            if q["stake"] == stake and q["uid"] != uid:
                QUEUE.remove(q)
                pa = PLAYERS.get(q["uid"])
                pb = PLAYERS.get(uid)
                if not pa or not pb:
                    QUEUE.append(q)
                    return {"ok": True}
                pa["sdelta"] = int(pa.get("sdelta", 0) or 0) - stake
                pb["sdelta"] = int(pb.get("sdelta", 0) or 0) - stake
                save_players()
                rnd = cr_mult_of(int(time.time() * 1000) % 100000)
                DUELS[q["uid"]] = {"stake": stake, "mate": uid, "created": time.time(), "round": rnd}
                DUELS[uid] = {"stake": stake, "mate": q["uid"], "created": time.time(), "round": rnd}
                notify_admin(f"⚔️ ДУЭЛЬ! {pa.get('name')} vs {pb.get('name')} на {stake} ⭐ (раунд #{rnd})")
                return {"ok": True}
        QUEUE.append({"uid": uid, "stake": stake, "created": time.time()})
        return {"ok": True}


def duel_status(uid):
    now = time.time()
    with LOCK:
        res = RESULTS.pop(uid, None)
        d = DUELS.get(uid)
        if d and now - d["created"] > DUEL_TIMEOUT:
            mate = d["mate"]

            def roll(x):
                h = hmac.new(str(x).encode(), str(d["created"]).encode(), hashlib.sha256).hexdigest()
                return int(h[:8], 16)

            r1, r2 = roll(uid), roll(mate)
            if r1 == r2:
                RESULTS[uid] = {"win": None, "payout": d["stake"]}
                if mate in DUELS:
                    RESULTS[mate] = {"win": None, "payout": d["stake"]}
                    grant_to(mate, "stars", d["stake"])
                grant_to(uid, "stars", d["stake"])
            else:
                winner = uid if r1 > r2 else mate
                loser = mate if r1 > r2 else uid
                payout = d["stake"] * 2
                grant_to(winner, "stars", payout)
                RESULTS[winner] = {"win": True, "payout": payout}
                RESULTS[loser] = {"win": False, "payout": 0}
                notify_admin(f"⚔️ Дуэль завершена: победил {PLAYERS.get(winner, {}).get('name')} (+{payout} ⭐)")
            DUELS.pop(uid, None)
            DUELS.pop(mate, None)
            save_players()
            d = None
            res = RESULTS.pop(uid, None)
        if d:
            return {"ok": True, "duel": {"stake": d["stake"]}, "result": None}
        if res:
            return {"ok": True, "duel": None, "result": res}
        return {"ok": True, "duel": None, "result": None}


def duel_cancel(uid):
    with LOCK:
        DUELS.pop(uid, None)
        QUEUE[:] = [q for q in QUEUE if q["uid"] != uid]


class ApiHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _reply(self, code, body, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def do_OPTIONS(self):
        self._reply(204, b"")

    def do_GET(self):
        try:
            if self.path.startswith("/api/leaderboard"):
                ensure_season()
                now = time.time()
                with LOCK:
                    players = [dict(p) for p in PLAYERS.values()]
                online = sum(1 for p in players if now - p.get("ts", 0) < ONLINE_SEC)
                named = [p for p in players if p.get("username")]
                named.sort(key=lambda p: p.get("best", 0), reverse=True)
                top = [{"id": p["id"], "name": "@" + p["username"], "best": p.get("best", 0),
                        "wallet": p.get("wallet", 0),
                        "avatar": p.get("avatar") or "snow",
                        "online": (now - p.get("ts", 0)) < ONLINE_SEC} for p in named[:50]]
                self._reply(200, json.dumps({"ok": True, "online": online, "total": len(players),
                                             "top": top}, ensure_ascii=False).encode("utf-8"))
            elif self.path.startswith("/api/season"):
                ensure_season()
                with LOCK:
                    ranked = sorted([(uid, p) for uid, p in PLAYERS.items()
                                     if p.get("username") and p.get("seasonNum") == week_num()],
                                    key=lambda kv: int(kv[1].get("seasonPts", 0) or 0), reverse=True)[:20]
                    top = [{"id": uid, "name": "@" + p["username"],
                            "avatar": p.get("avatar") or "snow",
                            "pts": int(p.get("seasonPts", 0) or 0)}
                           for uid, p in ranked if int(p.get("seasonPts", 0) or 0) > 0]
                secs_left = 7 * 86400 - (time.gmtime().tm_wday * 86400 + time.gmtime().tm_hour * 3600 +
                                         time.gmtime().tm_min * 60 + time.gmtime().tm_sec)
                secs_left = max(0, secs_left)
                days = secs_left // 86400
                hours = (secs_left % 86400) // 3600
                self._reply(200, json.dumps({"ok": True, "num": week_num(), "top": top,
                                             "endsIn": f"{days}д {hours}ч"}, ensure_ascii=False).encode("utf-8"))
            elif self.path.startswith("/api/clans"):
                ensure_season()
                with LOCK:
                    players = dict(PLAYERS)
                lst = []
                for name, cl in CLANS.items():
                    members = [m for m in cl.get("members", []) if m in players]
                    power = sum(int(players[m].get("best", 0) or 0) for m in members)
                    lst.append({"name": name, "members": len(members), "power": power})
                lst.sort(key=lambda x: x["power"], reverse=True)
                self._reply(200, json.dumps({"ok": True, "clans": lst[:20]}, ensure_ascii=False).encode("utf-8"))
            elif self.path.startswith("/api/market"):
                with LOCK:
                    lst = list(MARKET)
                self._reply(200, json.dumps({"ok": True, "list": lst[-40:]}, ensure_ascii=False).encode("utf-8"))
            elif self.path.startswith("/api/requests"):
                with LOCK:
                    lst = list(REQUESTS)
                self._reply(200, json.dumps({"ok": True, "list": lst}, ensure_ascii=False).encode("utf-8"))
            else:
                self._reply(404, b'{"ok": false}')
        except Exception as e:
            print("GET error:", e)
            self._reply(500, b'{"ok": false}')

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0) or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                data = json.loads(raw)
            except Exception:
                data = {}

            if self.path.startswith("/api/requests/done"):
                rid = data.get("id")
                cancel = bool(data.get("cancel"))
                mode = data.get("mode") or ""
                req = None
                with LOCK:
                    req = next((r for r in REQUESTS if r.get("id") == rid), None)
                uid = str(req.get("uid") or "") if req else ""
                if req and mode == "auto" and req.get("type") != "stars":
                    gid = req.get("id_gift") or req.get("gid")
                    if gid:
                        grant_to(uid, "gift", gid)
                    try:
                        bot.send_message(int(uid), "🎁 Подарок отправлен тебе!\nОт @MishkaRunGame_bot ❤️")
                    except Exception:
                        pass
                    remove_request(rid)
                    notify_admin(f"🎁 Автоподарок выдан: {esc(req.get('name'))} — {esc(gid or '?')}")
                    self._reply(200, b'{"ok": true}')
                    return
                if req and cancel:
                    uid = str(req.get("uid") or "")
                    remove_request(rid)
                    if req.get("type") == "buy":
                        grant_to(uid, "coins", int(req.get("n", 0) or 0))
                        try:
                            bot.send_message(int(uid), f"❌ Админ отклонил заявку — {req.get('n', 0)} 🌙 возвращены. Открой игру заново.")
                        except Exception:
                            pass
                    elif req.get("type") == "gift":
                        gid = req.get("id_gift") or req.get("gid")
                        if gid:
                            grant_to(uid, "gift", gid)
                        try:
                            bot.send_message(int(uid), "❌ Админ отклонил заявку — подарок вернулся в инвентарь. Открой игру заново.")
                        except Exception:
                            pass
                    elif req.get("type") == "stars":
                        try:
                            bot.send_message(int(uid), "❌ Твоя заявка на вывод отклонена админом.")
                        except Exception:
                            pass
                    notify_admin(f"❌ Заявка отклонена в приложении (игрок {esc(req.get('name'))})")
                elif req:
                    remove_request(rid)
                    uid = str(req.get("uid") or "")
                    if req.get("type") == "buy":
                        try:
                            bot.send_message(int(uid), "✅ Подарок отправлен админом! Проверь чат с ботом.")
                        except Exception:
                            pass
                    elif req.get("type") == "gift":
                        try:
                            bot.send_message(int(uid), "✅ Подарок отправлен админом! Проверь чат с ботом.")
                        except Exception:
                            pass
                self._reply(200, b'{"ok": true}')

            elif self.path.startswith("/api/sync"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                uname = (user.get("username") or "").lstrip("@")
                if uname:
                    with LOCK:
                        p = PLAYERS.get(uid)
                        if p and p.get("username") != uname:
                            p["username"] = uname
                            save_players()
                        changed = False
                        for r in REQUESTS:
                            if r.get("uid") == uid and r.get("username") != uname:
                                r["username"] = uname
                                changed = True
                        if changed:
                            save_json(REQUESTS_FILE, REQUESTS)
                for r in (data.get("requests") or []):
                    if isinstance(r, dict) and str(r.get("uid") or "") == uid and r.get("id"):
                        add_request(r)
                rec = merge_user(user, data)
                if not rec:
                    self._reply(400, b'{"ok": false, "error": "bad user"}')
                    return
                lvl = player_level(rec)
                now = time.time()
                with LOCK:
                    online = sum(1 for p in PLAYERS.values()
                                 if now - float(p.get("ts", 0) or 0) < ONLINE_SEC)
                mg = MINES_GAMES.get(uid)
                mines_active = None
                if mg:
                    mines_active = {"id": uid, "mines": mg["mines"], "bet": mg["bet"],
                                    "picked": mg["picked"], "hash": mg["hash"]}
                payload = {"ok": True,
                           "you": {"id": rec["id"], "name": rec["name"], "wallet": rec["wallet"],
                                   "wager": int(rec.get("wager", 0) or 0),
                                   "wagerLeft": int(rec.get("wagerLeft", 0) or 0),
                                   "stars": rec["stars"], "best": rec["best"], "inv": rec.get("inv", []),
                                   "skins": rec.get("skins", []), "currentSkin": rec.get("currentSkin"),
                                   "avatar": rec.get("avatar") or "snow",
                                   "boostUntil": rec.get("boostUntil", 0), "level": lvl,
                                   "seasonPts": rec.get("seasonPts", 0)},
                           "minesActive": mines_active,
                           "clanName": rec.get("clan"),
                           "grant": [],
                           "online": online, "total": len(PLAYERS),
                           "week": SEASON.get("num", "")}
                self._reply(200, json.dumps(payload, ensure_ascii=False).encode("utf-8"))

            elif self.path.startswith("/api/promo"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                code = str(data.get("code", "")).strip().upper()
                reward = 0
                err = None
                if not code:
                    err = "nocode"
                else:
                    with LOCK:
                        pr = PROMOS.get(code)
                        if not pr:
                            err = "nocode"
                        else:
                            used = pr.setdefault("used", [])
                            if uid in used:
                                err = "used"
                            elif len(used) >= int(pr.get("uses", 0)):
                                err = "max"
                            else:
                                used.append(uid)
                                save_json(PROMOS_FILE, PROMOS)
                                reward = int(pr.get("reward", 0))
                if err:
                    self._reply(200, json.dumps({"ok": False, "error": err}).encode("utf-8"))
                    return
                grant_to(uid, "wager", reward)
                try:
                    bot.send_message(int(uid), f"🎟 Промокод {code} активирован! +{reward} 🌙 бонусом (отыграй x{WAGER_MULT} — ставь в краше или минах).")
                except Exception:
                    pass
                notify_admin(f"🎟 Промокод {code}: {esc(display_name(user))} (@{(user.get('username') or '').lstrip('@')}, ID {uid}) → +{reward} 🌙 бонусом")
                self._reply(200, json.dumps({"ok": True, "reward": reward}).encode("utf-8"))

            elif self.path.startswith("/api/buygift"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                gid = str(data.get("gift") or "")
                g = GIFT_CATALOG.get(gid)
                if not g:
                    self._reply(200, b'{"ok": false, "error": "nogift"}')
                    return
                price = int(g["coins"])
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if int(me.get("wallet", 0) or 0) < price:
                        if int(me.get("wager", 0) or 0) > 0:
                            self._reply(200, b'{"ok": false, "error": "wageronly"}')
                        else:
                            self._reply(200, b'{"ok": false, "error": "wallet"}')
                        return
                    me["wallet"] = int(me.get("wallet", 0) or 0) - price
                    if gid not in (me.get("inv") or []):
                        me.setdefault("inv", []).append(gid)
                    me["ts"] = time.time()
                    save_players()
                    wallet = me["wallet"]
                self._reply(200, json.dumps({"ok": True, "wallet": wallet}).encode("utf-8"))

            elif self.path.startswith("/api/request"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                req = data.get("req") or {}
                req["uid"] = str(user.get("id", "")) or str(req.get("uid", ""))
                req["username"] = (user.get("username") or "").lstrip("@")
                req["name"] = display_name(user)
                if req.get("type") == "gift" and req.get("id"):
                    req["id_gift"] = req.get("id")
                rid = add_request(req)
                if rid:
                    notify_admin_request(req)
                self._reply(200, json.dumps({"ok": True, "id": rid}, ensure_ascii=False).encode("utf-8"))

            elif self.path.startswith("/api/mines/start"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    mines = int(data.get("mines") or 0)
                    bet = int(data.get("bet") or 0)
                except Exception:
                    mines, bet = 0, 0
                if not (MINES_MIN <= mines <= MINES_MAX):
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                if bet < MINES_BET_MIN or bet > MINES_BET_MAX:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    stale = MINES_GAMES.get(uid)
                    if stale and time.time() - stale.get("created", 0) > 900:
                        me["wallet"] = int(me.get("wallet", 0) or 0) + int(stale.get("bet", 0) or 0)
                        MINES_GAMES.pop(uid, None)
                        save_players()
                    if uid in MINES_GAMES:
                        self._reply(200, b'{"ok": false, "error": "busy"}')
                        return
                    wr = int(me.get("wager", 0) or 0)
                    wl = int(me.get("wallet", 0) or 0)
                    if wr + wl < bet:
                        self._reply(200, b'{"ok": false, "error": "wallet"}')
                        return
                    from_w = min(wr, bet)
                    me["wager"] = wr - from_w
                    me["wallet"] = wl - (bet - from_w)
                    me["wagerLeft"] = max(0, int(me.get("wagerLeft", 0) or 0) - bet)
                    if me["wagerLeft"] <= 0 and int(me.get("wager", 0) or 0) > 0:
                        me["wallet"] = int(me.get("wallet", 0) or 0) + int(me["wager"])
                        me["wager"] = 0
                    me["ts"] = time.time()
                    save_players()
                    wallet = me["wallet"]
                seed = f"{uid}:{int(time.time() * 1000)}:{os.urandom(8).hex()}"
                ghash = hashlib.sha256(seed.encode()).hexdigest()
                MINES_GAMES[uid] = {"mines": mines, "bet": bet, "seed": seed,
                                    "hash": ghash, "picked": [], "created": time.time()}
                self._reply(200, json.dumps({"ok": True, "wallet": wallet,
                                             "game": {"id": uid, "mines": mines, "bet": bet,
                                                      "hash": ghash}}).encode("utf-8"))

            elif self.path.startswith("/api/mines/pick"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    cell = int(data.get("cell", -1))
                except Exception:
                    cell = -1
                with LOCK:
                    g = MINES_GAMES.get(uid)
                    if not g:
                        self._reply(200, b'{"ok": false, "error": "nogame"}')
                        return
                    if cell < 0 or cell >= MINES_CELL or cell in g["picked"]:
                        self._reply(200, b'{"ok": false, "error": "bad"}')
                        return
                    mines = mn_positions(g["seed"], g["mines"])
                    me = PLAYERS.get(uid)
                    if me:
                        me["ts"] = time.time()
                        save_players()
                    if cell in mines:
                        seed = g["seed"]
                        ghash = g["hash"]
                        mmines, mbet = g["mines"], g["bet"]
                        MINES_GAMES.pop(uid, None)
                        self._reply(200, json.dumps({"ok": True, "boom": True,
                                                     "seed": seed, "hash": ghash,
                                                     "minesN": mmines, "bet": mbet}).encode("utf-8"))
                        return
                    g["picked"].append(cell)
                    mult = mn_mult_of(g["mines"], len(g["picked"]))
                    self._reply(200, json.dumps({"ok": True, "mult": mult}).encode("utf-8"))
                    return

            elif self.path.startswith("/api/mines/cashout"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    g = MINES_GAMES.get(uid)
                    if not g:
                        self._reply(200, b'{"ok": false, "error": "nogame"}')
                        return
                    if not g["picked"]:
                        self._reply(200, b'{"ok": false, "error": "nopick"}')
                        return
                    mult = mn_mult_of(g["mines"], len(g["picked"]))
                    win = int(g["bet"] * mult)
                    pos = mn_positions(g["seed"], g["mines"])
                    seed, ghash = g["seed"], g["hash"]
                    me = PLAYERS.get(uid)
                    if not me:
                        MINES_GAMES.pop(uid, None)
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    me["wallet"] = int(me.get("wallet", 0) or 0) + win
                    me["ts"] = time.time()
                    save_players()
                    wallet = me["wallet"]
                    MINES_GAMES.pop(uid, None)
                self._reply(200, json.dumps({"ok": True, "win": win, "mult": mult,
                                             "mines": pos, "seed": seed, "hash": ghash,
                                             "wallet": wallet}).encode("utf-8"))

            elif self.path.startswith("/api/mines/state"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    g = MINES_GAMES.get(uid)
                    if not g:
                        self._reply(200, b'{"ok": false, "game": false}')
                        return
                    out = {"ok": True, "game": {"id": uid, "mines": g["mines"], "bet": g["bet"],
                                                "picked": g["picked"], "hash": g["hash"]}}
                self._reply(200, json.dumps(out).encode("utf-8"))

            elif self.path.startswith("/api/clan"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                action = data.get("action", "")
                name = str(data.get("name", "")).strip()[:16]
                ensure_season()
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if action == "create":
                        if len(name) < 3 or name in CLANS:
                            self._reply(200, b'{"ok": false, "error": "name"}')
                            return
                        if me.get("clan"):
                            old_cl = CLANS.get(me["clan"])
                            if old_cl and uid in old_cl.get("members", []):
                                old_cl["members"].remove(uid)
                                if not old_cl["members"]:
                                    CLANS.pop(me["clan"], None)
                        CLANS[name] = {"owner": uid, "members": [uid], "created": time.time()}
                        me["clan"] = name
                        save_players()
                        save_json(CLANS_FILE, CLANS)
                        self._reply(200, json.dumps({"ok": True, "clanName": name}).encode("utf-8"))
                        return
                    if action == "join":
                        if name not in CLANS:
                            self._reply(200, b'{"ok": false, "error": "noclan"}')
                            return
                        if len(CLANS[name].get("members", [])) >= 50:
                            self._reply(200, b'{"ok": false, "error": "full"}')
                            return
                        if me.get("clan") and me["clan"] in CLANS and uid in CLANS[me["clan"]].get("members", []):
                            CLANS[me["clan"]]["members"].remove(uid)
                        if uid not in CLANS[name]["members"]:
                            CLANS[name]["members"].append(uid)
                        me["clan"] = name
                        save_players()
                        save_json(CLANS_FILE, CLANS)
                        self._reply(200, json.dumps({"ok": True, "clanName": name}).encode("utf-8"))
                        return
                    if action == "leave":
                        if me.get("clan") and me["clan"] in CLANS:
                            cl = CLANS[me["clan"]]
                            if uid in cl.get("members", []):
                                cl["members"].remove(uid)
                            if not cl.get("members"):
                                CLANS.pop(me["clan"], None)
                                save_json(CLANS_FILE, CLANS)
                        me["clan"] = None
                        save_players()
                        self._reply(200, b'{"ok": true}')
                        return
                self._reply(200, b'{"ok": false}')

            elif self.path.startswith("/api/duel"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                action = data.get("action", "")
                if action == "join":
                    ensure_season()
                    stake = int(data.get("stake") or 0)
                    if stake not in (10, 25, 50):
                        self._reply(200, b'{"ok": false, "error": "stake"}')
                        return
                    with LOCK:
                        me = PLAYERS.get(uid)
                        if not me or (me.get("stars", 0) + me.get("sdelta", 0)) < stake:
                            self._reply(200, b'{"ok": false, "error": "stars"}')
                            return
                    out = duel_join(uid, stake)
                    self._reply(200, json.dumps(out).encode("utf-8"))
                    return
                if action == "cancel":
                    duel_cancel(uid)
                    self._reply(200, b'{"ok": true}')
                    return
                self._reply(200, json.dumps(duel_status(uid)).encode("utf-8"))

            elif self.path.startswith("/api/market"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                action = data.get("action", "")
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if action == "add":
                        sid = str(data.get("sid") or "")[:24]
                        price = int(data.get("price") or 0)
                        if not sid or price < 100:
                            self._reply(200, b'{"ok": false, "error": "bad"}')
                            return
                        if sid not in (me.get("skins") or []):
                            self._reply(200, b'{"ok": false, "error": "noskin"}')
                            return
                        me["skins"] = [s for s in me["skins"] if s != sid]
                        save_players()
                        MARKET.append({"id": f"{uid}_{int(time.time()*1000)}", "seller": uid,
                                       "sellerName": display_name(me), "sid": sid, "price": price,
                                       "created": int(time.time()*1000)})
                        save_json(MARKET_FILE, MARKET)
                        self._reply(200, b'{"ok": true}')
                        return
                    if action == "buy":
                        lot_id = str(data.get("lot") or data.get("id") or "")
                        lot = next((m for m in MARKET if m.get("id") == lot_id), None)
                        if not lot:
                            self._reply(200, b'{"ok": false, "error": "nolot"}')
                            return
                        price = int(lot.get("price", 0) or 0)
                        if int(me.get("wallet", 0) or 0) < price:
                            self._reply(200, b'{"ok": false, "error": "wallet"}')
                            return
                        me["wallet"] = int(me["wallet"]) - price
                        seller = PLAYERS.get(lot.get("seller"))
                        if seller:
                            seller["delta"] = int(seller.get("delta", 0) or 0) + int(price * (1 - MARKET_FEE))
                        sid = lot.get("sid")
                        if sid and sid not in (me.get("skins") or []):
                            me.setdefault("skins", []).append(sid)
                        MARKET[:] = [m for m in MARKET if m.get("id") != lot_id]
                        save_players()
                        save_json(MARKET_FILE, MARKET)
                        self._reply(200, b'{"ok": true}')
                        return
                self._reply(200, b'{"ok": false}')

            elif self.path.startswith("/api/topup"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                try:
                    n = int(data.get("stars") or 0)
                except Exception:
                    n = 0
                if n < TOPUP_MIN or n > TOPUP_MAX:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                try:
                    link = bot.create_invoice_link(
                        provider_token="",
                        title=f"Пополнение {n} ⭐",
                        description=f"{n} звёзд для Mishka App",
                        payload=f"topup_{n}",
                        currency="XTR",
                        prices=[LabeledPrice(label=f"{n} ⭐", amount=n)],
                    )
                    self._reply(200, json.dumps({"ok": True, "invoice": link}).encode("utf-8"))
                except Exception as e:
                    print("topup error:", e)
                    self._reply(200, b'{"ok": false}')

            elif self.path.startswith("/api/giftcoins"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                to = str(data.get("to") or "")
                try:
                    n = int(data.get("n") or 0)
                except Exception:
                    n = 0
                if n < 10 or not to:
                    self._reply(200, b'{"ok": false, "error": "bad"}')
                    return
                with LOCK:
                    if to not in PLAYERS:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                grant_to(to, "coins", n)
                notify_admin(f"🪙 Подарок монет: {display_name(user)} → {PLAYERS.get(to, {}).get('name')}: {n} 🪙")
                self._reply(200, b'{"ok": true}')

            elif self.path.startswith("/api/crash/state"):
                user = validate_init_data(data.get("initData", ""))
                if user:
                    _uid = str(user.get("id", ""))
                    with LOCK:
                        _p = PLAYERS.get(_uid)
                        if _p:
                            _p["ts"] = time.time()
                ms = int(time.time() * 1000)
                cur, _start = cr_anchor(ms)
                with LOCK:
                    for k in [k for k in CRASH_BETS if k < cur]:
                        CRASH_BETS.pop(k, None)
                self._reply(200, json.dumps(cr_state_response(user, ms), ensure_ascii=False).encode("utf-8"))

            elif self.path.startswith("/api/crash/bet"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                ms = int(time.time() * 1000)
                idx, ph, t, left, _prev = cr_phase(ms)
                if ph != "bet":
                    self._reply(200, b'{"ok": false, "error": "closed"}')
                    return
                if left < 300:
                    self._reply(200, b'{"ok": false, "error": "closed"}')
                    return
                try:
                    amt = int(data.get("amount") or 0)
                except Exception:
                    amt = 0
                if amt < CRASH_MIN_AMT or amt > CRASH_MAX_AMT:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                auto = data.get("auto")
                if auto is not None:
                    try:
                        auto = round(max(1.10, min(CRASH_AUTO_MAX, float(auto))), 2)
                    except Exception:
                        auto = None
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    wr = int(me.get("wager", 0) or 0)
                    wl = int(me.get("wallet", 0) or 0)
                    if wr + wl < amt:
                        self._reply(200, b'{"ok": false, "error": "wallet"}')
                        return
                    rd = CRASH_BETS.setdefault(idx, {})
                    if uid in rd:
                        self._reply(200, b'{"ok": false, "error": "already"}')
                        return
                    from_w = min(wr, amt)
                    me["wager"] = wr - from_w
                    me["wallet"] = wl - (amt - from_w)
                    me["wagerLeft"] = max(0, int(me.get("wagerLeft", 0) or 0) - amt)
                    if me["wagerLeft"] <= 0 and int(me.get("wager", 0) or 0) > 0:
                        me["wallet"] = int(me.get("wallet", 0) or 0) + int(me["wager"])
                        me["wager"] = 0
                    rd[uid] = {"name": display_name(user), "amt": amt, "auto": auto, "cash": None}
                    save_players()
                    wallet = me["wallet"]
                self._reply(200, json.dumps({"ok": True, "wallet": wallet}).encode("utf-8"))

            elif self.path.startswith("/api/crash/cashout"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                ms = int(time.time() * 1000)
                idx, ph, t, left, _prev = cr_phase(ms)
                try:
                    ridx = int(data.get("idx") or 0)
                except Exception:
                    ridx = idx
                if ph != "fly" or ridx != idx:
                    self._reply(200, b'{"ok": false, "error": "closed"}')
                    return
                m = cr_mult_at(ms)
                auto = data.get("auto")
                if auto is not None:
                    try:
                        auto = round(max(1.10, min(CRASH_AUTO_MAX, float(auto))), 2)
                    except Exception:
                        auto = None
                with LOCK:
                    rd = CRASH_BETS.get(idx)
                    b = rd.get(uid) if rd else None
                    me = PLAYERS.get(uid)
                    if not b or b.get("cash") is not None or not me:
                        self._reply(200, b'{"ok": false, "error": "nobet"}')
                        return
                    if auto is not None:
                        mx = round(min(auto, m), 2)
                    else:
                        mx = m
                    win = int(b["amt"] * mx)
                    me["wallet"] = int(me.get("wallet", 0) or 0) + win
                    me["ts"] = time.time()
                    b["cash"] = mx
                    save_players()
                    wallet = me["wallet"]
                self._reply(200, json.dumps({"ok": True, "win": win, "mult": mx,
                                             "wallet": wallet}).encode("utf-8"))

            else:
                self._reply(404, b'{"ok": false}')
        except Exception as e:
            print("POST error:", e)
            traceback.print_exc()
            try:
                self._reply(500, b'{"ok": false}')
            except Exception:
                pass

    def log_message(self, *args):
        pass


def run_api():
    ports = []
    try:
        env_port = int(os.environ.get("PORT", 0) or 0)
        if env_port:
            ports.append(env_port)
    except Exception:
        pass
    ports += [8080, 5000, 80]
    for port in ports:
        try:
            ThreadingHTTPServer(("0.0.0.0", port), ApiHandler).serve_forever()
        except Exception as e:
            print("API port", port, "failed:", e)


@bot.message_handler(commands=['start'])
def cmd_start(message):
    ensure_season()
    uid = str(message.from_user.id)
    uname = (message.from_user.username or "").lstrip("@")
    with LOCK:
        p = PLAYERS.get(uid)
        if p is not None and uname and p.get("username") != uname:
            p["username"] = uname
            save_players()
        changed = False
        for r in REQUESTS:
            if r.get("uid") == uid and uname and r.get("username") != uname:
                r["username"] = uname
                changed = True
        if changed:
            save_json(REQUESTS_FILE, REQUESTS)
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🎮 Открыть игру",
                                    url=f"https://t.me/{BOT_USERNAME}/{APP_SHORT_NAME}"))
    bot.send_message(message.chat.id,
                     "Привет! Играй в игру по кнопке ниже 👇\nДля пополнения нажми ⭐ в самой игре",
                     reply_markup=markup)


def run_bot():
    bot.infinity_polling(timeout=25, long_polling_timeout=25)


if __name__ == "__main__":
    load_all()
    ensure_season()
    threading.Thread(target=crash_auto_loop, daemon=True).start()
    threading.Thread(target=run_api, daemon=True).start()
    run_bot()

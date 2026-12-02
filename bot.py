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
import requests as httpx
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl
from telebot.types import LabeledPrice, InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = "9174710090:AAGUpxtS6_rXC1KQrerj_nskTWtqh068nzE"  # старый светился в чате — лучше выпустить новый через /revoke
ADMIN_ID = 8834515141
APP_SHORT_NAME = "app"
BOT_USERNAME = "MishkaRunGame_bot"
GIFT_TEXT = "От @MishkaRunGame_bot ❤️"

TOPUP_MIN = 10
TOPUP_MAX = 200
ONLINE_SEC = 180

AVATAR_IDS = ["snow", "star", "bear", "gift", "rocket", "crown", "fire", "gem", "santa", "tree"]

# ---------- ПУНКТ 2: краш x1.01–x10.00, честные шансы ----------
CRASH_EPOCH = 1767225600000
CRASH_BET_MS = 10000
CRASH_GROWTH = 0.06
CRASH_MINX = 1.01
CRASH_MAXX = 10.00          # было 4.1 — теперь x10
CRASH_EDGE = 0.04           # честная математика: P(икс >= X) = 0.96 / X
CRASH_MIN_AMT = 10
CRASH_MAX_AMT = 5000
CRASH_BETS = {}

# ---------- ПУНКТ 3: мины, кап иксов = мины × 10 ----------
MINES_CELL = 49
MINES_MIN = 1
MINES_MAX = 48
MINES_BET_MIN = 10
MINES_BET_MAX = 5000
MINES_TIMEOUT = 900
MINES_GAMES = {}

GIFT_CATALOG = {
    "tg15": {"name": "Мишка", "coins": 3000},
    "tg25": {"name": "Подарочек", "coins": 5000},
}

# ---------- ПУНКТ 9: ID Telegram-подарков для авто-выдачи ----------
GIFTIDS_FILE = "/data/giftids.json"
GIFT_IDS = {}

PLAYERS_FILE = "/data/players.json"
REQUESTS_FILE = "/data/requests.json"
PROMOS_FILE = "/data/promos.json"

PLAYERS = {}
REQUESTS = []
PROMOS = {}
LOCK = threading.Lock()

bot = telebot.TeleBot(BOT_TOKEN)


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
    global PLAYERS, REQUESTS, PROMOS, GIFT_IDS
    PLAYERS = load_json(PLAYERS_FILE, {})
    REQUESTS = load_json(REQUESTS_FILE, [])
    PROMOS = load_json(PROMOS_FILE, {})
    GIFT_IDS = load_json(GIFTIDS_FILE, {})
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
    save_json(PROMOS_FILE, PROMOS)


# ============================================================
#  КРАШ — вся твоя механика сохранена, изменена только формула икса
# ============================================================
def cr_hash(n):
    h = n & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 3266489917) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    return h / 4294967296.0


def cr_mult_of(idx):
    # ПУНКТ 2: честная формула вместо r**3.
    # P(икс >= X) = 0.96 / X: низкие иксы частые, x10 — примерно 1 раз из 10.
    u = cr_hash((idx * 2654435761) % 4294967296)
    u = max(u, 1e-9)
    m = (1.0 - CRASH_EDGE) / u
    return round(max(CRASH_MINX, min(CRASH_MAXX, m)), 2)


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
                mx = round(auto, 2)   # ПУНКТ 2: авто срабатывает ровно на выставленном иксе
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


# ============================================================
#  МИНЫ — твоя логика, изменён кап и выдача при проигрыше
# ============================================================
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
    """Честная лестница 0.99 × произведение шансов.
    ПУНКТ 3: кап = мины × 10 → x10 при 1 мине, x30 при 3, x50 при 5,
    x100 при 10, x150 при 15, x240 при 24, x360 при 36, x480 при 48."""
    if picks <= 0:
        return 1.0
    m = 0.99
    for j in range(picks):
        m *= (MINES_CELL - j) / (MINES_CELL - mines - j)
    m = min(m, float(mines) * 10.0)
    m = max(m, 1.01)
    return math.floor(m * 100) / 100.0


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
            "gifted": old.get("gifted", []) or [],
            "delta": 0, "sdelta": 0, "grants": [],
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
                            "currentSkin": "bear", "avatar": "snow",
                            "gifted": [], "delta": 0, "sdelta": 0, "grants": [], "ts": 0}
            p = PLAYERS[uid]
        if kind == "stars":
            p["sdelta"] = int(p.get("sdelta", 0) or 0) + n
        elif kind == "coins":
            p["delta"] = int(p.get("delta", 0) or 0) + n
        elif kind == "skin":
            if n not in (p.get("skins") or []):
                p.setdefault("skins", []).append(n)
        save_players()
        return True


def grant_to(uid, kind, n):
    with LOCK:
        p = PLAYERS.get(uid)
        if not p:
            return False
        if kind == "coins":
            p["delta"] = int(p.get("delta", 0) or 0) + n
        elif kind == "stars":
            p["sdelta"] = int(p.get("sdelta", 0) or 0) + n
        elif kind == "skin":
            if n not in (p.get("skins") or []):
                p.setdefault("skins", []).append(n)
        elif kind == "gift":
            if n not in (p.get("inv") or []):
                p.setdefault("inv", []).append(n)
        save_players()
        return True


def notify_admin(text):
    try:
        bot.send_message(ADMIN_ID, text, parse_mode="HTML")
    except Exception:
        pass


def tg_send_gift(uid, gift_id, text):
    """ПУНКТ 9: отправка Telegram-подарка через sendGift — виден в профиле игрока."""
    try:
        r = httpx.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendGift",
                       json={"user_id": int(uid), "gift_id": gift_id, "text": text},
                       timeout=20)
        return r.json()
    except Exception:
        return None


def do_autogift(req):
    gid = req.get("id_gift") or req.get("gid") or ""
    gift_id = GIFT_IDS.get(gid)
    if not gift_id:
        return False, "no_id"
    r = tg_send_gift(req.get("uid"), gift_id, GIFT_TEXT)
    if r and r.get("ok"):
        uid = str(req.get("uid") or "")
        remove_request(req.get("id"))
        try:
            bot.send_message(int(uid), f"🎁 Подарок отправлен!\n{GIFT_TEXT}\nПроверь свой профиль Telegram — подарок уже там.")
        except Exception:
            pass
        notify_admin(f"✅ Подарок {esc(req.get('gift'))} автоматически отправлен игроку "
                     f"{esc(req.get('name'))} (ID <code>{uid}</code>).")
        return True, "ok"
    return False, json.dumps(r, ensure_ascii=False)[:300]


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
            # ПУНКТ 7: покупки больше не создают заявок — оставлено для совместимости старых заявок
            gift = esc(req.get("gift", "?"))
            coins = req.get("n", 0)
            markup.add(InlineKeyboardButton("✅ Уведомление получено", callback_data=f"buy_ok_{uid}"))
            bot.send_message(ADMIN_ID,
                             f"🛒 Покупка подарка (старый формат)\nИгрок: {name}\nID: <code>{uid}</code>\n"
                             f"Подарок: {gift}\nСписано: {coins} 🌙",
                             parse_mode="HTML", reply_markup=markup)
        else:
            # ПУНКТ 9: заявка на вывод подарка — только «Подарить автоматически»
            gid = req.get("id_gift") or req.get("gid") or ""
            gname = esc(req.get("gift", "?"))
            markup.add(InlineKeyboardButton("🎁 Подарить автоматически", callback_data=f"autog:{req.get('id')}"))
            if not GIFT_IDS.get(gid):
                markup.add(InlineKeyboardButton("✅ Подарил вручную", callback_data=f"gft_ok_{uid}"))
            bot.send_message(ADMIN_ID,
                             f"🔔 ЗАЯВКА НА ВЫВОД ПОДАРКА!\n\nИгрок: {name}\nID: <code>{uid}</code>\nПодарок: {gname}\n\n"
                             f"👉 Нажми «Подарить автоматически» — подарок улетит игроку сам и появится у него в профиле.",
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
    txt = (f"📊 <b>Данные сервера</b>\n\n"
           f"Игроков всего: <b>{len(PLAYERS)}</b>\n"
           f"С юзернеймом: <b>{named}</b>\n"
           f"Онлайн (посл. {ONLINE_SEC // 60} мин): <b>{online}</b>\n"
           f"Заявок на вывод: <b>{len(REQUESTS)}</b>\n"
           f"Активных раундов мин: <b>{len(MINES_GAMES)}</b>\n"
           f"ID подарков заданы: <b>{', '.join(k for k, v in GIFT_IDS.items() if v) or 'нет'}</b>")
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
    bot.send_message(message.chat.id, f"✅ Промокод «{code}» создан: {uses} активаций по {reward} 🌙")


# ПУНКТ 9: настройка ID подарков для авто-выдачи
@bot.message_handler(commands=['giftid'])
def cmd_giftid(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 3 or parts[1] not in GIFT_CATALOG:
        bot.send_message(message.chat.id,
                         "Формат: /giftid tg15 <ID_подарка>\n"
                         "ID берётся из метода getAvailableGifts (каталог подарков бота).\n"
                         "Доступные ключи: tg15 (Мишка), tg25 (Подарочек)")
        return
    with LOCK:
        GIFT_IDS[parts[1]] = parts[2]
        save_json(GIFTIDS_FILE, GIFT_IDS)
    bot.send_message(message.chat.id, f"✅ ID для {parts[1]} сохранён — кнопка «Подарить автоматически» работает.")


@bot.message_handler(content_types=['successful_payment'])
def got_payment(message):
    sp = message.successful_payment
    payload = sp.invoice_payload
    amount = sp.total_amount
    uid = str(message.from_user.id)
    name = display_name(message.from_user)

    if payload.startswith("pay_"):
        # ПУНКТ 5: буст и пропуск удалены — старые платежи просто фиксируем
        notify_admin(f"💰 Оплата «{esc(payload)}» от {esc(name)} — товар больше не продаётся, свяжись с игроком при необходимости.")
        return

    n = int(amount)
    if sp.currency == "XTR" and payload.startswith("topup_"):
        try:
            n = int(payload.split("_", 1)[1])
        except Exception:
            n = int(amount)
    # ПУНКТ 8: звёзды сразу в очередь начисления — попадут в игру при первом синке
    grant_or_create(uid, "stars", n)
    notify_admin(f"💰 ПОПОЛНЕНИЕ! Игрок {esc(name)} (ID <code>{uid}</code>) купил {n} звёзд — начислены на игровой баланс.")
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🎮 Открыть игру",
                                    url=f"https://t.me/{BOT_USERNAME}/{APP_SHORT_NAME}?startapp=menu"))
    bot.send_message(message.chat.id,
                     f"✅ Оплата прошла! {n} ⭐ уже зачислены.\n"
                     "Открой игру — звёзды будут на месте (перезайди, если она уже открыта):",
                     reply_markup=markup)


@bot.callback_query_handler(func=lambda c: c.data.startswith(("autog:", "wd_ok_", "wd_no_", "gft_ok_", "buy_ok_")))
def cb_requests(c):
    try:
        d = c.data
        if d.startswith("autog:"):
            rid = d.split(":", 1)[1]
            with LOCK:
                req = next((r for r in REQUESTS if r.get("id") == rid), None)
                req_copy = dict(req) if req else None
            if not req_copy:
                bot.answer_callback_query(c.id, "Заявка уже закрыта")
                return
            ok, why = do_autogift(req_copy)
            if ok:
                try:
                    bot.edit_message_text("✅ Подарок отправлен автоматически.", c.message.chat.id, c.message.message_id)
                except Exception:
                    pass
                bot.answer_callback_query(c.id, "✅ Отправлено")
            elif why == "no_id":
                bot.answer_callback_query(c.id, "Сначала задай ID: /giftid tg15 <ID>")
            else:
                bot.answer_callback_query(c.id, "Ошибка sendGift")
                notify_admin(f"❌ Ошибка sendGift: {esc(why)}")
            return
        if d.startswith("buy_ok_"):
            parts = d.split("_")
            uid = parts[2]
            with LOCK:
                rids = [r["id"] for r in REQUESTS if r.get("uid") == uid and r.get("type") == "buy"]
            for rid in rids:
                remove_request(rid)
            try:
                bot.edit_message_text("🛒 Отмечено.", c.message.chat.id, c.message.message_id)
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
            try:
                bot.send_message(int(uid), f"✅ Подарок отправлен!\n{GIFT_TEXT}\nПроверь свой профиль Telegram.")
            except Exception:
                pass
            try:
                bot.edit_message_text("✅ Отмечено: подарок выдан.", c.message.chat.id, c.message.message_id)
            except Exception:
                pass
        bot.answer_callback_query(c.id)
    except Exception as e:
        print("callback error:", e)
        try:
            bot.answer_callback_query(c.id)
        except Exception:
            pass


# ============================================================
#  HTTP API — твои эндпоинты, вырезаны кланы/обмен/дуэли/сезоны
# ============================================================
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
                autogift = bool(data.get("autogift"))
                with LOCK:
                    req = next((r for r in REQUESTS if r.get("id") == rid), None)
                    req_copy = dict(req) if req else None
                if req_copy and autogift:
                    # ПУНКТ 9: «Подарить автоматически» прямо из игры
                    ok, why = do_autogift(req_copy)
                    if ok:
                        self._reply(200, b'{"ok": true, "gifted": true}')
                    elif why == "no_id":
                        self._reply(200, b'{"ok": false, "error": "nogiftid"}')
                    else:
                        self._reply(200, b'{"ok": false, "error": "giftfail"}')
                    return
                if req_copy and cancel:
                    uid = str(req_copy.get("uid") or "")
                    remove_request(rid)
                    if req_copy.get("type") == "gift":
                        gid = req_copy.get("id_gift") or req_copy.get("gid")
                        if gid:
                            grant_to(uid, "gift", gid)
                        try:
                            bot.send_message(int(uid), "❌ Заявка отменена — подарок вернулся в инвентарь. Открой игру заново.")
                        except Exception:
                            pass
                    notify_admin(f"❌ Заявка отклонена в приложении (игрок {esc(req_copy.get('name'))})")
                elif req_copy:
                    remove_request(rid)
                    uid = str(req_copy.get("uid") or "")
                    try:
                        bot.send_message(int(uid), f"✅ Подарок отправлен!\n{GIFT_TEXT}\nПроверь свой профиль Telegram.")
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
                        rid = add_request(r)
                        if rid:
                            # ПУНКТ 7: заявка на вывод → уведомление админу с кнопкой авто-выдачи
                            with LOCK:
                                req_new = next((x for x in REQUESTS if x.get("id") == rid), None)
                                req_new = dict(req_new) if req_new else None
                            if req_new and not req_new.get("notified"):
                                req_new["notified"] = True
                                notify_admin_request(req_new)
                rec = merge_user(user, data)
                if not rec:
                    self._reply(400, b'{"ok": false, "error": "bad user"}')
                    return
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
                                   "stars": rec["stars"], "best": rec["best"], "inv": rec.get("inv", []),
                                   "skins": rec.get("skins", []), "currentSkin": rec.get("currentSkin"),
                                   "avatar": rec.get("avatar") or "snow"},
                           "minesActive": mines_active,
                           "grant": [],
                           "online": online, "total": len(PLAYERS)}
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
                # ПУНКТ 11: награда попадает в игру сразу, без ожидания синка
                grant_or_create(uid, "coins", reward)
                try:
                    bot.send_message(int(uid), f"🎟 Промокод {code} активирован! +{reward} 🌙 уже в игре.")
                except Exception:
                    pass
                uname = (user.get("username") or "").lstrip("@")
                notify_admin(f"🎟 Промокод <b>{code}</b> активирован!\n"
                             f"Игрок: {esc(display_name(user))} (ID <code>{uid}</code>"
                             f"{', @' + uname if uname else ''})\nНаграда: +{reward} 🌙")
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
                        self._reply(200, b'{"ok": false, "error": "wallet"}')
                        return
                    me["wallet"] = int(me.get("wallet", 0) or 0) - price
                    if gid not in (me.get("inv") or []):
                        me.setdefault("inv", []).append(gid)
                    me["ts"] = time.time()
                    save_players()
                    wallet = me["wallet"]
                # ПУНКТ 7: уведомления админу и заявки НЕТ — подарок сразу в инвентарь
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
                    if stale and time.time() - stale.get("created", 0) > MINES_TIMEOUT:
                        me["wallet"] = int(me.get("wallet", 0) or 0) + int(stale.get("bet", 0) or 0)
                        MINES_GAMES.pop(uid, None)
                        save_players()
                    if uid in MINES_GAMES:
                        self._reply(200, b'{"ok": false, "error": "busy"}')
                        return
                    if int(me.get("wallet", 0) or 0) < bet:
                        self._reply(200, b'{"ok": false, "error": "wallet"}')
                        return
                    me["wallet"] = int(me.get("wallet", 0) or 0) - bet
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
                        # ПУНКТ 3: раунда нет (только что проиграл/забрал) — тихий ответ
                        # вместо ошибки, чтобы быстрые тапы не показывали «сервер недоступен»
                        self._reply(200, b'{"ok": true, "quiet": true}')
                        return
                    if cell < 0 or cell >= MINES_CELL:
                        self._reply(200, b'{"ok": true, "quiet": true}')
                        return
                    if cell in g["picked"]:
                        # ПУНКТ 3: повторный тап по открытой клетке — просто отдаём текущий икс
                        mult = mn_mult_of(g["mines"], len(g["picked"]))
                        self._reply(200, json.dumps({"ok": True, "mult": mult}).encode("utf-8"))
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
                        # ПУНКТ 3: позиции остальных мин НЕ отдаём — видно только взрыв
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
                        self._reply(200, b'{"ok": true, "quiet": true}')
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
                        self._reply(200, b'{"ok": true, "game": false}')
                        return
                    out = {"ok": True, "game": {"id": uid, "mines": g["mines"], "bet": g["bet"],
                                                "picked": g["picked"], "hash": g["hash"]}}
                self._reply(200, json.dumps(out).encode("utf-8"))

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
                notify_admin(f"🪙 Подарок монет: {esc(display_name(user))} → {esc(PLAYERS.get(to, {}).get('name'))}: {n} 🪙")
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
                        auto = round(max(1.10, min(9.99, float(auto))), 2)  # ПУНКТ 2: авто до x9.99
                    except Exception:
                        auto = None
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if int(me.get("wallet", 0) or 0) < amt:
                        self._reply(200, b'{"ok": false, "error": "wallet"}')
                        return
                    rd = CRASH_BETS.setdefault(idx, {})
                    if uid in rd:
                        self._reply(200, b'{"ok": false, "error": "already"}')
                        return
                    me["wallet"] = int(me.get("wallet", 0) or 0) - amt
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
                        auto = round(max(1.10, min(9.99, float(auto))), 2)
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
    threading.Thread(target=crash_auto_loop, daemon=True).start()
    threading.Thread(target=run_api, daemon=True).start()
    notify_admin("🟢 Mishka Bot обновлён и запущен")
    run_bot()

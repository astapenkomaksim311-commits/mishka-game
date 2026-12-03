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

BOT_TOKEN = "9174710090:AAFr30dxf2YzMyVHy6yMvj0Msvzge-RGSl4"
ADMIN_ID = 8834515141
APP_SHORT_NAME = "app"
BOT_USERNAME = "MishkaRunGame_bot"

TOPUP_MIN = 10
TOPUP_MAX = 200
WD_MIN = 50
WD_MAX = 1000
SEASON_PRIZES = [50, 15, 10, 5, 5, 3, 3, 3, 3, 3]
LEVEL_GIFTS = {30: "tg15", 35: "tg15", 40: "tg15", 45: "tg15", 50: "tg100"}

ARENA_MIN = 10
ARENA_MAX = 500
ARENA_WAIT = 20
ARENA_SHOW = 7
ARENA_FEE = 0.05
ARENA_MAXP = 4

bot = telebot.TeleBot(BOT_TOKEN)

PLAYERS_FILE = "/data/players.json"
REQUESTS_FILE = "/data/requests.json"
SEASON_FILE = "/data/season.json"
PROMOS_FILE = "/data/promos.json"
RESET_FILE = "/data/reset_flag.json"

PLAYERS = {}
REQUESTS = []
SEASON = {"num": "", "paid": False}
PROMOS = {}
LOCK = threading.RLock()
ONLINE_SEC = 180

AVATAR_IDS = ["snow", "star", "bear", "gift", "rocket", "crown", "fire", "gem", "santa", "tree"]

CRASH_EPOCH = 1767225600000
CRASH_BET_MS = 10000
CRASH_GROWTH = 0.06
CRASH_MAXX = 10.0
CRASH_AUTO_MAX = 9.99
CRASH_MIN_AMT = 1
CRASH_MAX_AMT = 500
CRASH_BETS = {}

MINES_CELL = 25
MINES_MIN = 1
MINES_MAX = 24
MINES_BET_MIN = 1
MINES_BET_MAX = 500

UPGRADE_MIN = 10
UPGRADE_MAX = 500
UPGRADE_SEGS = [0, 1.2, 0, 1.5, 0, 2, 0, 1.2, 0, 1.5, 0, 4]
MINES_GAMES = {}

GIFT_CATALOG = {
    "tg15": {"name": "Мишка", "price": 15},
    "tg25": {"name": "Подарочек", "price": 25},
}

ARENA = {"round": None, "last": None, "n": 0}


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
    global PLAYERS, REQUESTS, SEASON, PROMOS
    PLAYERS = load_json(PLAYERS_FILE, {})
    REQUESTS = load_json(REQUESTS_FILE, [])
    SEASON = load_json(SEASON_FILE, {"num": "", "paid": False})
    PROMOS = load_json(PROMOS_FILE, {})
    _ch = False
    if "MISHKAMAX" not in PROMOS:
        PROMOS["MISHKAMAX"] = {"uses": 1, "used": [], "reward": 100}
        PROMOS["MOONBOOST26"] = {"uses": 1, "used": [], "reward": 100}
        PROMOS["BEARPOWER"] = {"uses": 1, "used": [], "reward": 100}
        _ch = True
    if _ch:
        save_json(PROMOS_FILE, PROMOS)
        reset = load_json(RESET_FILE, {"zeroed2": False})
        if not reset.get("zeroed2"):
            for p in PLAYERS.values():
                p["best"] = 0
                p["seasonPts"] = 0
        save_players()
        save_json(RESET_FILE, {"zeroed2": True})
        print("records reset to 0 for all players")


def save_players():
    save_json(PLAYERS_FILE, PLAYERS)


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
    m = 1.01 + (r ** 4.5) * (CRASH_MAXX - 1.01)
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
                    p["stars"] = int(p.get("stars", 0) or 0) + win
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
    my_stars = None
    if user:
        uid = str(user.get("id", ""))
        b = rd.get(uid)
        if b:
            my = {"amt": b["amt"], "auto": b.get("auto"), "cash": bool(b.get("cash")),
                  "mult": float(b["cash"]) if b.get("cash") else (m if ph == "fly" else 0.0)}
        p = PLAYERS.get(uid)
        if p:
            my_stars = int(p.get("stars", 0) or 0)
    hist = [cr_mult_of(idx - 1 - k) for k in range(20) if idx - 1 - k >= 0]
    return {"ok": True, "now": ms, "idx": idx, "phase": phase, "t": t, "left": left,
            "mult": m, "rate": rate, "crashAt": cr_mult_of(idx),
            "nextMs": left, "bets": bets, "me": my, "wallet": my_stars,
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
                        p["stars"] = int(p.get("stars", 0) or 0) + SEASON_PRIZES[i]
                save_players()
                try:
                    bot.send_message(ADMIN_ID, f"🏆 Сезон {prev} завершён! Победитель: {winner}. Топ-10 получил звёзды.")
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
        REQUESTS.append(req)
        if len(REQUESTS) > 200:
            REQUESTS[:] = REQUESTS[-200:]
        save_json(REQUESTS_FILE, REQUESTS)
    return req


def get_player(user):
    uid = str(user.get("id", ""))
    with LOCK:
        p = PLAYERS.get(uid)
        if not p:
            p = {"id": uid,
                 "name": display_name(user),
                 "username": user.get("username", "") or "",
                 "stars": 0,
                 "best": 0,
                 "seasonPts": 0,
                 "seasonNum": week_num(),
                 "seasonStart": 0,
                 "avatar": "snow",
                 "inv": [],
                 "gifts": [],
                 "claimedLevels": [],
                 "daily": 0,
                 "ts": time.time(),
                 "joined": time.time()}
            PLAYERS[uid] = p
            save_players()
        return p


def public_stats(p):
    return {"name": p.get("name") or "Игрок",
            "best": int(p.get("best", 0) or 0),
            "stars": int(p.get("stars", 0) or 0),
            "seasonPts": int(p.get("seasonPts", 0) or 0),
            "avatar": p.get("avatar") or "snow"}


def leaderboard():
    with LOCK:
        arr = sorted(PLAYERS.values(),
                     key=lambda p: (int(p.get("seasonPts", 0) or 0), int(p.get("best", 0) or 0)),
                     reverse=True)
        return [public_stats(p) for p in arr[:50]]


def check_level_gifts(p):
    lvl = player_level(p)
    claimed = p.get("claimedLevels", []) or []
    got = []
    for need, gift in LEVEL_GIFTS.items():
        if lvl >= need and need not in claimed:
            claimed.append(need)
            p.setdefault("gifts", []).append({"gift": gift, "time": int(time.time() * 1000)})
            got.append((need, gift))
    if got:
        p["claimedLevels"] = claimed
        save_players()
    return got


def apply_promo(user, code):
    code = (code or "").strip().upper()
    if not code:
        return None, "Введи промокод"
    with LOCK:
        pr = PROMOS.get(code)
        if not pr:
            return None, "Такого промокода нет"
        uid = str(user.get("id", ""))
        if uid in (pr.get("used") or []):
            return None, "Ты уже активировал этот код"
        if len(pr.get("used") or []) >= int(pr.get("uses", 1)):
            return None, "Код закончился"
        p = get_player(user)
        reward = int(pr.get("reward", 0) or 0)
        p["stars"] = int(p.get("stars", 0) or 0) + reward
        p["ts"] = time.time()
        pr.setdefault("used", []).append(uid)
        save_json(PROMOS_FILE, PROMOS)
        save_players()
        return reward, None


# ================= АРЕНА =================

def arena_round_new():
    ARENA["n"] += 1
    seed = f"arena:{int(time.time()*1000)}:{os.urandom(8).hex()}"
    ghash = hashlib.sha256(seed.encode()).hexdigest()
    return {"id": ARENA["n"], "seed": seed, "hash": ghash,
            "created": time.time(), "phase": "countdown",
            "started": None,
            "players": [], "finished": 0,
            "result": None,
            "ball_pos": {"x": 250, "y": 250},
            "ball_speed": {"x": 5, "y": 5},
            "ball_direction": 1,
            "ball_start_time": None}


def arena_active_round():
    with LOCK:
        r = ARENA.get("round")
        if r and r["phase"] == "countdown":
            return r
    return None


def arena_join(user, bet):
    p = get_player(user)
    uid = str(user.get("id", ""))
    if bet < ARENA_MIN or bet > ARENA_MAX:
        return None, f"Ставка от {ARENA_MIN} до {ARENA_MAX} ⭐"
    with LOCK:
        if int(p.get("stars", 0) or 0) < bet:
            return None, "Не хватает звёзд"
        r = arena_active_round()
        if not r:
            r = arena_round_new()
            ARENA["round"] = r
        for pl in r["players"]:
            if pl["uid"] == uid:
                return None, "Ты уже в этом раунде"
        if len(r["players"]) >= ARENA_MAXP:
            return None, "Раунд заполнен"
        p["stars"] = int(p.get("stars", 0) or 0) - bet
        p["ts"] = time.time()
        save_players()
        r["players"].append({"uid": uid, "name": p.get("name") or "Игрок",
                             "avatar": p.get("avatar") or "snow",
                             "bet": bet})
        if len(r["players"]) >= 2 and not r.get("started"):
            r["started"] = time.time()
            r["ball_start_time"] = None
    return r, None


def arena_leave(user):
    uid = str(user.get("id", ""))
    with LOCK:
        r = arena_active_round()
        if not r:
            return None, "Нет активного раунда"
        for pl in list(r["players"]):
            if pl["uid"] == uid:
                r["players"].remove(pl)
                p = PLAYERS.get(uid)
                if p:
                    p["stars"] = int(p.get("stars", 0) or 0) + int(pl["bet"])
                    p["ts"] = time.time()
                    save_players()
                if len(r["players"]) < 2:
                    r["started"] = None
                    r["ball_start_time"] = None
                    r["ball_pos"] = {"x": 250, "y": 250}
                    r["ball_speed"] = {"x": 5, "y": 5}
                    r["ball_direction"] = 1
                return r, "Ставка отменена, ожидание игроков"
        return None, "Ты не делал ставку в этом раунде"


def update_ball_position(r, now):
    if r["ball_start_time"] is None:
        r["ball_start_time"] = now
    elapsed = now - r["ball_start_time"]
    if elapsed >= 8:
        r["ball_speed"]["x"] = 0
        r["ball_speed"]["y"] = 0
        return
    speed_multiplier = 2.5
    r["ball_pos"]["x"] += r["ball_speed"]["x"] * speed_multiplier * r["ball_direction"]
    r["ball_pos"]["y"] += r["ball_speed"]["y"] * speed_multiplier * r["ball_direction"]
    if r["ball_pos"]["x"] <= 0 or r["ball_pos"]["x"] >= 500:
        r["ball_direction"] *= -1
    if r["ball_pos"]["y"] <= 0 or r["ball_pos"]["y"] >= 500:
        r["ball_direction"] *= -1
    if elapsed > 0:
        r["ball_speed"]["x"] *= 0.99
        r["ball_speed"]["y"] *= 0.99


def arena_draw(r):
    with LOCK:
        if r["phase"] != "countdown":
            return
        players = r["players"]
        if len(players) < 2:
            for pl in players:
                p = PLAYERS.get(pl["uid"])
                if p:
                    p["stars"] = int(p.get("stars", 0) or 0) + int(pl["bet"])
            save_players()
            ARENA["round"] = None
            ARENA["last"] = {"hash": r["hash"], "seed": r["seed"], "winner": None,
                             "pot": 0, "players": []}
            return
        pool = sum(int(pl["bet"]) for pl in players)
        weights = [int(pl["bet"]) for pl in players]
        total = sum(weights)
        h = int(hashlib.sha256((r["hash"] + "|win").encode()).hexdigest()[:12], 16)
        roll = h % total
        acc = 0
        win_i = 0
        for i, w in enumerate(weights):
            acc += w
            if roll < acc:
                win_i = i
                break
        winner = players[win_i]
        win_amount = int(pool * (1 - ARENA_FEE))
        p = PLAYERS.get(winner["uid"])
        if p:
            p["stars"] = int(p.get("stars", 0) or 0) + win_amount
            p["ts"] = time.time()
        save_players()
        r["phase"] = "finished"
        r["finished"] = time.time()
        r["result"] = {"winner": winner["uid"], "win": win_amount,
                       "pot": pool, "mult": round(win_amount / max(1, winner["bet"]), 2),
                       "seed": r["seed"], "hash": r["hash"]}
        ARENA["last"] = {"hash": r["hash"], "seed": r["seed"],
                         "winner": winner["name"], "pot": pool,
                         "players": [{"name": pl["name"], "bet": pl["bet"]} for pl in players]}
        ARENA["round"] = None


def arena_loop():
    while True:
        try:
            with LOCK:
                r = ARENA.get("round")
                if r:
                    now = time.time()
                    if r["phase"] == "countdown":
                        if r.get("started"):
                            update_ball_position(r, now)
                            if now - r["started"] >= ARENA_WAIT:
                                arena_draw(r)
                    elif r["phase"] == "finished" and r["finished"] and now - r["finished"] >= ARENA_SHOW:
                        ARENA["round"] = None
        except Exception:
            pass
        time.sleep(0.1)


def arena_state(user):
    now = time.time()
    with LOCK:
        r = ARENA.get("round")
        last = ARENA.get("last")
        players = []
        my = None
        if r:
            for pl in r["players"]:
                entry = {"name": pl["name"], "avatar": pl["avatar"], "bet": pl["bet"]}
                players.append(entry)
                if user and pl["uid"] == str(user.get("id", "")):
                    my = entry
        ball = None
        left = None
        if r and r.get("started"):
            ball = {"x": r["ball_pos"]["x"], "y": r["ball_pos"]["y"]}
            left = max(0, int(ARENA_WAIT - (now - r["started"])))
        elif r:
            left = None
        online = sum(1 for p in PLAYERS.values()
                     if time.time() - float(p.get("ts", 0) or 0) < ONLINE_SEC)
        my_stars = None
        if user:
            p = PLAYERS.get(str(user.get("id", "")))
            if p:
                my_stars = int(p.get("stars", 0) or 0)
        return {"ok": True,
                "round": {"id": r["id"], "phase": r["phase"], "hash": r["hash"],
                          "started": bool(r.get("started")),
                          "left": left, "players": players, "ball": ball} if r else None,
                "me": my,
                "last": last,
                "online": online,
                "wallet": my_stars}
class ApiHandler(BaseHTTPRequestHandler):
    server_version = "MishkaApp/1.0"

    def log_message(self, fmt, *args):
        pass

    def _reply(self, code, body, ctype="application/json"):
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(body)
        except Exception:
            pass

    def do_OPTIONS(self):
        self._reply(200, b"{}")

    def _read_body(self):
        try:
            ln = int(self.headers.get("Content-Length", 0) or 0)
        except Exception:
            ln = 0
        if ln <= 0 or ln > 65536:
            return {}
        try:
            raw = self.rfile.read(ln)
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_POST(self):
        data = self._read_body()
        try:
            if self.path.startswith("/api/sync"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                p = get_player(user)
                ensure_season()
                got = check_level_gifts(p)
                with LOCK:
                    p["ts"] = time.time()
                    save_players()
                self._reply(200, json.dumps({
                    "ok": True, "player": public_stats(p),
                    "inv": p.get("inv", []), "gifts": p.get("gifts", []),
                    "daily": int(p.get("daily", 0) or 0),
                    "level": player_level(p),
                    "levelGifts": got,
                    "online": sum(1 for x in PLAYERS.values()
                                  if time.time() - float(x.get("ts", 0) or 0) < ONLINE_SEC)
                }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/leaderboard"):
                self._reply(200, json.dumps({
                    "ok": True, "top": leaderboard()
                }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/arena/state"):
                user = validate_init_data(data.get("initData", ""))
                self._reply(200, json.dumps(
                    arena_state(user), ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/arena/join"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                try:
                    bet = int(data.get("bet") or 0)
                except Exception:
                    bet = 0
                r, err = arena_join(user, bet)
                if err:
                    self._reply(200, json.dumps({"ok": False, "error": err},
                                                ensure_ascii=False).encode("utf-8"))
                    return
                p = get_player(user)
                self._reply(200, json.dumps({
                    "ok": True, "wallet": int(p.get("stars", 0) or 0)
                }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/arena/leave"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                r, err = arena_leave(user)
                if err:
                    self._reply(200, json.dumps({"ok": False, "error": err},
                                                ensure_ascii=False).encode("utf-8"))
                    return
                p = get_player(user)
                self._reply(200, json.dumps({
                    "ok": True, "wallet": int(p.get("stars", 0) or 0)
                }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/crash/state"):
                ms = int(time.time() * 1000)
                user = validate_init_data(data.get("initData", ""))
                if user:
                    with LOCK:
                        p = PLAYERS.get(str(user.get("id", "")))
                        if p:
                            p["ts"] = time.time()
                self._reply(200, json.dumps(
                    cr_state_response(user, ms), ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/crash/bet"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                ms = int(time.time() * 1000)
                idx, ph, t, left, _prev = cr_phase(ms)
                if ph != "bet":
                    self._reply(200, b'{"ok": false, "error": "phase"}')
                    return
                try:
                    amt = int(data.get("amt") or 0)
                except Exception:
                    amt = 0
                auto = data.get("auto")
                if auto is not None:
                    try:
                        auto = round(float(auto), 2)
                        if auto < 1.01 or auto > CRASH_AUTO_MAX:
                            auto = None
                    except Exception:
                        auto = None
                if amt < CRASH_MIN_AMT or amt > CRASH_MAX_AMT:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if int(me.get("stars", 0) or 0) < amt:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    rd = CRASH_BETS.setdefault(idx, {})
                    if uid in rd:
                        self._reply(200, b'{"ok": false, "error": "already"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) - amt
                    me["ts"] = time.time()
                    save_players()
                    rd[uid] = {"amt": amt, "auto": auto, "cash": None,
                               "name": display_name(user)}
                self._reply(200, json.dumps({
                    "ok": True, "wallet": int(me.get("stars", 0) or 0)
                }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/crash/cashout"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                ms = int(time.time() * 1000)
                idx, ph, t, left, _prev = cr_phase(ms)
                with LOCK:
                    rd = CRASH_BETS.get(idx)
                    if not rd or uid not in rd:
                        self._reply(200, b'{"ok": false, "error": "nobet"}')
                        return
                    b = rd[uid]
                    if ph != "fly":
                        self._reply(200, b'{"ok": false, "error": "phase"}')
                        return
                    if b.get("cash") is not None:
                        self._reply(200, b'{"ok": false, "error": "already"}')
                        return
                    cap = cr_mult_of(idx)
                    cur = cr_mult_at(ms)
                    if cur >= cap:
                        cur = cap
                        self._reply(200, b'{"ok": false, "error": "crashed"}')
                        return
                    mx = round(cur, 2)
                    win = int(b["amt"] * mx)
                    b["cash"] = mx
                    p = PLAYERS.get(uid)
                    if p:
                        p["stars"] = int(p.get("stars", 0) or 0) + win
                        p["ts"] = time.time()
                        save_players()
                        wallet = int(p.get("stars", 0) or 0)
                    else:
                        wallet = 0
                self._reply(200, json.dumps({
                    "ok": True, "mult": mx, "win": win, "wallet": wallet
                }, ensure_ascii=False).encode("utf-8"))
                return
            elif self.path.startswith("/api/mines/state"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    g = MINES_GAMES.get(uid)
                    game = None
                    if g:
                        revealed = list(g.get("opened", []))
                        if g.get("state") == "ended":
                            revealed = list(set(revealed + g.get("mines", [])))
                        game = {"state": g.get("state"), "bet": g["bet"],
                                "mines": g["n"], "opened": revealed,
                                "picks": len(g.get("opened", [])),
                                "mult": mn_mult_of(g["n"], len(g.get("opened", []))),
                                "next": mn_mult_of(g["n"], len(g.get("opened", [])) + 1)
                                        if g.get("state") == "play" else None,
                                "win": g.get("win")}
                    p = PLAYERS.get(uid)
                    self._reply(200, json.dumps({
                        "ok": True, "game": game,
                        "wallet": int(p.get("stars", 0) or 0) if p else 0
                    }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/mines/start"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    n = int(data.get("mines") or 0)
                    bet = int(data.get("bet") or 0)
                except Exception:
                    n, bet = 0, 0
                if n < MINES_MIN or n > MINES_MAX or bet < MINES_BET_MIN or bet > MINES_BET_MAX:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if int(me.get("stars", 0) or 0) < bet:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) - bet
                    me["ts"] = time.time()
                    save_players()
                    seed = f"mines:{uid}:{int(time.time()*1000)}:{os.urandom(8).hex()}"
                    ghash = hashlib.sha256(seed.encode()).hexdigest()
                    MINES_GAMES[uid] = {"bet": bet, "n": n, "state": "play",
                                        "opened": [], "mines": mn_positions(ghash, n),
                                        "seed": seed, "hash": ghash, "win": 0}
                self._reply(200, json.dumps({
                    "ok": True, "wallet": int(me.get("stars", 0) or 0),
                    "hash": ghash
                }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/mines/pick"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    cell = int(data.get("cell") or -1)
                except Exception:
                    cell = -1
                if cell < 0 or cell >= MINES_CELL:
                    self._reply(200, b'{"ok": false, "error": "cell"}')
                    return
                with LOCK:
                    g = MINES_GAMES.get(uid)
                    if not g or g["state"] != "play":
                        self._reply(200, b'{"ok": false, "error": "nogame"}')
                        return
                    if cell in g["opened"]:
                        self._reply(200, b'{"ok": false, "error": "dup"}')
                        return
                    if cell in g["mines"]:
                        g["state"] = "ended"
                        g["win"] = 0
                        self._reply(200, json.dumps({
                            "ok": True, "boom": True,
                            "mines": g["mines"]
                        }, ensure_ascii=False).encode("utf-8"))
                        return
                    g["opened"].append(cell)
                    picks = len(g["opened"])
                    if picks >= MINES_CELL - g["n"]:
                        mx = mn_mult_of(g["n"], picks)
                        win = int(g["bet"] * mx)
                        p = PLAYERS.get(uid)
                        if p:
                            p["stars"] = int(p.get("stars", 0) or 0) + win
                            p["ts"] = time.time()
                            save_players()
                        g["state"] = "ended"
                        g["win"] = win
                        self._reply(200, json.dumps({
                            "ok": True, "boom": False, "done": True,
                            "mult": mx, "win": win,
                            "mines": g["mines"],
                            "wallet": int(p.get("stars", 0) or 0) if p else 0
                        }, ensure_ascii=False).encode("utf-8"))
                        return
                    self._reply(200, json.dumps({
                        "ok": True, "boom": False, "done": False,
                        "mult": mn_mult_of(g["n"], picks),
                        "next": mn_mult_of(g["n"], picks + 1)
                    }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/mines/cashout"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    g = MINES_GAMES.get(uid)
                    if not g or g["state"] != "play":
                        self._reply(200, b'{"ok": false, "error": "nogame"}')
                        return
                    picks = len(g["opened"])
                    if picks < 1:
                        self._reply(200, b'{"ok": false, "error": "nopicks"}')
                        return
                    mx = mn_mult_of(g["n"], picks)
                    win = int(g["bet"] * mx)
                    p = PLAYERS.get(uid)
                    if p:
                        p["stars"] = int(p.get("stars", 0) or 0) + win
                        p["ts"] = time.time()
                        save_players()
                    g["state"] = "ended"
                    g["win"] = win
                    self._reply(200, json.dumps({
                        "ok": True, "mult": mx, "win": win,
                        "mines": g["mines"],
                        "wallet": int(p.get("stars", 0) or 0) if p else 0
                    }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/upgrade/start"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    bet = int(data.get("bet") or 0)
                except Exception:
                    bet = 0
                if bet < UPGRADE_MIN or bet > UPGRADE_MAX:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if int(me.get("stars", 0) or 0) < bet:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) - bet
                    seed = f"upg:{uid}:{int(time.time() * 1000)}:{os.urandom(8).hex()}"
                    ghash = hashlib.sha256(seed.encode()).hexdigest()
                    h = int(hashlib.sha256((ghash + "|seg").encode()).hexdigest()[:12], 16)
                    idx = h % len(UPGRADE_SEGS)
                    mult = UPGRADE_SEGS[idx]
                    win = int(bet * mult) if mult > 0 else 0
                    if win > 0:
                        me["stars"] = int(me.get("stars", 0) or 0) + win
                    me["ts"] = time.time()
                    save_players()
                    stars = me["stars"]
                self._reply(200, json.dumps({
                    "ok": True, "stars": stars, "bet": bet,
                    "mult": mult, "win": win, "seg": idx,
                    "seed": seed, "hash": ghash
                }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/promo"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                reward, err = apply_promo(user, data.get("code", ""))
                if err:
                    self._reply(200, json.dumps({"ok": False, "error": err},
                                                ensure_ascii=False).encode("utf-8"))
                    return
                p = get_player(user)
                self._reply(200, json.dumps({
                    "ok": True, "reward": reward,
                    "wallet": int(p.get("stars", 0) or 0)
                }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/topup/confirm"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    p = PLAYERS.get(uid)
                    if not p:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    p["stars"] = int(p.get("stars", 0) or 0) + TOPUP_MAX
                    p["ts"] = time.time()
                    save_players()
                    wallet = int(p.get("stars", 0) or 0)
                self._reply(200, json.dumps({"ok": True, "wallet": wallet},
                                            ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/withdraw"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    amt = int(data.get("amt") or 0)
                except Exception:
                    amt = 0
                if amt < WD_MIN or amt > WD_MAX:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                with LOCK:
                    p = PLAYERS.get(uid)
                    if not p or int(p.get("stars", 0) or 0) < amt:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    p["stars"] = int(p.get("stars", 0) or 0) - amt
                    p["ts"] = time.time()
                    save_players()
                    add_request({"uid": uid, "name": p.get("name") or "Игрок",
                                 "type": "withdraw", "amt": amt})
                    wallet = int(p.get("stars", 0) or 0)
                self._reply(200, json.dumps({"ok": True, "wallet": wallet},
                                            ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/avatar"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                av = data.get("avatar", "")
                if av not in AVATAR_IDS:
                    self._reply(200, b'{"ok": false, "error": "avatar"}')
                    return
                with LOCK:
                    p = PLAYERS.get(uid)
                    if p:
                        p["avatar"] = av
                        p["ts"] = time.time()
                        save_players()
                self._reply(200, b'{"ok": true}')
                return

            elif self.path.startswith("/api/gift/buy"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                gid = data.get("gift", "")
                info = GIFT_CATALOG.get(gid)
                if not info:
                    self._reply(200, b'{"ok": false, "error": "gift"}')
                    return
                with LOCK:
                    p = PLAYERS.get(uid)
                    if not p or int(p.get("stars", 0) or 0) < info["price"]:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    p["stars"] = int(p.get("stars", 0) or 0) - info["price"]
                    p.setdefault("inv", []).append(gid)
                    p["ts"] = time.time()
                    save_players()
                    wallet = int(p.get("stars", 0) or 0)
                self._reply(200, json.dumps({"ok": True, "wallet": wallet},
                                            ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/gift/withdraw"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                gid = data.get("gift", "")
                if gid not in GIFT_CATALOG:
                    self._reply(200, b'{"ok": false, "error": "gift"}')
                    return
                with LOCK:
                    p = PLAYERS.get(uid)
                    if not p or gid not in (p.get("inv") or []):
                        self._reply(200, b'{"ok": false, "error": "noitem"}')
                        return
                    p["inv"].remove(gid)
                    p["ts"] = time.time()
                    save_players()
                    add_request({"uid": uid, "name": p.get("name") or "Игрок",
                                 "type": "gift", "gift": gid})
                self._reply(200, b'{"ok": true}')
                return

            elif self.path.startswith("/api/daily"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                day = time.strftime("%Y-%m-%d")
                with LOCK:
                    p = get_player(user)
                    if p.get("daily") == day:
                        self._reply(200, b'{"ok": false, "error": "already"}')
                        return
                    p["daily"] = day
                    p["stars"] = int(p.get("stars", 0) or 0) + 5
                    p["ts"] = time.time()
                    save_players()
                    wallet = int(p.get("stars", 0) or 0)
                self._reply(200, json.dumps({"ok": True, "reward": 5, "wallet": wallet},
                                            ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/runner/finish"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    score = int(data.get("score") or 0)
                except Exception:
                    score = 0
                if score < 0:
                    score = 0
                with LOCK:
                    p = get_player(user)
                    p["ts"] = time.time()
                    pts_add = min(score, 3000)
                    p["seasonPts"] = int(p.get("seasonPts", 0) or 0) + pts_add
                    is_best = score > int(p.get("best", 0) or 0)
                    if is_best:
                        p["best"] = score
                    save_players()
                    gifts = check_level_gifts(p)
                self._reply(200, json.dumps({
                    "ok": True, "best": int(p.get("best", 0) or 0),
                    "isBest": is_best, "seasonPts": p["seasonPts"],
                    "level": player_level(p), "levelGifts": gifts
                }, ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/admin/requests"):
                user = validate_init_data(data.get("initData", ""))
                if not user or str(user.get("id", "")) != str(ADMIN_ID):
                    self._reply(403, b'{"ok": false, "error": "admin"}')
                    return
                with LOCK:
                    reqs = list(REQUESTS)
                self._reply(200, json.dumps({"ok": True, "requests": reqs},
                                            ensure_ascii=False).encode("utf-8"))
                return

            elif self.path.startswith("/api/admin/req/approve") or \
                    self.path.startswith("/api/admin/req/deny"):
                user = validate_init_data(data.get("initData", ""))
                if not user or str(user.get("id", "")) != str(ADMIN_ID):
                    self._reply(403, b'{"ok": false, "error": "admin"}')
                    return
                rid = data.get("id", "")
                deny = self.path.startswith("/api/admin/req/deny")
                with LOCK:
                    hit = None
                    for req in REQUESTS:
                        if req.get("id") == rid:
                            hit = req
                            break
                    if not hit:
                        self._reply(200, b'{"ok": false, "error": "noreq"}')
                        return
                    REQUESTS.remove(hit)
                    save_json(REQUESTS_FILE, REQUESTS)
                    if hit.get("type") == "withdraw" and deny:
                        p = PLAYERS.get(hit.get("uid"))
                        if p:
                            p["stars"] = int(p.get("stars", 0) or 0) + int(hit.get("amt", 0))
                            p["ts"] = time.time()
                            save_players()
                self._reply(200, b'{"ok": true}')
                return

            elif self.path.startswith("/api/admin/req/gift"):
                user = validate_init_data(data.get("initData", ""))
                if not user or str(user.get("id", "")) != str(ADMIN_ID):
                    self._reply(403, b'{"ok": false, "error": "admin"}')
                    return
                rid = data.get("id", "")
                with LOCK:
                    hit = None
                    for req in REQUESTS:
                        if req.get("id") == rid:
                            hit = req
                            break
                    if not hit:
                        self._reply(200, b'{"ok": false, "error": "noreq"}')
                        return
                    REQUESTS.remove(hit)
                    save_json(REQUESTS_FILE, REQUESTS)
                    p = PLAYERS.get(hit.get("uid"))
                    if p:
                        p["ts"] = time.time()
                        save_players()
                self._reply(200, b'{"ok": true}')
                return

            else:
                self._reply(404, b'{"ok": false, "error": "notfound"}')
        except Exception:
            traceback.print_exc()
            self._reply(500, b'{"ok": false, "error": "server"}')

    def do_GET(self):
        try:
            if self.path == "/" or self.path.startswith("/app") or \
                    self.path.startswith("/index"):
                with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                       "index.html"), "rb") as f:
                    body = f.read()
                self._reply(200, body, ctype="text/html; charset=utf-8")
            else:
                self._reply(404, b'{"ok": false, "error": "notfound"}')
        except Exception:
            self._reply(500, b'{"ok": false, "error": "server"}')


@bot.message_handler(commands=["start"])
def cmd_start(m):
    try:
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("🐻 Открыть игру",
                                    web_app=types.WebAppInfo(
                                        url=f"https://mishka-boss-miska-boss.mia0.amvera.tech/{APP_SHORT_NAME}")))
        bot.send_message(m.chat.id,
                         "🐻 Mishka — раннер, краш, мины и арена!\n"
                         "Жми кнопку ниже и играй прямо в Telegram.",
                         reply_markup=kb)
    except Exception:
        pass


@bot.message_handler(commands=["panel"])
def cmd_panel(m):
    try:
        if m.from_user.id != ADMIN_ID:
            return
        with LOCK:
            reqs = list(REQUESTS)
        if not reqs:
            bot.send_message(m.chat.id, "Заявок нет")
            return
        lines = []
        for req in reqs:
            kind = req.get("type")
            if kind == "withdraw":
                lines.append(f"💸 {req.get('name')} — {req.get('amt')} ⭐")
            elif kind == "gift":
                gname = GIFT_CATALOG.get(req.get("gift"), {}).get("name", req.get("gift"))
                lines.append(f"🎁 {req.get('name')} — {gname}")
        bot.send_message(m.chat.id, "\n".join(lines) or "Заявок нет")
    except Exception:
        pass


def main():
    load_all()
    ensure_season()
    threading.Thread(target=crash_auto_loop, daemon=True).start()
    threading.Thread(target=arena_loop, daemon=True).start()

    def poll():
        while True:
            try:
                bot.infinity_polling(timeout=20, long_polling_timeout=10)
            except Exception:
                time.sleep(3)

    threading.Thread(target=poll, daemon=True).start()

    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), ApiHandler)
    print("serving on", port)
    server.serve_forever()


if __name__ == "__main__":
    main()

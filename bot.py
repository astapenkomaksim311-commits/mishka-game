<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
<title>Mishka App</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{position:fixed;inset:0;width:100%;height:100%;overflow:hidden}
body{margin:0;background:#0a0a0f;font-family:'Segoe UI',Tahoma,sans-serif;user-select:none;color:#fff;touch-action:none}
canvas{display:block}
#game{position:absolute;top:0;left:0;width:100vw;height:100vh;pointer-events:none}
#hud{position:absolute;top:calc(8px + env(safe-area-inset-top));left:8px;right:8px;display:flex;justify-content:space-between;align-items:center;z-index:10;pointer-events:none}
.hud-box{background:rgba(0,0,0,.65);padding:5px 10px;border-radius:14px;font-weight:bold;font-size:12px;display:flex;align-items:center;gap:4px;border:1px solid #333;backdrop-filter:blur(4px);pointer-events:auto;transition:transform .15s}
.hud-box:active{transform:scale(.92)}
#menu{position:absolute;inset:0;background:rgba(7,9,18,.35);display:flex;flex-direction:column;align-items:center;justify-content:center;z-index:20;overflow-y:auto;padding:40px 0 20px}
h1{color:#7fd4ff;font-size:30px;margin:0 0 4px;animation:glowPulse 2.6s ease-in-out infinite;text-align:center}
@keyframes glowPulse{0%,100%{text-shadow:0 0 15px rgba(90,180,255,.5)}50%{text-shadow:0 0 32px rgba(140,220,255,.95)}}
.tagline{color:#9fc;font-size:13px;margin-bottom:4px;text-align:center}
.rec-line{color:#f1c40f;font-size:12px;font-weight:bold;margin-bottom:10px;text-align:center}
.btn{background:linear-gradient(135deg,#2f7fd4,#1f5fa8);color:#fff;border:none;padding:11px;border-radius:14px;font-size:15px;font-weight:900;margin:2px;width:90%;max-width:300px;box-shadow:0 4px 15px rgba(31,95,168,.5);transition:transform .12s,filter .12s;pointer-events:auto}
.btn:active{transform:scale(.94);filter:brightness(1.2)}
.btn-red{background:linear-gradient(135deg,#d43a3a,#a82f2f)}
.btn-stars{background:linear-gradient(135deg,#f39c12,#d35400)}
.btn-purple{background:linear-gradient(135deg,#8e44ad,#7d3c98)}
.btn-green{background:linear-gradient(135deg,#27ae60,#1e8449)}
.btn-teal{background:linear-gradient(135deg,#16a085,#0e6655)}
.btn-ink{background:linear-gradient(135deg,#34495e,#2c3e50)}
.btn-row{display:flex;width:90%;max-width:300px;gap:6px;margin-top:2px}
.btn-row .btn{width:100%;margin:0;font-size:12px;padding:10px}
.modal{position:absolute;inset:0;background:rgba(8,9,15,.97);display:none;flex-direction:column;align-items:center;padding:calc(55px + env(safe-area-inset-top)) 16px 90px;overflow-y:auto;z-index:30;animation:fadeIn .22s ease}
@keyframes fadeIn{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:translateY(0)}}
.modal-header{font-size:22px;font-weight:bold;margin-bottom:12px;margin-top:5px;text-align:center}
.modal-sub{color:#888;font-size:12px;margin-bottom:10px;text-align:center;max-width:350px}
.close-modal{position:absolute;top:calc(12px + env(safe-area-inset-top));right:12px;background:#333;color:#fff;border:none;width:36px;height:36px;border-radius:50%;font-size:18px;font-weight:bold;z-index:31;pointer-events:auto}
.card{background:#1a1a20;border:1px solid #333;border-radius:14px;padding:12px;width:100%;max-width:350px;margin-bottom:8px;display:flex;align-items:center;justify-content:space-between;animation:fadeIn .3s ease}
.card.me{border-color:#f1c40f;background:#2a2413}
.card-btn{color:#fff;border:none;padding:8px 13px;border-radius:9px;font-weight:bold;font-size:13px;pointer-events:auto;flex-shrink:0;margin-left:6px}
.card-info{flex:1;text-align:center;font-weight:bold;font-size:13px;min-width:0}
.prog-bar{height:8px;background:#333;border-radius:6px;overflow:hidden;margin-top:6px}
.prog-fill{height:100%;background:linear-gradient(90deg,#27ae60,#2ecc71);border-radius:6px;transition:width .4s}
.stat-row{display:flex;justify-content:space-between;width:100%;max-width:350px;background:#16161d;border:1px solid #2c2c36;border-radius:12px;padding:10px 14px;margin-bottom:6px;font-size:13px}
.stat-row b{color:#f1c40f}
#toast{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);background:rgba(20,20,26,.95);border:2px solid rgba(46,204,113,.9);color:#fff;padding:14px 20px;border-radius:16px;font-weight:bold;font-size:14px;z-index:70;display:none;text-align:center;max-width:80vw;white-space:normal;animation:popCenter .25s ease;pointer-events:none;box-shadow:0 8px 40px rgba(0,0,0,.6)}
#toast.err{border-color:rgba(231,76,60,.95)}
@keyframes popCenter{from{opacity:0;transform:translate(-50%,-50%) scale(.9)}to{opacity:1;transform:translate(-50%,-50%) scale(1)}}
#game-over{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);background:rgba(20,20,25,.95);padding:18px;border-radius:18px;text-align:center;display:none;border:2px solid #e74c3c;width:90%;max-width:320px;z-index:40;animation:popCenter .25s ease}
#runner-hud{position:absolute;top:calc(8px + env(safe-area-inset-top));left:8px;right:8px;display:flex;flex-direction:row;justify-content:center;align-items:center;gap:6px;z-index:12;pointer-events:none;flex-wrap:wrap}
.rh-line{background:rgba(0,0,0,.65);border:1px solid rgba(255,255,255,.15);border-radius:14px;padding:7px 12px;font-weight:900;font-size:13px;text-align:center;white-space:nowrap;backdrop-filter:blur(4px)}
.rh-score{color:#7fd4ff;font-size:15px}
.rh-best{color:#f1c40f}
.rh-moons{color:#cfe8cf}
/* ===== КРАШ ===== */
#crash-screen{background:radial-gradient(ellipse at 50% 25%,#152a10 0%,#0a1806 55%,#060d04 100%);padding:calc(46px + env(safe-area-inset-top)) 10px calc(10px + env(safe-area-inset-bottom));align-items:stretch;z-index:25}
#cr-top{display:flex;align-items:center;gap:8px;margin-bottom:4px}
#cr-online{background:#12241a;border:1px solid #1e4d30;color:#4cd137;border-radius:12px;padding:8px 10px;font-weight:bold;font-size:12px}
#cr-bal{margin-left:auto;background:#242418;border:1px solid #4a4a2a;color:#f1c40f;border-radius:14px;padding:8px 12px;font-weight:bold;font-size:14px}
#cr-cvwrap{position:relative;width:100%;height:34vh;min-height:220px;border-radius:16px;overflow:hidden}
#cr-canvas{width:100%;height:100%}
#cr-mult{position:absolute;left:0;right:0;top:12%;text-align:center;font-size:48px;font-weight:900;color:#eafaea;text-shadow:0 0 34px rgba(130,255,150,.75);pointer-events:none;z-index:3;transition:color .3s}
#cr-mult.boom{color:#ff6b6b;text-shadow:0 0 30px rgba(255,80,60,.8)}
#cr-mult.pulse{animation:multPulse .5s ease-in-out infinite}
@keyframes multPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.06)}}
#cr-win{position:absolute;left:0;right:0;top:calc(12% + 58px);text-align:center;font-size:16px;font-weight:900;color:#f1c40f;text-shadow:0 2px 10px rgba(0,0,0,.7);pointer-events:none;z-index:3}
#cr-chips{display:flex;gap:6px;justify-content:flex-start;overflow-x:auto;padding:4px 2px 6px;scrollbar-width:none}
#cr-chips::-webkit-scrollbar{display:none}
.cr-chip{background:#1c1c24;border:1px solid #2e2e3a;color:#dfe3ef;font-weight:bold;font-size:13px;padding:7px 12px;border-radius:12px;flex-shrink:0}
.cr-chip.hot{background:#fff;color:#111;border-color:#fff}
.cr-chip.lo{color:#4cd137}.cr-chip.mid{color:#f1c40f}.cr-chip.hi{color:#ff6b6b}
#cr-timerline{display:flex;align-items:center;gap:8px;color:#9fd9a0;font-size:13px;font-weight:bold;padding:2px 4px}
#cr-timerbar{flex:1;height:6px;background:#1a2b14;border-radius:4px;overflow:hidden}
#cr-timerfill{height:100%;background:linear-gradient(90deg,#f1c40f,#e74c3c);border-radius:4px;transition:width .12s linear}
#cr-bets{background:rgba(8,16,6,.8);border:1px solid #223a1c;border-radius:14px;padding:8px 10px;margin:6px 0;max-height:22vh;overflow-y:auto}
.cb-head{display:flex;justify-content:space-between;color:#7a9a76;font-size:12px;font-weight:bold;padding:2px 4px 6px}
.cb-row{display:flex;align-items:center;gap:8px;padding:5px 4px;border-top:1px solid rgba(255,255,255,.05)}
.cb-ava{width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:15px;flex-shrink:0}
.cb-info{flex:1;min-width:0}
.cb-name{font-weight:bold;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cb-amt{color:#f1c40f;font-size:11px;font-weight:bold}
.cb-amt .pot{color:#8fd48f}
.cb-mult{font-weight:900;font-size:13px;color:#cfe8cf;min-width:58px;text-align:right;flex-shrink:0}
.cb-mult.ok{color:#4cd137}
.cb-row.mine{background:rgba(241,196,15,.10);border-radius:10px}
#cr-action{background:#fff;color:#111;border:none;padding:15px;border-radius:16px;font-size:17px;font-weight:900;width:100%;margin-top:4px;box-shadow:0 6px 20px rgba(255,255,255,.15);pointer-events:auto;transition:transform .1s,background .2s}
#cr-action:active{transform:scale(.97)}
#cr-action.cash{background:#f1c40f;box-shadow:0 6px 20px rgba(241,196,15,.4)}
#cr-action.cool{background:#26361f;color:#9fd9a0}
/* Модалка ставки */
#bet-modal{position:absolute;inset:0;background:rgba(0,0,0,.75);display:none;align-items:flex-end;justify-content:center;z-index:50}
#bet-card{background:#1c1c1e;border-radius:24px 24px 0 0;width:100%;max-width:430px;padding:20px 18px calc(18px + env(safe-area-inset-bottom));animation:slideUp .25s ease}
@keyframes slideUp{from{transform:translateY(60px);opacity:0}to{transform:translateY(0);opacity:1}}
#bet-title{display:flex;justify-content:space-between;align-items:center;font-size:22px;font-weight:900;margin-bottom:12px}
#bet-close{background:transparent;border:none;color:#888;font-size:22px;font-weight:bold}
#bet-amount{display:flex;justify-content:center;align-items:center;gap:8px;margin:6px 0 4px}
#bet-input{width:170px;background:#26262a;border:2px solid #3a3a3e;border-radius:14px;color:#fff;font-size:40px;font-weight:900;text-align:center;outline:none;padding:6px 10px;pointer-events:auto}
#bet-input:focus{border-color:#f1c40f}
#bet-moon{font-size:36px}
#bet-chips{display:flex;gap:8px;justify-content:center;margin:10px 0 6px;flex-wrap:wrap}
.bet-chip{background:#3a3a3c;color:#fff;border:none;border-radius:14px;padding:12px 16px;font-weight:bold;font-size:14px;pointer-events:auto}
.bet-chip:active{transform:scale(.94)}
#bet-hint{color:#8a8a8e;font-size:12px;text-align:center;margin-bottom:14px}
#bet-auto{display:flex;justify-content:space-between;align-items:center;margin:6px 0 14px}
.bet-auto-label{display:flex;align-items:center;gap:10px;font-weight:bold;font-size:15px}
#bet-auto-check{width:26px;height:26px;border:2px solid #fff;border-radius:8px;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:900;font-size:16px;pointer-events:auto}
#bet-auto-check.on{background:#4cd137;border-color:#4cd137;color:#111}
#auto-stepper{display:flex;align-items:center;gap:12px;background:#2c2c2e;border-radius:14px;padding:8px 12px}
.stepper-btn{background:transparent;border:none;color:#fff;font-size:22px;font-weight:900;width:28px;pointer-events:auto}
#auto-x{font-weight:bold;font-size:16px;min-width:64px;text-align:center}
#bet-submit{background:#fff;color:#111;border:none;padding:16px;border-radius:16px;font-size:17px;font-weight:900;width:100%;pointer-events:auto}
#bet-submit:active{transform:scale(.98)}
/* Промокод */
#promo-input{width:200px;background:#1a1a20;border:2px solid #3a3a3e;border-radius:12px;color:#fff;font-size:18px;font-weight:900;text-align:center;outline:none;padding:10px;text-transform:uppercase;pointer-events:auto}
#promo-input:focus{border-color:#ff7ad9}
</style>
</head>
<body>
<div id="hud">
  <div class="hud-box">🌙 <span id="wallet">0</span></div>
</div>

<div id="menu">
  <h1>🐻 Mishka</h1>
  <div class="tagline">Раннер · луны · подарки · v21</div>
  <div class="rec-line" id="rec-line">🌙 Рекорд забега: 0</div>
  <button class="btn" onclick="startRunner()">🏃‍♂️ Раннер</button>
  <button class="btn btn-green" onclick="openCrash()">🚀 Краш</button>
  <div class="btn-row">
    <button class="btn btn-ink" onclick="renderUpgrades()">🔨 Прокачка</button>
    <button class="btn btn-teal" onclick="renderQuests()">📜 Квесты</button>
  </div>
  <div class="btn-row">
    <button class="btn btn-green" onclick="openLeaderboard()">🏆 Лидеры</button>
    <button class="btn btn-stars" onclick="dailyBonus()">🎁 Бонус дня</button>
  </div>
  <div class="btn-row">
    <button class="btn btn-purple" onclick="renderGifts()">🎁 Подарки и вывод</button>
    <button class="btn btn-green" onclick="renderInventory()">🎒 Инвентарь</button>
  </div>
  <div class="btn-row">
    <button class="btn btn-stars" onclick="topUpStars()">⭐ Пополнить</button>
    <button class="btn" style="background:#2a2a35" onclick="renderStats()">📊 Статистика</button>
  </div>
  <div class="btn-row">
    <button class="btn btn-green" onclick="inviteFriend()">🤝 Пригласить друга</button>
    <button class="btn btn-teal" onclick="renderPromo()">🎟 Промокод</button>
  </div>
  <div class="btn-row">
    <button class="btn" id="admin-btn" style="background:#e67e22;display:none" onclick="renderAdmin()">🔔 Заявки</button>
  </div>
</div>

<div id="crash-screen" class="modal">
  <button class="close-modal" onclick="exitCrash()">✕</button>
  <div id="cr-top">
    <div id="cr-online">🟢 …</div>
    <div id="cr-bal">🌙 <span id="cb-wallet">0</span></div>
  </div>
  <div id="cr-cvwrap">
    <canvas id="cr-canvas"></canvas>
    <div id="cr-mult">x1.00</div>
    <div id="cr-win"></div>
  </div>
  <div id="cr-chips"></div>
  <div id="cr-timerline"><span id="cr-timer">—</span><div id="cr-timerbar"><div id="cr-timerfill" style="width:0%"></div></div></div>
  <div id="cr-bets"><div class="cb-head"><span>Пользователь</span><span>Коэффициент</span></div><div id="cb-list"></div></div>
  <button id="cr-action" onclick="crashAction()">Отправить ставку</button>
</div>

<div id="bet-modal">
  <div id="bet-card">
    <div id="bet-title"><span>Новая ставка</span><button id="bet-close" onclick="closeBetModal()">✕</button></div>
    <div id="bet-amount"><input type="number" id="bet-input" inputmode="numeric" min="10" max="5000" value="10"><span id="bet-moon">🌙</span></div>
    <div id="bet-chips">
      <button class="bet-chip" onclick="betSet(10)">10</button>
      <button class="bet-chip" onclick="betAdd(100)">+ 100</button>
      <button class="bet-chip" onclick="betAdd(500)">+ 500</button>
      <button class="bet-chip" onclick="betAdd(2500)">+ 2 500</button>
    </div>
    <div id="bet-hint">от 10 лун · максимум 5 000 лун</div>
    <div id="bet-auto">
      <div class="bet-auto-label"><div id="bet-auto-check" class="on" onclick="toggleAuto()">✓</div>Авто вывод</div>
      <div id="auto-stepper">
        <button class="stepper-btn" onclick="autoStep(-1)">−</button>
        <span id="auto-x">x 1.50</span>
        <button class="stepper-btn" onclick="autoStep(1)">+</button>
      </div>
    </div>
    <button id="bet-submit" onclick="submitBet()">Отправить ставку</button>
  </div>
</div>

<div id="promo" class="modal">
  <button class="close-modal" onclick="closeModal('promo')">✕</button>
  <div class="modal-header" style="color:#ff7ad9">🎟 Промокод</div>
  <div class="modal-sub">Введи промокод и получи луны. Один код работает один раз на игрока.</div>
  <div style="display:flex;gap:8px;align-items:center;justify-content:center;width:100%;max-width:350px;margin:16px 0">
    <input id="promo-input" inputmode="text" maxlength="20" placeholder="ВВЕДИ КОД">
    <button class="card-btn" style="background:#c2185b;padding:14px 16px;font-size:14px" onclick="activatePromo()">Активировать</button>
  </div>
  <div id="promo-status" style="color:#8aa;font-size:12px;text-align:center"></div>
</div>

<div id="admin" class="modal">
  <button class="close-modal" onclick="closeModal('admin')">✕</button>
  <div class="modal-header" style="color:#e74c3c">🔔 Заявки игроков</div>
  <div class="modal-sub">Видно имя игрока и его @юзернейм. Кнопка «Написать» открывает чат с ним в Telegram.</div>
  <button class="btn btn-teal" style="max-width:200px;padding:8px;font-size:13px" onclick="fetchRequests(true)">🔄 Обновить</button>
  <div id="admin-container" style="width:100%;display:flex;flex-direction:column;align-items:center;margin-top:10px"></div>
</div>

<div id="inventory" class="modal">
  <button class="close-modal" onclick="closeModal('inventory')">✕</button>
  <div class="modal-header" style="color:#27ae60">🎒 Инвентарь</div>
  <div class="modal-sub">«Вывести» — заявка админу, подарок придёт в Telegram. «Продать» — сразу звёзды.</div>
  <div id="inv-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<div id="gifts-shop" class="modal">
  <button class="close-modal" onclick="closeModal('gifts-shop')">✕</button>
  <div class="modal-header" style="color:#e74c3c">🎁 Подарки и вывод</div>
  <div class="modal-sub">Купи подарок лунами → он в инвентаре. Оттуда вывести (заявка админу) или продать за звёзды.</div>
  <div id="gifts-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<div id="topup" class="modal">
  <button class="close-modal" onclick="closeModal('topup')">✕</button>
  <div class="modal-header" style="color:#f1c40f">⭐ Пополнить звёзды</div>
  <div class="modal-sub">От 10 до 200 ⭐ за раз. Счёт Telegram Stars откроется прямо здесь, в игре.</div>
  <div id="topup-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<div id="upgrades" class="modal">
  <button class="close-modal" onclick="closeModal('upgrades')">✕</button>
  <div class="modal-header" style="color:#34495e">🔨 Прокачка</div>
  <div id="upg-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<div id="quests" class="modal">
  <button class="close-modal" onclick="closeModal('quests')">✕</button>
  <div class="modal-header" style="color:#16a085">📜 Квесты дня</div>
  <div class="modal-sub">Обновление каждый день в 00:00 по МСК.</div>
  <div id="quests-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<div id="stats" class="modal">
  <button class="close-modal" onclick="closeModal('stats')">✕</button>
  <div class="modal-header" style="color:#f1c40f">📊 Статистика</div>
  <div id="stats-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<div id="leaderboard" class="modal">
  <button class="close-modal" onclick="closeModal('leaderboard')">✕</button>
  <div class="modal-header" style="color:#f1c40f">🏆 Лидеры</div>
  <div id="lb-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<canvas id="game"></canvas>
<div id="runner-hud">
  <div class="rh-line rh-score" id="rh-score">🏆 Счёт: 0</div>
  <div class="rh-line rh-best" id="rh-best">Рекорд: 0</div>
  <div class="rh-line rh-moons" id="rh-moons">🌙 0</div>
</div>
<div id="game-over">
  <h2 style="color:#e74c3c">💥 Врезался!</h2>
  <p id="final-score" style="font-weight:bold;font-size:18px"></p>
  <button class="btn btn-red" onclick="restartRunner()">Ещё раз</button>
  <button class="btn" style="background:#333" onclick="exitRunner()">В меню</button>
</div>

<div id="toast"></div>
<script>
const $=id=>document.getElementById(id);
let DPR=1;
const tg=(window.Telegram&&window.Telegram.WebApp)?window.Telegram.WebApp:{expand(){},ready(){},showAlert:(m)=>{alert(m)},openTelegramLink:(u)=>{window.open(u,'_blank')},openInvoice:()=>{},HapticFeedback:{impactOccurred(){},notificationOccurred(){}}};
try{tg.expand();tg.ready();
if(tg.setBackgroundColor)tg.setBackgroundColor('#141a22');
if(tg.setHeaderColor)tg.setHeaderColor('#141a22')}catch(e){}
const BOT_USERNAME="MishkaRunGame_bot";
const API="https://mishka-final-mishka-bot.mia0.amvera.tech";
const ADMIN_ID="8834515141";
let toastTimer=null;
function toast(t,e){const el=$('toast');if(!el)return;el.innerText=t;el.className=e?'err':'';el.style.display='block';clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.style.display='none',e?3500:2400)}
window.addEventListener('error',e=>{console.error(e.error||e.message)});
window.addEventListener('unhandledrejection',e=>{console.error(e.reason)});
function escH(s){return String(s||'').replace(/[&<>"]/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]))}
function openChat(u){try{tg.openTelegramLink('https://t.me/'+String(u).replace(/^@/,''))}catch(e){}}

// ===== ЗВУК =====
let audioCtx=null;
function getAudio(){if(!audioCtx){try{audioCtx=new(window.AudioContext||window.webkitAudioContext)()}catch(e){}}if(audioCtx&&audioCtx.state==='suspended')audioCtx.resume();return audioCtx}
function tone(f,ty,v,d,w){const c=getAudio();if(!c)return;const t=c.currentTime+(w||0);
const o=c.createOscillator(),g=c.createGain();o.type=ty;o.frequency.value=f;
g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(v,t+.01);
g.gain.exponentialRampToValueAtTime(.0001,t+d);o.connect(g);g.connect(c.destination);o.start(t);o.stop(t+d+.05)}
function toneSlide(f1,f2,ty,v,d,w){const c=getAudio();if(!c)return;const t=c.currentTime+(w||0);
const o=c.createOscillator(),g=c.createGain();o.type=ty;o.frequency.setValueAtTime(f1,t);o.frequency.exponentialRampToValueAtTime(f2,t+d);
g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.0001,t+d);o.connect(g);g.connect(c.destination);o.start(t);o.stop(t+d+.05)}
function noise(v,d,w){const c=getAudio();if(!c)return;const t=c.currentTime+(w||0);
const len=Math.max(1,Math.floor(c.sampleRate*d)),buf=c.createBuffer(1,len,c.sampleRate),ch=buf.getChannelData(0);
for(let i=0;i<len;i++)ch[i]=(Math.random()*2-1)*(1-i/len);
const s=c.createBufferSource();s.buffer=buf;const g=c.createGain();g.gain.value=v;
const f=c.createBiquadFilter();f.type='lowpass';f.frequency.value=900;
s.connect(f);f.connect(g);g.connect(c.destination);s.start(t)}
function sfx(k){try{if(!sound.on)return;
if(k==='click'){tone(520,'sine',.10,.06);tone(780,'sine',.06,.05,.03)}
else if(k==='jump'){toneSlide(300,540,'sine',.08,.18);toneSlide(150,260,'triangle',.05,.18)}
else if(k==='moon'){tone(980,'triangle',.12,.07);tone(1470,'sine',.10,.12,.05);tone(1960,'sine',.06,.16,.10)}
else if(k==='boom'){noise(.55,.9);tone(90,'sawtooth',.4,.6);tone(48,'sine',.45,1.2);toneSlide(700,26,'sine',.3,.9);noise(.3,.35,.05)}
else if(k==='thunder'){noise(.22,.9);tone(48,'sine',.22,1.3);tone(36,'sine',.15,1.8,.25)}
else if(k==='launch'){noise(.2,.8);toneSlide(60,320,'sawtooth',.18,1.1);toneSlide(110,520,'triangle',.12,1.2);noise(.12,1.4,.1)}
else if(k==='tick'){tone(880,'sine',.08,.05)}
else if(k==='go'){[660,880,1320].forEach((f,i)=>tone(f,'square',.1,.09,i*.07))}
else if(k==='cash'){[784,1046,1318,1568].forEach((f,i)=>tone(f,'sine',.16,.2,i*.07));tone(2093,'sine',.08,.3,.3)}
else if(k==='shield'){tone(587,'sine',.13,.16);tone(880,'sine',.13,.2,.08)}
else if(k==='win'){[523,659,784,1046,1318].forEach((f,i)=>tone(f,'triangle',.15,.2,i*.09))}
else if(k==='gift'){[659,784,988,1318].forEach((f,i)=>tone(f,'sine',.14,.3,i*.12))}
}catch(e){}}
function haptic(k){try{if(k==='heavy')tg.HapticFeedback.impactOccurred('heavy');else if(k==='light')tg.HapticFeedback.impactOccurred('light');else tg.HapticFeedback.notificationOccurred('success')}catch(e){}}

// ===== ГУЛ ДВИГАТЕЛЯ =====
let crEngine=null;
function engineStart(){engineStop();if(!sound.on)return;const c=getAudio();if(!c)return;
try{const o=c.createOscillator(),g=c.createGain(),f=c.createBiquadFilter();
o.type='sawtooth';o.frequency.value=52;f.type='lowpass';f.frequency.value=230;
g.gain.value=0;g.gain.setTargetAtTime(.05,c.currentTime,.35);
o.connect(f);f.connect(g);g.connect(c.destination);o.start();crEngine={o,g}}catch(e){}}
function engineStop(){if(!crEngine)return;try{if(audioCtx)crEngine.g.gain.setTargetAtTime(0,audioCtx.currentTime,.12);const o=crEngine.o;setTimeout(()=>{try{o.stop()}catch(e){}},450)}catch(e){}crEngine=null}

// ===== ЗВУК ДОЖДЯ =====
let rainNode=null;
function startRainAudio(){stopRainAudio();if(!sound.on)return;const c=getAudio();if(!c)return;
try{const len=c.sampleRate*2,buf=c.createBuffer(1,len,c.sampleRate),ch=buf.getChannelData(0);
for(let i=0;i<len;i++)ch[i]=(Math.random()*2-1)*.6;
const s=c.createBufferSource();s.buffer=buf;s.loop=true;
const lp=c.createBiquadFilter();lp.type='lowpass';lp.frequency.value=1500;
const hp=c.createBiquadFilter();hp.type='highpass';hp.frequency.value=250;
const g=c.createGain();g.gain.value=0;g.gain.setTargetAtTime(.11,c.currentTime,.6);
s.connect(lp);lp.connect(hp);hp.connect(g);g.connect(c.destination);s.start();
rainNode={s,g}}catch(e){}}
function stopRainAudio(){if(!rainNode)return;const c=audioCtx;
try{rainNode.g.gain.setTargetAtTime(0,c.currentTime,.15);const s=rainNode.s;setTimeout(()=>{try{s.stop()}catch(e){}},600)}catch(e){}
rainNode=null}

// ===== МУЗЫКА =====
const MUSIC_CFG={
menu:{step:280,chords:[[220,261.63,329.63],[174.61,220,261.63],[261.63,329.63,392],[196,246.94,293.66]],lead:'sine',lv:.05,ld:.55,kick:false},
runner:{step:150,chords:[[220,261.63,311.13],[196,233.08,293.66],[174.61,207.65,261.63],[196,246.94,293.66]],lead:'sine',lv:.045,ld:.3,kick:false},
crash:{step:170,chords:[[220,277.18,329.63],[246.94,311.13,369.99],[220,277.18,329.63],[196,246.94,293.66]],lead:'triangle',lv:.05,ld:.22,kick:true}};
const sound={on:true},music={mode:null,timer:null,step:0};
function musicTick(){try{const c=getAudio();if(!c||!sound.on||!music.mode)return;
if(c.state!=='running'){c.resume();return}
const cfg=MUSIC_CFG[music.mode];if(!cfg)return;
const ch=cfg.chords[Math.floor(music.step/8)%cfg.chords.length];
const arp=[ch[0],ch[1],ch[2],ch[1],ch[2],ch[0],ch[1],ch[2]];
tone(arp[music.step%8],cfg.lead,cfg.lv,cfg.ld,0,.06);
if(cfg.kick){if(music.step%4===0)tone(ch[0]/2,'square',.07,.16);if(music.step%8===0)tone(90,'sine',.12,.08)}
else if(music.step%8===0)tone(ch[0]/2,'sine',.07,1.6,0,.1);
music.step++}catch(e){}}
function setMusic(m){if(music.mode===m)return;clearInterval(music.timer);music.timer=null;music.mode=m;music.step=0;if(m&&sound.on){getAudio();music.timer=setInterval(musicTick,MUSIC_CFG[m].step)}}
function musicStop(){clearInterval(music.timer);music.timer=null;music.mode=null}
function toggleSound(){sound.on=!sound.on;state.musicOn=sound.on;saveState();
if(!sound.on){musicStop();stopRainAudio();engineStop()}
else{if(music.mode)setMusic(music.mode);if(isRunner)startRainAudio()}}
['touchstart','mousedown','keydown'].forEach(ev=>document.addEventListener(ev,()=>getAudio(),{passive:true}));
document.addEventListener('visibilitychange',()=>{if(document.hidden){musicStop();stopRainAudio();engineStop();if(isRunner&&!rOver)paused=true}else{if(isRunner&&!rOver){paused=false;if(sound.on){if(!music.mode)setMusic('runner');startRainAudio()}}else if(!isRunner&&sound.on){if(!music.mode)setMusic('menu')}}});

// ===== СОСТОЯНИЕ =====
let state=null;
try{state=JSON.parse(localStorage.getItem('mishkaV16'))}catch(e){}
if(!state)state={wallet:0,stars:0,best:0,musicOn:true,lastDaily:'',dailyClaimed:'',streak:0};
if(!Array.isArray(state.inv))state.inv=[];
if(!Array.isArray(state.pendingMine))state.pendingMine=[];
if(!state.quests)state.quests={date:'',prog:{},claimed:{}};
if(!state.upgrades)state.upgrades={magnet:0,shield:0};
if(!state.stats)state.stats={games:0,moonsEarned:0,crashWins:0,maxMult:0};
sound.on=state.musicOn!==false;

const myUid=()=>{const u=tg.initDataUnsafe&&tg.initDataUnsafe.user;return u?String(u.id):'0'};
const myName=()=>{const u=tg.initDataUnsafe&&tg.initDataUnsafe.user;if(!u)return'игрок';return u.username?'@'+u.username:(u.first_name||'игрок')};
function isAdmin(){return myUid()===ADMIN_ID}
function mskDay(){return new Date(Date.now()+3*3600000).toISOString().slice(0,10)}
function mskLeft(){const now=new Date(Date.now()+3*3600000);const ms=now.getUTCHours()*3600000+now.getUTCMinutes()*60000+now.getUTCSeconds()*1000;return 86400000-ms}

let syncDirty=false;
function saveState(){try{localStorage.setItem('mishkaV16',JSON.stringify(state))}catch(e){}syncDirty=true;updateHUD()}
function magnetRadius(){return 120+(state.upgrades.magnet||0)*18}
function updateHUD(){$('wallet').innerText=state.wallet;
const cw=$('cb-wallet');if(cw)cw.innerText=state.wallet;
$('rec-line').innerText='🌙 Рекорд забега: '+Math.floor(state.best||0);
const ab=$('admin-btn');if(ab)ab.style.display=isAdmin()?'block':'none'}

async function apiPost(ep,body){try{const r=await fetch(API+ep,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});return await r.json()}catch(e){return null}}
async function apiGet(ep){try{const r=await fetch(API+ep);return await r.json()}catch(e){return null}}

// Во время краша баланс меняет ТОЛЬКО сервер — локальный не отправляем.
async function syncToServer(){try{if(!tg.initData)return;
if(isCrash)return;
const res=await fetch(API+'/api/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({initData:tg.initData,wallet:state.wallet,stars:state.stars,best:state.best,gifts:state.inv.map(x=>x.g),skins:['bear'],currentSkin:'bear',requests:state.pendingMine||[]})});const d=await res.json();
if(d.ok&&d.you){['wallet','stars','best'].forEach(k=>{const sv=(d.you[k]||0);if(sv!==(state[k]||0)){state[k]=sv}});
if(Array.isArray(d.grant)){let got=[];
d.grant.forEach(g=>{if(g.type==='coins'){state.wallet+=g.n;got.push('+'+g.n+' 🌙')}
else if(g.type==='stars'){state.stars+=g.n;got.push('+'+g.n+' ⭐')}})
if(got.length){toast(got.join(' · '));sfx('cash')}}
state.pendingMine=[];syncDirty=false;saveState()}}catch(e){}}
// пульс изменений + тихий пульс онлайна каждые 25 с (сидишь в игре — ты онлайн)
setInterval(()=>{if(syncDirty)syncToServer()},15000);
setInterval(()=>{if(!isCrash)syncToServer()},25000);

function closeModal(id){$(id).style.display='none';sfx('click')}

// ===== ПОПОЛНЕНИЕ =====
function topUpStars(){sfx('click');
const c=$('topup-container');c.innerHTML='';
[10,25,50,100,200].forEach(n=>{
c.innerHTML+=`<div class="card"><div style="font-size:26px">⭐</div>
<div class="card-info">Пополнить на ${n} ⭐</div>
<button class="card-btn" style="background:#f39c12;color:#000" onclick="doTopup(${n})">Купить</button></div>`});
$('topup').style.display='flex'}
async function doTopup(n){
if(n<10||n>200){tg.showAlert('Можно от 10 до 200 ⭐ за раз');haptic('heavy');return}
toast('Открываю счёт оплаты…');
const r=await apiPost('/api/topup',{initData:tg.initData||'',stars:n});
if(r&&r.ok&&r.invoice){try{tg.openInvoice(r.invoice);return}catch(e){}}
tg.showAlert('Сервер оплаты недоступен. Попробуй позже.');haptic('heavy')}

// ===== ПРОМОКОД =====
function renderPromo(){sfx('click');
const p=$('promo-input');if(p)p.value='';
const st=$('promo-status');if(st)st.innerText='';
$('promo').style.display='flex'}
async function activatePromo(){sfx('click');
const inp=$('promo-input');if(!inp)return;
const code=(inp.value||'').trim().toUpperCase();
if(!code){toast('Впиши промокод',true);haptic('heavy');return}
const st=$('promo-status');if(st)st.innerText='Активирую…';
const r=await apiPost('/api/promo',{initData:tg.initData||'',code:code});
if(r&&r.ok){state.wallet+=r.reward;saveState();syncToServer();
if(st)st.innerText='✅ Активировано: +'+r.reward+' 🌙';
toast('🎉 Промокод активирован! +'+r.reward+' 🌙');sfx('gift');haptic('success');
inp.value='';updateHUD()}
else{const er=r&&r.error;const msg=er==='used'?'Ты уже активировал этот код':(er==='max'?'Активации закончились':(er==='nocode'?'Промокод не найден':'Сервер недоступен'));
if(st)st.innerText='❌ '+msg;toast(msg,true);haptic('heavy')}}

// ===== КВЕСТЫ =====
const questsData=[
{id:'moons',emoji:'🌙',name:'Собери 60 лун за день',goal:60,rStars:3},
{id:'runs',emoji:'🏃',name:'Сделай 8 забегов',goal:8,rStars:2}];
function ensureQuestDay(){const d=mskDay();if(state.quests.date!==d)state.quests={date:d,prog:{},claimed:{}}}
function qAdd(id,n){ensureQuestDay();if(!questsData.find(q=>q.id===id))return;state.quests.prog[id]=(state.quests.prog[id]||0)+n;saveState()}
function renderQuests(){sfx('click');ensureQuestDay();const c=$('quests-container');c.innerHTML='';
const left=mskLeft(),h=Math.floor(left/3600000),m=Math.floor(left%3600000/60000);
c.innerHTML+=`<div style="color:#667;font-size:11px;margin-bottom:6px;text-align:center">Смена через ${h}ч ${m}м (00:00 МСК)</div>`;
questsData.forEach(q=>{const p=Math.min(state.quests.prog[q.id]||0,q.goal);
const done=p>=q.goal,claimed=state.quests.claimed[q.id],pct=Math.floor(p/q.goal*100);
c.innerHTML+=`<div class="card${done&&!claimed?' me':''}"><div style="font-size:22px">${q.emoji}</div>
<div class="card-info">${q.name}<br>
<div class="prog-bar"><div class="prog-fill" style="width:${pct}%"></div></div>
<span style="font-size:11px;color:#8aa">${p}/${q.goal} · награда ⭐ ${q.rStars}</span></div>
<button class="card-btn" style="background:${claimed?'#333':(done?'#27ae60':'#555')}" ${claimed||!done?'disabled':''} onclick="claimQuest('${q.id}')">${claimed?'✓':(done?'Забрать':'В процессе')}</button></div>`});
$('quests').style.display='flex'}
function claimQuest(id){sfx('click');ensureQuestDay();
const q=questsData.find(x=>x.id===id);if(!q)return;
if(state.quests.claimed[id]){toast('Уже забрано',true);return}
if((state.quests.prog[id]||0)<q.goal){toast('Квест ещё не выполнен',true);haptic('heavy');return}
state.quests.claimed[id]=true;state.stars+=q.rStars;
saveState();syncToServer();toast('📜 Квест выполнен! +'+q.rStars+' ⭐');sfx('cash');haptic('success');renderQuests()}

// ===== ПОДАРКИ =====
const giftsData=[
{id:'tg15',emoji:'🧸',name:'Мишка',stars:15,coins:3000},
{id:'tg25',emoji:'🎁',name:'Подарочек',stars:25,coins:5000}];
function renderGifts(){sfx('click');const c=$('gifts-container');c.innerHTML='';
giftsData.forEach(g=>{
c.innerHTML+=`<div class="card"><div style="font-size:30px">${g.emoji}</div>
<div class="card-info">${g.name} (${g.stars} ⭐)<br>
<span style="font-size:11px;color:#8aa">продажа: ${g.stars} ⭐ · вывод: заявка админу</span><br>
<span style="color:#f1c40f;font-size:12px">🌙 ${g.coins}</span></div>
<button class="card-btn" style="background:#e74c3c" onclick="buyGift('${g.id}')">Купить</button></div>`});
$('gifts-shop').style.display='flex'}
async function buyGift(id){sfx('click');const g=giftsData.find(x=>x.id===id);if(!g)return;
if(state.wallet<g.coins){tg.showAlert(`Не хватает лун! Нужно 🌙 ${g.coins}, у тебя 🌙 ${state.wallet}.`);haptic('heavy');return}
toast('Оформляю покупку…');
const r=await apiPost('/api/buygift',{initData:tg.initData||'',gift:id});
if(r&&r.ok&&r.wallet!=null){
state.wallet=r.wallet;state.inv.push({g:id,ts:Date.now()});
saveState();syncToServer();
toast(`${g.emoji} ${g.name} куплен! Админ получил уведомление`);sfx('gift');haptic('success')}
else{state.wallet-=g.coins;state.inv.push({g:id,ts:Date.now()});saveState();syncToServer();
toast(`${g.emoji} ${g.name} куплен (офлайн-режим)`);sfx('gift');haptic('success')}}
function renderInventory(){sfx('click');const c=$('inv-container');c.innerHTML='';
if(!state.inv.length)c.innerHTML='<div style="color:#667;font-size:13px;text-align:center;margin-top:10px">Пока пусто. Купи подарок в «Подарках» 🎁</div>';
state.inv.forEach((it,i)=>{const g=giftsData.find(x=>x.id===it.g);if(!g)return;
c.innerHTML+=`<div class="card"><div style="font-size:28px">${g.emoji}</div>
<div class="card-info">${g.name}<br><span style="font-size:11px;color:#8aa">продать ${g.stars} ⭐ · вывести (админ пришлёт в Telegram)</span></div>
<div style="display:flex;gap:4px;flex-shrink:0">
<button class="card-btn" style="background:#e67e22" onclick="withdrawGift(${i})">Вывести</button>
<button class="card-btn" style="background:#f39c12;color:#000" onclick="sellGift(${i})">Продать</button></div></div>`});
$('inventory').style.display='flex'}
function withdrawGift(i){const it=state.inv[i];if(!it)return;
state.inv.splice(i,1);state.pendingMine.push({type:'gift',id:it.g,ts:Date.now()});
saveState();syncToServer();toast('💸 Заявка на вывод отправлена! Админ увидит её в боте и пришлёт подарок в чат.');sfx('cash');renderInventory()}
function sellGift(i){const it=state.inv[i];if(!it)return;const g=giftsData.find(x=>x.id===it.g);if(!g)return;
state.inv.splice(i,1);state.stars+=g.stars;
saveState();syncToServer();toast(`💰 Продано за ${g.stars} ⭐!`);sfx('cash');renderInventory()}

// ===== ЗАЯВКИ АДМИНА =====
async function fetchRequests(manual){if(!isAdmin())return;
const r=await apiGet('/api/requests?admin='+ADMIN_ID);
const c=$('admin-container');c.innerHTML='';
if(!r||!r.ok){c.innerHTML='<div style="color:#e74c3c;font-size:13px">Сервер недоступен</div>';if(manual)toast('Сервер недоступен',true);return}
if(!r.list||!r.list.length){c.innerHTML='<div style="color:#667;font-size:13px">Заявок нет 🎉</div>';return}
const seen=new Set();
r.list.forEach(q=>{
const key=q.id||`${q.uid}_${q.n||q.gift}`;
if(seen.has(key))return;seen.add(key);
const who=escH(q.name||'игрок');
const un=escH(q.username||'');
const what=q.type==='stars'?('💸 '+escH(String(q.n||''))+' ⭐'):(q.type==='buy'?('🛒 Купил '+escH(q.gift||'подарок')+' за '+escH(String(q.n||0))+' 🌙'):('🎁 '+escH(q.gift||q.label||'подарок')));
c.innerHTML+=`<div class="card"><div class="card-info">${who}${un?` <span style="color:#8ab4f8">${un}</span>`:''}<br>
<span style="font-size:11px;color:#8aa">${what} · ID ${escH(String(q.uid||''))}</span></div>
${q.username?`<button class="card-btn" style="background:#2f7fd4" onclick="openChat('${un}')">💬 Написать</button>`:''}
<button class="card-btn" style="background:#27ae60" onclick="doneReq('${q.id}')">✓</button></div>`})}
async function doneReq(id){await apiPost('/api/requests/done',{id:id});sfx('click');toast('✓ Отмечено выполненным');fetchRequests(true)}
function renderAdmin(){sfx('click');fetchRequests(true);$('admin').style.display='flex'}

// ===== ЛИДЕРЫ =====
async function openLeaderboard(){sfx('click');$('leaderboard').style.display='flex';
const c=$('lb-container');c.innerHTML='<div style="color:#667;font-size:13px">Загружаю…</div>';
const r=await apiGet('/api/leaderboard');
if(!r||!r.ok||!r.top){c.innerHTML='<div style="color:#e74c3c;font-size:13px">Сервер недоступен</div>';return}
const onlineNames=(r.top||[]).filter(p=>p.online).map(p=>p.name).slice(0,10);
c.innerHTML=`<div style="text-align:center;margin-bottom:8px"><span style="color:#4cd137;font-weight:bold">🟢 Онлайн: ${r.online!=null?r.online:'—'}</span> · <span style="color:#8ab4f8;font-weight:bold">👥 Всего: ${r.total!=null?r.total:r.top.length}</span></div>`;
if(onlineNames.length)c.innerHTML+=`<div style="color:#4cd137;font-size:12px;text-align:center;margin-bottom:8px">Сейчас в сети: ${onlineNames.map(escH).join(', ')}</div>`;
r.top.forEach((p,i)=>{
const medal=i===0?'🥇':(i===1?'🥈':(i===2?'🥉':''));
const me=String(p.id)===myUid(),online=!!p.online;
c.innerHTML+=`<div class="card${me?' me':''}" style="flex-direction:column;align-items:center;gap:4px">
<div style="display:flex;align-items:center;gap:8px">${medal?`<span style="font-size:20px">${medal}</span>`:`<span style="font-size:16px;color:#8aa">${i+1}</span>`}
<span style="font-size:15px">${online?'🟢 ':''}${escH(p.name)}${me?' <span style="color:#f1c40f">(ты)</span>':''}</span></div>
<div style="color:#f1c40f;font-weight:bold;font-size:13px">Рекорд: ${p.best||0} · 🌙 ${p.wallet||0}</div></div>`})}

// ===== ПРОКАЧКА =====
const UPGRADES=[
{id:'magnet',emoji:'🧲',name:'Магнит лун',desc:'+18 к радиусу притяжения лун',max:5,base:500},
{id:'shield',emoji:'🛡',name:'Щит',desc:'+8% шанс стартового щита',max:4,base:1200}];
function upgCost(u){const lv=state.upgrades[u.id]||0;return Math.round(u.base*Math.pow(2.2,lv))}
function renderUpgrades(){sfx('click');const c=$('upg-container');c.innerHTML='';
UPGRADES.forEach(u=>{const lv=state.upgrades[u.id]||0,maxed=lv>=u.max,cost=upgCost(u);
c.innerHTML+=`<div class="card"><div style="font-size:24px">${u.emoji}</div>
<div class="card-info">${u.name} · ур. ${lv}/${u.max}<br><span style="font-size:11px;color:#8aa">${u.desc}</span><br>
<span style="color:#f1c40f;font-size:12px">🌙 ${cost}</span></div>
<button class="card-btn" style="background:${maxed?'#333':'#34495e'}" ${maxed?'disabled':''} onclick="buyUpgrade('${u.id}')">${maxed?'MAX':'Улучшить'}</button></div>`});
$('upgrades').style.display='flex'}
function buyUpgrade(id){sfx('click');const u=UPGRADES.find(x=>x.id===id);if(!u)return;
const lv=state.upgrades[id]||0;
if(lv>=u.max){toast('Максимальный уровень',true);return}
const cost=upgCost(u);
if(state.wallet<cost){tg.showAlert(`Не хватает лун! Нужно 🌙 ${cost}, у тебя 🌙 ${state.wallet}.`);haptic('heavy');return}
state.wallet-=cost;state.upgrades[id]=lv+1;
saveState();syncToServer();toast(`${u.emoji} ${u.name} → ур. ${lv+1}!`);sfx('cash');haptic('success');renderUpgrades()}

// ===== БОНУС ДНЯ =====
function dailyBonus(){sfx('click');
const d=mskDay();
if(state.lastDaily!==d){state.lastDaily=d;state.streak=(state.streak||0)+1}
if(state.dailyClaimed===d){toast('🎁 Бонус уже получен, приходи завтра!',true);return}
const streak=Math.min(state.streak||1,7);
const moons=2*streak;
state.wallet+=moons;state.dailyClaimed=d;
if(streak===7){state.stars+=2;toast(`🎁 Бонус: +${moons} 🌙 и +2 ⭐! Серия 7 дней — максимум!`)}
else toast(`🎁 Бонус дня: +${moons} 🌙 · серия ${streak}/7 дней`);
sfx('cash');haptic('success');saveState();syncToServer()}

// ===== СТАТИСТИКА =====
function renderStats(){sfx('click');const c=$('stats-container');const s=state.stats;
const rows=[['Забегов сыграно',s.games],['Лун собрано','🌙 '+s.moonsEarned],
['Рекорд забега',Math.floor(state.best||0)],['Побед в краше',s.crashWins||0],
['Лучший множитель','x'+(s.maxMult||0).toFixed(2)]];
c.innerHTML=rows.map(r=>`<div class="stat-row"><span>${r[0]}</span><b>${r[1]}</b></div>`).join('');
$('stats').style.display='flex'}

// ===== ПРИГЛАЩЕНИЕ =====
function inviteFriend(){sfx('click');
const link='https://t.me/'+BOT_USERNAME+'?start='+myUid();
const txt='Заходи в Мишку 🐻 — собираем луны и ловим ракету!';
try{tg.openTelegramLink('https://t.me/share/url?url='+encodeURIComponent(link)+'&text='+encodeURIComponent(txt))}
catch(e){toast('Ссылка: '+link)}}
// =========================================================
// КРАШ v21 — сервер решает всё, клиент только показывает.
// bet: таймер ВЕДЁТСЯ ТОЛЬКО СЕРВЕРОМ (crS.left).
// fly: икс растёт по СЕРВЕРНОМУ темпу (rate). Взрыв строго по
// времени сервера — низкие иксы (1.01–1.10) летят медленно
// минимум 3 секунды, высокие ускоряются. Взрыв — один на раунд
// (память crBoomedIdx): перезаход в краш НЕ переигрывает взрыв.
// =========================================================
const ccv=$('cr-canvas'),cctx=ccv.getContext('2d');
let cW=340,cH=300;
const CR_GROWTH=0.06;      // запасной темп, пока сервер не прислал свой
const BET_MIN=10,BET_MAX=5000;
let isCrash=false,crS=null;
let crPhase='bet',crIdx=-1,crMult=1,crRate=CR_GROWTH;
let crBet=0,crPlaced=false,crCashed=false,crFrozen=0;
let crAutoOn=true,crAutoX=1.5,crBetAuto=null,crAutoPending=false;
let crStars=[],crShake=0,crFlash=0;
let crShards=[],crTrail=[],crSparks=[],crSmoke=[],crFloat=null;
let crSyncLocal=0,crPollBusy=false,crSawFly=false;
let crBoomAnim=0,crBoomT=0,crBoomX=0,crBoomedIdx=-1;
let crBoomPX=0,crBoomPY=0;
let crIgnite=0,crLastSec=-1;
let crRows=[],crLastFeedT=0;
let crRocketX=0,crRocketY=0;

function resizeCrash(){cW=ccv.clientWidth||340;cH=ccv.clientHeight||300;
ccv.width=cW*DPR;ccv.height=cH*DPR;cctx.setTransform(DPR,0,0,DPR,0,0);
crStars=[];for(let i=0;i<70;i++)crStars.push({x:Math.random()*cW,y:Math.random()*cH,r:.3+Math.random()*1.3,p:Math.random()*6.28,z:.3+Math.random()*.9})}

function openCrash(){sfx('click');
$('menu').style.display='none';$('crash-screen').style.display='flex';
isCrash=true;crS=null;crIdx=-1;crPhase='bet';crMult=1;crRate=CR_GROWTH;crPlaced=false;crCashed=false;crFrozen=0;
crBetAuto=null;crAutoPending=false;crSawFly=false;
crStars=[];crShards=[];crTrail=[];crSparks=[];crSmoke=[];crShake=0;crFlash=0;
crBoomAnim=0;crBoomT=0;crIgnite=0;crFloat=null;crRows=[];
resizeCrash();
$('bet-auto-check').className=crAutoOn?'on':'';
$('bet-auto-check').innerText=crAutoOn?'✓':'';
$('auto-x').innerText='x '+crAutoX.toFixed(2);
setMusic('crash');updateHUD();crashPoll()}
function exitCrash(){isCrash=false;engineStop();
$('crash-screen').style.display='none';$('menu').style.display='flex';
setMusic('menu');updateHUD();syncToServer()}

function triggerBoom(x,roundIdx,silent){if(crBoomAnim)return;
if(roundIdx!=null&&roundIdx===crBoomedIdx)return;
crBoomAnim=1;crBoomT=0;crBoomX=Number(x||0);
crBoomedIdx=(roundIdx!=null)?roundIdx:crIdx;
crBoomPX=crRocketX;crBoomPY=crRocketY;
crShake=16;crFlash=.75;engineStop();
if(!silent){sfx('boom');haptic('heavy')}
crShards=[];for(let i=0;i<34;i++){const a=Math.random()*6.28,sp=2+Math.random()*6.5;
crShards.push({x:crBoomPX,y:crBoomPY,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp-2.5,l:44+Math.random()*36,c:i%3===0?'#fff6cf':(i%3===1?'#ffd54a':'#ff8a3c')})}
crSmoke=[];for(let i=0;i<10;i++){crSmoke.push({x:crBoomPX+(Math.random()-.5)*20,y:crBoomPY+(Math.random()-.5)*20,r:8+Math.random()*10,l:50+Math.random()*40})}
crTrail=[];
if(!silent&&crPlaced&&!crCashed){toast('💥 Ракета взорвалась на x'+crBoomX.toFixed(2)+' — ставка сгорела',true)}}

async function crashPoll(){if(crPollBusy||!isCrash)return;crPollBusy=true;
try{const r=await apiPost('/api/crash/state',{initData:tg.initData||''});
if(r&&r.ok){
if(r.idx!==crIdx){crIdx=r.idx;crTrail=[];crIgnite=0;crFloat=null;crLastSec=-1;crSawFly=false}
const prev=crPhase;
crPhase=r.phase==='fly'?'fly':'bet';
if(r.rate!=null)crRate=Number(r.rate)||CR_GROWTH;
if(crPhase==='fly'&&prev!=='fly')crSawFly=true;
// взрыв прошлых раундов НЕ переигрываем: ни при входе, ни при
// перезаходе — взрыв происходит ровно один раз за раунд
if(prev==='fly'&&crPhase==='bet'&&!crBoomAnim&&crBoomedIdx!==r.idx-1)triggerBoom(r.boomX!=null?r.boomX:0,r.idx-1);
crMult=r.mult;
crPlaced=!!r.me;
if(r.me&&r.me.cash){crCashed=true;crFrozen=r.me.mult}
else if(!r.me){crCashed=false;crFrozen=0}
if(r.me&&r.me.auto!=null)crBetAuto=r.me.auto;
crS=r;crSyncLocal=Date.now();
if(r.wallet!=null){state.wallet=r.wallet;saveState()}
const oc=$('cr-online');if(oc)oc.innerText='🟢 Онлайн: '+(r.online||0)+' 👥';
renderChips(r.hist||[]);
crRows=(r.bets||[]).map(b=>({name:b.name,uid:b.uid,amt:b.amt,cash:b.cash,mlt:b.mult,mine:b.uid===myUid()}));
if(crPhase==='fly'&&prev!=='fly'){
// звук «полёт» только на НОВОМ старте (не при входе посреди раунда)
if(r.t<400){sfx('launch');haptic('light');crIgnite=1}
engineStart();crLastSec=-1;
if($('bet-modal').style.display==='flex')closeBetModal()}
if(crPhase==='bet'&&prev==='fly')engineStop();
if(crPhase==='bet'&&prev!=='bet'&&!crBoomAnim)sfx('go');
}}catch(e){}
crPollBusy=false}

function renderChips(arr){const c=$('cr-chips');if(!c)return;
c.innerHTML=arr.map((m,i)=>{const cls=m<2?'lo':(m<3.5?'mid':'hi');
return`<span class="cr-chip ${cls}${i===0?' hot':''}">x${Number(m).toFixed(2)}</span>`}).join('')}

function renderFeedLive(){
if(Date.now()-crLastFeedT<120)return;crLastFeedT=Date.now();
const l=$('cb-list');if(!l)return;
const my=myUid();
const mNow=crPhase==='fly'?crMult:1;
let html='';
(crRows||[]).forEach(x=>{
let mult;
if(x.cash)mult='x'+Number(x.mlt).toFixed(2)+' ✓';
else if(crPhase==='bet')mult='—';
else mult='x'+mNow.toFixed(2);
let pot;
if(crPhase==='bet')pot='🌙 '+x.amt;
else pot='🌙 '+x.amt+' → <span class="pot">'+Math.floor(x.amt*(x.cash?x.mlt:mNow))+' 🌙</span>';
html+=`<div class="cb-row${x.mine?' mine':''}">
<div class="cb-ava" style="background:${x.mine?'#f1c40f':'#333'}">${x.mine?'🐻':'👤'}</div>
<div class="cb-info"><div class="cb-name">${escH(x.name)}${x.mine?' (ты)':''}</div><div class="cb-amt">${pot}</div></div>
<div class="cb-mult${x.cash?' ok':''}">${mult}</div></div>`});
l.innerHTML=html||'<div style="color:#5a7a58;font-size:12px;text-align:center;padding:8px">Ставок пока нет — будь первым! 🚀</div>'}

// ===== МОДАЛКА СТАВКИ =====
const betInput=$('bet-input');
betInput.addEventListener('change',()=>{
let v=parseInt(betInput.value,10);if(isNaN(v))v=BET_MIN;
v=Math.max(BET_MIN,Math.min(BET_MAX,v));betInput.value=v});
function betSet(n){betInput.value=n;sfx('click')}
function betAdd(n){let v=parseInt(betInput.value,10)||0;v=Math.min(BET_MAX,v+n);betInput.value=v;sfx('click')}
function openBetModal(){if(crPhase!=='bet'){toast('Ракета уже в полёте — жди следующего окна',true);return}
if(crPlaced){toast('Ставка на этот раунд уже принята',true);return}
betInput.value=Math.max(BET_MIN,Math.min(BET_MAX,parseInt(betInput.value,10)||BET_MIN));
$('bet-auto-check').className=crAutoOn?'on':'';
$('bet-auto-check').innerText=crAutoOn?'✓':'';
$('auto-x').innerText='x '+crAutoX.toFixed(2);
$('bet-modal').style.display='flex';sfx('click')}
function closeBetModal(){$('bet-modal').style.display='none';sfx('click')}
function toggleAuto(){crAutoOn=!crAutoOn;const c=$('bet-auto-check');
c.className=crAutoOn?'on':'';c.innerText=crAutoOn?'✓':'';sfx('click')}
function autoStep(d){crAutoX=Math.round((crAutoX+d*.1)*10)/10;
if(crAutoX<1.10)crAutoX=1.10;if(crAutoX>4.00)crAutoX=4.00;
$('auto-x').innerText='x '+crAutoX.toFixed(2);sfx('click')}
async function submitBet(){sfx('click');
if(crPhase!=='bet'){toast('Окно ставок закрыто',true);return}
if(crPlaced){toast('Ставка уже принята',true);return}
let amt=parseInt(betInput.value,10);
if(isNaN(amt)){toast('Впиши сумму ставки (10–5000 🌙)',true);haptic('heavy');return}
if(amt<BET_MIN||amt>BET_MAX){toast(`Ставка от ${BET_MIN} до ${BET_MAX} лун`,true);haptic('heavy');return}
toast('Отправляю ставку…');
const r=await apiPost('/api/crash/bet',{initData:tg.initData||'',amount:amt,auto:crAutoOn?crAutoX:null});
if(r&&r.ok){state.wallet=r.wallet;saveState();
crPlaced=true;crBet=amt;crCashed=false;crBetAuto=crAutoOn?crAutoX:null;crAutoPending=false;closeBetModal();
toast(`🌙 Ставка ${amt} принята${crAutoOn?' · авто x'+crAutoX.toFixed(2):''}`);
renderFeedLive()}
else{const er=r&&r.error;
toast(er==='closed'?'Окно ставок закрыто':(er==='already'?'Ставка уже принята':(er==='wallet'?'Не хватает лун (сервер)':'Сервер недоступен')),true);haptic('heavy')}}
function crashAction(){sfx('click');
if(crPhase==='bet')openBetModal();
else if(crPhase==='fly'&&crPlaced&&!crCashed)doCashout(false)}
async function doCashout(isAuto){if(!crPlaced||crCashed||crPhase!=='fly'||crAutoPending)return;
crAutoPending=true;
const payload={initData:tg.initData||'',idx:crIdx};
if(isAuto&&crBetAuto!=null)payload.auto=crBetAuto;
const r=await apiPost('/api/crash/cashout',payload);
crAutoPending=false;
if(r&&r.ok){state.wallet=r.wallet;saveState();
crCashed=true;crFrozen=r.mult;
crSparks=[];for(let i=0;i<22;i++){const a=Math.random()*6.28,sp=1.5+Math.random()*4;
crSparks.push({x:crRocketX,y:crRocketY,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp-1.5,l:30+Math.random()*22,c:i%2?'#f1c40f':'#ffe9a8'})}
crFloat={txt:'+'+r.win+' 🌙',x:crRocketX,y:crRocketY-46,l:60};
toast(`✅ Забрал x${r.mult.toFixed(2)} → +${r.win} 🌙`);sfx('cash');haptic('success');updateHUD()}
else{const er=r&&r.error;
// «nobet»/«closed» при живом полёте = сервер уже засчитал авто —
// показываем «Забрано» молча, без ложного «Не успел»
if(er==='nobet'||er==='closed'){
crCashed=true;crFrozen=Math.round(crMult*100)/100;
const cw=$('cb-wallet');if(cw)cw.innerText=state.wallet}
else toast('Не успел — раунд закончился',true)}}

function crashTick(){if(!isCrash)return;
const now=Date.now();
if(!crPollBusy&&now-crSyncLocal>500)crashPoll();
if(!crS){$('cr-timer').innerText='Подключаюсь…';return}
const el=now-crSyncLocal;
const btn=$('cr-action'),tf=$('cr-timerfill'),mEl=$('cr-mult'),wEl=$('cr-win');
if(crPhase==='bet'){
crMult=1;
// таймер ВЕДЁТСЯ ТОЛЬКО СЕРВЕРОМ: остаток = left минус локальная дельта.
const left=Math.max(0,crS.left-el);
if(left<=0&&!crPollBusy)crashPoll();
$('cr-timer').innerText='⏱ До взлёта осталось '+Math.ceil(left/1000)+' с';
if(tf)tf.style.width=(left/10000*100)+'%';
if(crPlaced){btn.className='cool';btn.innerText='🌙 Ставка '+crBet+' принята'}
else{btn.className='';btn.innerText='Сделать ставку 🌙'}
const sec=Math.ceil(left/1000);
if(sec!==crLastSec&&sec<=5&&sec>0){crLastSec=sec;sfx('tick')}
if(crBoomAnim>0){
mEl.className='boom';
mEl.textContent='💥 x'+crBoomX.toFixed(2);
wEl.textContent=''}
else{
mEl.className=sec<=3?'pulse':'';
mEl.textContent='x1.00';mEl.style.color='#9fd9a0';
wEl.textContent=''}}
else if(crPhase==='fly'){
const cap=(crS.crashAt!=null)?Number(crS.crashAt):999;
// полная длительность полёта раунда по серверному темпу —
// взрыв строго в момент, который знает сервер.
// Низкие иксы (1.01–1.10) летят медленно (сервер даёт минимум 3 с),
// высокие ускоряются — всё по одному серверному времени.
const flyMs=Math.log(Math.max(1.0001,cap))/crRate*1000;
crMult=Math.min(cap,Math.max(1.01,crS.mult*Math.exp(crRate*el/1000)));
// взрыв ТОЛЬКО по времени сервера: полёт отыгрывается целиком
if((crS.t+el)>=flyMs&&crBoomedIdx!==crIdx){
crMult=cap;
crPhase='bet';
crLastSec=-1;
triggerBoom(cap,crIdx);
}else{
if(crPlaced&&!crCashed&&crBetAuto!=null&&crMult>=crBetAuto)doCashout(true);
if(tf)tf.style.width='0%';
$('cr-timer').innerText='🚀 Полёт · забирай до взрыва!';
if(crPlaced&&!crCashed){btn.className='cash';btn.innerText='Забрать x'+crMult.toFixed(2)+' 🌙'}
else if(crCashed){btn.className='cool';btn.innerText='✅ Забрано x'+crFrozen.toFixed(2)}
else{btn.className='cool';btn.innerText='Ракета летит…'}
mEl.className='';mEl.textContent='x'+crMult.toFixed(2);mEl.style.color='#eafaea';
wEl.textContent=crPlaced?(crCashed?('Забрано: x'+crFrozen.toFixed(2)+' → +'+Math.floor(crBet*crFrozen)+' 🌙'):('Можно забрать: '+Math.floor(crBet*crMult)+' 🌙')):'';
if(crTrail.length>36)crTrail.shift();
crTrail.push({x:crRocketX-30,y:crRocketY+16,l:36})}}
crShake*=.9;crFlash=Math.max(0,crFlash-.022);crIgnite=Math.max(0,crIgnite-.03);
crShards.forEach(s=>{s.x+=s.vx;s.y+=s.vy;s.vy+=.15;s.l--});
crShards=crShards.filter(s=>s.l>0);
crSparks.forEach(s=>{s.x+=s.vx;s.y+=s.vy;s.vy+=.06;s.l--});
crSparks=crSparks.filter(s=>s.l>0);
crSmoke.forEach(s=>{s.r+=.5;s.l--});
crSmoke=crSmoke.filter(s=>s.l>0);
crTrail.forEach(p=>{p.l--;p.x-=1.1;p.y+=.5});
crTrail=crTrail.filter(p=>p.l>0);
if(crFloat){crFloat.y-=.7;crFloat.l--;if(crFloat.l<=0)crFloat=null}
if(crBoomAnim>0){crBoomT++;if(crBoomT>110)crBoomAnim=0}
renderFeedLive()}

function updateCrashFx(){crStars.forEach(s=>s.p+=.02+s.z*.03)}

// Ракета: корпус, нос, стабилизаторы, пламя, мишка ВНУТРИ иллюминатора
function drawRocket(c,x,y,tilt,scale){
c.save();c.translate(x,y);c.rotate(tilt);c.scale(scale,scale);
const fl=1+Math.random()*.4;
const fg2=c.createLinearGradient(-26,0,-52*fl,0);
fg2.addColorStop(0,'rgba(255,240,160,.95)');
fg2.addColorStop(.5,'rgba(255,140,40,.75)');
fg2.addColorStop(1,'rgba(255,60,20,0)');
c.fillStyle=fg2;
c.beginPath();c.moveTo(-24,-4);c.quadraticCurveTo(-40,0,-52*fl,0);c.quadraticCurveTo(-40,4,-24,6);c.closePath();c.fill();
c.fillStyle='rgba(255,255,230,.9)';
c.beginPath();c.ellipse(-30,0,9*fl,3,0,0,6.28);c.fill();
const bg2=c.createLinearGradient(0,-12,0,12);
bg2.addColorStop(0,'#5aa7e8');bg2.addColorStop(.5,'#2f6fc0');bg2.addColorStop(1,'#1c4a92');
c.fillStyle=bg2;
c.beginPath();c.ellipse(0,0,30,13,0,0,6.28);c.fill();
c.fillStyle='#eef4ff';
c.beginPath();c.ellipse(12,0,5,12.4,0,0,6.28);c.fill();
c.beginPath();c.ellipse(22,0,3.6,10.5,0,0,6.28);c.fill();
c.fillStyle='#e74c3c';
c.beginPath();c.moveTo(28,-4);c.quadraticCurveTo(40,0,28,5);c.lineTo(28,-4);c.fill();
c.beginPath();c.moveTo(-4,-12);c.lineTo(-14,-24);c.lineTo(-18,-11);c.closePath();c.fill();
c.beginPath();c.moveTo(-4,12);c.lineTo(-14,24);c.lineTo(-18,11);c.closePath();c.fill();
c.save();
c.beginPath();c.arc(4,-2,10.5,0,6.28);c.clip();
c.fillStyle='#0b1a2e';c.fillRect(-8,-14,26,26);
c.font='18px serif';c.textAlign='center';c.textBaseline='middle';
c.fillText('🐻',4,-1);
c.restore();
c.strokeStyle='#eef4ff';c.lineWidth=2.6;
c.beginPath();c.arc(4,-2,10.5,0,6.28);c.stroke();
c.restore()}

function drawCrash(){const c=cctx;if(!c)return;
c.clearRect(0,0,cW,cH);
const bg=c.createRadialGradient(cW*.5,cH*.28,10,cW*.5,cH*.28,cH*1.25);
bg.addColorStop(0,'#183512');bg.addColorStop(.55,'#0a1806');bg.addColorStop(1,'#040a02');
c.fillStyle=bg;c.fillRect(0,0,cW,cH);
const neb=c.createRadialGradient(cW*.75,cH*.6,0,cW*.75,cH*.6,cW*.5);
neb.addColorStop(0,'rgba(90,220,120,.08)');neb.addColorStop(1,'rgba(90,220,120,0)');
c.fillStyle=neb;c.fillRect(0,0,cW,cH);
c.save();
if(crShake>.4)c.translate((Math.random()-.5)*crShake,(Math.random()-.5)*crShake);
const sSpd=crPhase==='fly'?1+Math.min(3,crMult):1;
crStars.forEach(s=>{s.x-=s.z*sSpd*.55;if(s.x<-4)s.x=cW+4;
c.globalAlpha=.25+.55*Math.abs(Math.sin(s.p));
c.fillStyle='#dfffe0';c.beginPath();c.arc(s.x,s.y,s.r,0,6.28);c.fill()});
c.globalAlpha=1;
let rx=cW*.3,ry=cH*.72,tilt=-.18;
if(crPhase==='fly'&&crS&&!crBoomAnim){
const flyT=(crS.t+(Date.now()-crSyncLocal))/1000;
const p=Math.min(1,flyT/22);
rx=cW*.3+(cW*.62)*(1-Math.pow(1-p,1.8));
ry=cH*.72-Math.min(cH*.45,(crMult-1)*cH*.09)+Math.sin(Date.now()*.005)*4;
ry=Math.max(cH*.14,ry);
tilt=-.42+Math.sin(Date.now()*.0038)*.05;
crTrail.forEach(t=>{c.globalAlpha=t.l/50;
c.fillStyle=t.l%3===0?'#ffd54a':'rgba(140,220,150,.8)';
c.beginPath();c.arc(t.x,t.y,3.2*(t.l/36)+.6,0,6.28);c.fill()});
c.globalAlpha=1}
crRocketX=rx;crRocketY=ry;
if(crBoomAnim>0){
const grow=Math.min(1,crBoomT/40);
const fade=crBoomT>60?Math.max(0,1-(crBoomT-60)/50):1;
const fr=34+grow*130;
const a=fade*.95;
const fg3=c.createRadialGradient(crBoomPX,crBoomPY,0,crBoomPX,crBoomPY,fr);
fg3.addColorStop(0,'rgba(255,255,220,'+a+')');
fg3.addColorStop(.45,'rgba(255,150,40,'+a*.85+')');
fg3.addColorStop(1,'rgba(255,60,20,0)');
c.fillStyle=fg3;c.beginPath();c.arc(crBoomPX,crBoomPY,fr,0,6.28);c.fill();
for(let k=0;k<3;k++){const rr=fr*1.2+k*30+crBoomT*2.2;
c.strokeStyle='rgba(255,225,160,'+Math.max(0,a*.6-k*.18)+')';c.lineWidth=Math.max(.5,3-k*.6);
c.beginPath();c.arc(crBoomPX,crBoomPY,rr,0,6.28);c.stroke()}
crShards.forEach(s=>{c.globalAlpha=Math.min(1,s.l/44);
c.fillStyle=s.c;c.fillRect(s.x-2.2,s.y-2.2,4.4,4.4)});
crSmoke.forEach(s=>{c.globalAlpha=Math.min(.4,s.l/120);
c.fillStyle='#666';c.beginPath();c.arc(s.x,s.y-s.r*.4,s.r,0,6.28);c.fill()});
c.globalAlpha=1}
else{
if(crIgnite>0){
c.globalAlpha=crIgnite*.6;
const sg=c.createRadialGradient(rx-30,ry+16,0,rx-30,ry+16,55);
sg.addColorStop(0,'rgba(255,220,150,.9)');sg.addColorStop(1,'rgba(200,200,200,0)');
c.fillStyle=sg;c.beginPath();c.arc(rx-30,ry+16,55,0,6.28);c.fill();
c.globalAlpha=1}
drawRocket(c,rx,ry,tilt,crPhase==='fly'?1+.12*Math.min(1,(crMult-1)):1);
if(crPhase==='bet'&&crIgnite<=0&&crBoomAnim<=0){c.fillStyle='#9fd9a0';c.font='bold 14px Segoe UI';c.textAlign='center';
c.fillText('Ракета на старте',rx,ry+46)}}
crSparks.forEach(s=>{c.globalAlpha=Math.min(1,s.l/28);
c.fillStyle=s.c;c.fillRect(s.x-1.6,s.y-1.6,3.2,3.2)});
c.globalAlpha=1;
if(crFloat){c.globalAlpha=Math.min(1,crFloat.l/30);
c.fillStyle='#f1c40f';c.font='900 20px Segoe UI';c.textAlign='center';
c.fillText(crFloat.txt,crFloat.x,crFloat.y);c.globalAlpha=1}
if(crFlash>.02){c.fillStyle='rgba(255,240,210,'+crFlash+')';c.fillRect(0,0,cW,cH)}
c.restore()}

// ===== РАННЕР v21: медленный, одинаковый у всех =====
const cv=$('game'),ctx=cv.getContext('2d');
let W=0,H=0;
function resizeCv(){DPR=Math.min(2,window.devicePixelRatio||1);W=window.innerWidth;H=window.innerHeight;
cv.width=W*DPR;cv.height=H*DPR;cv.style.width=W+'px';cv.style.height=H+'px';
ctx.setTransform(DPR,0,0,DPR,0,0);groundY=H-Math.max(70,H*.14)}
window.addEventListener('resize',()=>{resizeCv();initBg();initRain();if(isCrash)resizeCrash()});

// МЕДЛЕННАЯ СКОРОСТЬ У ВСЕХ: база 4.0, максимум 5.2.
const BASE_SPEED=4.0,MAX_SPEED=5.2,GRAV=1.0,JUMP=-11.4;
const MOON_AVG_FRAMES=540;
let isRunner=false,rOver=false,paused=false;
let speed=0,score=0,runMoons=0,dist=0,tick=0,spawnGap=3600,moonGap=MOON_AVG_FRAMES,jumpBuf=0;
let bear={x:90,y:0,vy:0,onG:true,sq:1,rot:0};
let obs=[],pips=[],parts=[],drops=[],splashes=[],darkClouds=[],hills=[];
let groundY=0,shieldOn=false;
let expl=null,flashA=0,rings=[];
let lightT=420,lightFlash=0;

function initBg(){
darkClouds=[];for(let i=0;i<7;i++)darkClouds.push({x:Math.random()*W,y:H*.02+Math.random()*H*.16,w:120+Math.random()*160,h:34+Math.random()*26,s:.2+Math.random()*.5,a:.5+Math.random()*.35});
hills=[];for(let i=0;i<10;i++)hills.push({x:i*220,w:180+Math.random()*120,h:50+Math.random()*60})}
function initRain(){drops=[];for(let i=0;i<130;i++)drops.push({x:Math.random()*W,y:Math.random()*H,len:9+Math.random()*11,sp:10+Math.random()*7,w:.8+Math.random()*1});
splashes=[]}

function startRunner(){sfx('click');resizeCv();
$('menu').style.display='none';$('game-over').style.display='none';
$('hud').style.display='none';$('runner-hud').style.display='flex';
isRunner=true;rOver=false;paused=false;
speed=BASE_SPEED;score=0;runMoons=0;dist=0;tick=0;spawnGap=3600;moonGap=MOON_AVG_FRAMES;jumpBuf=0;
bear={x:Math.max(70,W*.16),y:0,vy:0,onG:true,sq:1,rot:0};
obs=[];pips=[];parts=[];expl=null;flashA=0;rings=[];
shieldOn=false;lightT=420;lightFlash=0;
initBg();initRain();
if((state.upgrades.shield||0)>0&&Math.random()<state.upgrades.shield*.08){shieldOn=true;toast('🛡 Щит активен!');sfx('shield')}
updateRunnerHud();
setMusic('runner');if(sound.on)startRainAudio()}
function restoreHud(){$('hud').style.display='flex'}
function restartRunner(){restoreHud();startRunner()}
function exitRunner(){isRunner=false;stopRainAudio();restoreHud();
$('menu').style.display='flex';$('runner-hud').style.display='none';$('game-over').style.display='none';
setMusic('menu');updateHUD()}

function runnerJump(){if(!isRunner||rOver||paused)return;
if(bear.onG){bear.vy=JUMP;bear.onG=false;bear.sq=.75;
for(let i=0;i<8;i++)parts.push({x:bear.x,y:groundY,vx:-1-Math.random()*2,vy:-Math.random()*2,l:20,c:'#9fb2c8'});sfx('jump');haptic('light')}
else if(bear.y>-40)jumpBuf=8}

function spawnObs(){const pool=['tree','rock','spike'];
const k=pool[Math.floor(Math.random()*pool.length)];
let o;
if(k==='tree')o={k,y:groundY,w:26,h:38+Math.random()*12};
else if(k==='rock')o={k,y:groundY,w:28+Math.random()*10,h:20+Math.random()*8};
else o={k:'spike',y:groundY,w:18,h:22+Math.random()*8};
obs.push(Object.assign(o,{x:W+40}));
spawnGap=1400+Math.random()*900}

function runnerHit(o){if(shieldOn){shieldOn=false;sfx('shield');haptic('light');
obs.splice(obs.indexOf(o),1);
for(let i=0;i<12;i++)parts.push({x:o.x,y:o.y-o.h/2,vx:(Math.random()-.5)*4,vy:-Math.random()*4,l:24,c:'#9ad7ff'});
return}
dieRunner()}

function dieRunner(){rOver=true;
musicStop();stopRainAudio();sfx('boom');haptic('heavy');
const ex=bear.x,ey=bear.y+groundY-18;
expl={x:ex,y:ey,t:0};flashA=1;
rings=[{r:8,v:6.5,a:1},{r:4,v:4,a:.95},{r:2,v:2.6,a:.9}];
for(let i=0;i<70;i++){const a=Math.random()*6.28,sp=1.5+Math.random()*8;
parts.push({x:ex,y:ey,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp-3,l:40+Math.random()*34,grav:.14,
c:i%4===0?'#fff6cf':(i%4===1?'#ffd54a':(i%4===2?'#ff8a3c':'#ff4d2e')),big:i%3===0})}
for(let i=0;i<16;i++){parts.push({x:ex,y:ey,vx:(Math.random()-.5)*3,vy:-1-Math.random()*3,l:60+Math.random()*30,grav:.03,c:'rgba(70,75,85,.6)',big:true,smoke:true})}
state.wallet+=runMoons;state.stats.games++;state.stats.moonsEarned+=runMoons;
state.best=Math.max(state.best||0,Math.floor(score));
qAdd('moons',runMoons);qAdd('runs',1);
$('final-score').innerText='Счёт: '+Math.floor(score)+' · собрано 🌙 '+runMoons+(state.best===Math.floor(score)?' · НОВЫЙ РЕКОРД!':'');
saveState();syncToServer();
setTimeout(()=>{if(rOver)$('game-over').style.display='block'},1200);
updateRunnerHud();updateHUD()}

function updateFx(){
for(let i=parts.length-1;i>=0;i--){const pt=parts[i];pt.x+=(pt.vx||0);pt.y+=(pt.vy||0);pt.vy=(pt.vy||0)+(pt.grav!==undefined?pt.grav:.08);
if(pt.smoke)pt.r=(pt.r||3)+.18;
pt.l--;if(pt.l<=0)parts.splice(i,1)}
if(expl)expl.t++;
if(flashA>0)flashA*=.9;
rings.forEach(r=>{r.r+=r.v;r.v*=.95;r.a*=.93});
if(isRunner){
drops.forEach(d=>{d.y+=d.sp;d.x-=d.sp*.28;
if(d.y>groundY){if(Math.random()<.35)splashes.push({x:d.x,y:groundY-2,r:1,a:.55});
d.y=-20-Math.random()*30;d.x=Math.random()*(W+120)}});
splashes.forEach(s=>{s.r+=.55;s.a-=.05});
if(splashes.length>60)splashes.splice(0,splashes.length-60);
darkClouds.forEach(c=>{c.x-=speed*.06*c.s;if(c.x<-c.w)c.x=W+c.w});
lightT--;
if(lightT<=0){lightFlash=.65;lightT=380+Math.random()*700;if(sound.on)sfx('thunder')}
if(lightFlash>0)lightFlash*=.9}}

function runnerTick(){if(!isRunner||paused||rOver)return;
const target=BASE_SPEED+(MAX_SPEED-BASE_SPEED)*(1-Math.exp(-score/9000));
speed+=(target-speed)*.03;
dist+=speed;tick++;
score+=speed*.024;
spawnGap-=speed;
if(spawnGap<=0)spawnObs();
moonGap--;
if(moonGap<=0){pips.push({x:W+40,y:groundY-(55+Math.random()*55),r:13,ph:Math.random()*6.28});
moonGap=MOON_AVG_FRAMES-120+Math.floor(Math.random()*240)}
bear.vy+=GRAV;bear.y+=bear.vy;
if(bear.y>=0){
if(!bear.onG){bear.sq=1.2;
if(jumpBuf>0){bear.y=0;bear.vy=JUMP;bear.onG=false;jumpBuf=0;
for(let i=0;i<6;i++)parts.push({x:bear.x,y:groundY,vx:-1-Math.random(),vy:-Math.random()*2,l:16,c:'#9fb2c8'});sfx('jump')}
else{bear.y=0;bear.vy=0;bear.onG=true}}
else{bear.y=0;bear.vy=0}}
if(jumpBuf>0)jumpBuf--;
bear.sq+=(1-bear.sq)*.15;
bear.rot=bear.onG?0:Math.max(-.3,Math.min(.45,bear.vy*.035));
if(bear.onG&&tick%4===0)parts.push({x:bear.x-8,y:groundY,vx:-1-Math.random(),vy:-Math.random()*1.2,l:16,c:'#5a6472'});
for(let i=obs.length-1;i>=0;i--){const o=obs[i];o.x-=speed;
if(o.x<-60){obs.splice(i,1);continue}
const bx=bear.x,by=bear.y+groundY-16;
if(bx+13>o.x-o.w/2+3&&bx-13<o.x+o.w/2-3&&by>o.y-o.h-6&&bear.y+groundY-4>o.y-o.h)runnerHit(o)}
for(let i=pips.length-1;i>=0;i--){const p=pips[i];p.x-=speed;p.ph+=.05;
const mr=magnetRadius();
const dx=bear.x-p.x,dy=(bear.y+groundY-18)-p.y,d2=Math.sqrt(dx*dx+dy*dy);
if(d2<mr){p.x+=dx*.2;p.y+=dy*.2}
if(d2<32){pips.splice(i,1);runMoons++;sfx('moon');
parts.push({x:p.x,y:p.y,vx:0,vy:-2,l:30,txt:'+1 🌙',c:'#cfd8dc'});
continue}
if(p.x<-30)pips.splice(i,1)}
if(tick%12===0)updateRunnerHud()}

function updateRunnerHud(){$('rh-score').innerText='🏆 Счёт: '+Math.floor(score);
$('rh-best').innerText='Рекорд: '+Math.floor(state.best||0);
$('rh-moons').innerText='🌙 '+Math.floor(runMoons)+(shieldOn?' · 🛡 щит':'')}

function drawRunner(){ctx.clearRect(0,0,W,H);
const sky=ctx.createLinearGradient(0,0,0,groundY);
sky.addColorStop(0,'#232a33');sky.addColorStop(.5,'#39434f');sky.addColorStop(1,'#4c5661');
ctx.fillStyle=sky;ctx.fillRect(0,0,W,groundY);
ctx.save();
if(lightFlash>.02){ctx.fillStyle='rgba(220,235,255,'+lightFlash+')';ctx.fillRect(0,0,W,H);
ctx.strokeStyle='rgba(240,248,255,'+(lightFlash+.25)+')';ctx.lineWidth=2.5;
ctx.beginPath();let lx=W*(.25+Math.random()*.5),ly=0;
ctx.moveTo(lx,ly);
for(let i=0;i<5;i++){lx+=(Math.random()-.5)*36;ly+=H*.07;ctx.lineTo(lx,ly)}
ctx.stroke()}
darkClouds.forEach(c=>{
ctx.globalAlpha=c.a;ctx.fillStyle='#2c333d';
ctx.beginPath();ctx.ellipse(c.x,c.y,c.w,c.h,0,0,6.28);ctx.fill();
ctx.beginPath();ctx.ellipse(c.x+c.w*.45,c.y+8,c.w*.6,c.h*.75,0,0,6.28);ctx.fill();
ctx.beginPath();ctx.ellipse(c.x-c.w*.45,c.y+10,c.w*.55,c.h*.7,0,0,6.28);ctx.fill();
ctx.globalAlpha=c.a*.7;ctx.fillStyle='#3a424d';
ctx.beginPath();ctx.ellipse(c.x+8,c.y-c.h*.4,c.w*.7,c.h*.6,0,0,6.28);ctx.fill();
ctx.globalAlpha=1});
hills.forEach(h=>{const hx=h.x-(dist*.25)%2200;if(hx>-300&&hx<W+300){
ctx.fillStyle='rgba(52,60,72,.75)';
ctx.beginPath();ctx.moveTo(hx-60,groundY);
ctx.quadraticCurveTo(hx+h.w*.5,groundY-h.h,hx+h.w+60,groundY);
ctx.fill()}});
ctx.fillStyle='#2a313c';ctx.fillRect(0,groundY,W,H-groundY);
ctx.fillStyle='#343d4a';ctx.fillRect(0,groundY,W,5);
for(let i=0;i<5;i++){const px=((i*260)-(dist*.9)%(1300)+1300)%1300-100;
ctx.globalAlpha=.5;ctx.fillStyle='#3d4a5c';
ctx.beginPath();ctx.ellipse(px,groundY+14,52,6,0,0,6.28);ctx.fill();
ctx.globalAlpha=.25+.15*Math.sin(tick*.1+i);
ctx.fillStyle='#6b7d94';
ctx.beginPath();ctx.ellipse(px,groundY+14,40,3.5,0,0,6.28);ctx.fill();ctx.globalAlpha=1}
ctx.fillStyle='rgba(255,255,255,.05)';
for(let x=-(dist%40);x<W;x+=40)ctx.fillRect(x,groundY+6,20,2.5);
ctx.restore();
ctx.strokeStyle='rgba(170,190,215,.42)';ctx.lineWidth=1.1;
drops.forEach(d=>{ctx.globalAlpha=.25+.3*Math.random();
ctx.beginPath();ctx.moveTo(d.x,d.y);ctx.lineTo(d.x-d.len*.28,d.y-d.len);ctx.stroke()});
ctx.globalAlpha=1;
splashes.forEach(s=>{if(s.a<=0)return;ctx.globalAlpha=s.a;
ctx.strokeStyle='#8fa6bf';ctx.lineWidth=1.2;
ctx.beginPath();ctx.ellipse(s.x,s.y,s.r*2,s.r*.7,0,0,6.28);ctx.stroke()});
ctx.globalAlpha=1;
obs.forEach(o=>{
if(o.k==='tree'){ctx.fillStyle='#4a3b2f';ctx.fillRect(o.x-5,o.y-o.h,10,o.h);
ctx.fillStyle='#2f5d3a';ctx.beginPath();ctx.arc(o.x,o.y-o.h-10,17,0,6.28);ctx.arc(o.x-12,o.y-o.h+2,12,0,6.28);ctx.arc(o.x+12,o.y-o.h+2,12,0,6.28);ctx.fill();
ctx.fillStyle='rgba(255,255,255,.14)';ctx.beginPath();ctx.arc(o.x-5,o.y-o.h-14,7,0,6.28);ctx.fill()}
else if(o.k==='rock'){ctx.fillStyle='#5d6773';ctx.beginPath();ctx.moveTo(o.x-o.w/2,o.y);
ctx.lineTo(o.x-o.w*.2,o.y-o.h);ctx.lineTo(o.x+o.w*.25,o.y-o.h*.8);ctx.lineTo(o.x+o.w/2,o.y);ctx.fill();
ctx.fillStyle='rgba(255,255,255,.18)';ctx.beginPath();ctx.arc(o.x-4,o.y-o.h+4,4,0,6.28);ctx.fill()}
else{ctx.fillStyle='#9aa7b4';ctx.beginPath();ctx.moveTo(o.x-o.w/2,o.y);
ctx.lineTo(o.x,o.y-o.h);ctx.lineTo(o.x+o.w/2,o.y);ctx.fill();
ctx.fillStyle='rgba(255,255,255,.3)';ctx.beginPath();ctx.moveTo(o.x-2,o.y);ctx.lineTo(o.x,o.y-o.h);ctx.lineTo(o.x+2,o.y);ctx.fill()}});
pips.forEach(p=>{ctx.save();
ctx.translate(p.x,p.y+Math.sin(p.ph)*4);
ctx.shadowColor='#e8eefc';ctx.shadowBlur=14;
ctx.font='26px serif';ctx.textAlign='center';ctx.textBaseline='middle';
ctx.fillText('🌙',0,0);
ctx.restore()});
if(rOver&&expl){const t=expl.t,ex=expl.x,ey=expl.y;
const fr=Math.min(130,10+t*3.4);
const fg=ctx.createRadialGradient(ex,ey,0,ex,ey,fr);
const coreA=Math.max(0,.95-t*.028),midA=Math.max(0,.75-t*.024);
fg.addColorStop(0,'rgba(255,255,225,'+coreA+')');
fg.addColorStop(.45,'rgba(255,150,40,'+midA+')');
fg.addColorStop(1,'rgba(255,60,20,0)');
ctx.fillStyle=fg;ctx.beginPath();ctx.arc(ex,ey,fr,0,6.28);ctx.fill();
rings.forEach(r=>{if(r.a<=.02)return;
ctx.strokeStyle='rgba(255,225,160,'+r.a+')';ctx.lineWidth=3.5;
ctx.beginPath();ctx.arc(ex,ey,r.r,0,6.28);ctx.stroke()});
if(t<28){ctx.font='20px serif';ctx.textAlign='center';
ctx.globalAlpha=Math.max(0,1-t/28);
ctx.fillText('🧸',ex-(t*1.4),ey-t*1.9);
ctx.fillText('🧸',ex+(t*1.6),ey-t*1.2)}}
parts.forEach(pt=>{if(pt.l<=0)return;
if(pt.txt){ctx.globalAlpha=Math.min(1,pt.l/20);ctx.fillStyle=pt.c;ctx.font='bold 13px Segoe UI';
ctx.fillText(pt.txt,pt.x,pt.y)}
else if(pt.smoke){ctx.globalAlpha=Math.min(.5,pt.l/90);ctx.fillStyle='#555';
ctx.beginPath();ctx.arc(pt.x,pt.y,pt.r||3,0,6.28);ctx.fill()}
else{ctx.globalAlpha=Math.min(1,pt.l/26);
ctx.fillStyle=pt.c;
if(pt.big)ctx.fillRect(pt.x-2.2,pt.y-2.2,4.4,4.4);
else{ctx.beginPath();ctx.arc(pt.x,pt.y,2.6,0,6.28);ctx.fill()}}});
ctx.globalAlpha=1;
if(flashA>.02){ctx.fillStyle='rgba(255,240,210,'+flashA+')';ctx.fillRect(0,0,W,H)}
if(!rOver){const bob=bear.onG?Math.abs(Math.sin(tick*.18))*2:0;
const bx=bear.x,by=bear.y+groundY-18-bob;
ctx.save();ctx.translate(bx,by);ctx.rotate(bear.rot);
const sqx=2-bear.sq;ctx.scale(sqx,bear.sq);
if(shieldOn){ctx.strokeStyle='rgba(154,215,255,'+(.5+.3*Math.sin(tick*.2))+')';ctx.lineWidth=3;
ctx.beginPath();ctx.arc(0,0,26+Math.sin(tick*.2)*2,0,6.28);ctx.stroke()}
ctx.font='36px serif';ctx.textAlign='center';ctx.textBaseline='middle';
ctx.fillText('🐻',0,0);ctx.restore()}
if(Math.random()<.4){ctx.globalAlpha=.14;ctx.fillStyle='#cfe0f5';
ctx.beginPath();ctx.arc(Math.random()*W,Math.random()*H*.7,1.6,0,6.28);ctx.fill();ctx.globalAlpha=1}
ctx.restore()}

// ===== ВВОД =====
document.addEventListener('touchstart',e=>{if(isRunner&&!paused&&!rOver&&!(e.target&&e.target.closest('button')))runnerJump()},{passive:true});
document.addEventListener('mousedown',()=>{if(isRunner&&!paused&&!rOver)runnerJump()});
document.addEventListener('keydown',e=>{if((e.code==='Space'||e.code==='ArrowUp')&&isRunner&&!paused&&!rOver){runnerJump();e.preventDefault()}});

// ===== ФОН МЕНЮ =====
let mSnow=[],mT=0;
function initMenuBg(){mSnow=[];
for(let i=0;i<60;i++)mSnow.push({x:Math.random()*W,y:Math.random()*H,r:1+Math.random()*2,sp:.4+Math.random()*.9,dr:(Math.random()-.5)*.4})}
function menuTick(){mT++;
ctx.clearRect(0,0,W,H);
const sky=ctx.createLinearGradient(0,0,0,H);
sky.addColorStop(0,'#0a0e1e');sky.addColorStop(.6,'#141c33');sky.addColorStop(1,'#0a0f1c');
ctx.fillStyle=sky;ctx.fillRect(0,0,W,H);
ctx.fillStyle='rgba(230,240,255,.85)';ctx.beginPath();ctx.arc(W*.78,H*.12,30,0,6.28);ctx.fill();
ctx.fillStyle='#141c33';ctx.beginPath();ctx.arc(W*.78+11,H*.10,25,0,6.28);ctx.fill();
for(let i=0;i<40;i++){const sx=(i*211)%W,sy=(i*127)%(H*.5);
ctx.globalAlpha=.3+.5*Math.abs(Math.sin(mT*.03+i));
ctx.fillStyle='#dfe9ff';ctx.fillRect(sx,sy,1.4,1.4)}
ctx.globalAlpha=1;
mSnow.forEach(s=>{s.y+=s.sp;s.x+=s.dr;
if(s.y>H){s.y=-6;s.x=Math.random()*W}
ctx.globalAlpha=.55;ctx.fillStyle='#e3f2fd';
ctx.beginPath();ctx.arc(s.x,s.y,s.r,0,6.28);ctx.fill()});
ctx.globalAlpha=1;
ctx.fillStyle='#111a2e';ctx.beginPath();ctx.moveTo(0,H*.8);
for(let x=0;x<=W;x+=70)ctx.lineTo(x,H*.8-Math.sin(x*.008+mT*.002)*26);
ctx.lineTo(W,H);ctx.lineTo(0,H);ctx.fill();
ctx.fillStyle='#16213a';ctx.fillRect(0,H-26,W,26)}

// ===== ГЛАВНЫЙ ЦИКЛ =====
let lastFrame=performance.now(),runnerAcc=0,crashAcc=0,menuAcc=0;
const STEP=1000/60;
function mainLoop(){
try{
const now=performance.now();
let dt=now-lastFrame;lastFrame=now;
if(dt>100)dt=100;
if(isRunner){
if(!paused){runnerAcc+=dt;
while(runnerAcc>=STEP){if(!rOver)runnerTick();updateFx();runnerAcc-=STEP}}
drawRunner()}
else if(isCrash){crashTick();crashAcc+=dt;
while(crashAcc>=STEP){updateCrashFx();crashAcc-=STEP}
drawCrash()}
else{menuAcc+=dt;
while(menuAcc>=STEP){menuTick();menuAcc-=STEP}}
}catch(e){console.error('loop:',e)}
requestAnimationFrame(mainLoop)}

resizeCv();initBg();initRain();initMenuBg();
$('runner-hud').style.display='none';
updateHUD();ensureQuestDay();
requestAnimationFrame(mainLoop);
if(sound.on)setMusic('menu');
try{if(tg.initData)syncToServer()}catch(e){}
</script>
</body>
</html>

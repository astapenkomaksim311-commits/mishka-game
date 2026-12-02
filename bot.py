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
.hud-box{background:rgba(0,0,0,.65);padding:6px 12px;border-radius:14px;font-weight:bold;font-size:14px;display:flex;align-items:center;gap:5px;border:1px solid #333;backdrop-filter:blur(4px);pointer-events:auto}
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
.btn-arena{background:linear-gradient(135deg,#e05656,#8e2f3f)}
.btn-dark2{background:linear-gradient(135deg,#3a4468,#232b45)}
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
.stat-row{display:flex;justify-content:space-between;width:100%;max-width:350px;background:#16161d;border:1px solid #2c2c36;border-radius:12px;padding:10px 14px;margin-bottom:6px;font-size:13px}
.stat-row b{color:#f1c40f}
#toast{position:absolute;top:calc(64px + env(safe-area-inset-top));left:50%;transform:translateX(-50%);background:rgba(20,20,26,.95);border:2px solid rgba(46,204,113,.9);color:#fff;padding:10px 18px;border-radius:14px;font-weight:bold;font-size:13px;z-index:70;display:none;text-align:center;max-width:86vw;white-space:normal;animation:popTop .25s ease;pointer-events:none;box-shadow:0 8px 40px rgba(0,0,0,.6)}
#toast.err{border-color:rgba(231,76,60,.95)}
@keyframes popTop{from{opacity:0;transform:translateX(-50%) translateY(-10px) scale(.92)}to{opacity:1;transform:translateX(-50%) translateY(0) scale(1)}}
#game-over{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);background:rgba(20,20,25,.95);padding:18px;border-radius:18px;text-align:center;display:none;border:2px solid #e74c3c;width:90%;max-width:320px;z-index:40;animation:popCenter .25s ease}
@keyframes popCenter{from{opacity:0;transform:translate(-50%,-50%) scale(.9)}to{opacity:1;transform:translate(-50%,-50%) scale(1)}}
#runner-hud{position:absolute;top:calc(8px + env(safe-area-inset-top));left:8px;right:8px;display:flex;flex-direction:column;align-items:center;gap:4px;z-index:12;pointer-events:none}
.rh-line{background:rgba(0,0,0,.6);border:1px solid rgba(255,255,255,.3);border-radius:16px;padding:8px 18px;font-weight:900;text-align:center;white-space:nowrap;backdrop-filter:blur(4px)}
.rh-score{color:#2f6fc0;font-size:24px;text-shadow:0 2px 6px rgba(255,255,255,.9)}
.rh-best{color:#b06000;font-size:15px;text-shadow:0 2px 6px rgba(255,255,255,.9)}
.rh-moons{color:#f1c40f;font-size:16px;text-shadow:0 2px 6px rgba(255,255,255,.9)}
#crash-screen{background:radial-gradient(ellipse at 50% 25%,#152a10 0%,#0a1806 55%,#060d04 100%);padding:calc(46px + env(safe-area-inset-top)) 10px calc(10px + env(safe-area-inset-bottom));align-items:stretch;z-index:25}
#cr-top{display:flex;align-items:center;gap:8px;margin-bottom:4px}
#cr-online{background:#12241a;border:1px solid #1e4d30;color:#4cd137;border-radius:12px;padding:8px 10px;font-weight:bold;font-size:12px}
#cr-bal{margin-left:auto;background:#242418;border:1px solid #4a4a2a;color:#f1c40f;border-radius:14px;padding:8px 12px;font-weight:bold;font-size:14px}
#cr-cvwrap{position:relative;width:100%;height:34vh;min-height:220px;border-radius:16px;overflow:hidden}
#cr-canvas{width:100%;height:100%}
#cr-mult{position:absolute;left:0;right:0;top:12%;text-align:center;font-size:48px;font-weight:900;color:#9aa3ad;text-shadow:0 0 34px rgba(0,0,0,.55);pointer-events:none;z-index:3;transition:color .25s}
#cr-mult.boom{color:#ff6b6b;text-shadow:0 0 30px rgba(255,80,60,.8)}
#cr-mult.pulse{animation:multPulse .5s ease-in-out infinite}
@keyframes multPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.06)}}
#cr-win{position:absolute;left:0;right:0;top:calc(12% + 58px);text-align:center;font-size:16px;font-weight:900;color:#f1c40f;text-shadow:0 2px 10px rgba(0,0,0,.7);pointer-events:none;z-index:3}
#cr-chips{display:flex;gap:6px;justify-content:flex-start;overflow-x:auto;padding:4px 2px 6px;scrollbar-width:none}
#cr-chips::-webkit-scrollbar{display:none}
.cr-chip{background:#1c1c24;border:1px solid #2e2e3a;color:#9aa3ad;font-weight:bold;font-size:13px;padding:7px 12px;border-radius:12px;flex-shrink:0}
.cr-chip.hot{background:#fff;color:#111;border-color:#fff}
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
#bet-modal{position:absolute;inset:0;background:rgba(0,0,0,.75);display:none;align-items:flex-end;justify-content:center;z-index:50}
#bet-card{background:#1c1c1e;border-radius:24px 24px 0 0;width:100%;max-width:430px;padding:20px 18px calc(18px + env(safe-area-inset-bottom));animation:slideUp .25s ease}
@keyframes slideUp{from{transform:translateY(60px);opacity:0}to{transform:translateY(0);opacity:1}}
#bet-title{display:flex;justify-content:space-between;align-items:center;font-size:22px;font-weight:900;margin-bottom:12px}
#bet-close{background:transparent;border:none;color:#888;font-size:22px;font-weight:bold}
#bet-amount{display:flex;justify-content:center;align-items:center;gap:8px;margin:6px 0 4px}
#bet-input{width:170px;background:#26262a;border:2px solid #3a3a3e;border-radius:14px;color:#fff;font-size:40px;font-weight:900;text-align:center;outline:none;padding:6px 10px;pointer-events:auto}
#bet-input:focus{border-color:#f1c40f}
#bet-star{font-size:36px}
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
#arena-screen{background:radial-gradient(ellipse at 50% 20%,#141c33 0%,#0a0a0f 60%,#070a10 100%);align-items:stretch;z-index:26}
#ar-top{display:flex;align-items:center;gap:8px;margin-bottom:6px}
#ar-bal{margin-left:auto;background:#242418;border:1px solid #4a4a2a;color:#f1c40f;border-radius:14px;padding:8px 12px;font-weight:bold;font-size:14px}
#ar-panel{position:relative;width:100%;max-width:430px;height:44vh;min-height:280px;border-radius:20px;overflow:hidden;background:#15161c;display:flex}
.ar-seg{position:relative;display:flex;align-items:center;justify-content:center;transition:width .5s ease}
.ar-ava{width:52px;height:52px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:28px;background:#0c0d12;border:3px solid rgba(255,255,255,.85);box-shadow:0 4px 18px rgba(0,0,0,.5)}
.ar-amt{position:absolute;bottom:12px;left:50%;transform:translateX(-50%);background:rgba(0,0,0,.55);border-radius:10px;padding:3px 10px;font-weight:900;font-size:14px;white-space:nowrap}
#ar-center{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);display:flex;align-items:center;gap:8px;z-index:5;pointer-events:none}
#ar-total{background:rgba(20,21,28,.9);border:1px solid rgba(255,255,255,.18);border-radius:14px;padding:8px 16px;font-weight:900;font-size:18px}
#ar-status{display:flex;align-items:center;justify-content:center;gap:8px;margin:8px 0;color:#9fd9a0;font-weight:900;font-size:16px}
#ar-timerbar{width:100%;max-width:430px;height:8px;background:#1a1c26;border-radius:5px;overflow:hidden;margin-bottom:8px}
#ar-timerfill{height:100%;background:linear-gradient(90deg,#f1c40f,#e74c3c);border-radius:5px;transition:width .3s linear;width:0%}
#ar-players{width:100%;max-width:430px;background:#16161d;border:1px solid #2c2c36;border-radius:14px;padding:8px 10px;margin-bottom:8px;max-height:20vh;overflow-y:auto}
.ap-head{display:flex;justify-content:space-between;color:#7a8296;font-size:12px;font-weight:bold;padding:2px 4px 6px}
.ap-row{display:flex;align-items:center;gap:8px;padding:5px 4px;border-top:1px solid rgba(255,255,255,.05)}
.ap-name{font-weight:bold;font-size:13px;flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ap-amt{color:#f1c40f;font-weight:bold;font-size:13px;flex-shrink:0}
.ap-chance{color:#9fd9a0;font-weight:bold;font-size:12px;min-width:64px;text-align:right;flex-shrink:0}
.ap-row.mine{background:rgba(241,196,15,.10);border-radius:10px}
#ar-chips{display:flex;gap:8px;justify-content:center;width:100%;max-width:430px;margin-bottom:8px;flex-wrap:wrap}
.ar-chip{background:#fff;color:#111;border:none;border-radius:16px;padding:14px 20px;font-weight:900;font-size:15px;pointer-events:auto;flex:1;max-width:110px}
.ar-chip:active{transform:scale(.95)}
.ar-chip.sel{background:#f1c40f}
#ar-action{background:#fff;color:#111;border:none;padding:15px;border-radius:16px;font-size:17px;font-weight:900;width:100%;max-width:430px;box-shadow:0 6px 20px rgba(255,255,255,.15);pointer-events:auto}
#ar-action:active{transform:scale(.97)}
#ar-action.cancel{background:#e74c3c;color:#fff}
#ar-action.cool{background:#26361f;color:#9fd9a0}
#ar-hash{color:#55607a;font-size:11px;text-align:center;margin-top:6px;word-break:break-all}
#ar-res{position:absolute;inset:0;background:rgba(0,0,0,.8);display:none;align-items:flex-end;justify-content:center;z-index:55}
#ar-res-card{background:#1c1c1e;border-radius:24px 24px 0 0;width:100%;max-width:430px;padding:20px 18px calc(18px + env(safe-area-inset-bottom));animation:slideUp .25s ease;text-align:center}
#ar-res-title{font-size:20px;font-weight:900;margin-bottom:14px}
#ar-res-row{background:#26262a;border-radius:16px;padding:14px;display:flex;align-items:center;gap:12px;text-align:left;margin-bottom:14px}
#ar-res-mult{background:#2ecc71;color:#fff;border-radius:10px;padding:4px 10px;font-weight:900;font-size:14px;display:inline-block}
#ar-res-close{background:#fff;color:#111;border:none;padding:15px;border-radius:16px;font-size:16px;font-weight:900;width:100%}
#mines-screen{background:radial-gradient(ellipse at 50% 20%,#141c33 0%,#0a0a0f 60%,#070a10 100%);align-items:stretch;z-index:26}
#mn-top{display:flex;align-items:center;gap:8px;margin-bottom:6px}
#mn-fair{background:#1a2a4d;border:1px solid #2f4a86;color:#9fd4ff;border-radius:12px;padding:8px 10px;font-weight:bold;font-size:11px;pointer-events:auto;transition:transform .1s}
#mn-fair:active{transform:scale(.93)}
#mn-bal{margin-left:auto;background:#242418;border:1px solid #4a4a2a;color:#f1c40f;border-radius:14px;padding:8px 12px;font-weight:bold;font-size:14px}
#mn-setup{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin-bottom:8px}
.mn-mchip{background:#1a2a4d;border:1px solid #2f4a86;color:#9fd4ff;font-weight:bold;font-size:13px;padding:8px 12px;border-radius:12px;pointer-events:auto;transition:transform .1s,background .15s}
.mn-mchip:active{transform:scale(.9)}
.mn-mchip.on{background:#2f7fd4;color:#fff;border-color:#2f7fd4}
#mn-betline{display:flex;gap:6px;justify-content:center;align-items:center;margin-bottom:8px;flex-wrap:wrap}
#mn-bet{background:#1a1a20;border:2px solid #3a3a3e;border-radius:12px;color:#fff;font-size:18px;font-weight:900;text-align:center;outline:none;width:110px;padding:8px;pointer-events:auto}
#mn-bet:focus{border-color:#f1c40f}
#mn-bet:disabled{opacity:.4}
#mn-start{background:linear-gradient(135deg,#27ae60,#1e8449);color:#fff;border:none;padding:13px 22px;border-radius:14px;font-size:15px;font-weight:900;box-shadow:0 5px 0 #0b4d28;pointer-events:auto;transition:transform .1s}
#mn-start:active{transform:translateY(3px) scale(.97)}
#mn-start:disabled{opacity:.4;box-shadow:none;transform:none}
#mn-grid{display:grid;grid-template-columns:repeat(7,1fr);gap:6px;max-width:400px;width:100%;margin:0 auto}
.mn-cell{aspect-ratio:1;border-radius:12px;background:linear-gradient(145deg,#232c52,#171e3c);border:1px solid #35406e;display:flex;align-items:center;justify-content:center;font-size:20px;pointer-events:auto;transition:transform .12s,background .2s;box-shadow:0 3px 0 #10152e}
.mn-cell:active{transform:scale(.9)}
.mn-cell.safe{background:linear-gradient(145deg,#1e5c38,#0f3a22);border-color:#27ae60}
.mn-cell.bomb{background:linear-gradient(145deg,#7a2030,#3d0f18);border-color:#e74c3c;animation:cellShake .4s ease}
.mn-cell.reveal-mine{background:#3d0f18;border-color:#7a2030}
.mn-cell.dim{opacity:.45;pointer-events:none}
@keyframes cellPop{0%{transform:scale(.6)}60%{transform:scale(1.15)}100%{transform:scale(1)}}
@keyframes cellShake{0%,100%{transform:translateX(0)}20%{transform:translateX(-4px)}40%{transform:translateX(4px)}60%{transform:translateX(-3px)}80%{transform:translateX(3px)}}
#mn-status{display:flex;justify-content:space-between;align-items:center;margin-top:10px;gap:8px}
#mn-info{color:#9fd4ff;font-weight:bold;font-size:13px;flex:1;text-align:center}
#mn-cash{background:linear-gradient(135deg,#f1c40f,#e8a020);color:#111;border:none;padding:13px 20px;border-radius:14px;font-size:15px;font-weight:900;box-shadow:0 5px 0 #9c6a06;pointer-events:auto;transition:transform .1s}
#mn-cash:active{transform:translateY(3px) scale(.97)}
#mn-cash:disabled{opacity:.4;box-shadow:none}
#mn-hist-wrap{margin-top:8px;width:100%;max-width:400px}
#mn-hist-title{color:#8a97c0;font-size:12px;font-weight:bold;margin:2px 4px 4px}
#mn-hist{display:flex;flex-direction:column;gap:4px;max-height:170px;overflow-y:auto;padding:6px 2px;border:1px solid #232c52;border-radius:12px;background:rgba(10,12,26,.6)}
.mn-hchip{background:#1a2a4d;border:1px solid #2f4a86;color:#2ecc71;font-weight:bold;font-size:12px;padding:5px 10px;border-radius:10px;flex-shrink:0;align-self:flex-start}
.mn-hchip.lost{color:#ff8a8a}
#fair-box{background:#16161d;border:1px solid #2c3760;border-radius:14px;padding:12px;width:100%;max-width:360px;font-size:12px;color:#b8c8ee;word-break:break-all;margin-bottom:8px}
#fair-box b{color:#f1c40f}
#wd-input{width:170px;background:#1a1a20;border:2px solid #3a3a3e;border-radius:12px;color:#fff;font-size:24px;font-weight:900;text-align:center;outline:none;padding:10px;pointer-events:auto}
#wd-input:focus{border-color:#f1c40f}
#promo-input{width:200px;background:#1a1a20;border:2px solid #3a3a3e;border-radius:12px;color:#fff;font-size:18px;font-weight:900;text-align:center;outline:none;padding:10px;text-transform:uppercase;pointer-events:auto}
#promo-input:focus{border-color:#ff7ad9}
.btn-runner{background:linear-gradient(135deg,#4db2ff,#1f5fd0)}
.btn-crash{background:linear-gradient(135deg,#3ddc84,#128a52)}
.btn-mines{background:linear-gradient(135deg,#ffb340,#e8720c)}
.btn{position:relative}
.btn::after{content:'';position:absolute;top:2px;left:3px;right:3px;height:38%;border-radius:12px 12px 40% 40%;background:rgba(255,255,255,.16);pointer-events:none}
.ava{width:36px;height:36px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:20px;position:relative;flex-shrink:0;background:#16161d;vertical-align:middle}
.ava::before{content:'';position:absolute;inset:-4px;border-radius:50%;background:var(--grad);filter:blur(5px);opacity:.5;z-index:-1;animation:avaGlow 2.2s ease-in-out infinite alternate}
.ava .em{display:inline-block;animation:avaAlive 2.8s ease-in-out infinite}
@keyframes avaAlive{0%,100%{transform:translateY(0) rotate(-3deg) scale(1)}50%{transform:translateY(-2.5px) rotate(3deg) scale(1.07)}}
@keyframes avaGlow{from{opacity:.25;transform:scale(.92)}to{opacity:.6;transform:scale(1.08)}}
.av-snow{--grad:conic-gradient(#4db2ff,#9fd4ff,#4db2ff)}
.av-star{--grad:conic-gradient(#f1c40f,#fff2b0,#f1c40f)}
.av-bear{--grad:conic-gradient(#c98a4b,#f3c98a,#c98a4b)}
.av-gift{--grad:conic-gradient(#ff5b7f,#a82f2f,#ff5b7f)}
.av-rocket{--grad:conic-gradient(#7fd4ff,#2f6fc0,#7fd4ff)}
.av-crown{--grad:conic-gradient(#ffe28a,#e8a020,#ffe28a)}
.av-fire{--grad:conic-gradient(#ff8a3c,#e74c3c,#ff8a3c)}
.av-gem{--grad:conic-gradient(#2ecc71,#1e8449,#2ecc71)}
.av-santa{--grad:conic-gradient(#ff5b5b,#ffffff,#ff5b5b)}
.av-tree{--grad:conic-gradient(#27ae60,#1e8449,#27ae60)}
#hud-ava{display:inline-flex}
.gift-anim{animation:giftBounce 1.8s ease-in-out infinite;display:inline-block}
@keyframes giftBounce{0%,100%{transform:translateY(0) rotate(0)}30%{transform:translateY(-6px) rotate(-6deg)}60%{transform:translateY(0) rotate(6deg)}}
.dot-on{display:inline-block;animation:pulseDot 1.2s ease-in-out infinite}
@keyframes pulseDot{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(1.35);opacity:.5}}
</style>
</head>
<body>
<div id="hud">
  <div class="hud-box"><span id="hud-ava"></span>⭐ <span id="stars">0</span></div>
</div>

<div id="menu">
  <h1>🐻 Mishka</h1>
  <div class="tagline">Раннер 3D · краш · мины · арена · v34</div>
  <div class="rec-line" id="rec-line">Рекорд забега: 0</div>
  <button class="btn btn-runner" onclick="startRunner()">🏂 Раннер — 3D зимние трассы</button>
  <button class="btn btn-crash" onclick="openCrash()">🚀 Краш</button>
  <button class="btn btn-mines" onclick="openMines()">💣 Мины — 7×7</button>
  <button class="btn btn-arena" onclick="openArena()">🏟 Арена</button>
  <div class="btn-row">
    <button class="btn btn-dark2" onclick="renderAvatars()">✨ Аватарки</button>
    <button class="btn btn-stars" onclick="dailyBonus()">🎁 Бонус дня</button>
  </div>
  <div class="btn-row">
    <button class="btn btn-purple" onclick="renderGifts()">🎁 Подарки</button>
    <button class="btn btn-green" onclick="renderInventory()">🎒 Инвентарь</button>
  </div>
  <div class="btn-row">
    <button class="btn btn-stars" onclick="topUpStars()">⭐ Пополнить</button>
    <button class="btn btn-red" onclick="openWithdraw()">💸 Вывод звёзд</button>
  </div>
  <div class="btn-row">
    <button class="btn btn-stars" onclick="openLeaderboard()">🏆 Лидеры</button>
    <button class="btn btn-green" onclick="inviteFriend()">🤝 Пригласить друга</button>
  </div>
  <div class="btn-row">
    <button class="btn btn-teal" onclick="renderPromo()">🎟 Промокод</button>
    <button class="btn" style="background:#2a2a35" onclick="renderStats()">📊 Статистика</button>
  </div>
  <div class="btn-row">
    <button class="btn" id="admin-btn" style="background:#e67e22;display:none" onclick="renderAdmin()">🔔 Заявки</button>
  </div>
</div>

<div id="crash-screen" class="modal">
  <button class="close-modal" onclick="exitCrash()">✕</button>
  <div id="cr-top">
    <div id="cr-online">🟢 …</div>
    <div id="cr-bal">⭐ <span id="cb-wallet">0</span></div>
  </div>
  <div id="cr-cvwrap">
    <canvas id="cr-canvas"></canvas>
    <div id="cr-mult">x1.00</div>
    <div id="cr-win"></div>
  </div>
  <div id="cr-chips"></div>
  <div id="cr-timerline"><span id="cr-timer">—</span><div id="cr-timerbar"><div id="cr-timerfill" style="width:0%"></div></div></div>
  <div id="cr-bets"><div class="cb-head"><span>Игрок</span><span>Коэффициент</span></div><div id="cb-list"></div></div>
  <button id="cr-action" onclick="crashAction()">Сделать ставку ⭐</button>
</div>

<div id="bet-modal">
  <div id="bet-card">
    <div id="bet-title"><span>Новая ставка</span><button id="bet-close" onclick="closeBetModal()">✕</button></div>
    <div id="bet-amount"><input type="number" id="bet-input" inputmode="numeric" min="10" max="5000" value="10"><span id="bet-star">⭐</span></div>
    <div id="bet-chips">
      <button class="bet-chip" onclick="betSet(10)">10</button>
      <button class="bet-chip" onclick="betAdd(100)">+ 100</button>
      <button class="bet-chip" onclick="betAdd(500)">+ 500</button>
      <button class="bet-chip" onclick="betAdd(2500)">+ 2 500</button>
    </div>
    <div id="bet-hint">от 10 ⭐ · максимум 5 000 ⭐</div>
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

<div id="arena-screen" class="modal">
  <button class="close-modal" onclick="exitArena()">✕</button>
  <div id="ar-top"><div id="ar-bal">⭐ <span id="ar-stars">0</span></div></div>
  <div id="ar-panel"><div id="ar-empty" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#7a8296;font-weight:900;font-size:18px">Ожидание игроков…</div><div id="ar-center" style="display:none"><span id="ar-total">⭐ 0</span></div></div>
  <div id="ar-status"><span id="ar-phase">—</span></div>
  <div id="ar-timerbar"><div id="ar-timerfill"></div></div>
  <div id="ar-players"><div class="ap-head"><span>Игроки</span><span>Шанс</span></div><div id="ap-list"></div></div>
  <div id="ar-chips">
    <button class="ar-chip sel" onclick="arSetStake(10)">⭐ 10</button>
    <button class="ar-chip" onclick="arSetStake(50)">⭐ 50</button>
    <button class="ar-chip" onclick="arSetStake(100)">⭐ 100</button>
  </div>
  <button id="ar-action" onclick="arAction()">Занять место ⭐ 10</button>
  <div id="ar-hash">Хэш игры: —</div>
</div>

<div id="ar-res">
  <div id="ar-res-card">
    <div id="ar-res-title">Игра</div>
    <div id="ar-res-row">
      <div id="ar-res-ava"></div>
      <div style="flex:1;min-width:0">
        <div style="font-weight:900;font-size:16px" id="ar-res-name">—</div>
        <div style="color:#8a8a8e;font-size:13px" id="ar-res-role">Победитель</div>
      </div>
      <div style="text-align:right">
        <div><span id="ar-res-mult">x1.00</span></div>
        <div style="color:#f1c40f;font-weight:900;font-size:18px;margin-top:4px">⭐ <span id="ar-res-win">0</span></div>
        <div style="color:#8a8a8e;font-size:12px" id="ar-res-chance">Шанс 0%</div>
      </div>
    </div>
    <button id="ar-res-close" onclick="arCloseRes()">Закрыть</button>
  </div>
</div>

<div id="promo" class="modal">
  <button class="close-modal" onclick="closeModal('promo')">✕</button>
  <div class="modal-header" style="color:#ff7ad9">🎟 Промокод</div>
  <div class="modal-sub">Введи промокод и получи звёзды на баланс. Один код работает один раз на игрока.</div>
  <div style="display:flex;gap:8px;align-items:center;justify-content:center;width:100%;max-width:350px;margin:16px 0">
    <input id="promo-input" inputmode="text" maxlength="20" placeholder="ВВЕДИ КОД">
    <button class="card-btn" style="background:#c2185b;padding:14px 16px;font-size:14px" onclick="activatePromo()">Активировать</button>
  </div>
  <div id="promo-status" style="color:#8aa;font-size:12px;text-align:center"></div>
</div>

<div id="withdraw" class="modal">
  <button class="close-modal" onclick="closeModal('withdraw')">✕</button>
  <div class="modal-header" style="color:#e74c3c">💸 Вывод звёзд</div>
  <div class="modal-sub">От 50 до 1000 ⭐ за заявку. Звёзды спишутся сразу; если админ отклонит — вернутся на баланс.</div>
  <div style="display:flex;gap:8px;align-items:center;justify-content:center;width:100%;max-width:350px;margin:16px 0">
    <input id="wd-input" inputmode="numeric" value="50">
    <span style="font-size:26px">⭐</span>
  </div>
  <div id="wd-chips" style="display:flex;gap:8px;justify-content:center;margin-bottom:14px;flex-wrap:wrap">
    <button class="bet-chip" onclick="wdSet(50)">50</button>
    <button class="bet-chip" onclick="wdSet(100)">100</button>
    <button class="bet-chip" onclick="wdSet(500)">500</button>
    <button class="bet-chip" onclick="wdSet(1000)">1000</button>
  </div>
  <button class="btn btn-red" style="max-width:250px" onclick="submitWithdraw()">Отправить заявку</button>
</div>

<div id="admin" class="modal">
  <button class="close-modal" onclick="closeModal('admin')">✕</button>
  <div class="modal-header" style="color:#e74c3c">🔔 Заявки игроков</div>
  <div class="modal-sub">Звёзды переводи вручную и жми ✓. «Подарить» — подарок выдаётся автоматически.</div>
  <button class="btn btn-teal" style="max-width:200px;padding:8px;font-size:13px" onclick="fetchRequests(true)">🔄 Обновить</button>
  <div id="admin-container" style="width:100%;display:flex;flex-direction:column;align-items:center;margin-top:10px"></div>
</div>

<div id="inventory" class="modal">
  <button class="close-modal" onclick="closeModal('inventory')">✕</button>
  <div class="modal-header" style="color:#27ae60">🎒 Инвентарь</div>
  <div class="modal-sub">«Вывести» — заявка админу, подарок придёт в Telegram.</div>
  <div id="inv-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<div id="gifts-shop" class="modal">
  <button class="close-modal" onclick="closeModal('gifts-shop')">✕</button>
  <div class="modal-header" style="color:#e74c3c">🎁 Подарки</div>
  <div class="modal-sub">Покупка за ⭐ → подарок в инвентаре → «Вывести» (заявка админу).</div>
  <div id="gifts-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<div id="topup" class="modal">
  <button class="close-modal" onclick="closeModal('topup')">✕</button>
  <div class="modal-header" style="color:#f1c40f">⭐ Пополнить звёзды</div>
  <div class="modal-sub">От 10 до 200 ⭐ за раз. После оплаты звёзды зачислятся автоматически.</div>
  <div id="topup-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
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

<div id="mines-screen" class="modal">
  <button class="close-modal" onclick="exitMines()">✕</button>
  <div id="mn-top">
    <button id="mn-fair" onclick="openFair()">🔍 Проверка честности</button>
    <div id="mn-bal">⭐ <span id="mn-stars">0</span></div>
  </div>
  <div id="mn-setup"></div>
  <div id="mn-betline">
    <input id="mn-bet" inputmode="numeric" value="10">
    <button class="mn-mchip" onclick="mnSetBet(10)">10</button>
    <button class="mn-mchip" onclick="mnAddBet(100)">+100</button>
    <button class="mn-mchip" onclick="mnAddBet(500)">+500</button>
    <button id="mn-start" onclick="mnStart()">Играть 🎄</button>
  </div>
  <div id="mn-grid"></div>
  <div id="mn-status"><div id="mn-info">Выбери мины и сумму</div><button id="mn-cash" onclick="mnCashout()" disabled style="display:none">Забрать</button></div>
  <div id="mn-hist-wrap">
    <div id="mn-hist-title">📜 История раундов</div>
    <div id="mn-hist"></div>
  </div>
</div>

<div id="fair" class="modal">
  <button class="close-modal" onclick="closeModal('fair')">✕</button>
  <div class="modal-header" style="color:#9fd4ff">🔍 Проверка честности</div>
  <div class="modal-sub">Хэш раунда известен до первого вскрытия. Сид раскрывается после конца раунда — его можно пересчитать.</div>
  <div id="fair-box"></div>
</div>

<div id="avatars" class="modal">
  <button class="close-modal" onclick="closeModal('avatars')">✕</button>
  <div class="modal-header" style="color:#f1c40f">✨ Аватарки</div>
  <div class="modal-sub">Выбранная аватарка живёт и видна всем: в краше, минах, арене и Лидерах.</div>
  <div id="av-container" style="width:100%;display:flex;flex-direction:column;align-items:center"></div>
</div>

<canvas id="game"></canvas>
<div id="runner-hud">
  <div class="rh-line rh-score" id="rh-score">🏆 Счёт: 0</div>
  <div class="rh-line rh-best" id="rh-best">Рекорд: 0</div>
  <div class="rh-line rh-moons" id="rh-moons">⭐ 0</div>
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
if(tg.setHeaderColor)tg.setHeaderColor('#141a22');
if(tg.onEvent)tg.onEvent('invoiceClosed',()=>{setTimeout(syncToServer,600);setTimeout(syncToServer,2500);setTimeout(syncToServer,6000)});
}catch(e){}
const BOT_USERNAME="MishkaRunGame_bot";
const API="https://mishka-final-mishka-final.mia0.amvera.tech";
const ADMIN_ID="8834515141";
const WD_MIN=50,WD_MAX=1000;
const AR_MIN=10,AR_MAX=1000,AR_WAIT=20,AR_SHOW=7;
const AR_COLORS=['#3b7ddd','#2e8b57','#e05656','#8e44ad','#e8a020','#16a085'];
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
function bell(v,w){tone(1046,'triangle',v,.28,w||0);tone(1319,'triangle',v*.85,.3,(w||0)+.08);tone(1568,'triangle',v*.7,.35,(w||0)+.16)}
function sfx(k){try{if(!sound.on)return;
if(k==='click'){tone(660,'sine',.10,.06);tone(990,'sine',.06,.05,.03)}
else if(k==='jump'){toneSlide(300,540,'sine',.08,.18);bell(.05,.02)}
else if(k==='star'){tone(1175,'triangle',.12,.08);tone(1568,'triangle',.10,.14,.05);tone(2093,'sine',.06,.18,.10)}
else if(k==='boom'){noise(.32,.8);tone(80,'sawtooth',.22,.9);tone(44,'sine',.26,1.6);toneSlide(500,22,'sine',.18,1.3)}
else if(k==='launch'){noise(.34,.9);toneSlide(60,340,'sawtooth',.3,1.2);bell(.08,.15)}
else if(k==='tick'){tone(880,'sine',.08,.05)}
else if(k==='go'){[660,880,1320].forEach((f,i)=>tone(f,'square',.1,.09,i*.07))}
else if(k==='cash'){[784,1046,1318,1568].forEach((f,i)=>tone(f,'sine',.16,.2,i*.07));tone(2093,'sine',.08,.3,.3)}
else if(k==='win'){[659,784,1046,1319,1568].forEach((f,i)=>tone(f,'triangle',.15,.28,i*.09));bell(.1,.5)}
else if(k==='gift'){[659,784,988,1318].forEach((f,i)=>tone(f,'sine',.14,.3,i*.12))}
else if(k==='bell'){bell(.13,0)}
else if(k==='cellok'){tone(880,'triangle',.14,.12);bell(.08,.1)}
else if(k==='cellboom'){noise(.35,.7);tone(80,'sawtooth',.28,.6);toneSlide(500,30,'sine',.2,.8)}
}catch(e){}}
function haptic(k){try{if(k==='heavy')tg.HapticFeedback.impactOccurred('heavy');else if(k==='light')tg.HapticFeedback.impactOccurred('light');else tg.HapticFeedback.notificationOccurred('success')}catch(e){}}

// ===== ГУЛ ДВИГАТЕЛЯ =====
let crEngine=null;
function engineStart(){engineStop();if(!sound.on)return;const c=getAudio();if(!c)return;
try{const o=c.createOscillator(),g=c.createGain(),f=c.createBiquadFilter();
o.type='sawtooth';o.frequency.value=62;f.type='lowpass';f.frequency.value=420;
g.gain.value=0;g.gain.setTargetAtTime(.12,c.currentTime,.3);
o.connect(f);f.connect(g);g.connect(c.destination);o.start();crEngine={o,g}}catch(e){}}
function engineStop(){if(!crEngine)return;try{if(audioCtx)crEngine.g.gain.setTargetAtTime(0,audioCtx.currentTime,.12);const o=crEngine.o;setTimeout(()=>{try{o.stop()}catch(e){}},450)}catch(e){}crEngine=null}

// ===== ЗВУК ВЕТРА =====
let snowNode=null;
function startRainAudio(){stopRainAudio();if(!sound.on)return;const c=getAudio();if(!c)return;
try{const len=c.sampleRate*2,buf=c.createBuffer(1,len,c.sampleRate),ch=buf.getChannelData(0);
for(let i=0;i<len;i++)ch[i]=(Math.random()*2-1)*.5;
const s=c.createBufferSource();s.buffer=buf;s.loop=true;
const lp=c.createBiquadFilter();lp.type='lowpass';lp.frequency.value=700;
const g=c.createGain();g.gain.value=0;g.gain.setTargetAtTime(.07,c.currentTime,.8);
s.connect(lp);lp.connect(g);g.connect(c.destination);s.start();
snowNode={s,g}}catch(e){}}
function stopRainAudio(){if(!snowNode)return;const c=audioCtx;
try{snowNode.g.gain.setTargetAtTime(0,c.currentTime,.15);const s=snowNode.s;setTimeout(()=>{try{s.stop()}catch(e){}},600)}catch(e){}
snowNode=null}

// ===== МУЗЫКА =====
const MUSIC_CFG={
menu:{step:260,chords:[[659,784,1046],[587,740,988],[523,659,880],[587,740,988]],lead:'triangle',lv:.05,ld:.5,kick:false},
runner:{step:150,chords:[[659,659,784],[659,659,784],[659,784,1046],[587,740,988]],lead:'triangle',lv:.05,ld:.26,kick:true},
crash:{step:170,chords:[[440,523,659],[494,587,740],[440,523,659],[392,494,587]],lead:'triangle',lv:.05,ld:.22,kick:true},
mines:{step:280,chords:[[523,659,784],[440,523,659],[494,587,740],[523,659,784]],lead:'sine',lv:.04,ld:.4,kick:false},
arena:{step:160,chords:[[440,523,659],[523,587,740],[440,523,659],[392,494,587]],lead:'triangle',lv:.05,ld:.24,kick:true}};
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
['touchstart','mousedown','keydown'].forEach(ev=>document.addEventListener(ev,()=>getAudio(),{passive:true}));
document.addEventListener('visibilitychange',()=>{if(document.hidden){musicStop();stopRainAudio();engineStop();if(isRunner&&!rOver)paused=true}else{if(isRunner&&!rOver){paused=false;if(sound.on){if(!music.mode)setMusic('runner');startRainAudio()}}else if(!isRunner&&sound.on){if(!music.mode)setMusic('menu')}}});

// ===== СОСТОЯНИЕ =====
let state=null;
try{state=JSON.parse(localStorage.getItem('mishkaV17'))}catch(e){}
if(!state)state={stars:0,best:0,lastDaily:'',dailyClaimed:'',streak:0};
if(!Array.isArray(state.inv))state.inv=[];
if(!Array.isArray(state.mnHist))state.mnHist=[];
if(!state.stats)state.stats={games:0,starsEarned:0,crashWins:0,maxMult:0,arenaWins:0};
let pendingRunStars=0;

const myUid=()=>{const u=tg.initDataUnsafe&&tg.initDataUnsafe.user;return u?String(u.id):'0'};
function isAdmin(){return myUid()===ADMIN_ID}
function mskDay(){return new Date(Date.now()+3*3600000).toISOString().slice(0,10)}

let syncDirty=false;
function saveState(){try{localStorage.setItem('mishkaV17',JSON.stringify(state))}catch(e){}syncDirty=true;updateHUD()}
async function apiPost(ep,body){try{const r=await fetch(API+ep,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const d=await r.json();
if(d&&d.error==='auth'){toast('⚠️ Ошибка авторизации: на сервере стоит не тот токен бота',true)}
return d}catch(e){return null}}
async function apiGet(ep){try{const r=await fetch(API+ep);return await r.json()}catch(e){return null}}

// Сервер — единственный источник правды по звёздам.
async function syncToServer(){try{if(!tg.initData)return;
const res=await fetch(API+'/api/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({initData:tg.initData,best:state.best,avatar:state.avatar,gifts:state.inv.map(x=>x.g),runStars:pendingRunStars})});const d=await res.json();
if(d.ok&&d.you){const sv=d.you.stars||0;
if(sv!==(state.stars||0)){state.stars=sv}
if(d.you.best>(state.best||0))state.best=d.you.best;
pendingRunStars=0;syncDirty=false;saveState()}}catch(e){}}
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
const r=await apiPost('/api/topup',{initData:tg.initData||'',stars:n});
if(r&&r.ok&&r.invoice){try{tg.openInvoice(r.invoice);
toast('⭐ После оплаты звёзды зачислятся автоматически');
return}catch(e){}}
tg.showAlert('Сервер оплаты недоступен. Попробуй позже.');haptic('heavy')}

// ===== ПРОМОКОД: даёт звёзды =====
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
if(r&&r.ok){saveState();syncToServer();
if(st)st.innerText='✅ Активировано: +'+r.reward+' ⭐';
toast('🎉 Промокод активирован! +'+r.reward+' ⭐');sfx('gift');haptic('success');
inp.value='';updateHUD()}
else{const er=r&&r.error;const msg=er==='used'?'Ты уже активировал этот код':(er==='max'?'Активации закончились':(er==='nocode'?'Промокод не найден':'Сервер недоступен'));
if(st)st.innerText='❌ '+msg;toast(msg,true);haptic('heavy')}}

// ===== ВЫВОД ЗВЁЗД (50–1000) =====
function openWithdraw(){sfx('click');
$('wd-input').value=Math.max(WD_MIN,Math.min(WD_MAX,parseInt($('wd-input').value,10)||WD_MIN));
$('withdraw').style.display='flex'}
function wdSet(n){$('wd-input').value=n;sfx('click')}
async function submitWithdraw(){sfx('click');
const n=parseInt($('wd-input').value,10);
if(isNaN(n)||n<WD_MIN||n>WD_MAX){toast(`Вывод от ${WD_MIN} до ${WD_MAX} ⭐`,true);haptic('heavy');return}
if(n>state.stars){toast('Не хватает звёзд на балансе',true);haptic('heavy');return}
const r=await apiPost('/api/request',{initData:tg.initData||'',req:{type:'stars',n:n}});
if(r&&r.ok){state.stars-=n;saveState();
toast('💸 Заявка на вывод отправлена! Админ получит уведомление.');sfx('cash');haptic('success');
closeModal('withdraw')}
else{const er=r&&r.error;
toast(er==='range'?`Вывод от ${WD_MIN} до ${WD_MAX} ⭐`:(er==='stars'?'Не хватает звёзд (сервер)':'Сервер недоступен'),true);haptic('heavy')}}

// ===== ПОДАРКИ (за ⭐) =====
const giftsData=[
{id:'tg15',emoji:'🧸',name:'Мишка',price:15},
{id:'tg25',emoji:'🎁',name:'Подарочек',price:25}];
function renderGifts(){sfx('click');const c=$('gifts-container');c.innerHTML='';
giftsData.forEach(g=>{
c.innerHTML+=`<div class="card"><div class="gift-anim" style="font-size:30px">${g.emoji}</div>
<div class="card-info">${g.name}<br>
<span style="font-size:11px;color:#8aa">покупка: заявка админу → подарок в Telegram</span><br>
<span style="color:#f1c40f;font-size:13px">⭐ ${g.price}</span></div>
<button class="card-btn" style="background:#e74c3c" onclick="buyGift('${g.id}')">Купить</button></div>`});
$('gifts-shop').style.display='flex'}
async function buyGift(id){sfx('click');const g=giftsData.find(x=>x.id===id);if(!g)return;
if(state.stars<g.price){tg.showAlert('Не хватает звёзд! Нужно ⭐ '+g.price+', у тебя ⭐ '+state.stars+'.');haptic('heavy');return}
const r=await apiPost('/api/buygift',{initData:tg.initData||'',gift:id});
if(r&&r.ok){state.stars=r.stars;state.inv.push({g:id,ts:Date.now()});
saveState();syncToServer();
toast(`${g.emoji} Подарок успешно куплен!`);sfx('gift');haptic('success');
const c=$('gifts-container');
c.innerHTML=`<div class="card me" style="flex-direction:column;gap:6px;text-align:center">
<div class="gift-anim" style="font-size:34px">${g.emoji}</div>
<div style="font-weight:900;font-size:16px;color:#2ecc71">Подарок успешно куплен 🎉</div>
<div style="font-size:12px;color:#8aa">${g.name} уже в инвентаре</div>
<button class="btn btn-green" style="max-width:220px;margin-top:4px" onclick="withdrawGift(${state.inv.length-1},'gifts')">Вывести</button>
<button class="btn" style="background:#333;max-width:220px" onclick="renderGifts()">Назад к подаркам</button></div>`}
else{const er=r&&r.error;
toast(er==='stars'?'Не хватает звёзд (сервер)':'Не удалось купить — сервер недоступен',true);haptic('heavy')}}
function renderInventory(){sfx('click');const c=$('inv-container');c.innerHTML='';
if(!state.inv.length)c.innerHTML='<div style="color:#667;font-size:13px;text-align:center;margin-top:10px">Пока пусто. Купи подарок в «Подарках» 🎁</div>';
state.inv.forEach((it,i)=>{const g=giftsData.find(x=>x.id===it.g);if(!g)return;
c.innerHTML+=`<div class="card"><div class="gift-anim" style="font-size:28px">${g.emoji}</div>
<div class="card-info">${g.name}<br><span style="font-size:11px;color:#8aa">вывести — заявка админу, придёт в Telegram</span></div>
<button class="card-btn" style="background:#e67e22" onclick="withdrawGift(${i},'inv')">Вывести</button></div>`});
$('inventory').style.display='flex'}
async function withdrawGift(i,from){const it=state.inv[i];if(!it)return;
const g=giftsData.find(x=>x.id===it.g);if(!g)return;
state.inv.splice(i,1);saveState();
const r=await apiPost('/api/request',{initData:tg.initData||'',req:{type:'gift',id:it.g,gift:g.name,stars:g.price}});
if(r&&r.ok){toast('💸 Заявка на вывод отправлена! Админ получит уведомление.');sfx('cash')}
else{state.inv.splice(i,0,it);saveState();toast('Не удалось отправить заявку — сервер недоступен',true);haptic('heavy')}
if(from==='gifts')renderGifts();else renderInventory()}

// ===== ЗАЯВКИ АДМИНА =====
async function fetchRequests(manual){if(!isAdmin())return;
const r=await apiGet('/api/requests');
const c=$('admin-container');c.innerHTML='';
if(!r||!r.ok){c.innerHTML='<div style="color:#e74c3c;font-size:13px">Сервер недоступен</div>';if(manual)toast('Сервер недоступен',true);return}
if(!r.list||!r.list.length){c.innerHTML='<div style="color:#667;font-size:13px">Заявок нет 🎉</div>';return}
r.list.forEach(q=>{
const who=escH(q.name||'игрок');
const un=escH(q.username||'');
const what=q.type==='stars'?('💸 '+escH(String(q.n||0))+' ⭐'):('🎁 '+escH(q.gift||'подарок'));
let btns=q.type==='gift'
?`<button class="card-btn" style="background:#27ae60" onclick="autoGift('${q.id}')">🎁 Подарить</button>`
:`<button class="card-btn" style="background:#27ae60" onclick="doneReq('${q.id}')">✓</button><button class="card-btn" style="background:#e74c3c" onclick="doneReq('${q.id}',true)">✕</button>`;
c.innerHTML+=`<div class="card"><div class="card-info">${who}${un?` <span style="color:#8ab4f8">${un}</span>`:''}<br>
<span style="font-size:11px;color:#8aa">${what} · ID ${escH(String(q.uid||''))}</span></div>
${q.username?`<button class="card-btn" style="background:#2f7fd4" onclick="openChat('${un}')">💬</button>`:''}
${btns}</div>`})}
async function autoGift(id){await apiPost('/api/requests/done',{id:id,mode:'auto'});sfx('click');toast('🎁 Подарок выдан игроку автоматически');fetchRequests(true)}
async function doneReq(id,cancel){await apiPost('/api/requests/done',{id:id,cancel:!!cancel});sfx('click');toast(cancel?'✕ Отклонено — игроку придёт уведомление':'✓ Принято — игроку придёт уведомление');fetchRequests(true)}
function renderAdmin(){sfx('click');fetchRequests(true);$('admin').style.display='flex'}

// ===== ЛИДЕРЫ =====
const LB_COLORS=['#7fd4ff','#ffd76a','#8fffb0','#ff9ad5','#ffb37f','#b39bff','#7fffe0','#ff7a7a','#a8e6ff','#ffe28a','#ffa8ec','#9dffb3','#ffb0b0','#c8ff8a','#8ad8ff'];
async function openLeaderboard(){sfx('click');$('leaderboard').style.display='flex';
const c=$('lb-container');c.innerHTML='<div style="color:#667;font-size:13px">Загружаю…</div>';
const r=await apiGet('/api/leaderboard');
if(!r||!r.ok||!r.top){c.innerHTML='<div style="color:#e74c3c;font-size:13px">Сервер недоступен</div>';return}
const onlineNames=(r.top||[]).filter(p=>p.online).map(p=>p.name).slice(0,10);
c.innerHTML=`<div style="text-align:center;margin-bottom:8px"><span class="dot-on" style="color:#4cd137;font-weight:bold">🟢</span> <span style="color:#4cd137;font-weight:bold">Онлайн: ${r.online!=null?r.online:'—'}</span> · <span style="color:#8ab4f8;font-weight:bold">👥 Всего: ${r.total!=null?r.total:r.top.length}</span></div>`;
if(onlineNames.length)c.innerHTML+=`<div style="color:#4cd137;font-size:12px;text-align:center;margin-bottom:8px">Сейчас в сети: ${onlineNames.map(escH).join(', ')}</div>`;
r.top.forEach((p,i)=>{
const medal=i===0?'🥇':(i===1?'🥈':(i===2?'🥉':''));
const me=String(p.id)===myUid(),online=!!p.online;
const col=LB_COLORS[i%LB_COLORS.length];
c.innerHTML+=`<div class="card${me?' me':''}" style="flex-direction:column;align-items:center;gap:4px;border-color:${col};box-shadow:0 0 10px ${col}44">
<div style="display:flex;align-items:center;gap:8px">${medal?`<span style="font-size:20px">${medal}</span>`:`<span style="font-size:16px;color:${col}">${i+1}</span>`}
${avaHTML(p.avatar||'snow',26)}
<span style="font-size:15px;font-weight:900;color:${col}">${online?'<span class="dot-on">🟢</span> ':''}${escH(p.name)}${me?' <span style="color:#f1c40f">(ты)</span>':''}</span></div>
<div style="color:${col};font-weight:bold;font-size:13px;opacity:.92">Рекорд: ${p.best||0} · ⭐ ${p.wallet||0}</div></div>`})}

// ===== БОНУС ДНЯ (через сервер, ничего не слетает) =====
function dailyBonus(){sfx('click');
const d=mskDay();
if(state.lastDaily!==d){state.lastDaily=d;state.streak=(state.streak||0)+1}
if(state.dailyClaimed===d){toast('🎁 Бонус уже получен, приходи завтра!',true);return}
const streak=Math.min(state.streak||1,7);
const s=streak;
pendingRunStars+=s;state.dailyClaimed=d;
if(streak===7)toast(`🎁 Бонус: +${s} ⭐! Серия 7 дней — максимум!`);
else toast(`🎁 Бонус дня: +${s} ⭐ · серия ${streak}/7 дней`);
sfx('cash');haptic('success');saveState();syncToServer()}

// ===== СТАТИСТИКА =====
function renderStats(){sfx('click');const c=$('stats-container');const s=state.stats;
const rows=[['Забегов сыграно',s.games],['Звёзд собрано в раннере','⭐ '+s.starsEarned],
['Рекорд забега',Math.floor(state.best||0)],['Побед в краше',s.crashWins||0],
['Побед в арене',s.arenaWins||0],['Лучший множитель','x'+(s.maxMult||0).toFixed(2)]];
c.innerHTML=rows.map(r=>`<div class="stat-row"><span>${r[0]}</span><b>${r[1]}</b></div>`).join('');
$('stats').style.display='flex'}

// ===== ПРИГЛАЩЕНИЕ =====
function inviteFriend(){sfx('click');
const link='https://t.me/'+BOT_USERNAME+'?start='+myUid();
const txt='Заходи в Мишку 🐻 — краш, мины, арена!';
try{tg.openTelegramLink('https://t.me/share/url?url='+encodeURIComponent(link)+'&text='+encodeURIComponent(txt))}
catch(e){toast('Ссылка: '+link)}}

// ===== АВАТАРКИ =====
if(!state.avatar)state.avatar='snow';
const AVATARS=[
{id:'snow',e:'❄️'},{id:'star',e:'⭐'},{id:'bear',e:'🐻'},{id:'gift',e:'🎁'},
{id:'rocket',e:'🚀'},{id:'crown',e:'👑'},{id:'fire',e:'🔥'},{id:'gem',e:'💎'},
{id:'santa',e:'🎅'},{id:'tree',e:'🎄'}];
function avaHTML(aid,size){const a=AVATARS.find(x=>x.id===aid)||AVATARS[0];
const d=(String(aid).charCodeAt(0)%9)/10;
return`<span class="ava av-${a.id}" style="width:${size}px;height:${size}px;font-size:${Math.round(size*.55)}px"><span class="em" style="animation-delay:-${d}s">${a.e}</span></span>`}
function renderAvatars(){sfx('click');const c=$('av-container');c.innerHTML='';
AVATARS.forEach(a=>{
const on=state.avatar===a.id;
c.innerHTML+=`<div class="card${on?' me':''}" onclick="pickAvatar('${a.id}')" style="cursor:pointer">
${avaHTML(a.id,52)}
<div class="card-info">${a.e} Аватарка</div>
<button class="card-btn" style="background:${on?'#1e8449':'#2f7fd4'}">${on?'✓ Выбрана':'Выбрать'}</button></div>`});
$('avatars').style.display='flex'}
function pickAvatar(id){sfx('bell');haptic('light');state.avatar=id;saveState();
renderAvatars();updateHUD();
toast('✨ Аватарка обновлена — её увидят все')}

function updateHUD(){const s=$('stars');if(s)s.innerText=state.stars;
const cw=$('cb-wallet');if(cw)cw.innerText=state.stars;
const as=$('ar-stars');if(as)as.innerText=state.stars;
const ms=$('mn-stars');if(ms)ms.innerText=state.stars;
const ha=$('hud-ava');if(ha)ha.innerHTML=avaHTML(state.avatar,26);
const rl=$('rec-line');if(rl)rl.innerText='Рекорд забега: '+Math.floor(state.best||0);
const ab=$('admin-btn');if(ab)ab.style.display=isAdmin()?'block':'none'}

// ===== АРЕНА =====
let isArena=false,arState=null,arStake=10,arLastPoll=0,arShownRes=-1;
function openArena(){sfx('click');
$('menu').style.display='none';$('arena-screen').style.display='flex';
isArena=true;setMusic('arena');updateHUD();arPoll(true)}
function exitArena(){isArena=false;
$('arena-screen').style.display='none';$('ar-res').style.display='none';
$('menu').style.display='flex';setMusic('menu');updateHUD();syncToServer()}
function arSetStake(n){arStake=n;sfx('click');
document.querySelectorAll('.ar-chip').forEach(b=>b.classList.toggle('sel',b.innerText.trim()==='⭐ '+n))}
async function arPoll(force){if(!isArena)return;
const now=Date.now();
if(!force&&now-arLastPoll<500)return;arLastPoll=now;
const r=await apiPost('/api/arena/state',{initData:tg.initData||''});
if(r&&r.ok){arState=r;
if(r.stars!=null){state.stars=r.stars;saveState()}
renderArena()}}
function renderArena(){if(!isArena||!arState)return;
const panel=$('ar-panel'),empty=$('ar-empty'),center=$('ar-center'),totalEl=$('ar-total');
const ph=$('ar-phase'),tf=$('ar-timerfill'),act=$('ar-action');
const rnd=arState.round;
if(!rnd){empty.style.display='flex';center.style.display='none';
panel.querySelectorAll('.ar-seg').forEach(s=>s.remove());
ph.textContent='Ожидание игроков — сделай ставку первым!';
tf.style.width='0%';
act.className='';act.innerText='Занять место ⭐ '+arStake;
$('ar-hash').innerText='Хэш игры: —';$('ap-list').innerHTML='';
return}
empty.style.display='none';
const players=rnd.players||[];
const total=players.reduce((a,p)=>a+(p.stake||0),0);
if(!players.length){empty.style.display='flex';center.style.display='none'}
else{
empty.style.display='none';center.style.display='flex';
totalEl.innerText='⭐ '+total;
panel.querySelectorAll('.ar-seg').forEach(s=>s.remove());
players.forEach((p,i)=>{
const seg=document.createElement('div');
seg.className='ar-seg';
seg.style.background=AR_COLORS[i%AR_COLORS.length];
seg.style.width=(total>0?(p.stake/total*100):100/Math.max(1,players.length))+'%';
seg.innerHTML=`<div class="ar-ava">${avaHTML(p.avatar||'snow',52)}</div><div class="ar-amt">⭐ ${p.stake} · ${p.chance}%</div>`;
panel.appendChild(seg)})}
const myUidIn=players.some(p=>p.uid===myUid());
const l=$('ap-list');
l.innerHTML=players.map(p=>`<div class="ap-row${p.uid===myUid()?' mine':''}"><span class="ap-name">${escH(p.name)}${p.uid===myUid()?' (ты)':''}</span><span class="ap-amt">⭐ ${p.stake}</span><span class="ap-chance">${p.chance}%</span></div>`).join('');
if(rnd.phase==='countdown'){
ph.innerHTML='⏱ До розыгрыша: '+rnd.left+' с';
tf.style.width=((AR_WAIT-rnd.left)/AR_WAIT*100)+'%';
if(myUidIn){act.className='cancel';act.innerText='✕ Отменить ставку (⭐ возврат)'}
else{act.className='';act.innerText=players.length>=rnd.maxp?'Раунд полон — жди следующего':'Занять место ⭐ '+arStake}
$('ar-hash').innerText='Хэш игры: '+rnd.hash.slice(0,8)+'…'+rnd.hash.slice(-4)}
else{
ph.innerHTML='🎉 Раунд завершён';
tf.style.width='100%';
act.className='cool';act.innerText='Ждём новый раунд…';
if(rnd.result&&rnd.result.uid===myUid()&&arShownRes!==rnd.id){arShownRes=rnd.id;arShowResult(rnd.result)}
$('ar-hash').innerText='Хэш игры: '+(rnd.result?('раскрыт · сид '+(rnd.result.seed||'').slice(0,8)+'…'):'—')}}
function arAction(){sfx('click');
const rnd=arState&&arState.round;
if(!rnd||rnd.phase!=='countdown'||!rnd.players.length){arBet();return}
if(rnd.players.some(p=>p.uid===myUid())){arCancel();return}
if(rnd.players.length>=rnd.maxp){toast('Раунд полон — жди следующего',true);return}
arBet()}
async function arBet(){
if(arState&&arState.round&&arState.round.phase!=='countdown'){toast('Раунд уже идёт — жди следующий',true);return}
if(arStake>state.stars){toast('Не хватает звёзд',true);haptic('heavy');return}
const r=await apiPost('/api/arena/bet',{initData:tg.initData||'',stake:arStake});
if(r&&r.ok){state.stars=r.stars;saveState();
toast('🏟 Место занято! Раунд начнётся, когда зайдёт первый игрок.');sfx('cash');haptic('success');
arPoll(true)}
else{const er=r&&r.error;
toast(er==='range'?'Ставка от 10 до 1000 ⭐':(er==='stars'?'Не хватает звёзд (сервер)':(er==='closed'?'Раунд закрыт':(er==='already'?'Ты уже в раунде':(er==='full'?'Раунд полон':'Сервер недоступен')))),true);haptic('heavy')}}
async function arCancel(){sfx('click');
const r=await apiPost('/api/arena/cancel',{initData:tg.initData||''});
if(r&&r.ok){toast('✕ Ставка отменена — звёзды вернулись');sfx('tick');arPoll(true)}
else{const er=r&&r.error;
toast(er==='closed'?'Раунд уже разыгрывается — отменить нельзя':(er==='nobet'?'У тебя нет ставки в этом раунде':'Сервер недоступен'),true);haptic('heavy')}}
function arShowResult(res){
$('ar-res-title').innerText='Игра #'+((arState&&arState.round&&arState.round.id)||'');
$('ar-res-name').innerText=res.name||'—';
$('ar-res-ava').innerHTML=avaHTML(res.avatar||'snow',44);
$('ar-res-mult').innerText='x'+Number(res.mult).toFixed(2);
$('ar-res-mult').style.background=res.uid===myUid()?'#2ecc71':'#8a8a8e';
$('ar-res-win').innerText=res.win;
$('ar-res-chance').innerText='Шанс '+res.chance+'%';
$('ar-res-role').innerText=res.uid===myUid()?'Победитель — это ты! 🎉':'Победитель';
$('ar-res').style.display='flex';
if(res.uid===myUid()){sfx('win');haptic('success');state.stats.arenaWins=(state.stats.arenaWins||0)+1;saveState()}
else sfx('bell')}
function arCloseRes(){$('ar-res').style.display='none';sfx('click')}

// ===== КРАШ v34 =====
// Цвета иксов: 1.01–1.99 серый, 2–3.99 жёлтый, 4–5.99 синий,
// 6–7.99 фиолетовый, 8–10 красный.
// Автовывод полностью серверный — клиент только отображает.
const ccv=$('cr-canvas'),cctx=ccv.getContext('2d');
let cW=340,cH=300;
const BET_MS=10000;
const BET_MIN=10,BET_MAX=5000;
let isCrash=false;
let crSched=null,crSrvNow=0,crLocNow=0,crSyncLocal=0,crPollBusy=false;
let crPhase='bet',crFlyT=0,crMult=1;
let crBet=0,crPlaced=false,crCashed=false,crFrozen=0;
let crAutoOn=true,crAutoX=1.5;
let crSeenIdx=-1,crBoomedIdx=-1,crSawFly=false;
let crLastFly=null;
let crStars=[],crShake=0,crFlash=0;
let crShards=[],crTrail=[],crSparks=[],crSmoke=[],crFloat=null;
let crBoomAnim=0,crBoomT=0,crBoomX=0;
let crBoomPX=0,crBoomPY=0;
let crIgnite=0,crLastSec=-1;
let crRows=[],crLastFeedT=0;
let crRocketX=0,crRocketY=0;

function crColor(m){return m<2?'#9aa3ad':(m<4?'#f1c40f':(m<6?'#4db2ff':(m<8?'#a86bff':'#ff4d4d')))}

function serverMs(){return crSrvNow+(Date.now()-crLocNow)}

function resizeCrash(){cW=ccv.clientWidth||340;cH=ccv.clientHeight||300;
ccv.width=cW*DPR;ccv.height=cH*DPR;cctx.setTransform(DPR,0,0,DPR,0,0);
crStars=[];for(let i=0;i<70;i++)crStars.push({x:Math.random()*cW,y:Math.random()*cH,r:.3+Math.random()*1.3,p:Math.random()*6.28,z:.3+Math.random()*.9})}

function openCrash(){sfx('click');
$('menu').style.display='none';$('crash-screen').style.display='flex';
isCrash=true;crSched=null;crSeenIdx=-1;crPhase='bet';crMult=1;crPlaced=false;crCashed=false;crFrozen=0;
crSawFly=false;crBoomedIdx=-1;crLastFly=null;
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

function triggerBoom(x,roundIdx,px,py){if(crBoomAnim)return;
if(roundIdx!=null&&roundIdx===crBoomedIdx)return;
crBoomAnim=1;crBoomT=0;crBoomX=Number(x||0);
if(roundIdx!=null)crBoomedIdx=roundIdx;
crBoomPX=(px!=null)?px:crRocketX;crBoomPY=(py!=null)?py:crRocketY;
crShake=7;crFlash=.3;engineStop();
sfx('boom');haptic('heavy');
crShards=[];for(let i=0;i<22;i++){const a=Math.random()*6.28,sp=1.2+Math.random()*4;
crShards.push({x:crBoomPX,y:crBoomPY,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp-1.6,l:60+Math.random()*46,c:i%3===0?'#fff6cf':(i%3===1?'#ffd54a':'#ff8a3c')})}
crSmoke=[];for(let i=0;i<12;i++){crSmoke.push({x:crBoomPX+(Math.random()-.5)*20,y:crBoomPY+(Math.random()-.5)*20,r:8+Math.random()*10,l:80+Math.random()*60})}
crTrail=[];
if(crPlaced&&!crCashed){toast('💥 Ракета взорвалась на x'+crBoomX.toFixed(2)+' — ставка сгорела',true)}}

async function crashPoll(){if(crPollBusy||!isCrash)return;crPollBusy=true;
try{const r=await apiPost('/api/crash/state',{initData:tg.initData||''});
if(r&&r.ok&&r.schedule&&r.schedule.length){
crSched=r.schedule;
crSrvNow=r.now;crLocNow=Date.now();crSyncLocal=crLocNow;
const wasCash=crCashed;
crPlaced=!!r.me;
if(r.me&&r.me.cash){crCashed=true;crFrozen=r.me.mult}
else if(!r.me){crCashed=false;crFrozen=0}
if(!wasCash&&crCashed&&r.me&&r.me.mult){sfx('cash');haptic('success');
state.stats.crashWins=(state.stats.crashWins||0)+1;
if(r.me.mult>(state.stats.maxMult||0))state.stats.maxMult=r.me.mult;saveState()}
// Баланс приходит и в stars, и в wallet — берём что есть
const sv=(r.stars!=null)?r.stars:r.wallet;if(sv!=null){state.stars=sv;saveState()}
const oc=$('cr-online');if(oc)oc.innerText='🟢 Онлайн: '+(r.online||0)+' 👥';
renderChips(r.hist||[]);
crRows=(r.bets||[]).map(b=>({name:b.name,uid:b.uid,amt:b.amt,cash:b.cash,mlt:b.mult,avatar:b.avatar||'snow',mine:b.uid===myUid()}));
}}catch(e){}
crPollBusy=false}

function renderChips(arr){const c=$('cr-chips');if(!c)return;
c.innerHTML=arr.map((m,i)=>{return`<span class="cr-chip${i===0?' hot':''}" style="color:${crColor(Number(m))}">x${Number(m).toFixed(2)}</span>`}).join('')}

function renderFeedLive(){
if(Date.now()-crLastFeedT<120)return;crLastFeedT=Date.now();
const l=$('cb-list');if(!l)return;
const mNow=crPhase==='fly'?crMult:1;
let html='';
(crRows||[]).forEach(x=>{
let mult;
if(x.cash)mult='x'+Number(x.mlt).toFixed(2)+' ✓';
else if(crPhase==='bet')mult='—';
else mult='x'+mNow.toFixed(2);
let pot;
if(crPhase==='bet')pot='⭐ '+x.amt;
else pot='⭐ '+x.amt+' → <span class="pot">'+Math.floor(x.amt*(x.cash?x.mlt:mNow))+' ⭐</span>';
html+=`<div class="cb-row${x.mine?' mine':''}">
<div class="cb-ava">${avaHTML(x.avatar||'snow',28)}</div>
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
if(crAutoX<1.10)crAutoX=1.10;if(crAutoX>9.99)crAutoX=9.99;
$('auto-x').innerText='x '+crAutoX.toFixed(2);sfx('click')}
async function submitBet(){sfx('click');
if(crPhase!=='bet'){toast('Окно ставок закрыто',true);return}
if(crPlaced){toast('Ставка уже принята',true);return}
let amt=parseInt(betInput.value,10);
if(isNaN(amt)){toast('Впиши сумму ставки (10–5000 ⭐)',true);haptic('heavy');return}
if(amt<BET_MIN||amt>BET_MAX){toast(`Ставка от ${BET_MIN} до ${BET_MAX} звёзд`,true);haptic('heavy');return}
closeBetModal();
const r=await apiPost('/api/crash/bet',{initData:tg.initData||'',amount:amt,auto:crAutoOn?crAutoX:null});
if(r&&r.ok){const ns=(r.stars!=null)?r.stars:r.wallet;if(ns!=null){state.stars=ns}
saveState();
crPlaced=true;crBet=amt;crCashed=false;
toast(`⭐ Ставка ${amt} принята${crAutoOn?' · авто x'+crAutoX.toFixed(2):''}`);
renderFeedLive()}
else{const er=r&&r.error;
toast(er==='closed'?'Окно ставок закрыто':(er==='already'?'Ставка уже принята':(er==='stars'?'Не хватает звёзд (сервер)':(er==='range'?'Ставка вне диапазона':'Сервер недоступен'))),true);haptic('heavy')}}
function crashAction(){sfx('click');
if(crPhase==='bet')openBetModal();
else if(crPhase==='fly'&&crPlaced&&!crCashed)doCashout()}
async function doCashout(){if(!crPlaced||crCashed||crPhase!=='fly')return;
const r=await apiPost('/api/crash/cashout',{initData:tg.initData||'',idx:crSeenIdx});
if(r&&r.ok){const ns=(r.stars!=null)?r.stars:r.wallet;if(ns!=null){state.stars=ns}
saveState();
crCashed=true;crFrozen=r.mult;
crSparks=[];for(let i=0;i<22;i++){const a=Math.random()*6.28,sp=1.5+Math.random()*4;
crSparks.push({x:crRocketX,y:crRocketY,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp-1.5,l:30+Math.random()*22,c:i%2?'#f1c40f':'#ffe9a8'})}
crFloat={txt:'+'+r.win+' ⭐',x:crRocketX,y:crRocketY-46,l:60};
toast(`✅ Забрал x${r.mult.toFixed(2)} → +${r.win} ⭐`);sfx('cash');haptic('success');updateHUD()}
else{const er=r&&r.error;
if(er==='nobet'||er==='closed'){crCashed=true}
else toast('Не успел — раунд закончился',true)}}

function crashTick(){if(!isCrash)return;
const now=Date.now();
if(!crPollBusy&&now-crSyncLocal>500)crashPoll();
if(!crSched){$('cr-timer').innerText='Подключаюсь…';renderFeedLive();return}
const ms=serverMs();
let cur=null;
for(let i=0;i<crSched.length;i++){const s=crSched[i];
if(ms>=s.start&&ms<s.start+BET_MS+s.fly){cur=s;break}}
if(!cur){
if(!crPollBusy)crashPoll();
$('cr-timer').innerText='Подключаюсь…';renderFeedLive();return}
const btn=$('cr-action'),tf=$('cr-timerfill'),mEl=$('cr-mult'),wEl=$('cr-win');
if(crLastFly&&crBoomedIdx!==crLastFly.idx){
const late=ms-crLastFly.endMs;
if(late>=0&&late<2500)triggerBoom(crLastFly.mult,crLastFly.idx,crLastFly.x,crLastFly.y)}
if(crLastFly&&ms-crLastFly.endMs>=2500)crLastFly=null;
if(crSeenIdx!==cur.idx){crSeenIdx=cur.idx;
crPlaced=false;crCashed=false;crFrozen=0;
crTrail=[];crIgnite=0;crFloat=null;crLastSec=-1;crSawFly=false}
const off=ms-cur.start;
if(off<BET_MS){
crPhase='bet';crMult=1;
const left=BET_MS-off;
$('cr-timer').innerText='⏱ До взлёта осталось '+Math.ceil(left/1000)+' с';
if(tf)tf.style.width=(left/BET_MS*100)+'%';
if(crPlaced){btn.className='cool';btn.innerText='⭐ Ставка '+crBet+' принята'}
else{btn.className='';btn.innerText='Сделать ставку ⭐'}
const sec=Math.ceil(left/1000);
if(sec!==crLastSec&&sec<=5&&sec>0){crLastSec=sec;sfx('tick')}
if(crBoomAnim>0){mEl.className='boom';mEl.textContent='💥 x'+crBoomX.toFixed(2);wEl.textContent=''}
else{mEl.className=sec<=3?'pulse':'';mEl.textContent='x1.00';mEl.style.color=crColor(1);wEl.textContent=''}}
else{
const t=Math.min(off-BET_MS,cur.fly);
crPhase='fly';crFlyT=t/1000;
const cap=cur.mult;
const rate=Math.log(Math.max(1.0001,cap))/(Math.max(1,cur.fly)/1000);
crMult=Math.min(cap,Math.max(1.01,Math.exp(rate*t/1000)));
if(!crSawFly){crSawFly=true;
if(t<400){sfx('launch');haptic('light');crIgnite=1}
engineStart()}
if(tf)tf.style.width='0%';
$('cr-timer').innerText='🚀 Полёт · забирай до взрыва!';
if(crPlaced&&!crCashed){
btn.className='cash';btn.innerText='Забрать x'+crMult.toFixed(2)+' ⭐'}
else if(crCashed){btn.className='cool';btn.innerText='✅ Забрано x'+crFrozen.toFixed(2)}
else{btn.className='cool';btn.innerText='Ракета летит…'}
mEl.className='';mEl.textContent='x'+crMult.toFixed(2);mEl.style.color=crColor(crMult);
wEl.textContent=crPlaced?(crCashed?('Забрано: x'+crFrozen.toFixed(2)+' → +'+Math.floor(crBet*crFrozen)+' ⭐'):'Можно забрать: '+Math.floor(crBet*crMult)+' ⭐'):'';
if(crTrail.length>36)crTrail.shift();
crTrail.push({x:crRocketX-30,y:crRocketY+16,l:36});
crLastFly={idx:cur.idx,mult:cur.mult,endMs:cur.start+BET_MS+cur.fly,x:crRocketX,y:crRocketY}}
crShake*=.9;crFlash=Math.max(0,crFlash-.02);crIgnite=Math.max(0,crIgnite-.03);
crShards.forEach(s=>{s.x+=s.vx;s.y+=s.vy;s.vy+=.12;s.l--});
crShards=crShards.filter(s=>s.l>0);
crSparks.forEach(s=>{s.x+=s.vx;s.y+=s.vy;s.vy+=.06;s.l--});
crSparks=crSparks.filter(s=>s.l>0);
crSmoke.forEach(s=>{s.r+=.4;s.l--});
crSmoke=crSmoke.filter(s=>s.l>0);
crTrail.forEach(p=>{p.l--;p.x-=1.1;p.y+=.5});
crTrail=crTrail.filter(p=>p.l>0);
if(crFloat){crFloat.y-=.7;crFloat.l--;if(crFloat.l<=0)crFloat=null}
if(crBoomAnim>0){crBoomT++;if(crBoomT>160)crBoomAnim=0}
renderFeedLive()}

function updateCrashFx(){crStars.forEach(s=>s.p+=.02+s.z*.03)}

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
if(crPhase==='fly'&&!crBoomAnim){
const p=Math.min(1,crFlyT/22);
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
const fade=crBoomT>60?Math.max(0,1-(crBoomT-60)/100):1;
const fr=34+grow*120;
const a=fade*.9;
const fg3=c.createRadialGradient(crBoomPX,crBoomPY,0,crBoomPX,crBoomPY,fr);
fg3.addColorStop(0,'rgba(255,255,220,'+a+')');
fg3.addColorStop(.45,'rgba(255,150,40,'+a*.8+')');
fg3.addColorStop(1,'rgba(255,60,20,0)');
c.fillStyle=fg3;c.beginPath();c.arc(crBoomPX,crBoomPY,fr,0,6.28);c.fill();
for(let k=0;k<3;k++){const rr=fr*1.2+k*30+crBoomT*1.6;
c.strokeStyle='rgba(255,225,160,'+Math.max(0,a*.55-k*.16)+')';c.lineWidth=Math.max(.5,3-k*.6);
c.beginPath();c.arc(crBoomPX,crBoomPY,rr,0,6.28);c.stroke()}
crShards.forEach(s=>{c.globalAlpha=Math.min(1,s.l/60);
c.fillStyle=s.c;c.fillRect(s.x-2.2,s.y-2.2,4.4,4.4)});
crSmoke.forEach(s=>{c.globalAlpha=Math.min(.35,s.l/140);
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
// ===== РАННЕР v34: 3D зимний ДЕНЬ, постоянный снег, крупный HUD.
// За прыжок ничего не начисляется. Звёзды собираются только вручную. =====
const cv=$('game'),ctx=cv.getContext('2d');
let W=0,H=0;
function resizeCv(){DPR=Math.min(2,window.devicePixelRatio||1);W=window.innerWidth;H=window.innerHeight;
cv.width=W*DPR;cv.height=H*DPR;cv.style.width=W+'px';cv.style.height=H+'px';
ctx.setTransform(DPR,0,0,DPR,0,0);groundY=H-Math.max(70,H*.14);
if(r3d.ren)resize3d()}
window.addEventListener('resize',()=>{resizeCv();initMenuBg();if(isCrash)resizeCrash()});

const BASE_SPEED=4.4,MAX_SPEED=5.8,STAR_AVG_FRAMES=540;
const LANE_X=[-2.2,0,2.2];
let isRunner=false,rOver=false,paused=false;
let speed=0,score=0,runStars=0,dist=0,tick=0,jumpBuf=0,spawnCd=60,starTimer=STAR_AVG_FRAMES;
let bearY=0,bearVy=0,onG=true,bearLane=1,bearX=0,leanZ=0,runPhase=0,printAlt=false;
let groundY=0;
let r3d={ready:false,scene:null,cam:null,ren:null,bear:null,bp:null,shadow:null,
obs:[],moons:[],snow:null,snowV:[],tracks:[],hills:[],trees:[],
debris:[],sparks:[],prints:[],cv3:null,flash:null,deadT:0,deadVy:0,deadRest:false,orbA:0};

let threeWaiters=null;
function loadThree(cb){
if(window.THREE){cb(true);return}
if(threeWaiters){threeWaiters.push(cb);return}
threeWaiters=[cb];
const trySrc=(srcs,i)=>{
if(i>=srcs.length){const w=threeWaiters;threeWaiters=null;w.forEach(f=>f(false));return}
const s=document.createElement('script');
s.src=srcs[i];
s.onload=()=>{if(window.THREE){const w=threeWaiters;threeWaiters=null;w.forEach(f=>f(true))}else trySrc(srcs,i+1)};
s.onerror=()=>trySrc(srcs,i+1);
document.head.appendChild(s)};
trySrc(['https://cdn.jsdelivr.net/npm/three@0.149.0/build/three.min.js',
'https://unpkg.com/three@0.149.0/build/three.min.js'],0)}

function resize3d(){if(!r3d.ren)return;const w=window.innerWidth,h=window.innerHeight;
r3d.ren.setSize(w,h,false);r3d.cam.aspect=w/h;r3d.cam.updateProjectionMatrix()}

function init3d(){if(r3d.ready)return;const T=window.THREE;
r3d.cv3=document.createElement('canvas');
r3d.cv3.style.cssText='position:absolute;inset:0;width:100vw;height:100vh;z-index:5;background:linear-gradient(#8ec9f5 0%,#bfe0f7 45%,#eaf5fd 100%);display:none';
document.body.appendChild(r3d.cv3);
r3d.ren=new T.WebGLRenderer({canvas:r3d.cv3,antialias:true,alpha:true});
r3d.ren.setPixelRatio(Math.min(1.6,window.devicePixelRatio||1));
r3d.ren.outputEncoding=T.sRGBEncoding;
r3d.ren.toneMapping=T.ACESFilmicToneMapping;
r3d.ren.toneMappingExposure=1.1;
r3d.scene=new T.Scene();
r3d.scene.fog=new T.Fog(0xcfe6f8,30,120);
r3d.cam=new T.PerspectiveCamera(62,1,.1,240);
r3d.cam.position.set(0,2.9,6.4);
const hemi=new T.HemisphereLight(0xe8f4ff,0x9fb8d8,1.15);r3d.scene.add(hemi);
const sunLight=new T.DirectionalLight(0xfff1cc,1.25);sunLight.position.set(-8,18,-6);r3d.scene.add(sunLight);
const rim=new T.DirectionalLight(0xcfe4ff,.4);rim.position.set(6,6,8);r3d.scene.add(rim);
const ground=new T.Mesh(new T.PlaneGeometry(30,260),new T.MeshStandardMaterial({color:0xf2f8ff,roughness:.95}));
ground.rotation.x=-Math.PI/2;ground.position.z=-105;r3d.scene.add(ground);
for(let i=0;i<14;i++){const h=new T.Mesh(new T.SphereGeometry(1.6+Math.random()*1.4,10,7),
 new T.MeshStandardMaterial({color:0xf6faff,roughness:1}));
 h.scale.y=.5;h.position.set((i%2?1:-1)*(6.5+Math.random()*6),0,-i*17-10);
 r3d.scene.add(h);r3d.hills.push(h)}
for(let i=0;i<10;i++){const t=new T.Mesh(new T.BoxGeometry(.5,.02,3),
 new T.MeshStandardMaterial({color:0xc9dbf2,roughness:.7}));
 t.position.set((i%2?1:-1)*.85,.012,-i*9);r3d.scene.add(t);r3d.tracks.push(t)}
// Яркое дневное солнце с тёплым ореолом
const sunDisc=new T.Mesh(new T.CircleGeometry(4.2,28),new T.MeshBasicMaterial({color:0xfff6cf,fog:false}));
sunDisc.position.set(-17,24,-140);r3d.scene.add(sunDisc);
const sunHalo=new T.Mesh(new T.CircleGeometry(8.5,28),new T.MeshBasicMaterial({color:0xfff2b0,transparent:true,opacity:.25,fog:false,blending:T.AdditiveBlending,depthWrite:false}));
sunHalo.position.set(-17,24,-140.5);r3d.scene.add(sunHalo);
// ПОСТОЯННЫЙ плотный снегопад
const sg=new T.BufferGeometry();const N=420;const pos=new Float32Array(N*3);
for(let i=0;i<N;i++){pos[i*3]=(Math.random()-.5)*40;pos[i*3+1]=Math.random()*16;pos[i*3+2]=-Math.random()*120;
r3d.snowV.push({s:.5+Math.random()*.9,ph:Math.random()*6.28})}
sg.setAttribute('position',new T.BufferAttribute(pos,3));
r3d.snow=new T.Points(sg,new T.PointsMaterial({color:0xffffff,size:.14,transparent:true,opacity:.85}));
r3d.scene.add(r3d.snow);
r3d.shadow=new T.Mesh(new T.CircleGeometry(.55,20),new T.MeshBasicMaterial({color:0x7a94b8,transparent:true,opacity:.28}));
r3d.shadow.rotation.x=-Math.PI/2;r3d.scene.add(r3d.shadow);
r3d.flash=document.createElement('div');
r3d.flash.style.cssText='position:absolute;inset:0;background:radial-gradient(ellipse at 50% 60%,rgba(255,255,255,.95) 0%,rgba(210,235,255,.7) 45%,rgba(120,180,255,0) 80%);opacity:0;pointer-events:none;z-index:6;transition:opacity .12s';
document.body.appendChild(r3d.flash);
buildBear();
r3d.trees=[];initSideTrees();
resize3d();
r3d.ready=true}

function initSideTrees(){
for(let i=0;i<18;i++){
const mk=Math.random()<.75?mkTree():mkSnowman();
const side=i%2?1:-1;
mk.scale.setScalar(.8+Math.random()*.7);
mk.position.set(side*(3.8+Math.random()*3.5),0,-i*12-8);
r3d.scene.add(mk);r3d.trees.push({m:mk,side})}}

function buildBear(){const T=window.THREE;
const fur=new T.MeshStandardMaterial({color:0x8a5a33,roughness:.9});
const belly=new T.MeshStandardMaterial({color:0xc79a63,roughness:.95});
const dark=new T.MeshStandardMaterial({color:0x2b1a0e,roughness:.9});
const red=new T.MeshStandardMaterial({color:0xd8342c,roughness:.75});
const white=new T.MeshStandardMaterial({color:0xf7f7f7,roughness:.85});
const g=new T.Group();
const body=new T.Mesh(new T.CapsuleGeometry(.42,.42,8,12),fur);body.position.y=.78;g.add(body);
const tummy=new T.Mesh(new T.SphereGeometry(.3,12,10),belly);tummy.position.set(0,.72,.28);tummy.scale.z=.6;g.add(tummy);
const head=new T.Group();head.position.y=1.38;g.add(head);
const skull=new T.Mesh(new T.SphereGeometry(.4,16,14),fur);head.add(skull);
const snout=new T.Mesh(new T.SphereGeometry(.17,12,10),belly);snout.position.set(0,-.08,.3);snout.scale.z=.9;head.add(snout);
const nose=new T.Mesh(new T.SphereGeometry(.055,10,10),dark);nose.position.set(0,-.03,.45);head.add(nose);
const eL=new T.Mesh(new T.SphereGeometry(.055,8,8),dark);eL.position.set(-.15,.1,.34);head.add(eL);
const eR=eL.clone();eR.position.x=.15;head.add(eR);
const earL=new T.Mesh(new T.SphereGeometry(.13,10,8),fur);earL.position.set(-.26,.32,.02);head.add(earL);
const earR=earL.clone();earR.position.x=.26;head.add(earR);
const earInL=new T.Mesh(new T.SphereGeometry(.07,8,8),belly);earInL.position.set(-.26,.32,.06);head.add(earInL);
const earInR=earInL.clone();earInR.position.x=.26;head.add(earInR);
const hat=new T.Group();hat.position.set(0,.28,0);hat.rotation.x=-.25;head.add(hat);
const cone=new T.Mesh(new T.ConeGeometry(.3,.55,12),red);cone.position.y=.25;hat.add(cone);
const brim=new T.Mesh(new T.CylinderGeometry(.3,.3,.1,14),white);brim.position.y=.02;hat.add(brim);
const pom=new T.Mesh(new T.SphereGeometry(.09,10,8),white);pom.position.set(.1,.52,.05);hat.add(pom);
const scarf=new T.Mesh(new T.TorusGeometry(.3,.09,10,16),red);scarf.position.y=1.12;scarf.rotation.x=Math.PI/2;g.add(scarf);
const tail=new T.Mesh(new T.SphereGeometry(.2,10,8),fur);tail.position.set(0,.5,-.42);g.add(tail);
function limb(rad,len,mat){const p=new T.Group();
const m=new T.Mesh(new T.CapsuleGeometry(rad,len,5,10),mat);m.position.y=-len/2-rad*.4;p.add(m);return p}
const aL=limb(.12,.4,fur);aL.position.set(-.5,1.02,0);g.add(aL);
const aR=limb(.12,.4,fur);aR.position.set(.5,1.02,0);g.add(aR);
const pawL=new T.Mesh(new T.SphereGeometry(.13,10,8),belly);pawL.position.y=-.62;aL.add(pawL);
const pawR=pawL.clone();aR.add(pawR);
const lL=limb(.15,.42,fur);lL.position.set(-.2,.5,0);g.add(lL);
const lR=limb(.15,.42,fur);lR.position.set(.2,.5,0);g.add(lR);
const footL=new T.Mesh(new T.SphereGeometry(.16,10,8),dark);footL.position.set(0,-.62,.08);lL.add(footL);
const footR=footL.clone();lR.add(footR);
g.scale.setScalar(1.05);
g.rotation.y=Math.PI;
r3d.bear=g;r3d.bp={body,head,aL,aR,lL,lR};
r3d.scene.add(g)}

function mkTree(){const T=window.THREE;const g=new T.Group();
const trunk=new T.Mesh(new T.CylinderGeometry(.09,.12,.5,7),new T.MeshStandardMaterial({color:0x5a3d28,roughness:1}));
trunk.position.y=.25;g.add(trunk);
const green=new T.MeshStandardMaterial({color:0x1e6b3c,roughness:.9});
const snow=new T.MeshStandardMaterial({color:0xf4f9ff,roughness:1});
[[.62,.55,.78],[.5,.5,1.18],[.36,.45,1.55]].forEach(p=>{
const c=new T.Mesh(new T.ConeGeometry(p[0],p[1],9),green);c.position.y=p[2];g.add(c);
const s=new T.Mesh(new T.ConeGeometry(p[0]*.72,p[1]*.4,9),snow);s.position.set(0,p[2]+p[1]*.34,0);g.add(s)});
g.userData={h:1.5};return g}
function mkSnowman(){const T=window.THREE;const g=new T.Group();
const w=new T.MeshStandardMaterial({color:0xf9fcff,roughness:1});
const b1=new T.Mesh(new T.SphereGeometry(.42,12,10),w);b1.position.y=.4;b1.scale.y=1.05;g.add(b1);
const b2=new T.Mesh(new T.SphereGeometry(.3,12,10),w);b2.position.y=1.0;g.add(b2);
const eye=new T.MeshStandardMaterial({color:0x222222,roughness:.6});
const e1=new T.Mesh(new T.SphereGeometry(.035,6,6),eye);e1.position.set(-.09,1.08,.26);g.add(e1);
const e2=e1.clone();e2.position.x=.09;g.add(e2);
const carrot=new T.Mesh(new T.ConeGeometry(.045,.24,7),new T.MeshStandardMaterial({color:0xff8a3c}));
carrot.rotation.x=Math.PI/2;carrot.position.set(0,1.0,.42);g.add(carrot);
const stick=new T.MeshStandardMaterial({color:0x5a3d28});
const s1=new T.Mesh(new T.CylinderGeometry(.02,.02,.4,5),stick);s1.position.set(-.42,1.0,0);s1.rotation.z=.9;g.add(s1);
const s2=s1.clone();s2.position.x=.42;s2.rotation.z=-.9;g.add(s2);
g.userData={h:1.15};return g}
function mkIce(){const T=window.THREE;const g=new T.Group();
const m=new T.MeshStandardMaterial({color:0x9fd9ff,roughness:.15,metalness:.1,transparent:true,opacity:.85});
const c=new T.Mesh(new T.ConeGeometry(.3,.95,7),m);c.position.y=.48;g.add(c);
const c2=new T.Mesh(new T.ConeGeometry(.18,.6,7),m);c2.position.set(.22,.3,.05);g.add(c2);
g.userData={h:.85};return g}

function mkStar(){const T=window.THREE;const g=new T.Group();
const core=new T.Mesh(new T.SphereGeometry(.28,12,10),
 new T.MeshStandardMaterial({color:0xffd75e,emissive:0xa87b06,emissiveIntensity:.8,roughness:.3,metalness:.4}));
g.add(core);
const glow=new T.Mesh(new T.SphereGeometry(.44,12,10),
 new T.MeshBasicMaterial({color:0xffe9a8,transparent:true,opacity:.18,blending:T.AdditiveBlending,depthWrite:false}));
g.add(glow);
return g}

function addObs(lane){const kinds=['tree','snowman','ice'];
const k=kinds[Math.floor(Math.random()*kinds.length)];
const m=k==='tree'?mkTree():k==='snowman'?mkSnowman():mkIce();
m.position.set(LANE_X[lane],0,-95);r3d.scene.add(m);
r3d.obs.push({m:m,lane:lane,h:m.userData.h,done:false})}
function spawnObs(){addObs(Math.floor(Math.random()*3));
if(Math.random()<.3){let k2=Math.floor(Math.random()*3);
while(k2===r3d.obs[r3d.obs.length-1].lane)k2=Math.floor(Math.random()*3);
addObs(k2)}}

function spawnStarRow(){const T=window.THREE;
const lane=Math.floor(Math.random()*3);const n=3+Math.floor(Math.random()*3);
for(let i=0;i<n;i++){
const t=mkStar();
t.position.set(LANE_X[lane],1.05,-95-i*2.6);
r3d.scene.add(t);r3d.moons.push({m:t,ph:Math.random()*6.28})}}

function burst3d(x,y,z,c,n){const T=window.THREE;const col=new T.Color(c);
for(let i=0;i<n;i++){const s=new T.Mesh(new T.BoxGeometry(.08,.08,.08),new T.MeshBasicMaterial({color:col}));
s.position.set(x,y,z);
r3d.sparks.push({m:s,vx:(Math.random()-.5)*.15,vy:.08+Math.random()*.12,vz:(Math.random()-.5)*.15,l:26});
r3d.scene.add(s)}}

function pawPrint(){const T=window.THREE;
const p=new T.Mesh(new T.CircleGeometry(.13,10),
 new T.MeshBasicMaterial({color:0x8fa8c8,transparent:true,opacity:.4,depthWrite:false}));
p.rotation.x=-Math.PI/2;
p.position.set(bearX+(printAlt?-.16:.16),.014,.42);
printAlt=!printAlt;
r3d.scene.add(p);
r3d.prints.push({m:p,l:150})}

function startRunner(){sfx('click');
$('menu').style.display='none';$('game-over').style.display='none';
$('hud').style.display='none';$('runner-hud').style.display='flex';
isRunner=true;rOver=false;paused=false;
speed=BASE_SPEED;score=0;runStars=0;dist=0;tick=0;jumpBuf=0;spawnCd=60;starTimer=STAR_AVG_FRAMES;
bearY=0;bearVy=0;onG=true;bearLane=1;bearX=0;leanZ=0;runPhase=0;printAlt=false;
const begin=()=>{if(window.THREE){init3d();
cv.style.display='none';r3d.cv3.style.display='block';
r3d.obs.forEach(o=>r3d.scene.remove(o.m));r3d.obs=[];
r3d.moons.forEach(p=>r3d.scene.remove(p.m));r3d.moons=[];
r3d.debris.forEach(d=>r3d.scene.remove(d.m));r3d.debris=[];
r3d.sparks.forEach(s=>r3d.scene.remove(s.m));r3d.sparks=[];
r3d.prints.forEach(p=>r3d.scene.remove(p.m));r3d.prints=[];
r3d.trees.forEach(t=>r3d.scene.remove(t.m));r3d.trees=[];initSideTrees();
r3d.bear.visible=true;
r3d.bear.rotation.set(0,Math.PI,0);
r3d.bear.position.set(0,0,0);
r3d.deadT=0;r3d.deadVy=0;r3d.deadRest=false;r3d.orbA=0;
r3d.cam.position.set(0,2.9,6.4);resize3d()}
updateRunnerHud();
setMusic('runner');if(sound.on)startRainAudio()};
if(window.THREE)begin();
else{toast('Загружаю 3D-мир…');
loadThree(ok=>{if(ok&&!rOver)begin();
else{toast('Не удалось загрузить 3D — проверь интернет и попробуй снова',true);exitRunner()}})}}
function restoreHud(){$('hud').style.display='flex'}
function restartRunner(){restoreHud();startRunner()}
function exitRunner(){isRunner=false;stopRainAudio();restoreHud();
$('menu').style.display='flex';$('runner-hud').style.display='none';$('game-over').style.display='none';
if(r3d.cv3)r3d.cv3.style.display='none';
cv.style.display='block';
setMusic('menu');updateHUD()}

let touchOn=false,tX0=0,tY0=0,tT0=0,swiped=false;
function runnerJump(x,y){
if(!isRunner||rOver||paused)return;
if(x!=null){touchOn=true;tX0=x;tY0=y;tT0=Date.now();swiped=false;return}
doJump()}
function doJump(){if(onG){bearVy=.23;onG=false;sfx('jump');haptic('light');
if(r3d.ready)pawPrint()}
else if(bearY<.35)jumpBuf=8}
function laneShift(d){const nl=Math.max(0,Math.min(2,bearLane+d));
if(nl!==bearLane){bearLane=nl;sfx('tick');haptic('light')}}
document.addEventListener('touchstart',e=>{if(!isRunner||rOver||paused)return;
if(e.target&&e.target.closest('button'))return;
const t=e.touches[0];runnerJump(t.clientX,t.clientY)},{passive:true});
document.addEventListener('touchmove',e=>{if(!isRunner||!touchOn||swiped)return;
const t=e.touches[0];const dx=t.clientX-tX0;
if(Math.abs(dx)>28){swiped=true;laneShift(dx>0?1:-1)}},{passive:true});
document.addEventListener('touchend',()=>{if(!isRunner||!touchOn)return;touchOn=false;
if(!swiped&&Date.now()-tT0<260)doJump()});
document.addEventListener('mousedown',()=>{if(isRunner&&!paused&&!rOver)doJump()});
document.addEventListener('keydown',e=>{
if(!isRunner||paused||rOver)return;
if(e.code==='Space'||e.code==='ArrowUp'){doJump();e.preventDefault()}
else if(e.code==='ArrowLeft')laneShift(-1);
else if(e.code==='ArrowRight')laneShift(1)});

function runnerHit(o){dieRunner()}

function dieRunner(){rOver=true;
musicStop();stopRainAudio();sfx('boom');haptic('heavy');
if(r3d.ready&&r3d.bear){
r3d.flash.style.opacity=.9;
setTimeout(()=>{if(r3d.flash)r3d.flash.style.opacity=0},160);
for(let i=0;i<24;i++){const d=new THREE.Mesh(new THREE.OctahedronGeometry(.09+Math.random()*.1,0),
 new THREE.MeshStandardMaterial({color:0xbfe8ff,roughness:.15,metalness:.2,transparent:true,opacity:.9}));
d.position.copy(r3d.bear.position);d.position.y+=1;
r3d.debris.push({m:d,vx:(Math.random()-.5)*.4,vy:.1+Math.random()*.28,vz:(Math.random()-.5)*.4,l:110,ice:true});
r3d.scene.add(d)}
r3d.deadT=0;r3d.deadVy=.16;r3d.deadRest=false;r3d.orbA=0}
state.stats.games++;
state.best=Math.max(state.best||0,Math.floor(score));
state.stats.starsEarned=(state.stats.starsEarned||0)+runStars;
$('final-score').innerText='Счёт: '+Math.floor(score)+' · собрано ⭐ '+runStars+(state.best===Math.floor(score)?' · НОВЫЙ РЕКОРД!':'');
// Заработанные в забеге звёзды уезжают на сервер полем runStars
pendingRunStars+=runStars;
saveState();syncToServer();
setTimeout(()=>{if(rOver)$('game-over').style.display='block'},1400);
updateRunnerHud();updateHUD()}

function updateFx(){
for(let i=r3d.sparks.length-1;i>=0;i--){const s=r3d.sparks[i];
s.m.position.x+=s.vx;s.m.position.y+=s.vy;s.m.position.z+=s.vz;s.vy-=.006;s.l--;
if(s.l<=0){r3d.scene.remove(s.m);r3d.sparks.splice(i,1)}}
for(let i=r3d.debris.length-1;i>=0;i--){const d=r3d.debris[i];
d.m.position.x+=d.vx;d.m.position.y+=d.vy;d.m.position.z+=d.vz;d.vy-=.02;
if(d.m.position.y<0)d.m.position.y=0;
d.m.rotation.x+=.2;d.m.rotation.z+=.15;d.l--;
if(d.l<=0){r3d.scene.remove(d.m);r3d.debris.splice(i,1)}}
for(let i=r3d.prints.length-1;i>=0;i--){const p=r3d.prints[i];
p.m.position.z+=speed*.14;
p.m.material.opacity=Math.max(0,p.m.material.opacity-.003);
p.l--;
if(p.l<=0||p.m.position.z>10){r3d.scene.remove(p.m);r3d.prints.splice(i,1)}}
if(r3d.ready&&r3d.snow){
const pos=r3d.snow.geometry.attributes.position;
for(let i=0;i<pos.count;i++){
let y=pos.getY(i)-r3d.snowV[i].s;
let x=pos.getX(i)+Math.sin(tick*.02+r3d.snowV[i].ph)*.01;
if(y<0)y=16;if(x<-20)x+=40;if(x>20)x-=40;
pos.setY(i,y);pos.setX(i,x)}
pos.needsUpdate=true}}

function runnerTick(){if(!isRunner||paused||rOver)return;
const target=BASE_SPEED+(MAX_SPEED-BASE_SPEED)*(1-Math.exp(-score/9000));
speed+=(target-speed)*.03;
dist+=speed;tick++;
score+=speed*.036;
if(!r3d.ready)return;
const v=speed*.14;
for(let i=r3d.trees.length-1;i>=0;i--){const t=r3d.trees[i];
t.m.position.z+=v;
if(t.m.position.z>14){t.m.position.z-=226;
const side=Math.random()<.5?-1:1;
t.m.position.x=side*(3.8+Math.random()*3.5)}}
for(let i=r3d.obs.length-1;i>=0;i--){const o=r3d.obs[i];o.m.position.z+=v;
if(o.m.position.z>12){r3d.scene.remove(o.m);r3d.obs.splice(i,1);continue}
if(o.lane===bearLane){
if(Math.abs(o.m.position.z)<.75&&bearY<o.h-.06)runnerHit(o)}}
for(let i=r3d.moons.length-1;i>=0;i--){const p=r3d.moons[i];
p.m.position.z+=v;p.ph+=.08;p.m.rotation.y=p.ph*2;
p.m.position.y=1.05+Math.sin(p.ph)*.12;
const dx=bearX-p.m.position.x,dy=(1.0+bearY)-p.m.position.y,dz=-p.m.position.z;
const d2=Math.sqrt(dx*dx+dy*dy+dz*dz);
if(d2<1.05){r3d.scene.remove(p.m);r3d.moons.splice(i,1);
runStars++;sfx('star');burst3d(p.m.position.x,1.15,0,'#f1c40f',8);continue}
if(p.m.position.z>10){r3d.scene.remove(p.m);r3d.moons.splice(i,1)}}
r3d.tracks.forEach(t=>{t.position.z+=v;if(t.position.z>8)t.position.z-=90});
r3d.hills.forEach(h=>{h.position.z+=v*.96;if(h.position.z>14)h.position.z-=238});
bearVy-=.013;bearY+=bearVy;
if(bearY<=0){bearY=0;
if(!onG){onG=true;if(jumpBuf>0){bearVy=.23;onG=false;jumpBuf=0;sfx('jump')}
else{bearVy=0;pawPrint()}}
else bearVy=0}
if(jumpBuf>0)jumpBuf--;
const tx=LANE_X[bearLane];
bearX+=(tx-bearX)*.22;
leanZ+=((tx-bearX)*.55-leanZ)*.25;
runPhase+=speed*.055;
animBear();
if(onG&&tick%11===0)pawPrint();
spawnCd--;
if(spawnCd<=0){spawnObs();spawnCd=44+Math.random()*50}
starTimer--;
if(starTimer<=0){spawnStarRow();starTimer=STAR_AVG_FRAMES-120+Math.floor(Math.random()*240)}
if(tick%12===0)updateRunnerHud()}

function animBear(){if(!r3d.bear)return;const b=r3d.bear,p=r3d.bp;
b.position.x=bearX;b.position.y=bearY;
b.rotation.y=Math.PI;
b.rotation.z=leanZ*.35;
const s=Math.sin(runPhase);
if(onG){p.lL.rotation.x=-s*1.0;p.lR.rotation.x=s*1.0;
p.aL.rotation.x=s*.8;p.aR.rotation.x=-s*.8;
p.body.position.y=.78+Math.abs(s)*.05;
p.head.position.y=1.38+Math.abs(s)*.04;p.head.rotation.x=-.06}
else{const tuck=Math.min(1,bearY*2);
p.lL.rotation.x=-.9*tuck;p.lR.rotation.x=-.9*tuck;
p.aL.rotation.x=2.2*tuck;p.aR.rotation.x=2.2*tuck;
p.head.rotation.x=.12}
b.rotation.x=onG?0:.15;
r3d.shadow.position.set(bearX,.012,0);
const sc=1/(1+bearY*1.1);r3d.shadow.scale.setScalar(sc);
r3d.shadow.material.opacity=.28*sc}

function updateRunnerHud(){$('rh-score').innerText='🏆 Счёт: '+Math.floor(score);
$('rh-best').innerText='Рекорд: '+Math.floor(state.best||0);
$('rh-moons').innerText='⭐ '+Math.floor(runStars)}

function drawRunner(){if(!r3d.ready)return;
const camX=bearX*.55,camY=2.9+bearY*.25,camZ=6.4;
r3d.cam.position.x+=(camX-r3d.cam.position.x)*.12;
r3d.cam.position.y+=(camY-r3d.cam.position.y)*.1;
r3d.cam.position.z=camZ;
let lookX=bearX*.75,lookY=1.05+bearY*.4,lookZ=-7;
if(rOver&&r3d.bear){
// Мягкое падение: мишка заваливается набок и ОСТАЁТСЯ лежать на снегу
r3d.deadT=(r3d.deadT||0)+1;
r3d.orbA+=.018;
const bx=r3d.bear.position.x,bz=r3d.bear.position.z;
r3d.cam.position.x=bx+Math.sin(r3d.orbA)*4.2;
r3d.cam.position.y=2.5;
r3d.cam.position.z=bz+Math.cos(r3d.orbA)*4.2;
lookX=bx;lookY=Math.max(.4,r3d.bear.position.y+.7);lookZ=bz;
if(!r3d.deadRest){
r3d.deadVy-=.011;
r3d.bear.position.y+=r3d.deadVy;
r3d.bear.position.z+=.045;
r3d.bear.rotation.z=Math.min(1.45,r3d.bear.rotation.z+.075);
if(r3d.bear.position.y<=0){r3d.bear.position.y=0;
if(r3d.deadVy<-.06){r3d.deadVy=-r3d.deadVy*.3;burst3d(bx,.1,bz,'#ffffff',6)}
else{r3d.deadVy=0;r3d.deadRest=true;burst3d(bx,.15,bz,'#ffffff',8)}}}}
r3d.cam.lookAt(lookX,lookY,lookZ);
r3d.ren.render(r3d.scene,r3d.cam)}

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

// ===== МИНЫ: звёзды, блокировка «Играть» на время вскрытия =====
let isMines=false;
let mnMines=3;
let mnGame=null;
let mnLock=false; // блокировка кнопки «Играть» до конца анимации вскрытия
const MN_MIN=10,MN_MAX=5000;

function mnMult(mines,picks){
if(picks<=0)return 1;
let m=.99;
for(let j=0;j<picks;j++)m*=(49-j)/(49-mines-j);
m=Math.min(m,mines*10);
return Math.floor(m*100)/100}

async function sha256hex(s){const b=new TextEncoder().encode(s);
const h=await crypto.subtle.digest('SHA-256',b);
return[...new Uint8Array(h)].map(x=>x.toString(16).padStart(2,'0')).join('')}

function mnRestore(g){if(!g)return;
mnGame={id:g.id,mines:g.mines,bet:g.bet,picked:g.picked||[],mult:mnMult(g.mines,(g.picked||[]).length),hash:g.hash,seed:null};
renderMinesActive()}

function openMines(){sfx('click');
$('menu').style.display='none';$('mines-screen').style.display='flex';
isMines=true;setMusic('mines');updateHUD();
renderMinesSetup();renderMinesHist();
if(mnGame){renderMinesActive();return}
renderMinesIdle();
apiPost('/api/mines/state',{initData:tg.initData||''}).then(r=>{
if(mnGame)return;
if(r&&r.ok&&r.game){mnRestore(r.game);toast('↩️ Вернул твой незавершённый раунд')}})}
function exitMines(){isMines=false;
$('mines-screen').style.display='none';$('menu').style.display='flex';
setMusic('menu');updateHUD();syncToServer()}

function renderMinesSetup(){const c=$('mn-setup');if(!c)return;
const counts=[1,3,5,10,15,24,36,48];
const safe=49-mnMines;
const shown=Math.min(3,safe);
const ladder=[];
for(let i=1;i<=shown;i++)ladder.push(`${i}-я клетка x${mnMult(mnMines,i).toFixed(2)}`);
ladder.push(`максимум x${mnMult(mnMines,safe).toFixed(2)}`);
c.innerHTML=counts.map(n=>`<button class="mn-mchip${n===mnMines?' on':''}" onclick="mnSetMines(${n})">${n} 💣</button>`).join('')+
`<div style="width:100%;text-align:center;color:#9fd4ff;font-size:11px;margin-top:4px">
При ${mnMines} мин: ${ladder.join(' · ')}</div>`}
function mnSetMines(n){if(mnGame||mnLock){return}
mnMines=n;sfx('click');haptic('light');renderMinesSetup()}

function renderMinesIdle(){const g=$('mn-grid');if(!g)return;
g.innerHTML='';
for(let i=0;i<49;i++){const d=document.createElement('div');
d.className='mn-cell';d.style.opacity='.3';d.textContent='❄️';g.appendChild(d)}
$('mn-info').innerText='Выбери мины и сумму';
$('mn-cash').style.display='none';
const bi=$('mn-bet');if(bi)bi.disabled=false;
const st=$('mn-start');if(st){st.disabled=false;st.innerText='Играть 🎄'}}

function renderMinesActive(){const g=$('mn-grid');if(!g)return;
g.innerHTML='';
for(let i=0;i<49;i++){const d=document.createElement('div');
const idx=mnGame.picked.indexOf(i);
if(idx>=0){d.className='mn-cell safe';d.textContent='🐻';
if(idx===mnGame.picked.length-1)d.style.animation='cellPop .3s ease'}
else{d.className='mn-cell';d.textContent='❄️';d.setAttribute('onclick',`mnPick(${i})`)}
g.appendChild(d)}
const k=mnGame.picked.length;
const safe=49-mnGame.mines;
const m=k>0?mnGame.mult:mnMult(mnGame.mines,1);
const nx=mnMult(mnGame.mines,Math.min(k+1,safe));
if(k===0)$('mn-info').innerText=`1-я клетка: x${nx.toFixed(2)} → забрать ${Math.floor(mnGame.bet*nx)} ⭐ · осталось ${safe} клеток`;
else $('mn-info').innerText=`Сейчас x${m.toFixed(2)} (${Math.floor(mnGame.bet*m)} ⭐) · след. клетка x${nx.toFixed(2)} · осталось ${safe-k}`;
const cb=$('mn-cash');
if(k>0){cb.style.display='block';cb.disabled=false;
cb.innerText=`Забрать ${Math.floor(mnGame.bet*m)} ⭐`}
else{cb.style.display='block';cb.disabled=true}
const bi=$('mn-bet');if(bi)bi.disabled=true;
const st=$('mn-start');if(st){st.disabled=true;st.innerText='Раунд идёт…'}}

function renderMinesHist(){const h=$('mn-hist');if(!h)return;
if(!Array.isArray(state.mnHist))state.mnHist=[];
if(!state.mnHist.length){h.innerHTML='<div style="color:#55607a;font-size:12px;text-align:center;padding:4px">История пуста — сыграй первый раунд</div>';return}
h.innerHTML=state.mnHist.map(x=>`<span class="mn-hchip${x.ok?'':' lost'}">${x.ok?'✓':'💥'} x${Number(x.m).toFixed(2)} · ${x.n}</span>`).join('');
h.scrollTop=h.scrollHeight}

function mnPush(ok,m,n){if(!Array.isArray(state.mnHist))state.mnHist=[];
state.mnHist.push({ok:ok,m:m,n:n});
if(state.mnHist.length>50)state.mnHist=state.mnHist.slice(-50);
saveState();renderMinesHist()}

async function mnStart(){if(mnGame||mnLock)return;
let bet=parseInt($('mn-bet').value,10);
if(isNaN(bet)||bet<MN_MIN||bet>MN_MAX){toast(`Ставка от ${MN_MIN} до ${MN_MAX} звёзд`,true);haptic('heavy');return}
if(bet>state.stars){toast('Не хватает звёзд',true);haptic('heavy');return}
$('mn-info').innerText='Открываю раунд…';
let r=await apiPost('/api/mines/start',{initData:tg.initData||'',mines:mnMines,bet:bet});
if(r&&r.error==='busy'){
const s=await apiPost('/api/mines/state',{initData:tg.initData||''});
if(s&&s.ok&&s.game){mnRestore(s.game);return}
r=await apiPost('/api/mines/start',{initData:tg.initData||'',mines:mnMines,bet:bet})}
if(r&&r.ok&&r.game){const ns=(r.stars!=null)?r.stars:r.wallet;if(ns!=null)state.stars=ns;saveState();
mnGame={id:r.game.id,mines:r.game.mines,bet:bet,picked:[],mult:1,hash:r.game.hash,seed:null};
renderMinesActive();sfx('go');haptic('light')}
else{const er=r&&r.error;
if(er==='stars'){$('mn-info').innerText='Не хватает звёзд (сервер)';toast('Не хватает звёзд',true)}
else{$('mn-info').innerText='Сервер недоступен — попробуй ещё раз';
toast('Сервер недоступен',true);haptic('heavy')}}}

function mnPick(i){if(!mnGame||mnLock)return;
if(mnGame.picked.includes(i))return;
const cells=$('mn-grid').children;
const cell=cells[i];
if(cell){cell.classList.add('safe');cell.style.opacity='.55'}
haptic('light');
apiPost('/api/mines/pick',{initData:tg.initData||'',gameId:mnGame.id,cell:i}).then(r=>{
if(!mnGame)return;
if(r&&r.ok&&!r.boom){
mnGame.picked.push(i);
mnGame.mult=(r.mult!=null)?r.mult:mnMult(mnGame.mines,mnGame.picked.length);
sfx('cellok');
renderMinesActive()}
else if(r&&r.ok&&r.boom){
mnBoomReveal(r,i)}
else{
const er=r&&r.error;
if(cell){cell.classList.remove('safe');cell.style.opacity=''}
if(er==='nogame'){mnGame=null;renderMinesIdle();return}
}})}

// После проигрыша бомбы НЕ показываются — только подорванная клетка.
// «Играть» заблокирована (mnLock), пока не доиграет вскрытие.
function mnBoomReveal(r,hi){
mnLock=true;
const cells=$('mn-grid').children;
for(let j=0;j<cells.length;j++){const d=cells[j];
d.removeAttribute('onclick');
if(j===hi){d.className='mn-cell bomb';d.textContent='💣'}
else if(mnGame&&mnGame.picked.indexOf(j)>=0){d.className='mn-cell safe';d.textContent='🐻'}
else{d.className='mn-cell';d.textContent='❄️';d.style.opacity='.3'}}
sfx('cellboom');haptic('heavy');
if(mnGame)mnPush(false,mnGame.mult,'-'+mnGame.bet);
mnFairLast={hash:(r&&r.hash)||(mnGame&&mnGame.hash)||'',seed:r&&r.seed,mines:r&&r.minesN!=null?r.minesN:(mnGame&&mnGame.mines),bet:mnGame?mnGame.bet:0};
mnGame=null;
$('mn-info').innerText='💥 Мина! Раунд проигран';
$('mn-cash').style.display='none';
const st=$('mn-start');if(st){st.disabled=true;st.innerText='Вскрываем…'}
setTimeout(()=>{
mnLock=false;
const st2=$('mn-start');if(st2){st2.disabled=false;st2.innerText='Играть 🎄'}
renderMinesIdle()},1600)}

async function mnCashout(){if(!mnGame||mnGame.picked.length===0)return;
const g2=mnGame;
const r=await apiPost('/api/mines/cashout',{initData:tg.initData||'',gameId:g2.id});
if(r&&r.ok){
sfx('win');haptic('success');
const ns=(r.stars!=null)?r.stars:r.wallet;if(ns!=null)state.stars=ns;saveState();
const m=r.mult||g2.mult;
mnPush(true,m,'+'+r.win);
const cells=$('mn-grid').children;
for(let j=0;j<cells.length;j++){const d=cells[j];
d.removeAttribute('onclick');
if(r.mines&&r.mines.indexOf(j)>=0){d.className='mn-cell reveal-mine';d.textContent='💣'}
else if(g2.picked.indexOf(j)<0){d.className='mn-cell dim'}}
mnFairLast={hash:r.hash,seed:r.seed,mines:g2.mines,bet:g2.bet};
mnGame=null;
$('mn-info').innerText=`🎉 Забрал x${m.toFixed(2)} → +${r.win} ⭐`;
$('mn-cash').style.display='none';
const bi=$('mn-bet');if(bi)bi.disabled=false;
const st=$('mn-start');if(st){st.disabled=false;st.innerText='Играть 🎄'}
renderMinesHist();updateHUD()}
else{toast('Не удалось забрать — сервер недоступен',true);haptic('heavy')}}

let mnFairLast=null;
async function openFair(){sfx('click');
const b=$('fair-box');
if(!mnGame&&!mnFairLast){b.innerHTML='<div style="color:#8899bb">Пока нет раундов. Начни игру — хэш появится здесь до первого вскрытия.</div>';$('fair').style.display='flex';return}
let html='';
const g=mnGame||mnFairLast;
if(g){html+=`<div><b>Мин:</b> ${g.mines} · <b>Ставка:</b> ${g.bet} ⭐<br><b>Хэш (был известен до вскрытия):</b><br>${g.hash}<br>`;
if(g.seed){const calc=await sha256hex(g.seed);
const ok=calc===g.hash;
html+=`<br><b>Сид (раскрыт после раунда):</b><br>${g.seed}<br><br>Проверка: SHA-256(сид) = ${calc}<br>${ok?'<span style="color:#2ecc71">✅ Совпало — мины честные</span>':'<span style="color:#e74c3c">❌ Не совпало</span>'}`}
else html+='<br>Сид раскроется, когда раунд закончится.';
html+='</div>'}
b.innerHTML=html;$('fair').style.display='flex'}

function mnSetBet(n){if(mnGame||mnLock){return}
$('mn-bet').value=n;sfx('click')}
function mnAddBet(n){if(mnGame||mnLock){return}
let v=parseInt($('mn-bet').value,10)||0;v=Math.min(MN_MAX,v+n);$('mn-bet').value=v;sfx('click')}

// ===== ОПРОС АРЕНЫ из главного цикла =====
function arenaTick(){if(!isArena)return;
arPoll()}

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
else if(isArena){arenaTick()}
else{menuAcc+=dt;
while(menuAcc>=STEP){menuTick();menuAcc-=STEP}}
}catch(e){console.error('loop:',e)}
requestAnimationFrame(mainLoop)}

resizeCv();initMenuBg();
$('runner-hud').style.display='none';
updateHUD();
requestAnimationFrame(mainLoop);
if(sound.on)setMusic('menu');
try{if(tg.initData)syncToServer()}catch(e){}
</script>
</body>
</html>

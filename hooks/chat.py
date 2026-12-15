"""MkDocs hook: RAG chat widget (AIdo).

Class-based DOM, one stylesheet (assets/css/chat.css emitted from
_CHAT_CSS), zero inline styles. Language follows the page (/nl/ -> NL).
Z-index scale: FAB 900 < panel 910 < abbreviations modal 1000/1010.
Opening the abbreviations modal closes the chat (site:modal-open event).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

JS_NAME = "assets/javascripts/chat.js"
CSS_NAME = "assets/css/chat.css"

_CHAT_JS_TEMPLATE = r"""(function () {
  'use strict';
  if (window.__aidoChat) return; window.__aidoChat = true;
  const isNL = window.location.pathname.startsWith('/nl/');
  const S = isNL ? {
    open:'Vraag het AIdo', close:'Chat sluiten', title:'AIdo',
    subtitle:'Antwoorden uit Aldo\u2019s OKF-docs', placeholder:'Vraag me iets\u2026',
    send:'Versturen', sources:'Bronnen', typing:'AIdo typt', thinking:'Nog even denken\u2026',
    error:'Er ging iets mis. Probeer het opnieuw.', retry:'Opnieuw proberen',
    copy:'Kopieer antwoord', copied:'Gekopieerd!',
    intro:'Hoi! Ik beantwoord vragen op basis van Aldo\u2019s documentatie.',
    suggestions:['Wat is a-toolbox?','Hoe werkt de Vaultwarden-backup?','Wat draait er op de Pi?']
  } : {
    open:'Ask AIdo', close:'Close chat', title:'AIdo',
    subtitle:'Answers from Aldo\u2019s OKF docs', placeholder:'Ask me anything\u2026',
    send:'Send', sources:'Sources', typing:'AIdo is typing', thinking:'Still thinking\u2026',
    error:'Something went wrong. Please try again.', retry:'Retry',
    copy:'Copy answer', copied:'Copied!',
    intro:'Hi! I answer questions from Aldo\u2019s documentation.',
    suggestions:['What is a-toolbox?','How does the Vaultwarden backup work?','What runs on the Pi?']
  };
  const ICON_CHAT='<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>';
  const ICON_CLOSE='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>';
  const ICON_SEND='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg>';
  const ICON_SPARK='<svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true"><path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4z"/></svg>';
  let fab, panel, messagesEl, inputEl, sendBtn, isOpen=false, busy=false, lastQuestion='';

  function el(tag, cls, text){const e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e;}
  function scrollDown(){messagesEl.scrollTop=messagesEl.scrollHeight;}

  function addMessage(text, isUser){
    const row=el('div','chat-row '+(isUser?'is-user':'is-ai'));
    if(!isUser){const av=el('span','chat-avatar');av.innerHTML=ICON_SPARK;av.setAttribute('aria-hidden','true');row.appendChild(av);}
    const wrap=el('div','chat-bubble-wrap');
    const bubble=el('div','chat-bubble',text);wrap.appendChild(bubble);row.appendChild(wrap);
    messagesEl.appendChild(row);scrollDown();return {row,wrap,bubble};
  }
  function addSources(wrap, sources){
    const ok=(sources||[]).filter(s=>{try{const u=new URL(s.url||s.link||'');return u.protocol==='https:';}catch(e){return false;}});
    if(!ok.length)return;
    const box=el('div','chat-sources');box.appendChild(el('span','chat-sources-label',S.sources));
    ok.forEach(s=>{const a=el('a','chat-source-chip',s.title||s.source||'Reference');
      a.href=s.url||s.link;a.target='_blank';a.rel='noopener noreferrer';box.appendChild(a);});
    wrap.appendChild(box);scrollDown();
  }
  function addCopy(wrap, text){
    const b=el('button','chat-copy',S.copy);b.type='button';
    b.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(text);b.textContent=S.copied;setTimeout(()=>b.textContent=S.copy,1600);}catch(e){}});
    wrap.appendChild(b);
  }
  function showError(question){
    const row=el('div','chat-row is-ai');const av=el('span','chat-avatar');av.innerHTML=ICON_SPARK;row.appendChild(av);
    const card=el('div','chat-error');card.appendChild(el('p','',S.error));
    const retry=el('button','chat-retry',S.retry);retry.type='button';
    retry.addEventListener('click',()=>{row.remove();send(question);});
    card.appendChild(retry);row.appendChild(card);messagesEl.appendChild(row);scrollDown();
  }
  async function send(question){
    const q=(question||'').trim();if(!q||busy)return;busy=true;lastQuestion=q;
    addMessage(q,true);inputEl.value='';syncSend();
    const typing=el('div','chat-row is-ai');typing.setAttribute('aria-label',S.typing);
    const av=el('span','chat-avatar');av.innerHTML=ICON_SPARK;typing.appendChild(av);
    const tb=el('div','chat-bubble chat-typing');tb.innerHTML='<span></span><span></span><span></span>';
    typing.appendChild(tb);messagesEl.appendChild(typing);scrollDown();
    const hint=setTimeout(()=>{tb.textContent=S.thinking;tb.classList.add('chat-thinking');},8000);
    const ctrl=new AbortController();const timer=setTimeout(()=>ctrl.abort(),45000);
    try{
      const res=await fetch('https://rag.aldof.duckdns.org/search',{method:'POST',
        headers:{'Content-Type':'application/json','X-API-Key':'{{RAG_API_KEY}}'},
        body:JSON.stringify({question:q.slice(0,1000),k:3}),signal:ctrl.signal});
      const data=await res.json().catch(()=>null);
      typing.remove();
      if(res.ok&&data&&data.answer){const m=addMessage(data.answer,false);addSources(m.wrap,data.sources);addCopy(m.wrap,data.answer);}
      else showError(q);
    }catch(e){typing.remove();showError(q);}
    finally{clearTimeout(hint);clearTimeout(timer);busy=false;syncSend();inputEl.focus();}
  }
  function syncSend(){sendBtn.disabled=busy||!inputEl.value.trim();inputEl.disabled=busy;}
  function setOpen(open){
    isOpen=open;panel.hidden=!open;panel.classList.toggle('is-open',open);
    fab.setAttribute('aria-expanded',String(open));
    fab.innerHTML=open?ICON_CLOSE:ICON_CHAT;
    fab.setAttribute('aria-label',open?S.close:S.open);
    if(open)inputEl.focus();else fab.focus();
  }
  function build(){
    fab=el('button','chat-fab');fab.type='button';fab.id='chat-toggle-btn';
    fab.innerHTML=ICON_CHAT;fab.setAttribute('aria-label',S.open);
    fab.setAttribute('aria-expanded','false');fab.setAttribute('aria-controls','chat-widget');
    fab.title=S.open;fab.addEventListener('click',()=>setOpen(!isOpen));
    panel=el('section','chat-panel');panel.id='chat-widget';panel.hidden=true;
    panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','false');
    panel.setAttribute('aria-label',S.title);
    const header=el('header','chat-header');
    const av=el('span','chat-avatar chat-avatar-lg');av.innerHTML=ICON_SPARK;header.appendChild(av);
    const titles=el('div','chat-titles');
    titles.appendChild(el('strong','chat-title',S.title));
    const sub=el('span','chat-subtitle');const dot=el('span','chat-status-dot');dot.setAttribute('aria-hidden','true');
    sub.append(dot,document.createTextNode(S.subtitle));titles.appendChild(sub);header.appendChild(titles);
    const close=el('button','chat-close');close.type='button';close.innerHTML=ICON_CLOSE;
    close.setAttribute('aria-label',S.close);close.addEventListener('click',()=>setOpen(false));
    header.appendChild(close);panel.appendChild(header);
    messagesEl=el('div','chat-messages');messagesEl.id='chat-messages';
    messagesEl.setAttribute('role','log');messagesEl.setAttribute('aria-live','polite');
    panel.appendChild(messagesEl);
    const empty=el('div','chat-empty');empty.appendChild(el('p','',S.intro));
    const chips=el('div','chat-suggestions');
    S.suggestions.forEach(q=>{const c=el('button','chat-suggestion',q);c.type='button';
      c.addEventListener('click',()=>{empty.remove();send(q);});chips.appendChild(c);});
    empty.appendChild(chips);messagesEl.appendChild(empty);
    const form=el('form','chat-input-row');
    const label=el('label','chat-sr-only',S.placeholder);label.htmlFor='chat-input';form.appendChild(label);
    inputEl=el('textarea','chat-input');inputEl.id='chat-input';inputEl.rows=1;
    inputEl.placeholder=S.placeholder;inputEl.maxLength=1000;
    inputEl.addEventListener('input',()=>{inputEl.style.height='auto';
      inputEl.style.height=Math.min(inputEl.scrollHeight,120)+'px';syncSend();});
    inputEl.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send(inputEl.value);}});
    form.appendChild(inputEl);
    sendBtn=el('button','chat-send');sendBtn.type='submit';sendBtn.innerHTML=ICON_SEND;
    sendBtn.setAttribute('aria-label',S.send);sendBtn.disabled=true;form.appendChild(sendBtn);
    form.addEventListener('submit',e=>{e.preventDefault();send(inputEl.value);});
    panel.appendChild(form);
    document.body.append(fab,panel);
    requestAnimationFrame(()=>fab.classList.add('is-visible'));
    document.addEventListener('keydown',e=>{if(e.key==='Escape'&&isOpen)setOpen(false);});
    document.addEventListener('site:modal-open',()=>{if(isOpen)setOpen(false);});
  }
  async function init(){
    try{const res=await fetch('https://rag.aldof.duckdns.org/health');
      const json=await res.json();if(!(res.ok&&json&&json.status==='ok'))return;}catch(e){return;}
    build();
  }
  function idleInit(){if('requestIdleCallback' in window)requestIdleCallback(init,{timeout:3000});else setTimeout(init,1500);}
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',idleInit);else idleInit();
})();
"""

_CHAT_CSS = """/* AIdo chat — site Material tokens. Z: FAB 900 < panel 910 < modal 1000. */
.chat-fab{position:fixed;right:max(24px,env(safe-area-inset-right));bottom:max(24px,env(safe-area-inset-bottom));width:56px;height:56px;border-radius:50%;border:none;background:var(--md-primary-fg-color);color:var(--md-primary-bg-color,#fff);display:grid;place-items:center;cursor:pointer;z-index:900;box-shadow:0 6px 16px rgba(0,0,0,.28);opacity:0;transform:scale(.85);transition:opacity .16s,transform .16s,filter .16s}
.chat-fab.is-visible{opacity:1;transform:none}
.chat-fab:hover{filter:brightness(1.1)}
.chat-fab:focus-visible,.chat-panel :focus-visible{outline:2px solid var(--md-accent-fg-color);outline-offset:2px}
.chat-panel{position:fixed;right:max(24px,env(safe-area-inset-right));bottom:calc(max(24px,env(safe-area-inset-bottom)) + 68px);width:min(400px,calc(100vw - 32px));height:min(600px,calc(100dvh - 112px));display:flex;flex-direction:column;background:var(--md-default-bg-color);color:var(--md-default-fg-color);border:1px solid var(--md-default-fg-color--lightest);border-radius:12px;box-shadow:0 16px 48px rgba(0,0,0,.3);z-index:910;overflow:hidden;transform-origin:bottom right;animation:chat-in .18s ease-out}
.chat-panel[hidden]{display:none}
@keyframes chat-in{from{opacity:0;transform:translateY(12px) scale(.98)}to{opacity:1;transform:none}}
.chat-header{display:flex;align-items:center;gap:12px;padding:14px 16px;border-bottom:1px solid var(--md-default-fg-color--lightest);background:color-mix(in srgb,var(--md-primary-fg-color) 8%,var(--md-default-bg-color))}
.chat-avatar{flex-shrink:0;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:color-mix(in srgb,var(--md-primary-fg-color) 16%,var(--md-default-bg-color));color:var(--md-primary-fg-color)}
.chat-avatar-lg{width:36px;height:36px}
.chat-titles{display:flex;flex-direction:column;min-width:0}
.chat-title{font-size:1rem;line-height:1.25}
.chat-subtitle{display:flex;align-items:center;gap:6px;font-size:.78rem;color:var(--md-default-fg-color--light)}
.chat-status-dot{width:8px;height:8px;border-radius:50%;background:#43a047;flex-shrink:0}
.chat-close{margin-left:auto;width:36px;height:36px;display:grid;place-items:center;background:none;border:none;border-radius:8px;color:inherit;cursor:pointer}
.chat-close:hover{background:color-mix(in srgb,var(--md-primary-fg-color) 12%,transparent)}
.chat-messages{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:12px}
.chat-empty p{margin:0 0 12px;color:var(--md-default-fg-color--light);font-size:.9rem}
.chat-suggestions{display:flex;flex-direction:column;gap:8px;align-items:flex-start}
.chat-suggestion{border:1px solid var(--md-default-fg-color--lightest);background:color-mix(in srgb,var(--md-primary-fg-color) 8%,var(--md-default-bg-color));color:var(--md-primary-fg-color);border-radius:999px;padding:7px 14px;font:inherit;font-size:.85rem;font-weight:600;cursor:pointer;text-align:left}
.chat-suggestion:hover{background:color-mix(in srgb,var(--md-primary-fg-color) 16%,var(--md-default-bg-color))}
.chat-row{display:flex;gap:8px;align-items:flex-start;max-width:92%}
.chat-row.is-user{align-self:flex-end;flex-direction:row-reverse}
.chat-row.is-ai{align-self:flex-start}
.chat-bubble-wrap{display:flex;flex-direction:column;gap:6px;min-width:0}
.chat-bubble{padding:10px 14px;font-size:.875rem;line-height:1.55;white-space:pre-wrap;overflow-wrap:anywhere;border-radius:12px}
.is-ai .chat-bubble{background:color-mix(in srgb,var(--md-primary-fg-color) 8%,var(--md-default-bg-color));border-bottom-left-radius:4px}
.is-user .chat-bubble{background:var(--md-primary-fg-color);color:var(--md-primary-bg-color,#fff);border-bottom-right-radius:4px}
.chat-sources{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.chat-sources-label{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:var(--md-default-fg-color--light)}
.chat-source-chip{font-size:.78rem;padding:3px 10px;border-radius:999px;background:color-mix(in srgb,var(--md-primary-fg-color) 10%,var(--md-default-bg-color));color:var(--md-primary-fg-color);text-decoration:none;font-weight:600}
.chat-source-chip:hover{text-decoration:underline}
.chat-copy{align-self:flex-start;background:none;border:none;padding:2px 4px;font:inherit;font-size:.75rem;color:var(--md-default-fg-color--light);cursor:pointer}
.chat-copy:hover{color:var(--md-primary-fg-color)}
.chat-error{border:1px solid color-mix(in srgb,#c62828 45%,transparent);border-radius:12px;padding:12px 14px;font-size:.875rem}
.chat-error p{margin:0 0 8px}
.chat-retry{border:1px solid var(--md-primary-fg-color);background:transparent;color:var(--md-primary-fg-color);border-radius:8px;padding:6px 14px;font:inherit;font-size:.85rem;font-weight:600;cursor:pointer}
.chat-typing{display:flex;gap:5px;align-items:center;min-height:42px}
.chat-typing span{width:7px;height:7px;border-radius:50%;background:var(--md-default-fg-color--light);animation:chat-dot 1.2s infinite}
.chat-typing span:nth-child(2){animation-delay:.15s}.chat-typing span:nth-child(3){animation-delay:.3s}
.chat-thinking{font-size:.85rem;color:var(--md-default-fg-color--light)}
@keyframes chat-dot{0%,80%,100%{opacity:.3}40%{opacity:1}}
.chat-input-row{display:flex;gap:10px;align-items:flex-end;padding:12px 14px;border-top:1px solid var(--md-default-fg-color--lightest);padding-bottom:calc(12px + env(safe-area-inset-bottom))}
.chat-input{flex:1;min-height:40px;max-height:120px;resize:none;padding:10px 12px;border:1px solid var(--md-default-fg-color--lightest);border-radius:8px;background:var(--md-default-bg-color);color:var(--md-default-fg-color);font:inherit;font-size:.9375rem}
.chat-input:focus{outline:none;border-color:var(--md-primary-fg-color);box-shadow:0 0 0 3px color-mix(in srgb,var(--md-primary-fg-color) 22%,transparent)}
.chat-send{flex-shrink:0;width:40px;height:40px;border-radius:50%;border:none;background:var(--md-primary-fg-color);color:var(--md-primary-bg-color,#fff);display:grid;place-items:center;cursor:pointer}
.chat-send:disabled{opacity:.4;cursor:not-allowed}
.chat-sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media(max-width:640px){.chat-panel{inset:auto 0 0 0;width:100%;height:92dvh;border-radius:16px 16px 0 0}.chat-fab{right:max(16px,env(safe-area-inset-right));bottom:max(16px,env(safe-area-inset-bottom))}}
@media(prefers-reduced-motion:reduce){.chat-fab,.chat-panel{transition:none;animation:none}.chat-typing span{animation:none}}
"""


def _load_api_key() -> str | None:
    env_key = os.environ.get("RAG_API_KEY", "")
    if env_key and not env_key.startswith("***"):
        return env_key
    okf_env_path = Path("/home/aldo/dev/02-ai-okf-home-lab/.env")
    if okf_env_path.exists():
        for line in okf_env_path.read_text().splitlines():
            if line.startswith("RAG_API_KEY="):
                val = line.split("=", 1)[1].strip().strip("\"'")
                if val and not val.startswith("***"):
                    return val
    print("chat: WARNING — RAG_API_KEY not set (env or .env)", file=sys.stderr)
    return None


def on_config(config, **kwargs):
    """Register chat assets; files are emitted in on_post_build."""
    if CSS_NAME not in config.extra_css:
        config.extra_css.append(CSS_NAME)
    if JS_NAME not in config.extra_javascript:
        config.extra_javascript.append(JS_NAME)
    return config


def on_post_build(*, config, **kwargs):
    api_key = _load_api_key()
    js_content = _CHAT_JS_TEMPLATE.replace("{{RAG_API_KEY}}", api_key or "")
    site_dir = Path(config.site_dir)
    for name, content in ((JS_NAME, js_content), (CSS_NAME, _CHAT_CSS)):
        out = site_dir / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
    print("chat: emitted chat.js and chat.css")

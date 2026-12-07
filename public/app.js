const input = document.querySelector('#input');
const form = document.querySelector('#form');
const messagesEl = document.querySelector('#messages');
const welcome = document.querySelector('#welcome');
const status = document.querySelector('#status');
const send = document.querySelector('.send');
const conversation = document.querySelector('#conversation');
let messages = [];
try { const saved = JSON.parse(localStorage.getItem('consigliere-chat') || '[]'); if (Array.isArray(saved)) messages = saved.filter(m => m && ['user','assistant'].includes(m.role) && typeof m.content === 'string'); } catch {}
function render() {
  messagesEl.replaceChildren(); welcome.hidden = messages.length > 0;
  for (const m of messages) { const el = document.createElement('div'); el.className = 'message ' + m.role; const who = document.createElement('div'); who.className = 'who'; who.textContent = m.role === 'user' ? 'You' : 'Consigliere'; const content = document.createElement('div'); content.textContent = m.content; el.append(who, content); messagesEl.append(el); }
  conversation.scrollTop = conversation.scrollHeight;
}
function save() { try { localStorage.setItem('consigliere-chat', JSON.stringify(messages)); } catch { status.textContent = 'Could not save this conversation on this device.'; } }
render();
input.addEventListener('input', () => { input.style.height = 'auto'; input.style.height = Math.min(input.scrollHeight, 160) + 'px'; });
document.querySelectorAll('[data-prompt]').forEach(button => button.addEventListener('click', () => { input.value = button.dataset.prompt; input.focus(); input.dispatchEvent(new Event('input')); }));
document.querySelector('#new').addEventListener('click', () => { if (send.disabled) return; if (messages.length && !confirm('Start a new conversation? This clears the conversation saved on this device.')) return; messages = []; save(); status.textContent = ''; render(); input.focus(); });
form.addEventListener('submit', async event => {
  event.preventDefault(); const text = input.value.trim(); if (!text || send.disabled) return;
  messages.push({role:'user',content:text}); input.value = ''; input.style.height = 'auto'; status.textContent = ''; save(); render(); send.disabled = true; status.textContent = 'Thinking...';
  try { const response = await fetch('/api/chat', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages})}); const data = await response.json(); if (!response.ok) throw new Error(data.error || 'Something went wrong.'); messages.push({role:'assistant',content:data.reply}); status.textContent = ''; save(); render(); }
  catch (error) { messages.pop(); input.value = text; save(); render(); status.textContent = error.message || 'Could not connect. Please try again.'; }
  finally { send.disabled = false; input.focus(); }
});
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});

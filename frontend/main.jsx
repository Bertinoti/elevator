import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

const i18n = window.E03I18n;
const card = 'rounded-2xl border border-[#dce6e2] bg-white shadow-[0_8px_32px_rgba(27,61,52,0.05)]';
const button = 'rounded-xl border border-[#d8e4df] bg-white px-4 py-3 text-sm font-bold text-[#264b40] transition hover:border-[#88af9f] hover:bg-[#f2f8f5]';
const label = 'text-[11px] font-bold uppercase tracking-[0.16em] text-[#81948c]';
const tabs = [['supervisao', 'tab_supervision'], ['manobra', 'tab_control'], ['avarias', 'tab_faults'], ['historico', 'tab_history']];
const faults = [['overload', 'overload_fault'], ['motor', 'motor_fault'], ['sensor', 'sensor_fault'], ['door', 'door_fault'], ['emergency', 'emergency_fault']];

function App() {
  const [state, setState] = useState(null);
  const [connected, setConnected] = useState(false);
  const [tab, setTab] = useState('supervisao');
  const [language, setLanguage] = useState(i18n.language());
  const sequence = useRef(0);
  const pending = useRef(0);
  const t = i18n.t;
  const maintenanceLabel = { pt: 'Manutenção', en: 'Maintenance', es: 'Mantenimiento' }[language];

  useEffect(() => {
    let live = true;
    async function refresh() {
      if (pending.current) return;
      const request = ++sequence.current;
      try {
        const response = await fetch('/api/state');
        if (!response.ok) throw new Error('HTTP ' + response.status);
        const data = await response.json();
        if (live && request === sequence.current) { setState(data); setConnected(true); }
      } catch { if (live && request === sequence.current) setConnected(false); }
    }
    const changeLanguage = () => setLanguage(i18n.language());
    document.addEventListener('e03-language-change', changeLanguage);
    refresh();
    const timer = setInterval(refresh, 400);
    return () => { live = false; clearInterval(timer); document.removeEventListener('e03-language-change', changeLanguage); };
  }, []);

  async function command(path, body) {
    pending.current += 1;
    const request = ++sequence.current;
    try {
      const response = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, ...(body ? { body: JSON.stringify(body) } : {}) });
      if (!response.ok) throw new Error('HTTP ' + response.status);
      const data = await response.json();
      if (request === sequence.current) { setState(data); setConnected(true); }
    } catch { if (request === sequence.current) setConnected(false); }
    finally { pending.current -= 1; }
  }

  const hasFault = state && (state.faultLatched || Object.values(state.faults).some(Boolean));
  const systemStatus = !connected ? t('no_communication') : hasFault ? t('system_fault') : t('system_ok');
  const direction = state?.direction > 0 ? '↑' : state?.direction < 0 ? '↓' : '—';
  const travel = state?.direction > 0 ? t('up') : state?.direction < 0 ? t('down') : t('stopped');
  const open = state?.door === 'ABERTA' || state?.door === 'A ABRIR';
  const call = (floor, cabin, direction) => command('/api/call', { floor, cabin, ...(direction ? {direction} : {}) });
  const virtualLabel = {pt: 'Simulação virtual', en: 'Virtual simulation', es: 'Simulación virtual'}[language];
  const obstacleLabel = {pt: 'Obstáculo nas portas', en: 'Door obstruction', es: 'Obstáculo en las puertas'}[language];
  const latchedLabel = {pt: 'Avaria registada: elimina a causa e reinicia a central.', en: 'Fault latched: clear the cause and reset the controller.', es: 'Avería registrada: elimina la causa y reinicia la central.'}[language];
  const resumeLabel = {pt: 'Seleciona uma chamada para retomar.', en: 'Select a call to resume.', es: 'Selecciona una llamada para reanudar.'}[language];
  const referenceLabel = {pt: 'Referenciar posição virtual', en: 'Reference virtual position', es: 'Referenciar posición virtual'}[language];

  return <div className="min-h-screen">
    <header className="border-b border-[#dce6e2] bg-white">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-5 py-5 sm:px-8 lg:px-12">
        <div className="flex items-center gap-3"><div className="grid h-11 w-11 place-items-center rounded-xl bg-[#214c3d] text-lg font-black text-white">E<span className="text-[#b8d7c6]">.</span></div><div><p className="text-xs font-bold tracking-[0.18em] text-[#779186]">E03 / {virtualLabel}</p><h1 className="text-lg font-bold tracking-tight text-[#183b30]">{t('simulator_title')}</h1></div></div>
        <div className="flex flex-wrap items-center gap-3 sm:gap-5"><div role="status" className={`flex items-center gap-2 rounded-full px-3 py-2 text-[10px] font-bold tracking-wider ${connected && !hasFault ? 'bg-[#eaf6ed] text-[#40805c]' : 'bg-[#fff0e8] text-[#b65d36]'}`}><span className={`h-2 w-2 rounded-full ${connected && !hasFault ? 'bg-[#55a875]' : 'bg-[#d1744c]'}`}/>{systemStatus}</div><a href="/passo-a-passo" className="text-sm font-bold text-[#416e5c] hover:underline">{t('walkthrough_link')} ↗</a><a href="/manutencao" className="text-sm font-bold text-[#416e5c] hover:underline">{maintenanceLabel} ↗</a><nav aria-label={t('language_selector')} className="flex rounded-lg bg-[#f0f4f1] p-1">{['pt','en','es'].map(lang => <button key={lang} aria-pressed={language === lang} onClick={() => i18n.setLanguage(lang)} className={`rounded-md px-2 py-1.5 text-xs font-bold uppercase ${language === lang ? 'bg-white text-[#234c3d] shadow-sm' : 'text-[#90a198]'}`}>{lang}</button>)}</nav></div>
      </div>
    </header>
    <main className="mx-auto max-w-[1440px] px-5 py-8 sm:px-8 lg:px-12 lg:py-11">
      <div className="mb-7 flex flex-wrap items-end justify-between gap-3"><div><p className="mb-2 text-xs font-bold uppercase tracking-[0.2em] text-[#719184]">E03 / {t('system_supervision')}</p><h2 className="text-3xl font-semibold tracking-tight text-[#183b30] sm:text-4xl">{t('tab_supervision')}<span className="text-[#a5c4b4]">.</span></h2></div><span className="text-xs font-semibold text-[#879b91]">● &nbsp; {t('cabin')} 01 / 03</span></div>
      <div className="grid items-start gap-5 lg:grid-cols-[340px_minmax(0,1fr)] xl:grid-cols-[380px_minmax(0,1fr)]">
        <aside className={`${card} p-5 sm:p-6`}>
          <div className="mb-5 flex items-center justify-between"><div><p className={label}>E03 / 01</p><h3 className="mt-1 text-xl font-bold">{t('cabin')}</h3></div><span className="rounded-full bg-[#edf6f0] px-3 py-1.5 text-xs font-bold text-[#52836b]">{state ? i18n.translateState(state.state) : '—'}</span></div>
          <div className="relative h-[330px] overflow-hidden rounded-xl border border-[#dce8df] bg-[#edf3ef]">
            {[3,2,1].map((floor, index) => <div key={floor} className="absolute left-0 right-0 h-1/3 border-b border-[#d6e3da]" style={{top: `${index * 33.333}%`}}><span className="absolute left-4 top-3 font-mono text-xs font-bold text-[#91a99a]">0{floor}</span><span className="absolute right-4 top-3 h-1.5 w-1.5 rounded-full bg-[#c4d6ca]"/></div>)}
            <div className="absolute left-[27%] z-10 h-[31%] w-[46%] overflow-hidden rounded-t-lg border-[5px] border-[#315c4d] bg-[#243d35] shadow-lg transition-[bottom] duration-700" style={{bottom: `${((state?.position ?? 1) - 1) * 33.333 + 1}%`}}><div className={`absolute inset-y-0 left-0 w-1/2 border-r border-[#a5bdb0] bg-gradient-to-r from-[#c0d3c6] to-[#e9f1eb] transition-transform duration-500 ${open ? '-translate-x-[82%]' : ''}`}/><div className={`absolute inset-y-0 right-0 w-1/2 bg-gradient-to-l from-[#c0d3c6] to-[#e9f1eb] transition-transform duration-500 ${open ? 'translate-x-[82%]' : ''}`}/></div>
          </div>
          <div className="mt-4 flex items-center justify-between rounded-xl bg-[#214c3d] p-4 text-white"><div><p className="text-[10px] font-bold uppercase tracking-widest text-[#a2c3b0]">{t('current_state')}</p><p className="mt-1 text-sm font-bold">{state ? i18n.translateState(state.door) : '—'}</p></div><div className="font-mono text-3xl font-medium text-[#d3ebda]">{state?.floor ?? '—'} <span className="text-xl">{direction}</span></div></div>
          <div className="mt-5 flex items-center justify-between"><span className={label}>{t('cabin_calls')}</span><div className="flex gap-2">{[1,2,3].map(floor => <button key={floor} disabled={!state} aria-label={`${t('cabin')} ${t('floor', {floor})}`} aria-pressed={state?.cabinCalls.includes(floor) || false} onClick={() => call(floor, true)} className={`h-10 w-10 rounded-full border text-sm font-bold transition ${state?.cabinCalls.includes(floor) ? 'border-[#bc9453] bg-[#f4d9a5] text-[#70511d]' : 'border-[#dbe7df] bg-[#f5f8f5] text-[#426856] hover:bg-[#e1eee5]'}`}>{floor}</button>)}</div></div>
          <button disabled={!state} aria-pressed={!!state?.faults.emergency} onClick={() => command('/api/fault', {name:'emergency', active:!state.faults.emergency})} className={`mt-5 w-full rounded-xl border px-4 py-3 text-xs font-extrabold tracking-widest ${state?.faults.emergency ? 'border-[#cc634f] bg-[#b9503e] text-white' : 'border-[#f0d7d1] bg-[#fff4f1] text-[#bd5d4c] hover:bg-[#ffe7e0]'}`}>◉ &nbsp; {t('emergency_button')}</button>
        </aside>
        <section className={`${card} min-h-[620px] overflow-hidden`}>
          <nav aria-label={t('tabs_label')} className="flex overflow-x-auto border-b border-[#e7eeea] px-4 sm:px-7">{tabs.map(([id,key]) => <button key={id} onClick={() => setTab(id)} aria-current={tab === id ? 'page' : undefined} className={`whitespace-nowrap border-b-2 px-4 py-5 text-sm font-bold transition ${tab === id ? 'border-[#448568] text-[#24563f]' : 'border-transparent text-[#9aaba2] hover:text-[#426856]'}`}>{t(key)}</button>)}</nav>
          <div className="p-5 sm:p-8 lg:p-10">
            {tab === 'supervisao' && <><div className="flex flex-wrap items-start justify-between gap-4"><div><p className={label}>{t('external_commands')}</p><h3 className="mt-2 text-2xl font-bold tracking-tight">{t('call_panel')}</h3><p className="mt-2 text-sm text-[#889d91]">{t('call_by_floor')}</p></div><span className="rounded-full bg-[#edf6f0] px-4 py-2 text-xs font-bold text-[#4c8066]">{state ? i18n.translateState(state.state) : '—'}</span></div>
              <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-3">{[3,2,1].map(floor => <div key={floor} className="rounded-2xl border border-[#e2ebe5] bg-[#f8faf8] p-5"><span className="text-sm font-semibold text-[#718a7c]">{t('floor',{floor})}</span><div className="mt-4 flex items-center justify-between gap-2"><strong className="text-3xl font-medium text-[#254c3b]">0{floor}</strong><div className="flex gap-2">{(floor === 1 ? ['up'] : floor === 3 ? ['down'] : ['up','down']).map(dir => <button key={dir} disabled={!state} aria-label={`${t('floor',{floor})}: ${t(dir)}`} aria-pressed={!!state?.hallCalls.some(x => x.floor === floor && x.direction === dir)} onClick={() => call(floor, false, dir)} className={`grid h-10 w-10 place-items-center rounded-full text-lg shadow-sm ${state?.hallCalls.some(x => x.floor === floor && x.direction === dir) ? 'bg-[#f4d9a5] text-[#70511d]' : 'bg-white text-[#4c8066] hover:bg-[#e1eee5]'}`}>{dir === 'up' ? '\u2191' : '\u2193'}</button>)}</div></div></div>)}</div>
              <div className="mt-8"><p className={label}>{t('doors')}</p><div className="mt-3 flex flex-wrap gap-3"><button disabled={!state} className={button} onClick={() => command('/api/door/open')}>◀ | ▶ &nbsp; {t('open_doors')}</button><button disabled={!state} className={button} onClick={() => command('/api/door/close')}>▶ | ◀ &nbsp; {t('close_doors')}</button><label className="flex items-center gap-2 text-sm text-[#416e5c]"><input type="checkbox" disabled={!state} checked={!!state?.obstacle} onChange={event => command('/api/door/obstacle', {active: event.target.checked})} />{obstacleLabel}</label>{state && !state.levelled && state.state !== 'EM MOVIMENTO' && !state.faultLatched && !hasFault && state.door === 'FECHADA' && !state.obstacle && <button className={button} onClick={() => command('/api/reference')}>{referenceLabel}</button>}</div>{state?.faultLatched && <p role="status" className="mt-3 text-sm text-[#b65d36]">{latchedLabel}</p>}{state?.resumeRequired && !state?.referencing && state?.levelled && <p role="status" className="mt-3 text-sm text-[#b65d36]">{resumeLabel}</p>}</div>
              <div className="mt-9 grid grid-cols-1 gap-3 border-t border-[#edf1ee] pt-7 sm:grid-cols-3">{[[t('doors'), state ? i18n.translateState(state.door) : '—'],[t('destination'),state?.target ?? '—'],[t('direction'),state ? travel : '—']].map(([name,value]) => <div key={name} className="rounded-xl bg-[#f6f9f6] p-4"><p className={label}>{name}</p><p className="mt-2 text-sm font-bold text-[#355d49]">{value}</p></div>)}</div></>}
            {tab === 'manobra' && <><p className={label}>{t('control_center')}</p><h3 className="mt-2 text-2xl font-bold">{t('machine_state')}</h3><div className="mt-7 space-y-3">{[[t('current_state'),state ? i18n.translateState(state.state) : '—'],[t('virtual_position'),state?.position.toFixed(2) ?? '—'],[t('cabin_calls'),state?.cabinCalls.join(', ') || t('none')],[t('hall_calls'),state?.hallCalls.map(c => `${t('floor',{floor:c.floor})}${c.direction === 'up' ? ' ↑' : c.direction === 'down' ? ' ↓' : ''}`).join(', ') || t('none')]].map(([name,value]) => <div key={name} className="flex flex-wrap justify-between gap-2 rounded-xl bg-[#f6f9f6] p-4 text-sm"><span className="text-[#789084]">{name}</span><strong>{value}</strong></div>)}</div></>}
            {tab === 'avarias' && <><p className={label}>{t('safety_simulation')}</p><h3 className="mt-2 text-2xl font-bold">{t('faults_interlocks')}</h3><div className="mt-7 grid gap-3 sm:grid-cols-2">{faults.map(([name,key]) => <label key={name} className="flex cursor-pointer items-center gap-3 rounded-xl border border-[#e4ece6] bg-[#f8faf8] p-4 text-sm font-semibold"><input type="checkbox" disabled={!state} checked={!!state?.faults[name]} onChange={event => command('/api/fault',{name,active:event.target.checked})} className="h-4 w-4 accent-[#c25c49]"/>{t(key)}</label>)}</div><button disabled={!state} className={`${button} mt-6`} onClick={() => command('/api/reset')}>{t('reset_system')}</button></>}
            {tab === 'historico' && <><p className={label}>{t('automatic_log')}</p><h3 className="mt-2 text-2xl font-bold">{t('event_history')}</h3><ol className="mt-7 max-h-[440px] overflow-y-auto">{state?.history.map((item,index) => <li key={index} className="flex gap-4 border-b border-[#edf2ee] py-3 text-sm"><time className="shrink-0 font-mono text-xs text-[#92a69a]">{item.time}</time><span className="text-[#476656]">{i18n.translateHistory(item.message)}</span></li>)}</ol></>}
          </div>
        </section>
      </div>
      <p className="mt-7 text-center text-xs text-[#91a49a]">E03 · {t('system_supervision')}</p>
    </main>
  </div>;
}

createRoot(document.getElementById('root')).render(<App />);

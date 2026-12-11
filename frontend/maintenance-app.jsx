import React, { useEffect, useState } from 'react';
import { maintenanceTranslations } from './maintenance-translations';
import HardwarePanel from './hardware-panel';

const pt = {
 title:'Planos de manutenção', simulator:'Simulador', guide:'Guia', eyebrow:'Referência educativa / Anexo A.2', heading:'Manutenção preventiva', intro:'Verificações organizadas por periodicidade, traduzidas do documento PNE 58720 fornecido.', frequency:'Periodicidade', page:'páginas', types:'Tipos de verificação', language:'Idioma',
 note:'As revisões de maior intervalo não substituem as verificações de cada revisão. A aplicabilidade depende da instalação. O documento prevê reposição de proteções e tampas em falta pela empresa conservadora.',
 disclaimer:'Conteúdo educativo traduzido de um documento identificado como PNE. Não é um plano operacional nem comprova conformidade: confirmar a edição publicada, legislação aplicável e instruções do equipamento com profissionais qualificados.'
};

export default function MaintenanceApp({ plans, typeInfo, TypeIcon }) {
 const [selected, setSelected] = useState(0);
 const [language, setLanguage] = useState(() => {
  try { const saved = localStorage.getItem('e03-language'); return ['pt','en','es'].includes(saved) ? saved : 'pt'; } catch { return 'pt'; }
 });
 useEffect(() => { document.documentElement.lang = language; try { localStorage.setItem('e03-language', language); } catch { /* The page remains usable without storage. */ } }, [language]);
 useEffect(() => {
  const syncLanguage = event => { if (event.key === 'e03-language' && ['pt', 'en', 'es'].includes(event.newValue)) setLanguage(event.newValue); };
  window.addEventListener('storage', syncLanguage);
  return () => window.removeEventListener('storage', syncLanguage);
 }, []);
 const t = language === 'pt' ? pt : maintenanceTranslations[language];
 useEffect(() => { document.title = `E03 - ${t.title}`; }, [t.title]);
 const plan = plans[selected];
 const offsets = [0, 3, 5, 8];
 const groupNames = ['Portas de piso (todas)', 'Espaços de maquinaria e caixa', 'Cabina e geral', 'Cabina', 'Geral'];
 const typeLabels = t.labels || Object.fromEntries(Object.entries(typeInfo).map(([key, value]) => [key, value.label]));
 return <><header className="border-b border-[#dce6e2] bg-white"><div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-6"><div><p className="text-xs font-bold tracking-widest text-[#779186]">E03</p><h1 className="text-xl font-bold">{t.title}</h1></div><div className="flex flex-wrap items-center gap-5"><nav className="flex gap-5 text-sm font-bold text-[#416e5c]"><a href="/">{t.simulator} ↗</a><a href="/passo-a-passo">{t.guide} ↗</a></nav><div className="flex items-center gap-2"><span className="text-sm font-bold text-[#416e5c]">{t.language}</span><div role="group" aria-label={t.language} className="flex rounded-lg bg-[#f0f4f1] p-1">{['pt','en','es'].map(lang => <button key={lang} onClick={() => setLanguage(lang)} aria-pressed={language === lang} className={`rounded-md px-2 py-1.5 text-xs font-bold uppercase ${language === lang ? 'bg-white text-[#234c3d] shadow-sm' : 'text-[#607a6d]'}`}>{lang}</button>)}</div></div></div></div></header>
 <main className="mx-auto max-w-6xl px-6 py-10"><p className="text-xs font-bold uppercase tracking-widest text-[#719184]">{t.eyebrow}</p><h2 className="mt-3 text-3xl font-semibold sm:text-4xl">{t.heading}<span className="text-[#a5c4b4]">.</span></h2><p className="mt-4 max-w-3xl leading-7 text-[#658174]">{t.intro}</p>
 <div role="tablist" aria-label={t.frequency} className="mt-8 flex flex-wrap gap-2">{plans.map((p,i)=><button key={p.title} role="tab" id={`tab-${i}`} aria-selected={selected===i} aria-controls="plan-panel" onClick={()=>setSelected(i)} className={`rounded-xl px-4 py-3 text-sm font-bold ${selected===i?'bg-[#214c3d] text-white':'border border-[#dce6e2] bg-white text-[#416e5c]'}`}>{t.tabs?.[i] || p.title}</button>)}</div>
 <section role="tabpanel" id="plan-panel" aria-labelledby={`tab-${selected}`} className="mt-6"><div className="mb-5"><h3 className="text-2xl font-bold">{t.tabs?.[selected] || plan.title}</h3>{plan.subtitle && <p className="mt-2 text-sm text-[#658174]">{t.subtitle || plan.subtitle}</p>}<p className="mt-2 text-xs text-[#789084]">PNE 58720 · A.2 · {t.page} {plan.page}</p></div><div className="space-y-4">{plan.groups.map(([name,items],groupIndex)=><section key={name} className="overflow-hidden rounded-2xl border border-[#dce6e2] bg-white"><h4 className="border-b border-[#e7eeea] bg-[#f7faf8] px-5 py-4 font-bold">{t.groups?.[groupNames.indexOf(name)] || name}</h4><ul>{items.map(([type,item],i)=><li key={i} className="flex gap-4 border-b border-[#edf2ee] px-5 py-3 last:border-0"><TypeIcon type={type} label={typeLabels[type]} /><span className="text-sm leading-6 text-[#476656]">{t.items?.[offsets[selected]+groupIndex]?.[i] || item}</span></li>)}</ul></section>)}</div></section>
 <aside className="mt-7 rounded-2xl bg-[#e8f1eb] p-6 text-sm leading-6 text-[#416450]"><div><strong>{t.types}</strong><ul className="mt-3 flex flex-wrap gap-x-6 gap-y-3">{Object.keys(typeInfo).map(type => <li key={type} className="flex items-center gap-2"><TypeIcon type={type} labelled={false} /><span>{typeLabels[type]}</span></li>)}</ul></div><p className="mt-2">{t.note}</p><p className="mt-2">{t.disclaimer}</p></aside><HardwarePanel language={language}/></main></>;
}

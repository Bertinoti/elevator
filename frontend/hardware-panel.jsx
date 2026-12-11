import React, { useEffect, useState } from 'react';

const text = {
 pt:{title:'Bancada USB',subtitle:'Sinalização didática: não controla um elevador físico.',port:'Porta série',refresh:'Atualizar portas',connect:'Ligar',disconnect:'Desligar',reconnect:'Reconexão automática',mode:'Modo',virtual:'Simulação virtual',usb:'Simulação com bancada USB',state:'Comunicação',device:'Dispositivo',firmware:'Firmware',protocol:'Protocolo',last:'Última confirmação',error:'Último erro',outputs:'Monitorização das saídas',name:'Saída',requested:'Solicitado',confirmed:'Confirmado pelo firmware',note:'A confirmação indica o estado aplicado pelo firmware; não é uma medição elétrica do LED.',stats:'Estatísticas',sent:'Mensagens enviadas',ack:'Confirmações',errors:'Erros',timeouts:'Tempos esgotados',reconnections:'Reconexões',age:'Segundos desde confirmação',on:'Ligado',off:'Desligado',unknown:'Desconhecido',failed:'Não foi possível comunicar com a aplicação.', states:{disconnected:'Desligado',connecting:'A ligar',connected:'Ligado',disconnecting:'A desligar',error:'Sem comunicação'}, names:['Piso 1','Piso 2','Piso 3','Subida','Descida','Portas abertas','Avaria']},
 en:{title:'USB indicator bench',subtitle:'Educational indicators: this does not control a physical lift.',port:'Serial port',refresh:'Refresh ports',connect:'Connect',disconnect:'Disconnect',reconnect:'Automatic reconnection',mode:'Mode',virtual:'Virtual simulation',usb:'Simulation with USB indicators',state:'Communication',device:'Device',firmware:'Firmware',protocol:'Protocol',last:'Last acknowledgement',error:'Last error',outputs:'Output monitoring',name:'Output',requested:'Requested',confirmed:'Confirmed by firmware',note:'Confirmation is the state applied by firmware; it is not an electrical measurement of the LED.',stats:'Statistics',sent:'Messages sent',ack:'Acknowledgements',errors:'Errors',timeouts:'Timeouts',reconnections:'Reconnections',age:'Seconds since acknowledgement',on:'On',off:'Off',unknown:'Unknown',failed:'Could not communicate with the application.',states:{disconnected:'Disconnected',connecting:'Connecting',connected:'Connected',disconnecting:'Disconnecting',error:'No communication'},names:['Floor 1','Floor 2','Floor 3','Up','Down','Doors open','Fault']},
 es:{title:'Banco USB',subtitle:'Señalización educativa: no controla un ascensor físico.',port:'Puerto serie',refresh:'Actualizar puertos',connect:'Conectar',disconnect:'Desconectar',reconnect:'Reconexión automática',mode:'Modo',virtual:'Simulación virtual',usb:'Simulación con banco USB',state:'Comunicación',device:'Dispositivo',firmware:'Firmware',protocol:'Protocolo',last:'Última confirmación',error:'Último error',outputs:'Monitorización de salidas',name:'Salida',requested:'Solicitado',confirmed:'Confirmado por firmware',note:'La confirmación indica el estado aplicado por el firmware; no es una medición eléctrica del LED.',stats:'Estadísticas',sent:'Mensajes enviados',ack:'Confirmaciones',errors:'Errores',timeouts:'Tiempos agotados',reconnections:'Reconexiones',age:'Segundos desde confirmación',on:'Encendido',off:'Apagado',unknown:'Desconocido',failed:'No se pudo comunicar con la aplicación.',states:{disconnected:'Desconectado',connecting:'Conectando',connected:'Conectado',disconnecting:'Desconectando',error:'Sin comunicación'},names:['Planta 1','Planta 2','Planta 3','Subida','Bajada','Puertas abiertas','Avería']}
};
const outputs = [['floor1',2,4],['floor2',3,5],['floor3',4,6],['up',5,7],['down',6,9],['doors',7,10],['fault',8,11]];
const errorText = {
 pt:{timeout:'Tempo de resposta esgotado',incompatible:'Dispositivo ou protocolo incompatível',invalid_data:'Dados ou confirmação inválidos',serial:'Erro de comunicação série'},
 en:{timeout:'Response timed out',incompatible:'Incompatible device or protocol',invalid_data:'Invalid data or acknowledgement',serial:'Serial communication error'},
 es:{timeout:'Tiempo de respuesta agotado',incompatible:'Dispositivo o protocolo incompatible',invalid_data:'Datos o confirmación no válidos',serial:'Error de comunicación serie'}
};

export default function HardwarePanel({ language }) {
 const t = text[language];
 const [status,setStatus] = useState(null);
 const [ports,setPorts] = useState([]);
 const [port,setPort] = useState('COM3');
 const [reconnect,setReconnect] = useState(false);
 const [error,setError] = useState(false);
 useEffect(() => {
  let live = true;
  async function refresh() { try { const r=await fetch('/api/hardware/status'); if (!r.ok) throw Error(); const s=await r.json(); if(live){setStatus(s);setError(false);} } catch { if(live){setStatus(null);setError(true);} } }
  refresh(); const timer=setInterval(refresh,1000);
  return () => { live=false; clearInterval(timer); };
 }, []);
 async function action(path, body) {
  try { const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body || {})}); if(!r.ok) throw Error(); setStatus(await r.json()); setError(false); } catch { setError(true); }
 }
 async function refreshPorts() {
  try { const r=await fetch('/api/hardware/ports'); if(!r.ok) throw Error(); const data=await r.json(); setPorts(data.ports); setError(false); } catch { setError(true); }
 }
 const busy = !!status?.active;
 const value = (obj,key) => obj && typeof obj[key] === 'boolean' ? (obj[key] ? t.on : t.off) : t.unknown;
 const button='rounded-xl border border-[#d8e4df] bg-white px-4 py-2 text-sm font-bold text-[#264b40] hover:bg-[#f2f8f5] disabled:opacity-50';
 return <section className="mt-8 rounded-2xl border border-[#dce6e2] bg-white p-5 sm:p-6" aria-labelledby="hardware-title">
  <h3 id="hardware-title" className="text-xl font-bold">{t.title}</h3><p className="mt-2 text-sm text-[#658174]">{t.subtitle}</p>
  <div className="mt-5 flex flex-wrap items-end gap-3"><label className="text-sm font-bold text-[#416e5c]">{t.port}<input list="e03-serial-ports" value={port} onChange={e=>setPort(e.target.value)} disabled={busy} className="mt-1 block rounded-lg border border-[#d8e4df] bg-white px-3 py-2"/><datalist id="e03-serial-ports">{ports.map(p=><option key={p.device} value={p.device}>{p.description}</option>)}</datalist></label><button className={button} onClick={refreshPorts}>{t.refresh}</button><button className={button} disabled={!status || busy || !port.trim()} onClick={()=>action('/api/hardware/connect',{port,reconnect})}>{t.connect}</button><button className={button} disabled={!busy} onClick={()=>action('/api/hardware/disconnect')}>{t.disconnect}</button><label className="flex items-center gap-2 pb-2 text-sm"><input type="checkbox" checked={reconnect} disabled={busy} onChange={e=>setReconnect(e.target.checked)}/>{t.reconnect}</label></div>
  {error && <p role="alert" className="mt-3 text-sm text-[#b65d36]">{t.failed}</p>}
  <dl className="mt-5 grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-3">{[[t.mode,status?.state==='connected'?t.usb:t.virtual],[t.state,t.states[status?.state] || t.unknown],[t.device,status?.device],[t.firmware,status?.firmware],[t.protocol,status?.protocol],[t.last,status?.last_ack ? new Date(status.last_ack*1000).toLocaleString(language):null],[t.error,status?.error_code ? errorText[language][status.error_code] : null]].map(([label,val])=><div key={label} className="rounded-lg bg-[#f6f9f6] p-3"><dt className="text-[#789084]">{label}</dt><dd className="mt-1 break-words font-bold">{val ?? '—'}</dd></div>)}</dl>
  <h4 className="mt-6 font-bold">{t.outputs}</h4><div className="mt-3 overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b border-[#e7eeea]"><th className="p-2">GPIO</th><th className="p-2">Pin</th><th className="p-2">{t.name}</th><th className="p-2">{t.requested}</th><th className="p-2">{t.confirmed}</th></tr></thead><tbody>{outputs.map(([key,gpio,pin],i)=><tr key={key} className="border-b border-[#edf2ee]"><td className="p-2">GP{gpio}</td><td className="p-2">{pin}</td><td className="p-2">{t.names[i]}</td><td className="p-2">{value(status?.requested,key)}</td><td className="p-2"><span aria-hidden="true" className={`mr-2 inline-block h-2.5 w-2.5 rounded-full ${status?.confirmed?.[key] ? key==='fault'?'bg-red-600':'bg-green-600':'bg-gray-300'}`}/>{value(status?.confirmed,key)}</td></tr>)}</tbody></table></div><p className="mt-2 text-xs text-[#658174]">{t.note}</p>
  <h4 className="mt-6 font-bold">{t.stats}</h4><dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2 lg:grid-cols-3">{[[t.sent,status?.sent],[t.ack,status?.acknowledged],[t.errors,status?.errors],[t.timeouts,status?.timeouts],[t.reconnections,status?.reconnections],[t.age,status?.seconds_since_ack == null ? null : status.seconds_since_ack.toFixed(1)]].map(([label,val])=><div key={label} className="flex justify-between gap-3 rounded-lg bg-[#f6f9f6] p-3"><dt>{label}</dt><dd className="font-bold">{val ?? '—'}</dd></div>)}</dl>
 </section>;
}

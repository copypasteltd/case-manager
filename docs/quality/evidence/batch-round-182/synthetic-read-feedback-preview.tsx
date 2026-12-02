import React,{useState} from 'react';
import {createRoot} from 'react-dom/client';
import {MemoryRouter} from 'react-router-dom';
import {QueryClient,QueryClientProvider,useQuery} from '@tanstack/react-query';
import {ReportExports} from '../../web/src/FinancialReports';
import {WorkInventoryRows} from '../../web/src/WorkInventory';
import {api} from '../../web/src/api';
import {checkedInventory} from '@copypaste/contracts/work-inventory';
import '@copypaste/design/tokens.css';
import '../../web/src/styles.css';
const me={user:{id:'00000000-0000-4000-8000-000000000001',display_name:'合成核验'},authorization_version:7,session_expires_at:'2099-01-01T00:00:00Z',actions:['report.read','report.export']};
const query={kind:'incurred',from:'2026-12-01',to:'2027-01-01',currency:'',category:'',q:'',project_id:null,company_only:false,supplier_id:null,owner_id:null};
const cache=new QueryClient({defaultOptions:{queries:{retry:false,gcTime:0,refetchOnWindowFocus:false}}});
function Inventory(){const q=useQuery({queryKey:['preview-complete-work'],queryFn:({signal})=>api('/dashboard/work-items/my_tasks?limit=20',{signal}).then(v=>checkedInventory(v as any,'my_tasks'))});return <section className='panel'><h2>完整待办 · 实际行组件</h2><p className='muted'>本机请求事实接入实际行组件，不是生产完整旅程。</p><WorkInventoryRows kind='my_tasks' pages={q.data?[q.data]:undefined} error={q.error} fetching={q.isFetching} onClose={()=>{}}/></section>;}
function App(){const [mode,setMode]=useState('ready'),[commands,setCommands]=useState(0);async function change(next:string){const r=await fetch('/__fixture/mode',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mode:next})});if(!r.ok)throw Error('fixture mode');setMode(next);void cache.invalidateQueries();}return <main style={{maxWidth:1150,margin:'24px auto',padding:'24px'}}><section className='notice neutral'><strong>182 本机合成界面 / SYNTHETIC ONLY</strong><p>当前生产181未改；所有记录、读取错误及权限反馈均为本机合成，不是业务／平台／读屏签署。</p><div style={{display:'flex',gap:12,flexWrap:'wrap'}}><button className='button secondary' onClick={()=>void change('hold')}>开始重新核对</button><button className='button secondary' onClick={()=>void change('ready')}>返回合成资料</button><button className='button secondary' onClick={()=>void change('error')}>模拟当前无权</button><button className='button secondary' onClick={()=>void change('empty')}>模拟当前空列表</button></div><p role='status' aria-live='polite'>合成读取场景：{mode}</p></section><Inventory/><ReportExports query={query as any} me={me as any}/><p className='muted'>核验只读状态和元数据；不进行真实下载／创建／取消。当前合成业务写计数：<output id='fixture-business-writes'>{commands}</output></p></main>;}
createRoot(document.getElementById('root')!).render(<QueryClientProvider client={cache}><MemoryRouter><App/></MemoryRouter></QueryClientProvider>);

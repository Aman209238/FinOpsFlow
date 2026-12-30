import { useEffect, useState, type ReactNode } from 'react';
import {
  LayoutDashboard, BarChart3, Radar, Database, Coins, FileText, Settings,
  Cloud, Menu, X, Search, Bell, Download, AlertTriangle,
  TrendingUp, TrendingDown, DollarSign, CalendarDays, Server, CheckCircle2,
  ChevronRight, Sparkles, ArrowUpRight,
} from 'lucide-react';
import {
  ResponsiveContainer, AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
} from 'recharts';
import { TOTALS, monthly, daily, services, anomalies, unitEconomics, fmt, type Severity } from './data/sample';
import { apiHealth } from './lib/api';
import BillingPage from './components/Billing';
import { computeTotals, seedDataset, type BillingDataset } from './lib/datasets';

const LS_KEY = 'finopsflow-datasets-v1';
function loadDatasets(): BillingDataset[] {
  try { const raw = localStorage.getItem(LS_KEY); if (raw) { const p = JSON.parse(raw) as BillingDataset[]; if (Array.isArray(p) && p.length) return p; } } catch { /* ignore */ }
  return [seedDataset()];
}

type Page = 'overview' | 'analytics' | 'anomalies' | 'billing' | 'unit' | 'reports' | 'settings';

const NAV: { id: Page; label: string; icon: typeof LayoutDashboard }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'analytics', label: 'Cost Analytics', icon: BarChart3 },
  { id: 'anomalies', label: 'Anomaly Monitoring', icon: Radar },
  { id: 'billing', label: 'Billing Data', icon: Database },
  { id: 'unit', label: 'Unit Economics', icon: Coins },
  { id: 'reports', label: 'Reports', icon: FileText },
  { id: 'settings', label: 'Settings', icon: Settings },
];

const moneyFmt = (v: unknown) => fmt(Number(v ?? 0));
const tooltipStyle = { background: '#FFFBF5', border: '1px solid rgba(24,214,161,.25)', borderRadius: 10, color: '#2B211F', fontSize: 12 };
const axisTick = { fill: '#97827A', fontSize: 11 };

function useAnimatedNumber(target: number, duration = 1100) {
  const [val, setVal] = useState(0);
  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { setVal(target); return; }
    let raf = 0; const start = performance.now();
    const tick = (t: number) => {
      const p = Math.min(1, (t - start) / duration);
      setVal(target * (1 - Math.pow(1 - p, 3)));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration]);
  return val;
}

function Card({ title, sub, children, right }: { title?: string; sub?: string; children: ReactNode; right?: ReactNode }) {
  return (
    <section className="glass card-hover rounded-2xl p-5 animate-fadeUp">
      {(title || right) && (
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>{title && <h3 className="font-display text-[15px] font-bold text-offwhite">{title}</h3>}{sub && <p className="mt-0.5 text-xs text-sage">{sub}</p>}</div>
          {right}
        </div>
      )}
      {children}
    </section>
  );
}

function Stat({ icon: Icon, label, value, prefix = '', suffix = '', delta, deltaUp }: { icon: typeof DollarSign; label: string; value: number; prefix?: string; suffix?: string; delta?: string; deltaUp?: boolean }) {
  const v = useAnimatedNumber(value);
  const formatted = value < 10 ? v.toFixed(2) : Math.round(v).toLocaleString('en-US');
  return (
    <div className="glass card-hover rounded-2xl p-5 animate-fadeUp">
      <div className="flex items-center justify-between">
        <span className="grid h-9 w-9 place-items-center rounded-xl bg-accent/15 text-mint"><Icon size={17} /></span>
        {delta && <span className={`inline-flex items-center gap-1 text-xs font-semibold ${deltaUp ? 'text-mint' : 'text-red-600'}`}>{deltaUp ? <TrendingUp size={13} /> : <TrendingDown size={13} />}{delta}</span>}
      </div>
      <p className="mt-4 font-display text-2xl font-extrabold tracking-tight text-offwhite">{prefix}{formatted}{suffix}</p>
      <p className="mt-1 text-xs font-medium text-sage">{label}</p>
    </div>
  );
}

const sevStyle: Record<Severity, string> = {
  Low: 'bg-teal-soft/10 text-teal-soft border-teal-soft/25',
  Medium: 'bg-yellow-400/10 text-amber-700 border-yellow-400/25',
  High: 'bg-orange-400/10 text-orange-600 border-orange-400/25',
  Critical: 'bg-red-400/10 text-red-600 border-red-400/30',
};

export default function App() {
  const [page, setPage] = useState<Page>('overview');
  const [open, setOpen] = useState(false);
  const [provider, setProvider] = useState<'All' | 'AWS' | 'Azure'>('All');
  const [range, setRange] = useState('Last 6 months');
  const [backendLive, setBackendLive] = useState(false);
  const [toast, setToast] = useState('');

  const [datasets, setDatasets] = useState<BillingDataset[]>(loadDatasets);
  const [activeId, setActiveId] = useState<string>(() => { const d = loadDatasets(); return d.find(x => !x.archived)?.id ?? d[0]?.id ?? 'sample'; });
  const [compareIds, setCompareIds] = useState<string[]>(['sample']);

  useEffect(() => { apiHealth().then(setBackendLive); }, []);
  useEffect(() => { if (!toast) return; const t = setTimeout(() => setToast(''), 3200); return () => clearTimeout(t); }, [toast]);
  useEffect(() => { try { localStorage.setItem(LS_KEY, JSON.stringify(datasets)); } catch { /* storage full/unavailable */ } }, [datasets]);

  const active = datasets.find(d => d.id === activeId) ?? datasets[0];
  const activeTotals = active ? computeTotals(active) : computeTotals(seedDataset());
  const factor = provider === 'AWS' ? (activeTotals.total ? activeTotals.aws / activeTotals.total : 0) : provider === 'Azure' ? (activeTotals.total ? activeTotals.azure / activeTotals.total : 0) : 1;
  const total = activeTotals.total * factor;

  const updateDataset = (id: string, fn: (d: BillingDataset) => BillingDataset) =>
    setDatasets(prev => prev.map(d => (d.id === id ? fn(d) : d)));

  const addDataset = (ds: BillingDataset) => { setDatasets(prev => [...prev, ds]); setActiveId(ds.id); setCompareIds(prev => [...prev.filter(x => x !== ds.id), ds.id].slice(-2)); };
  const setActiveDataset = (id: string) => { setActiveId(id); setToast('Now calculating using only the selected dataset — other datasets are kept separate.'); };
  const toggleArchive = (id: string) => updateDataset(id, d => ({ ...d, archived: !d.archived }));
  const removeDataset = (id: string) => {
    setDatasets(prev => {
      const next = prev.filter(d => d.id !== id);
      if (next.length === 0) return [seedDataset()];
      if (id === activeId) setActiveId(next.find(d => !d.archived)?.id ?? next[0].id);
      return next;
    });
    setCompareIds(prev => prev.filter(x => x !== id));
  };
  const toggleFileIncluded = (dsId: string, fileName: string) =>
    updateDataset(dsId, d => ({ ...d, files: d.files.map(f => (f.name === fileName ? { ...f, included: !f.included } : f)) }));
  const removeFile = (dsId: string, fileName: string) => {
    setDatasets(prev => {
      const next = prev.map(d => (d.id === dsId ? { ...d, files: d.files.filter(f => f.name !== fileName) } : d)).filter(d => d.files.length > 0);
      return next.length ? next : [seedDataset()];
    });
    setToast('File removed from this dataset. Other datasets were not changed.');
  };
  const toggleCompare = (id: string) =>
    setCompareIds(prev => (prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id].slice(-2)));

  return (
    <div className="min-h-screen bg-deep font-body text-offwhite">
      {/* ambient glows */}
      <div aria-hidden className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="animate-drift absolute -top-40 right-[8%] h-[28rem] w-[28rem] rounded-full bg-gradient-to-br from-[#5C2E4D]/20 via-[#C6A15B]/15 to-transparent blur-[90px]" />
        <div className="animate-drift absolute bottom-[-6rem] left-[18%] h-96 w-96 rounded-full bg-[#C6A15B]/20 blur-[100px]" style={{ animationDelay: '-6s' }} />
        <div className="animate-pulseGlow absolute left-[55%] top-[30%] h-56 w-56 rounded-full bg-[#8A5A75]/15 blur-[70px]" />
        <div className="animate-spinSlow absolute right-[4%] top-16 h-24 w-24 rounded-full border border-dashed border-[#A9822F]/35" />
        <div className="animate-spinSlow absolute bottom-24 left-[38%] h-16 w-16 rounded-full border border-[#5C2E4D]/20" style={{ animationDirection: 'reverse' }} />
        <Cloud className="animate-floaty absolute right-[6%] top-24 text-mint/15" size={90} />
        <Cloud className="animate-floaty absolute left-[45%] top-[60%] text-mint/10" size={64} style={{ animationDelay: '2s' } as React.CSSProperties} />
      </div>

      {/* Sidebar */}
      <aside className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-mint/10 bg-emerald-bg/95 backdrop-blur transition-transform lg:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex items-center gap-3 px-5 py-5">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-accent to-teal-soft text-deep shadow-[0_0_24px_rgba(92,46,77,.30)]"><Cloud size={20} strokeWidth={2.4} /></span>
          <div>
            <p className="font-display text-[19px] font-bold leading-none">FinOps<span className="elegant-text italic">Flow</span></p>
            <p className="mt-1 text-[10px] font-medium uppercase tracking-[0.14em] text-sage">Cost Intelligence</p>
          </div>
          <button className="ml-auto text-sage lg:hidden" onClick={() => setOpen(false)} aria-label="Close menu"><X size={19} /></button>
        </div>

        <nav className="flex-1 space-y-1 px-3">
          {NAV.map(({ id, label, icon: Icon }) => (
            <button key={id} onClick={() => { setPage(id); setOpen(false); }}
              className={`group flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${page === id ? 'bg-accent/15 text-offwhite shadow-[inset_0_0_0_1px_rgba(169,130,47,.45)]' : 'text-sage hover:bg-[#5C2E4D]/5 hover:text-offwhite'}`}>
              <Icon size={17} className={page === id ? 'text-mint' : ''} />{label}
              {id === 'anomalies' && <span className="ml-auto rounded-full bg-red-400/15 px-2 py-0.5 text-[10px] font-bold text-red-600">6</span>}
              {page === id && <ChevronRight size={14} className="ml-auto text-mint" />}
            </button>
          ))}
        </nav>

        <div className="mx-3 mb-3 rounded-2xl border border-mint/15 bg-card p-4">
          <div className="flex items-center gap-2 text-xs font-semibold text-offwhite"><Sparkles size={14} className="text-mint" /> Spending health</div>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/5"><div className="h-full w-[72%] rounded-full bg-gradient-to-r from-accent to-teal-soft" /></div>
          <p className="mt-2 text-[11px] leading-relaxed text-sage">72 / 100 — within budget,<br />watch EC2 growth.</p>
        </div>

        <div className="flex items-center gap-3 border-t border-mint/10 px-5 py-4">
          <span className="grid h-9 w-9 place-items-center rounded-full bg-gradient-to-br from-accent to-teal-soft font-display text-sm font-bold text-deep">AR</span>
          <div className="min-w-0"><p className="truncate text-sm font-semibold">A. Rahman</p><p className="truncate text-[11px] text-sage">FinOps Engineer · Admin</p></div>
        </div>
      </aside>
      {open && <button aria-label="Overlay" onClick={() => setOpen(false)} className="fixed inset-0 z-30 bg-black/60 lg:hidden" />}

      <main className="relative lg:pl-64">
        <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-mint/10 bg-deep/85 px-4 py-3.5 backdrop-blur sm:px-6">
          <button className="text-sage lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
          <div>
            <h1 className="font-display text-base font-bold sm:text-lg">{NAV.find(n => n.id === page)?.label}</h1>
            <p className="hidden text-[11px] text-sage sm:block">Know your cloud. Control your costs.</p>
          </div>
          <div className="ml-auto flex items-center gap-2 sm:gap-3">
            <span className={`hidden items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-semibold sm:inline-flex ${backendLive ? 'border-mint/30 text-mint' : 'border-yellow-400/30 text-amber-700'}`}>
              <span className={`h-1.5 w-1.5 rounded-full ${backendLive ? 'bg-mint' : 'bg-yellow-300'}`} />{backendLive ? 'Backend live' : 'Sample data'}
            </span>
            <button className="relative grid h-9 w-9 place-items-center rounded-xl border border-mint/15 text-sage hover:text-offwhite" aria-label="Notifications" onClick={() => setToast('6 anomalies need review in Anomaly Monitoring.')}>
              <Bell size={16} /><span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-red-400" />
            </button>
          </div>
        </header>

        <div className="mx-auto max-w-[1400px] p-4 sm:p-6">
          <div key={page} className="animate-fadeUp">
          {page === 'overview' && active && <Overview provider={provider} setProvider={setProvider} range={range} setRange={setRange} total={total} go={setPage} dataset={active} totals={activeTotals} />}
          {page === 'analytics' && <Analytics totals={activeTotals} isSample={active?.source === 'sample'} />}
          {page === 'anomalies' && <Anomalies notify={setToast} />}
          {page === 'billing' && <BillingPage notify={setToast} datasets={datasets} activeId={active?.id ?? ''} compareIds={compareIds} onAddDataset={addDataset} onSetActive={setActiveDataset} onToggleArchive={toggleArchive} onRemoveDataset={removeDataset} onToggleCompare={toggleCompare} onToggleFile={toggleFileIncluded} onRemoveFile={removeFile} />}
          {page === 'unit' && <UnitEconomics />}
          {page === 'reports' && <Reports notify={setToast} />}
          {page === 'settings' && <SettingsPage notify={setToast} />}
          </div>
          <footer className="mt-8 pb-4 text-center text-[11px] text-sage/70">FinOps<span className="elegant-text italic">Flow</span> · Cloud Cost Intelligence &amp; Unit Economics Engine · Demonstration data shown until connected to the live DuckDB database</footer>
        </div>
      </main>

      {toast && <div className="animate-fadeUp fixed bottom-5 right-5 z-50 flex max-w-sm items-center gap-3 rounded-2xl border border-mint/25 bg-card px-4 py-3 text-sm shadow-2xl"><CheckCircle2 size={17} className="shrink-0 text-mint" />{toast}</div>}
    </div>
  );
}

function FilterSelect({ value, onChange, options }: { value: string; onChange: (v: string) => void; options: string[] }) {
  return (
    <select value={value} onChange={e => onChange(e.target.value)} className="rounded-xl border border-mint/20 bg-card px-3 py-2 text-xs font-medium text-offwhite outline-none focus:border-mint/50">
      {options.map(o => <option key={o} className="bg-card">{o}</option>)}
    </select>
  );
}

function Overview({ provider, setProvider, range, setRange, total, go, dataset, totals }: { provider: 'All' | 'AWS' | 'Azure'; setProvider: (p: 'All' | 'AWS' | 'Azure') => void; range: string; setRange: (r: string) => void; total: number; go: (p: Page) => void; dataset: BillingDataset; totals: ReturnType<typeof computeTotals> }) {
  const isSample = dataset.source === 'sample';
  const donut = [
    { name: 'AWS', value: totals.aws },
    { name: 'Azure', value: totals.azure },
    ...(totals.other > 0 ? [{ name: 'Other', value: totals.other }] : []),
  ].filter(d => d.value > 0);
  const pct = (v: number) => (totals.total ? ((v / totals.total) * 100).toFixed(2) : '0.00');
  const months = Math.max(1, totals.monthly.length);
  const avgDaily = totals.total / (months * 30.44);
  const mom = isSample && totals.monthly.length >= 2 ? ((totals.monthly[totals.monthly.length - 1].total - totals.monthly[totals.monthly.length - 2].total) / totals.monthly[totals.monthly.length - 2].total) * 100 : 0;
  const factorForProvider = (p: string, t: typeof totals) => (p === 'AWS' ? (t.total ? t.aws / t.total : 0) : p === 'Azure' ? (t.total ? t.azure / t.total : 0) : 1);
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="font-display text-2xl font-extrabold">Good morning, A. Rahman</h2>
          <p className="mt-1 text-sm text-sage">Calculating from <span className="text-mint">{dataset.label}</span> only · {totals.records.toLocaleString()} records · {totals.files} included file(s){dataset.files.length > totals.files ? ` (${dataset.files.length - totals.files} excluded/stored)` : ''}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <FilterSelect value={range} onChange={setRange} options={['Last 6 months', 'Last 3 months', 'Last 30 days', 'This month']} />
          <FilterSelect value={provider} onChange={v => setProvider(v as 'All' | 'AWS' | 'Azure')} options={['All', 'AWS', 'Azure']} />
          <button onClick={() => go('reports')} className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-accent to-teal-soft px-3.5 py-2 text-xs font-bold text-deep hover:opacity-90"><Download size={14} /> Export report</button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 xl:grid-cols-3">
        <Stat icon={DollarSign} label="Total Cloud Spending" value={total} prefix="$" delta={isSample ? '+6.4% MoM' : 'active dataset'} deltaUp />
        <Stat icon={CalendarDays} label="Average Daily Spending" value={avgDaily * factorForProvider(provider, totals)} prefix="$" delta={`~${months} month(s)`} deltaUp />
        <Stat icon={Server} label={`AWS Spending (${pct(totals.aws)}%)`} value={provider === 'Azure' ? 0 : totals.aws} prefix="$" delta={isSample ? '+3.1%' : 'from your file'} deltaUp />
        <Stat icon={Cloud} label={`Azure Spending (${pct(totals.azure)}%)`} value={provider === 'AWS' ? 0 : totals.azure} prefix="$" delta={isSample ? '+9.7%' : 'from your file'} deltaUp />
        <Stat icon={TrendingUp} label="Month-over-Month Change" value={Math.abs(mom)} suffix="%" delta={totals.monthly.length >= 2 ? 'last vs previous month' : 'needs 2+ months in file'} deltaUp={mom >= 0} />
        <Stat icon={AlertTriangle} label="Anomalies Detected" value={isSample ? TOTALS.anomalies : 0} delta={isSample ? '1 critical' : 'run in backend'} />
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <Card title="Monthly Cloud Expenditure" sub={totals.monthly.length ? `AWS vs Azure · ${totals.monthly[0].month} – ${totals.monthly[totals.monthly.length - 1].month}` : 'No date column was detected in the uploaded file — totals above are still calculated from the cost column.'} right={isSample ? <span className="rounded-full bg-yellow-400/10 px-2.5 py-1 text-[10px] font-semibold text-amber-700">Sample data</span> : <span className="rounded-full bg-mint/10 px-2.5 py-1 text-[10px] font-semibold text-mint">Your file</span>}>
            {totals.monthly.length === 0 ? <p className="grid h-[280px] place-items-center text-sm text-sage">Upload a file with a date column (e.g. BilledDate / ChargeDate) to see the monthly trend. KPIs and service totals already use your file only.</p> : (
            <ResponsiveContainer width="100%" height={280}>
              <AreaChart data={totals.monthly}>
                <defs>
                  <linearGradient id="gAws" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#5C2E4D" stopOpacity={0.45} /><stop offset="100%" stopColor="#5C2E4D" stopOpacity={0.02} /></linearGradient>
                  <linearGradient id="gAz" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#C6A15B" stopOpacity={0.3} /><stop offset="100%" stopColor="#C6A15B" stopOpacity={0.02} /></linearGradient>
                </defs>
                <CartesianGrid stroke="rgba(140,123,116,.18)" vertical={false} />
                <XAxis dataKey="month" tick={axisTick} axisLine={false} tickLine={false} />
                <YAxis tick={axisTick} axisLine={false} tickLine={false} tickFormatter={(v: number) => `$${(v / 1000).toFixed(0)}k`} width={52} />
                <Tooltip contentStyle={tooltipStyle} formatter={moneyFmt} />
                <Legend wrapperStyle={{ fontSize: 12, color: '#97827A' }} />
                <Area type="monotone" dataKey="aws" name="AWS ($)" stroke="#5C2E4D" strokeWidth={2.5} fill="url(#gAws)" />
                <Area type="monotone" dataKey="azure" name="Azure ($)" stroke="#C6A15B" strokeWidth={2.5} fill="url(#gAz)" />
              </AreaChart>
            </ResponsiveContainer>)}
          </Card>
        </div>
        <Card title="Provider Distribution" sub="Share of total spend (active dataset only)">
          <ResponsiveContainer width="100%" height={210}>
            <PieChart>
              <Pie data={donut} dataKey="value" nameKey="name" innerRadius={62} outerRadius={88} paddingAngle={3} strokeWidth={0}>
                <Cell fill="#5C2E4D" /><Cell fill="#C6A15B" /><Cell fill="#97827A" />
              </Pie>
              <Tooltip contentStyle={tooltipStyle} formatter={moneyFmt} />
            </PieChart>
          </ResponsiveContainer>
          <div className="mt-1 space-y-2 text-sm">
            <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-mint" />AWS<b className="ml-auto">{fmt(totals.aws)}</b><span className="text-sage">{pct(totals.aws)}%</span></div>
            <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-teal-soft" />Azure<b className="ml-auto">{fmt(totals.azure)}</b><span className="text-sage">{pct(totals.azure)}%</span></div>
            {totals.other > 0 && <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-sage" />Other<b className="ml-auto">{fmt(totals.other)}</b><span className="text-sage">{pct(totals.other)}%</span></div>}
          </div>
        </Card>
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <Card title="Top 5 Services by Expenditure" sub="Sorted by total cost">
          <div className="space-y-4">
            {totals.services.slice(0, 5).map((s, i) => (
              <div key={s.service}>
                <div className="mb-1.5 flex justify-between text-xs"><span className="font-medium text-offwhite">{i + 1}. {s.service}</span><span className="text-sage">{fmt(s.cost)} · {s.share.toFixed(1)}%</span></div>
                <div className="h-2 overflow-hidden rounded-full bg-white/5"><div className="h-full rounded-full bg-gradient-to-r from-accent to-teal-soft transition-all duration-700" style={{ width: `${Math.max(8, totals.services[0] ? (s.cost / totals.services[0].cost) * 100 : 0)}%` }} /></div>
              </div>
            ))}
            {totals.services.length === 0 && <p className="text-sm text-sage">No service column detected in this file — totals are calculated from the cost column only.</p>}
          </div>
          <button onClick={() => go('analytics')} className="mt-5 inline-flex items-center gap-1 text-xs font-semibold text-mint hover:underline">View all services <ArrowUpRight size={13} /></button>
        </Card>

        <Card title="Daily Spending Trend" sub={isSample ? 'January 2026 · daily total' : 'Available for the sample dataset — your file drives the KPIs, monthly trend and services above'}>
          {!isSample ? <p className="grid h-[190px] place-items-center px-4 text-center text-sm text-sage">Daily trend is not calculated in the browser. Connect the FastAPI backend to run full daily/time-series analysis on this dataset.</p> : (
          <ResponsiveContainer width="100%" height={190}>
            <LineChart data={daily}>
              <CartesianGrid stroke="rgba(140,123,116,.18)" vertical={false} />
              <XAxis dataKey="day" tick={{ ...axisTick, fontSize: 9 }} axisLine={false} tickLine={false} interval={4} />
              <YAxis tick={axisTick} axisLine={false} tickLine={false} tickFormatter={(v: number) => `$${v}`} width={48} />
              <Tooltip contentStyle={tooltipStyle} formatter={moneyFmt} />
              <Line type="monotone" dataKey="aws" name="AWS" stroke="#5C2E4D" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="azure" name="Azure" stroke="#C6A15B" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>)}
        </Card>

        <Card title="Anomaly Alerts" sub="IQR detection · needs review" right={<button onClick={() => go('anomalies')} className="text-xs font-semibold text-mint hover:underline">View all</button>}>
          {!isSample && <p className="rounded-xl border border-yellow-400/20 bg-yellow-400/5 p-3 text-xs leading-relaxed text-amber-800">Showing your file only — sample anomalies are <b>not</b> mixed in. IQR detection runs in the Python backend for uploaded datasets.</p>}
          {isSample && <div className="space-y-3">
            {anomalies.slice(0, 3).map(a => (
              <button key={a.id} onClick={() => go('anomalies')} className="flex w-full items-center gap-3 rounded-xl border border-mint/10 bg-[#5C2E4D]/5 p-3 text-left hover:border-mint/25">
                <AlertTriangle size={16} className={a.severity === 'Critical' ? 'text-red-600' : 'text-orange-600'} />
                <div className="min-w-0 flex-1"><p className="truncate text-xs font-semibold">{a.service}</p><p className="text-[11px] text-sage">{a.provider} · {a.date}</p></div>
                <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${sevStyle[a.severity]}`}>{a.severity}</span>
              </button>
            ))}
          </div>}
          <div className="mt-4 grid grid-cols-2 gap-3 text-center text-xs">
            <div className="rounded-xl bg-[#5C2E4D]/5 p-3"><p className="font-display text-base font-bold text-mint">Processed</p><p className="text-sage">{totals.records.toLocaleString()} records {isSample ? '· FOCUS ✓' : '· your file'}</p></div>
            <div className="rounded-xl bg-[#5C2E4D]/5 p-3"><p className="font-display text-base font-bold text-mint">{totals.files} included</p><p className="text-sage">{dataset.files.length} file(s) stored</p></div>
          </div>
        </Card>
      </div>

      <Card title="Files in Active Dataset" sub="Excluded files stay stored in Billing Data but are not calculated" right={<button onClick={() => go('billing')} className="text-xs font-semibold text-mint hover:underline">Manage datasets</button>}>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead><tr className="border-b border-mint/10 text-[11px] uppercase tracking-wider text-sage">{['File', 'Records', 'File total', 'Uploaded', 'In calculation?', 'Status'].map(h => <th key={h} className="pb-3 pr-4 font-semibold">{h}</th>)}</tr></thead>
            <tbody>{dataset.files.map(f => (
              <tr key={f.name} className={`border-b border-[#8C7B74]/15 last:border-0 ${f.included ? '' : 'opacity-50'}`}><td className="py-3 pr-4 font-medium">{f.name}</td><td className="pr-4">{f.records.toLocaleString()}</td><td className="pr-4 font-semibold">{f.total === null ? '— no cost column' : fmt(f.total)}</td><td className="pr-4 text-sage">{f.uploaded}</td><td className="pr-4">{f.included ? <span className="text-mint font-semibold text-xs">Included</span> : <span className="text-amber-700 font-semibold text-xs">Excluded — stored</span>}</td><td><span className="inline-flex items-center gap-1 text-xs font-semibold text-mint"><CheckCircle2 size={13} />{isSample ? 'Processed' : 'Parsed in browser'}</span></td></tr>
            ))}</tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

function Analytics({ totals, isSample }: { totals: ReturnType<typeof computeTotals>; isSample: boolean }) {
  const [q, setQ] = useState('');
  const [svc, setSvc] = useState('All services');
  const providerOf = (name: string) => services.find(s => s.service === name)?.provider ?? (/azure/i.test(name) ? 'Azure' : /ec2|lambda|s3/i.test(name) ? 'AWS' : 'Both');
  const filtered = totals.services.filter(s => (svc === 'All services' || s.service === svc) && s.service.toLowerCase().includes(q.toLowerCase()));
  const exportCsv = () => {
    const csv = 'service,provider,cost,share_%\n' + filtered.map(s => `${s.service},${providerOf(s.service)},${s.cost},${s.share.toFixed(2)}`).join('\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = 'finopsflow-analytics.csv'; a.click();
  };
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h2 className="font-display text-2xl font-extrabold">Cost Analytics</h2><p className="mt-1 text-sm text-sage">Active dataset only{isSample ? ' (sample)' : ' (your uploaded file)'} — excluded/archived datasets are never mixed in.</p></div>
        <button onClick={exportCsv} className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-accent to-teal-soft px-3.5 py-2 text-xs font-bold text-deep"><Download size={14} /> Export CSV</button>
      </div>
      <div className="grid gap-5 xl:grid-cols-2">
        <Card title="AWS vs Azure — Monthly" sub="Provider comparison">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={totals.monthly} barGap={4}>
              <CartesianGrid stroke="rgba(140,123,116,.18)" vertical={false} />
              <XAxis dataKey="month" tick={axisTick} axisLine={false} tickLine={false} />
              <YAxis tick={axisTick} axisLine={false} tickLine={false} tickFormatter={(v: number) => `$${(v / 1000).toFixed(0)}k`} width={52} />
              <Tooltip contentStyle={tooltipStyle} formatter={moneyFmt} cursor={{ fill: 'rgba(92,46,77,.06)' }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="aws" name="AWS" fill="#5C2E4D" radius={[6, 6, 0, 0]} />
              <Bar dataKey="azure" name="Azure" fill="#C6A15B" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
        <Card title="Service Expenditure" sub="All services ranked by cost">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={totals.services.slice(0, 10)} layout="vertical" margin={{ left: 8, right: 16 }}>
              <CartesianGrid stroke="rgba(140,123,116,.18)" horizontal={false} />
              <XAxis type="number" tick={axisTick} axisLine={false} tickLine={false} tickFormatter={(v: number) => `$${(v / 1000).toFixed(0)}k`} />
              <YAxis type="category" dataKey="service" tick={{ ...axisTick, fontSize: 10 }} axisLine={false} tickLine={false} width={130} />
              <Tooltip contentStyle={tooltipStyle} formatter={moneyFmt} cursor={{ fill: 'rgba(92,46,77,.06)' }} />
              <Bar dataKey="cost" name="Cost" fill="#7A3B5E" radius={[0, 6, 6, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <Card title="Cost Breakdown" sub="Search and filter services, then export">
        <div className="mb-4 flex flex-wrap gap-2">
          <label className="relative flex-1 min-w-[220px]"><Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-sage" /><input value={q} onChange={e => setQ(e.target.value)} placeholder="Search services…" className="w-full rounded-xl border border-mint/20 bg-deep/60 py-2.5 pl-9 pr-3 text-sm outline-none placeholder:text-sage/60 focus:border-mint/50" /></label>
          <FilterSelect value={svc} onChange={setSvc} options={['All services', ...totals.services.map(s => s.service)]} />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[680px] text-left text-sm">
            <thead><tr className="border-b border-mint/10 text-[11px] uppercase tracking-wider text-sage">{['Service', 'Provider', 'Cost', 'Share'].map(h => <th key={h} className="pb-3 pr-4 font-semibold">{h}</th>)}</tr></thead>
            <tbody>{filtered.map(s => (
              <tr key={s.service} className="border-b border-[#8C7B74]/15 last:border-0 hover:bg-[#5C2E4D]/5">
                <td className="py-3 pr-4 font-medium">{s.service}</td><td className="pr-4"><span className="rounded-full border border-mint/20 px-2 py-0.5 text-[11px] text-mint">{providerOf(s.service)}</span></td>
                <td className="pr-4 font-semibold">{fmt(s.cost)}</td><td className="pr-4 text-sage">{s.share.toFixed(2)}%</td>
              </tr>
            ))}{filtered.length === 0 && <tr><td colSpan={4} className="py-8 text-center text-sage">No services match — if your file has no service column, only totals are calculated.</td></tr>}</tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

function Anomalies({ notify }: { notify: (m: string) => void }) {
  const [sev, setSev] = useState<'All' | Severity>('All');
  const [providerF, setProviderF] = useState('All providers');
  const list = anomalies.filter(a => (sev === 'All' || a.severity === sev) && (providerF === 'All providers' || a.provider === providerF));
  return (
    <div className="space-y-5">
      <div><h2 className="font-display text-2xl font-extrabold">Anomaly Monitoring</h2><p className="mt-1 text-sm text-sage">IQR-based detection on overall, provider, service and resource groups. <span className="text-amber-700">Demonstration alerts shown — connect the Python engine for live detection.</span></p></div>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {(['Critical', 'High', 'Medium', 'Low'] as Severity[]).map(s => (
          <button key={s} onClick={() => setSev(sev === s ? 'All' : s)} className={`glass card-hover rounded-2xl p-4 text-left ${sev === s ? 'ring-1 ring-mint/50' : ''}`}>
            <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${sevStyle[s]}`}>{s}</span>
            <p className="mt-2 font-display text-2xl font-extrabold">{anomalies.filter(a => a.severity === s).length}</p><p className="text-xs text-sage">click to filter</p>
          </button>
        ))}
      </div>
      <Card title="Detected Anomalies" sub={`${list.length} shown`}>
        <div className="mb-4 flex flex-wrap gap-2">
          <FilterSelect value={sev} onChange={v => setSev(v as 'All' | Severity)} options={['All', 'Low', 'Medium', 'High', 'Critical']} />
          <FilterSelect value={providerF} onChange={setProviderF} options={['All providers', 'AWS', 'Azure']} />
          {sev !== 'All' && <button onClick={() => setSev('All')} className="rounded-xl border border-mint/20 px-3 py-2 text-xs text-sage hover:text-offwhite">Clear filter</button>}
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[820px] text-left text-sm">
            <thead><tr className="border-b border-mint/10 text-[11px] uppercase tracking-wider text-sage">{['ID / Date', 'Provider · Service', 'Resource', 'Actual', 'Expected', 'Deviation', 'Severity', 'Status'].map(h => <th key={h} className="pb-3 pr-4 font-semibold">{h}</th>)}</tr></thead>
            <tbody>{list.map(a => (
              <tr key={a.id} className="border-b border-[#8C7B74]/15 last:border-0 hover:bg-[#5C2E4D]/5">
                <td className="py-3 pr-4"><b>{a.id}</b><br /><span className="text-xs text-sage">{a.date}</span></td>
                <td className="pr-4">{a.provider}<br /><span className="text-xs text-sage">{a.service}</span></td>
                <td className="pr-4 font-mono text-xs text-sage">{a.resource}</td>
                <td className="pr-4 font-semibold text-red-200">{fmt(a.actual)}</td><td className="pr-4 text-sage">{fmt(a.expected)}</td>
                <td className="pr-4 font-semibold text-orange-600">+{a.deviation}%</td>
                <td className="pr-4"><span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${sevStyle[a.severity]}`}>{a.severity}</span></td>
                <td><button onClick={() => notify(`${a.id} marked as investigating.`)} className="rounded-lg border border-mint/20 px-2.5 py-1 text-[11px] font-medium text-mint hover:bg-accent/10">{a.status}</button></td>
              </tr>
            ))}{list.length === 0 && <tr><td colSpan={8} className="py-8 text-center text-sage">No anomalies match these filters.</td></tr>}</tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

function UnitEconomics() {
  return (
    <div className="space-y-5">
      <div><h2 className="font-display text-2xl font-extrabold">Unit Economics</h2><p className="mt-1 text-sm text-sage">Cloud cost in relation to business activity. Calculated values are distinguished from metrics that need business usage data.</p></div>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {unitEconomics.map(u => (
          <div key={u.metric} className="glass card-hover rounded-2xl p-5 animate-fadeUp">
            <div className="flex items-center justify-between">
              <p className="text-sm font-semibold text-offwhite">{u.metric}</p>
              <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${u.source === 'Calculated' ? 'border-mint/30 text-mint' : 'border-yellow-400/30 text-amber-700'}`}>{u.source}</span>
            </div>
            <p className="mt-3 font-display text-3xl font-extrabold">{u.value}</p>
            <p className="mt-1 text-xs text-sage">{u.note}</p>
            {u.trend !== 0 && <p className={`mt-2 text-xs font-semibold ${u.trend < 0 ? 'text-mint' : 'text-orange-600'}`}>{u.trend > 0 ? '+' : ''}{u.trend}% vs last month</p>}
          </div>
        ))}
      </div>
      <Card title="Unit Cost Trend" sub="Cost per API call vs cost per active user (indexed, sample)">
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={monthly.map((m, i) => ({ month: m.month, perCall: 0.0048 - i * 0.00012, perUser: 3.4 + i * 0.09 }))}>
            <CartesianGrid stroke="rgba(140,123,116,.18)" vertical={false} />
            <XAxis dataKey="month" tick={axisTick} axisLine={false} tickLine={false} />
            <YAxis tick={axisTick} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={tooltipStyle} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line type="monotone" dataKey="perCall" name="Cost / API call ($)" stroke="#5C2E4D" strokeWidth={2.5} dot={{ r: 3 }} />
            <Line type="monotone" dataKey="perUser" name="Cost / user ($)" stroke="#C6A15B" strokeWidth={2.5} dot={{ r: 3 }} />
          </LineChart>
        </ResponsiveContainer>
      </Card>
    </div>
  );
}

function Reports({ notify }: { notify: (m: string) => void }) {
  const reports = [
    { title: 'Monthly Cloud Cost Report', desc: 'Period, total expenditure, provider breakdown and trends', meta: 'Jan 2026 · PDF' },
    { title: 'Provider Spending Report', desc: 'AWS vs Azure breakdown with service-level detail', meta: 'Last 6 months · PDF' },
    { title: 'Service-Wise Cost Report', desc: 'Top services, resource attribution and MoM changes', meta: 'Jan 2026 · PDF' },
    { title: 'Anomaly Report', desc: 'Detected anomalies, severity and deviation analysis', meta: '6 anomalies · PDF' },
    { title: 'Unit Economics Report', desc: 'Cost per API call, per user and usage-based metrics', meta: 'Jan 2026 · PDF' },
  ];
  return (
    <div className="space-y-5">
      <div><h2 className="font-display text-2xl font-extrabold">Reports</h2><p className="mt-1 text-sm text-sage">Corporate PDF reports — generated from the Python reporting engine when the backend is connected.</p></div>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {reports.map(r => (
          <div key={r.title} className="glass card-hover rounded-2xl p-5 animate-fadeUp">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-accent/15 text-mint"><FileText size={18} /></span>
            <h3 className="mt-3 font-display font-bold">{r.title}</h3>
            <p className="mt-1 text-sm leading-relaxed text-sage">{r.desc}</p>
            <p className="mt-2 text-[11px] font-semibold uppercase tracking-wider text-teal-soft">{r.meta}</p>
            <button onClick={() => { notify(`Preparing “${r.title}” — use your browser's print dialog to save as PDF.`); setTimeout(() => window.print(), 350); }} className="no-print mt-4 inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-accent to-teal-soft px-3.5 py-2 text-xs font-bold text-deep"><Download size={14} /> Generate PDF</button>
          </div>
        ))}
        <Card title="Report preview — January 2026" sub="FinOpsFlow corporate layout">
          <div className="space-y-2 text-sm">
            <div className="flex justify-between border-b border-white/5 pb-2"><span className="text-sage">Reporting period</span><b>Aug 2025 – Jan 2026</b></div>
            <div className="flex justify-between border-b border-white/5 pb-2"><span className="text-sage">Total expenditure</span><b>{fmt(TOTALS.total)}</b></div>
            <div className="flex justify-between border-b border-white/5 pb-2"><span className="text-sage">AWS / Azure</span><b>{fmt(TOTALS.aws)} / {fmt(TOTALS.azure)}</b></div>
            <div className="flex justify-between"><span className="text-sage">Anomalies</span><b className="text-orange-600">6 detected</b></div>
          </div>
        </Card>
      </div>
    </div>
  );
}

function Toggle({ on, setOn, label, desc }: { on: boolean; setOn: (v: boolean) => void; label: string; desc: string }) {
  return (
    <div className="flex items-center justify-between gap-4 border-b border-[#8C7B74]/15 py-4 last:border-0">
      <div><p className="text-sm font-semibold">{label}</p><p className="text-xs text-sage">{desc}</p></div>
      <button aria-pressed={on} onClick={() => setOn(!on)} className={`h-6 w-11 shrink-0 rounded-full p-0.5 transition ${on ? 'bg-accent' : 'bg-white/10'}`}><span className={`block h-5 w-5 rounded-full bg-white transition-transform ${on ? 'translate-x-5' : ''}`} /></button>
    </div>
  );
}

function SettingsPage({ notify }: { notify: (m: string) => void }) {
  const [emailAlerts, setEmailAlerts] = useState(true);
  const [anomalyAlerts, setAnomalyAlerts] = useState(true);
  const [weeklyDigest, setWeeklyDigest] = useState(false);
  const [sensitivity, setSensitivity] = useState(1.5);
  return (
    <div className="space-y-5">
      <div><h2 className="font-display text-2xl font-extrabold">Settings</h2><p className="mt-1 text-sm text-sage">Profile, workspace, notifications and application preferences.</p></div>
      <div className="grid gap-5 xl:grid-cols-2">
        <Card title="User Profile" sub="Account information">
          <div className="flex items-center gap-4 pb-4">
            <span className="grid h-14 w-14 place-items-center rounded-2xl bg-gradient-to-br from-accent to-teal-soft font-display text-lg font-extrabold text-deep">AR</span>
            <div><p className="font-display font-bold">A. Rahman</p><p className="text-xs text-sage">FinOps Engineer · Workspace Admin</p></div>
          </div>
          <div className="space-y-3">
            {[['Full name', 'A. Rahman'], ['Work email', 'a.rahman@company.com'], ['Workspace', 'Acme Cloud — Production']].map(([l, v]) => (
              <label key={l} className="block"><span className="mb-1 block text-[11px] font-semibold uppercase tracking-wider text-sage">{l}</span><input defaultValue={v} className="w-full rounded-xl border border-mint/20 bg-deep/60 px-3 py-2.5 text-sm outline-none focus:border-mint/50" /></label>
            ))}
          </div>
          <button onClick={() => notify('Profile changes saved (demo).')} className="mt-5 rounded-xl bg-gradient-to-r from-accent to-teal-soft px-4 py-2.5 text-sm font-bold text-deep">Save changes</button>
        </Card>
        <Card title="Notifications & Preferences" sub="Alerts, theme and detection">
          <Toggle on={emailAlerts} setOn={setEmailAlerts} label="Email alerts" desc="Receive anomaly and ingestion alerts by email" />
          <Toggle on={anomalyAlerts} setOn={setAnomalyAlerts} label="Anomaly alerts" desc="Notify when IQR detection flags unusual spending" />
          <Toggle on={weeklyDigest} setOn={setWeeklyDigest} label="Weekly cost digest" desc="A short spending summary every Monday" />
          <div className="py-4">
            <div className="flex justify-between text-sm"><span className="font-semibold">Anomaly sensitivity (IQR × {sensitivity.toFixed(1)})</span><span className="text-mint">{sensitivity === 1.5 ? 'Balanced' : sensitivity < 1.5 ? 'Sensitive' : 'Strict'}</span></div>
            <input type="range" min={1} max={3} step={0.25} value={sensitivity} onChange={e => setSensitivity(Number(e.target.value))} className="mt-3 w-full accent-[#5C2E4D]" />
            <p className="text-xs text-sage">Lower = more alerts. Passed to the Python detection engine.</p>
          </div>
          <div className="flex items-center justify-between border-t border-[#8C7B74]/15 pt-4 text-sm"><span className="font-semibold">Theme</span><span className="rounded-full border border-mint/25 px-3 py-1 text-xs text-mint">Ivory · Plum & Champagne Gold</span></div>
        </Card>
      </div>
      <Card title="Application" sub="FinOpsFlow build information">
        <div className="grid gap-3 text-sm sm:grid-cols-3">
          <div className="rounded-xl bg-[#5C2E4D]/5 p-4"><p className="text-sage">Version</p><b>1.0.0 — demo build</b></div>
          <div className="rounded-xl bg-[#5C2E4D]/5 p-4"><p className="text-sage">Data engine</p><b>Python · Pandas · PyArrow · DuckDB</b></div>
          <div className="rounded-xl bg-[#5C2E4D]/5 p-4"><p className="text-sage">Format</p><b>FOCUS billing specification</b></div>
        </div>
      </Card>
    </div>
  );
}

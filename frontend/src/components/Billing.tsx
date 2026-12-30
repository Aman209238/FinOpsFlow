import { useRef, useState, type DragEvent } from 'react';
import { UploadCloud, FileUp, Archive, ArchiveRestore, Trash2, Scale, Eye, EyeOff, Layers, ShieldCheck, CheckCircle2 } from 'lucide-react';
import { computeTotals, parseBillingFile, type BillingDataset } from '../lib/datasets';
import { fmt } from '../data/sample';

interface Props {
  notify: (m: string) => void;
  datasets: BillingDataset[];
  activeId: string;
  compareIds: string[];
  onAddDataset: (ds: BillingDataset) => void;
  onSetActive: (id: string) => void;
  onToggleArchive: (id: string) => void;
  onRemoveDataset: (id: string) => void;
  onToggleCompare: (id: string) => void;
  onToggleFile: (dsId: string, fileName: string) => void;
  onRemoveFile: (dsId: string, fileName: string) => void;
}

export default function BillingPage({ notify, datasets, activeId, compareIds, onAddDataset, onSetActive, onToggleArchive, onRemoveDataset, onToggleCompare, onToggleFile, onRemoveFile }: Props) {
  const [drag, setDrag] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const existingNames = new Set(datasets.flatMap(d => d.files.map(f => f.name)));

  const addFiles = async (incoming: FileList | File[]) => {
    const arr = Array.from(incoming).filter(f => /\.csv$/i.test(f.name));
    if (!arr.length) { notify('Only .csv billing files are supported.'); return; }
    const fresh = arr.filter(f => !existingNames.has(f.name));
    const dup = arr.length - fresh.length;
    if (!fresh.length) { notify('Those file(s) are already stored — they were not added again. Use a dataset card to include/exclude or remove them.'); return; }

    const parsed = await Promise.all(fresh.map(async f => {
      const text = await f.text();
      const { file, costColumn } = parseBillingFile(f.name, text);
      return { file: { ...file, size: `${(f.size / 1024 / 1024).toFixed(2)} MB`, included: true }, costColumn };
    }));

    const label = parsed.length === 1 ? parsed[0].file.name : `${parsed[0].file.name} +${parsed.length - 1} more`;
    onAddDataset({
      id: `upload-${Date.now()}`, label, source: 'upload', archived: false,
      costColumn: parsed.find(p => p.costColumn)?.costColumn ?? null,
      createdAt: new Date().toLocaleString(),
      files: parsed.map(p => p.file),
    });
    const withCost = parsed.filter(p => p.file.total !== null).length;
    notify(`New separate dataset created and set active — calculating only from ${parsed.length} new file(s) (${withCost} with a cost column${parsed[0].costColumn ? `: ${parsed[0].costColumn}` : ''}). Old files are kept, not combined.${dup ? ` ${dup} duplicate(s) skipped.` : ''}`);
  };

  const onDrop = (e: DragEvent) => { e.preventDefault(); setDrag(false); void addFiles(e.dataTransfer.files); };
  const compare = compareIds.map(id => datasets.find(d => d.id === id)).filter(Boolean) as BillingDataset[];

  return (
    <div className="space-y-5">
      <div>
        <h2 className="font-display text-2xl font-extrabold">Billing Data</h2>
        <p className="mt-1 max-w-3xl text-sm leading-relaxed text-sage">
          Each upload becomes its <b className="text-mint">own dataset</b>. Only the <b>active</b> dataset is calculated —
          old files stay stored below (archive or exclude them) but are <b>never combined</b> with a new file. Tick any two datasets to compare them.
        </p>
      </div>

      <div onDragOver={e => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={onDrop}
        className={`rounded-3xl border-2 border-dashed p-10 text-center transition ${drag ? 'border-mint bg-accent/10' : 'border-mint/25 bg-card/50'}`}>
        <UploadCloud size={40} className="mx-auto text-mint" />
        <p className="mt-3 font-display font-bold">Upload a new file to start a fresh calculation</p>
        <p className="mx-auto mt-1 max-w-xl text-sm text-sage">AWS CUR or Azure usage CSV · needs a cost column (BilledCost / EffectiveCost / Cost…) and ideally Provider, Service and Date columns · multiple files = one new dataset · duplicates skipped</p>
        <button onClick={() => inputRef.current?.click()} className="mt-5 inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-accent to-teal-soft px-5 py-2.5 text-sm font-bold text-deep"><FileUp size={16} />Browse files</button>
        <input ref={inputRef} type="file" accept=".csv" multiple className="hidden" onChange={e => { if (e.target.files) void addFiles(e.target.files); e.target.value = ''; }} />
      </div>

      {/* Dataset cards */}
      <div className="grid gap-4 xl:grid-cols-2">
        {datasets.map(ds => {
          const t = computeTotals(ds);
          const isActive = ds.id === activeId;
          const inCompare = compareIds.includes(ds.id);
          return (
            <section key={ds.id} className={`glass card-hover rounded-2xl p-5 animate-fadeUp ${ds.archived ? 'opacity-60' : ''} ${isActive ? 'ring-1 ring-mint/50' : ''}`}>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <Layers size={15} className="text-mint" />
                    <h3 className="truncate font-display text-sm font-bold">{ds.label}</h3>
                    {isActive && <span className="rounded-full bg-mint/15 px-2 py-0.5 text-[10px] font-bold text-mint">ACTIVE — calculating</span>}
                    {ds.archived && <span className="rounded-full bg-yellow-400/10 px-2 py-0.5 text-[10px] font-bold text-amber-700">ARCHIVED — stored only</span>}
                    {ds.source === 'sample' && <span className="rounded-full border border-yellow-400/25 px-2 py-0.5 text-[10px] font-bold text-amber-700">Sample</span>}
                  </div>
                  <p className="mt-1 text-xs text-sage">{ds.files.length} file(s) stored · {t.files} included · {t.records.toLocaleString()} included records · {ds.createdAt}</p>
                </div>
                <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-mint/20 px-3 py-1.5 text-xs font-semibold text-sage hover:text-offwhite">
                  <input type="checkbox" checked={inCompare} onChange={() => onToggleCompare(ds.id)} className="accent-[#5C2E4D]" />
                  <Scale size={13} className="text-mint" /> Compare
                </label>
              </div>

              <div className="mt-4 grid grid-cols-3 gap-3 text-center">
                <div className="rounded-xl bg-[#5C2E4D]/5 p-3"><p className="font-display text-base font-extrabold">{fmt(t.total)}</p><p className="text-[10px] uppercase tracking-wider text-sage">Total (included)</p></div>
                <div className="rounded-xl bg-[#5C2E4D]/5 p-3"><p className="font-display text-base font-extrabold text-mint">{fmt(t.aws)}</p><p className="text-[10px] uppercase tracking-wider text-sage">AWS</p></div>
                <div className="rounded-xl bg-[#5C2E4D]/5 p-3"><p className="font-display text-base font-extrabold text-teal-soft">{fmt(t.azure)}</p><p className="text-[10px] uppercase tracking-wider text-sage">Azure</p></div>
              </div>

              <div className="mt-3 space-y-1.5">
                {ds.files.map(f => (
                  <div key={f.name} className={`flex flex-wrap items-center gap-2 rounded-xl border border-[#8C7B74]/15 bg-[#5C2E4D]/5 px-3 py-2 text-xs ${f.included ? '' : 'opacity-50'}`}>
                    <span className="min-w-0 flex-1 truncate font-medium" title={f.name}>{f.name}</span>
                    <span className="text-sage">{f.records.toLocaleString()} rec</span>
                    <span className="font-semibold">{f.total === null ? 'no cost col.' : fmt(f.total)}</span>
                    <button onClick={() => onToggleFile(ds.id, f.name)} title={f.included ? 'Exclude from calculation (file stays stored)' : 'Include in calculation'} className="inline-flex items-center gap-1 rounded-lg border border-mint/20 px-2 py-1 font-semibold text-mint hover:bg-accent/10">
                      {f.included ? <><Eye size={12} />Included</> : <><EyeOff size={12} />Excluded</>}
                    </button>
                    <button onClick={() => onRemoveFile(ds.id, f.name)} title="Remove this file from the dataset" className="rounded-lg border border-red-400/20 px-2 py-1 text-red-600 hover:bg-red-400/10"><Trash2 size={12} /></button>
                  </div>
                ))}
                {ds.files.length === 0 && <p className="text-xs text-sage">No files — this dataset calculates $0.</p>}
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                {!isActive && !ds.archived && <button onClick={() => onSetActive(ds.id)} className="rounded-xl bg-gradient-to-r from-accent to-teal-soft px-3.5 py-2 text-xs font-bold text-deep">Calculate with this only</button>}
                {isActive && <span className="inline-flex items-center gap-1.5 px-1 py-2 text-xs font-semibold text-mint"><CheckCircle2 size={14} />Currently calculating</span>}
                <button onClick={() => onToggleArchive(ds.id)} className="inline-flex items-center gap-1.5 rounded-xl border border-mint/20 px-3 py-2 text-xs font-semibold text-sage hover:text-offwhite">
                  {ds.archived ? <><ArchiveRestore size={13} />Unarchive</> : <><Archive size={13} />Archive (keep, stop calculating)</>}
                </button>
                <button onClick={() => onRemoveDataset(ds.id)} className="ml-auto inline-flex items-center gap-1.5 rounded-xl border border-red-400/25 px-3 py-2 text-xs font-semibold text-red-600 hover:bg-red-400/10"><Trash2 size={13} />Delete dataset</button>
              </div>
            </section>
          );
        })}
      </div>

      {/* Comparison */}
      <section className="glass rounded-2xl p-5 animate-fadeUp">
        <div className="mb-1 flex items-center gap-2"><Scale size={17} className="text-mint" /><h3 className="font-display font-bold">Dataset Comparison</h3></div>
        <p className="mb-4 text-xs text-sage">Tick “Compare” on any two datasets above. {compare.length < 2 ? `Select ${2 - compare.length} more to compare.` : 'Difference is the second dataset minus the first.'}</p>
        {compare.length === 2 && (() => {
          const [a, b] = compare.map(d => computeTotals(d));
          const rows: [string, number, number, boolean][] = [
            ['Total spending', a.total, b.total, true],
            ['AWS spending', a.aws, b.aws, true],
            ['Azure spending', a.azure, b.azure, true],
            ['Records included', a.records, b.records, false],
            ['Files included', a.files, b.files, false],
            ['Avg cost / record', a.records ? a.total / a.records : 0, b.records ? b.total / b.records : 0, true],
          ];
          return (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[720px] text-left text-sm">
                <thead><tr className="border-b border-mint/10 text-[11px] uppercase tracking-wider text-sage"><th className="pb-3 pr-4">Metric</th><th className="pb-3 pr-4">{compare[0].label}</th><th className="pb-3 pr-4">{compare[1].label}</th><th className="pb-3 pr-4">Difference (2nd − 1st)</th><th className="pb-3">Change</th></tr></thead>
                <tbody>{rows.map(([label, va, vb, money]) => {
                  const diff = vb - va;
                  const pct = va ? (diff / Math.abs(va)) * 100 : 0;
                  const f = (n: number) => money ? fmt(n) : Math.round(n).toLocaleString();
                  return (
                    <tr key={label} className="border-b border-[#8C7B74]/15 last:border-0">
                      <td className="py-3 pr-4 font-medium">{label}</td><td className="pr-4">{f(va)}</td><td className="pr-4">{f(vb)}</td>
                      <td className={`pr-4 font-semibold ${diff > 0 ? 'text-orange-600' : diff < 0 ? 'text-mint' : 'text-sage'}`}>{diff > 0 ? '+' : ''}{f(diff)}</td>
                      <td className={diff > 0 ? 'font-semibold text-orange-600' : diff < 0 ? 'font-semibold text-mint' : 'text-sage'}>{va ? `${pct > 0 ? '+' : ''}${pct.toFixed(1)}%` : '—'}</td>
                    </tr>
                  );
                })}</tbody>
              </table>
            </div>
          );
        })()}
        <p className="mt-4 flex items-center gap-2 text-xs text-sage"><ShieldCheck size={14} className="text-mint" />Datasets are stored in this browser (localStorage) — old files remain listed above until you delete a dataset or remove a file. Backend/DuckDB persistence comes with the Python engine.</p>
      </section>
    </div>
  );
}

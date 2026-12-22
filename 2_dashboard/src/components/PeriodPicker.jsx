import { addDays, dayKey } from '../lib/format';

export const PRESETS = [
  { key: 'today', label: 'Hari ini', days: 1 },
  { key: '7d', label: '7 hari', days: 7 },
  { key: '30d', label: '30 hari', days: 30 },
];

export function presetRange(key) {
  const today = dayKey(Date.now());
  const p = PRESETS.find((x) => x.key === key) || PRESETS[1];
  return { preset: p.key, from: addDays(today, -(p.days - 1)), to: today };
}

// Pemilih periode: tombol cepat + tanggal bebas. value = { preset, from, to } (yyyy-mm-dd)
export default function PeriodPicker({ value, onChange }) {
  const today = dayKey(Date.now());
  return (
    <div className="period">
      <div className="seg light" role="group" aria-label="Periode">
        {PRESETS.map((p) => (
          <button
            key={p.key}
            className={value.preset === p.key ? 'on' : ''}
            onClick={() => onChange(presetRange(p.key))}
          >
            {p.label}
          </button>
        ))}
      </div>
      <label className="date-field">
        <span>Dari</span>
        <input
          type="date" value={value.from} max={value.to}
          onChange={(e) => e.target.value && onChange({ preset: 'custom', from: e.target.value, to: value.to })}
        />
      </label>
      <label className="date-field">
        <span>Sampai</span>
        <input
          type="date" value={value.to} min={value.from} max={today}
          onChange={(e) => e.target.value && onChange({ preset: 'custom', from: value.from, to: e.target.value })}
        />
      </label>
    </div>
  );
}

import { useLayoutEffect, useRef, useState } from 'react';

/*
  Grafik SVG ringan tanpa library tambahan.
  - ColumnChart: kolom vertikal, bisa bertumpuk (stacked), tooltip per kolom saat hover/fokus.
  - BarList: batang horizontal dengan label nilai langsung di ujung batang.
  Aturan tampilan: batang tipis, ujung data membulat 4px, celah 2px antar segmen,
  garis bantu tipis, teks memakai warna teks (bukan warna seri).
*/

function useWidth() {
  const ref = useRef(null);
  const [w, setW] = useState(600);
  useLayoutEffect(() => {
    if (!ref.current) return undefined;
    const ro = new ResizeObserver(([entry]) => setW(Math.max(240, entry.contentRect.width)));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w];
}

// Skala sumbu-y bilangan bulat (jumlah peringatan tidak pernah pecahan)
function niceScale(v) {
  const raw = Math.max(1, v) / 4;
  const p = 10 ** Math.floor(Math.log10(raw));
  const n = raw / p;
  const step = Math.max(1, (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * p);
  const max = step * Math.max(1, Math.ceil(v / step));
  const ticks = [];
  for (let t = 0; t <= max + 1e-9; t += step) ticks.push(t);
  return { max, ticks };
}

// Path kotak dengan sudut atas membulat (ujung data), alas rata di baseline
function topRounded(x, y, w, h, r) {
  const rr = Math.min(r, w / 2, h);
  if (h <= 0) return '';
  return `M${x},${y + h} V${y + rr} Q${x},${y} ${x + rr},${y} H${x + w - rr} Q${x + w},${y} ${x + w},${y + rr} V${y + h} Z`;
}

export function ColumnChart({ rows, series, height = 220, labelEvery = 1, valueSuffix = '', ariaLabel }) {
  const [ref, width] = useWidth();
  const [hover, setHover] = useState(null);
  const pad = { l: 34, r: 8, t: 10, b: 26 };
  const innerW = width - pad.l - pad.r;
  const innerH = height - pad.t - pad.b;
  const totals = rows.map((r) => series.reduce((a, s) => a + (r.values[s.key] || 0), 0));
  const { max, ticks } = niceScale(Math.max(1, ...totals));
  const band = innerW / Math.max(1, rows.length);
  const barW = Math.max(3, Math.min(28, band * 0.62));
  const y = (v) => pad.t + innerH - (v / max) * innerH;
  const GAP = 2;

  return (
    <div className="chart" ref={ref}>
      <svg width={width} height={height} role="img" aria-label={ariaLabel}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={pad.l} x2={width - pad.r} y1={y(t)} y2={y(t)} className={t === 0 ? 'axis' : 'grid'} />
            <text x={pad.l - 6} y={y(t)} className="tick" textAnchor="end" dominantBaseline="middle">
              {t}
            </text>
          </g>
        ))}
        {rows.map((r, i) => {
          const cx = pad.l + band * i + band / 2;
          let acc = 0;
          const segs = series
            .map((s) => ({ s, v: r.values[s.key] || 0 }))
            .filter((d) => d.v > 0);
          return (
            <g key={r.key}>
              {segs.map((d, j) => {
                const y0 = y(acc);
                acc += d.v;
                const y1 = y(acc);
                const isTop = j === segs.length - 1;
                const h = Math.max(0, y0 - y1 - (j > 0 ? GAP : 0));
                const top = y1;
                return isTop ? (
                  <path key={d.s.key} d={topRounded(cx - barW / 2, top, barW, h, 4)} fill={d.s.color} />
                ) : (
                  <rect key={d.s.key} x={cx - barW / 2} y={top} width={barW} height={h} fill={d.s.color} />
                );
              })}
              {i % labelEvery === 0 && (
                <text x={cx} y={height - 8} className="tick" textAnchor="middle">{r.label}</text>
              )}
              <rect
                x={pad.l + band * i} y={pad.t} width={band} height={innerH} className="hit"
                tabIndex={0}
                onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}
                onFocus={() => setHover(i)} onBlur={() => setHover(null)}
              />
            </g>
          );
        })}
        {hover !== null && (
          <line
            x1={pad.l + band * hover + band / 2} x2={pad.l + band * hover + band / 2}
            y1={pad.t} y2={pad.t + innerH} className="crosshair"
          />
        )}
      </svg>
      {hover !== null && (
        <div
          className="tooltip"
          style={{
            left: Math.min(width - 170, Math.max(0, pad.l + band * hover + band / 2 - 80)),
            top: 4,
          }}
        >
          <strong>{rows[hover].title || rows[hover].label}</strong>
          {series.map((s) => (
            <div key={s.key} className="tt-row">
              <span className="type-dot" style={{ background: s.color }} />
              <span>{s.label}</span>
              <b>{rows[hover].values[s.key] || 0}{valueSuffix}</b>
            </div>
          ))}
          {series.length > 1 && (
            <div className="tt-row total"><span /><span>Total</span><b>{totals[hover]}{valueSuffix}</b></div>
          )}
        </div>
      )}
    </div>
  );
}

export function BarList({ items, valueSuffix = '', emptyText = 'Belum ada data' }) {
  const max = Math.max(1, ...items.map((i) => i.value));
  if (!items.length || items.every((i) => !i.value)) return <p className="muted small">{emptyText}</p>;
  return (
    <ul className="barlist">
      {items.map((it) => (
        <li key={it.key} title={`${it.label}: ${it.value}${valueSuffix}`}>
          <span className="barlist-label">
            {it.color && <span className="type-dot" style={{ background: it.color }} />}
            {it.label}
          </span>
          <span className="barlist-track">
            <span
              className="barlist-fill"
              style={{ width: `${(it.value / max) * 100}%`, background: it.color || 'var(--accent)' }}
            />
          </span>
          <span className="barlist-value">{it.value}{valueSuffix}{it.extra ? <em> {it.extra}</em> : null}</span>
        </li>
      ))}
    </ul>
  );
}

export function Legend({ series }) {
  return (
    <div className="legend">
      {series.map((s) => (
        <span key={s.key}><span className="type-dot" style={{ background: s.color }} />{s.label}</span>
      ))}
    </div>
  );
}

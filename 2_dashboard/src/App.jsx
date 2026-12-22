import { useEffect, useMemo, useState } from 'react';
import { onAuthStateChanged, signOut } from 'firebase/auth';
import { auth, missingConfig } from './firebase';
import { useDataStart, useEventCounts, useEvents, useLive, useTick, useVehicles } from './lib/hooks';
import Login from './components/Login';
import StatsBar from './components/StatsBar';
import FleetList from './components/FleetList';
import MapView from './components/MapView';
import EventFeed from './components/EventFeed';
import LiveView from './components/LiveView';
import FleetManager from './components/FleetManager';
import History from './pages/History';
import Stats from './pages/Stats';

const ROUTES = [
  { key: 'pantau', label: 'Pemantauan' },
  { key: 'riwayat', label: 'Riwayat' },
  { key: 'statistik', label: 'Statistik' },
];

function useRoute() {
  const read = () => {
    const k = window.location.hash.replace('#/', '');
    return ROUTES.some((r) => r.key === k) ? k : 'pantau';
  };
  const [route, setRoute] = useState(read);
  useEffect(() => {
    const on = () => setRoute(read());
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);
  return route;
}

export default function App() {
  const [user, setUser] = useState(undefined);

  useEffect(() => {
    if (!auth) return undefined;
    return onAuthStateChanged(auth, (u) => setUser(u || null));
  }, []);

  if (missingConfig.length) {
    return (
      <div className="center-screen">
        <div className="card narrow">
          <h2>Konfigurasi Firebase belum diisi</h2>
          <p>Salin <code>.env.example</code> menjadi <code>.env</code>, isi nilainya, lalu jalankan ulang <code>npm run dev</code>.</p>
          <p className="muted">Belum terisi: {missingConfig.join(', ')}</p>
        </div>
      </div>
    );
  }
  if (user === undefined) return <div className="center-screen muted">Memuat…</div>;
  if (!user) return <Login />;
  return <Dashboard user={user} />;
}

function Dashboard({ user }) {
  useTick(5000);
  const live = useLive();
  const vehicles = useVehicles();
  const settings = useDataStart();
  const { events, newIds } = useEvents(settings.dataStart);
  const counts = useEventCounts(settings.dataStart);
  const [selected, setSelected] = useState(null);
  const [liveOpen, setLiveOpen] = useState(false);
  const route = useRoute();
  const [manage, setManage] = useState(null); // null | { initial }
  const pendingCount = counts.filter((e) => !e.acknowledged).length;

  // Gabungkan id dari data master & data live supaya armada baru tetap muncul
  const fleet = useMemo(() => {
    const ids = new Set([...Object.keys(vehicles), ...Object.keys(live)]);
    return [...ids].sort().map((id) => ({ id, ...(vehicles[id] || {}), registered: !!vehicles[id], live: live[id] }));
  }, [vehicles, live]);

  const openLive = (id) => {
    setSelected(id);
    setLiveOpen(true);
  };

  return (
    <div className={`app route-${route}`}>
      <header className="topbar">
        <div className="brand">
          <span className="logo" aria-hidden="true"><span /></span>
          <div>
            <div className="title">ADAS Fleet Monitor</div>
            <div className="subtitle">Kantuk pengemudi &amp; jarak aman kendaraan</div>
          </div>
        </div>
        <nav className="nav" aria-label="Halaman">
          {ROUTES.map((r) => (
            <a key={r.key} href={`#/${r.key}`} className={route === r.key ? 'on' : ''} aria-current={route === r.key ? 'page' : undefined}>
              {r.label}
              {r.key === 'pantau' && pendingCount > 0 && <span className="nav-count">{pendingCount}</span>}
            </a>
          ))}
        </nav>
        <div className="topbar-right">
          <span className="user">{user.email}</span>
          <button className="btn ghost" onClick={() => signOut(auth)}>Keluar</button>
        </div>
      </header>

      {route === 'pantau' && (
        <>
          <StatsBar fleet={fleet} events={events} counts={counts} />
          <main className="layout">
            <aside className="panel fleet">
              <FleetList fleet={fleet} selected={selected} onSelect={setSelected} onLive={openLive} onManage={() => setManage({})} />
            </aside>

            <section className="panel center">
              <MapView fleet={fleet} selected={selected} onSelect={setSelected} onLive={openLive} />
              {liveOpen && selected && (
                <LiveView
                  vehicleId={selected}
                  vehicleName={vehicles[selected]?.name || selected}
                  user={user}
                  onClose={() => setLiveOpen(false)}
                />
              )}
            </section>

            <aside className="panel events">
              <EventFeed events={events} newIds={newIds} vehicles={vehicles} selected={selected} user={user} />
            </aside>
          </main>
        </>
      )}
      {manage && <FleetManager fleet={fleet} initial={manage.initial} onClose={() => setManage(null)} />}
      {route === 'riwayat' && <History vehicles={vehicles} user={user} settings={settings} />}
      {route === 'statistik' && <Stats vehicles={vehicles} user={user} settings={settings} />}
    </div>
  );
}

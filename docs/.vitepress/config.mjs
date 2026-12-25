import { defineConfig } from 'vitepress';

const REPO = 'https://github.com/suryadermawan19/adas-fleet-monitoring';

export default defineConfig({
  lang: 'id-ID',
  title: 'Guidebook ADAS',
  description: 'Panduan pemasangan, pengoperasian, dan pengembangan ADAS Fleet Monitoring',
  base: '/adas-fleet-monitoring/', // harus sama dengan nama repo
  lastUpdated: true,
  themeConfig: {
    nav: [
      { text: 'Pemasangan', link: '/pemasangan/kebutuhan', activeMatch: '/pemasangan/' },
      { text: 'Pengoperasian', link: '/pengoperasian/menyalakan', activeMatch: '/pengoperasian/' },
      { text: 'Pengembangan', link: '/pengembangan/mulai', activeMatch: '/pengembangan/' },
    ],
    sidebar: [
      {
        text: '1. Pemasangan dan kode',
        items: [
          { text: 'Kebutuhan dan cara kerja', link: '/pemasangan/kebutuhan' },
          { text: 'Siapkan Firebase', link: '/pemasangan/firebase' },
          { text: 'Pasang dashboard', link: '/pemasangan/dashboard' },
          { text: 'Rangkai perangkat', link: '/pemasangan/wiring' },
          { text: 'Pasang program Jetson', link: '/pemasangan/jetson' },
          { text: 'Memahami kode', link: '/pemasangan/kode' },
        ],
      },
      {
        text: '2. Pengoperasian',
        items: [
          { text: 'Menyalakan dan mematikan', link: '/pengoperasian/menyalakan' },
          { text: 'Arti bunyi dan lampu', link: '/pengoperasian/peringatan' },
          { text: 'Memakai dashboard', link: '/pengoperasian/dashboard' },
          { text: 'Mengatasi masalah', link: '/pengoperasian/masalah' },
        ],
      },
      {
        text: '3. Pengembangan',
        items: [
          { text: 'Mulai mengembangkan', link: '/pengembangan/mulai' },
          { text: 'Mengatur ambang', link: '/pengembangan/ambang' },
          { text: 'Tutorial: peringatan baru', link: '/pengembangan/peringatan-baru' },
          { text: 'Tutorial: kelas objek baru', link: '/pengembangan/kelas-objek' },
          { text: 'Tutorial: data baru di dashboard', link: '/pengembangan/data-dashboard' },
          { text: 'Tutorial: melatih model sendiri', link: '/pengembangan/model-sendiri' },
          { text: 'Mengukur hasil perubahan', link: '/pengembangan/evaluasi' },
          { text: 'Saran fitur berikutnya', link: '/pengembangan/saran' },
        ],
      },
    ],
    socialLinks: [{ icon: 'github', link: REPO }],
    editLink: { pattern: `${REPO}/edit/main/docs/:path`, text: 'Perbaiki halaman ini di GitHub' },
    search: {
      provider: 'local',
      options: {
        translations: {
          button: { buttonText: 'Cari', buttonAriaLabel: 'Cari' },
          modal: {
            displayDetails: 'Tampilkan rincian',
            noResultsText: 'Tidak ada hasil untuk',
            resetButtonTitle: 'Hapus pencarian',
            footer: { selectText: 'pilih', navigateText: 'pindah', closeText: 'tutup' },
          },
        },
      },
    },
    outline: { level: [2, 3], label: 'Di halaman ini' },
    docFooter: { prev: 'Sebelumnya', next: 'Berikutnya' },
    lastUpdated: { text: 'Diperbarui' },
    darkModeSwitchLabel: 'Tema',
    sidebarMenuLabel: 'Menu',
    returnToTopLabel: 'Kembali ke atas',
  },
});

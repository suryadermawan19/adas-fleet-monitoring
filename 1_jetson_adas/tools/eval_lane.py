"""
Evaluasi deteksi jalur (LDW) pada rekaman video jalan (bahan Bab 4).

Memakai detektor yang SAMA dengan sistem (adas/lane.py). Semua frame diproses berurutan
(supaya penghalusan antar-frame sama seperti saat berjalan), lalu 1 frame tiap --interval detik
disimpan beserta keputusan sistem. Hasilnya halaman review_lane.html: kamu memilih kondisi
SEBENARNYA tiap frame, halaman langsung menghitung akurasi & confusion matrix, lalu Ekspor CSV.

Contoh (bisa di Jetson maupun laptop; cukup OpenCV + numpy, tanpa GPU):
  python3 tools/eval_lane.py pagi.mp4 --kondisi pagi --interval 2 --max-frames 60
Hasil: folder eval_lane_<nama_video>/ (buka review_lane.html di Chrome/Edge).
"""
import argparse
import csv
import json
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from adas import lane as L  # noqa: E402

try:
    import config  # noqa: E402
    W, H = config.CAM_WIDTH, config.CAM_HEIGHT
except Exception:  # noqa
    W, H = 640, 480


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--kondisi", default="umum")
    p.add_argument("--interval", type=float, default=2.0)
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--max-frames", type=int, default=60)
    p.add_argument("--out", default=None)
    a = p.parse_args()

    name = os.path.splitext(os.path.basename(a.video))[0]
    out = a.out or "eval_lane_{}".format(name)
    img_dir = os.path.join(out, "frames")
    if not os.path.isdir(img_dir):
        os.makedirs(img_dir)

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit("Video tidak bisa dibuka: " + a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    cap.set(cv2.CAP_PROP_POS_MSEC, a.start * 1000)
    det, logic = L.LaneDetector(), L.LaneDepartureLogic()
    every = max(1, int(round(fps / 15.0)))      # proses ~15 frame/detik video, seperti di Jetson
    frames, times = [], []
    idx, next_t = 0, a.start
    while len(frames) < a.max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        t_video = a.start + idx / fps
        idx += 1
        if idx % every:
            continue
        frame = cv2.resize(frame, (W, H))
        t0 = time.time()
        res = det.process(frame, t_video)
        times.append((time.time() - t0) * 1000)
        logic.update(t_video, res, None, False)
        if t_video + 1e-6 >= next_t:
            annot = frame.copy()
            det.draw(annot, res, logic.departing)
            fid = len(frames) + 1
            fname = "f{:03d}.jpg".format(fid)
            cv2.imwrite(os.path.join(img_dir, fname), annot, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
            pred = res["status"]
            frames.append({"id": fid, "file": "frames/" + fname, "t": round(t_video, 1), "pred": pred,
                           "offset": res["offset"], "warn": bool(logic.departing)})
            print("  frame {:3d} @ {:6.1f}s | {} {}".format(fid, t_video, L.STATUS_TEXT[pred],
                                                          "" if res["offset"] is None else "{:+.2f}".format(res["offset"])))
            next_t += a.interval
    cap.release()
    if not frames:
        raise SystemExit("Tidak ada frame yang terbaca.")

    with open(os.path.join(out, "prediksi_jalur.csv"), "w") as f:
        w = csv.writer(f)
        w.writerow(["frame", "waktu_detik", "kondisi", "prediksi", "offset", "peringatan_aktif"])
        for fr in frames:
            w.writerow([fr["id"], fr["t"], a.kondisi, fr["pred"], fr["offset"], int(fr["warn"])])
    meta = {"video": os.path.basename(a.video), "kondisi": a.kondisi, "jumlah_frame": len(frames),
            "ms_per_frame_rata2": round(sum(times) / len(times), 2) if times else None}
    with open(os.path.join(out, "review_lane.html"), "w", encoding="utf-8") as f:
        f.write(REVIEW_HTML.replace("/*__DATA__*/null", json.dumps({"meta": meta, "frames": frames})))
    print("\nSelesai: {} frame. Waktu proses deteksi jalur rata-rata {} ms/frame.".format(len(frames), meta["ms_per_frame_rata2"]))
    print("Buka {}/review_lane.html di Chrome/Edge, pilih kondisi sebenarnya tiap frame, lalu Ekspor CSV.".format(out))


REVIEW_HTML = r"""<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Review deteksi jalur</title>
<style>
body{margin:0;font-family:Segoe UI,system-ui,sans-serif;background:#eef1f4;color:#17212b}
header{background:#18222d;color:#fff;padding:14px 20px;position:sticky;top:0;z-index:5;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header h1{font-size:18px;margin:0}header .m{color:#b8c5d1;font-size:13px}
button{font:inherit;border:1px solid #c9d2db;background:#fff;border-radius:8px;padding:6px 12px;cursor:pointer}
button.on{background:#17212b;color:#fff;border-color:#17212b}
main{max-width:1200px;margin:0 auto;padding:16px;display:grid;grid-template-columns:1fr 340px;gap:16px}
.list{display:flex;flex-direction:column;gap:12px}
.fr{background:#fff;border:1px solid #dce2e8;border-radius:12px;padding:10px;display:grid;grid-template-columns:320px 1fr;gap:12px}
.fr img{width:320px;border-radius:8px;display:block}
.fr .opts{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.fr.done{border-color:#0b7a69}.fr.wrong{border-color:#c2410c}
aside{position:sticky;top:70px;align-self:start;background:#fff;border:1px solid #dce2e8;border-radius:12px;padding:14px}
table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #dce2e8;padding:4px 6px;text-align:center}
.big{font-size:28px;font-weight:700}
@media(max-width:900px){main{grid-template-columns:1fr}.fr{grid-template-columns:1fr}.fr img{width:100%}}
</style></head><body>
<header><h1>Review deteksi jalur</h1><span class="m" id="meta"></span><button id="exp">Ekspor CSV</button></header>
<main><div class="list" id="list"></div><aside id="sum"></aside></main>
<script>
const D=/*__DATA__*/null;
const K=['OK','LEFT','RIGHT','NO_LANE'], T={OK:'Di jalur',LEFT:'Keluar kiri',RIGHT:'Keluar kanan',NO_LANE:'Tidak ada marka'};
const key='lane_'+D.meta.video; let ans={}; try{ans=JSON.parse(localStorage.getItem(key)||'{}')}catch(e){}
document.getElementById('meta').textContent=D.meta.video+', kondisi '+D.meta.kondisi+', '+D.frames.length+' frame, '+D.meta.ms_per_frame_rata2+' ms/frame';
function render(){
 const L=document.getElementById('list'); L.innerHTML='';
 D.frames.forEach(f=>{const a=ans[f.id];const d=document.createElement('div');d.className='fr'+(a?(a===f.pred?' done':' wrong'):'');
  d.innerHTML='<img src="'+f.file+'"><div><b>Frame '+f.id+'</b> ('+f.t+' dtk)<br>Sistem: <b>'+T[f.pred]+'</b>'+(f.offset!==null?' ('+(f.offset*100).toFixed(0)+'%)':'')+(f.warn?', peringatan aktif':'')+'<div>Sebenarnya:</div><div class="opts"></div></div>';
  const o=d.querySelector('.opts');K.forEach(k=>{const b=document.createElement('button');b.textContent=T[k];if(a===k)b.className='on';b.onclick=()=>{ans[f.id]=k;save();render()};o.appendChild(b)});
  L.appendChild(d)});
 summary()}
function save(){try{localStorage.setItem(key,JSON.stringify(ans))}catch(e){}}
function summary(){
 const M={};K.forEach(a=>{M[a]={};K.forEach(p=>M[a][p]=0)});let n=0,ok=0;
 D.frames.forEach(f=>{const a=ans[f.id];if(!a)return;n++;M[a][f.pred]++;if(a===f.pred)ok++});
 let h='<div class="big">'+(n?(ok/n*100).toFixed(1)+'%':'–')+'</div>akurasi status jalur ('+n+' dari '+D.frames.length+' frame dinilai)<h3>Confusion matrix</h3><table><tr><th>Sebenarnya \\ Sistem</th>'+K.map(k=>'<th>'+T[k]+'</th>').join('')+'</tr>';
 K.forEach(a=>{h+='<tr><th>'+T[a]+'</th>'+K.map(p=>'<td'+(a===p?' style="background:#e3f3f0;font-weight:700"':'')+'>'+M[a][p]+'</td>').join('')+'</tr>'});
 h+='</table>';
 // biner: keluar jalur (LEFT/RIGHT) vs tidak
 let tp=0,fp=0,fn=0,tn=0;D.frames.forEach(f=>{const a=ans[f.id];if(!a)return;const ra=a==='LEFT'||a==='RIGHT',rp=f.pred==='LEFT'||f.pred==='RIGHT';if(ra&&rp)tp++;else if(!ra&&rp)fp++;else if(ra&&!rp)fn++;else tn++});
 const pr=tp+fp?tp/(tp+fp):0,rc=tp+fn?tp/(tp+fn):0,f1=pr+rc?2*pr*rc/(pr+rc):0;
 h+='<h3>Keluar jalur (biner)</h3>TP '+tp+', FP '+fp+', FN '+fn+', TN '+tn+'<br>Precision '+(pr*100).toFixed(1)+'%, Recall '+(rc*100).toFixed(1)+'%, F1 '+(f1*100).toFixed(1)+'%';
 document.getElementById('sum').innerHTML=h}
document.getElementById('exp').onclick=()=>{
 const rows=[['video','kondisi','frame','waktu_detik','prediksi','sebenarnya','benar','offset']];
 D.frames.forEach(f=>rows.push([D.meta.video,D.meta.kondisi,f.id,f.t,f.pred,ans[f.id]||'',ans[f.id]?(ans[f.id]===f.pred?1:0):'',f.offset===null?'':f.offset]));
 const blob=new Blob(['﻿'+rows.map(r=>r.join(',')).join('\n')],{type:'text/csv'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='review_lane_'+D.meta.kondisi+'.csv';a.click()};
render();
</script></body></html>"""

if __name__ == "__main__":
    main()

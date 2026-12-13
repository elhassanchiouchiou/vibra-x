import csv, struct, time, threading, json, io
from collections import deque
from functools import reduce
from operator import xor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime
import serial
import numpy as np
PORT='COM8'
BAUD=115200
lock=threading.Lock()
points=deque(maxlen=8192)
history=deque(maxlen=600)
alarms=deque(maxlen=100)
last_status=None
state={'received':0,'lost':0,'invalid':0,'error':'','last':0}
filename='vibra_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.csv'
header=['time_s','id','x','y','z','rms','peak']
def acquire():
    global last_status
    buf=bytearray(); prev=None; start=time.monotonic()
    try:
        with serial.Serial(PORT,BAUD,timeout=.2) as ser, open(filename,'w',newline='') as f:
            writer=csv.writer(f); writer.writerow(header)
            while True:
                buf.extend(ser.read(ser.in_waiting or 1))
                while True:
                    p=buf.find(b'\xaa\x55')
                    if p<0:
                        buf[:]=buf[-1:] if buf.endswith(b'\xaa') else b''; break
                    del buf[:p]
                    if len(buf)<15: break
                    frame=bytes(buf[:15])
                    if reduce(xor,frame[2:14],0)!=frame[14]:
                        with lock: state['invalid']+=1
                        del buf[0]; continue
                    del buf[:15]
                    sid,x,y,z,rms,peak=struct.unpack('<HhhhHH',frame[2:14])
                    row=[round(time.monotonic()-start,6),sid,x,y,z,rms,peak]
                    with lock:
                        if prev is not None: state['lost']+=(sid-prev-1)%65536
                        prev=sid; points.append(row); state['received']+=1; state['last']=time.monotonic()
                        status='NORMAL' if rms<50 else 'WARNING' if rms<150 else 'DANGER'
                        if status!=last_status:
                            alarms.append([datetime.now().strftime('%H:%M:%S'),status,rms]); last_status=status
                        if not history or row[0]-history[-1][0]>=0.5: history.append([row[0],rms,peak])
                    writer.writerow(row)
                    if sid%20==0: f.flush()
    except Exception as exc:
        with lock: state['error']=str(exc)
HTML=r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>VIBRA-X | PRO monitoring</title><style>
*{box-sizing:border-box}body{margin:0;background:#091321;color:#e5edf7;font:15px system-ui}main{max-width:1200px;margin:auto;padding:28px}header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}h1{color:#45d5f4;font-size:32px;letter-spacing:4px;margin:0}p,small{color:#9badc3}h2{font-size:17px}section{background:#111f31;border:1px solid #26394e;border-radius:15px;padding:20px;margin:14px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}.metric{background:#111f31;border:1px solid #26394e;border-radius:14px;padding:20px}.number{font-size:30px;font-weight:700;margin-top:8px}canvas{width:100%;height:300px;display:block}a{color:#45d5f4}#connection{font-weight:bold}.legend{display:flex;gap:20px;flex-wrap:wrap}.x{color:#45d5f4}.y{color:#42e5a2}.z{color:#c59aff}footer{color:#9badc3;font-size:12px}button{background:#17344b;color:#e5edf7;border:1px solid #35516b;border-radius:8px;padding:10px;cursor:pointer}</style><main><header><div><h1>VIBRA-X</h1><p>FPGA · Industrial condition monitoring / PRO</p></div><div id="connection">Connecting…</div></header><div class="grid"><div class="metric"><small>VIBRATION RMS · mg</small><div class="number" id="rms">—</div></div><div class="metric"><small>PEAK · mg</small><div class="number" id="peak">—</div></div><div class="metric"><small>CONDITION</small><div class="number" id="condition">—</div></div><div class="metric"><small>FRAMES RECEIVED</small><div class="number" id="received">0</div></div></div><section><h2>Live acceleration waveform</h2><div class="legend"><span class="x">● X</span><span class="y">● Y</span><span class="z">● Z</span><small>mg · sample index</small></div><canvas id="chart"></canvas></section><div class="grid"><div class="metric"><small>RECEIVED RATE · samples/s</small><div class="number" id="rate">—</div></div><div class="metric"><small>DOMINANT FREQUENCY · Hz (estimated)</small><div class="number" id="freq">—</div></div><div class="metric"><small>CREST FACTOR · Peak/RMS</small><div class="number" id="crest">—</div></div></div><section><h2>Frequency spectrum · 1024 samples / Hann window</h2><p id="fft-note">Waiting for contiguous samples and rate estimate…</p><canvas id="fft"></canvas></section><section><h2>RMS and peak history</h2><canvas id="history"></canvas></section><section><h2>Condition transitions</h2><table style="width:100%;text-align:left"><thead><tr><th>Time</th><th>Condition</th><th>RMS (mg)</th></tr></thead><tbody id="alarms"></tbody></table></section><section><h2>Transmission diagnostics</h2><div class="grid"><div>Missing frames <b id="lost">0</b></div><div>Invalid checksums <b id="invalid">0</b></div><div>Interface <b>COM8 / 115200</b></div><div><a href="/csv" download>Export recent samples CSV</a></div></div><p id="error"></p></section><footer>ADXL362 · Artix-7 · Live hardware data. Experimental RMS thresholds: 50 / 150 mg. Not a certified machine diagnostic system. Complete session CSV is recorded locally.</footer></main><script>
const el=id=>document.getElementById(id);function draw(rows){const c=el('chart'),d=devicePixelRatio||1,w=c.clientWidth,h=c.clientHeight;c.width=w*d;c.height=h*d;const g=c.getContext('2d');g.scale(d,d);const a=55,b=w-12,t=15,v=h-25;let max=20;for(const r of rows)for(let j=2;j<=4;j++)max=Math.max(max,Math.abs(r[j]));max=Math.ceil(max/20)*20;g.font='11px system-ui';for(let i=0;i<=4;i++){let y=t+(v-t)*i/4;g.strokeStyle='#26394e';g.beginPath();g.moveTo(a,y);g.lineTo(b,y);g.stroke();g.fillStyle='#9badc3';g.fillText(Math.round(max*(1-i/2)),4,y+4)}['#45d5f4','#42e5a2','#c59aff'].forEach((color,j)=>{g.strokeStyle=color;g.lineWidth=1.3;g.beginPath();rows.forEach((r,i)=>{let x=a+(b-a)*i/Math.max(1,rows.length-1),y=t+(v-t)*(1-r[j+2]/max)/2;i?g.lineTo(x,y):g.moveTo(x,y)});g.stroke()});g.fillStyle='#9badc3';g.fillText('Recent samples',a,h-5)}function plot(id,series,maxX,maxY,xLabel){const c=el(id),d=devicePixelRatio||1,w=c.clientWidth,h=c.clientHeight;c.width=w*d;c.height=h*d;const g=c.getContext('2d');g.scale(d,d);const a=48,b=w-15,t=12,v=h-35;maxX=Math.max(maxX,0.001);maxY=Math.max(maxY,1);g.font='11px system-ui';for(let i=0;i<=4;i++){let y=t+(v-t)*i/4;g.strokeStyle='#26394e';g.beginPath();g.moveTo(a,y);g.lineTo(b,y);g.stroke();g.fillStyle='#9badc3';g.fillText((maxY*(1-i/4)).toFixed(1),2,y+4);g.fillText((maxX*i/4).toFixed(1),a+(b-a)*i/4-8,h-18)}g.fillText(xLabel,a,h-3);for(const [color,arr] of series){g.strokeStyle=color;g.lineWidth=1.5;g.beginPath();arr.forEach(([x,y],i)=>{const px=a+(b-a)*x/maxX,py=v-(v-t)*y/maxY;i?g.lineTo(px,py):g.moveTo(px,py)});g.stroke()}}
function pro(s){el('rate').textContent=s.live&&s.rate?s.rate.toFixed(1):'—';el('freq').textContent=s.live&&s.freq!==null?s.freq.toFixed(2):'—';el('fft-note').textContent=s.note;const last=s.points.at(-1);el('crest').textContent=s.live&&last&&last[5]>0?(last[6]/last[5]).toFixed(2):'—';const sp=s.spectrum;plot('fft',[['#45d5f4',sp]],sp.length?sp.at(-1)[0]:100,Math.max(1,...sp.map(r=>r[1])),'Frequency (Hz) · estimated');const hh=s.history,base=hh.length?hh[0][0]:0;plot('history',[['#45d5f4',hh.map(r=>[r[0]-base,r[1]])],['#c59aff',hh.map(r=>[r[0]-base,r[2]])]],hh.length?hh.at(-1)[0]-base:1,Math.max(1,...hh.map(r=>r[2])),'Elapsed window (s) · cyan RMS / violet peak');el('alarms').replaceChildren(...s.alarms.slice().reverse().map(r=>{const tr=document.createElement('tr');for(const v of r){const td=document.createElement('td');td.textContent=v;tr.append(td)}return tr}));}
async function update(){try{const r=await fetch('/data',{cache:'no-store'});const s=await r.json();el('connection').textContent=s.live?'● LIVE · FPGA':'● DISCONNECTED';el('connection').style.color=s.live?'#42e5a2':'#fb7185';for(const k of ['received','lost','invalid','error'])el(k).textContent=s[k];const last=s.points.at(-1);if(last){el('rms').textContent=last[5];el('peak').textContent=last[6];let n=last[5];el('condition').textContent=s.live?(n<50?'NORMAL':n<150?'WARNING':'DANGER'):'STALE';el('condition').style.color=!s.live?'#9badc3':n<50?'#42e5a2':n<150?'#facc15':'#fb7185'}draw(s.points);pro(s)}catch(e){el('connection').textContent='● SERVER OFFLINE';el('condition').textContent='STALE'}finally{setTimeout(update,500)}}update();</script></html>'''
def analysis(rows, live):
    out={'rate':None,'freq':None,'spectrum':[],'note':'Waiting for at least 10 seconds of received data.'}
    if not live: out['note']='Disconnected — spectrum unavailable.'; return out
    if len(rows)<1024: return out
    recent=rows[-4096:]
    dt=recent[-1][0]-recent[0][0]
    if dt<9: return out
    rate=(len(recent)-1)/dt
    out['rate']=rate
    block=rows[-1024:]
    if any((b[1]-a[1])%65536!=1 for a,b in zip(recent,recent[1:])):
        out['note']='Sequence gap detected; FFT withheld.'; return out
    if not 360<=rate<=440:
        out['note']='Received rate differs from nominal 400 Hz; FFT withheld.'; return out
    a=np.array([r[2:5] for r in block],dtype=float)
    w=np.hanning(len(a)); a-=a.mean(axis=0)
    amps=2*np.abs(np.fft.rfft(a*w[:,None],axis=0))/w.sum()
    combined=np.sqrt(np.sum(amps**2,axis=1)); f=np.fft.rfftfreq(len(a),1/rate)
    mask=(f>=5)&(f<=100); ids=np.flatnonzero(mask)
    k=ids[np.argmax(combined[ids])]
    out['spectrum']=[[float(x),float(y)] for x,y in zip(f[f<=100],combined[f<=100])]
    if combined[k]>=5: out['freq']=float(f[k])
    out['note']='Exploratory FFT: rate estimated from host arrival times; 5–100 Hz peak search. Sensor sample timing not independently verified.'
    return out

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/data':
            with lock:
                rows=list(points); data={**state,'points':rows[-800:],'history':list(history),'alarms':list(alarms),'live':time.monotonic()-state['last']<2 and not state['error']}
            data.update(analysis(rows,data['live']))
            body=json.dumps(data).encode(); typ='application/json'
        elif self.path=='/csv':
            f=io.StringIO(); w=csv.writer(f); w.writerow(header)
            with lock: w.writerows(points)
            body=f.getvalue().encode(); typ='text/csv'
        elif self.path=='/': body=HTML.encode(); typ='text/html; charset=utf-8'
        else: self.send_error(404); return
        self.send_response(200); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body)
    def log_message(self,*args): pass
if __name__=='__main__':
    threading.Thread(target=acquire,daemon=True).start()
    print('VIBRA-X: http://127.0.0.1:8000'); print('Session CSV:',filename)
    try: ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
    except KeyboardInterrupt: print('\nStopped.')

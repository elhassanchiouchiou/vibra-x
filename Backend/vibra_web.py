import csv, struct, time, threading, json, io
from collections import deque
from functools import reduce
from operator import xor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime
import serial
PORT='COM8'
BAUD=115200
lock=threading.Lock()
points=deque(maxlen=800)
state={'received':0,'lost':0,'invalid':0,'error':'','last':0}
filename='vibra_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.csv'
header=['time_s','id','x','y','z','rms','peak']
def acquire():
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
                    writer.writerow(row)
                    if sid%20==0: f.flush()
    except Exception as exc:
        with lock: state['error']=str(exc)
HTML=r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>VIBRA-X | Live monitoring</title><style>
*{box-sizing:border-box}body{margin:0;background:#091321;color:#e5edf7;font:15px system-ui}main{max-width:1200px;margin:auto;padding:28px}header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}h1{color:#45d5f4;font-size:32px;letter-spacing:4px;margin:0}p,small{color:#9badc3}h2{font-size:17px}section{background:#111f31;border:1px solid #26394e;border-radius:15px;padding:20px;margin:14px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}.metric{background:#111f31;border:1px solid #26394e;border-radius:14px;padding:20px}.number{font-size:30px;font-weight:700;margin-top:8px}canvas{width:100%;height:300px;display:block}a{color:#45d5f4}#connection{font-weight:bold}.legend{display:flex;gap:20px;flex-wrap:wrap}.x{color:#45d5f4}.y{color:#42e5a2}.z{color:#c59aff}footer{color:#9badc3;font-size:12px}button{background:#17344b;color:#e5edf7;border:1px solid #35516b;border-radius:8px;padding:10px;cursor:pointer}</style><main><header><div><h1>VIBRA-X</h1><p>FPGA · Industrial condition monitoring</p></div><div id="connection">Connecting…</div></header><div class="grid"><div class="metric"><small>VIBRATION RMS · mg</small><div class="number" id="rms">—</div></div><div class="metric"><small>PEAK · mg</small><div class="number" id="peak">—</div></div><div class="metric"><small>CONDITION</small><div class="number" id="condition">—</div></div><div class="metric"><small>FRAMES RECEIVED</small><div class="number" id="received">0</div></div></div><section><h2>Live acceleration waveform</h2><div class="legend"><span class="x">● X</span><span class="y">● Y</span><span class="z">● Z</span><small>mg · sample index</small></div><canvas id="chart"></canvas></section><section><h2>Transmission diagnostics</h2><div class="grid"><div>Missing frames <b id="lost">0</b></div><div>Invalid checksums <b id="invalid">0</b></div><div>Interface <b>COM8 / 115200</b></div><div><a href="/csv" download>Export recent samples CSV</a></div></div><p id="error"></p></section><footer>ADXL362 · Artix-7 · Live hardware data. Experimental RMS thresholds: 50 / 150 mg. Not a certified machine diagnostic system. Complete session CSV is recorded locally.</footer></main><script>
const el=id=>document.getElementById(id);function draw(rows){const c=el('chart'),d=devicePixelRatio||1,w=c.clientWidth,h=c.clientHeight;c.width=w*d;c.height=h*d;const g=c.getContext('2d');g.scale(d,d);const a=55,b=w-12,t=15,v=h-25;let max=20;for(const r of rows)for(let j=2;j<=4;j++)max=Math.max(max,Math.abs(r[j]));max=Math.ceil(max/20)*20;g.font='11px system-ui';for(let i=0;i<=4;i++){let y=t+(v-t)*i/4;g.strokeStyle='#26394e';g.beginPath();g.moveTo(a,y);g.lineTo(b,y);g.stroke();g.fillStyle='#9badc3';g.fillText(Math.round(max*(1-i/2)),4,y+4)}['#45d5f4','#42e5a2','#c59aff'].forEach((color,j)=>{g.strokeStyle=color;g.lineWidth=1.3;g.beginPath();rows.forEach((r,i)=>{let x=a+(b-a)*i/Math.max(1,rows.length-1),y=t+(v-t)*(1-r[j+2]/max)/2;i?g.lineTo(x,y):g.moveTo(x,y)});g.stroke()});g.fillStyle='#9badc3';g.fillText('Recent samples',a,h-5)}async function update(){try{const r=await fetch('/data',{cache:'no-store'});const s=await r.json();el('connection').textContent=s.live?'● LIVE · FPGA':'● DISCONNECTED';el('connection').style.color=s.live?'#42e5a2':'#fb7185';for(const k of ['received','lost','invalid','error'])el(k).textContent=s[k];const last=s.points.at(-1);if(last){el('rms').textContent=last[5];el('peak').textContent=last[6];let n=last[5];el('condition').textContent=s.live?(n<50?'NORMAL':n<150?'WARNING':'DANGER'):'STALE';el('condition').style.color=!s.live?'#9badc3':n<50?'#42e5a2':n<150?'#facc15':'#fb7185'}draw(s.points)}catch(e){el('connection').textContent='● SERVER OFFLINE';el('condition').textContent='STALE'}finally{setTimeout(update,200)}}update();</script></html>'''
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/data':
            with lock: data={**state,'points':list(points),'live':time.monotonic()-state['last']<2 and not state['error']}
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

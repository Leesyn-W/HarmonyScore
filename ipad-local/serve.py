from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import secrets,ipaddress,subprocess,sys,tempfile,base64,fcntl,os,time
from pathlib import Path
def addresses():
 for iface in ('en0','en1','en2','en3','en4','en5','en6'):
  v=subprocess.run(['/usr/sbin/ipconfig','getifaddr',iface],capture_output=True,text=True).stdout.strip()
  if v and any(ipaddress.ip_address(v) in ipaddress.ip_network(r) for r in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
   yield v
host='127.0.0.1' if '--test' in sys.argv else next(addresses(),None)
if not host:sys.exit('请连接受信任的家庭 Wi-Fi 后重新启动。')
source=Path(__file__).resolve()
html=source.parent.parent/'和声签-1.1.html' if '--unified' in sys.argv else source.with_name('index.html')
if '--v12' in sys.argv:
    html=source.parent.parent/'和声签-1.2.html'
page=html.read_bytes()
entry='/'+secrets.token_urlsafe(12)
class App(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path!=entry:
   self.send_error(404);return
  self.send_response(200)
  for key,val in [('Content-Type','text/html; charset=utf-8'),('Content-Length',str(len(page))),('Cache-Control','no-store'),('Referrer-Policy','no-referrer'),('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY')]:
   self.send_header(key,val)
  self.end_headers()
  self.wfile.write(page)
 def log_message(self,*args):pass

def qr_image(url):
    from reportlab.graphics.barcode.qrencoder import QRCode,QRErrorCorrectLevel
    from PIL import Image
    from io import BytesIO
    qr=QRCode(4,QRErrorCorrectLevel.M)
    qr.addData(url)
    qr.make()
    n=qr.getModuleCount()
    size=n+8
    img=Image.new('L',(size,size),255)
    for y in range(n):
        for x in range(n):
            if qr.isDark(y,x):
                img.putpixel((x+4,y+4),0)
    buf=BytesIO()
    img.resize((size*20,size*20),0).save(buf,format='PNG')
    return base64.b64encode(buf.getvalue()).decode('ascii')

def show_code(url,folder):
    png=qr_image(url)
    target=Path(folder)/'HarmonyScore.html'
    target.write_text(f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>和声签 · 扫码连接</title>
<style>
body{{margin:0;background:#eff3fb;color:#182650;text-align:center;font:16px system-ui}}
main{{margin:3vh auto;padding:22px;background:white;width:min(90vw,540px);border-radius:18px;box-shadow:0 8px 30px #23305515}}
h1{{font-size:22px;margin:0}}p{{margin:10px 0;color:#475569}}
img{{display:block;margin:auto;width:min(80vw,56vh,492px);image-rendering:pixelated}}
a{{color:#3730a3;font:17px monospace;overflow-wrap:anywhere;user-select:all}}
</style><main><h1>和声签 · 扫码连接</h1>
<p>连接与 Mac 相同的 Wi-Fi，用 iPad 相机扫码。</p>
<img alt="和声签局域网二维码" src="data:image/png;base64,{png}">
<a href="{url}">{url}</a>
<p>也可将上方网址复制到 Safari。请保持终端运行。</p>
<p>重新启动后，请使用新二维码。</p></main></html>''',encoding='utf-8')
    if '--test' not in sys.argv:
        subprocess.run(['/usr/bin/open',str(target)],check=True)
    return target

# Hold the lock for the entire lifetime of the server, including browser launch.
# A second double-click prints the current URL without opening another tab.
name='HarmonyScore-test.lock' if '--test' in sys.argv else 'HarmonyScore-local.lock'
lock_path=Path(tempfile.gettempdir())/name
lock=os.fdopen(os.open(lock_path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600),'r+')
try:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:
    for _ in range(20):
        lock.seek(0)
        active=lock.read().strip()
        if active:break
        time.sleep(.05)
    print('和声签已在运行，请使用原窗口。',active,flush=True)
    sys.exit(0)
lock.truncate(0)
try:
    server=ThreadingHTTPServer((host,8765),App)
except OSError as exc:
    sys.exit('无法启动，请先关闭占用 8765 端口的旧服务。'+str(exc))
url=f'http://{host}:{server.server_port}{entry}'
lock.write(url)
lock.flush()
print(url,flush=True)
with server,tempfile.TemporaryDirectory(prefix='HarmonyScore-') as folder:
    if '--test' not in sys.argv or '--check-qr' in sys.argv:
        try:
            target=show_code(url,folder)
            print(target if '--test' in sys.argv else '请扫描浏览器中的大图二维码。',flush=True)
        except Exception as error:
            print('二维码打开失败，请在 Safari 输入上方完整网址。',error,flush=True)
        print('请保持本窗口打开。结束前在设备上存工程，随后按 Control+C 停止。',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:lock.truncate(0)

import os, subprocess, zipfile
from flask import Flask, request, send_file, render_template_string
from PIL import Image

app = Flask(__name__)
os.makedirs('uploads', exist_ok=True)
os.makedirs('outputs', exist_ok=True)
FFMPEG_BIN = os.path.abspath('bin/ffmpeg') if os.path.exists('bin/ffmpeg') else 'ffmpeg'

HTML = '''
<!DOCTYPE html>
<html lang="ko">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>무료 다중 파일 변환기</title>
<style>
  body { font-family: sans-serif; background: #f1f5f9; display: flex; justify-content: center; padding: 40px 20px; margin: 0; }
  .box { background: #fff; padding: 30px; border-radius: 16px; width: 100%; max-width: 500px; box-shadow: 0 4px 15px rgba(0,0,0,0.08); }
  h2 { margin-top: 0; text-align: center; }
  p.desc { text-align: center; color: #64748b; font-size: 0.9rem; }
  input, select, button { width: 100%; padding: 12px; margin: 8px 0; border-radius: 8px; border: 1px solid #cbd5e1; box-sizing: border-box; font-size: 1rem; }
  button { background: #2563eb; color: #fff; border: none; font-weight: bold; cursor: pointer; margin-top: 14px; }
  button:hover { background: #1d4ed8; }
</style></head>
<body><div class="box">
  <h2>무료 다중 파일 변환기 (최대 20개)</h2>
  <p class="desc">지원: PNG, JPG, JPEG, WEBP, MP4, AMV</p>
  <form method="post" enctype="multipart/form-data">
    <label>파일 선택 (최대 20개):</label>
    <input type="file" name="files" multiple required>
    <label>이미지 변환 형식:</label>
    <select name="img_fmt">
      <option value="png">PNG</option>
      <option value="jpg">JPG</option>
      <option value="jpeg">JPEG</option>
      <option value="webp">WEBP</option>
    </select>
    <label>동영상 변환 형식:</label>
    <select name="vid_fmt">
      <option value="amv">AMV</option>
      <option value="mp4">MP4</option>
    </select>
    <button type="submit">변환 및 다운로드</button>
  </form>
</div></body></html>
'''

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        for folder in ['uploads', 'outputs']:
            for old in os.listdir(folder):
                os.remove(os.path.join(folder, old))

        files = request.files.getlist('files')[:20]
        img_fmt = request.form.get('img_fmt', 'png')
        vid_fmt = request.form.get('vid_fmt', 'amv')
        out_paths = []

        for f in files:
            if not f.filename:
                continue
            in_path = os.path.join('uploads', f.filename)
            f.save(in_path)
            base, ext = os.path.splitext(f.filename)
            ext = ext.lower()

            if ext in ['.png', '.jpg', '.jpeg', '.webp']:
                out_path = os.path.join('outputs', f"{base}.{img_fmt}")
                im = Image.open(in_path)
                if img_fmt in ['jpg', 'jpeg'] and im.mode in ('RGBA', 'P'):
                    im = im.convert('RGB')
                im.save(out_path)
                out_paths.append(out_path)
            elif ext in ['.mp4', '.amv']:
                out_path = os.path.join('outputs', f"{base}.{vid_fmt}")
                if vid_fmt == 'amv':
                    cmd = [FFMPEG_BIN, '-y', '-i', in_path, '-c:v', 'amv', '-c:a', 'adpcm_ima_amv', '-r', '16', '-s', '160x120', '-ac', '1', '-ar', '22050', '-block_size', '1378', out_path]
                    res = subprocess.run(cmd)
                    if res.returncode != 0:
                        subprocess.run([FFMPEG_BIN, '-y', '-i', in_path, '-an', '-c:v', 'amv', '-r', '16', '-s', '160x120', out_path])
                else:
                    subprocess.run([FFMPEG_BIN, '-y', '-i', in_path, '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'aac', out_path])
                if os.path.exists(out_path):
                    out_paths.append(out_path)

        if len(out_paths) == 1:
            return send_file(out_paths[0], as_attachment=True)
        elif len(out_paths) > 1:
            zip_path = os.path.join('outputs', 'converted.zip')
            with zipfile.ZipFile(zip_path, 'w') as zf:
                for p in out_paths:
                    zf.write(p, os.path.basename(p))
            return send_file(zip_path, as_attachment=True)

    return render_template_string(HTML)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

#!/usr/bin/env python3
"""
BlueDucky Web GUI - Flask Application
Drop this file in your BlueDucky directory and run: sudo python3 app.py
"""

import os
import sys
import subprocess
import threading
import time
import queue
import json
import logging
from flask import Flask, render_template_string, request, jsonify, Response, stream_with_context

app = Flask(__name__)

# Global state
output_queue = queue.Queue()
current_process = None
is_running = False
log_buffer = []

def get_bluetooth_adapters():
    try:
        result = subprocess.run(['hciconfig'], capture_output=True, text=True)
        adapters = []
        for line in result.stdout.splitlines():
            adapter_name = line.strip().split(":", 1)[0]
            if adapter_name.startswith("hci") and adapter_name not in adapters:
                adapters.append(adapter_name)
        return adapters
    except Exception as e:
        return []

def get_payload_files():
    payload_folder = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'payloads/')
    try:
        return sorted(f for f in os.listdir(payload_folder)
                      if os.path.isfile(os.path.join(payload_folder, f)))
    except Exception:
        return []

def push_log(msg, level="INFO"):
    entry = {"time": time.strftime("%H:%M:%S"), "level": level, "msg": msg}
    log_buffer.append(entry)
    if len(log_buffer) > 500:
        log_buffer.pop(0)
    output_queue.put(json.dumps(entry))

def run_blueducky(target, adapter, payload):
    global is_running, current_process
    is_running = True
    push_log(f"Initializing attack on {target} via {adapter}", "NOTICE")
    push_log(f"Payload: {payload}", "INFO")

    script_dir = os.path.dirname(os.path.realpath(__file__))
    cmd = [
        sys.executable, "BlueDucky.py",
        "--target", target,
        "--adapter", adapter,
        "--payload", payload,
    ]

    try:
        current_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=script_dir,
            bufsize=1
        )
        for line in current_process.stdout:
            line = line.rstrip()
            if not line:
                continue
            level = "INFO"
            if "ERROR" in line or "CRITICAL" in line:
                level = "ERROR"
            elif "WARNING" in line:
                level = "WARNING"
            elif "NOTICE" in line or "SUCCESS" in line or "connected" in line.lower():
                level = "NOTICE"
            push_log(line, level)

        current_process.wait()
        if current_process.returncode == 0:
            push_log("Attack completed successfully.", "NOTICE")
        else:
            push_log(f"Process exited with code {current_process.returncode}", "ERROR")
    except Exception as e:
        push_log(f"Exception: {e}", "ERROR")
    finally:
        is_running = False
        current_process = None
        push_log("--- SESSION ENDED ---", "WARNING")

HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>BlueDucky // HID INJECTOR</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Orbitron:wght@400;700;900&display=swap" rel="stylesheet">
<style>
  :root {
    --bg:       #020c06;
    --bg2:      #040f08;
    --panel:    #061209;
    --border:   #0f3a1a;
    --green:    #00ff41;
    --green2:   #00c832;
    --green3:   #007a1e;
    --dim:      #1a4a28;
    --warn:     #ffb300;
    --err:      #ff3030;
    --notice:   #00eaff;
    --text:     #a8ffb8;
    --textdim:  #3d7a50;
    --glow: 0 0 8px #00ff4180, 0 0 24px #00ff4130;
    --glowb: 0 0 8px #00eaff80, 0 0 24px #00eaff30;
  }

  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'Share Tech Mono', monospace;
    min-height: 100vh;
    overflow-x: hidden;
    position: relative;
  }

  /* Scanline overlay */
  body::before {
    content: '';
    position: fixed; inset: 0;
    background: repeating-linear-gradient(
      to bottom,
      transparent 0px,
      transparent 2px,
      rgba(0,0,0,0.18) 2px,
      rgba(0,0,0,0.18) 4px
    );
    pointer-events: none;
    z-index: 9999;
  }

  /* Noise texture */
  body::after {
    content: '';
    position: fixed; inset: 0;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.04'/%3E%3C/svg%3E");
    opacity: 0.4;
    pointer-events: none;
    z-index: 9998;
  }

  /* Grid background */
  .grid-bg {
    position: fixed; inset: 0;
    background-image:
      linear-gradient(rgba(0,255,65,0.03) 1px, transparent 1px),
      linear-gradient(90deg, rgba(0,255,65,0.03) 1px, transparent 1px);
    background-size: 40px 40px;
    pointer-events: none;
    z-index: 0;
  }

  .wrapper {
    position: relative;
    z-index: 1;
    max-width: 1280px;
    margin: 0 auto;
    padding: 0 16px 40px;
  }

  /* ── HEADER ── */
  header {
    border-bottom: 1px solid var(--border);
    padding: 18px 0 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
  }

  .logo {
    font-family: 'Orbitron', sans-serif;
    font-weight: 900;
    font-size: clamp(1.2rem, 3vw, 1.8rem);
    color: var(--green);
    text-shadow: var(--glow);
    letter-spacing: 4px;
    text-transform: uppercase;
  }
  .logo span { color: var(--notice); text-shadow: var(--glowb); }

  .tagline {
    font-size: 0.7rem;
    color: var(--textdim);
    letter-spacing: 2px;
  }

  .status-bar {
    display: flex;
    align-items: center;
    gap: 14px;
    font-size: 0.72rem;
    color: var(--textdim);
  }

  .indicator {
    width: 8px; height: 8px;
    border-radius: 50%;
    background: var(--green3);
    transition: background 0.3s;
  }
  .indicator.active {
    background: var(--green);
    box-shadow: 0 0 6px var(--green), 0 0 12px var(--green);
    animation: pulse 1s infinite;
  }
  @keyframes pulse {
    0%,100% { opacity: 1; } 50% { opacity: 0.4; }
  }

  /* ── MAIN GRID ── */
  .main-grid {
    display: grid;
    grid-template-columns: 380px 1fr;
    gap: 16px;
    margin-top: 20px;
  }
  @media (max-width: 900px) {
    .main-grid { grid-template-columns: 1fr; }
  }

  /* ── PANELS ── */
  .panel {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 2px;
    padding: 20px;
    position: relative;
    overflow: hidden;
  }
  .panel::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--green), transparent);
    opacity: 0.6;
  }

  .panel-title {
    font-family: 'Orbitron', sans-serif;
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: 4px;
    color: var(--green);
    text-transform: uppercase;
    margin-bottom: 20px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .panel-title::before {
    content: '//';
    color: var(--green3);
  }

  /* ── FORM ELEMENTS ── */
  .field { margin-bottom: 16px; }

  label {
    display: block;
    font-size: 0.65rem;
    letter-spacing: 3px;
    color: var(--textdim);
    text-transform: uppercase;
    margin-bottom: 6px;
  }

  input, select {
    width: 100%;
    background: var(--bg2);
    border: 1px solid var(--border);
    color: var(--green);
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.85rem;
    padding: 9px 12px;
    outline: none;
    border-radius: 1px;
    appearance: none;
    -webkit-appearance: none;
    transition: border-color 0.2s, box-shadow 0.2s;
  }
  input:focus, select:focus {
    border-color: var(--green);
    box-shadow: 0 0 0 1px var(--green3), var(--glow);
  }
  input::placeholder { color: var(--dim); }

  select option { background: var(--bg2); }

  /* ── BUTTONS ── */
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    font-family: 'Orbitron', sans-serif;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 3px;
    text-transform: uppercase;
    padding: 11px 22px;
    border: 1px solid;
    cursor: pointer;
    transition: all 0.15s;
    border-radius: 1px;
    width: 100%;
    background: transparent;
    margin-top: 6px;
  }

  .btn-primary {
    border-color: var(--green);
    color: var(--green);
  }
  .btn-primary:hover:not(:disabled) {
    background: var(--green);
    color: var(--bg);
    box-shadow: var(--glow);
  }
  .btn-primary:disabled {
    border-color: var(--dim);
    color: var(--dim);
    cursor: not-allowed;
  }

  .btn-danger {
    border-color: var(--err);
    color: var(--err);
    margin-top: 8px;
  }
  .btn-danger:hover:not(:disabled) {
    background: var(--err);
    color: var(--bg);
    box-shadow: 0 0 12px var(--err);
  }

  .btn-sm {
    font-size: 0.6rem;
    padding: 6px 14px;
    width: auto;
    margin-top: 0;
  }

  /* ── TERMINAL ── */
  .terminal-wrap {
    display: flex;
    flex-direction: column;
    height: 100%;
  }

  .terminal-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
  }

  .terminal-dots {
    display: flex; gap: 5px;
  }
  .dot {
    width: 10px; height: 10px;
    border-radius: 50%;
  }
  .dot-r { background: #ff5f56; }
  .dot-y { background: #ffbd2e; }
  .dot-g { background: #27c93f; }

  #terminal {
    flex: 1;
    background: #000;
    border: 1px solid var(--border);
    padding: 14px;
    overflow-y: auto;
    font-size: 0.78rem;
    line-height: 1.7;
    min-height: 480px;
    max-height: 600px;
    border-radius: 1px;
    scrollbar-width: thin;
    scrollbar-color: var(--green3) transparent;
  }
  #terminal::-webkit-scrollbar { width: 4px; }
  #terminal::-webkit-scrollbar-thumb { background: var(--green3); }

  .log-line { display: flex; gap: 8px; word-break: break-all; }
  .log-time { color: var(--dim); flex-shrink: 0; }
  .log-INFO    .log-lvl { color: var(--textdim); }
  .log-INFO    .log-msg { color: var(--text); }
  .log-NOTICE  .log-lvl { color: var(--notice); }
  .log-NOTICE  .log-msg { color: var(--notice); }
  .log-WARNING .log-lvl { color: var(--warn); }
  .log-WARNING .log-msg { color: var(--warn); }
  .log-ERROR   .log-lvl { color: var(--err); }
  .log-ERROR   .log-msg { color: var(--err); }

  .cursor-blink::after {
    content: '█';
    animation: blink 1s step-end infinite;
    color: var(--green);
    margin-left: 2px;
  }
  @keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }

  /* ── STATS ROW ── */
  .stats-row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-top: 16px;
  }

  .stat-box {
    background: var(--bg2);
    border: 1px solid var(--border);
    padding: 12px;
    text-align: center;
  }
  .stat-val {
    font-family: 'Orbitron', sans-serif;
    font-size: 1.2rem;
    color: var(--green);
    text-shadow: var(--glow);
  }
  .stat-lbl {
    font-size: 0.58rem;
    letter-spacing: 2px;
    color: var(--textdim);
    text-transform: uppercase;
    margin-top: 3px;
  }

  /* ── PAYLOAD PREVIEW ── */
  #payload-preview {
    background: #000;
    border: 1px solid var(--border);
    padding: 12px;
    font-size: 0.73rem;
    color: var(--textdim);
    max-height: 120px;
    overflow-y: auto;
    line-height: 1.6;
    margin-top: 8px;
    scrollbar-width: thin;
    scrollbar-color: var(--green3) transparent;
    white-space: pre-wrap;
  }

  /* ── ALERT ── */
  .alert {
    padding: 10px 14px;
    border-left: 3px solid;
    font-size: 0.75rem;
    margin-bottom: 14px;
    display: none;
  }
  .alert-err  { border-color: var(--err);  color: var(--err);  background: rgba(255,48,48,0.06); }
  .alert-ok   { border-color: var(--green); color: var(--green); background: rgba(0,255,65,0.06); }

  /* ── GLITCH TITLE ANIMATION ── */
  @keyframes glitch {
    0%   { text-shadow: var(--glow); }
    2%   { text-shadow: -2px 0 var(--err), 2px 0 var(--notice); clip-path: inset(20% 0 60% 0); }
    4%   { text-shadow: var(--glow); clip-path: none; }
    96%  { text-shadow: var(--glow); }
    98%  { text-shadow: 2px 0 var(--err), -2px 0 var(--notice); }
    100% { text-shadow: var(--glow); }
  }
  .logo { animation: glitch 4s infinite; }

  /* ── DIVIDER ── */
  hr { border: none; border-top: 1px solid var(--border); margin: 14px 0; }

  .mac-hint { font-size: 0.62rem; color: var(--dim); margin-top: 4px; }
</style>
</head>
<body>
<div class="grid-bg"></div>
<div class="wrapper">

  <!-- HEADER -->
  <header>
    <div>
      <div class="logo">Blue<span>Ducky</span></div>
      <div class="tagline">// BLUETOOTH HID INJECTION FRAMEWORK //</div>
    </div>
    <div class="status-bar">
      <div class="indicator" id="main-indicator"></div>
      <span id="status-text">IDLE</span>
      <span>|</span>
      <span id="clock"></span>
    </div>
  </header>

  <!-- ALERT -->
  <div class="alert alert-err" id="alert-err"></div>
  <div class="alert alert-ok"  id="alert-ok"></div>

  <!-- MAIN GRID -->
  <div class="main-grid">

    <!-- LEFT: CONTROL PANEL -->
    <div style="display:flex;flex-direction:column;gap:16px;">

      <div class="panel">
        <div class="panel-title">Target Configuration</div>

        <div class="field">
          <label>Target MAC Address</label>
          <input type="text" id="target" placeholder="XX:XX:XX:XX:XX:XX" maxlength="17"/>
          <div class="mac-hint">Format: 00:1A:7D:DA:71:13</div>
        </div>

        <div class="field">
          <label>Bluetooth Adapter</label>
          <select id="adapter">
            {% for a in adapters %}
            <option value="{{ a }}">{{ a }}</option>
            {% endfor %}
            {% if not adapters %}
            <option value="hci0">hci0</option>
            {% endif %}
          </select>
        </div>

        <div class="field">
          <label>Payload Script</label>
          <select id="payload" onchange="previewPayload()">
            {% for p in payloads %}
            <option value="{{ p }}">{{ p }}</option>
            {% endfor %}
            {% if not payloads %}
            <option value="">-- no payloads found --</option>
            {% endif %}
          </select>
          <div id="payload-preview">// select a payload to preview</div>
        </div>

        <hr>

        <button class="btn btn-primary" id="btn-launch" onclick="launchAttack()">
          ▶ EXECUTE ATTACK
        </button>
        <button class="btn btn-danger" id="btn-stop" onclick="stopAttack()" disabled>
          ■ TERMINATE
        </button>
      </div>

      <!-- STATS -->
      <div class="panel">
        <div class="panel-title">Session Stats</div>
        <div class="stats-row">
          <div class="stat-box">
            <div class="stat-val" id="stat-lines">0</div>
            <div class="stat-lbl">Log Lines</div>
          </div>
          <div class="stat-box">
            <div class="stat-val" id="stat-errors">0</div>
            <div class="stat-lbl">Errors</div>
          </div>
          <div class="stat-box">
            <div class="stat-val" id="stat-time">00:00</div>
            <div class="stat-lbl">Elapsed</div>
          </div>
        </div>
      </div>

    </div>

    <!-- RIGHT: TERMINAL -->
    <div class="panel" style="display:flex;flex-direction:column;">
      <div class="terminal-head">
        <div class="panel-title" style="margin-bottom:0;border:none;padding:0;">
          Terminal Output
        </div>
        <div style="display:flex;align-items:center;gap:10px;">
          <div class="terminal-dots">
            <div class="dot dot-r"></div>
            <div class="dot dot-y"></div>
            <div class="dot dot-g"></div>
          </div>
          <button class="btn btn-sm btn-primary" onclick="clearTerminal()">CLEAR</button>
        </div>
      </div>

      <div id="terminal" style="margin-top:10px;">
        <div class="log-line log-NOTICE">
          <span class="log-time">--:--:--</span>
          <span class="log-lvl">[SYSTEM]</span>
          <span class="log-msg cursor-blink">BlueDucky GUI ready. Configure target and execute.</span>
        </div>
      </div>
    </div>

  </div><!-- /main-grid -->
</div>

<script>
let evtSource = null;
let running = false;
let startTime = null;
let errorCount = 0;
let lineCount = 0;
let elapsedTimer = null;

// Clock
function updateClock() {
  document.getElementById('clock').textContent = new Date().toLocaleTimeString('en-US', {hour12: false});
}
setInterval(updateClock, 1000);
updateClock();

// Elapsed timer
function startElapsed() {
  startTime = Date.now();
  elapsedTimer = setInterval(() => {
    const s = Math.floor((Date.now() - startTime) / 1000);
    const m = Math.floor(s / 60);
    document.getElementById('stat-time').textContent =
      String(m).padStart(2,'0') + ':' + String(s % 60).padStart(2,'0');
  }, 1000);
}
function stopElapsed() {
  clearInterval(elapsedTimer);
}

function setRunning(r) {
  running = r;
  document.getElementById('btn-launch').disabled = r;
  document.getElementById('btn-stop').disabled = !r;
  document.getElementById('main-indicator').className = 'indicator' + (r ? ' active' : '');
  document.getElementById('status-text').textContent = r ? 'RUNNING' : 'IDLE';
  if (r) { startElapsed(); } else { stopElapsed(); }
}

function appendLog(entry) {
  const term = document.getElementById('terminal');
  // Remove cursor from last line
  term.querySelectorAll('.cursor-blink').forEach(el => el.classList.remove('cursor-blink'));

  const div = document.createElement('div');
  div.className = `log-line log-${entry.level}`;
  div.innerHTML = `<span class="log-time">${entry.time}</span>` +
    `<span class="log-lvl">[${entry.level}]</span>` +
    `<span class="log-msg cursor-blink">${escHtml(entry.msg)}</span>`;
  term.appendChild(div);
  term.scrollTop = term.scrollHeight;

  lineCount++;
  document.getElementById('stat-lines').textContent = lineCount;

  if (entry.level === 'ERROR') {
    errorCount++;
    document.getElementById('stat-errors').textContent = errorCount;
  }
}

function escHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

function clearTerminal() {
  document.getElementById('terminal').innerHTML = '';
  lineCount = 0; errorCount = 0;
  document.getElementById('stat-lines').textContent = '0';
  document.getElementById('stat-errors').textContent = '0';
  document.getElementById('stat-time').textContent = '00:00';
}

function showAlert(type, msg) {
  const el = document.getElementById('alert-' + type);
  el.textContent = msg;
  el.style.display = 'block';
  setTimeout(() => { el.style.display = 'none'; }, 4000);
}

function launchAttack() {
  const target  = document.getElementById('target').value.trim();
  const adapter = document.getElementById('adapter').value;
  const payload = document.getElementById('payload').value;

  if (!target || !target.match(/^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$/)) {
    showAlert('err', 'Invalid MAC address format. Use XX:XX:XX:XX:XX:XX');
    return;
  }
  if (!payload) {
    showAlert('err', 'No payload selected.');
    return;
  }

  errorCount = 0;
  document.getElementById('stat-errors').textContent = '0';

  fetch('/launch', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({target, adapter, payload})
  })
  .then(r => r.json())
  .then(d => {
    if (d.status === 'ok') {
      setRunning(true);
      startStream();
    } else {
      showAlert('err', d.message || 'Launch failed');
    }
  })
  .catch(() => showAlert('err', 'Connection error'));
}

function stopAttack() {
  fetch('/stop', {method: 'POST'})
    .then(r => r.json())
    .then(() => {
      setRunning(false);
      if (evtSource) { evtSource.close(); evtSource = null; }
      appendLog({time: new Date().toLocaleTimeString('en-US',{hour12:false}), level:'WARNING', msg:'Attack terminated by user.'});
    });
}

function startStream() {
  if (evtSource) evtSource.close();
  evtSource = new EventSource('/stream');
  evtSource.onmessage = (e) => {
    try {
      const entry = JSON.parse(e.data);
      if (entry.level === '__END__') {
        setRunning(false);
        evtSource.close();
        evtSource = null;
        return;
      }
      appendLog(entry);
    } catch(ex) {}
  };
  evtSource.onerror = () => {
    setRunning(false);
    evtSource.close();
    evtSource = null;
  };
}

function previewPayload() {
  const payload = document.getElementById('payload').value;
  if (!payload) return;
  fetch('/payload_preview?name=' + encodeURIComponent(payload))
    .then(r => r.text())
    .then(txt => {
      document.getElementById('payload-preview').textContent = txt || '// empty payload';
    });
}

// Init preview
window.addEventListener('load', () => {
  previewPayload();
  // Load existing logs if any
  fetch('/logs')
    .then(r => r.json())
    .then(logs => { logs.forEach(appendLog); });
});
</script>
</body>
</html>
"""

@app.route('/')
def index():
    adapters = get_bluetooth_adapters()
    payloads = get_payload_files()
    return render_template_string(HTML, adapters=adapters, payloads=payloads)

@app.route('/launch', methods=['POST'])
def launch():
    global is_running
    if is_running:
        return jsonify({"status": "error", "message": "Already running"})
    data = request.get_json()
    target  = data.get('target', '').strip()
    adapter = data.get('adapter', 'hci0').strip()
    payload = data.get('payload', '').strip()

    if not target or not adapter or not payload:
        return jsonify({"status": "error", "message": "Missing parameters"})

    log_buffer.clear()
    t = threading.Thread(target=run_blueducky, args=(target, adapter, payload), daemon=True)
    t.start()
    return jsonify({"status": "ok"})

@app.route('/stop', methods=['POST'])
def stop():
    global current_process, is_running
    if current_process:
        current_process.terminate()
    is_running = False
    return jsonify({"status": "ok"})

@app.route('/stream')
def stream():
    def generate():
        while True:
            try:
                msg = output_queue.get(timeout=1)
                yield f"data: {msg}\n\n"
                entry = json.loads(msg)
                if not is_running and output_queue.empty():
                    yield 'data: {"level":"__END__"}\n\n'
                    break
            except queue.Empty:
                if not is_running:
                    yield 'data: {"level":"__END__"}\n\n'
                    break
                yield ": heartbeat\n\n"
    return Response(stream_with_context(generate()),
                    mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})

@app.route('/logs')
def logs():
    return jsonify(log_buffer)

@app.route('/payload_preview')
def payload_preview():
    name = request.args.get('name', '')
    script_dir = os.path.dirname(os.path.realpath(__file__))
    path = os.path.join(script_dir, 'payloads', name)
    # Safety: ensure it stays inside payloads folder
    if not os.path.abspath(path).startswith(os.path.abspath(os.path.join(script_dir, 'payloads'))):
        return '', 403
    try:
        with open(path, 'r') as f:
            return f.read(2000)
    except Exception:
        return '// could not read payload'

if __name__ == '__main__':
    print("\033[92m[BlueDucky GUI] Starting on http://0.0.0.0:5000\033[0m")
    print("\033[93m[!] Run with sudo for Bluetooth access: sudo python3 app.py\033[0m\n")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)

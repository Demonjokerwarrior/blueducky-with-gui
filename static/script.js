// API endpoints
const API = {
    adapters: '/api/list_adapters',
    payloads: '/api/list_payloads',
    status: '/api/status',
    start: '/api/start',
    stop: '/api/stop'
};

// DOM elements
const adapterSelect = document.getElementById('adapterSelect');
const targetMac = document.getElementById('targetMac');
const payloadSelect = document.getElementById('payloadSelect');
const demonMode = document.getElementById('demonMode');
const startBtn = document.getElementById('startBtn');
const stopBtn = document.getElementById('stopBtn');
const refreshAdapters = document.getElementById('refreshAdapters');
const refreshPayloads = document.getElementById('refreshPayloads');
const statusSpan = document.getElementById('attackStatus');
const logConsole = document.getElementById('logConsole');

// Helper: add log to console
function addLog(message) {
    const div = document.createElement('div');
    div.textContent = `> ${message}`;
    logConsole.appendChild(div);
    div.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// SSE for realtime logs
const evtSource = new EventSource('/logs');
evtSource.onmessage = (event) => {
    if (event.data && event.data.trim() !== '') {
        addLog(event.data);
    }
};

// Fetch adapters
async function loadAdapters() {
    try {
        const res = await fetch(API.adapters);
        const adapters = await res.json();
        adapterSelect.innerHTML = '';
        adapters.forEach(adapter => {
            const option = document.createElement('option');
            option.value = adapter;
            option.textContent = adapter;
            adapterSelect.appendChild(option);
        });
        if (adapters.length === 0) addLog('[!] No Bluetooth adapters found');
    } catch (err) {
        addLog(`[ERR] Failed to load adapters: ${err}`);
    }
}

// Fetch payloads
async function loadPayloads() {
    try {
        const res = await fetch(API.payloads);
        const payloads = await res.json();
        payloadSelect.innerHTML = '';
        payloads.forEach(p => {
            const option = document.createElement('option');
            option.value = p;
            option.textContent = p;
            payloadSelect.appendChild(option);
        });
        if (payloads.length === 0) addLog('[!] No payload files in ./payloads/');
    } catch (err) {
        addLog(`[ERR] Failed to load payloads: ${err}`);
    }
}

// Fetch status
async function updateStatus() {
    try {
        const res = await fetch(API.status);
        const data = await res.json();
        if (data.running) {
            statusSpan.innerHTML = '● ATTACK ACTIVE';
            statusSpan.style.color = '#f44';
            startBtn.disabled = true;
            stopBtn.disabled = false;
        } else {
            statusSpan.innerHTML = '● IDLE';
            statusSpan.style.color = '#0f0';
            startBtn.disabled = false;
            stopBtn.disabled = true;
        }
    } catch (err) {}
}

// Start attack
async function startAttack() {
    const adapter = adapterSelect.value;
    const target = targetMac.value.trim();
    const payload = payloadSelect.value;
    const demon = demonMode.checked;

    if (!adapter) { addLog('[!] Select a Bluetooth adapter'); return; }
    if (!target) { addLog('[!] Enter target MAC address'); return; }
    if (!payload) { addLog('[!] Select a payload'); return; }

    addLog(`[*] Starting attack on ${target} using ${adapter} / ${payload} (demon mode: ${demon})`);
    try {
        const res = await fetch(API.start, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ adapter, target, payload, demon_mode: demon })
        });
        const data = await res.json();
        if (res.ok) {
            addLog('[+] Attack started successfully');
        } else {
            addLog(`[!] Start failed: ${data.error}`);
        }
    } catch (err) {
        addLog(`[ERR] ${err}`);
    }
    updateStatus();
}

// Stop attack
async function stopAttack() {
    addLog('[*] Stopping attack...');
    try {
        await fetch(API.stop, { method: 'POST' });
        addLog('[+] Attack stopped');
    } catch (err) {
        addLog(`[ERR] ${err}`);
    }
    updateStatus();
}

// Event listeners
startBtn.addEventListener('click', startAttack);
stopBtn.addEventListener('click', stopAttack);
refreshAdapters.addEventListener('click', loadAdapters);
refreshPayloads.addEventListener('click', loadPayloads);

// Initial load
loadAdapters();
loadPayloads();
updateStatus();
setInterval(updateStatus, 2000); // poll status
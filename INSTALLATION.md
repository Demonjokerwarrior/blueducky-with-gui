# Installation

These steps are written for Debian/Kali/Ubuntu-style Linux systems with BlueZ. Bluetooth HID behavior depends heavily on the adapter, kernel, BlueZ version, and target device, so use a test device you control while setting up.

## 1. Install System Packages

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip python3-dev build-essential pkg-config \
  bluetooth bluez bluez-tools libbluetooth-dev libdbus-1-dev libglib2.0-dev libcairo2-dev
```

Confirm that Linux sees your Bluetooth adapter:

```bash
hciconfig
```

You should see an adapter such as `hci0`.

## 2. Create a Virtual Environment

From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
```

## 3. Install Python Dependencies

Try the project requirements first:

```bash
pip install -r requirements.txt
```

On Linux, installation may fail on `pyobjc` because it is macOS-specific. If that happens, install the Linux runtime dependencies directly:

```bash
pip install Flask==3.1.0 PyBluez==0.30 dbus-python==1.3.2 pycairo==1.26.0 pydbus==0.6.0 PyGObject==3.48.1 setuptools==57.5.0
```

## 4. Verify BlueDucky

List Bluetooth adapters:

```bash
sudo .venv/bin/python BlueDucky.py --list-adapters
```

List payloads:

```bash
sudo .venv/bin/python BlueDucky.py --list-payloads
```

## 5. Run the CLI

Interactive mode:

```bash
sudo .venv/bin/python BlueDucky.py
```

Non-interactive mode:

```bash
sudo .venv/bin/python BlueDucky.py --adapter hci0 --target AA:BB:CC:DD:EE:FF --payload payload_example_1.txt
```

Replace `AA:BB:CC:DD:EE:FF` with the MAC address of a device you are authorized to test.

## 6. Run the Web GUI

```bash
sudo .venv/bin/python app.py
```

Open the interface at:

```text
http://127.0.0.1:5000
```

The GUI lets you choose an adapter and payload, enter a target MAC address, launch the run, and watch logs in the browser.

## 7. Add Payloads

Create a new text file in `payloads/`:

```bash
nano payloads/my_payload.txt
```

Example payload:

```text
REM Simple typing test
DELAY 500
STRING BlueDucky test
ENTER
```

Then select `my_payload.txt` from the CLI or web GUI.

## Troubleshooting

If `hciconfig` is missing, install BlueZ tools:

```bash
sudo apt install -y bluez bluez-tools
```

If no adapter is listed, make sure Bluetooth is enabled and not blocked:

```bash
rfkill list bluetooth
sudo rfkill unblock bluetooth
sudo systemctl restart bluetooth
```

If a target refuses to reconnect, remove stale pairings on Linux:

```bash
bluetoothctl
remove AA:BB:CC:DD:EE:FF
quit
```

If Python Bluetooth packages fail to build, confirm the development headers are installed:

```bash
sudo apt install -y python3-dev libbluetooth-dev libdbus-1-dev libglib2.0-dev libcairo2-dev pkg-config build-essential
```

## Notes

- Run BlueDucky with `sudo` because Bluetooth adapter changes and HID profile registration require elevated privileges.
- Keep payloads short while testing so you can see exactly what the target receives.
- Use only devices and environments where you have explicit permission.

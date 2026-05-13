# BlueDucky

BlueDucky is a Python Bluetooth HID testing tool with both a terminal workflow and a Flask web interface. It uses DuckyScript-style payload files from the `payloads/` directory and sends keyboard input over a Bluetooth HID connection through a selected adapter such as `hci0` or `hci1`.

Use this project only on devices you own or have explicit permission to test. Bluetooth HID injection can affect another device directly, so treat every payload as live input.

## Features

- Interactive CLI for selecting a Bluetooth adapter, target MAC address, and payload.
- Flask GUI for launching a payload from the browser and streaming logs.
- Payload discovery from the local `payloads/` folder.
- Bluetooth adapter listing through `hciconfig`.
- DuckyScript-style commands such as `STRING`, `DELAY`, modifier keys, and common keyboard shortcuts.

## Project Layout

```text
.
├── BlueDucky.py          # Main CLI entry point
├── app.py                # Flask web GUI entry point
├── requirements.txt      # Python dependencies
├── payloads/             # DuckyScript payload files
├── utils/                # Bluetooth and menu helpers
├── static/               # Web assets
├── templates/            # Web templates
└── INSTALLATION.md       # Setup instructions
```

## Requirements

- Linux with BlueZ Bluetooth support.
- Python 3.10 or newer.
- A Bluetooth adapter visible as `hci0`, `hci1`, or similar.
- Root privileges for Bluetooth adapter setup and HID profile registration.

See [INSTALLATION.md](INSTALLATION.md) for full setup steps.

## Quick Start

Install dependencies first, then list available adapters:

```bash
sudo python3 BlueDucky.py --list-adapters
```

List payload files:

```bash
sudo python3 BlueDucky.py --list-payloads
```

Run the CLI workflow:

```bash
sudo python3 BlueDucky.py
```

Run with explicit options:

```bash
sudo python3 BlueDucky.py --adapter hci0 --target AA:BB:CC:DD:EE:FF --payload payload_example_1.txt
```

Start the web GUI:

```bash
sudo python3 app.py
```

Then open:

```text
http://127.0.0.1:5000
```

## Payloads

Payload files are plain text files stored in `payloads/`. You can add your own payload by creating a new `.txt` file there.

Example:

```text
REM Type a message
DELAY 500
STRING hello from BlueDucky
ENTER
```

Before running a payload, review it carefully. Commands are sent as keyboard input to the connected target.

## Common Commands

```bash
# List Bluetooth adapters
sudo python3 BlueDucky.py --list-adapters

# List payloads
sudo python3 BlueDucky.py --list-payloads

# Run a selected payload against a target MAC address
sudo python3 BlueDucky.py --adapter hci0 --target AA:BB:CC:DD:EE:FF --payload payload_example_1.txt

# Run without restarting Bluetooth service
sudo python3 BlueDucky.py --no-restart
```

## Troubleshooting

- If no adapter appears, check `hciconfig` and make sure Bluetooth is enabled.
- If adapter setup fails, run the command with `sudo`.
- If dependency installation fails on Linux because of `pyobjc`, see the Linux workaround in [INSTALLATION.md](INSTALLATION.md).
- If pairing or connection fails, remove old pairings from both devices and restart Bluetooth:

```bash
sudo systemctl restart bluetooth
```

## Responsible Use

This tool is intended for authorized testing, research, and education. Do not use it against devices, accounts, or environments where you do not have permission.

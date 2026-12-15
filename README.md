# Messsystem-GUI

Desktop application for configuring and monitoring wireless wood moisture measurement devices (ESP32-based) over a USB serial connection. It was developed as part of my bachelor's thesis and is currently being refactored into a clean, tested and cross-platform Python project.

> **Status: work in progress.** The original code is being restructured step by step. See [Roadmap](#roadmap).

## Features

- **Connect** to the device via a selectable serial port and baud rate, with a handshake check
- **Configure** the device: name, receiver MAC address, logging mode (none, SD card, WLAN, SD card and WLAN), date, time and measurement interval
- **Measure live:** high voltage, battery voltage, temperature and resistance are read every 2 seconds, plotted in a live chart with up to four axes and saved as CSV
- **High voltage control** behind a password, to prevent switching it on by accident
- **ADC calibration** with a progress window
- **Firmware update:** flash a new firmware binary onto the ESP32 with live progress
- **Demo mode:** try the application without a measurement device

## Getting started

### Requirements

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (installs the right Python version automatically)

### Run the demo (no device needed)

```bash
git clone https://github.com/aylinagan/messsystem-gui.git
cd messsystem-gui
uv run messsystem-gui --demo
```

Select the port `DEMOVERSION`, keep the baud rate at `115200` and click **Connect**. A simulated device answers like the real one, so you can change settings and start a live measurement.

### Run with a real device

```bash
uv run messsystem-gui
```

Connect the device via USB, select its serial port (for example `COM3` on Windows or `/dev/cu.usbserial-…` on macOS), enter its baud rate and click **Connect**.

## Configuration

The password for switching on the high voltage is not stored in the code. Create a file named `.env` in the project folder:

```
MESSSYSTEM_HV_PASSWORD=your-password
```

`.env` is listed in `.gitignore` and is never committed.

## Tech stack

- Python 3.11
- PyQt5 (GUI built with Qt Designer, see `ui/gui_v1.ui`)
- pyserial (serial communication)
- Matplotlib and pandas (live plot and data handling)
- esptool (firmware flashing)
- uv (environment and dependency management)

## Architecture

| File | Responsibility |
| --- | --- |
| `main.py` | Main window: user actions and live plot |
| `gui.py` | Window layout, generated from `ui/gui_v1.ui` |
| `connection.py` | Serial connection: connect, read, write, disconnect |
| `simulated_device.py` | Simulated device with the same interface as `connection.py`, used in demo mode |
| `threads.py` | Background threads for device info, settings, measurement, calibration and flashing, so the window never freezes |
| `validation.py` | Input validation (device name, receiver address, interval, baud rate), independent of the GUI |
| `config.py` | Loads and saves user settings in `config.json` |
| `enums.py` | Device commands and measurement variables |

## Background

This application was developed as part of my bachelor's thesis (B.Eng. Electrical Engineering, Munich University of Applied Sciences).

The measurement device determines wood moisture by measuring the electrical resistance of wood, which lies in the megaohm range and requires a measuring voltage of about 250 V. Temperature is measured as well, to compensate its influence on the result. The device and its firmware were provided by the university; my part was the desktop application.

Before this project, the device could only be operated by typing commands manually into a serial terminal, which was slow and error-prone. The application replaces this with a graphical interface: it connects to the device, configures it, visualizes measurement data live and protects the high voltage behind a password.

## Roadmap

- [x] Python package structure with `pyproject.toml` and a single start command
- [x] Platform-independent paths and dependencies (Windows, macOS, Linux)
- [x] Separate business logic from the GUI
- [x] Simulated device: try the app without hardware (`--demo`)
- [ ] Unit tests with pytest
- [ ] Open and export measurement files (CSV and PNG)
- [ ] Send measurement to the server with clear feedback
- [ ] CI with GitHub Actions on Windows, macOS and Linux

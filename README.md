# Messsystem-GUI

Desktop application for configuring and monitoring an ESP32-based measurement device over a USB serial connection. It is currently being refactored into a clean, tested and cross-platform Python project.

> **Status: work in progress.** The original code is being restructured step by step. See [Roadmap](#roadmap).

## Features

- **Connect** to the device via a selectable serial port and baud rate, with a handshake check
- **Configure** the device: name, receiver MAC address, logging mode (none, SD card, WLAN, SD card and WLAN), date, time and alarm value
- **Measure live:** high voltage, battery voltage, temperature and resistance are read every 2 seconds, plotted in a live chart with up to four axes and saved as CSV
- **High voltage control** behind a password, to prevent switching it on by accident
- **ADC calibration** with a progress window
- **Firmware update:** flash a new firmware binary onto the ESP32 with live progress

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
| `main.py` | Main window: user actions, input validation, live plot |
| `gui.py` | Window layout, generated from `ui/gui_v1.ui` |
| `connection.py` | Serial connection: connect, read, write, disconnect |
| `threads.py` | Background threads for device info, settings, measurement, calibration and flashing, so the window never freezes |
| `Enums.py` | Device commands and measurement variables |

## Configuration

The password for switching on the high voltage is not stored in the code. Create a file named `.env` in the project folder:

```
MESSSYSTEM_HV_PASSWORD=your-password
```

`.env` is listed in `.gitignore` and is never committed.

## Getting started

Coming soon: a demo mode that runs without the measurement device.

## Roadmap

- [ ] Python package structure with `pyproject.toml` and a single start command
- [ ] Run on Windows, macOS and Linux
- [ ] Separate business logic from the GUI
- [ ] Simulated device: try the app without hardware (`--demo`)
- [ ] Unit tests with pytest
- [ ] Open and export measurement files (CSV and PNG)
- [ ] Download stored measurement data from the device
- [ ] CI with GitHub Actions on all three operating systems

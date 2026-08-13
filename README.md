# Python CLI Alarm Clock ⏰

A beautiful, feature-rich, purely Command-Line Interface (CLI) alarm clock built in Python. This application runs entirely in your terminal, requiring no external databases, and uses the `rich` library to deliver a stunning terminal UI.

## Features

- **Interactive Shell (`rich` powered):** A beautiful, persistent CLI menu to manage alarms without restarting the script.
- **Add & Manage Alarms:** Set alarms (24-hour format), add custom labels, toggle them on/off, and delete them.
- **Continuous Ringing:** When an alarm triggers, it continuously rings and alerts you in the terminal until you actively type `stop` or `snooze`.
- **Snooze Functionality:** Easily snooze a ringing alarm (default 5 minutes), or proactively snooze an upcoming active alarm.
- **Graceful Error Handling:** Completely thread-safe. Safely handles `Ctrl+C` shutdowns without corrupting data, gracefully handles time jumps, and saves everything instantly.
- **Zero Database Required:** Alarms are persisted locally in a simple `alarms.json` file.

## Setup & Installation

Since the `rich` library is required for the beautiful terminal UI, make sure it is installed:

```bash
pip install rich
```

To start the application, simply run the CLI script:

```bash
python cli.py
```

## System Architecture

The application is built using a multi-threaded architecture to ensure the CLI remains highly responsive while alarms are continuously monitored in the background.

```mermaid
graph TD
    User([User]) --> CLI[CLI Main Thread<br>Interactive Prompt]
    
    subgraph Core System
        CLI -->|Add/Toggle/Delete/Stop/Snooze| AM[Alarm Manager]
        AM -->|Acquire Lock| State[(In-Memory Alarms)]
        AM -->|JSON Dump| Disk[(alarms.json)]
        
        Disk -->|JSON Load on Startup| AM
        
        Monitor[Monitor Background Thread] -->|Sleep 1s| Monitor
        Monitor -->|Acquire Lock| State
        Monitor -.->|Compare Time| Time([System Clock])
    end
    
    Monitor -->|Trigger| Alert[Alert Module]
    Alert --> Console[Rich UI Output]
    Alert --> Audio["winsound Beep (Continuous)"]
```

### Components
1. **`cli.py`**: The main entry point. Provides the interactive command loop, processes user input, and beautifully formats tables and prompts using `rich`.
2. **`alarm_manager.py`**: Manages the application state. It handles loading/saving to `alarms.json`, calculating the exact UNIX timestamps for the next triggers, and uses `threading.RLock` to prevent race conditions.
3. **`monitor.py`**: A background daemon thread that wakes up every second to check the system clock against active alarms. It manages the continuous ringing state and interfaces with Windows `winsound` for audible alerts.

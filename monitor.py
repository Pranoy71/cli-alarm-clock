import threading
import time
import winsound
from rich.console import Console
from rich.panel import Panel

console = Console()

class AlarmMonitor(threading.Thread):
    def __init__(self, alarm_manager):
        super().__init__(daemon=True) # Daemon thread exits when main thread exits
        self.manager = alarm_manager
        self.running = True
        self.lock = threading.Lock()
        self.ringing_alarms = set()

    def stop(self):
        with self.lock:
            self.running = False

    def run(self):
        while True:
            with self.lock:
                if not self.running:
                    break
            
            self._check_alarms()
            
            # Continuously play sound if there are any ringing alarms
            if self.ringing_alarms:
                self.play_sound()
            
            time.sleep(1) # Check every second

    def _check_alarms(self):
        current_time = time.time()
        alarms_to_trigger = []

        # We acquire lock on manager to safely read alarms
        with self.manager.lock:
            for alarm in self.manager.alarms:
                if not alarm.active:
                    continue
                
                # Check snooze first
                if alarm.snoozed_until and current_time >= alarm.snoozed_until:
                    if alarm.id not in self.ringing_alarms:
                        alarms_to_trigger.append(alarm)
                # Check normal trigger
                elif not alarm.snoozed_until and current_time >= alarm.next_trigger:
                    if alarm.id not in self.ringing_alarms:
                        alarms_to_trigger.append(alarm)

        for alarm in alarms_to_trigger:
            self.trigger_alarm(alarm)

    def trigger_alarm(self, alarm):
        # Alert visually
        console.print(Panel(f"[bold red]ALARM TRIGGERED: {alarm.time_str}[/bold red]\n[yellow]{alarm.label}[/yellow]\n\n[cyan]Type 'stop' or 'snooze' to silence it![/cyan]", title="*** WAKE UP! ***", border_style="red"))
        
        # Add to ringing set so it continuously rings in the run loop
        self.ringing_alarms.add(alarm.id)

    def play_sound(self):
        # Simple beeping pattern
        try:
            for _ in range(3):
                winsound.Beep(1000, 300)
                time.sleep(0.1)
        except Exception:
            # Fallback if winsound fails
            print("\a\a\a")

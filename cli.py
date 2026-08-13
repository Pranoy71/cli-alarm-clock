import sys
import re
from datetime import datetime
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.table import Table
from rich.text import Text
from rich.panel import Panel

from alarm_manager import AlarmManager
from monitor import AlarmMonitor

console = Console()

def clear_screen():
    # Attempt to clear the terminal
    console.clear()

def print_banner():
    console.print(Panel.fit("[bold cyan]Python CLI Alarm Clock[/bold cyan]\nType 'help' for a list of commands.", border_style="blue"))

def display_alarms(manager):
    alarms = manager.get_alarms()
    
    if not alarms:
        console.print("[yellow]No alarms configured. Type 'add' to create one.[/yellow]")
        return

    table = Table(title="Configured Alarms", border_style="green", header_style="bold magenta")
    table.add_column("ID (Short)", style="cyan", no_wrap=True)
    table.add_column("Time", style="bold")
    table.add_column("Label")
    table.add_column("Status", justify="center")
    table.add_column("Snoozed", justify="center")
    table.add_column("Next Trigger (Unix/Raw)")

    for a in alarms:
        status_text = "[bold green]ON[/bold green]" if a.active else "[bold red]OFF[/bold red]"
        snooze_text = "Yes" if a.snoozed_until else "No"
        # Optional: Format the next_trigger into a human-readable datetime
        trigger_dt = datetime.fromtimestamp(a.next_trigger).strftime('%Y-%m-%d %H:%M') if a.active else "N/A"
        
        table.add_row(
            a.id[:8], 
            a.time_str, 
            a.label or "-", 
            status_text, 
            snooze_text,
            trigger_dt
        )
    
    console.print(table)

def parse_time(time_str):
    # Validates HH:MM format
    if not re.match(r"^([01][0-9]|2[0-3]):[0-5][0-9]$", time_str):
        return False
    return True

def cmd_add(manager):
    time_str = Prompt.ask("Enter alarm time [cyan](HH:MM in 24h format)[/cyan]")
    if not parse_time(time_str):
        console.print("[bold red]Invalid time format! Use HH:MM (e.g. 07:30 or 14:00)[/bold red]")
        return
        
    label = Prompt.ask("Enter label (optional)", default="")
    
    alarm = manager.add_alarm(time_str, label)
    console.print(f"[bold green]Alarm added successfully with ID: {alarm.id[:8]}[/bold green]")

def find_alarm_by_short_id(manager, short_id):
    for a in manager.get_alarms():
        if a.id.startswith(short_id):
            return a
    return None

def cmd_delete(manager):
    display_alarms(manager)
    if not manager.get_alarms():
        return
        
    short_id = Prompt.ask("Enter the Short ID of the alarm to delete")
    alarm = find_alarm_by_short_id(manager, short_id)
    if not alarm:
        console.print("[bold red]Alarm not found![/bold red]")
        return
        
    if Confirm.ask(f"Are you sure you want to delete alarm {alarm.time_str}?"):
        manager.delete_alarm(alarm.id)
        console.print("[bold green]Alarm deleted.[/bold green]")

def cmd_toggle(manager):
    display_alarms(manager)
    if not manager.get_alarms():
        return
        
    short_id = Prompt.ask("Enter the Short ID of the alarm to toggle")
    alarm = find_alarm_by_short_id(manager, short_id)
    if not alarm:
        console.print("[bold red]Alarm not found![/bold red]")
        return
        
    updated = manager.toggle_alarm(alarm.id)
    state = "ON" if updated.active else "OFF"
    console.print(f"[bold green]Alarm {updated.time_str} is now {state}.[/bold green]")

def cmd_stop(manager, monitor):
    if not monitor.ringing_alarms:
        console.print("[yellow]No alarm is currently ringing.[/yellow]")
        return
        
    for alarm_id in list(monitor.ringing_alarms):
        manager.reset_alarm(alarm_id)
        monitor.ringing_alarms.remove(alarm_id)
        
    console.print("[bold green]Alarm(s) stopped and reset for the next day.[/bold green]")

def cmd_snooze(manager, monitor):
    # Check if there are actively ringing alarms first
    if monitor.ringing_alarms:
        minutes_str = Prompt.ask("Enter snooze duration in minutes", default="5")
        try:
            minutes = int(minutes_str)
            if minutes <= 0: raise ValueError
        except ValueError:
            console.print("[bold red]Invalid duration.[/bold red]")
            return
            
        for alarm_id in list(monitor.ringing_alarms):
            manager.snooze_alarm(alarm_id, minutes)
            monitor.ringing_alarms.remove(alarm_id)
            
        console.print(f"[bold green]Ringing alarm(s) snoozed for {minutes} minutes.[/bold green]")
        return

    # Fallback to standalone snooze for active but non-ringing alarms
    display_alarms(manager)
    if not manager.get_alarms():
        return
        
    short_id = Prompt.ask("Enter the Short ID of the alarm to snooze")
    alarm = find_alarm_by_short_id(manager, short_id)
    if not alarm:
        console.print("[bold red]Alarm not found![/bold red]")
        return
        
    if not alarm.active:
        console.print("[bold red]Cannot snooze an inactive alarm.[/bold red]")
        return
        
    minutes_str = Prompt.ask("Enter snooze duration in minutes", default="5")
    try:
        minutes = int(minutes_str)
        if minutes <= 0:
            raise ValueError
    except ValueError:
        console.print("[bold red]Invalid duration. Must be a positive integer.[/bold red]")
        return
        
    manager.snooze_alarm(alarm.id, minutes)
    console.print(f"[bold green]Alarm snoozed for {minutes} minutes.[/bold green]")

def cmd_help():
    table = Table(title="Available Commands", box=None)
    table.add_column("Command", style="cyan bold")
    table.add_column("Description")
    
    table.add_row("list, ls", "List all alarms")
    table.add_row("add, a", "Create a new alarm")
    table.add_row("toggle, t", "Enable/Disable an alarm")
    table.add_row("delete, rm", "Delete an alarm")
    table.add_row("stop", "Stop an actively ringing alarm")
    table.add_row("snooze, s", "Snooze an active/ringing alarm")
    table.add_row("clear, c", "Clear the screen")
    table.add_row("quit, q, exit", "Exit the application")
    
    console.print(table)

def main():
    manager = AlarmManager()
    monitor = AlarmMonitor(manager)
    
    monitor.start()
    
    clear_screen()
    print_banner()
    
    try:
        while True:
            cmd = Prompt.ask("\n[bold blue]>[/bold blue] ").strip().lower()
            
            if cmd in ['quit', 'q', 'exit']:
                break
            elif cmd in ['list', 'ls']:
                display_alarms(manager)
            elif cmd in ['add', 'a']:
                cmd_add(manager)
            elif cmd in ['toggle', 't']:
                cmd_toggle(manager)
            elif cmd in ['delete', 'rm']:
                cmd_delete(manager)
            elif cmd in ['stop']:
                cmd_stop(manager, monitor)
            elif cmd in ['snooze', 's']:
                cmd_snooze(manager, monitor)
            elif cmd in ['clear', 'c']:
                clear_screen()
                print_banner()
            elif cmd in ['help', 'h']:
                cmd_help()
            elif cmd == '':
                pass
            else:
                console.print(f"[red]Unknown command '{cmd}'. Type 'help' for available commands.[/red]")
                
    except KeyboardInterrupt:
        console.print("\n[yellow]KeyboardInterrupt detected. Shutting down gracefully...[/yellow]")
    except Exception as e:
        console.print(f"\n[bold red]Unexpected error: {e}[/bold red]")
    finally:
        console.print("[dim]Stopping background monitor...[/dim]")
        monitor.stop()
        monitor.join(timeout=2)
        console.print("[bold green]Goodbye![/bold green]")
        sys.exit(0)

if __name__ == "__main__":
    main()

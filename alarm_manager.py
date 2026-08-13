import json
import threading
import uuid
import os
from datetime import datetime, timedelta
import time

class Alarm:
    def __init__(self, id=None, time_str="00:00", label="", active=True, next_trigger=0, snoozed_until=None):
        self.id = id or str(uuid.uuid4())
        self.time_str = time_str
        self.label = label
        self.active = active
        self.next_trigger = next_trigger # Unix timestamp
        self.snoozed_until = snoozed_until # Unix timestamp
        
        if self.next_trigger == 0 and self.active:
            self.calculate_next_trigger()

    def to_dict(self):
        return {
            "id": self.id,
            "time_str": self.time_str,
            "label": self.label,
            "active": self.active,
            "next_trigger": self.next_trigger,
            "snoozed_until": self.snoozed_until
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)
        
    def calculate_next_trigger(self, from_time=None):
        if not from_time:
            from_time = datetime.now()
            
        target_time = datetime.strptime(self.time_str, "%H:%M").time()
        target_datetime = datetime.combine(from_time.date(), target_time)
        
        # If the time has already passed today (or is exactly now), schedule for tomorrow
        if target_datetime.timestamp() <= from_time.timestamp():
            target_datetime += timedelta(days=1)
            
        self.next_trigger = target_datetime.timestamp()

class AlarmManager:
    def __init__(self, filepath="alarms.json"):
        self.filepath = filepath
        self.alarms = []
        self.lock = threading.RLock()
        self.load_alarms()

    def load_alarms(self):
        with self.lock:
            if not os.path.exists(self.filepath):
                self.alarms = []
                return
            
            try:
                with open(self.filepath, 'r') as f:
                    data = json.load(f)
                    self.alarms = [Alarm.from_dict(item) for item in data]
            except (json.JSONDecodeError, ValueError) as e:
                # Handle corrupt JSON
                backup_path = self.filepath + ".bak"
                if os.path.exists(self.filepath):
                    os.rename(self.filepath, backup_path)
                self.alarms = []
                print(f"[Error] Failed to load alarms: {e}. Backup saved to {backup_path}")

    def save_alarms(self):
        with self.lock:
            try:
                data = [alarm.to_dict() for alarm in self.alarms]
                with open(self.filepath, 'w') as f:
                    json.dump(data, f, indent=4)
            except IOError as e:
                print(f"[Error] Failed to save alarms: {e}")

    def add_alarm(self, time_str, label=""):
        with self.lock:
            alarm = Alarm(time_str=time_str, label=label)
            self.alarms.append(alarm)
            self.save_alarms()
            return alarm

    def delete_alarm(self, alarm_id):
        with self.lock:
            self.alarms = [a for a in self.alarms if a.id != alarm_id]
            self.save_alarms()

    def toggle_alarm(self, alarm_id):
        with self.lock:
            for alarm in self.alarms:
                if alarm.id == alarm_id:
                    alarm.active = not alarm.active
                    if alarm.active:
                        alarm.snoozed_until = None
                        alarm.calculate_next_trigger()
                    self.save_alarms()
                    return alarm
            return None

    def snooze_alarm(self, alarm_id, minutes=5):
        with self.lock:
            for alarm in self.alarms:
                if alarm.id == alarm_id:
                    alarm.snoozed_until = time.time() + (minutes * 60)
                    self.save_alarms()
                    return alarm
            return None

    def reset_alarm(self, alarm_id):
        # Called after an alarm triggers to schedule it for the next day
        with self.lock:
            for alarm in self.alarms:
                if alarm.id == alarm_id:
                    alarm.snoozed_until = None
                    alarm.calculate_next_trigger()
                    self.save_alarms()
                    return alarm
            return None

    def get_alarms(self):
        with self.lock:
            return list(self.alarms) # Return a copy to avoid external modification issues

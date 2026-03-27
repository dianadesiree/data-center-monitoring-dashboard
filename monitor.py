#!/usr/bin/env python3
"""
Data Center Monitoring Tool
Author: Diana Araujo
Description: Monitors server metrics including CPU, memory, disk, and network.
Compatible with Windows, Linux, and macOS.
"""

import psutil
import time
import sqlite3
import os
import platform
from datetime import datetime

class DataCenterMonitor:
    def __init__(self, db_path="metrics.db"):
        self.db_path = db_path
        self.conn = None
        self._connect_db()
        self._create_table()
    
    def _connect_db(self):
        self.conn = sqlite3.connect(self.db_path)
    
    def _create_table(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS server_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                hostname TEXT NOT NULL,
                cpu_percent REAL,
                memory_percent REAL,
                memory_used_gb REAL,
                memory_total_gb REAL,
                disk_percent REAL,
                disk_used_gb REAL,
                disk_total_gb REAL,
                network_sent_mb REAL,
                network_recv_mb REAL
            )
        ''')
        self.conn.commit()
        print("[✓] Database initialized")
    
    def _get_disk_path(self):
        """Get a valid disk path for the current operating system"""
        system = platform.system()
        
        if system == "Windows":
            # For Windows, use the drive where the script is running
            try:
                # Try to get the current drive
                current_path = os.getcwd()
                drive = os.path.splitdrive(current_path)[0]
                if drive:
                    return drive + "\\"
                # Fallback to C:\
                return "C:\\"
            except:
                return "C:\\"
        else:
            # For Linux/macOS, use root
            return "/"
    
    def collect_metrics(self):
        # Get hostname
        try:
            if platform.system() == "Windows":
                hostname = os.environ.get('COMPUTERNAME', 'localhost')
            else:
                hostname = os.uname().nodename
        except:
            hostname = 'localhost'
        
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        
        # Memory metrics
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_used_gb = round(memory.used / (1024 ** 3), 2)
        memory_total_gb = round(memory.total / (1024 ** 3), 2)
        
        # Disk metrics - using safe path
        disk_path = self._get_disk_path()
        try:
            disk = psutil.disk_usage(disk_path)
            disk_percent = disk.percent
            disk_used_gb = round(disk.used / (1024 ** 3), 2)
            disk_total_gb = round(disk.total / (1024 ** 3), 2)
        except Exception as e:
            print(f"Warning: Could not get disk usage for {disk_path}: {e}")
            disk_percent = 0
            disk_used_gb = 0
            disk_total_gb = 0
        
        # Network metrics
        network = psutil.net_io_counters()
        network_sent_mb = round(network.bytes_sent / (1024 ** 2), 2)
        network_recv_mb = round(network.bytes_recv / (1024 ** 2), 2)
        
        metrics = {
            'timestamp': datetime.now().isoformat(),
            'hostname': hostname,
            'cpu_percent': cpu_percent,
            'memory_percent': memory_percent,
            'memory_used_gb': memory_used_gb,
            'memory_total_gb': memory_total_gb,
            'disk_percent': disk_percent,
            'disk_used_gb': disk_used_gb,
            'disk_total_gb': disk_total_gb,
            'network_sent_mb': network_sent_mb,
            'network_recv_mb': network_recv_mb
        }
        return metrics
    
    def save_metrics(self, metrics):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO server_metrics (
                timestamp, hostname, cpu_percent, memory_percent,
                memory_used_gb, memory_total_gb, disk_percent,
                disk_used_gb, disk_total_gb, network_sent_mb,
                network_recv_mb
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            metrics['timestamp'], metrics['hostname'],
            metrics['cpu_percent'], metrics['memory_percent'],
            metrics['memory_used_gb'], metrics['memory_total_gb'],
            metrics['disk_percent'], metrics['disk_used_gb'],
            metrics['disk_total_gb'], metrics['network_sent_mb'],
            metrics['network_recv_mb']
        ))
        self.conn.commit()
    
    def check_alerts(self, metrics):
        alerts = []
        if metrics['cpu_percent'] > 80:
            alerts.append(f"[ALERT] High CPU: {metrics['cpu_percent']}%")
        if metrics['memory_percent'] > 85:
            alerts.append(f"[ALERT] High Memory: {metrics['memory_percent']}%")
        if metrics['disk_percent'] > 90:
            alerts.append(f"[ALERT] High Disk: {metrics['disk_percent']}%")
        return alerts
    
    def generate_report(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                AVG(cpu_percent), MAX(cpu_percent),
                AVG(memory_percent), MAX(memory_percent),
                AVG(disk_percent), MAX(disk_percent),
                COUNT(*)
            FROM server_metrics
        ''')
        stats = cursor.fetchone()
        report = {
            'total_readings': stats[6] if stats[6] else 0,
            'avg_cpu': round(stats[0], 2) if stats[0] else 0,
            'max_cpu': round(stats[1], 2) if stats[1] else 0,
            'avg_memory': round(stats[2], 2) if stats[2] else 0,
            'max_memory': round(stats[3], 2) if stats[3] else 0,
            'avg_disk': round(stats[4], 2) if stats[4] else 0,
            'max_disk': round(stats[5], 2) if stats[5] else 0
        }
        return report
    
    def close(self):
        if self.conn:
            self.conn.close()
    
    def run_monitoring_cycle(self, interval_seconds=10, cycles=5):
        print("=" * 60)
        print("DATA CENTER MONITORING TOOL")
        print(f"Operating System: {platform.system()}")
        print(f"Starting monitoring: {cycles} cycles every {interval_seconds} seconds")
        print("=" * 60)
        
        for cycle in range(1, cycles + 1):
            print(f"\n[Cycle {cycle}/{cycles}]")
            print("-" * 40)
            metrics = self.collect_metrics()
            self.save_metrics(metrics)
            print(f"Server: {metrics['hostname']}")
            print(f"Time: {metrics['timestamp']}")
            print(f"CPU: {metrics['cpu_percent']}%")
            print(f"Memory: {metrics['memory_percent']}% ({metrics['memory_used_gb']} GB / {metrics['memory_total_gb']} GB)")
            print(f"Disk: {metrics['disk_percent']}% ({metrics['disk_used_gb']} GB / {metrics['disk_total_gb']} GB)")
            print(f"Network Sent: {metrics['network_sent_mb']} MB | Received: {metrics['network_recv_mb']} MB")
            
            alerts = self.check_alerts(metrics)
            if alerts:
                for alert in alerts:
                    print(alert)
            
            if cycle < cycles:
                print(f"\nWaiting {interval_seconds} seconds...")
                time.sleep(interval_seconds)
        
        print("\n" + "=" * 60)
        print("FINAL MONITORING REPORT")
        print("=" * 60)
        report = self.generate_report()
        print(f"Total readings: {report['total_readings']}")
        print(f"CPU - Average: {report['avg_cpu']}% | Max: {report['max_cpu']}%")
        print(f"Memory - Average: {report['avg_memory']}% | Max: {report['max_memory']}%")
        print(f"Disk - Average: {report['avg_disk']}% | Max: {report['max_disk']}%")
        self.close()
        print("\nMonitoring completed successfully.")


def main():
    monitor = DataCenterMonitor()
    try:
        monitor.run_monitoring_cycle(interval_seconds=10, cycles=5)
    except KeyboardInterrupt:
        print("\n\nMonitoring interrupted by user.")
        monitor.close()
        print("Connection closed successfully.")
    except Exception as e:
        print(f"\nError: {e}")
        monitor.close()


if __name__ == "__main__":
    main()

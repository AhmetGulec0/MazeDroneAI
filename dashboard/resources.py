"""Linux /proc measurements. Missing measurements remain None."""
import os
import time
from pathlib import Path

class Resources:
    def __init__(self):self.previous=None
    def snapshot(self):
        fields=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:]))
        total=sum(fields[:8]);idle=fields[3]+fields[4];cpu=None
        if self.previous:
            dt=total-self.previous[0]
            if dt>0:cpu=100*(1-(idle-self.previous[1])/dt)
        self.previous=(total,idle)
        mem={line.split(':')[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()}
        processes=[]
        for folder in Path('/proc').iterdir():
            if not folder.name.isdigit():continue
            try:
                cmd=(folder/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
                if not any(s in cmd for s in ('gz sim','gz-sim','px4','dashboard.app','tiny_worker','tinystories_worker','run_phase4.py','ollama')):continue
                status=(folder/'status').read_text().splitlines()
                rss=next((int(s.split()[1])*1024 for s in status if s.startswith('VmRSS:')),None)
                processes.append(dict(pid=int(folder.name),command=cmd[:240],rss_bytes=rss))
            except (OSError,ValueError,StopIteration):continue
        own=next((p['rss_bytes'] for p in processes if p['pid']==os.getpid()),None)
        return dict(source='LINUX_PROC_MEASURED',timestamp=time.time(),cpu_percent=cpu,memory_total_bytes=mem['MemTotal'],
                    memory_used_bytes=mem['MemTotal']-mem['MemAvailable'],backend_rss_bytes=own,processes=processes,gpu_percent=None)

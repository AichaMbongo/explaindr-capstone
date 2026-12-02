"""Dashboard routes."""

import platform
import os
from fastapi import APIRouter, Depends
from access_control import clinician, administrator
from database import get_dashboard_stats

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard", dependencies=[Depends(clinician)])
def dashboard():
    return get_dashboard_stats()


@router.get("/system-info", dependencies=[Depends(administrator)])
def system_info():
    """Returns hardware and deployment information."""
    import subprocess
    cpu_name = platform.processor() or "Unknown"
    ram_gb = "Unknown"

    if platform.system() == "Windows":
        # CPU: read from Windows registry
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            cpu_name = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
            winreg.CloseKey(key)
        except Exception:
            pass

        # RAM: use ctypes kernel32
        try:
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            mem = MEMORYSTATUSEX()
            mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
            ram_gb = round(mem.ullTotalPhys / (1024**3), 1)
        except Exception:
            pass

    elif platform.system() == "Linux":
        try:
            with open("/proc/cpuinfo") as f:
                for line in f:
                    if "model name" in line:
                        cpu_name = line.split(":")[1].strip()
                        break
            with open("/proc/meminfo") as f:
                for line in f:
                    if "MemTotal" in line:
                        ram_gb = round(int(line.split()[1]) / (1024**2), 1)
                        break
        except Exception:
            pass

    return {
        "cpu": cpu_name,
        "ram_gb": ram_gb,
        "gpu": "Not required (CPU-only inference)",
        "os": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "internet_required": False,
        "deployment_mode": "Local workstation",
    }

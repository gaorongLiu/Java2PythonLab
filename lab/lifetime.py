"""Tie Windows compiler and debug VM lifetimes to the code worker."""

import os


def bind_job():
    if os.name != "nt":
        return
    import ctypes as c
    from ctypes import wintypes as wt

    class Limits(c.Structure):
        _fields_ = [
            ("ProcessTime", c.c_int64),
            ("JobTime", c.c_int64),
            ("Flags", wt.DWORD),
            ("MinWS", c.c_size_t),
            ("MaxWS", c.c_size_t),
            ("Active", wt.DWORD),
            ("Affinity", c.c_size_t),
            ("Priority", wt.DWORD),
            ("Scheduling", wt.DWORD),
            ("IO", c.c_uint64 * 6),
            ("Memory", c.c_size_t * 4),
        ]

    kernel = c.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wt.HANDLE
    kernel.SetInformationJobObject.argtypes = [wt.HANDLE, c.c_int, c.c_void_p, wt.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    kernel.CloseHandle.argtypes = [wt.HANDLE]
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        return
    info = Limits()
    info.Flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    ok = kernel.SetInformationJobObject(job, 9, c.byref(info), c.sizeof(info))
    if not ok or not kernel.AssignProcessToJobObject(job, wt.HANDLE(-1)):
        kernel.CloseHandle(job)
    # Successful handle is deliberately held until worker process termination.

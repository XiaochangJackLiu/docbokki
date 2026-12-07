"""Serialize CLI processes using the identity of the shared Git directory."""

import os
from contextlib import contextmanager

from .identity import common_directory


@contextmanager
def locked(root):
    directory = common_directory(root)
    if os.name == "nt":
        with windows_mutex(directory):
            yield
    else:
        import fcntl

        fd = os.open(directory, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)


@contextmanager
def windows_mutex(directory):
    import ctypes
    from ctypes import wintypes

    # File identity, unlike a path, survives drive-letter case, junctions and linked worktrees.
    identity = directory.stat()
    if not identity.st_ino:
        raise OSError("cannot identify the common Git directory for locking")
    name = rf"Global\docbokki-{identity.st_dev:x}-{identity.st_ino:x}"
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.ReleaseMutex.argtypes = (wintypes.HANDLE,)
    kernel.ReleaseMutex.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.restype = wintypes.BOOL
    handle = kernel.CreateMutexW(None, False, name)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        result = kernel.WaitForSingleObject(handle, 0xFFFFFFFF)
        # Both WAIT_OBJECT_0 and WAIT_ABANDONED grant ownership. The caller then
        # checks the transaction journal, counters and register before changing data.
        if result not in (0, 0x80):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            yield
        finally:
            if not kernel.ReleaseMutex(handle):
                raise ctypes.WinError(ctypes.get_last_error())
    finally:
        kernel.CloseHandle(handle)

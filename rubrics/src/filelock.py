"""跨平台排他文件锁：POSIX 用 fcntl.flock，Windows 用 msvcrt.locking。

语义与 flock 对齐：锁随句柄关闭释放；blocking=False 时若锁被占用立即抛
BlockingIOError，调用方沿用原来的 try/except 写法即可。
rubrics 独立挂载，不依赖 scripts/，故与 scripts/filelock.py 保持同款实现。
"""
import errno
import sys
import time

if sys.platform == 'win32':
    import msvcrt

    def lock(handle, blocking=True):
        handle.seek(0)
        while True:
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                return
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLOCK):
                    raise
                if not blocking:
                    raise BlockingIOError('file lock is held by another process')
                time.sleep(0.2)
else:
    import fcntl

    def lock(handle, blocking=True):
        fcntl.flock(handle, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))

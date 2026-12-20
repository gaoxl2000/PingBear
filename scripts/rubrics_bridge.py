"""Isolated subprocess boundary avoids collisions with rubrics' standalone modules."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Windows 控制台默认 GBK：强制子进程 UTF-8，保证中文快照输入与上下文输出不乱码。
CHILD_ENV = dict(os.environ, PYTHONUTF8='1')


def context(task, stage=None):
    snapshot = {'project': 'research', 'task': task}
    if stage is not None:
        snapshot['stage'] = stage
    result = subprocess.run([sys.executable, '-B', str(ROOT / 'rubrics/src/bridge.py')],
                            input=json.dumps(snapshot, ensure_ascii=False),
                            capture_output=True, text=True, encoding='utf-8', timeout=30, check=True,
                            env=CHILD_ENV)
    return result.stdout.strip()


def refresh_attention():
    subprocess.run([sys.executable, '-B', str(ROOT / 'rubrics/src/activity.py')],
                   check=True, timeout=60, env=CHILD_ENV)

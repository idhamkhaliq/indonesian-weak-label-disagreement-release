#!/usr/bin/env python3
"""Verify THIS ZIP/package's SHA-256 manifest. Does not train or recalculate study results."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parents[1]
lines=(root/'SHA256SUMS').read_text(encoding='utf-8').splitlines()
issues=[]
for s in lines:
    if not s.strip() or s.startswith('#'):continue
    digest,rel=s.split('  ',1)
    f=root/rel
    if not f.is_file():issues.append('MISSING '+rel);continue
    calc=hashlib.sha256(f.read_bytes()).hexdigest()
    if calc!=digest:issues.append('MISMATCH '+rel)
print(f'CHECKED {len(lines)} inventory entries; issues={len(issues)}')
if issues:print('\n'.join(issues));sys.exit(1)
print('PACKAGE_FILE_INTEGRITY_PASS — not independent experiment replication')

"""Catalog and separately published, content-addressed icon data."""
import base64
import hashlib
import json
import os
import tempfile
from pathlib import Path

CATALOG = Path('payloads.json')
CATALOG_V2 = Path('payloads_v2.json')
ICONS = Path('icons.json')

def atomic_json(path, value):
    path = Path(path)
    fd, temporary = tempfile.mkstemp(prefix=path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

# Payload Manager keeps one slot per (id, source); the id must never change
# once published, or installed copies stop matching their catalog entry.
ID_MAX_LEN = 127  # RepoPayload.id is char[128] in Payload Manager

def payload_id(text):
    """Exact port of Payload Manager's slot_slug() (src/slot.c).

    Payload Manager derives this from `name` when an entry has no `id`, so the
    output must match it byte for byte: ASCII only, lowercase, runs of other
    bytes become one '-', '.' and '_' kept unless leading or after a '.',
    trailing '-', '.', '_' stripped, 'payload' if nothing is left.
    """
    out = []
    last_dash = True
    for byte in (text or '').encode('utf-8'):
        if len(out) >= ID_MAX_LEN:
            break
        c = chr(byte)
        if byte < 128 and c.isalnum():
            out.append(c.lower())
            last_dash = False
        elif c in '._' and out and out[-1] != '.':
            out.append(c)
            last_dash = False
        elif not last_dash:
            out.append('-')
            last_dash = True
    while out and out[-1] in '-._':
        out.pop()
    return ''.join(out) or 'payload'

def validate_id(value):
    """An explicit id must already be in normalized form, so Payload Manager
    stores it unchanged (slot keys are built from slot_slug(id))."""
    if not isinstance(value, str) or not value or payload_id(value) != value:
        raise ValueError(f'Invalid payload id {value!r}: use lowercase [a-z0-9._-], '
                         f'e.g. {payload_id(value if isinstance(value, str) else "")!r}')
    return value

def filename_stem(entry):
    """The part of an entry's mirrored file name before `_<version>.<ext>`.

    It stays what it was when the entry was added, so changing `name` (e.g. to
    a display name with spaces) never renames the entry's files. Renaming would
    break download URLs, split download stats, and stop Payload Manager
    versions before 0.6.0 (which match installed payloads by file name) from
    recognising installed copies. New entries fall back to the id.
    """
    base = (entry.get('filename') or '').rsplit('.', 1)[0]
    suffix = '_' + (entry.get('version') or '')
    if entry.get('version') and base.endswith(suffix) and len(base) > len(suffix):
        return base[:-len(suffix)]
    return entry.get('id') or payload_id(entry.get('name', ''))

def ensure_ids(payloads):
    """Give every entry an explicit id (derived from name, as Payload Manager
    does today) and reject invalid or duplicate ids. Mutates entries."""
    seen = {}
    for entry in payloads:
        if not entry.get('id'):
            entry['id'] = payload_id(entry.get('name', ''))
        validate_id(entry['id'])
        if entry['id'] in seen:
            raise ValueError(f"Duplicate payload id {entry['id']!r}: "
                             f"{seen[entry['id']]!r} and {entry.get('name')!r}")
        seen[entry['id']] = entry.get('name')
    return payloads

def load_catalog():
    # v2 is the only catalog that carries ids, so it is the source of truth.
    target = CATALOG_V2 if CATALOG_V2.exists() else CATALOG
    if not target.exists():
        return []
    with open(target, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if isinstance(data, dict):
        return data.get('payloads', [])
    return data

def legacy_entry(entry):
    """An entry as the legacy catalog (payloads.json) publishes it: no id, and
    no spaces in the name. A name with spaces (a v2 display name) is replaced
    by the file name stem, which is what older Payload Manager versions saw."""
    legacy = {k: v for k, v in entry.items() if k != 'id'}
    if ' ' in legacy.get('name', ''):
        legacy['name'] = filename_stem(entry)
    return legacy

def save_catalog(payloads):
    ensure_ids(payloads)
    atomic_json(CATALOG, [legacy_entry(p) for p in payloads])
    atomic_json(CATALOG_V2, {
        'name': 'PS5 Payloads',
        'icons_url': 'icons.json',
        'payloads': [{'id': p['id'], **{k: v for k, v in p.items() if k != 'id'}} for p in payloads],
    })

def load_icons():
    if not ICONS.exists():
        return {}
    return json.loads(ICONS.read_text(encoding='utf-8'))['icons']

def payload_icon(payload):
    return load_icons().get(payload.get('icon_key'))

def assign_icon(payload, data):
    if not data.startswith(('data:image/png;base64,', 'data:image/jpeg;base64,', 'data:image/svg+xml;base64,')) or len(data) > 12288:
        raise ValueError('Expected a bounded base64 PNG, JPEG or SVG icon')
    if not base64.b64decode(data.split(',', 1)[1], validate=True):
        raise ValueError('Empty icon data')
    key = hashlib.sha256(data.encode('ascii')).hexdigest()
    icons = load_icons()
    icons[key] = data
    # Publish image data before publishing catalog references to it.
    atomic_json(ICONS, {'icons': icons})
    payload.pop('icon', None)
    payload['icon_key'] = key

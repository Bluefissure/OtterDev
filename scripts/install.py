"""Install only the declared profile files. Keep one undo journal per change."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time


FILES = {
    'config.yml': 'config/config.example.yml',
    'mcp.json': 'config/mcp.example.json',
    'AGENTS.md': 'context/AGENTS.md',
    'RULES.md': 'context/RULES.md',
    'extensions/hc-subagents.ts': 'extensions/hc-subagents.ts',
}
DIRS = ('extensions', 'skills')
ROLES = ('default', 'smol', 'judge')


def check_path(path):
    if path.resolve() != path.absolute() or path.is_symlink():
        raise SystemExit(f'Refusing symlink or indirect path: {path}')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def current(path):
    check_path(path)
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_nlink != 1:
        raise SystemExit(f'Not a private regular file: {path}')
    return digest(path.read_bytes())


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def rollback(agent, journal, record, preview):
    removed = set()
    for name in reversed(FILES):
        if name not in record['changed']:
            continue
        path = agent / name
        if current(path) != record['installed'][name]:
            print('preserve (changed or removed)', path)
            continue
        old = record['changed'][name]
        if old is None:
            print('remove', path)
            removed.add(path)
            if not preview:
                path.unlink()
        else:
            backup = journal / name
            if current(backup) != old:
                raise SystemExit(f'Backup missing or damaged: {backup}')
            print('restore', path, 'from', backup)
            if not preview:
                atomic_write(path, backup.read_bytes())
    for name in DIRS:
        path = agent / name
        if name in record['created_dirs'] and path.is_dir() and not any(
                entry not in removed for entry in path.iterdir()):
            print('remove empty directory', path)
            if not preview:
                path.rmdir()
    if not preview:
        journal.rename(journal.with_suffix('.undone'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview', action='store_true')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--rollback', action='store_true', help='undo the latest changed installation')
    action.add_argument('--models', nargs=3, metavar=('DEFAULT', 'SMOL', 'JUDGE'))
    args = parser.parse_args()
    agent = Path(subprocess.check_output(['omp', '--profile', 'otter-dev', 'config', 'path'],
                                         text=True, timeout=20).strip())
    if not agent.is_absolute() or agent.parts[-3:] != ('profiles', 'otter-dev', 'agent'):
        raise SystemExit(f'Unexpected profile directory: {agent}')
    history = agent.parent / '.otter-dev-install'
    for path in [agent, history, *(agent / name for name in DIRS)]:
        check_path(path)
        if path.exists() and not path.is_dir():
            raise SystemExit(f'Expected directory: {path}')
    print('preview' if args.preview else 'apply', agent)
    # Lock the existing profile, not the repository. Preview never creates a lock file.
    lock = os.open(next(p for p in agent.parents if p.exists()), os.O_RDONLY)
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    latest = max((p for p in history.glob('*') if p.name.isdigit()), default=None)
    previous = {'installed': {}, 'models': {}}
    if latest:
        manifest = latest / 'manifest.json'
        check_path(manifest)
        previous = json.loads(manifest.read_text())
    if args.rollback:
        if latest:
            rollback(agent, latest, previous, args.preview)
        else:
            print('nothing to roll back')
        return

    roles = dict(zip(ROLES, args.models)) if args.models else previous['models']
    if not roles or any(not re.fullmatch(r'[\w.-]+/[\w./:-]+', m) for m in roles.values()):
        parser.error('first install requires --models DEFAULT SMOL JUDGE (provider/model)')
    if len({m.split('/')[0] for m in roles.values()}) != 1:
        parser.error('models.offline requires one provider for all roles')
    for name in ('config.yaml', '.mcp.json'):
        path = agent / name
        if path.exists() or path.is_symlink():
            raise SystemExit(f'Review alternate profile file first: {path}')

    data, changed, installed = {}, {}, dict(previous['installed'])
    created = [name for name in DIRS if not (agent / name).exists()]
    for name in created:
        print('mkdir', agent / name)
    for name, src in FILES.items():
        source = Path(src)
        check_path(source)
        data[name] = source.read_bytes()
        if name == 'config.yml':
            data[name] += ('\nmodelRoles: ' + json.dumps(roles) + '\n').encode()
        target = agent / name
        old, new = current(target), digest(data[name])
        if old == new:
            continue  # Identical pre-existing files do not become ours to delete.
        if old is not None and old != installed.get(name):
            raise SystemExit(f'Conflict; no files installed. Review local edits first: {target}')
        print('replace' if old else 'create', target)
        changed[name], installed[name] = old, new
    if not changed and not created:
        print('unchanged')
        return
    if args.preview:
        return

    agent.mkdir(parents=True, exist_ok=True)
    history.mkdir(exist_ok=True)
    journal = history / str(time.time_ns())
    with tempfile.TemporaryDirectory(dir=history) as staging:
        stage = Path(staging)
        for name, old in changed.items():
            if old:
                backup = stage / name
                backup.parent.mkdir(exist_ok=True)
                shutil.copyfile(agent / name, backup)
                if current(backup) != old:
                    raise SystemExit(f'Changed during backup: {name}')
        (stage / 'manifest.json').write_text(json.dumps(dict(
            models=roles, changed=changed, installed=installed, created_dirs=created), indent=2))
        stage.rename(journal)
    print('undo journal', journal)
    for name in created:
        (agent / name).mkdir()
    for name, old in changed.items():
        target = agent / name
        if current(target) != old:
            raise SystemExit(f'Changed during install: {target}; run --rollback')
        atomic_write(target, data[name])


if __name__ == '__main__':
    main()

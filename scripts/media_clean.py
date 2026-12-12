"""Manual download cleanup. Preview by default. Shared VM200 queue and path checks."""
import argparse
import contextlib
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import socket
import stat
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path('/mnt/usenet')
FOLDERS = ('incomplete', 'complete/movies', 'complete/tv', 'complete/default', 'complete/books')
PORTS = {'radarr': 7878, 'sonarr': 8989, 'whisparr': 6969}


class Refusal(RuntimeError):
    pass


def need(valid, reason):
    if not valid:
        raise Refusal(reason)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *unused):
        raise Refusal('Unexpected API redirect')


def local_api(port, route, headers=None, data=None):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (port, route),
                                 headers=headers or {}, data=data)
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with client.open(req, timeout=10) as response:
        need(200 <= response.status < 300, 'Unexpected API status')
        raw = response.read(16*1024*1024 + 1)
        need(len(raw) <= 16*1024*1024, 'Oversized response')
        return json.loads(raw) if raw else None


def arr(app, endpoint, data=None):
    root = 'VENUS' if app == 'whisparr' else 'HELIOS'
    key = ET.parse(Path('/etc')/root/'config'/app/'config.xml').findtext('ApiKey')
    need(key, 'Missing import configuration')
    return local_api(PORTS[app], '/api/v3/'+endpoint,
                     {'X-Api-Key': key, 'Content-Type': 'application/json'}, data)


def import_idle():
    for app in PORTS:
        q = arr(app, 'queue?page=1&pageSize=1')
        commands = arr(app, 'command')
        need(type(q['totalRecords']) is int and q['totalRecords'] == 0 and q['records'] == [],
             app+' has pending imports or an invalid queue')
        need(isinstance(commands, list) and
             all(c['status'] in ('completed', 'failed', 'aborted', 'cancelled') for c in commands),
             app+' is busy or command status is unknown')


def sab_query(mode):
    config = Path('/etc/HELIOS/config/sabnzbd/sabnzbd.ini').read_text()
    key = re.search(r'^api_key[ \t]*=[ \t]*(\S+)[ \t]*$', config, re.M)
    need(key, 'Missing SABnzbd configuration')
    opts = urllib.parse.urlencode(dict(mode=mode, output='json', apikey=key[1]))
    return local_api(8080, '/api?'+opts)[mode]


def sab_idle():
    validate_jobs(sab_query('queue'), sab_query('history'))


def validate_jobs(q, history):
    need(q['slots'] == [] and type(q['noofslots_total']) is int and q['noofslots_total'] == 0
         and q['status'] == 'Idle' and q['paused'] is False, 'Download queue is busy or paused')
    slots = history['slots']
    need(isinstance(slots, list) and type(history['noofslots']) is int
         and history['noofslots'] == len(slots)
         and all(row['status'] in ('Completed', 'Failed') for row in slots),
         'Postprocessing is active or history is incomplete')


def checked_path(root, raw):
    need(isinstance(raw, str) and raw and all(x.isprintable() for x in raw)
         and '\\' not in raw and not any(x.startswith('.') or x == '' for x in raw.split('/')),
         'Unsafe relative path')
    path = root/raw
    need(path.resolve(strict=True) == path and path.stat().st_dev == root.stat().st_dev,
         'Unexpected path, link or filesystem')
    return path


def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink)


def record(root, raw):
    path = checked_path(root, raw)
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) or (stat.S_ISREG(info.st_mode) and info.st_nlink == 1),
         'Special or multiply linked item requires review')
    return stamp(info)


def remove_one(root, raw, observed, *, directory=False):
    """Reopen every parent without following links, then unlink the checked name."""
    parts = checked_path(root, raw).relative_to(root).parts
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with contextlib.ExitStack() as stack:
        parent = None
        for part in (root, *parts[:-1]):
            parent = os.open(part, flags, dir_fd=parent)
            stack.callback(os.close, parent)
            need(os.fstat(parent).st_dev == observed[0], 'Directory moved to another device')
        info = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
        if directory:
            # Removing its children changes a directory's timestamps and link count.
            need(stat.S_ISDIR(info.st_mode) and stamp(info)[:3] == observed[:3], 'Directory changed')
            os.rmdir(parts[-1], dir_fd=parent)
        else:
            need(stat.S_ISREG(info.st_mode) and stamp(info) == observed, 'File changed since preview')
            os.unlink(parts[-1], dir_fd=parent)


def command(*args):
    return subprocess.check_output(args, stderr=subprocess.PIPE, text=True, timeout=90).strip()


def expected_disk():
    source = command('findmnt', '-sn', '--evaluate', '-M', str(ROOT), '-o', 'SOURCE')
    mount = command('findmnt', '-rn', '-M', str(ROOT), '-o', 'SOURCE,FSTYPE,FSROOT')
    need(ROOT.resolve(strict=True) == ROOT and ROOT.is_mount() and mount == source+' ext4 /'
         and stat.S_ISBLK(Path(source).stat().st_mode) and Path(source).stat().st_rdev == ROOT.stat().st_dev,
         'Expected download disk is missing')
    # Refuse a second filesystem even when a bind mount has the same st_dev.
    need(command('findmnt', '-rnR', '-M', str(ROOT), '-o', 'TARGET') == str(ROOT), 'Nested mount')


def downloads():
    expected_disk()
    entries = {}
    def incomplete(error):
        raise Refusal('Incomplete directory scan') from error
    for folder in FOLDERS:
        base = checked_path(ROOT, folder)
        need(base.is_dir(), 'Missing download folder')
        for here, dirs, names in os.walk(base, onerror=incomplete, followlinks=False):
            for name in dirs + names:
                raw = str((Path(here)/name).relative_to(ROOT))
                entries[raw] = record(ROOT, raw)
    return entries


def sab():
    query = '{{.State.Status}} {{.Id}} {{index .Config.Labels "com.docker.compose.project"}} {{range .Mounts}}{{if eq .Destination "/usenet"}}{{.Source}}{{end}}{{end}}'
    status, identity, project, mount = command('docker', 'inspect', '-f', query, 'sabnzbd').split()
    need(project == 'helios' and mount == str(ROOT) and re.fullmatch('[a-f0-9]{64}', identity),
         'Unexpected SABnzbd deployment')
    return status, identity


@contextlib.contextmanager
def protected_step():
    # Deliver interruptions once the Docker operation or unlink+count is complete.
    old = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM, signal.SIGHUP})
    try:
        yield
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old)


def stopped_cleanly(identity):
    result = command('docker', 'inspect', '-f',
                     '{{.State.ExitCode}} {{.State.OOMKilled}} {{if .State.Error}}error{{else}}ok{{end}}',
                     identity)
    need(result == '0 false ok', 'SABnzbd stop was not clean')


def restore_sab(identity, uncertain):
    deadline = time.monotonic()+70
    while True:
        state, current = sab()
        need(current == identity, 'SABnzbd changed. Inspect manually.')
        if not uncertain or state == 'exited' or time.monotonic() >= deadline:
            break
        time.sleep(2)
    if state == 'exited':
        command('docker', 'start', identity)
    for _ in range(30):
        if sab() == ('running', identity):
            try:
                if isinstance(sab_query('queue')['slots'], list):
                    return
            except (OSError, KeyError, ValueError, TypeError):
                pass
        time.sleep(2)
    raise Refusal('Verify SABnzbd. Previous running state or API readiness unconfirmed.')


def clean(plan):
    state, identity = sab()
    need(state == 'running', 'SABnzbd is stopped. Queue state is unknown. Leave stopped.')
    need(downloads() == plan, 'Candidates changed since preview')
    # A large download tree can take time. Sample the queues after the walk.
    import_idle()
    sab_idle()
    removed = 0
    uncertain = True
    try:
        with protected_step():
            command('docker', 'stop', '--time', '60', identity)
            need(sab() == ('exited', identity), 'SABnzbd stop unconfirmed')
            uncertain = False
        stopped_cleanly(identity)
        import_idle()
        need(downloads() == plan, 'Candidates changed during stop')
        for raw, info in sorted(plan.items(), key=lambda x: -x[0].count('/')):
            folder = stat.S_ISDIR(info[2])
            with protected_step():
                remove_one(ROOT, raw, info, directory=folder)
                removed += int(not folder)
    finally:
        try:
            with protected_step():
                restore_sab(identity, uncertain)
        finally:
            print('Confirmed file removals:', removed)


@contextlib.contextmanager
def maintenance_lock():
    fd = os.open('/run/homelab-docker-rebuild.lock', os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--yes', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    need(socket.gethostname() == 'docker', 'Wrong host')
    plan = downloads()
    print('Candidate files:', sum(stat.S_ISREG(s[2]) for s in plan.values()))
    for raw in sorted(plan):
        print(ascii(raw))
    if not args.apply or args.dry_run or not plan:
        print('Preview only. No changes.')
        return
    if not args.yes:
        need(sys.stdin.isatty() and input('Type CLEAN to remove these entries: ') == 'CLEAN',
             'No confirmation')
    with maintenance_lock():
        clean(plan)


def handle(entry):
    def interrupted(*args):
        raise InterruptedError()
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, interrupted)
    try:
        entry()
    except Refusal as error:
        sys.exit(str(error))
    except (Exception, KeyboardInterrupt) as error:
        sys.exit('Cleanup stopped. Verify service state. '+type(error).__name__)


if __name__ == '__main__':
    handle(main)

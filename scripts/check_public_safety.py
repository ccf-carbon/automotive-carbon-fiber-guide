"""Fail on private files, links, or common credential signatures in public inputs."""

import argparse
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess


ROOT = Path(__file__).resolve().parents[1]
HUGO_INPUTS = ('assets', 'config', 'content', 'data', 'i18n', 'layouts', 'static', 'themes')
PRIVATE_DIRS = {
    'site-analysis', 'reports', 'internal', 'private', 'private-drafts', 'release-checks',
    'screenshots', '.screenshots', '.aws', '.ssh', '.gnupg', '.codex', '.agents', '.trae',
    '.tmp', 'tmp', '__pycache__', 'node_modules',
}
PRIVATE_SUFFIXES = {
    '.csv', '.tsv', '.xlsx', '.xls', '.docx', '.pem', '.key', '.p12', '.pfx', '.jks',
    '.kdbx', '.zip', '.7z', '.tar', '.gz', '.log', '.tmp', '.bak', '.swp', '.orig', '.rej',
    '.sqlite', '.sqlite3', '.sql',
}
PUBLIC_SUFFIXES = {
    '.html', '.xml', '.json', '.txt', '.css', '.js', '.svg', '.ico', '.png', '.jpg',
    '.jpeg', '.gif', '.webp', '.avif', '.woff', '.woff2',
}
PRIVATE_FILENAMES = {
    '.npmrc', '.netrc', 'credentials.json', 'secrets.json', 'release-plan.json', '.hugo_build.lock',
}
TEXT_SUFFIXES = {'.html', '.xml', '.json', '.txt', '.css', '.js', '.svg', '.md', '.yaml', '.yml', '.toml'}
SECRET_PATTERN = (
    r'-----BEGIN ([A-Z0-9 ]+ )?PRIVATE KEY-----'
    r'|(AKIA|ASIA)[A-Z0-9]{16}'
    r'|gh[pousr]_[[:alnum:]]{36,}|github_pat_[[:alnum:]_]{40,}'
    r'|xox[baprs]-[[:alnum:]-]{20,}|sk_live_[[:alnum:]]{20,}'
    r'|AIza[[:alnum:]_-]{35}|sk-(proj-|svcacct-)[[:alnum:]_-]{40,}'
    r'|://[^/@[:space:]]+:[^/@[:space:]]{8,}@[^/[:space:]]+'
)
SECRET = re.compile(SECRET_PATTERN.replace('[:alnum:]', 'A-Za-z0-9').replace('[:space:]', r'\s'))


def git(*args, no_match_ok=False):
    result = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, check=False)
    if result.returncode != 0 and not (no_match_ok and result.returncode == 1):
        raise RuntimeError(f'git {args[0]} failed with status {result.returncode}')
    return result.stdout.decode('utf-8', errors='surrogateescape').split('\0')[:-1]


def private_path(path):
    path = PurePosixPath(path.lower())
    name = path.name
    if any(part in PRIVATE_DIRS or part in {'.git', '.gitmodules', '.git-credentials', '.gitconfig'}
           or part.startswith(('.env', '.dev.vars')) for part in path.parts):
        return True
    return (path.parts[0] in {'docs', 'public', 'resources'}
            or path.suffix in PRIVATE_SUFFIXES
            or name in PRIVATE_FILENAMES
            or (path.suffix in {'.md', '.json'} and 'audit' in name)
            or (path.suffix == '.json' and name.startswith('service-account')))


def check_index(errors):
    for entry in git('ls-files', '--stage', '-z'):
        header, path = entry.split('\t', 1)
        mode = header.split()[0]
        if private_path(path) or mode not in {'100644', '100755'}:
            errors.add(('unsafe tracked path or Git mode', path))
    for path in git('ls-files', '--cached', '--ignored', '--exclude-standard', '-z'):
        errors.add(('tracked file matches ignore rules', path))
    for path in git('grep', '--cached', '-I', '-l', '-z', '-E', '-e', SECRET_PATTERN, no_match_ok=True):
        errors.add(('possible credential in Git index', path))


def check_tree(root, errors, *, artifact=False):
    pending = [root]
    while pending:
        path = pending.pop()
        info = path.lstat()
        relative = path.relative_to(root).as_posix()
        label = relative if artifact else path.relative_to(ROOT).as_posix()
        private_artifact_name = artifact and (path.name.startswith('.') or path.name.lower() in {'config.json', 'env.json'})
        if path.is_symlink() or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            errors.add(('link or reparse point', label))
        elif path != root and (private_path(label) or private_artifact_name):
            errors.add(('private path', label))
        elif stat.S_ISDIR(info.st_mode):
            with os.scandir(path) as children:
                pending.extend(Path(child.path) for child in children)
        elif not stat.S_ISREG(info.st_mode) or (artifact and info.st_nlink > 1):
            errors.add(('non-regular or hard-linked file', label))
        elif artifact and path.suffix.lower() not in PUBLIC_SUFFIXES:
            errors.add(('unexpected Pages file type', label))
        elif path.suffix.lower() in TEXT_SUFFIXES and SECRET.search(path.read_text(encoding='utf-8', errors='replace')):
            errors.add(('possible credential in file', label))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', type=Path, help='Check a completed Hugo output instead of the source')
    options = parser.parse_args()
    errors = set()
    if options.artifact is not None:
        artifact = options.artifact.absolute()
        check_tree(artifact, errors, artifact=True)
        if not (artifact / 'index.html').is_file():
            errors.add(('missing Hugo home page', 'index.html'))
    else:
        check_index(errors)
        for name in (*HUGO_INPUTS, 'hugo.yaml', 'hugo.toml', 'hugo.json', 'config.yaml', 'config.toml', 'config.json'):
            path = ROOT / name
            if path.exists() or path.is_symlink():
                check_tree(path, errors)
    for category, name in sorted(errors):
        print(f'FAIL [{category}] {name!r}')
    if errors:
        return 1
    print('PASS: Pages artifact safety' if options.artifact else 'PASS: Git index and Hugo input safety')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

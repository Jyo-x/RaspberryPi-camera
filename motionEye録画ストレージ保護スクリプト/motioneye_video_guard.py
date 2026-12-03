#!/usr/bin/env python3
"""Safely cap motionEye video storage; never cleans anything outside MEDIA_DIR."""
from pathlib import Path
from datetime import datetime
import logging
import stat
import sys
import time

# IMPORTANT: Set this to the actual motionEye recording/media directory.
# motionEye's default media_path is usually /var/lib/motioneye.
MEDIA_DIR = Path('/var/lib/motioneye')

# Safety boundary. Keep this equal to MEDIA_DIR unless you intentionally
# configure a different, verified motionEye media directory.
SAFE_ROOT = Path('/var/lib/motioneye')

# 14 GiB limit; when exceeded, remove oldest recordings until <= 12 GiB.
MAX_BYTES = 14 * (1024 ** 3)
TARGET_BYTES = 12 * (1024 ** 3)

# Do not touch files modified in the last 10 minutes (likely active recordings).
MIN_FILE_AGE_SECONDS = 10 * 60

# First run in dry-run mode. After checking the log and correct media folder,
# change this to False to enable deletion.
DRY_RUN = True

# Only these video formats are eligible. Images, configs, databases, and logs
# are deliberately excluded.
VIDEO_EXTENSIONS = {
    '.mp4', '.m4v', '.mkv', '.avi', '.mov', '.3gp',
    '.h264', '.mjpeg', '.mpeg', '.mpg', '.ts', '.webm'
}

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)
log = logging.getLogger('motioneye-video-guard')


def validate_directory() -> Path:
    if not MEDIA_DIR.exists() or not MEDIA_DIR.is_dir():
        raise RuntimeError(f'Media directory does not exist or is not a directory: {MEDIA_DIR}')
    if MEDIA_DIR.is_symlink():
        raise RuntimeError(f'Refusing to use a symlink as MEDIA_DIR: {MEDIA_DIR}')
    if not SAFE_ROOT.exists() or not SAFE_ROOT.is_dir() or SAFE_ROOT.is_symlink():
        raise RuntimeError(f'SAFE_ROOT is missing, invalid, or a symlink: {SAFE_ROOT}')

    media = MEDIA_DIR.resolve(strict=True)
    safe = SAFE_ROOT.resolve(strict=True)
    if media != safe and safe not in media.parents:
        raise RuntimeError(
            f'Safety check failed: {media} is outside the allowed media root {safe}. '
            'Review MEDIA_DIR and SAFE_ROOT before running.'
        )
    if media == Path('/'):
        raise RuntimeError('Refusing to scan the filesystem root.')
    return media


def collect_video_files(root: Path):
    now = time.time()
    files = []
    total = 0

    # pathlib.rglob does not recurse through directory symlinks; symlink files
    # are explicitly excluded as well.
    for path in root.rglob('*'):
        try:
            if path.is_symlink() or not path.is_file():
                continue
            if path.suffix.lower() not in VIDEO_EXTENSIONS:
                continue
            st = path.stat()
            if not stat.S_ISREG(st.st_mode):
                continue
            size = st.st_size
            total += size
            if now - st.st_mtime >= MIN_FILE_AGE_SECONDS:
                files.append((st.st_mtime, size, path))
        except (FileNotFoundError, PermissionError, OSError) as exc:
            log.warning('Skipping unreadable or changing path %s: %s', path, exc)

    files.sort(key=lambda item: (item[0], str(item[2])))  # oldest first
    return total, files


def human_bytes(value: int) -> str:
    gib = value / (1024 ** 3)
    return f'{gib:.2f} GiB'


def main() -> int:
    try:
        root = validate_directory()
    except Exception as exc:
        log.error('Safety stop: %s', exc)
        return 2

    total, candidates = collect_video_files(root)
    log.info('Monitoring video directory: %s', root)
    log.info('Video files currently occupy %s; limit is %s.',
             human_bytes(total), human_bytes(MAX_BYTES))

    if total <= MAX_BYTES:
        log.info('Below limit. No files will be deleted.')
        return 0

    log.warning('Limit exceeded. Cleanup target: %s.', human_bytes(TARGET_BYTES))
    if DRY_RUN:
        log.warning('DRY_RUN=True: showing proposed deletions only; nothing will be deleted.')

    remaining = total
    deleted_count = 0
    planned_count = 0

    for _mtime, size, path in candidates:
        if remaining <= TARGET_BYTES:
            break
        planned_count += 1
        log.info('%s oldest video: %s (%s)',
                 'Would delete' if DRY_RUN else 'Deleting', path, human_bytes(size))
        if not DRY_RUN:
            try:
                path.unlink()
                deleted_count += 1
            except (FileNotFoundError, PermissionError, OSError) as exc:
                log.error('Could not delete %s: %s', path, exc)
                continue
        remaining -= size

    if DRY_RUN:
        log.warning('Dry-run complete. Proposed file count: %d; estimated result: %s.',
                    planned_count, human_bytes(remaining))
        log.warning('After reviewing the directory and proposed files, set DRY_RUN=False to enable deletion.')
    else:
        log.info('Cleanup complete. Deleted %d video files. Estimated remaining video usage: %s.',
                 deleted_count, human_bytes(remaining))

    if remaining > TARGET_BYTES:
        log.warning(
            'Could not reach target. Some files may be newer than %d minutes, '
            'or there may not be enough eligible video files.',
            MIN_FILE_AGE_SECONDS // 60,
        )
    return 0


if __name__ == '__main__':
    sys.exit(main())

"""GitHub release discovery, download verification and transactional Windows updates."""
import ctypes
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
from urllib.parse import quote, unquote, urlsplit
import uuid
import zipfile


USER_AGENT = "CastScreen-Updater"
TAG_PATTERN = re.compile(r"v?\d+(?:\.\d+){1,2}\Z")


def version_tag(tag):
    if not isinstance(tag, str) or not TAG_PATTERN.fullmatch(tag):
        raise ValueError("Invalid GitHub release version")
    return tag


def latest_release(owner, repo):
    """Use the public release redirect, independent of the GitHub API quota."""
    if not all(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.-]+", value) for value in (owner, repo)):
        raise ValueError("Invalid GitHub repository")
    base = f"https://github.com/{owner}/{repo}/releases"
    try:
        request = urllib.request.Request(base + "/latest", method="HEAD", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=15) as response:
            final_url = urlsplit(response.geturl())
        parts = unquote(final_url.path).strip("/").split("/")
        if (final_url.scheme != "https" or final_url.hostname != "github.com" or len(parts) != 5
                or [part.lower() for part in parts[:4]] != [owner.lower(), repo.lower(), "releases", "tag"]):
            raise ValueError("GitHub did not redirect to a release")
        tag = version_tag(parts[4])
        name = f"CastScreen-{tag if tag.startswith('v') else 'v' + tag}.zip"
        return {"tag_name": tag, "assets": [{"name": name, "browser_download_url":
                f"{base}/download/{quote(tag, safe='')}/{quote(name, safe='')}"}]}
    except (OSError, ValueError) as web_error:
        # Retain compatibility with repositories where the public redirect is unavailable.
        try:
            request = urllib.request.Request(f"https://api.github.com/repos/{owner}/{repo}/releases/latest",
                                             headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=15) as response:
                release = json.load(response)
            version_tag(release.get("tag_name"))
            return release
        except (OSError, ValueError) as api_error:
            raise RuntimeError(f"GitHub: {web_error}; API: {api_error}") from api_error


def validate_package(folder, tag):
    folder = Path(folder)
    if not (folder / "CastScreen.exe").is_file() or not (folder / "_internal").is_dir():
        raise ValueError("CastScreen.exe or its runtime is missing from the update")
    actual = (folder / "version.txt").read_text(encoding="utf-8-sig").strip()
    if actual.lstrip("v") != version_tag(tag).lstrip("v"):
        raise ValueError(f"Downloaded version {actual} does not match {tag}")


def download_release(url, tag):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != "github.com":
        raise ValueError("Update must be downloaded from GitHub")
    version_tag(tag)
    temporary = Path(tempfile.mkdtemp(prefix="CastScreenUpdate-"))
    try:
        archive = temporary / "update.zip"
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=60) as response, archive.open("wb") as file:
            shutil.copyfileobj(response, file, length=1024 * 1024)
        application = temporary / "app"
        with zipfile.ZipFile(archive) as package:
            for member in package.infolist():
                path = PurePosixPath(member.filename)
                if (path.is_absolute() or ".." in path.parts or "\\" in member.filename
                        or ":" in member.filename):
                    raise ValueError("Invalid path in update archive")
            package.extractall(application)
        validate_package(application, tag)
        archive.unlink()
        return application
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def wait_for_exit(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_bool, ctypes.c_uint32]
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel.WaitForSingleObject.restype = ctypes.c_uint32
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(0x00100000, False, pid)
    if not handle:
        if ctypes.get_last_error() == 87:  # process already exited
            return
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if kernel.WaitForSingleObject(handle, 60000) != 0:
            raise RuntimeError("CastScreen did not close for the update")
    finally:
        kernel.CloseHandle(handle)


def install_release(source, destination, tag, launch):
    """Stage the new directory, replace the old one, and restore it if launch fails."""
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    validate_package(source, tag)
    if source == destination or destination.parent == destination or not (destination / "CastScreen.exe").is_file():
        raise ValueError("Invalid CastScreen installation folder")
    stage = Path(tempfile.mkdtemp(prefix=".CastScreen-update-", dir=destination.parent))
    backup = destination.with_name(f".{destination.name}-previous-{uuid.uuid4().hex}")
    try:
        shutil.copytree(source, stage, dirs_exist_ok=True)
        validate_package(stage, tag)
        destination.replace(backup)
        try:
            stage.replace(destination)
            launch(destination / "CastScreen.exe")
        except Exception:
            if destination.exists():
                destination.replace(stage)
            backup.replace(destination)
            raise
        shutil.rmtree(backup, ignore_errors=True)
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def cleanup_download(folder):
    folder = Path(folder).resolve()
    if folder.parent != Path(tempfile.gettempdir()).resolve() or not folder.name.startswith("CastScreenUpdate-"):
        return
    time.sleep(4)
    for _ in range(10):
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return
        time.sleep(2)


def launch_updated_executable(exe, temporary):
    process = subprocess.Popen([str(exe), "--cleanup-update", str(temporary)], cwd=exe.parent,
                               creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS)
    time.sleep(3)
    if process.poll() is not None:
        raise RuntimeError("Updated CastScreen closed immediately")


def run_installer(source, destination, tag, pid):
    try:
        wait_for_exit(int(pid))
        install_release(source, destination, tag, lambda exe: launch_updated_executable(exe, Path(source).parent))
    except Exception as error:
        ctypes.windll.user32.MessageBoxW(None, str(error), "CastScreen update", 0x10)
        exe = Path(destination) / "CastScreen.exe"
        if exe.is_file():
            subprocess.Popen([str(exe)], cwd=exe.parent, creationflags=subprocess.CREATE_NO_WINDOW)

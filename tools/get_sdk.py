#!/usr/bin/env python3
"""Find the Steamworks SDK and unpack the parts GodotSteam builds against into godotsteam/sdk.

Valve only hands the SDK out after a Steamworks login, so this never downloads it.
"""
import argparse
import os
import re
import shutil
import sys
import webbrowser
import zipfile
from pathlib import Path

DOWNLOAD_PAGE = "https://partner.steamgames.com/downloads/list"
ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "godotsteam" / "sdk"
PARTS = ("sdk/public/", "sdk/redistributable_bin/")
# This branch is v4.20.1-gde, whose SendMessages call does not compile against SDK 1.65
PINNED_VERSION = "1.64"


def version_key(text):
	match = re.search(r"(\d+)\.?(\d+)?([a-z]?)", text)
	if not match:
		return None
	major, minor, letter = match.groups()
	if minor is None:
		# steamworks_sdk_164.zip means 1.64
		major, minor = major[0], major[1:]
	return (int(major), int(minor or 0), letter)


def version_name(key):
	return "{}.{:02d}{}".format(*key)


def dir_version(path):
	readme = path / "Readme.txt"
	if not readme.is_file():
		return None
	match = re.search(r"^v(\d+\.\d+[a-z]?)\b", readme.read_text(errors="replace"), re.M)
	return version_key(match.group(1)) if match else None


def zip_version(path):
	return version_key(path.stem.replace("steamworks_sdk_", "")) if path.stem.startswith("steamworks_sdk_") else None


def download_dirs():
	dirs = [Path.home() / "Downloads"]
	if os.name == "nt" and os.environ.get("USERPROFILE"):
		dirs.append(Path(os.environ["USERPROFILE"]) / "Downloads")
	# WSL: the Windows user's Downloads folder
	dirs += sorted(Path("/mnt/c/Users").glob("*/Downloads")) if Path("/mnt/c/Users").is_dir() else []
	return dirs


def candidates():
	env = os.environ.get("STEAMWORKS_SDK")
	if env:
		path = Path(env).expanduser()
		if path.is_file() and path.suffix == ".zip":
			yield path, zip_version(path) or version_key(path.stem) or (0, 0, "")
		elif path.is_dir():
			sdk = path / "sdk" if (path / "sdk").is_dir() else path
			yield sdk, dir_version(sdk) or (0, 0, "")
		else:
			print(f"STEAMWORKS_SDK={env} is neither a directory nor a zip, ignoring it")
	for folder in download_dirs():
		for path in folder.glob("steamworks_sdk_*.zip"):
			key = zip_version(path)
			if key:
				yield path, key


def installed():
	if (DEST / "public" / "steam" / "steam_api.h").is_file():
		return DEST
	return None


def extract(source):
	for part in ("public", "redistributable_bin"):
		if (DEST / part).is_symlink():
			(DEST / part).unlink()
		else:
			shutil.rmtree(DEST / part, ignore_errors=True)
	DEST.mkdir(parents=True, exist_ok=True)
	if source.is_dir():
		for part in ("public", "redistributable_bin"):
			shutil.copytree(source / part, DEST / part)
		shutil.copy2(source / "Readme.txt", DEST / "Readme.txt")
		return
	with zipfile.ZipFile(source) as archive:
		for member in archive.namelist():
			if not member.startswith(PARTS) and member != "sdk/Readme.txt":
				continue
			target = (DEST / member[len("sdk/"):]).resolve()
			if not target.is_relative_to(DEST.resolve()):
				raise SystemExit(f"refusing to extract {member} outside {DEST}")
			if member.endswith("/"):
				target.mkdir(parents=True, exist_ok=True)
				continue
			target.parent.mkdir(parents=True, exist_ok=True)
			with archive.open(member) as src, open(target, "wb") as dst:
				shutil.copyfileobj(src, dst)
	# zip files do not keep the execute bit, and Linux needs none for shared libraries


def ensure_sdk(version=None, open_page=False, force=False):
	wanted = version_key(version or PINNED_VERSION)
	current = installed()
	current_key = dir_version(DEST) if current else None
	if current and not force and (wanted is None or current_key == wanted):
		print(f"Steamworks SDK {version_name(current_key) if current_key else '(unknown version)'} already in {DEST}")
		return DEST

	found = [(key, path) for path, key in candidates() if wanted is None or key == wanted]
	if not found:
		what = f"Steamworks SDK {version_name(wanted)}" if wanted else "a Steamworks SDK"
		print(f"Could not find {what}.")
		print(f"Download it (Steamworks login required) from {DOWNLOAD_PAGE}")
		print("then put the zip in your Downloads folder, or set STEAMWORKS_SDK to the zip or its extracted folder.")
		if open_page:
			webbrowser.open(DOWNLOAD_PAGE)
		raise SystemExit(1)

	key, path = max(found, key=lambda item: item[0])
	print(f"Using Steamworks SDK {version_name(key)} from {path}")
	extract(path)
	return DEST


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--version", help="SDK version to use, e.g. 1.64 (default: newest found)")
	parser.add_argument("--open", action="store_true", help="open the Steamworks download page if no SDK is found")
	parser.add_argument("--force", action="store_true", help="replace an SDK already in godotsteam/sdk")
	args = parser.parse_args()
	ensure_sdk(args.version, args.open, args.force)


if __name__ == "__main__":
	main()

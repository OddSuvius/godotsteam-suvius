#!/usr/bin/env python3
"""Build GodotSteam and lay it out as addons/godotsteam under dist/.

python tools/build.py                        # linux and windows x86_64, debug and release
python tools/build.py --platform windows     # windows only (MSVC on Windows, mingw elsewhere)
"""
import argparse
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / ".venv"
DIST = ROOT / "dist" / "addons" / "godotsteam"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import get_sdk  # noqa: E402

PLATFORMS = {
	# platform: (addon folder, Steam library folder in the SDK, Steam library file)
	"linux": ("linux64", "linux64", "libsteam_api.so"),
	"windows": ("win64", "win64", "steam_api64.dll"),
}


def venv_python():
	return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def ensure_scons():
	if not venv_python().exists():
		print(f"Creating {VENV}")
		venv.create(VENV, with_pip=True)
	check = subprocess.run([venv_python(), "-c", "import SCons"], capture_output=True)
	if check.returncode != 0:
		subprocess.run([venv_python(), "-m", "pip", "install", "scons"], check=True)


def ensure_godot_cpp():
	if (ROOT / "godot-cpp" / "SConstruct").is_file():
		return
	subprocess.run(["git", "submodule", "update", "--init", "--depth", "1"], cwd=ROOT, check=True)


def scons(platform, target, jobs):
	command = [str(venv_python()), "-m", "SCons", f"-j{jobs}", f"platform={platform}", "arch=x86_64", f"target={target}"]
	if platform == "windows" and os.name != "nt":
		command.append("use_mingw=yes")
	print(" ".join(command))
	subprocess.run(command, cwd=ROOT, check=True)


def collect(platform, target):
	folder, sdk_folder, steam_library = PLATFORMS[platform]
	suffix = ".dll" if platform == "windows" else ".so"
	name = f"libgodotsteam.{platform}.{target}.x86_64{suffix}"
	built = list((ROOT / "bin").rglob(name))
	if not built:
		raise SystemExit(f"scons finished but {name} is not under bin/")
	out = DIST / folder
	out.mkdir(parents=True, exist_ok=True)
	shutil.copy2(max(built, key=lambda path: path.stat().st_mtime), out / name)
	shutil.copy2(get_sdk.DEST / "redistributable_bin" / sdk_folder / steam_library, out / steam_library)
	print(f"  {out / name}")


def copy_plugin():
	DIST.mkdir(parents=True, exist_ok=True)
	shutil.copy2(ROOT / "godotsteam.gdextension", DIST / "godotsteam.gdextension")
	plugin = ROOT / "plugin"
	if plugin.is_dir():
		shutil.copytree(plugin, DIST, dirs_exist_ok=True)


def main():
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument("--platform", nargs="+", choices=sorted(PLATFORMS), default=sorted(PLATFORMS))
	parser.add_argument("--target", nargs="+", choices=["template_debug", "template_release"], default=["template_debug", "template_release"])
	parser.add_argument("--sdk-version", help="Steamworks SDK version, e.g. 1.64 (default: newest found)")
	parser.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
	args = parser.parse_args()

	get_sdk.ensure_sdk(args.sdk_version)
	ensure_scons()
	ensure_godot_cpp()
	for platform in args.platform:
		for target in args.target:
			scons(platform, target, args.jobs)
			collect(platform, target)
	copy_plugin()
	print(f"Done: {DIST}")


if __name__ == "__main__":
	main()

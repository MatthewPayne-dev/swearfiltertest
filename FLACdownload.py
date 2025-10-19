import os
import sys
import zipfile
import urllib.request
import subprocess
import shutil

FLAC_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flac_bin")
FLAC_EXE = os.path.join(FLAC_FOLDER, "flac.exe")


def flac_exists():
    try:
        subprocess.run(["flac", "-h"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except FileNotFoundError:
        return os.path.exists(FLAC_EXE)


def download_flac():
    print("FLAC not found. Downloading...")
    url = "https://ftp.osuosl.org/pub/xiph/releases/flac/flac-1.3.4-win.zip"
    zip_path = os.path.join(os.path.dirname(__file__), "flac.zip")

    urllib.request.urlretrieve(url, zip_path)

    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        for f in zip_ref.namelist():
            if f.endswith("flac.exe"):
                zip_ref.extract(f, FLAC_FOLDER)
                extracted_path = os.path.join(FLAC_FOLDER, f)
                shutil.move(extracted_path, FLAC_EXE)

    os.remove(zip_path)
    print(f"FLAC downloaded to {FLAC_EXE}")


def add_flac_to_path():
    folder = os.path.dirname(FLAC_EXE)
    os.environ["PATH"] = folder + os.pathsep + os.environ.get("PATH", "")


if not flac_exists():
    download_flac()

add_flac_to_path()

# Test FLAC
try:
    subprocess.run(["flac", "-h"])
    print("FLAC is ready!")
except Exception as e:
    print("Something went wrong with FLAC:", e)

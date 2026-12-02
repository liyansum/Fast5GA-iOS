#!/usr/bin/env python3
"""Generate per-model carrier payload sets under App/CarrierPayloads/<dir>.

Sources:
  Pro15 - the repository's existing 15 Pro payloads (unchanged).
  Pro16 / Pro17 - Unicom_cn.ipcc from 运营商IPCC_73.0.zip.

Naming rule (same as the existing 15 Pro port): the device family in the
original overrides filenames (D83/D84/D37/D38 for 15 Pro, D93/... for 16 Pro,
V53/... for 17 Pro) is replaced with D73_D74_D27_D28 so the files match the
fixed target paths in carrier.rs.
"""
import hashlib
import io
import json
import plistlib
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAYLOADS = ROOT / "App" / "CarrierPayloads"
ZIP_PATH = Path(r"C:\Users\Yan\Downloads\Telegram Desktop\运营商IPCC_73.0.zip")

TARGET = "D73_D74_D27_D28"
ZIP_KEYS = {
    "Pro15": (None, "D83_D84_D37_D38"),
    "Pro16": ("iPhone16 73.0/Unicom_cn.ipcc", "D93_D94_D47_D48"),
    "Pro17": ("iPhone17 73.0/Unicom_cn.ipcc", "V53_V54_V57"),
}
BASE = "Payload/Unicom_cn.bundle/"
OVERLAY_KEYS = ["unicom_72.0.1.plist", "unicom_73.0.plist"]


def pri_version(data: bytes) -> str:
    """Read the PRI Revision field embedded in the DER file."""
    marker = b"PRI Revision"
    i = data.find(marker)
    if i < 0:
        raise ValueError("PRI Revision not found")
    rest = data[i + len(marker):]
    # after the marker: 9f a7 12 <len> <version bytes>
    m = re.match(rb"\x9f\xa7\x12(.)", rest)
    if not m:
        raise ValueError("PRI Revision TLV not found")
    n = m.group(1)[0]
    start = i + len(marker) + len(m.group(0))
    return rest[len(m.group(0)):][:n].decode("ascii")


def sha384(b: bytes) -> str:
    return hashlib.sha384(b).hexdigest()


def binary_plist(obj: dict) -> bytes:
    return plistlib.dumps(obj, fmt=plistlib.FMT_BINARY)


def main() -> int:
    if not ZIP_PATH.exists():
        print(f"missing source zip: {ZIP_PATH}", file=sys.stderr)
        return 1

    zf = zipfile.ZipFile(ZIP_PATH)
    # Pro15 is the reference set already in the repo; copy it verbatim.
    src15 = PAYLOADS / "Pro15"
    if not (src15 / "payloads.json").exists():
        print(f"missing reference payload set: {src15}", file=sys.stderr)
        return 1

    for model in ("Pro15", "Pro16", "Pro17"):
        out = PAYLOADS / model
        out.mkdir(parents=True, exist_ok=True)

        if model == "Pro15":
            # Reference set: leave byte-for-byte untouched.
            print(f"{model}: reference set, unchanged")
            continue

        # 1. original IPCC (shared by all models)
        shutil.copy2(src15 / "Unicom_cn_73.0_original.ipcc", out / "Unicom_cn_73.0_original.ipcc")
        shutil.copy2(src15 / "original_ipcc.json", out / "original_ipcc.json")

        # 2. the three "extra" files that only preserve bundle validity
        for name in ("unicom_carrier.plist", "unicom_common_signature.plist", "unicom_Info.plist"):
            shutil.copy2(src15 / name, out / name)

        zip_name, original_key = ZIP_KEYS[model]
        inner = zipfile.ZipFile(io.BytesIO(zf.read(zip_name)))
        pri = inner.read(BASE + f"overrides_{original_key}.der.pri")
        (out / "unicom.der.pri").write_bytes(pri)

        # The PRI carries its own revision string. Use it as the single source
        # of truth for all plists; never hardcode a different version.
        version = pri_version(pri)

        overrides = plistlib.loads(inner.read(BASE + f"overrides_{original_key}.plist"))
        overrides["DerPriFileName"] = overrides["DerPriFileName"].replace(original_key, TARGET)
        overrides["DerPriFileVersion"] = version
        (out / "unicom_overrides.plist").write_bytes(binary_plist(overrides))

        signature = plistlib.loads(
            inner.read(BASE + f"signatures/overrides_{original_key}.plist")
        )
        signature = {k.replace(original_key, TARGET): v for k, v in signature.items()}
        (out / "unicom_signature.plist").write_bytes(binary_plist(signature))

        # overlays: reuse the repository's modified overlays, set the PRI's own version
        for name in OVERLAY_KEYS:
            plist = plistlib.loads((src15 / name).read_bytes())
            plist["DerPriFileVersion"] = version
            (out / name).write_bytes(binary_plist(plist))

        print(f"{model}: PRI revision {version}")

        # 3. manifest
        manifest = {}
        for path in sorted(out.iterdir()):
            if path.name in ("payloads.json", "original_ipcc.json"):
                continue
            if not path.is_file():
                continue
            b = path.read_bytes()
            manifest[path.name] = {"size": len(b), "sha384": sha384(b)}
        (out / "payloads.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
        )
        print(f"{model}: {len(manifest)} files in manifest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Offline parity check against the supplied batch script's frozen operation plan."""
import hashlib, json, plistlib, zipfile, io, re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
base = root / "App" / "CarrierPayloads"
MODELS = {
    "Pro15": "6bec2675e57b65327b396c0306f80e60e434552c4de52aed79174b0cd58ecdc8199a223b726e90610b3a7383ec4d7524",
    "Pro16": "0dc4b2189de62952c63179118f433fa981be8cb1a46ebcd80d0b38176d2999d9039062b7e1e9f40392c23ef1e73ba2bb",
    "Pro17": "a95ef13fa1bc53c76215c11c0b4a14cfbab75f5e4dd2ea553266affdf1acd1dabd7d44b824ce78b2d70cd9b8abcb16fd",
}
SUPPORTED_VERSIONS = {"6.0.161", "6.0.164"}


def pri_version(data: bytes) -> str:
    """Read the authoritative PRI Revision from the DER payload itself."""
    m = re.search(rb"PRI Revision\x9f\xa7\x12\x07([0-9.]+)", data)
    if not m:
        raise AssertionError("PRI Revision not found in der.pri")
    return m.group(1).decode("ascii")
traversal = "../" * 6 + "var/mobile/Library/Carrier Bundles/iPhone/Unicom_cn.bundle/overrides_D73_D74_D27_D28.der.pri"

for model, pri_hash in MODELS.items():
    r = base / model
    manifest = json.loads((r / "payloads.json").read_text())
    for name, entry in manifest.items():
        b = (r / name).read_bytes()
        assert len(b) == entry["size"], f"{model}/{name}"
        assert hashlib.sha384(b).hexdigest() == entry["sha384"], f"{model}/{name}"

    pri = (r / "unicom.der.pri").read_bytes()
    assert hashlib.sha384(pri).hexdigest() == pri_hash, model
    version = pri_version(pri)
    assert version in SUPPORTED_VERSIONS, f"{model}: unexpected PRI revision {version}"
    for name in ["unicom_72.0.1.plist", "unicom_73.0.plist"]:
        p = plistlib.loads((r / name).read_bytes())
        assert p["DerPriFileVersion"] == version, f"{model}/{name}: plist {p['DerPriFileVersion']} != der.pri {version}"
        assert p["DataIndicatorOverrideForNRMmwave"] == "NRCA", f"{model}/{name}"
        assert p["DerPriFileName"] == traversal, f"{model}/{name}"
        assert p["Show5GStandaloneSwitch"] is True and p["ShowVoNRSwitch"] is True, f"{model}/{name}"
        assert "DataIndicatorOverrideForLTE" not in p, f"{model}/{name}"

    overrides = plistlib.loads((r / "unicom_overrides.plist").read_bytes())
    assert overrides["DerPriFileVersion"] == version, model
    assert overrides["DerPriFileName"] == "overrides_D73_D74_D27_D28.der.pri", model

    raw = (r / "Unicom_cn_73.0_original.ipcc").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "54b8895eec8e815830d6587d6500fdd11a34c6ed4522b4490e74801435f845c6", model
    z = zipfile.ZipFile(io.BytesIO(raw)); assert z.testzip() is None, model
    original = json.loads((r / "original_ipcc.json").read_text())
    for name, entry in original["files"].items():
        b = z.read("Payload/Unicom_cn.bundle/" + name)
        assert len(b) == entry["size"] and hashlib.sha384(b).hexdigest() == entry["sha384"], f"{model}/{name}"

info = plistlib.loads((root / "App" / "Info.plist").read_bytes())
assert "_remotepairing-pairable-host._tcp" in info["NSBonjourServices"]
assert "_remotepairing._tcp" in info["NSBonjourServices"]
assert info["CFBundleDisplayName"] == "开启5GA"
print("PASS: 3 model payload sets, per-model PRI hashes, Overlay fields, original IPCC and pairing metadata")

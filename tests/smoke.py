"""Verify catalog artifacts and representative routing with the actual binary matcher."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    p.add_argument("--sing-box", default="sing-box")
    args = p.parse_args()
    root = args.directory
    catalog = json.loads((root / "lists.json").read_text())
    manifest = json.loads((root / "manifest.json").read_text())
    items = catalog["domain_lists"] + catalog["categories"]
    assert len(items) == len(manifest["lists"]) == len({i["id"] for i in items})
    for item in items:
        name = item["id"].removeprefix("rsr_")
        assert item["format"] == "srs" and item["source_name"]
        assert item["url"] == f'{catalog["base_url"]}/{name}.srs'
        assert (item in catalog["categories"]) == name.endswith("_ip")
        for file in manifest["lists"][name]["files"].values():
            assert sha256((root / file["path"]).read_bytes()).hexdigest() == file["sha256"]

    def check(name, target, wanted):
        result = subprocess.run([args.sing_box, "rule-set", "match", "-f", "binary",
                                 str(root / f"{name}.srs"), target],
                                capture_output=True, check=True, text=True)
        assert ("match rules." in (result.stdout + result.stderr)) == wanted, (name, target, result.stdout)

    for host in ("youtube.com", "music.youtube.com", "youtubei.googleapis.com",
                 "rr1---sn-test.googlevideo.com", "i.ytimg.com", "s.ytimg.com"):
        check("youtube", host, True)
    for host in ("gvt1.com", "gvt2.com", "play.googleapis.com", "notyoutube.com", "googlevideo.com.example.org"):
        check("youtube", host, False)
    for host in ("gosuslugi.ru", "www.sberbank.ru", "test.gvt1.com",
                 "arbitrary-project.pages.dev", "arbitrary-bucket.amazonaws.com"):
        check("universal", host, False)
    check("universal", "youtube.com", True)
    check("ai_all", "chatgpt-async-webps-prod-test-1.webpubsub.azure.com", True)
    check("ai_all", "unrelated.webpubsub.azure.com", False)
    check("essential_ip", "149.154.160.1", True)
    check("essential_ip", "2001:67c:4e8::1", True)
    check("essential_ip", "1.1.1.1", False)
    check("extended_ip", "149.154.160.1", False)
    check("extended_ip", "1.1.1.1", False)
    print(f"OK: {len(items)} catalog entries and routing checks")


if __name__ == "__main__":
    main()

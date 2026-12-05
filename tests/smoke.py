"""Check the single tile, its separate IP attachment, and effective matches."""
import argparse
from hashlib import sha256
from ipaddress import ip_network
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--sing-box", default="sing-box")
    args = parser.parse_args()
    root = args.directory
    catalog = json.loads((root / "lists.json").read_text())
    manifest = json.loads((root / "manifest.json").read_text())
    domain, = catalog["domain_lists"]
    subnet, = catalog["categories"]
    assert domain["id"] == "rsr_universal" and domain["same_as_ip"] == [subnet["id"]]
    assert subnet["id"] == "rsr_service_ip"
    for item, fmt, filename in [
        (domain, "srs", "universal.srs"), (subnet, "lst", "service_ip_ipv4.lst")
    ]:
        assert item["format"] == fmt and item["file"] == filename
        assert item["url"] == f'{catalog["base_url"]}/{filename}'
    assert manifest["catalog_tiles"] == 1 and set(manifest["lists"]) == {"universal", "service_ip"}
    for entry in manifest["lists"].values():
        for file in entry["files"].values():
            assert sha256((root / file["path"]).read_bytes()).hexdigest() == file["sha256"]

    plain = (root / subnet["file"]).read_text().splitlines()
    cidrs = json.loads((root / "service_ip.json").read_text())["rules"][0]["ip_cidr"]
    assert plain and plain == sorted(v for v in cidrs if ip_network(v).version == 4)

    def check(name, target, wanted):
        result = subprocess.run([args.sing_box, "rule-set", "match", "-f", "binary",
                                 str(root / f"{name}.srs"), target],
                                capture_output=True, check=True, text=True)
        assert ("match rules." in (result.stdout + result.stderr)) == wanted, (name, target, result.stdout)

    for host in (
        "youtube.com", "music.youtube.com", "youtubei.googleapis.com", "rr1---sn-test.googlevideo.com",
        "r1---sn-2x3abcde.googlevideo.com", "i.ytimg.com", "yt3.googleusercontent.com",
        "t.me", "telegram.org", "graph.whatsapp.com", "mmg.whatsapp.net", "instagram.com",
        "video.fbcdn.net", "threads.net", "x.com", "video.twimg.com", "spotify.com", "audio-ak-spotify-com.akamaized.net",
        "chatgpt.com", "claude.ai", "gemini.google.com", "openrouter.ai",
        "chatgpt-async-webps-prod-test-1.webpubsub.azure.com", "midjourney.com", "runwayml.com",
        "github.com", "codeload.github.com", "raw.githubusercontent.com", "ghcr.io", "example.github.io",
        "results-receiver.actions.githubusercontent.com", "productionresultssa13.blob.core.windows.net",
        "github-production-repository-file-5c1aeb.s3.amazonaws.com", "capcut.com", "mon-sg.capcutapi.com",
        "adobe.com", "figma.com", "canva.com", "meduza.io", "zona.media", "theins.ru",
        "news.audio-junction.site", "feeds.transistor.fm", "media.transistor.fm", "audio.transistor.fm",
        "nopravilno.libsyn.com", "libolibo.ru", "podcasts.apple.com", "amp-api.podcasts.apple.com",
        "applehosted.podcasts.apple.com", "itunes.apple.com", "api.podcastindex.org", "fyyd.de", "gpodder.net",
        "pocketcasts.com", "overcast.fm", "castbox.fm", "feeds.acast.com", "sphinx.acast.com",
        "traffic.megaphone.fm", "traffic.omny.fm", "www.omnycontent.com", "cdn.simplecast.com",
        "rss.art19.com", "content.rss.com", "mcdn.podbean.com", "episodes.captivate.fm",
        "test.mave.digital", "feeds.soundcloud.com", "podcasters.amazon.com", "music.amazon.com",
        "dts.podtrac.com", "pdrl.fm", "podcastsconnect.apple.com",
    ):
        check("universal", host, True)
    for host in (
        "play.google.com", "play.googleapis.com", "play-fe.googleapis.com", "playgateway-pa.googleapis.com",
        "playstoregatewayadapter-pa.googleapis.com", "lh3.googleusercontent.com", "a.gvt1.com", "a.gvt2.com",
        "reddit.com", "i.redd.it", "redditmedia.com", "www.redditstatic.com",
        "twitch.tv", "ttvnw.net", "tiktok.com", "tiktokcdn.com", "p16-tiktokcdn-com.akamaized.net",
        "discord.com", "media.discordapp.net", "signal.org", "opencode.ai", "huggingface.co", "hf.co",
        "gosuslugi.ru", "arbitrary-project.pages.dev", "arbitrary-bucket.amazonaws.com",
        "arbitrary.blob.core.windows.net", "unrelated.webpubsub.azure.com", "googlevideo.com.example.org",
        "apple.com", "apps.apple.com", "music.apple.com", "buy.itunes.apple.com",
        "icloud.com", "itunes.apple.com.example.org",
    ):
        check("universal", host, False)
    for address in ("149.154.160.1", "2001:67c:4e8::1", "31.13.64.1", "57.136.0.1"):
        check("service_ip", address, True)
    for address in ("1.1.1.1", "8.8.8.8"):
        check("service_ip", address, False)
    print("OK: one tile, two linked files, service matches and direct exclusions")


if __name__ == "__main__":
    main()

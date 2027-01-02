"""Manage referenceroom.org from the reference-room checkout.

uv run host.py site             # inspect DNS, certificate, bucket and CDN
uv run host.py site --apply     # provision, initially closed; repeat after DNS validation
uv run host.py send             # compare files
uv run host.py send --apply     # upload the site, with index.html last
uv run host.py site --open      # publish after reviewing the staged site
uv run host.py site --shut      # require authentication and disable preview access
"""
# /// script
# requires-python = ">=3.12"
# dependencies = ["boto3>=1.40"]
# ///
import argparse
import hashlib
import os
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "wikikit" / "src"))
os.environ["AWS_PROFILE"] = "personal"  # the Reference Room's own AWS account
from wikikit.site.hosting import Host, OPEN, SHUT

DOMAIN = "referenceroom.org"
# Never upload the checkout itself (Git, scripts, credentials).
PUBLIC = (
    "assets/book.svg", "assets/anthon.jpg", "assets/britannica.jpg",
    "assets/GentiumPlus-Regular.woff2", "assets/GentiumPlus-Italic.woff2",
    "assets/GentiumPlus-OFL.txt", "assets/anthon.txt", "assets/britannica.txt",
    "assets/titles.js", "room.js", "room.css", "robots.txt", "sitemap.xml", "index.html",
)
TYPES = {".svg": "image/svg+xml", ".jpg": "image/jpeg", ".woff2": "font/woff2",
         ".txt": "text/plain", ".xml": "application/xml", ".js": "text/javascript",
         ".css": "text/css", ".html": "text/html"}


def upload(host, apply):
    host.bucket()  # verifies the ownership tag, with host.apply disabled
    files = {key: (ROOT / key).read_bytes() for key in PUBLIC}
    if not all(files.values()):
        sys.exit("Empty site file")
    remote = {}
    for page in host.s3.get_paginator("list_objects_v2").paginate(Bucket=host.store):
        remote.update({obj["Key"]: obj["ETag"].strip('"') for obj in page.get("Contents", [])})
    changed = [key for key, data in files.items()
               if hashlib.md5(data, usedforsecurity=False).hexdigest() != remote.get(key)]
    print(f"{len(changed)} of {len(files)} files to send", *changed, sep="\n  ")
    if not apply or not changed:
        return
    distribution = host.find_distribution()
    for key in changed:
        kind = TYPES[Path(key).suffix]
        if kind.startswith("text/"):
            kind += "; charset=utf-8"
        host.s3.put_object(Bucket=host.store, Key=key, Body=files[key],
                           ContentType=kind, CacheControl="no-cache")
    if distribution:
        host.cf.create_invalidation(DistributionId=distribution["Id"], InvalidationBatch={
            "Paths": {"Quantity": 1, "Items": ["/*"]}, "CallerReference": uuid.uuid4().hex})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["site", "send"])
    flags = parser.add_mutually_exclusive_group()
    for name in ("apply", "open", "shut"):
        flags.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    if args.action == "send" and (args.open or args.shut):
        parser.error("Use site to change access")
    host = Host(apply=args.action == "site" and (args.apply or args.open or args.shut),
                static_domain=DOMAIN)
    if args.action == "send":
        upload(host, args.apply)
    elif args.open:
        if not host.find_distribution():
            sys.exit("No distribution yet")
        host.own(host.s3.get_bucket_tagging(Bucket=host.store)["TagSet"], DOMAIN)
        for key in PUBLIC:
            host.s3.head_object(Bucket=host.store, Key=key)
        if input(f"Type {DOMAIN} to publish: ") != DOMAIN:
            sys.exit("No change")
        host.pages_function(OPEN)
    elif args.shut:
        host.pages_function(SHUT)
    else:
        host.everything(None)


if __name__ == "__main__":
    main()

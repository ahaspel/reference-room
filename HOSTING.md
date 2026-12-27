# Hosting referenceroom.org

The library uses Route 53, an ACM certificate in us-east-1, CloudFront and
a private S3 bucket. The www address redirects to the bare domain.
Title search runs entirely in the browser.

Run commands from the reference-room checkout with uv, AWS credentials
and a sibling checkout of wikikit that supports Host(static_domain=...).
The site itself needs only the files listed in `host.py`.

## Update the site

1. If the articles changed, run `uv run --no-project refresh.py` with
   britannica-edition and anthon-edition alongside this checkout. The script
   reads each book’s local data/derived/download export. Check the article
   counts and the diff before publishing.
2. Open index.html locally and try searching for Achilles.
3. Run `uv run host.py send` to compare the files with S3.
4. Run `uv run host.py send --apply` to upload changes and invalidate the
   CloudFront cache. On a live site this publishes immediately. No files
   are deleted. Add any new public assets to PUBLIC in host.py.
5. Check https://referenceroom.org/ and run the comparison again.

## Infrastructure and access

`uv run host.py site` inspects the AWS resources. The command with
`--apply` creates missing resources. A new site starts closed. If DNS
validation is pending, check the nameservers at the registrar and repeat
the provisioning command once ACM issues the certificate. CloudFront
and the IPv4 and IPv6 aliases for both hostnames depend on it.

After uploading the files and checking the distribution, run
`uv run host.py site --open` and enter the domain when prompted.
`uv run host.py site --shut` closes access at CloudFront without
deleting the distribution or the files. Allow time for edge changes
to propagate.

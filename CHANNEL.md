# NewLuxo Tizen 5.5 preview update channel

This is an opt-in preview channel, including published prereleases. Draft releases, other Tizen targets, invalid packages, downgrades and different bytes under an existing version are excluded. The initial package is an updater preview, not a fully tested release.

TV-Store source: https://raw.githubusercontent.com/zardan77-sketch/NewLuxo-downloads/main/repository.json.signed

Approved repository ID: io.github.zardan77.newluxo
Signing key fingerprint (SHA-256 SPKI): 78a45249c743f2f6ab7f89e226cb5d21e914139cad846b4138e9bfa0444cc76b

Setup requires Apps2Samsung once: arm TV-Store with the original Samsung author certificate, approve the source/fingerprint, then send sources to TV. In TV-Store approve source and select the NewLuxo package. Enable automatic updates only for NewLuxo. Closed-store update is experimental and depends on firmware boot service support. No automatic downgrade; never uninstall to resolve a certificate mismatch without explicit consent. Do not expose the SDB relay to the internet.

Publisher workflow runs on published release, daily, and manual dispatch, but requires a repository signing secret NEWLUXO_CATALOG_KEY. The public key is pinned, and the private key must never be committed. The initial signed manifest expires after seven days unless refreshed. Automatic TV installation and reachability without VPN still require physical TV testing.

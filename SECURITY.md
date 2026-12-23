# Security

Report a problem privately through **Security → Report a vulnerability** on this repository. Please do not open a public issue.

**Do not send the location of any real mine or minefield** through this repository, publicly or privately. Report it to the police (122 in Egypt) or the nearest armed forces unit, and stay away from it.

- **Nothing leaves the machine.** The only network use is `terrain.fetch`, which a normal installation never calls: it downloads one public elevation tile over HTTPS and refuses it unless its SHA-256 matches.
- **The planning room is local.** It listens on 127.0.0.1, answers only requests addressed to `localhost` or `127.0.0.1` with no foreign origin (which stops DNS rebinding and cross-site requests), serves a fixed list of files, and accepts two actions with JSON of at most 4 KB, every field checked. It writes nothing to disk and has no accounts, so it must not be put on a shared network.
- **Your files are read as data.** Maps and results have size and point limits; numbers must be finite; a bad line is named, not guessed at. Nothing is evaluated or unpickled.
- **The page** has a content policy that allows only its own scripts, styles, pictures and fonts. All text is inserted as text.
- **Supply chain.** Two runtime dependencies. Workflow actions are pinned to commits, tokens are read-only except where a release needs to attach files, and the offline kit checks the SHA-256 of every file before installing. Those sums find damage; to know a kit is genuine, compare the zip with `SHA256SUMS` on the release page.

# Payload requests

This mirror is the official repository for [Payload Manager](https://github.com/itsPLK/ps5-payload-manager).
It is kept small on purpose: payloads here are updated automatically and offered to every Payload Manager
user, so each one has to be safe to install and keep up to date without anyone checking it by hand.

Please read the rules below before opening a request.

## Rules

1. **An ELF or BIN payload.** Not a standalone app or package (`.pkg`).
2. **Open source**, with stable (non-pre-release) releases on GitHub or Gitea, and one clearly
   identifiable payload file per release. Releases that contain only pre-releases can't be tracked.
   The payload must be built from its source: no prebuilt binaries or libraries committed to the
   repository, other than the PS5 payload SDK and its official library packages, or an unmodified
   release binary of another open-source project with its source and checksums included or linked.
3. **Actively maintained.**
4. **No duplicates.** A payload isn't added if one already in the mirror does essentially the same
   thing, unless that one is no longer maintained.
5. **No piracy-oriented tools.**
   - Not accepted: payloads that download, browse or install packages from the internet
     (URLs, link lists, online sources), and payloads that convert, repack or edit game dumps and
     fake packages.
   - Fine: payloads that install or mount packages from the user's own local storage or own network
     share, and enablers like kstuff that let any package run, homebrew included.
6. **No account manipulation.** No faking a PSN sign-in, changing account IDs or activation, or
   getting around account linking. These can cause problems on a legitimately signed-in account.
7. **No payload managers or autoloaders.** They conflict with Payload Manager's own autoload.
8. **No surprises in the background.** Nothing that downloads from the internet in the background,
   persistently modifies system or app files, or deletes system or app data (for example browser data
   that the WebKit Autoloader relies on) unless the user clearly turns it on first.
9. **Don't touch Payload Manager's or the autoloaders' files.** Payloads must not change anything in
   `/data/pldmgr/` (installed payloads, settings, autoload list), `/data/ps5_autoloader/` or
   `/mnt/usb*/ps5_autoloader/`. Editing them directly can break or corrupt that data, or stop
   payloads from loading automatically. If your payload needs to work with Payload Manager, open an
   issue in the [Payload Manager repository](https://github.com/itsPLK/ps5-payload-manager/issues)
   and ask for an API instead.
10. **Useful on its own.** Helper services that only other homebrew uses aren't added, unless a
    payload in the mirror needs them. Their code can usually be built into the homebrew that needs it.

Payloads already in the mirror may be removed if they stop being maintained or break these rules.
Payloads that were added before these rules were introduced may be exempt from some of them.

Even if a payload meets every rule, it may not be added. If it isn't, you can still offer it to
Payload Manager users through your own repository: see
[Custom Repositories](https://github.com/itsPLK/ps5-payload-manager/blob/main/CUSTOM_REPOSITORIES.md).
Users can add it as a custom source.

## What to include in a request

- Link to the **releases page** (GitHub or Gitea).
- Which **release file** is the payload, if a release has more than one.
- A **short description** (one line).
- A **category**: `System & Jailbreak`, `Loaders`, `Games`, `Files & Saves`, `Networking & Servers`,
  `Monitoring & Debugging` or `Utilities & Tools`.
- **Requirements and conflicts**, e.g. needs kstuff, can't run together with another payload.
- Optional: an **icon** URL.

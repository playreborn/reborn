<p align="center">
  <img src="docs/assets/banner.png" alt="Reborn: a native, open-source game client" width="100%">
</p>

<p align="center">
  <a href="https://github.com/playreborn/reborn/actions/workflows/ci.yml"><img src="https://github.com/playreborn/reborn/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/playreborn/reborn/releases/latest"><img src="https://img.shields.io/github/v/release/playreborn/reborn?include_prereleases&label=release&color=ff8a00" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux-5b4b8a" alt="Platforms: Windows and Linux">
  <img src="https://img.shields.io/badge/written%20in-Rust-b7410e?logo=rust" alt="Written in Rust">
  <a href="#license"><img src="https://img.shields.io/badge/license-GPL--3.0%20%2F%20MIT%20%2F%20Apache--2.0-3b3355" alt="License"></a>
</p>

<p align="center">
  <b>A native, open-source client for your Steam library.</b><br>
  Written from scratch in Rust. Fast, small, no embedded browser, no bloat.<br>
  Your account, your licenses, your games, on Valve's servers, with a client
  you can read, build and change yourself.
</p>

<p align="center">
  <a href="https://github.com/playreborn/reborn/releases/latest"><b>Download</b></a> ·
  <a href="#what-works-02">Features</a> ·
  <a href="#roadmap">Roadmap</a> ·
  <a href="docs/shim/PROGRESS.md">Shim progress</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

> [!WARNING]
> **Alpha.** Installing, updating and playing work on Windows and Linux, but
> expect rough edges. If you can, try it with a secondary Steam account first.

> [!NOTE]
> Reborn is not affiliated with, endorsed by or sponsored by Valve Corporation.
> Steam is a trademark of Valve Corporation.

## Why Reborn?

- **Native and light.** No web views and no bundled browser: a Rust daemon,
  a small desktop app and a command line tool.
- **Open and readable.** Every line is public. Protocol behaviour is backed
  by recorded traffic and cited sources, never by guesswork.
- **Your real account.** Reborn uses your real login, licenses and Valve's
  servers. It replaces the client, never the platform.
- **Built to last.** The long-term goal: run your games, including
  Steamworks games, without the official client installed at all.

## What works (0.2)

- Sign in with password and Steam Guard (code or approval in the mobile app);
  the login is kept in your system's keyring.
- Your library, with install, update, verify, resume and uninstall, using Reborn's own
  download engine and the Steam library format.
- Play: native games start directly; on Linux, Windows-only games run
  through an installed Proton build.
- Friends with online status and current game, your own status, friend
  requests (send and accept) and one-to-one chat.
- A desktop app, a background service and a command line tool.

Most games still need the **official Steam client running in the
background**, because they talk to it through Steamworks. See the
[changelog](CHANGELOG.md) for all known limitations.

## What comes next

- QR-code sign-in, game details, group chats.
- Run Steamworks games **without the official Steam client** through Reborn's
  own `steamclient` replacement. Progress: [`docs/shim/PROGRESS.md`](docs/shim/PROGRESS.md).

## Install

Download the archive for your system from
[Releases](https://github.com/playreborn/reborn/releases), unpack it and
start `reborn` (`reborn.exe` on Windows). Keep the three programs in the same
folder: the app starts the background service `rebornd` from there.

On Linux you need a desktop with a keyring that offers the Secret Service
API (for example GNOME Keyring or KWallet), and Vulkan or OpenGL drivers.

## What Reborn will never do

Bypass DRM or Steam Guard, fabricate game ownership, unlock achievements,
farm cards, run trading bots, or ship Valve code or assets. See
[AGENTS.md § 2](AGENTS.md#2-red-lines-never-cross-these).

## Roadmap

| Milestone | Goal | Status |
| --- | --- | --- |
| M0 | CLI: login and list owned games | ✅ done |
| M1 | CLI: download and verify a game with our own content engine | ✅ done |
| M2 | Daemon + Iced GUI → **0.1** | ✅ done |
| M3 | Friends and chat → 0.2 | ✅ done |
| M4 | `steamclient` replacement for singleplayer games → 0.3 | 🔨 in progress |
| M5 | Multiplayer (lobbies, Steam networking) | |
| M6 | Workshop, store browsing, polish → **1.0** | |

The full plan (German) is in [`docs/plan.md`](docs/plan.md).

## Building

Requires a current stable Rust toolchain ([rustup](https://rustup.rs)).
On Windows you also need the Visual Studio C++ Build Tools.

```sh
cargo build --workspace
cargo run -p reborn-cli -- --help
cargo run -p rebornd      # background daemon
cargo run -p reborn       # desktop app (starts rebornd if needed)
```

The desktop app starts the `rebornd` binary next to it, and `cargo run -p
reborn` does not rebuild that binary. After changing daemon or engine code,
run `cargo build --workspace` (and stop a running daemon with
`cargo run -p reborn-cli -- daemon shutdown`) so the app does not start an
old daemon.

## Contributing

Contributions are very welcome, including compatibility reports and
translations that need no programming at all. AI-assisted contributions are
welcome too, as long as you have run and reviewed every line. Start with
[CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).

## License

- Applications and core crates (`rebornd`, `reborn-cli`, `reborn-core`,
  `reborn-platform`, `reborn-ipc`): [GPL-3.0-or-later](LICENSE-GPL).
- Protocol and format crates (`reborn-proto`, `reborn-formats`, `reborn-cm`,
  `reborn-content`): [MIT](LICENSE-MIT) OR [Apache-2.0](LICENSE-APACHE), at your option.

Each crate's `Cargo.toml` states its license. The Reborn logo and banner in
[`docs/assets`](docs/assets) are original artwork made for this project.

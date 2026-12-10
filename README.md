# GodotSteam Suvius'

A fork of [GodotSteam](https://codeberg.org/godotsteam/godotsteam) (GDExtension) that fixes the
Steam networking bindings, so SteamNetworkingSockets lanes and batched sends work from GDScript.
Everything else is upstream GodotSteam; its [documentation](https://godotsteam.com/) applies.

Branches: `main` follows upstream's `gdextension` branch (Steamworks SDK 1.65). `v4.20.1-fixes` is
the same fixes on `v4.20.1-gde` (SDK 1.64).

## What differs from upstream

- `sendMessages` sends the real payload. It used to allocate `sizeof(Variant)` bytes, point the
  message at the Variant instead of the bytes, and release every message before sending it.
  It now copies each `PackedByteArray`, lets Steam take ownership, frees its temporary array, and
  returns one result per message.
- `sendMessages` takes a trailing `lane: int = 0`, applied to every message in the call. Existing
  calls are unchanged.
- `receiveMessagesOnConnection` and `receiveMessagesOnPollGroup` report each message's `lane`.
- Config options passed to `createListenSocket*` and `connect*` no longer leak, no longer hand Steam
  dangling string pointers, and no longer send bools or other Variants to Steam as pointers.
- `getConfigValue` no longer has Steam write over a `PackedByteArray` object.
- `convertPingLocationToString` no longer overflows its stack buffer; ping location arguments
  shorter than 512 bytes are rejected instead of read past.
- `configureConnectionLanes` checks its array sizes and accepts empty arrays as "all equal";
  negative counts in `getConnectionRealTimeStatus` and the receive functions are rejected.
- `setCertificate`, `getCertificateRequest`, `getFakeIP`, `sendMessageToConnection` and
  `getDetailedConnectionStatus` return what Steam actually reported.
- The `configureConnectionLanes` docs had the priority order backwards: lower numbers are sent first.
- The Steam overlay works under Godot's Vulkan renderer on Windows when the game is not launched by
  Steam: auto-init sets `ENABLE_VK_LAYER_VALVE_steam_overlay_1=1` before the display server starts.
- `steam/initialization/processes/initialize_on_startup` is on by default, because the overlay can only
  attach under Vulkan when Steam starts before the window. Turn it off to start Steam yourself, without
  the overlay under Vulkan.
- `steamInit` and `steamInitEx` return the existing result when Steam has already started, instead of
  starting it a second time, so auto-init and a manual call can be used together.
- Embedded callbacks work with auto-init: they connect once the main loop starts.
- Every setting's initial value is its real default, so export keeps a value you set to `true`.

## Building

You need Python 3, git, and a C++ toolchain (GCC or Clang on Linux; MSVC on Windows, or mingw-w64
to build the Windows library from Linux).

```
python tools/get_sdk.py --open
python tools/build.py
```

The result is in `dist/addons/godotsteam`, with the matching Steam API libraries next to each build.
`build.py` takes `--platform linux windows`, `--target template_debug template_release` and
`--sdk-version`. On this branch it defaults to SDK 1.64.

### Steamworks SDK

The Steamworks SDK is never included here. Download it yourself from
[partner.steamgames.com/downloads/list](https://partner.steamgames.com/downloads/list) (Steamworks
login required). `tools/get_sdk.py` finds it in `$STEAMWORKS_SDK` (a folder or a zip), in
`godotsteam/sdk`, or as `steamworks_sdk_*.zip` in your Downloads folder, and extracts only
`sdk/public` and `sdk/redistributable_bin` into `godotsteam/sdk`, which git ignores.

## Credits and license

GodotSteam is by GP Garcia, Chris Ridenour, and
[contributors](https://godotsteam.com/contribute/contributors), and this fork keeps their history.
Upstream: [codeberg.org/godotsteam/godotsteam](https://codeberg.org/godotsteam/godotsteam).
Documentation: [godotsteam.com](https://godotsteam.com/).

MIT license, unchanged from upstream: see `license.md`.

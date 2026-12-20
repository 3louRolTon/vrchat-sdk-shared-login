# VRChat SDK Shared Login

**Sign in once, share your session across Unity projects.**

A community Unity Editor extension that stores a copy of your verified VRChat SDK session in the Linux system keyring. Projects without their own saved login can restore that session and let the SDK validate it normally.

## Install with ALCOM or Creator Companion

Add this **VPM repository URL** in your package manager's repository settings:

```text
https://raw.githubusercontent.com/3louRolTon/vrchat-sdk-shared-login/main/index.json
```

1. In ALCOM or VCC, open **Settings > Packages** and add the repository URL.
2. Open **Manage Project** for a trusted Unity project and add **VRChat SDK Shared Login**.
3. Open Unity, then **VRChat SDK > Show Control Panel**, and sign in normally if necessary.
4. Wait for `Verified session saved in the system keyring` in the Console.
5. Install the package in another trusted project and open Unity. When no local login exists, the SDK panel opens to validate the restored session.

Protocol URL for clients that support it:

```text
vcc://vpm/addRepo?url=https%3A%2F%2Fraw.githubusercontent.com%2F3louRolTon%2Fvrchat-sdk-shared-login%2Fmain%2Findex.json
```

To include the package in new ALCOM projects, add it to a custom avatar or world template. Updating the package is handled by the package manager.

## Compatibility

| Component | Support |
| --- | --- |
| Operating system | **Linux only**, with `libsecret-1.so.0` and a running, unlocked Secret Service keyring, such as GNOME Keyring |
| Unity | Tested with **2022.3.22f1** |
| VRChat SDK | Tested with **3.10.6**, Release API environment |
| Project type | Avatar projects tested; uses the shared Base SDK |
| ALCOM / VCC | Standard VPM package and repository format |
| Windows / macOS | Session sharing is currently unsupported; installing through VCC does not add Windows keyring support |

The package does not modify SDK files. It uses SDK credential methods and resets one private SDK initialization flag when restoring a session. SDK updates may require compatibility changes.

## Controls

Open **Tools > VRChat Session**:

| Command | Behavior |
| --- | --- |
| Enable and Retry | Enable sharing, retry keyring access, and open the SDK panel |
| Disable Sharing | Stop sharing for this Linux user's Unity Editor preferences |
| Forget Shared Session | Disable sharing and delete the keyring copy |
| Show Status | Show enabled, SDK login, local credential, operation and error flags; no credentials |

An existing project's saved login takes precedence, including when it belongs to a different account. Expired local credentials require a normal SDK login. Rejected or expired shared sessions also require normal login and 2FA.

SDK logout disables sharing when the extension observes the transition. If closing Unity immediately after logout, use **Disable Sharing** first. **Forget Shared Session** removes only the shared keyring item; it does not sign out other projects or revoke the session on VRChat's servers.

## Session storage and trust

The shared item contains authentication cookies and account identifiers, not your password. The extension sends no credentials to a helper service, writes no plaintext session files, and does not log tokens. The SDK's own credential storage remains unchanged.

Only install this extension in projects whose Editor scripts and packages you trust. Code running as your desktop user may access your unlocked keyring; the keyring does not isolate Unity projects from each other. Unlock prompts and keyring failures leave normal SDK login available.

Package ID: `dev.veole.shared-vrc-session`. The ID and keyring schema are retained from the local prototype so existing installations remain compatible.

## Development and releases

The package lives at the repository root. To use a checkout locally, add a Unity package dependency pointing at its folder, or run:

```sh
python3 install.py /path/to/your/unity-project
```

The installer backs up `Packages/manifest.json` before adding the dependency.

Tests require Python 3.9+ and either system Mono (`mono-mcs`, `mono-runtime`) or Unity's Mono toolchain. Set `UNITY_MONO_ROOT` when it is not found automatically.

```sh
python3 Tests/session_behavior.py
python3 Tests/secret_store_smoke.py
python3 Tests/package_release.py
```

The keyring smoke test uses a unique temporary item and deletes it afterwards. It does not read or modify your shared VRChat session. CI runs it in a separate disposable keyring. Behavior tests use SDK/editor doubles; they do not replace integration testing in Unity.

For a release, update `package.json`'s version and release asset URL, update `CHANGELOG.md`, commit to `main`, and push a matching `vX.Y.Z` tag. GitHub Actions runs tests, creates a reproducible ZIP with `package.json` at its root, publishes the release assets, then adds the version and `zipSHA256` to `index.json`. Older versions remain listed. Do not remove published release assets or reuse release tags.

This is an unofficial community extension and is not affiliated with VRChat Inc.

## По-русски

Пакет позволяет использовать одну сессию SDK между доверенными Unity-проектами на Linux. Добавьте URL VPM-репозитория выше в ALCOM/VCC, установите пакет в нужные проекты и один раз войдите в SDK. В другом проекте без сохранённого входа сессия восстановится автоматически. Пароль пакет не сохраняет; сессия хранится в системной связке ключей. Windows и macOS пока не поддерживаются.

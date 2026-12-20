# VRChat SDK Shared Login

**English** | [Русский](README.ru.md)

Share your VRChat SDK login across trusted Unity projects on Linux. Sign in once; projects without their own saved login can restore the session from your system keyring.

## Installation

Add this VPM repository URL to ALCOM or VRChat Creator Companion:

```text
https://raw.githubusercontent.com/3louRolTon/vrchat-sdk-shared-login/main/index.json
```

Open your project's package manager and install **VRChat SDK Shared Login**. Include it in an ALCOM template to install it automatically in new projects.

## Usage

1. Open **VRChat SDK > Show Control Panel** and sign in normally.
2. Wait for `Verified session saved in the system keyring` in the Console.
3. Install the package in another trusted project and open Unity. If that project has no saved login, the SDK validates the restored session automatically.

An existing project's login takes precedence. Expired sessions require a normal SDK login, including 2FA.

## Controls

Open **Tools > VRChat Session**:

- **Enable and Retry** — enable sharing, retry keyring access and open the SDK panel.
- **Disable Sharing** — stop sharing across this user's Unity editors.
- **Forget Shared Session** — disable sharing and remove the shared keyring item.
- **Show Status** — show sharing and login status without exposing credentials.

SDK logout disables sharing when observed. Use **Disable Sharing** before logging out and immediately closing Unity. Forgetting the shared session does not sign out other projects or revoke the session on VRChat's servers.

## Requirements

- Linux, `libsecret-1.so.0`, and an unlocked Secret Service keyring, such as GNOME Keyring.
- Unity Editor with VRChat SDK Base installed. No specific SDK version is required by the package manifest; SDK API changes may affect compatibility.

Windows and macOS session sharing are currently unsupported.

## Session storage

Authentication cookies are stored in the system keyring. The package does not save passwords, log tokens, or send credentials to a helper service. Existing SDK credential storage is unchanged.

Install only in projects with trusted Editor scripts and packages: programs running as your desktop user may access your unlocked keyring. The extension does not modify SDK files, but uses SDK APIs and one private initialization flag.

An unofficial community extension, not affiliated with VRChat Inc. [MIT license](LICENSE).

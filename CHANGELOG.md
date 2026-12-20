# Changelog

## 0.1.2

- Add separate English and Russian README files.
- Remove Python tests, the local installer and standalone build scripts from the repository.
- Keep release packaging inside GitHub Actions.
- Remove the minimum SDK version constraint; require VRChat SDK Base with `*`.

## 0.1.1

- First public VPM release as **VRChat SDK Shared Login**.
- Install and update through a repository URL in ALCOM or VRChat Creator Companion.
- Share verified SDK sessions between trusted Unity projects using Linux Secret Service.
- Preserve existing project logins and update the shared copy when the SDK's 2FA cookie changes.
- Provide enable, disable, forget, and status commands under Tools > VRChat Session.
- Keep the original package ID and keyring schema compatible with the local 0.1.0 prototype.
- Add reproducible release archives, package-listing validation, and automated behavior tests.

## 0.1.0

- Local prototype, tested with Unity 2022.3.22f1 and VRChat SDK 3.10.6 on Linux.

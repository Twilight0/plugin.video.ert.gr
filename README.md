# ERTflix addon for Kodi

ERTflix video addon for Kodi using the free guest ERTflix service. It does not
require an ERTflix account or sign-in.

This addon is not published by or endorsed by ERT.

Original author: **Twilight0**

This repository is a maintained derivative of the original
[ERTflix Kodi addon by Twilight0](https://github.com/Twilight0/plugin.video.ert.gr).

## Requirements

- Kodi 21 or newer
- `inputstream.adaptive` 2.6.0 or newer
- `script.module.inputstreamhelper` 0.5.0 or newer
- A Widevine CDM available for the Kodi device

`inputstream.adaptive` and `script.module.inputstreamhelper` are declared as
required dependencies in `addon.xml`. Kodi normally installs them
automatically when the ERTflix ZIP is installed.

The addon uses InputStream Adaptive for DASH playback and InputStream Helper
to check/download the Widevine CDM for DRM-protected streams.

## Install from ZIP

1. Download or copy
   `plugin.video.ert.gr-5.1.1.zip` to the Kodi device.
2. In Kodi, open **Settings → System → Add-ons**.
3. Enable **Unknown sources** if Kodi requests it.
4. Go to **Add-ons → Install from zip file**.
5. Browse to the ZIP and select it.
6. Wait for the **Add-on installed** notification.
7. Open **Add-ons → Video add-ons → ERTflix**.

Kodi should install the required dependencies automatically. If dependency
installation fails:

1. Open **Add-ons → Download → VideoPlayer InputStream**.
2. Install **InputStream Adaptive**.
3. Open **Add-ons → Download → Program add-ons**.
4. Install **InputStream Helper**.

The exact repository menu names can differ by Kodi version.

## Install on LibreELEC

Copy the ZIP from the development computer to `/storage`:

```sh
scp plugin.video.ert.gr-5.1.1.zip root@LibreELEC:/storage/
```

In Kodi:

1. Open **Settings → System → Add-ons**.
2. Enable **Unknown sources**.
3. Open **Add-ons → Install from zip file**.
4. Browse to `/storage`.
5. Select `plugin.video.ert.gr-5.1.1.zip`.

## Upgrade an existing installation

Install the new ZIP through **Install from zip file**. Kodi should replace the
existing ERTflix addon.

If Kodi reports an installation conflict:

1. Uninstall the existing ERTflix addon.
2. Restart Kodi.
3. Install `plugin.video.ert.gr-5.1.1.zip`.

Do not delete Kodi's add-on data unless the problem persists after a clean
reinstall.

## Build the ZIP

From the repository root:

```sh
make zip
```

The target reads the version from `addon.xml`, creates a clean staging
directory, excludes tests/Git/cache/nested ZIP files, validates the archive,
and writes `plugin.video.ert.gr-5.1.1.zip`.

Run:

```sh
make clean
```

to remove the generated ZIP and staging directory.

## Troubleshooting

- **Addon fails to load:** check `kodi.log` for `plugin.video.ert.gr`.
- **InputStream Adaptive missing:** install it from Kodi's official repository.
- **Widevine unavailable:** run InputStream Helper and install the Widevine CDM
  for the device architecture.
- **No video:** verify that the device is in Greece or can access ERTflix
  content.
- **Old version remains:** uninstall ERTflix, restart Kodi, and install the
  new ZIP.

## License

The addon is distributed under [GNU GPL version 3](LICENCES/GPL-3.0-only).

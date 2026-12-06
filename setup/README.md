# My setup: two Sony BRAVIA VU31 TVs

Two Sony BRAVIA VU31 sets (Google TV 14, Realtek, build `UKR1.240726.001`), cleaned with this repo and
running its launcher with the Gotham theme. Based on [`examples/sony-bravia-vu31`](../examples/sony-bravia-vu31/debloat.txt)
and the hotkey notes in [`examples/sony-bravia-vu3/README.md`](../examples/sony-bravia-vu3/README.md).

Nothing was uninstalled: every package below is disabled for user 0 and can be turned back on.

## What is disabled

| List | What |
|---|---|
| [`batch1.txt`](batch1.txt) | Sony promos, store demo and help; Google feedback, Play Games, partner setup, calendar sync, print spooler, partner auto-installs, legacy gallery |
| [`batch2.txt`](batch2.txt) | Privacy Sandbox ad services, Chromecast, Alexa, the Ambient screensaver |
| [`batch3.txt`](batch3.txt) | The setup wizard (setupwraith) |

Kept on purpose: Google Assistant, AirPlay, every streaming app, firmware updates, Live TV and HDMI
(`com.android.tv`, `com.realtek.*`), the Sony input menu (smartui) and the remote services.

Apply one list (debugging on, the TV on the same network):

```bash
TV_HOST=<tv ip> tools/disable.sh setup/batch1.txt
```

## Launcher

`launcher/app/src/main/res/values/config.xml` carries:

- a 7-app dock: Netflix, Prime Video, YouTube, JioHotstar, Zee5, Airtel Xstream, SonyLIV. The second TV has
  MX Player (`com.mxtech.videoplayer.television`) instead of Xstream: swap that line before building for it;
- Live TV (`com.android.tv`) hidden from the grid and opened from the Inputs menu, Eco Dashboard hidden;
- the remote's hotkeys kept working: see below.

## Remote hotkeys (Netflix, YouTube, Prime Video, SonyLIV, JioHotstar)

On this firmware Realtek's key receiver hands every app button to the stock Google TV home (launcherx), so
with launcherx disabled the buttons do nothing. The fix is the one from the VU3 notes: keep launcherx enabled and
let the launcher's Home helper send its home screen on to the new launcher, with key filtering off so a held
volume button still ramps. `config.xml` sets `stock_home_redirect` to launcherx, `key_filter` to false and
`restore_key_services` to true.

```bash
TV_HOST=<tv ip> tools/tv.py 'pm enable --user 0 com.google.android.apps.tv.launcherx'
TV_HOST=<tv ip> STOCK_LAUNCHER=none RESTORE_KEY_SERVICES=1 launcher/build-and-install.sh
TV_HOST=<tv ip> tools/tv.py 'settings put secure enabled_accessibility_services com.gathin.tvhome/.HomeKeyService'
TV_HOST=<tv ip> tools/tv.py 'settings put secure accessibility_enabled 1'
```

Google TV's home may flash for a moment on a Home press before the new launcher comes up. Don't force-stop
the launcher from Settings: that switches the helper off until Home next starts.

## Theme

[`themes/gotham`](../themes/gotham): three Gotham skylines drawn in code (last light, the signal, midnight rain)
that follow the time of day, a smoked-glass dock and "Good evening, Master Wayne".

```bash
TV_HOST=<tv ip> tools/theme.sh themes/gotham     # put it on
TV_HOST=<tv ip> tools/theme.sh --reset           # back to the plain launcher
```

## Undo everything

Run the lists in reverse. The last one, with the stock launcher named, puts Home back on Google TV:

```bash
TV_HOST=<tv ip> tools/restore.sh setup/batch2.txt
TV_HOST=<tv ip> tools/restore.sh setup/batch1.txt
TV_HOST=<tv ip> tools/restore.sh setup/batch3.txt com.google.android.apps.tv.launcherx
```

`restore.sh` reads the record `tools/disable.sh` wrote in `~/.cleanyourtv/` on the computer that applied the
lists. To turn one app back on by hand: `TV_HOST=<tv ip> tools/tv.py 'pm enable <package>'`, or on the TV,
Settings > Apps > See all apps > show system apps > the app > Enable.

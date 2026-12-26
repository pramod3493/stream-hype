# StreamHype

Press a key (or tap your phone) while you play, and a hype banner with a sound pops up on your stream, then hides itself. Free, runs only on your own PC, works with any game, and only uses Python's standard library.

![Knock, Victory, Fail and Fight Mode banners](docs/moments.png)

## What it does

- **Hype moments:** KNOCK!, SQUAD WIPE!, VICTORY! (with confetti), FAIL. (with a sad trombone) and CLUTCH!, each with its own sound and effect. They queue up if you press several quickly.
- **Fight Mode:** one key starts looping fight music and a pulsing glow around the screen, plus a timer badge. Press it again to stop, or it switches itself off after 90 seconds.
- **Global hotkeys:** they work while your game is focused (Windows).
- **Phone button panel:** big buttons on your phone or a second screen, with no app to install.
- **Your own words, colours and sounds:** everything is in one `config.json`.
- **No copyright claims:** all included sounds and music are original and made in code ([make_sounds.py](make_sounds.py)).

## Quick start (Windows)

1. Install **Python 3.9 or newer** from [python.org](https://www.python.org/downloads/). In the installer, tick **Add python.exe to PATH**.
2. Download this repo: green **Code** button > **Download ZIP**, then unzip it anywhere.
3. Double-click **`start.bat`**. A window opens and lists your hotkeys. Keep it open while you stream. Start it **before** you open OBS.
4. In **OBS**: **Sources > + > Browser**
   - URL: `http://localhost:8777/overlay`
   - Width **1920**, Height **1080**
   - Tick **Control audio via OBS**
   - Put it at the **top** of your source list, above your game.

   | 1. Pick **Browser** | 2. Fill in the marked fields | 3. Top of the list, eye icon on |
   |---|---|---|
   | ![Add Source window with Browser marked](docs/obs-add-browser.png) | ![Browser source properties: URL, width, height and audio](docs/obs-properties.png) | ![Sources list with the overlay on top and its eye icon marked](docs/obs-sources.png) |

5. Press **F6**. You should see **KNOCK!** in the OBS preview and hear it in the Audio Mixer.

To hear the sounds yourself too: Audio Mixer > ⚙ next to the source > **Advanced Audio Properties** > Audio Monitoring: **Monitor and Output**.

## Default keys

| Key | Moment |
|---|---|
| F6 | KNOCK! |
| F7 | SQUAD WIPE! |
| F8 | VICTORY! + confetti |
| F9 | FAIL. |
| F10 | CLUTCH! |
| F11 | Fight Mode on/off |
| Shift+F11 | Stop everything |

- First check your game's key bindings, so none of these keys also do something in the game.
- On a 60% keyboard without F-keys, use **Fn + number**, pick other keys in `config.json`, or use the phone panel.
- F12 can't be used. Windows reserves it.

## Phone button panel

![Button panel](docs/panel.png)

1. Start with phone access: `start.bat --phone` (or set `"phone": true` in `config.json`).
2. Windows Firewall asks once. Allow **Private networks** only.
3. The window prints an address like `http://192.168.1.5:8777/`. Open it on your phone (same Wi-Fi) and add it to your home screen.

On your PC the panel is always at `http://localhost:8777/`, which is handy for testing.

**Stream Deck / Touch Portal:** any button that can open a URL works, for example `http://localhost:8777/fire/knock`.

## Make it yours: `config.json`

```json
{ "id": "knock", "key": "F6", "label": "Knock", "title": "KNOCK!", "sub": "One down! 💀",
  "color": "pink", "sound": "knock.wav", "seconds": 3.0, "fx": "hit" }
```

| Field | What it does |
|---|---|
| `id` | Unique name, used in `/fire/<id>` URLs |
| `key` | Hotkey: `F6`, `Ctrl+Shift+K`, `Alt+1`, `Num5`, `Pause`, `Insert`… (leave it out for panel-only) |
| `label` | Button text on the panel |
| `title` / `sub` | Big banner text and the line under it. Emoji work. |
| `color` | `pink`, `teal`, `yellow` (set in `theme.colors`) or any colour like `#ff8800` |
| `sound` | A file in the `sounds` folder: `.wav`, `.mp3` or `.ogg` |
| `seconds` | How long the banner stays |
| `fx` | `hit` (shake + flash), `flash`, `confetti`, `respawn` (spinning arrow) or leave it out |
| `type` | `fight` (Fight Mode toggle) or `stop` (stop everything) for special buttons |

Other settings:

| Setting | Meaning |
|---|---|
| `name` | Title of the button panel |
| `theme.colors` | Your brand colours for `pink`, `teal` and `yellow` |
| `theme.banner_top` | Distance of the banner from the top in pixels (move it if it covers your game's HUD) |
| `fight.label` / `fight.music` / `fight.bpm` | Badge text, music file and beat speed of the pulse |
| `fight.auto_off_seconds` | Fight Mode switches off by itself after this (0 = never) |
| `port` | Change it if 8777 is busy (also change the OBS URL) |

Restart `start.bat` after editing. [examples/hinglish.json](examples/hinglish.json) is a full example in Hinglish. Run it with `start.bat --config examples\hinglish.json`.

**Your own sounds:** drop files into `sounds/` and put their names in `config.json`. Only use sounds you have the rights to, or YouTube and Twitch may flag your stream.

**Overlay URL options:** `?vol=0.7` (effects volume), `?music=0.3` (fight music volume), for example `http://localhost:8777/overlay?vol=0.7&music=0.3`.

**Preview in a browser:** `http://localhost:8777/overlay?preview=1&demo=win`. Any moment `id` works, for example `knock`, `wipe`, `fail`, `clutch` or `fight`. Browsers keep it silent until you click the page. OBS doesn't.

![Squad wipe banner](docs/squad-wipe.png)

## FAQ

**Will this get me banned in my game?**
StreamHype doesn't touch your game at all. It doesn't read game memory, inject anything or send inputs. The hotkeys use Windows' standard `RegisterHotKey`, the same system OBS and Discord use. You trigger every moment yourself, nothing is detected automatically.

**Can it detect kills by itself?**
No, on purpose. Detecting game events would mean reading the game's memory (which anti-cheat can ban for) or analysing the screen (unreliable). A key press is safe and always right.

**Mac or Linux?**
The overlay and the button panel work. Global hotkeys are Windows-only, so use the panel or a Stream Deck.

## Troubleshooting

| Problem | Fix |
|---|---|
| "F7 is taken by another program" | Another app (often an OBS hotkey) uses it. Pick a different `key` in `config.json`. |
| Banner shows, but no sound on stream | Tick **Control audio via OBS** on the Browser source and check its volume in the Audio Mixer. |
| Key presses show in the `start.bat` window, but nothing appears in OBS | OBS was probably opened before StreamHype, so the overlay never loaded. See [below](#key-presses-show-in-the-window-but-not-in-obs). |
| Overlay is blank | Is the `start.bat` window open? Is the URL `http://localhost:8777/overlay`? Is the source's eye icon on, and is it above your game? |
| "Port 8777 is busy" | StreamHype is already running, or set another `port`. |
| Phone can't open the panel | Same Wi-Fi? Allowed in the firewall for Private networks? Started with `--phone`? |

### Key presses show in the window, but not in OBS

If OBS opens before `start.bat` is running, the overlay gets an error page, and OBS doesn't retry by itself. You can fix it while you're live, without restarting OBS or the stream:

1. Check that the `start.bat` window is open.
2. In **Sources**, click the **eye icon** next to the overlay to hide it, then click it again to show it.
3. Still nothing? Select the overlay and click **Refresh** in the bar below the preview.
4. Press **F6** to test.

To avoid it, start `start.bat` before OBS. Also tick **Shutdown source when not visible** in the source's **Properties**, so the eye icon always reloads the overlay.

**Security:** phone mode has no password. Anyone on your Wi-Fi who knows the address can press the buttons. Only use it on your home network.

## Files

```
streamhype.py      the helper: hotkeys + serves the overlay and the panel
config.json        your keys, text, colours and sounds
overlay.html       what OBS shows (transparent when idle)
panel.html         the button panel
start.bat          double-click to start (Windows)
sounds/            sound effects and fight music (original)
make_sounds.py     rebuilds sounds/ (needs numpy)
examples/          example configs
```

## License

[MIT](LICENSE). The included sounds are original and covered by the same license, so they're free to use on stream, in videos and in your own projects.

Made by [Respawn Rookie](https://www.youtube.com/@RespawnRookieYt).

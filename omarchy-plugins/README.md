# omarchy

Omarchy shell customizations.

## `houss.lock`

A clone of the first-party `omarchy.lock` plugin, created with
`omarchy-plugin-clone omarchy.lock`, that:

- restores the old hyprlock look (date, clock, avatar, name, greeting,
  battery icon), scaled from the 1080px-tall design to whatever the lock
  surface actually is — this display is 1920x1080 at scale 1.6, so the
  surface is 675 logical pixels tall
- keeps its assets, `pfp.png` and `battery-status`, in this folder and
  resolves them with `Qt.resolvedUrl`, so the plugin is self-contained and
  survives being moved or restowed
- keeps the display lit for the whole lock, by never arming the
  `idleBlankTimer` that the stock plugin uses to run
  `omarchy-brightness-display off` five seconds in (fifteen after a resume);
  `armBlankTimer(delayMs)` only stops the timer. With no blank, the
  fingerprint reader is never paused either

`Service.qml` differs from upstream only by `armBlankTimer`, and `LockView.qml`
only by the additions above plus the input field's `innerColor` and
`radius: 8`. `FingerprintModel.js` is byte-identical to upstream (last synced
with Omarchy 4.6.0, which brought the wrong-password shake, the wallpaper
decoded at the lock's size, the fingerprint resume after sleep and
`publishSessionLocked`; upstream's new `armBlankTimer` logic was not taken) and must sit beside `Service.qml`, which imports it
relatively. Upstream's `poster.sh` is not copied: `Service.qml` runs it from
`$OMARCHY_PATH/shell/plugins/lock/`. The manifest drops upstream's
`capabilities`, which only first-party plugins get; the clone inherits them
through `clonedFrom`.

Cloning means upstream fixes to the lock screen do not arrive automatically,
and `omarchy-plugin-update` cannot pull them in: it only updates plugins that
are git checkouts. After an `omarchy` package upgrade, diff each clone against
its source in `/usr/share/omarchy/shell/plugins/` and carry the changes over
by hand.

## `houss.workspaces`

A clone of the first-party `omarchy.workspaces` bar widget that restores the
old waybar behaviour:

- workspaces 1-10 are always drawn, occupied or not
- workspace 10 is labelled `10`, not `0`
- each bar shows only its own monitor's set — eDP-1 gets 1-5, HDMI-A-1 gets
  6-10 — like waybar's `persistent-workspaces` with `all-outputs: false`; with
  only one monitor connected it shows all ten
- workspace ids stay global, so a click (or Super + N) means workspace N

The per-monitor map is in `Workspaces.qml` and has to agree with the
`workspace_rule` pinning in `hypr/hyprland.lua`, which is what actually sends
new workspaces to the right screen. Unlisted monitors fall back to all ten.

Last synced with Omarchy 4.5.0, which brought over:

- scrolling on the widget steps through the bar's workspaces, holding at
  either end
- each bar marks the workspace its own monitor shows, with that workspace's
  layout as the glyph (`󱓻` tiling, `󰝥` scrolling, `󰔶` floating); clicking it
  cycles the layout like Super + L
- the `omarchy.workspaces refresh` IPC target that the layout scripts call,
  relayed to the widget on every monitor's bar

Then synced with Omarchy 4.6.0, which brought only in-process switching:
`focusWorkspace` calls `Hyprland.dispatch` instead of running `hyprctl
dispatch` through the bar. 4.6's other change, the per-monitor state file
moving to `monitors/workspaces`, belongs to the numbering left out below.

Deliberately not taken: 4.5's per-monitor numbering (blocks of ten per
monitor, slots labelled 1-10, the `monitor-workspaces` state file, visiting
"guest" workspaces, `o.workspaces.focus(slot, monitor)`). `hypr/hyprland.lua`
overrides `o.workspaces` so the ids stay 1-10.

Edits to the widget are not hot-reloaded. The shell's plugin watcher does
not follow the stow symlink, and even `omarchy-shell -q shell rescanPlugins`
keeps serving the live bar widget's already-compiled code. A change takes
effect at the next omarchy-shell restart.

## `houss.tailscale`

A clone of `omarchy.tailscale` whose only change is `accountLabel` in
`Model.js`. Tailscale defaults a profile's nickname to the login it was
created with, so one identity belonging to two tailnets produces two rows
labelled identically in the panel's CONNECTIONS section. The label now falls
back to the tailnet unless a nickname was actually customised.

Omarchy 4.6.0 made the same fix upstream (a nickname equal to the login
falls back to the tailnet), so since the 4.6.0 sync every code file is
byte-identical to upstream and the fork changes nothing. It can be retired:
enable `omarchy.tailscale` in its bar slot and remove this folder.

## `houss.bluetooth`

A clone of `omarchy.bluetooth` that fixes turning Bluetooth back on, on this
Dell. `omarchy-bluetooth-power off` blocks every Bluetooth rfkill, including
the `dell-bluetooth` platform switch, and the firmware answers by cutting
power to the USB module. The adapter then leaves BlueZ, and the stock widget
hides itself with no way back on (upstream basecamp/omarchy#7936).

- `bluetooth-power` turns off by blocking only the `hci*` rfkills, so the
  module stays on the bus and BlueZ just reports `Powered: no`. systemd-rfkill
  saves hci0's block under its own path, so "off" still survives a reboot.
  On still goes through `omarchy-bluetooth-power on`. If the adapter is
  already powered, the panel has missed a power-up (it happens after resuming
  from hibernation, when BlueZ re-creates the adapter): the script blocks hci*
  before turning on, so the panel gets a real `Powered` change to resync on
  instead of a no-op unblock that leaves it stuck on "Turned Off".
- `Panel.qml` treats a missing adapter as "off" instead of "no hardware": the
  widget and switch stay visible and the toggle sends `on`. That covers a
  type-wide block set by anything else.

`Model.js` is byte-identical to upstream, and `Panel.qml` differs from it only
by the change above (last synced with Omarchy 4.6.0). Since 4.6.0 upstream's
`omarchy-bluetooth-power off` blocks only `hci*` too, and the stock panel
toggles through `omarchy-bluetooth`; the fork keeps `bluetooth-power` for the
missed power-up resync and the missing-adapter handling, which upstream lacks.

## `houss.menu`

A clone of `omarchy.menu`, the Omarchy command menu. Since it declares
`clonedFrom: omarchy.menu`, `omarchy-menu` and every other call that targets
`omarchy.menu` open it instead of the stock one. Only `Menu.qml` changes, in
two ways:

- an `ssh` provider lists every concrete `Host` in `~/.ssh/config` (wildcard
  patterns skipped) through `bin/ssh-hosts`, and picking one opens a terminal
  running `bin/ssh-connect <host>`. The script sources `~/.config/bash/envs`
  when `SSH_AUTH_SOCK` is unset, because the shell's environment lacks the
  agent socket that the bash config exports, and it keeps the window open when
  ssh fails. The submenu itself is the `ssh` row in the tracked
  `extensions/omarchy-menu.jsonc`. The scripts are found through the
  manifest's `__sourceDir`, which the host passes to third-party plugins.
- it reads a second extension file,
  `~/.config/omarchy/extensions/omarchy-menu.local.jsonc`, merged after the
  tracked `omarchy-menu.jsonc` so its ids win. That file is a real file
  outside the repo, for personal entries (games, private hosts). It is
  handled like upstream's user file: the previous rows are kept while a write
  is half-finished, a missing file counts as loaded, the guard batch waits
  until all three menu files have loaded, and `refresh()` rereads it.

The fork used to carry its own `AppLibrary.qml` and `AppSearch.js` for the
Apps rows. They were dropped in the 4.5 sync because the host gives every
plugin whose manifest lists the `menu` kind an app library
(`pluginAppLibraryFor` in `shell/shell.qml`), and nothing gates it on trust.

Edits to the menu are not hot-reloaded, for the same reason as
`houss.workspaces`: the menu is `keepLoaded`, and
`omarchy-shell shell rescanPlugins` rebuilds it from the already-compiled
component. A change takes effect at the next omarchy-shell restart.

To resync after an upgrade, copy upstream's
`/usr/share/omarchy/shell/plugins/menu/` and put back the two changes above:
`BarWidget.qml` and `MenuModel.js` are byte-identical to upstream, and the
manifest differs only by id, name, author and `clonedFrom`. Last synced with
Omarchy 4.6.0.

## `houss.jarvis`

An original plugin, not a clone: a voice assistant for Claude Code. Say
"hey Claude" (or "hey Jarvis"), ask, and hear the answer.

Install, daily use, settings and troubleshooting are in the plugin's own
[README](.config/omarchy/plugins/houss.jarvis/README.md). This section is the
design notes: how it is built and why.

```
pw-record ─► openWakeWord ─► Silero VAD ─► superwhisper transcribe
                                                │
       pw-play ◄── Kokoro ◄── sentences ◄── claude -p (stream-json, one session)
```

The voice is Kokoro 82M (`kokoro-onnx`, `bm_george` by default), about four
times faster than real time on this CPU, so each sentence starts speaking
roughly half a second after Claude finishes writing it. It replaced piper, which
was quicker but robotic; `voice.engine = "piper"` brings piper back.

Everything lives in the plugin folder:

- `jarvis` is both the daemon (`jarvis daemon`, re-executed inside the
  virtualenv) and its stdlib-only client: `listen`, `stop`, `toggle`, `ask`,
  `say`, `new`, `mute`, `unmute`, `toggle-mute`, `status`, plus `train` and
  `open` (below). They talk over
  `$XDG_RUNTIME_DIR/houss-jarvis/control.sock`; the daemon mirrors its state
  to `state.json` beside it, rewritten at least every 10 s, which is all
  `Panel.qml` reads.
- `install.sh` builds `~/.local/share/houss-jarvis/{venv,models}`, links
  `~/.local/bin/jarvis`, and links and enables `houss-jarvis.service`.
  Rerunning it is safe. The `hey_claude` model
  (huggingface.co/gdiamos/hey-claude, Apache-2.0) is pinned by revision and
  sha256.
- `config.toml` holds the defaults; `~/.config/houss-jarvis/config.toml`
  overrides single keys and is not in the repo.
- `system-prompt.md` is appended to Claude Code's prompt: answers are spoken,
  so no markdown, short and lead with the answer.

Decisions worth keeping:

- One persistent `claude -p --input-format stream-json` process, so there is
  one conversation and no start-up cost per question (first words arrive about
  a second after the question). The session id is kept in
  `~/.local/state/houss-jarvis/session-id` and resumed after a restart; `jarvis
  new` starts another. It is named "Jarvis" and runs from `claude.cwd` (`~` by default; a local
  override can point it at a folder whose CLAUDE.md and skills give Claude
  more context). `jarvis open`, behind the widget's
  "Open in terminal", resumes it with the daemon's directory, config dir and
  env file, as `--fork-session`, so the copy never writes to the daemon's
  session. Changing `cwd` starts a new conversation, since Claude Code keeps
  sessions per project.
- `--permission-mode auto --permission-prompts none`: Claude decides what is
  safe and anything risky is refused, since nobody is at a prompt.
  `AskUserQuestion` is disallowed; Claude asks out loud and the follow-up
  window (`listen.follow_up`, 6 s with no wake word) takes the answer.
- Superwhisper is driven with `transcribe FILE`, not `start`/`stop`: those
  paste into the focused window. `transcribe` returns a session id at once,
  and the result is read from the control socket's `status.last` when that
  id appears with `phase: idle`.
- Jarvis sends Claude Superwhisper's `vocabulary_corrected` transcript, not
  `text`: `text` has been through Superwhisper's cleanup model, which once
  answered a spoken question ("Nine is bigger.") instead of transcribing it.
- The silence that ends a request (`listen.end_silence`, 2.5 s; 1.0 cut people
  off mid-thought) and the start timeout are timed from the chime, not the
  wake word, because the wake check delays the chime and people wait for it.
- Starting a request takes Silero speech at 0.5 (`listen.vad_threshold`);
  once you are talking, 0.25 (`listen.vad_continue`) counts as still talking,
  so trailing off or a quiet stretch doesn't add up to the end silence. Each
  request logs its length, speech time and why it ended, and the last five
  are kept in `$XDG_RUNTIME_DIR/houss-jarvis/captures/` to check a cut-off.
- Replies are spoken in the language Superwhisper transcribed the request in
  (`last.language`; for typed `ask`/`say`, its configured language):
  French uses `voice.voice_fr` (`ff_siwis`, Kokoro's only French voice),
  anything else `voice.voice`. Superwhisper reports its setting, not a
  detected language, so switching language there switches Jarvis.
- openWakeWord 0.6.0 is installed `--no-deps`: it declares `tflite-runtime`,
  which has no wheel for Python 3.14, and only its ONNX path is used.
- Muting the wake word stops `pw-record`, so the mic is released, not just
  ignored. Talk (click, or `jarvis listen`) still works while muted.
- The service runs with the systemd user environment, not T3 Code's or a
  shell's, so it gets Claude Code's credentials from two files outside the
  repo, mirroring a T3 Code proxy provider: `~/.config/houss-jarvis/config.toml`
  sets `claude.config_dir` to that provider's Claude config folder, and
  `~/.config/houss-jarvis/env` (mode 600, read by the unit's
  `EnvironmentFile`) holds its `ANTHROPIC_BASE_URL` and `ANTHROPIC_AUTH_TOKEN`.
  A token changed in T3 Code has to be changed there too. Plain
  `~/.claude` (`claude auth login`) also works if those files are removed.

`hey_claude` was trained on synthetic American and British voices and can
score a real accent near zero. `jarvis train` (`train.py`) records 10 s of
room silence, ten takes and a short reading, adds Kokoro-voiced sound-alikes as
negatives, and fits a
logistic regression on openWakeWord's embeddings, saved as
`models/hey_claude.verifier.pkl`. The daemon loads it as an openWakeWord custom
verifier with a gate of 0, so it judges every frame rather than only frames
the stock model already likes; openWakeWord's own `train_custom_verifier` was
not usable because it learns only from takes that already wake the stock
model. Takes pile up in `~/.local/share/houss-jarvis/training`, so rerunning it
adds to them (`--reset` starts over), and `wake.personal = false` turns it off.
The first trained model had speech-only negatives and woke on a quiet room
every few seconds, so room sound (the silence recording, and the lead-in of
every take, scored the way the daemon sees it after a reset) is now among the
negatives, and the daemon also refuses any wake without Silero-detected speech
in the last 1.6 s. The journal logs a "near miss" when a wake score peaks
between 0.25 and the threshold.

Ten takes are not enough for the personal model to tell "hey" from
"hey Claude": in leave-one-out tests it caught every unseen take but also
fired on 25 of 30 takes cut off after "hey". So a hey_claude wake is only a
candidate (`wake.confirm`): Jarvis keeps capturing silently, Superwhisper
transcribes the last 1.6 s plus 0.4 s more, and the wake counts only if the
text has "Claude" or a near spelling ("Clod", "Claud", …); then the chime
plays. It costs about 0.3 s. On the takes, Superwhisper heard "Claude" in 9
of 10 full takes and in none of the cut-off ones. The check is deleted from
Superwhisper's history afterwards; the request itself stays there.
`JARVIS_MIC_COMMAND` (a shell command printing 16 kHz mono s16) replaces
the microphone, to replay recordings through the whole pipeline.

Known limits: `hey_claude` also wakes on "hey Clyde" and "clawed" (`hey_jarvis`
is a fallback). Barge-in by voice while
Jarvis is talking is unreliable on the laptop speakers because its own voice
masks the wake word; click the widget or bind `jarvis stop`/`jarvis toggle`.
The widget is not hot-reloaded through the stow symlink, like the others:
restart the shell after editing `Panel.qml`. The daemon picks up edits with
`systemctl --user restart houss-jarvis`.

## shell.json is deliberately not stowed

`omarchy-shell-config` rewrites `~/.config/omarchy/shell.json` with
`mv "$TMP" "$CONFIG_FILE"`. That atomic rename replaces a symlink with a
regular file, so a stowed `shell.json` would silently stop being used the
first time any `omarchy-plugin-*` or bar settings command ran.

`shell.json.reference` is a snapshot for rebuilding it by hand. On a new
machine, the plugin is wired up with:

    omarchy-plugin-clone omarchy.lock   # registers it and disables omarchy.lock

which writes the `plugins[]`, `disabledPlugins[]`, and `cloneSourceRestores[]`
entries itself. The `idle` block (screensaver 150s, lock 300s) is stock.

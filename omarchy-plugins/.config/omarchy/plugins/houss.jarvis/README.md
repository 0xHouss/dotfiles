# Jarvis

Say **"hey Claude"**, ask out loud, and hear Claude Code answer. "hey Jarvis"
works too.

Jarvis listens for the wake word on your machine. Superwhisper writes down
what you say, one Claude Code conversation answers it with your files and
tools, and a local voice reads the answer aloud. The bar widget shows what it
is doing.

This file covers install, daily use and troubleshooting. The reasons behind
the design (why each piece works the way it does, and the bugs that shaped
it) are in the [houss.jarvis section of the package README](../../../../README.md#houssjarvis).

## What it needs

- Omarchy, with this repo stowed (`stow omarchy-plugins`)
- Superwhisper, running and set up for dictation
- Claude Code (`claude` on `PATH`) with a working login or proxy (step 3 below)
- `uv`, PipeWire (`pw-record`, `pw-play`)
- About 700 MB of disk for models and libraries, and about 600 MB of memory
  while running

## Install on a new machine

1. **Stow the plugin**, from the repo root:

   ```bash
   stow omarchy-plugins
   ```

2. **Run the installer.** It builds a Python environment, downloads the wake
   word and voice models (checked against pinned checksums), links the `jarvis`
   command into `~/.local/bin`, and enables and starts the `houss-jarvis` user
   service:

   ```bash
   ~/.config/omarchy/plugins/houss.jarvis/install.sh
   ```

   It is safe to run again, for example after changing the voice model.

3. **Give it Claude Code credentials.** The service does not see your shell's
   environment, so it needs its own. To go through the same proxy as a T3 Code
   provider, copy that provider's settings:

   ```toml
   # ~/.config/houss-jarvis/config.toml
   [claude]
   config_dir = "~/.claude-<profile>"   # the provider's Claude config folder
   cwd = "~/<folder Claude should work from>"
   ```

   ```bash
   # ~/.config/houss-jarvis/env  (chmod 600: it holds a token)
   ANTHROPIC_BASE_URL=https://<your proxy>
   ANTHROPIC_AUTH_TOKEN=<token>
   ```

   Without a proxy, skip both files and run `claude auth login` once instead.
   Neither file is in this repo.

4. **Add the widget to the bar:**

   ```bash
   omarchy-shell shell rescanPlugins
   omarchy plugin enable houss.jarvis
   omarchy bar put houss.jarvis
   ```

5. **Teach it your voice** (two minutes, see below):

   ```bash
   jarvis train
   ```

6. Restart the service whenever you change a setting:

   ```bash
   systemctl --user restart houss-jarvis
   ```

## Daily use

**Talking to it.** Say "hey Claude", wait for the chime, then speak. Pausing
to think is fine: it stops listening after 2.5 seconds of silence. After it
answers, you have 6 seconds to follow up without the wake word.

**Press-to-talk.** Press **AltGr + Space**, talk for as long as you like,
pauses included, and press AltGr + Space again to send. Silence never ends
it; after five minutes it is sent anyway. Pressing it while Jarvis is talking
interrupts it and starts recording. The key is bound in
`hypr/.config/hypr/bindings.lua` to `jarvis talk`.

It is one long conversation, so it remembers what you said earlier. Claude
works from `claude.cwd`, so that folder's CLAUDE.md and skills apply. It runs in auto mode: it does what it judges safe and refuses anything
risky, because nobody is there to approve a prompt.

**The widget:**

| Action | What it does |
|---|---|
| Left click | Talk, or stop Jarvis if it is busy |
| Middle click | Turn the wake word off or on (off releases the microphone) |
| Right click | Panel: your last question, Claude's answer, what it is working on, and buttons for Talk, Wake word, New conversation and Open in terminal |

**The `jarvis` command:**

| Command | What it does |
|---|---|
| `jarvis talk` | Press-to-talk: record until the next `jarvis talk`, then send (AltGr + Space) |
| `jarvis toggle` | Talk, or stop (ends on silence, like the wake word) |
| `jarvis listen` / `jarvis stop` | Start listening / stop speaking and interrupt Claude |
| `jarvis ask TEXT` | Type a question instead of saying it; the answer is spoken |
| `jarvis say TEXT` | Speak text without asking Claude |
| `jarvis new` | Start a new conversation |
| `jarvis mute` / `unmute` / `toggle-mute` | Wake word off / on |
| `jarvis open` | Read or continue the conversation in a terminal (a copy, so it never disturbs the live one) |
| `jarvis train [--reset]` | Teach it how you say "hey Claude" |
| `jarvis status` | Its current state, as JSON |

AltGr + Space is already bound to `jarvis talk`. Other keys go in
`hypr/.config/hypr/bindings.lua`, for example:

```lua
o.bind("SUPER + J", "Jarvis", "jarvis toggle")
```

**Language.** Jarvis follows the language set in Superwhisper. Set it to French
and Jarvis answers in the French voice; set it to English and it uses the
British one. Switch it from Superwhisper's settings or its bar panel. Any other
setting, auto included, is treated as English.

## Teaching it your voice

The stock "hey Claude" model was trained on computer-generated American and
British voices and can miss a real accent almost every time. `jarvis train`
builds a small personal model:

1. 10 seconds of silence, so it learns what your room sounds like
2. "hey Claude" ten times, said naturally, with some variety
3. a few phrases that are *not* the wake word ("hey", "hey there", …)
4. a short paragraph read aloud

It prints how many of your takes it now recognises, then restarts Jarvis. Run
it again whenever it misses you often: new takes are added to the old ones, and
`--reset` starts over. Your recordings stay in
`~/.local/share/houss-jarvis/training`.

Because ten takes can't fully teach "hey Claude" apart from "hey", every
"hey Claude" is double-checked: Superwhisper transcribes that moment, and
Jarvis wakes only if it heard "Claude" (or a close spelling like "Clod"). That
adds about 0.3 seconds before the chime. The check is removed from
Superwhisper's history afterwards; your actual questions stay there.

## Settings

Defaults live in [config.toml](config.toml), with a comment on every key.
Override only what you change in `~/.config/houss-jarvis/config.toml`, same
sections, then restart the service. The ones you are most likely to touch:

| Setting | Default | What it does |
|---|---|---|
| `voice.voice` | `bm_george` | English voice ([list](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)) |
| `voice.voice_fr` | `ff_siwis` | French voice (Kokoro's only one) |
| `voice.speed` | `1.2` | Speaking speed |
| `listen.end_silence` | `2.5` | Seconds of silence that end what you are saying |
| `listen.talk_max_seconds` | `300` | Longest a press-to-talk recording runs before it is sent anyway |
| `listen.follow_up` | `6.0` | Seconds to follow up without the wake word; `0` turns it off |
| `listen.chimes` | `true` | Start and stop sounds |
| `claude.model` | `sonnet` | Claude model; empty uses your Claude Code default |
| `claude.cwd` | `~` | Folder Claude works from; changing it starts a new conversation |
| `wake.models` | `hey_claude`, `hey_jarvis` | Wake words |
| `wake.personal` | `true` | Use the model `jarvis train` builds |
| `wake.confirm` | `true` | Double-check "hey Claude" with Superwhisper |
| `wake.start_muted` | `false` | Start with the wake word off |

How Claude should speak (short, no markdown, answer in your language) is in
[system-prompt.md](system-prompt.md). Claude Code saves the instructions when
a conversation starts, so edits apply from the next `jarvis new`.

## Troubleshooting

The log tells you what Jarvis heard and why it did or didn't act:

```bash
journalctl --user -u houss-jarvis -f
```

| Log line | Meaning |
|---|---|
| `wake word hey_claude (0.93)` | The wake model fired, with its score |
| `confirmed: 'Hey Claude.'` / `not a wake: Superwhisper heard '…'` | The double-check accepted or rejected it |
| `ignored hey_claude (…): no speech` | Fired on something that wasn't speech, and was ignored |
| `near miss: hey_claude peaked at 0.44` | Almost woke; many of these mean it is missing you |
| `request recorded: 12.3 s, 9.1 s of it speech, ended by 2.5 s of silence` | One request: its length and why it stopped |
| `heard in 0.32s (fr): '…'` | What was sent to Claude, and in which language |
| `first words after 1.10s` | How long Claude took to start answering |

**It doesn't wake when I say "hey Claude".** Look for `near miss` and
`not a wake` lines. Many near misses: run `jarvis train` again. `not a wake`
with something close to Claude: Superwhisper misheard, so say it again or use
"hey Jarvis".

**It wakes on its own.** Look at what follows `wake word` in the log. Run
`jarvis train` again (it learns more "not the wake word" examples each time),
or set `wake.personal = false`.

**It cuts me off.** The `request recorded` line says why it stopped. The last
five requests are kept as WAV files in
`$XDG_RUNTIME_DIR/houss-jarvis/captures/`, named by time and reason, so you
can listen to where it stopped. Raise `listen.end_silence` if you pause longer.

**It says Claude Code failed to authenticate.** The service has no valid
credentials: check `~/.config/houss-jarvis/env` (a token changed in T3 Code
must be changed there too), or run `claude auth login`.

**It doesn't stop talking when I say "hey Claude".** Expected on laptop
speakers: its own voice drowns out yours. Click the widget or use
`jarvis stop`.

**The widget didn't change after I edited `Panel.qml`.** The shell doesn't
reload plugins through the stow symlink. Run `omarchy restart shell`.

Restarting the service stops whatever Claude is doing, so check
`jarvis status` says `idle` first.

## Files

In this folder:

| File | What it is |
|---|---|
| `jarvis` | The service and the `jarvis` command |
| `train.py` | `jarvis train` |
| `Panel.qml`, `i18n/`, `manifest.json` | The bar widget |
| `config.toml` | Default settings |
| `system-prompt.md` | How Claude should answer when spoken to |
| `install.sh`, `houss-jarvis.service` | Installer and systemd user unit |

On the machine:

| Path | What is there |
|---|---|
| `~/.config/houss-jarvis/` | Your settings (`config.toml`) and credentials (`env`) |
| `~/.local/share/houss-jarvis/` | Python environment, models, your training recordings |
| `~/.local/state/houss-jarvis/session-id` | The current conversation |
| `$XDG_RUNTIME_DIR/houss-jarvis/` | Live state for the widget, control socket, last recordings |

Models: wake words from [openWakeWord](https://github.com/dscripka/openWakeWord)
and [gdiamos/hey-claude](https://huggingface.co/gdiamos/hey-claude) (Apache
2.0; the openWakeWord "hey Jarvis" model is CC BY-NC-SA 4.0, fine for personal
use), voices from [Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M).

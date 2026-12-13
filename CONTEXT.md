# Context

## The machine

An Omarchy laptop: Arch, Hyprland, `omarchy-shell` (quickshell) for the bar,
lock screen and menus, bash + starship, tmux, Neovim, yazi. Built-in display
`eDP-1`, external `HDMI-A-1`.

## The organizing idea: overrides, not configs

Omarchy ships complete defaults in `/usr/share/omarchy/default/` and loads the
user's files *after* them. Almost nothing here is a config from scratch — each
package is the delta on top of a working default, so package updates keep
improving the base. Two consequences worth holding onto:

- When something behaves unexpectedly, the cause may be a default that is
  simply never overridden here. Check `$OMARCHY_PATH/default/` before
  concluding a setting is missing.
- Replacing a default is usually an explicit *un*-set first: `hl.unbind` before
  rebinding a key, `unalias` before redefining an alias.

## Packages

**bash** — `.bashrc` sources Omarchy's rc through `$OMARCHY_PATH` (falling back
to `/usr/share/omarchy` when `/etc/omarchy.conf`, written by `omarchy-dev-link`,
is absent), then `~/.config/bash/rc`. That rc is the only fan-out point: it
sources `envs`, `shell`, `aliases`, `functions`, `init`, and binds `inputrc`.
`aliases.local`, sourced after `aliases` when present, is gitignored: aliases
that carry private names or paths go there, never in `aliases`.
Shell functions are one file per tool in `fns/`, all sourced by `functions`.

**hypr** — Hyprland configured in Lua (migrated from `.conf` in `a64ca5c`).
`hyprland.lua` is the entry point: it runs Omarchy's bootstrap, loads the
defaults, then requires `monitors`, `input`, `bindings`, `looknfeel`,
`autostart`. Two globals are in scope — `hl` for raw Hyprland and `o` for
Omarchy helpers; `.luarc.json` points the language server at
`/usr/share/hypr/stubs` and declares both.

`omarchy_preinstalled_bindings = false` drops the shipped app and web-app
bindings, which is what frees bare `SUPER` for the apps in `bindings.lua`; core
window-manager bindings stay, so taking one of those keys means `hl.unbind`
first. Workspaces are pinned 1-5 to `eDP-1` and 6-10 to `HDMI-A-1`; that split
has to agree with the per-monitor map in the `houss.workspaces` plugin, which
only decides what the bar *draws*. Omarchy 4.5 made workspaces per monitor
(blocks of ten, `default/hypr/monitor-workspaces.lua`, no off switch);
`hyprland.lua` undoes that by stubbing `o.workspaces.reconcile`, replacing the
other `o.workspaces` functions and rebinding the number keys. It leans on that
module's internals, so after an Omarchy upgrade check that `hyprctl workspaces`
still shows 6-10 on `HDMI-A-1` and nothing numbered above 10.

**omarchy-plugins** — `omarchy-shell` plugins, all clones of first-party ones
made with `omarchy-plugin-clone` except `houss.jarvis`, an original voice
assistant whose daemon, installer and systemd unit live in its folder.
`omarchy-plugins/README.md` documents what each clone changes, why cloning was
the route, how Jarvis is wired, and why `shell.json` is
deliberately not stowed — read it before touching anything in this package.
`.stow-local-ignore` keeps that README and `shell.json.reference` out of
`$HOME`. `houss.menu` also reads `~/.config/omarchy/extensions/omarchy-menu.local.jsonc`,
a real file outside the repo merged after the tracked `omarchy-menu.jsonc`:
personal entries (games, private hosts) go there, never in the tracked file.

**nvim** — lazy.nvim. `init.lua` requires `lua/config/`, which loads options,
lazy, keymaps, autocmds, usercmds; plugin specs are one file per plugin in
`lua/plugins/`. `matte-candy` in `colors/` is a standalone colorscheme, not a
plugin. `lazy-lock.json` is committed, so plugin versions move only in explicit
"update plugin lockfile" commits. `lua/config/remote_clipboard.lua` routes yanks
through OSC 52 so copies survive tmux and SSH.

**nvim.lazyvim** — the stowed Neovim config, LazyVim on Omarchy's defaults.
`lua/plugins/theme.lua` is a real file that `dofile`s
`~/.local/state/omarchy/current/theme/neovim.lua`. Omarchy's
`omarchy-nvim-setup`/`-refresh` write it as a relative symlink instead, which
resolves inside this repo (`~/.config/nvim` is one folded link) and loads no
theme; if one of them has run, restore the file from git.

**yazi** — plugins are vendored into `plugins/` with versions pinned in
`package.toml`. `jumplist.yazi` and `undo.yazi` are gitignored: they are
symlinks to local dev clones in `~/Work/yazi-plugins`.

**environment** — `environment.d` entries for the systemd *user* manager. This
is the only place an environment variable reaches apps started from a Hyprland
binding: those run through `uwsm-app`, so they inherit the user manager's
environment and never source a bash rc. Anything a keybound app needs belongs
here; `bash/.config/bash/envs` only reaches shells (including tty and SSH
logins, which the user manager does not cover). `SSH_AUTH_SOCK` is deliberately
in both. Changes take effect for newly launched apps after
`systemctl --user daemon-reload`.

**bin** — personal scripts stowed to `~/.local/bin`: `create-instant-note`
(dated note in the Obsidian vault, bound to `SUPER+SHIFT+N`) and `yt-download`.
`gh` shadows `/usr/bin/gh` (`~/.local/bin` comes first on `PATH`) to run it
without the AI-agent variables that make it print "gh event listen" hints;
agent shells never load `~/.config/bash`, so a shell function would not reach
them.

**applications** — `.desktop` entries for web apps, each launched through
`omarchy-launch-webapp` with an icon from the sibling `icons/` folder. Entries
here exist so apps appear in the launcher; the keybound ones are separately
declared in `hypr/.config/hypr/bindings.lua`.

**claude** — only `.claude/CLAUDE.md`, Claude Code's global instructions for
every project. `~/.claude` itself is a real directory full of machine state
(sessions, credentials, settings), so stow links this one file into it; keep
everything else in `~/.claude` out of the package.

**tmux**, **starship**, **user-dirs**, **hyprland-preview-share-picker** —
single-file packages. The share-picker stylesheet path is relative to its own
config file and reaches into the current Omarchy theme.

## Not currently stowed

`backgrounds/` is tracked but not linked into `$HOME`. Restowing it is a
deliberate act, not a repair.

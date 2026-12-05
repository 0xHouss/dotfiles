import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// Bar widget for the houss-jarvis daemon. It holds no logic of its own: it
// reads $XDG_RUNTIME_DIR/houss-jarvis/state.json and sends commands through
// the bundled `jarvis` script.
Panel {
  id: root
  moduleName: "houss.jarvis"
  ipcTarget: "houss.jarvis"

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

  readonly property string jarvisPath: decodeURIComponent(String(Qt.resolvedUrl("jarvis")).replace(/^file:\/\//, ""))
  readonly property string statePath: Quickshell.env("XDG_RUNTIME_DIR") + "/houss-jarvis/state.json"

  property var info: ({})
  property real now: Date.now() / 1000
  // The daemon rewrites the file at least every 10 s; older means it died.
  readonly property bool online: info.updatedAt !== undefined && now - info.updatedAt < 25
  readonly property string phase: online ? String(info.state || "idle") : "offline"
  readonly property bool muted: online && info.muted === true
  readonly property bool busy: ["listening", "transcribing", "thinking", "speaking"].indexOf(phase) >= 0
  readonly property string wakeLabel: {
    var words = info.wakeWords || []
    return words.length ? String(words[0]).replace(/_/g, " ") : "hey claude"
  }

  readonly property var glyphs: ({
    offline: String.fromCodePoint(0xF05CB),      // account voice
    starting: String.fromCodePoint(0xF05CB),
    idle: String.fromCodePoint(0xF05CB),
    muted: String.fromCodePoint(0xF036D),        // microphone off
    listening: String.fromCodePoint(0xF036C),    // microphone
    transcribing: String.fromCodePoint(0xF051F), // timer sand
    thinking: String.fromCodePoint(0xF051F),
    speaking: String.fromCodePoint(0xF057E),     // volume high
    error: String.fromCodePoint(0xF05D6)         // alert circle
  })

  function glyph() {
    if (phase === "idle" && muted) return glyphs.muted
    return glyphs[phase] || glyphs.idle
  }

  function stateText() {
    if (phase === "idle" && muted) return strings.t("state.muted")
    if (phase === "idle") return strings.t("state.idle").arg(wakeLabel)
    if (phase === "listening" && info.manual) return strings.t("state.manual")
    if (phase === "listening" && info.followUp) return strings.t("state.followUp")
    return strings.t("state." + phase)
  }

  function run(args) {
    Quickshell.execDetached([root.jarvisPath].concat(args))
    pollFast.restart()
  }

  function parse(text) {
    try { root.info = JSON.parse(text) } catch (e) { /* half-written; next read fixes it */ }
    root.now = Date.now() / 1000
  }

  FileView {
    id: stateFile
    path: root.statePath
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: root.parse(text())
    onLoadFailed: { root.info = ({}); root.now = Date.now() / 1000 }
  }

  // The daemon replaces the file atomically, which a file watch can miss, so
  // poll as well: quickly while something is happening, slowly otherwise.
  Timer {
    id: pollFast
    interval: root.busy || root.opened ? 300 : 2000
    running: true
    repeat: true
    triggeredOnStart: true
    onTriggered: { stateFile.reload(); root.now = Date.now() / 1000 }
  }

  BarIconButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: root.glyph()
    active: root.phase === "listening" || root.phase === "error"
    dimmed: root.phase === "offline" || root.muted
    tooltipText: root.opened ? "" : strings.t("tooltip").arg(root.stateText())
    onPressed: function(b) {
      if (b === Qt.RightButton) root.toggle()
      else if (b === Qt.MiddleButton) root.run(["toggle-mute"])
      else if (!root.online) root.toggle()
      else root.run(["toggle"])
    }

    SequentialAnimation on opacity {
      running: (root.phase === "thinking" || root.phase === "transcribing") && !Style.reduceMotion
      loops: Animation.Infinite
      alwaysRunToEnd: true
      NumberAnimation { from: 1.0; to: 0.45; duration: Style.duration(700); easing.type: Easing.InOutSine }
      NumberAnimation { from: 0.45; to: 1.0; duration: Style.duration(700); easing.type: Easing.InOutSine }
    }
  }

  KeyboardPanel {
    id: panel
    anchorItem: button
    owner: root
    bar: root.bar
    open: root.opened
    focusTarget: panel.loadedContent
    contentWidth: panel.fittedContentWidth(Style.space(420))
    contentHeight: panel.fittedContentHeight(panel.loadedContentHeight)

    content: PanelKeyCatcher {
      anchors.fill: parent
      implicitHeight: column.implicitHeight
      onCloseRequested: root.close()
      onTabRequested: function(direction) { root.switchPanel(direction) }

      Column {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        spacing: Style.space(14)

        // ---------- Hero ----------
        Item {
          width: parent.width
          implicitHeight: Math.max(heroIcon.implicitHeight, heroLabels.implicitHeight)

          Text {
            id: heroIcon
            textFormat: Text.PlainText
            text: root.glyph()
            color: button.active ? root.bar.urgent : root.bar.foreground
            font.family: root.bar.fontFamily
            font.pixelSize: Style.font.display
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
          }

          Column {
            id: heroLabels
            anchors.left: heroIcon.right
            anchors.leftMargin: Style.space(14)
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            spacing: Style.space(2)

            Text {
              textFormat: Text.PlainText
              text: strings.t("title")
              color: root.bar.foreground
              font.family: root.bar.fontFamily
              font.pixelSize: Style.font.title
              font.bold: true
            }

            Text {
              textFormat: Text.PlainText
              text: root.stateText().toUpperCase()
              color: Qt.darker(root.bar.foreground, 1.4)
              font.family: root.bar.fontFamily
              font.pixelSize: Style.font.caption
              font.bold: true
              font.letterSpacing: 1.2
              elide: Text.ElideRight
              width: parent.width
            }
          }
        }

        Body {
          visible: root.online && !!root.info.error
          text: root.info.error || ""
          color: root.bar.urgent
        }

        Body {
          visible: !root.info.heard && !root.info.reply && root.online
          text: strings.t("empty")
          opacity: 0.6
        }

        // ---------- Last exchange ----------
        Column {
          visible: !!root.info.heard
          width: parent.width
          spacing: Style.space(6)
          PanelSectionHeader { text: strings.t("section.heard"); foreground: root.bar.foreground; fontFamily: root.bar.fontFamily }
          Body { text: root.info.heard || ""; maximumLineCount: 4 }
        }

        Column {
          visible: !!root.info.activity
          width: parent.width
          spacing: Style.space(6)
          PanelSectionHeader { text: strings.t("section.working"); foreground: root.bar.foreground; fontFamily: root.bar.fontFamily }
          Body { text: root.info.activity || ""; maximumLineCount: 2; opacity: 0.8 }
        }

        Column {
          visible: !!root.info.reply
          width: parent.width
          spacing: Style.space(6)
          PanelSectionHeader { text: strings.t("section.reply"); foreground: root.bar.foreground; fontFamily: root.bar.fontFamily }
          Body { text: root.info.reply || ""; maximumLineCount: 12 }
        }

        PanelSeparator { foreground: root.bar.foreground }

        // ---------- Actions ----------
        Row {
          id: actions
          width: parent.width
          spacing: Style.space(6)
          readonly property int count: root.online ? 3 : 1
          readonly property real cellWidth: (width - spacing * (count - 1)) / count

          Action {
            visible: !root.online
            text: strings.t("action.start")
            iconText: String.fromCodePoint(0xF040A) // play
            onClicked: Quickshell.execDetached(["systemctl", "--user", "start", "houss-jarvis.service"])
          }
          Action {
            visible: root.online
            text: root.busy ? strings.t("action.stop") : strings.t("action.talk")
            iconText: root.busy ? String.fromCodePoint(0xF04DB) : root.glyphs.listening // stop / mic
            active: root.busy
            onClicked: root.run([root.busy ? "stop" : "listen"])
          }
          Action {
            visible: root.online
            text: root.muted ? strings.t("action.wakeOff") : strings.t("action.wakeOn")
            iconText: root.muted ? root.glyphs.muted : root.glyphs.idle
            onClicked: root.run([root.muted ? "unmute" : "mute"])
          }
          Action {
            visible: root.online
            text: strings.t("action.new")
            iconText: String.fromCodePoint(0xF0450) // refresh
            onClicked: root.run(["new"])
          }
        }

        Row {
          visible: root.online && !!root.info.sessionId
          width: parent.width

          Text {
            id: footer
            textFormat: Text.PlainText
            text: strings.tn("footer.turns", root.info.turns || 0).arg(Commons.I18n.formatNumber(root.info.turns || 0))
            color: root.bar.foreground
            opacity: 0.5
            font.family: root.bar.fontFamily
            font.pixelSize: Style.font.caption
            width: parent.width - openButton.width
            anchors.verticalCenter: parent.verticalCenter
            elide: Text.ElideRight
          }

          Button {
            id: openButton
            text: strings.t("action.open")
            fontSize: Style.font.caption
            foreground: root.bar.foreground
            fontFamily: root.bar.fontFamily
            // `jarvis open` resumes a fork with the daemon's directory and credentials.
            onClicked: Quickshell.execDetached(["omarchy-launch-terminal", root.jarvisPath, "open"])
          }
        }
      }
    }
  }

  component Body: Text {
    textFormat: Text.PlainText
    width: parent ? parent.width : 0
    wrapMode: Text.Wrap
    elide: Text.ElideRight
    color: root.bar.foreground
    font.family: root.bar.fontFamily
    font.pixelSize: Style.font.bodySmall
    lineHeight: 1.15
  }

  component Action: Button {
    width: actions.cellWidth
    iconSize: Style.font.title
    fontSize: Style.font.bodySmall
    foreground: root.bar.foreground
    fontFamily: root.bar.fontFamily
    horizontalPadding: Style.spacing.controlPaddingX
    verticalPadding: Style.spacing.controlPaddingY + Style.space(2)
    bordered: true
  }
}

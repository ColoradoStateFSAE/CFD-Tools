"""
Application settings.

Preferences that apply to the whole application rather than to one
simulation. Per-simulation values live in the simulation editor.
"""
import os
import secrets

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QGroupBox, QLabel, QSpinBox,
    QCheckBox, QComboBox, QDialogButtonBox, QLineEdit, QHBoxLayout,
    QPushButton, QFileDialog, QWidget, QGridLayout, QScrollArea,
)
from PyQt6.QtCore import Qt, QSettings

import simtypes
from utils import notify


class SettingsDialog(QDialog):
    """Defaults applied to new simulations, plus environment information."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(520)

        self.store = QSettings("Ram Racing FSAE", "CFD Automation")

        # Scrolls, so the dialog fits on a laptop screen
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        content = QWidget()
        scroll.setWidget(content)
        outer.addWidget(scroll)
        self.resize(560, 760)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(12)

        heading = QLabel("Settings")
        heading.setObjectName("heading")
        layout.addWidget(heading)

        # ── Defaults for new simulations ─────────────────────────────────
        defaults = QGroupBox("Defaults for New Simulations")
        form = QFormLayout(defaults)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.sb_processes = QSpinBox()
        self.sb_processes.setRange(1, 512)
        form.addRow("Processes:", self.sb_processes)

        hint = QLabel("ThreadRipper 40–50 · Xeon Gold 60–70 · "
                      "Big Boi 128–170")
        hint.setObjectName("muted")
        form.addRow("", hint)

        self.combo_mpi = QComboBox()
        self.combo_mpi.addItems(["intel", "openmpi", "msmpi", "default"])
        form.addRow("MPI type:", self.combo_mpi)

        mpi_hint = QLabel("intel for Xeon Gold · openmpi for ThreadRipper")
        mpi_hint.setObjectName("muted")
        form.addRow("", mpi_hint)

        self.cb_double = QCheckBox("Double precision")
        form.addRow("", self.cb_double)

        self.cb_ensight = QCheckBox("Export EnSight Gold for ParaView")
        form.addRow("", self.cb_ensight)

        self.e_output = QLineEdit()
        self.e_output.setPlaceholderText(
            "Where the Project / Run / MAP folders are created")
        output_row = QWidget()
        browse_row = QHBoxLayout(output_row)
        browse_row.setContentsMargins(0, 0, 0, 0)
        browse_row.setSpacing(6)
        browse_row.addWidget(self.e_output, 1)
        browse = QPushButton("Browse…")
        browse.setFixedWidth(84)
        browse.clicked.connect(self._pick_output)
        browse_row.addWidget(browse)
        form.addRow("Output root:", output_row)

        root_note = QLabel(
            "Every simulation writes to "
            "&lt;root&gt;/&lt;project&gt;/&lt;run&gt;/&lt;point id&gt;, "
            "for example  Dauntless/R018/R018-MAP01.  Point ID matches the "
            "CFD Rolling Report, so a folder and its Master Log row share a "
            "name. Put this on the shared drive to keep the team's runs "
            "together.")
        root_note.setObjectName("muted")
        root_note.setWordWrap(True)
        form.addRow("", root_note)

        layout.addWidget(defaults)

        # ── Interface ────────────────────────────────────────────────────
        interface = QGroupBox("Interface")
        interface_form = QFormLayout(interface)
        interface_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.combo_log = QComboBox()
        self.combo_log.addItems(["INFO", "DEBUG", "WARNING"])
        interface_form.addRow("Log level:", self.combo_log)

        detail = QLabel("DEBUG shows every Fluent call, which is useful when "
                        "a simulation fails but very noisy otherwise.")
        detail.setObjectName("muted")
        detail.setWordWrap(True)
        interface_form.addRow("", detail)

        layout.addWidget(interface)

        # ── Phone monitor ────────────────────────────────────────────────
        monitor = QGroupBox("Phone Monitor")
        monitor_form = QFormLayout(monitor)
        monitor_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.cb_monitor = QCheckBox(
            "Serve the queue and log over the network")
        monitor_form.addRow("", self.cb_monitor)

        self.sb_monitor_port = QSpinBox()
        self.sb_monitor_port.setRange(1024, 65535)
        monitor_form.addRow("Port:", self.sb_monitor_port)

        monitor_note = QLabel(
            "Open the URL on a phone connected to the same Tailscale "
            "network to see live progress. No login: Tailscale is the "
            "access control, so do not expose this port outside it.")
        monitor_note.setObjectName("muted")
        monitor_note.setWordWrap(True)
        monitor_form.addRow("", monitor_note)

        layout.addWidget(monitor)

        # ── Notifications ────────────────────────────────────────────────
        alerts = QGroupBox("Phone Notifications (ntfy)")
        alerts_form = QFormLayout(alerts)
        alerts_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.cb_notify = QCheckBox("Send push notifications")
        alerts_form.addRow("", self.cb_notify)

        self.e_ntfy_server = QLineEdit()
        self.e_ntfy_server.setPlaceholderText(notify.DEFAULT_SERVER)
        alerts_form.addRow("Server:", self.e_ntfy_server)

        topic_row = QWidget()
        topic_layout = QHBoxLayout(topic_row)
        topic_layout.setContentsMargins(0, 0, 0, 0)
        topic_layout.setSpacing(6)
        self.e_ntfy_topic = QLineEdit()
        self.e_ntfy_topic.setPlaceholderText("e.g. ramracing-cfd-7f3k9q2m")
        topic_layout.addWidget(self.e_ntfy_topic, 1)
        generate = QPushButton("Generate")
        generate.setFixedWidth(84)
        generate.clicked.connect(lambda: self.e_ntfy_topic.setText(
            f"ramracing-cfd-{secrets.token_hex(5)}"))
        topic_layout.addWidget(generate)
        alerts_form.addRow("Topic:", topic_row)

        grid_widget = QWidget()
        grid = QGridLayout(grid_widget)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(18)
        self.cb_events = {}
        for i, (key, (label, _, _)) in enumerate(notify.EVENTS.items()):
            box = QCheckBox(label)
            self.cb_events[key] = box
            grid.addWidget(box, i // 2, i % 2)
        alerts_form.addRow("Notify on:", grid_widget)

        test_row = QWidget()
        test_layout = QHBoxLayout(test_row)
        test_layout.setContentsMargins(0, 0, 0, 0)
        test_button = QPushButton("Send test")
        test_button.setFixedWidth(100)
        test_button.clicked.connect(self._send_test)
        test_layout.addWidget(test_button)
        self.l_test = QLabel("")
        self.l_test.setObjectName("muted")
        test_layout.addWidget(self.l_test, 1)
        alerts_form.addRow("", test_row)

        alerts_note = QLabel(
            "Install the ntfy app on your phone and subscribe to the same "
            "topic. Anyone who knows the topic can read the messages, so "
            "use Generate for a random one.")
        alerts_note.setObjectName("muted")
        alerts_note.setWordWrap(True)
        alerts_form.addRow("", alerts_note)

        layout.addWidget(alerts)

        # ── Environment ──────────────────────────────────────────────────
        environment = QGroupBox("Environment")
        env_form = QFormLayout(environment)
        env_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        ansys = os.environ.get("AWP_ROOT261", "")
        ansys_label = QLabel(ansys or "not found")
        ansys_label.setWordWrap(True)
        ansys_label.setStyleSheet(
            "color: #98c379;" if ansys else "color: #e06c75;")
        env_form.addRow("Ansys 2026 R1:", ansys_label)

        if not ansys:
            fix = QLabel('setx AWP_ROOT261 "C:\\Program Files\\'
                         'ANSYS Inc\\v261" /M')
            fix.setObjectName("muted")
            fix.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse)
            env_form.addRow("", fix)

        types = QLabel(", ".join(name for _, name in simtypes.names()))
        types.setWordWrap(True)
        env_form.addRow("Simulation types:", types)

        layout.addWidget(environment)

        # ── Buttons ──────────────────────────────────────────────────────
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.RestoreDefaults)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        buttons.button(
            QDialogButtonBox.StandardButton.RestoreDefaults
        ).clicked.connect(self._restore)
        layout.addWidget(buttons)

        self._load()

    # ── Persistence ──────────────────────────────────────────────────────

    def _pick_output(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, "Output Root Folder", self.e_output.text())
        if path:
            self.e_output.setText(path)

    def _load(self) -> None:
        self.sb_processes.setValue(
            int(self.store.value("processes", 40)))
        self.cb_double.setChecked(
            self.store.value("double_precision", True, type=bool))
        self.combo_mpi.setCurrentText(self.store.value("mpi_type", "intel"))
        self.cb_ensight.setChecked(
            self.store.value("export_ensight", True, type=bool))
        self.e_output.setText(self.store.value("output_root", ""))
        self.combo_log.setCurrentText(self.store.value("log_level", "INFO"))
        self.cb_monitor.setChecked(
            self.store.value("monitor_enabled", True, type=bool))
        self.sb_monitor_port.setValue(
            int(self.store.value("monitor_port", 8765)))
        self.cb_notify.setChecked(
            self.store.value("notify_enabled", False, type=bool))
        self.e_ntfy_server.setText(
            self.store.value("notify_server", notify.DEFAULT_SERVER))
        self.e_ntfy_topic.setText(self.store.value("notify_topic", ""))
        enabled = _saved_events(self.store)
        for key, box in self.cb_events.items():
            box.setChecked(key in enabled)

    def _send_test(self) -> None:
        """Send one notification with what is typed now, before saving."""
        self._apply_notify_fields()
        self.l_test.setText("Sending…")
        self.l_test.repaint()
        ok, detail = notify.send(
            "Test", "Notifications from the CFD Automation Suite work.",
            tags="white_check_mark", wait=True)
        self.l_test.setText("Sent. Check your phone." if ok
                            else f"Failed: {detail}")
        self.l_test.setStyleSheet("" if ok else "color: #e06c75;")

    def _apply_notify_fields(self) -> None:
        notify.configure(
            enabled=self.cb_notify.isChecked(),
            topic=self.e_ntfy_topic.text(),
            server=self.e_ntfy_server.text() or notify.DEFAULT_SERVER,
            events=[k for k, b in self.cb_events.items() if b.isChecked()])

    def _save(self) -> None:
        self.store.setValue("processes", self.sb_processes.value())
        self.store.setValue("double_precision", self.cb_double.isChecked())
        self.store.setValue("mpi_type", self.combo_mpi.currentText())
        self.store.setValue("export_ensight", self.cb_ensight.isChecked())
        self.store.setValue("output_root", self.e_output.text().strip())
        self.store.setValue("log_level", self.combo_log.currentText())
        self.store.setValue("monitor_enabled", self.cb_monitor.isChecked())
        self.store.setValue("monitor_port", self.sb_monitor_port.value())
        self.store.setValue("notify_enabled", self.cb_notify.isChecked())
        self.store.setValue("notify_server",
                            self.e_ntfy_server.text().strip()
                            or notify.DEFAULT_SERVER)
        self.store.setValue("notify_topic", self.e_ntfy_topic.text().strip())
        self.store.setValue("notify_events", ",".join(
            k for k, b in self.cb_events.items() if b.isChecked()))
        apply_notifications()

        import logging
        logging.getLogger().setLevel(
            getattr(logging, self.combo_log.currentText(), logging.INFO))

        self.accept()

    def _restore(self) -> None:
        self.sb_processes.setValue(40)
        self.cb_double.setChecked(True)
        self.combo_mpi.setCurrentText("intel")
        self.cb_ensight.setChecked(True)
        self.e_output.clear()
        self.combo_log.setCurrentText("INFO")
        self.cb_monitor.setChecked(True)
        self.sb_monitor_port.setValue(8765)
        self.cb_notify.setChecked(False)
        self.e_ntfy_server.setText(notify.DEFAULT_SERVER)
        for box in self.cb_events.values():
            box.setChecked(True)


def _saved_events(store) -> set:
    """Event keys switched on in Settings. All of them until first saved."""
    saved = store.value("notify_events", None)
    if saved is None:
        return set(notify.EVENTS)
    return {k for k in str(saved).split(",") if k in notify.EVENTS}


def apply_notifications() -> None:
    """Push the saved notification settings into utils.notify."""
    store = QSettings("Ram Racing FSAE", "CFD Automation")
    notify.configure(
        enabled=store.value("notify_enabled", False, type=bool),
        topic=store.value("notify_topic", ""),
        server=store.value("notify_server", notify.DEFAULT_SERVER),
        events=_saved_events(store))


def apply_defaults(settings) -> None:
    """
    Apply the saved defaults to a fresh Settings instance.
    Called when a new simulation is created.
    """
    store = QSettings("Ram Racing FSAE", "CFD Automation")
    settings.processes = int(store.value("processes", settings.processes))
    settings.double_precision = store.value(
        "double_precision", settings.double_precision, type=bool)
    if hasattr(settings, "mpi_type"):
        settings.mpi_type = store.value("mpi_type", settings.mpi_type)
    settings.export_ensight = store.value(
        "export_ensight", settings.export_ensight, type=bool)
    root = store.value("output_root", "")
    if root and hasattr(settings, "output_root"):
        settings.output_root = root
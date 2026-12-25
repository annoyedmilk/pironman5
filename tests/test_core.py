import json
import logging
import socket

from pironman5.cli import _start_web, main
from pironman5.config import Config, WebConfig
from pironman5.core import Core
from pironman5.logger import setup_logging


def test_a_bad_history_database_does_not_stop_the_service(config):
    config.resolved_db_path.write_bytes(b"not a database" * 100)
    core = Core(config, mock=True)
    core.tick()
    assert core.history is None
    assert core.status_frame()["config"]["history"]["enable"] is True
    core.stop()


def test_a_used_port_does_not_stop_the_service(core):
    with socket.create_server(("127.0.0.1", 0)) as used:
        _start_web(core, WebConfig(host="127.0.0.1", port=used.getsockname()[1]))
    core.tick()


def _fail(*args):
    raise OSError("read-only file system")


def test_a_failed_save_does_not_revert_the_change_before(core, monkeypatch):
    core.update_config({"rgb": {"speed": 10}})
    monkeypatch.setattr(Config, "save", _fail)
    core.update_config({"fan": {"mode": "on"}})
    core.update_config({"rgb": {"brightness": 5}})
    assert (core.config.fan.mode, core.config.rgb.brightness) == ("on", 5)


def test_log_level_of_the_command_line_survives_other_changes(core):
    setup_logging("debug")
    core.update_config({"rgb": {"speed": 10}})
    assert logging.getLogger("pironman5").level == logging.DEBUG
    core.update_config({"system": {"log_level": "error"}})
    assert logging.getLogger("pironman5").level == logging.ERROR


def test_cli_reports_a_file_that_it_cannot_write(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(Config, "save", _fail)
    assert main(["config", "--config", str(tmp_path / "c.json"), "--set", "web.port", "80"]) == 2
    assert "read-only" in capsys.readouterr().err


def test_status_with_mock_reads_no_hardware(capsys):
    assert main(["status", "--mock"]) == 0
    assert "(mock)" in json.loads(capsys.readouterr().out)["model"]


def test_setting_enable_again_wakes_the_display(core):
    core.oled._wake_at -= core.config.oled.sleep_timeout + 1
    core.tick()
    assert core.status_frame()["oled_preview"]["awake"] is False
    core.update_config({"oled": {"enable": True}})
    core.tick()
    assert core.status_frame()["oled_preview"]["awake"] is True

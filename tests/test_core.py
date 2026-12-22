import socket

from pironman5.cli import _start_web
from pironman5.config import WebConfig
from pironman5.core import Core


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

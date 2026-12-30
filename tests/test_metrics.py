from pironman5.metrics import MockBoard, Sampler
from pironman5.metrics.status import _events


def test_sample_has_each_interface_and_the_connected_one_first():
    sample = Sampler(MockBoard()).read()
    wifi, wired = sample.interfaces
    assert (wifi.name, wifi.wireless, wifi.up, wifi.signal) == ("wlan0", True, True, -57)
    assert (wired.name, wired.wireless, wired.up, wired.ip) == ("eth0", False, False, None)
    assert wired.mac and sample.os and sample.firmware


def test_events_have_the_time_at_which_they_occur():
    ok, past, now = ({"undervoltage": state} for state in ("ok", "past", "now"))
    hit = ["undervoltage"]
    assert _events(now, ok, 999) == hit
    assert _events(past, ok, 999) == hit  # it came and went between two reads
    assert _events(past, past, 999) == []
    assert _events(past, None, 999) == []  # the service started late, the time is not known
    assert _events(past, past, 20) == hit  # it belongs to the boot
    assert _events(None, None, 20) == []


def test_each_sample_has_a_new_power_reading():
    board = MockBoard()
    sampler = Sampler(board)
    sampler.read()
    board.power = lambda: {"power_watts": 9.0, "input_voltage": 4.7}
    sample = sampler.read()
    assert (sample.power_watts, sample.input_voltage) == (9.0, 4.7)

"""Tests for StageProgress and ETA calculations using a fake clock."""
from sleepmo.utils.progress import StageProgress, format_duration


class FakeClock:
    def __init__(self, start_time: float = 1000.0):
        self.current_time = start_time

    def __call__(self) -> float:
        return self.current_time

    def advance(self, seconds: float):
        self.current_time += seconds


def test_format_duration():
    assert format_duration(45) == "00:00:45"
    assert format_duration(125) == "00:02:05"
    assert format_duration(3665) == "01:01:05"


def test_initial_benchmark_estimate(tmp_path):
    clock = FakeClock()
    progress = StageProgress(
        stage_name="benchmark_test",
        total_units=10,
        benchmark_seconds_per_unit=5.0,
        time_budget_seconds=100.0,
        log_dir=tmp_path,
        clock=clock,
    )
    initial_status = progress.get_initial_status()
    assert "ESTIMATE (benchmark)" in initial_status
    assert "00:00:50" in initial_status  # 10 units * 5s = 50s


def test_rolling_average_and_eta(tmp_path):
    clock = FakeClock()
    progress = StageProgress(
        stage_name="rolling_test",
        total_units=4,
        time_budget_seconds=100.0,
        log_dir=tmp_path,
        clock=clock,
    )

    # Unit 1 takes 10s
    clock.advance(10.0)
    msg1 = progress.update(1)
    assert "unit 1/4" in msg1
    assert "10.00s/unit" in msg1
    # 3 units remaining * 10s = 30s ETA
    assert "ETA 00:00:30" in msg1

    # Unit 2 takes 20s (rolling avg of 10 and 20 is 15s)
    clock.advance(20.0)
    msg2 = progress.update(2)
    assert "unit 2/4" in msg2
    assert "15.00s/unit" in msg2
    # 2 units remaining * 15s = 30s ETA
    assert "ETA 00:00:30" in msg2


def test_resume_counts_remaining_units_only(tmp_path):
    clock = FakeClock()
    # Resuming at unit 3 out of 5
    progress = StageProgress(
        stage_name="resume_test",
        total_units=5,
        start_unit=3,
        benchmark_seconds_per_unit=10.0,
        clock=clock,
    )
    initial_status = progress.get_initial_status()
    # 5 - 3 = 2 units remaining * 10s = 20s
    assert "00:00:20" in initial_status

    # Complete unit 4 in 12s
    clock.advance(12.0)
    msg = progress.update(4)
    assert "unit 4/5" in msg
    # 1 unit remaining * 12s = 12s ETA
    assert "ETA 00:00:12" in msg


def test_budget_exceeded_warning(tmp_path):
    clock = FakeClock()
    progress = StageProgress(
        stage_name="budget_test",
        total_units=5,
        time_budget_seconds=20.0,  # small budget
        clock=clock,
    )

    # Unit 1 takes 15s (leaving 5s budget, but 4 remaining units * 15s = 60s ETA)
    clock.advance(15.0)
    msg = progress.update(1)
    assert "WARNING: Projected finish exceeds stage budget!" in msg
    assert progress.budget_warning_issued is True

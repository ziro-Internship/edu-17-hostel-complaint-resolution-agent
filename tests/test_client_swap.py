from pathlib import Path
import yaml

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


def load_client(filename: str) -> dict:
    return yaml.safe_load((CONFIG_DIR / filename).read_text(encoding="utf-8"))


def test_primary_client_config_valid():
    cfg = load_client("client.yaml")
    assert cfg["client"]["id"] == "ziro-campus-hostel"
    assert set(["safety", "ragging", "harassment"]).issubset(
        set(cfg["human_approval_categories"])
    )


def test_second_client_swap_config_valid():
    primary = load_client("client.yaml")
    secondary = load_client("client_second_demo.yaml")

    assert secondary["client"]["id"] != primary["client"]["id"]
    assert secondary["client"]["name"] != primary["client"]["name"]
    assert secondary["staff_roster"]["water"] != primary["staff_roster"]["water"]
    assert set(["safety", "ragging", "harassment"]).issubset(
        set(secondary["human_approval_categories"])
    )
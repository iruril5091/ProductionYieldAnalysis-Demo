"""Fictional public defaults; private settings and credentials stay local."""
from dataclasses import dataclass, field
from pathlib import Path
import csv
import json
import os
import ssl
from ftplib import FTP, FTP_TLS

DEMO_ROOT = Path(__file__).resolve().parent / "demo_data"


@dataclass
class Settings:
    ftp_paths: list[str] = field(default_factory=lambda: [
        "/measurements", "/batch-yield", "/defect-yield", "/combined-yield"
    ])
    measurement_skip_rows: int = 2
    chip_ids: list[str] = field(default_factory=lambda: ["D1", "D2", "D3", "D4"])
    readings_per_chip: int = 3
    display_chips: list[str] = field(default_factory=lambda: ["D1", "D4"])
    gap_lower: float = 100
    gap_upper: float = 800
    gap_scale: float = 10
    target_type: str = "DEMO"
    expected_station: str = "DEMO-STATION"
    primary_defect: str = "D01"
    secondary_defect: str = "D02"
    defect_batch_column: int = 0
    defect_station_column: int = 1
    defect_chip_column: int = 2
    defect_code_column: int = 3
    primary_threshold: int = 3
    relaxed_threshold: int = 8
    pn_threshold: int = 4
    detail_columns: list[str] = field(default_factory=lambda: ["Detail A", "Detail B"])


def load_config() -> Settings:
    path = os.getenv("YIELD_ANALYSIS_CONFIG")
    if not path:
        return Settings()
    with open(path, encoding="utf-8") as stream:
        config = Settings(**json.load(stream))
    if len(config.ftp_paths) != 4 or len(config.detail_columns) != 2:
        raise ValueError("Expected four FTP paths and two detail columns")
    if config.readings_per_chip <= 0 or config.gap_scale <= 0 or config.gap_lower >= config.gap_upper:
        raise ValueError("Invalid measurement settings")
    if not set(config.display_chips).issubset(config.chip_ids):
        raise ValueError("Display chips must be configured chip IDs")
    if not 0 <= config.primary_threshold <= config.relaxed_threshold or config.pn_threshold < 0:
        raise ValueError("Invalid analysis thresholds")
    return config


def write_csv(path: Path, rows: list[list]) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(rows)


def generate_demo_data(root: Path = DEMO_ROOT) -> Path:
    """All data invented for this sample, never downloaded from a real system."""
    for path in Settings().ftp_paths:
        (root / path.lstrip("/")).mkdir(parents=True, exist_ok=True)
    rows = [["Fictional measurement demo"], ["No private inputs"]]
    rows += [
        ["2026-01-01", "DEMO-BATCH", "DEMO-TOOL", "DEMO-MODEL", idx, idx,
         80 if idx == 2 else 120 + idx * 20, 0, 0, 0]
        for idx in range(12)
    ]
    write_csv(root / "measurements" / "measurement_202601010900.csv", rows)
    header = ["#Sheet ID", "OPID", "Target Area", "LED Type", "LED Count",
              "Defect Count", "Detail A", "Detail B", "Judge", "ShiftX"]
    records = [
        ["BATCH-01", "DEMO-STATION", "A1", "DEMO", 100, 2, 0, 1, "O", 0],
        ["BATCH-01", "DEMO-STATION", "A2", "DEMO", 95, 7, 1, 2, "X", 0],
        ["BATCH-02", "DEMO-STATION", "A3", "DEMO", 80, 1, 0, 0, "O", 0],
        ["BATCH-03", "DEMO-STATION", "A4", "DEMO", 0, 0, 0, 0, "O", 0],
    ]
    for folder in ("batch-yield", "combined-yield"):
        write_csv(root / folder / "batch_202601010900_sum.csv", [header, *records[:2]])
        write_csv(root / folder / "batch_202601011000_sum.csv", [header, *records[2:]])
    defects = [["batch", "station", "chip", "code"],
               ["DEMO-01", "DEMO-STATION", "D1", "D01"],
               ["DEMO-01", "DEMO-STATION", "D2", "D02"]]
    defects.extend([["DEMO-01", "DEMO-STATION", "D3", "D01"]] * 5)
    defects.append(["DEMO-01", "DEMO-STATION", "D4", "D03"])
    write_csv(root / "defect-yield" / "defects_202601011000.csv", defects)
    return root


class DemoFTP:
    """FTP-shaped adapter over invented local files; no sockets opened."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.directory = self.root

    def cwd(self, path: str) -> None:
        directory = (self.root / path.lstrip("/")).resolve()
        if not directory.is_relative_to(self.root) or not directory.is_dir():
            raise ValueError("Unknown demo directory")
        self.directory = directory

    def nlst(self) -> list[str]:
        return sorted(p.name for p in self.directory.iterdir() if p.is_file())

    def retrbinary(self, command: str, callback) -> None:
        if not command.startswith("RETR "):
            raise ValueError("Unsupported demo command")
        name = command[5:]
        if name != Path(name).name or "/" in name or "\\" in name:
            raise ValueError("Expected a filename")
        file = (self.directory / name).resolve()
        if not file.is_relative_to(self.root) or not file.is_file():
            raise ValueError("Unknown demo file")
        with file.open("rb") as stream:
            while chunk := stream.read(8192):
                callback(chunk)

    def quit(self) -> None:
        pass


def open_ftp(config: Settings):
    mode = os.getenv("YIELD_FTP_MODE", "demo").lower()
    if mode == "demo":
        return DemoFTP(generate_demo_data())
    if mode not in {"ftps", "ftp"}:
        raise ValueError("YIELD_FTP_MODE must be demo, ftps or ftp")
    required = ("YIELD_FTP_HOST", "YIELD_FTP_USER", "YIELD_FTP_PASSWORD")
    if not all(os.getenv(key) for key in required):
        raise ValueError("Missing local FTP settings; demo mode needs no credentials")
    connection = FTP_TLS(context=ssl.create_default_context()) if mode == "ftps" else FTP()
    try:
        connection.connect(os.environ["YIELD_FTP_HOST"], int(os.getenv("YIELD_FTP_PORT", "21")), timeout=15)
        connection.login(os.environ["YIELD_FTP_USER"], os.environ["YIELD_FTP_PASSWORD"])
        if isinstance(connection, FTP_TLS):
            connection.prot_p()
        return connection
    except Exception:
        connection.close()
        raise


if __name__ == "__main__":
    print("Fictional sample files generated:", generate_demo_data())

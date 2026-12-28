"""Download the Complete Journey files into data/raw (skips files already there)."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

BASE = "https://raw.githubusercontent.com/bradleyboehmke/completejourney/master/data/"
FILES = [
    "transactions.rds", "campaigns.rda", "campaign_descriptions.rda",
    "coupon_redemptions.rda", "coupons.rda", "products.rda", "demographics.rda",
]
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def fetch(name):
    target = RAW / name
    if not target.exists():
        with urlopen(BASE + name, timeout=60) as r:
            body = r.read()
        part = target.with_suffix(target.suffix + ".part")
        part.write_bytes(body)
        part.replace(target)  # never leave a half-written file under the real name
    return name, target.stat().st_size


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for name, size in pool.map(fetch, FILES):
            print(f"{name:28} {size:>12,}")


if __name__ == "__main__":
    main()

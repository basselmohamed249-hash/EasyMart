import sqlite3
import subprocess
from pathlib import Path
from PIL import Image, ImageOps
from concurrent.futures import ThreadPoolExecutor
from database import DB_PATH

ASSETS = Path(__file__).parent / "assets"
ASSETS.mkdir(exist_ok=True)

with sqlite3.connect(DB_PATH) as conn:
    products = conn.execute("""
        SELECT id, name, image_url
        FROM products
        WHERE image_url LIKE 'https://cdn.dummyjson.com/%'
    """).fetchall()

def download(product):
    pid, name, url = product
    url = url.replace(chr(39), '%27')

    destination = ASSETS / f"{pid}.png"
    temp = ASSETS / f"{pid}.webp"

    if destination.exists():
        return "skipped"

    try:
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                f"Invoke-WebRequest -Uri '{url}' -OutFile '{temp}' -ErrorAction Stop"
            ],
            check=True,
            capture_output=True,
            timeout=60
        )

        with Image.open(temp) as image:
            image = ImageOps.contain(
                image.convert("RGBA"), (300, 220)
            )

            canvas = Image.new(
                "RGBA", (300, 220), "white"
            )

            canvas.paste(
                image,
                (
                    (300 - image.width) // 2,
                    (220 - image.height) // 2
                ),
                image
            )

            canvas.convert("RGB").save(destination)

        print(f"OK: {name}")
        return "downloaded"

    except Exception as error:
        print(f"FAILED: {name} - {error}")
        return "failed"

    finally:
        temp.unlink(missing_ok=True)

with ThreadPoolExecutor(max_workers=5) as executor:
    results = list(executor.map(download, products))

print("\nDOWNLOAD COMPLETED")
print("Downloaded:", results.count("downloaded"))
print("Already exists:", results.count("skipped"))
print("Failed:", results.count("failed"))

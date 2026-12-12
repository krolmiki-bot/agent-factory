"""Render the offline demo and metrics output with an installed Chrome."""

import argparse
import html
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def command_output(target, directory):
    return subprocess.check_output(
        ["make", "-s", target], cwd=directory, text=True, encoding="utf-8"
    ).strip()


def render(chrome, scratch, name, title, command, output):
    page = scratch / f"{name}.html"
    page.write_text(
        f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{title}</title>
<style>
* {{ box-sizing: border-box }}
body {{ margin: 0; padding: 45px 54px; background: #e8eee9; color: #17362d;
        font: 20px system-ui, sans-serif }}
p {{ margin: 0 0 8px; color: #3a6255; font: 600 18px system-ui, sans-serif }}
h1 {{ margin: 0 0 24px; font-size: 41px; line-height: 1.15 }}
section {{ padding: 25px 28px; background: #112a23; color: #edf5ef;
           border-radius: 12px; box-shadow: 0 12px 30px #17362d26 }}
code, pre {{ font: 17px/1.53 ui-monospace, Menlo, monospace }}
code {{ color: #b6e0a9 }}
pre {{ margin: 12px 0 0; white-space: pre-wrap }}
</style>
<body>
<p>Agent Factory</p>
<h1>{title}</h1>
<section><code>$ {command}</code><pre>{html.escape(output)}</pre></section>
</body>
</html>
""",
        encoding="utf-8",
    )
    png = scratch / f"{name}.png"
    launch = [chrome]
    sandbox = Path("/usr/bin/sandbox-exec")
    if sandbox.is_file():
        # Chrome cannot nest its sandbox inside the macOS IP restriction.
        profile = "(version 1) (allow default) (deny network* (remote ip)) (deny network* (local ip))"
        launch = [str(sandbox), "-p", profile, chrome, "--no-sandbox", "--disable-breakpad"]
    subprocess.run(
        [
            *launch,
            "--headless=new",
            "--disable-background-networking",
            "--disable-component-update",
            "--no-first-run",
            "--no-default-browser-check",
            "--host-resolver-rules=MAP * ~NOTFOUND",
            f"--user-data-dir={scratch / 'chrome-profile'}",
            f"--screenshot={png}",
            "--window-size=1000,700",
            "--force-device-scale-factor=1",
            "--hide-scrollbars",
            page.as_uri(),
        ],
        check=True,
        timeout=30,
    )
    return png


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome", default=str(CHROME), help="path to the Chrome executable")
    args = parser.parse_args()
    destination = ROOT / "docs" / "img"
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="agent-factory-screenshots-") as directory:
        scratch = Path(directory)
        # Run metrics on a copy because the command writes results/metrics.json.
        shutil.copy2(ROOT / "Makefile", scratch)
        for folder in ("factory", "demo", "data"):
            shutil.copytree(ROOT / folder, scratch / folder, ignore=shutil.ignore_patterns("__pycache__"))
        demo_output = command_output("demo", scratch).splitlines()
        start = next(index for index, line in enumerate(demo_output) if line.startswith("Gate green on"))
        demo_excerpt = "\n".join(demo_output[start:])
        metrics_output = command_output("metrics", scratch)
        demo = render(args.chrome, scratch, "demo", "Approval follows the build", "make demo", demo_excerpt)
        metrics = render(args.chrome, scratch, "metrics", "Recorded review runs", "make metrics", metrics_output)
        for png in (demo, metrics):
            shutil.copyfile(png, destination / png.name)


if __name__ == "__main__":
    main()

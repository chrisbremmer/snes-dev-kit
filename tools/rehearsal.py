"""Recheck the selected development ROM without executing the current project source."""
from base64 import b64encode
from html import escape
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory, mkdtemp

if __package__:
    from . import restart_mock, sdk, replay
else:
    import restart_mock, sdk, replay


def run_core(core, rom, script, reference):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "game.sfc").write_bytes(rom)
        (folder / "script.json").write_bytes(script)
        child = subprocess.run([sys.executable, sdk.KIT / "tools/replay.py", "game.sfc",
                                "script.json", "--core", core], cwd=folder,
                               capture_output=True, timeout=120)
    if child.returncode:
        reason = "Check installation and script assertions."
        if child.stdout:
            failed = json.loads(child.stdout)
            reason = failed.get("error", reason) + " " + failed.get("evidence", "")
        raise ValueError(f"{core} replay failed. {reason}")
    result = json.loads(child.stdout)
    return validate_run(core, rom, script, reference, result)


def validate_run(core, rom, script, reference, result):
    evidence = Path(result["evidence"])
    digest = replay.sha(rom)
    if (result["ok"] is not True or result["rom_sha256"] != digest
            or evidence.parent != sdk.KIT / "artifacts" / digest / "replays"
            or evidence.resolve() != evidence
            or sdk.read_file(evidence / "game.sfc", 32768) != rom
            or sdk.read_file(evidence / "script.json", 65536) != script):
        raise ValueError("Replay inputs disagree")
    raw = sdk.read_file(evidence / "trace.json", 1024 * 1024)
    report = json.loads(raw)
    steps = replay.parse_script(script)
    if (not isinstance(report["trace"], list) or report["core"] != core or report["passed"] is not True
            or report["rom_sha256"] != digest or report["script_sha256"] != replay.sha(script)
            or len(report["trace"]) != len(steps)):
        raise ValueError("Replay identity changed")
    images, changes, hashes = [], [], {}
    for i, step in enumerate(steps, 1):
        image = sdk.read_file(evidence / f"{i:02}.png", 262144)
        row = replay.checkpoint(i, step, replay.sha(image), hashes)
        if row != report["trace"][i-1] or not all(row["checks"].values()):
            raise ValueError("Inconsistent replay checkpoint")
        if row["png_sha256"] != reference[i-1]["png_sha256"]:
            changes.append(step["label"])
        images.append(b64encode(image).decode("ascii"))
    if core == "bsnes" and changes:
        raise ValueError("Primary frame hashes changed at " + ", ".join(changes))
    return dict(core=core, trace_sha256=replay.sha(raw), run=evidence.name,
                revision=report["core_revision"], differences=changes), images


def page(report, steps, images):
    title = escape(report['title'])
    text = [f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Rehearsal</title>
<style>
body{{margin:auto;max-width:960px;padding:4vw;background:#09182a;color:#eaf4ff;font:16px/1.5 system-ui}}
h1,h2,p{{margin:.5em 0}} strong,small{{color:#74ead1}} code{{overflow-wrap:anywhere}}
section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,255px),1fr));gap:16px}}
figure{{margin:0;background:#122944;padding:12px;border-radius:10px}}
img{{display:block;width:100%;image-rendering:pixelated;margin:8px 0}}
table{{width:100%;border-collapse:collapse}}td,th{{text-align:left;padding:.55em;border-bottom:1px solid #37536a}}
aside{{border-left:4px solid #ffc460;padding-left:12px;margin:20px 0}}
</style><main><strong>SNES DEV KIT / SOFTWARE REHEARSAL</strong>
<h1>{title}</h1><code>{report['sha256']}</code>
<p>Last passing build · {report['assertions']} assertions · {len(steps)} checkpoints</p>
<aside>Simulation only. Hardware boot, sound, gameplay and save persistence are untested.</aside>"""]
    if not report["sources_match"] or not report["default_script_matches"]:
        text.append("<aside>Source or default test differs or is unavailable. Showing the archived test.</aside>")
    for run in report['runs']:
        core = run['core']
        change = ", ".join(run["differences"]) or "none"
        text.append(f"<h2>{core}</h2><p>PNG differences from the selected run · {escape(change)}</p><section>")
        for step, image in zip(steps, images[core]):
            label = escape(step['label'])
            buttons = escape(' + '.join(step.get('buttons', [])) or 'release')
            text.append(f'<figure><strong>{label}</strong><img alt="{label}" src="data:image/png;base64,{image}">'
                        f'<small>{buttons} · {step["frames"]} frames</small></figure>')
        text.append("</section>")
    text.append("<h2>Simulated SD recovery</h2><table><tr><th>Fault</th><th>Writes</th>"
                "<th>Transfer</th><th>Read-back</th></tr>")
    for row in report["simulations"]:
        receipt = row["inspection"]
        text.append(f"<tr><td>{row['fault']}</td><td>{row['simulated_writes']}</td>"
                    f"<td>{receipt['transfer']}</td><td>{receipt['readback']}</td></tr>")
    text.append("</table><p>Each row uses a fresh mock target. A matching read-back after a lost reply "
                "leaves the transfer uncertain. No write was retried.</p></main></html>")
    return ''.join(text)


def rehearse(project, both=False):
    current = sdk.status(project)
    last = current["last_tested"]
    if not last:
        raise ValueError("Run sdk.py test on a generated project first")
    rom = sdk.preview_bytes(last)
    evidence = Path(last["evidence"])
    script = sdk.read_file(evidence / "script.json", 65536)
    if replay.sha(script) != last["script_sha256"]:
        raise ValueError("Archived test changed")
    trace = sdk.read_file(evidence / "trace.json", 1024 * 1024)
    if replay.sha(trace) != last["trace_sha256"]:
        raise ValueError("Selected trace changed")
    reference = json.loads(trace)["trace"]
    report = dict(schema=1, simulation=True, hardware="untested", sha256=last["sha256"],
                  project_id=current["project"]["id"], title=last["title"],
                  selected_run=evidence.name, selected_trace_sha256=replay.sha(trace),
                  script_sha256=last["script_sha256"], assertions=last["assertions"],
                  sources_match=current["sources_match"], default_script_matches=current["default_script_matches"],
                  runs=[], simulations=[])
    images = {}
    for name in (["bsnes", "snes9x"] if both else ["bsnes"]):
        try:
            run, images[name] = run_core(name, rom, script, reference)
        except (KeyError, TypeError, IndexError, RecursionError, AttributeError) as exc:
            raise ValueError("Malformed replay worker evidence") from exc
        report["runs"].append(run)
    for fault in restart_mock.EXPECTED:
        result = restart_mock.exercise(rom, fault)
        if result["inspection"]["review"]["sha256"] != last["sha256"]:
            raise ValueError("Simulated transfer used a different ROM")
        report["simulations"].append(result)
    if sdk.status(project) != current:
        raise ValueError("Project selection or status changed during rehearsal")
    base = sdk.KIT / "artifacts" / last["sha256"] / "rehearsals"
    if base.resolve() != base:
        raise ValueError("Redirected rehearsal output")
    base.mkdir(parents=True, exist_ok=True)
    out = Path(mkdtemp(dir=base))
    html = page(report, replay.parse_script(script), images).encode()
    report["html_sha256"] = replay.sha(html)
    (out / "index.html").write_bytes(html)
    (out / "verification.json").write_text(json.dumps(report, indent=2))
    return dict(report, report=str(out / "index.html"))

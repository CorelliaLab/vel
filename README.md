# Virtual Electronics Laboratory • 0.1

Local verification of design basics, PCB connectivity and selected behaviors. Python 3.10+ standard library. KiCad CLI 10 with symbol and footprint libraries for full checks. Tested on Linux with KiCad 10.0.8. Uses no AI, telemetry, external APIs or remote services. Use trusted project files and local library paths.

## Explore VEL

[Project site](https://corellialab.github.io/vel/) · [Demos](https://corellialab.github.io/vel/demos/) · [Code X-Ray](https://corellialab.github.io/vel/xray/) · [Methods](https://corellialab.github.io/vel/methods/)

The demo viewer compares saved KiCad and Python runs. The UART sandbox executes a separate one-byte experiment in the browser. The methods note documents which conclusions are supported. No video is required.

## Start here

Open baseline/atlas.html and baseline/defects.html directly for saved results. On Windows, install Python with the launcher and double-click run.cmd for a fresh Atlas run. On all platforms open a terminal in the extracted VEL folder. Use python3 or py -3 if necessary.

```sh
python bench.py atlas --campaign
python bench.py orbit
python demo.py
python -m unittest -v
```

Results go to results/ as HTML and JSON. Files for the same profile are replaced. Use --out another-folder to keep separate runs. Check exit codes before reading results. An input error can leave an older file in place. The demonstration prints expected failures for three temporary copies. It never edits the original boards. The test suite skips two integration tests without kicad-cli on PATH.

## Test a different board

```sh
python bench.py "path/to/board.kicad_pcb"
python bench.py "path/to/board.kicad_pcb" --quick
python bench.py atlas --fault low:ETH_CS
python bench.py orbit --fault open:J1.1
```

A bare PCB gets generic checks only. Keep the matching .kicad_pro, .kicad_sch, .kicad_dru and local libraries in the same directory. Use simple flat project directories. Nested projects, remote libraries and path dependencies outside the directory are unsupported. A private temporary copy is used for KiCad. Use --kicad with the executable path when necessary. Without KiCad or with --quick, copper and native checks remain unverified. For an Atlas revision copy atlas/ to a new directory, replace design files and run python bench.py on that directory. Preserve the pin identities. Review the test plan separately before changing expectations.

## What each verdict means

- Exit 0 PASS applies to the tests in the selected plan only. Excluded capabilities are listed separately.
- Exit 1 FAIL means a configured assertion failed. A deliberately injected fault can produce this result.
- Exit 2 UNVERIFIED means a check lacks evidence, a warning needs review, a profile is absent or an input failed. Failures take priority over unresolved checks.
- Campaign sensitivity is separate from the board verdict. The Atlas campaign counts 22 modeled pad opens, 22 stuck levels and 10 bridges between neighbors by sorted name. The three missed cases concern interrupt and reset. No claim about all possible shorts.
- Logical simulations deliberately continue when copper fails. Their PASS describes behavior under the assumed connectivity. The failing physical check still fails the overall run.

## Extending the suite

Each plan.json names the board stem, scan description and limits. Optional parts map exact references to expected value strings. Optional nets specify required pad memberships by name. These assertions cover only the listed pins. BOM columns are References (space separated), Qty, Value or part, Footprint. Only the Atlas unconnected mounting hole style is exempt. No general DNP handling.

Scan profiles reference synthetic BSDL or explicit cell lists. The links driver applies complementary address patterns through virtual fixtures. The version driver supports only the bundled Atlas scan layout and a minimal W5500 response. The UART driver accepts any four declared endpoints, a byte list and two integer baud rates. It drives ideal 8N1 in each direction with rational sample times. No oscillator noise, propagation delay, contention timing, firmware or serial hardware is modeled.

KiCad uses project settings, including ignored checks. See each ERC and DRC row. A clean result cannot detect a wrong requirement shared by both schematic and layout. The Atlas bindings reflect the earlier project and have not been independently certified. Input hashes help compare runs but are not a complete environment lock. Use the same tool versions, local libraries and project settings when reproducing results. Do not send synthetic vectors to hardware.

## Examples and provenance

Atlas and Orbit144 are copies of the user's existing projects. The vjtag engine and fixtures derive from CorelliaLab/virtual_jtag commit 28d749a. The examples are included for offline regression testing. No uploaded checklist PDF is redistributed. The suite implements selected checks, not the entire checklist collection.

## Updating the site

Publish from main, /docs. Preview using `python -m http.server 8000 --directory docs --bind 127.0.0.1` and open http://127.0.0.1:8000/.

The [VEL X-Ray](https://corellialab.github.io/vel/xray/) embeds the canonical [CorelliaLab viewer](https://github.com/CorelliaLab/xray/tree/50ac96170723e38a956e59a65880c56b6eec24b0) with the VEL snapshot selected. Double-click a file to drill down, press T to toggle tethers, or choose a circuit and isolate its symbols. The graph is a static approximation of Python dependencies. The demo links open individual functions. VEL explanations live in tools/vel-notes.json, separate from the generated source and metrics.

Rebuild from the repository root using a POSIX shell, Git, Python 3.10+, Node 22+, npm and a full X-Ray checkout. The script uses a temporary copy of the pinned upstream version and downloads build dependencies. The built viewer serves fonts and data locally. See [notices](docs/xray/NOTICES.txt).

```sh
sh tools/build-xray.sh ../xray
```

The [JSON snapshot](docs/xray/vel.xray.json) can also be imported into the upstream viewer. The [XML sitemap](docs/xray/vel.xray.xml) is generated by the same extraction. To update the separate demo reports, run the following and review results before publishing. Orbit exits 2 for unverified application behavior.

```sh
python bench.py atlas --campaign
python bench.py orbit
python demo.py
cp results/atlas.json results/orbit.json results/defects.json docs/demos/
```

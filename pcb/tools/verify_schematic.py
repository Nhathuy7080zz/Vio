"""Check the Vio schematic against the Step 1 documents. Needs KiCad 10 and Python 3.10+.

    python pcb/tools/verify_schematic.py

Reads only the files KiCad exports (ERC report, netlist) and docs/01, 02 and 03.
Exit code 0 means every check passed.

expected_connections.txt freezes every pin of every part, as reviewed at the end of Session 2A.
When you change the schematic on purpose, change that file by hand too, after checking the datasheet.
"""
import collections, csv, json, os, re, subprocess, sys, tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PCB = os.path.join(ROOT, "pcb")
DOCS = os.path.join(ROOT, "docs")
KICAD = os.environ.get("KICAD10_DIR", r"C:\Program Files\KiCad\10.0")
CLI = os.path.join(KICAD, "bin", "kicad-cli.exe" if os.name == "nt" else "kicad-cli")
FPLIB = os.environ.get("KICAD10_FOOTPRINT_DIR", os.path.join(KICAD, "share", "kicad", "footprints"))
SCH = os.path.join(PCB, "Vio.kicad_sch")
results = []


def check(name, bad, detail=""):
    bad = list(bad)
    results.append(not bad)
    print(f"{'PASS' if not bad else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    for b in bad[:12]:
        print("        ", b)


def sexpr(text):
    stack = [[]]
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"|([()])|([^\s()"]+)', text):
        if m[2] == "(":
            stack.append([])
        elif m[2] == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(m[1].replace('\\"', '"') if m[1] is not None else m[3])
    return stack[0][0]


def kids(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def kid(node, key, default=""):
    k = kids(node, key)
    return k[0][1] if k and len(k[0]) > 1 else default


# ---------------------------------------------------------------- exports
tmp = tempfile.mkdtemp(prefix="vio_")
erc_file, net_file, bom_file = (os.path.join(tmp, f) for f in ("erc.json", "vio.net", "bom.csv"))
subprocess.run([CLI, "sch", "erc", "--format", "json", "--severity-all", "-o", erc_file, SCH], check=True, capture_output=True)
subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_file, SCH], check=True, capture_output=True)
subprocess.run([CLI, "sch", "export", "bom", "--fields", "Reference,Value,Footprint,MPN,BOM_Line", "--labels", "ref,value,fp,MPN,BOM_Line",
                "--group-by", "", "-o", bom_file, SCH], check=True, capture_output=True)
erc = json.load(open(erc_file, encoding="utf-8"))
net = sexpr(open(net_file, encoding="utf-8").read())

parts = {}
for c in kids(kids(net, "components")[0], "comp"):
    fields = {kid(f, "name"): (f[2] if len(f) > 2 and isinstance(f[2], str) else "") for f in kids(kids(c, "fields")[0], "field")} if kids(c, "fields") else {}
    flags = {kid(p, "name") for p in kids(c, "property")}
    parts[kid(c, "ref")] = dict(value=kid(c, "value"), fp=kid(c, "footprint"), fields=fields, flags=flags)
# KiCad leaves parts that are not on the board out of the netlist, but not out of the BOM
for r in csv.DictReader(open(bom_file, encoding="utf-8-sig")):
    if r["ref"] in parts:
        assert (parts[r["ref"]]["fp"], parts[r["ref"]]["value"]) == (r["fp"], r["value"]), r
    else:
        parts[r["ref"]] = dict(value=r["value"], fp=r["fp"], fields={"MPN": r["MPN"], "BOM_Line": r["BOM_Line"]}, flags={"off_board"})
nets, pin_net = {}, {}
for n in kids(kids(net, "nets")[0], "net"):
    name = kid(n, "name").split("/")[-1]
    if kid(n, "name").startswith("unconnected-"):
        name = None
    for node in kids(n, "node"):
        pin_net[(kid(node, "ref"), kid(node, "pin"))] = name
        if name:
            nets.setdefault(name, []).append((kid(node, "ref"), kid(node, "pin")))

# ---------------------------------------------------------------- ERC
viol = [(v["severity"], v["type"], " / ".join(i["description"] for i in v["items"])) for s in erc["sheets"] for v in s["violations"]]
check("ERC has no errors", [v for v in viol if v[0] == "error"], f"{sum(v[0] == 'warning' for v in viol)} warnings")
known = [v for v in viol if v[1] == "pin_to_pin" and re.search(r"U12 Pin (3|6) ", v[2])]
check("ERC warnings are only the two known ones (DRV8833 sense pins on ground)", [v for v in viol if v not in known])

# ---------------------------------------------------------------- BOM
bom = list(csv.DictReader(open(os.path.join(DOCS, "02_bom.csv"), encoding="utf-8-sig")))


def expand(group):
    out = []
    for g in group.split(","):
        m = re.fullmatch(r"([A-Z]+)(\d+)-[A-Z]+(\d+)", g)
        out += [f"{m[1]}{i}" for i in range(int(m[2]), int(m[3]) + 1)] if m else [g]
    return out


line_of, bad_ref, bad_qty, bad_mpn = {}, [], [], []
for r in bom:
    g = r["Designator_Group"]
    have = sorted(k for k, p in parts.items() if p["fields"].get("BOM_Line") == g)
    if not g.startswith("R-") and have != sorted(expand(g)):
        bad_ref.append(f"{g}: schematic has {have}")
    if len(have) != int(r["Qty"]):
        bad_qty.append(f"{g}: BOM {r['Qty']}, schematic {len(have)}")
    for k in have:
        line_of[k] = g
        if parts[k]["fields"].get("MPN") != r["Exact_Part_Name"]:
            bad_mpn.append(f"{k}: {parts[k]['fields'].get('MPN')!r}")
check("BOM references match", bad_ref, f"{len(bom)} lines")
check("BOM quantities match", bad_qty, f"{sum(int(r['Qty']) for r in bom)} parts")
check("BOM part names match", bad_mpn)
free = {k for k in parts if k not in line_of}
check("Parts outside the BOM are only J6, JP1, test pads and screw holes", [k for k in free if not re.fullmatch(r"J6|JP1|TP\d+|H\d", k)])
VALUES = {"R-1K": "1k", "R-2K2": "2.2k", "R-10K": "10k", "R-100K": "100k", "R-100": "100R", "R-22": "22R", "R-5K1": "5.1k", "R-10": "10R",
          "C1-C4": "100uF", "C5-C14": "22uF", "C17-C22": "10uF", "C25-C31": "1uF", "C37-C53": "100nF", "L1-L3": "4.7uH"}
check("Passive values match their BOM line", [f"{k} {parts[k]['value']} on {g}" for k, g in line_of.items() if g in VALUES and parts[k]["value"].split()[0] != VALUES[g]])
total = sum(int(r["Unit_Price_VND"]) * int(r["Order_Qty"]) for r in bom) + 316080 + 150000
md = open(os.path.join(DOCS, "02_bom.md"), encoding="utf-8").read()
check("Landed total matches 02_bom.md", [] if f"**{total:,}**".replace(",", ".") in md else [total], f"{total:,} VND".replace(",", "."))

# ---------------------------------------------------------------- footprints
dims = json.load(open(os.path.join(DOCS, "03_component_dimensions.json"), encoding="utf-8"))
table = {kid(l, "name"): kid(l, "uri").replace("${KIPRJMOD}", PCB) for l in kids(sexpr(open(os.path.join(PCB, "fp-lib-table"), encoding="utf-8").read()), "lib")}
DRAWN = {"SW2,SW3": "Vio:SW_Tact_3x4mm_H2.5mm_2P", "MOD2": "Vio:GY-BMI160_18.4x13mm", "J21": "Vio:FPC_24P_P0.5mm_BottomContact",
         "J12": "Vio:XH2.54_1x02_P2.50mm_Horizontal_7.5x7.2mm", "L1-L3": "Vio:L_CD53_5.8x5.2mm"}
ALIAS = {"U2": "TP4056_ESOP-8", "U12": "DRV8833PWP_HTSSOP-16", "F2": "Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder", "J2-J5": "JST_SH_SM06B-SRSS-TB", "J8": "JST_SH_BM08B-SRSS-TB"}
bad = []
json_lines = {c["designators"]: c for c in dims["components"]}
for g, c in json_lines.items():
    f = c.get("footprint")
    if not f:
        continue
    refs = [k for k, v in line_of.items() if v == g]
    if not refs:
        bad.append(f"{g}: not in the schematic")
    want = DRAWN.get(g) or ALIAS.get(g) or f["source"].replace("Espressif kicad-libraries: ", "").replace("KiCad ", "").split(".")[0 if "Pad" not in f["source"] else slice(None)]
    want = want if isinstance(want, str) else f["source"].replace("KiCad ", "")
    for k in refs:
        name = parts[k]["fp"]
        if want.split(":")[-1] not in name:
            bad.append(f"{k}: {name}, 03 says {want}")
check("Footprints match 03_component_dimensions.json", bad, f"{sum(bool(c.get('footprint')) for c in json_lines.values())} lines")
check("03 and 02 list the same lines", set(json_lines) ^ {r["Designator_Group"] for r in bom})
check("03 and 02 list the same quantities", [f"{g}: {json_lines[g]['qty']}" for r in bom if (g := r["Designator_Group"]) in json_lines and json_lines[g]["qty"] != int(r["Qty"])])

missing, padbad, fpcache = [], [], {}
for k, p in parts.items():
    if "off_board" in p["flags"] or not p["fp"]:
        if not (line_of.get(k) and not json_lines[line_of[k]].get("footprint")):
            missing.append(f"{k}: no footprint")
        continue
    lib, name = p["fp"].split(":")
    path = os.path.join(table.get(lib, os.path.join(FPLIB, lib + ".pretty")), name + ".kicad_mod")
    if not os.path.exists(path):
        missing.append(f"{k}: {p['fp']}")
        continue
    if path not in fpcache:
        fpcache[path] = {x[1] for x in kids(sexpr(open(path, encoding="utf-8").read()), "pad") if x[1]}
    pins = {b for a, b in pin_net if a == k}
    if pins != fpcache[path]:
        padbad.append(f"{k}: pins without pad {sorted(pins - fpcache[path])}, pads without pin {sorted(fpcache[path] - pins)}")
check("Every footprint exists in KiCad 10 or pcb/libs", missing, f"{len(fpcache)} different footprints")
check("Symbol pins and footprint pads agree one to one", padbad)

# ---------------------------------------------------------------- pin map
arch = open(os.path.join(DOCS, "01_system_architecture.md"), encoding="utf-8").read()
RENAME = {"USB-C D-": "USB_D-", "USB-C D+": "USB_D+", "Test pad only": "GPIO60", "BOOT button": "BOOT", "Not connected": None}
rows = re.findall(r"^\| (\d+|DM|DP) \| (\d+) \| ([^|]+) \| ([^|]*) \| ([^|]*)\|", arch, re.M)
bad, reset = [], []


dnp = {k for k, p in parts.items() if "dnp" in p["flags"]}
ON_MODULE = {"I2C1_SCL", "I2C1_SDA"}  # pulled up on the bought modules, R33 and R34 stay empty


def tied(name, rail):
    """True if one fitted resistor joins the net to the rail."""
    return any(r.startswith("R") and r not in dnp and pin_net.get((r, "2" if p == "1" else "1")) == rail for r, p in nets.get(name, []))


for gpio, pin, sig, _, state in rows:
    sig = re.split(r" \(|, ", sig.strip())[0]
    want = RENAME.get(sig, sig)
    got = pin_net.get(("U1", pin), "missing")
    if got != want:
        bad.append(f"GPIO{gpio} pin {pin}: {got}, 01 says {want}")
    state = state.strip()
    if re.match(r"Pulled up|10 k pull-up", state) and want not in ON_MODULE and not tied(want, "+3V3"):
        reset.append(f"{want}: no pull-up")
    if state.startswith("Pulled down") and not tied(want, "GND"):
        reset.append(f"{want}: no pull-down")
check("ESP32-S31 pins match the pin map in 01", bad, f"{len(rows)} rows")
check("Module supply, enable and ground pins", [p for p, w in (("1", "GND"), ("40", "GND"), ("41", "GND"), ("2", "+3V3"), ("3", "EN")) if pin_net.get(("U1", p)) != w])
check("Reset states in 01 have their resistor", reset)
check("Actuator lines stay low in reset", [n for n in ("SERVO_EN", "SERVO_HEAD", "SERVO_LIFT", "IR_TX", "AMP_ENABLE", "CLIFF_LED_FRONT", "CLIFF_LED_REAR") if not tied(n, "GND")])
check("Only R33 and R34 are not fitted", dnp ^ {"R33", "R34"})

# ---------------------------------------------------------------- test pads, connectivity, set points
PADS = ["USB_SERIAL_JTAG_D-", "USB_SERIAL_JTAG_D+", "UART0_TX", "IR_RX", "EN", "BOOT", "BAT+", "VSW", "+5V_L", "+5V_S", "3V3_BUCK", "+3V3", "+2V8_CAM",
        "+1V2_CAM", "I2C0_SCL", "I2C0_SDA", "I2C1_SCL", "I2C1_SDA", "CAM_XCLK", "GPIO60", "TOF_INT", "GND"]
check("Rev A test pads", [n for n in PADS if not any(r.startswith("TP") for r, _ in nets.get(n, []))], f"{len(PADS)} pads")
check("No net has a single pin", [n for n, v in nets.items() if len(v) < 2], f"{len(nets)} nets")
CAMERA = dict(enumerate("STROBE AGND SIO_D AVDD SIO_C RESETB VSYNC PWDN HREF DVDD DOVDD Y9 XCLK Y8 DGND Y7 PCLK Y6 Y2 Y5 Y3 Y4 Y1 Y0".split(), 1))
WANT = {"STROBE": None, "Y0": None, "Y1": None, "AGND": "GND", "DGND": "GND", "PWDN": "GND", "SIO_D": "I2C0_SDA", "SIO_C": "I2C0_SCL", "AVDD": "+2V8_CAM", "DVDD": "+1V2_CAM",
        "DOVDD": "+3V3", "RESETB": "CAM_RESETB", "VSYNC": "CAM_VSYNC", "HREF": "CAM_HREF", "XCLK": "CAM_XCLK_J", "PCLK": "CAM_PCLK_J", **{f"Y{i + 2}": f"CAM_D{i}" for i in range(8)}}
check("Camera socket order (report, gap 13 and 14)", [f"{p} {s}: {pin_net.get(('J21', str(p)))}" for p, s in CAMERA.items() if pin_net.get(("J21", str(p)), "missing") != WANT[s]])
fpc = {x[1]: [float(v) for v in kids(x, "at")[0][1:3]] for x in kids(sexpr(open(os.path.join(PCB, "libs", "Vio.pretty", "FPC_24P_P0.5mm_BottomContact.kicad_mod"), encoding="utf-8").read()), "pad")}
check("Camera socket: cable enters from +y, pad 1 on the right, pad 24 on the left", [] if fpc["1"][0] == 5.75 and fpc["24"][0] == -5.75 and fpc["MP"][1] > fpc["1"][1] else [fpc["1"], fpc["24"], fpc["MP"]])

# ---------------------------------------------------------------- every pin
bad, seen = [], set()
for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "expected_connections.txt"), encoding="utf-8"):
    if line.startswith("#") or not line.strip():
        continue
    ref, value, conn = (x.strip() for x in line.split("|"))
    want = {a: (None if b == "(open)" else b) for a, b in (x.split("=", 1) for x in conn.split())}
    got = {b: n for (a, b), n in pin_net.items() if a == ref}
    seen.add(ref)
    if ref not in parts:
        bad.append(f"{ref}: missing")
        continue
    if parts[ref]["value"].replace(" ", "_") != value:
        bad.append(f"{ref}: value {parts[ref]['value']}, expected {value}")
    turnable = re.fullmatch(r"(R|L|F|JP|RT|SW)\d+", ref) or (re.fullmatch(r"C\d+", ref) and int(ref[1:]) > 4)
    if (sorted(got.values()) != sorted(want.values())) if turnable else got != want:
        bad.append(f"{ref}: " + ", ".join(f"pin {k} is {got.get(k)}, expected {want.get(k)}" for k in sorted(set(got) | set(want)) if got.get(k) != want.get(k)))
bad += [f"{k}: not in expected_connections.txt" for k in parts if k not in seen and "off_board" not in parts[k]["flags"]]
check("Every pin and value matches expected_connections.txt", bad, f"{len(seen)} parts, {len(pin_net)} pins")


def ohms(ref):
    m = re.fullmatch(r"([\d.]+)(k|R)", parts[ref]["value"])
    return float(m[1]) * (1000 if m[2] == "k" else 1)


def solve(sources, sink):
    """Voltage of one floating node chain made of resistors only: node analysis with fixed nets."""
    res = [(pin_net[(r, "1")], pin_net[(r, "2")], 1 / ohms(r)) for r in parts if re.fullmatch(r"R\d+", r) and "dnp" not in parts[r]["flags"]]
    v = collections.defaultdict(float, sources)
    for _ in range(20000):
        for n in sink:
            g = [(v[b if a == n else a], y) for a, b, y in res if n in (a, b)]
            v[n] = sum(x * y for x, y in g) / sum(y for _, y in g)
    return v


rail = {}
for name, vref, top, nodes in (("+5V_L", 0.6, "+5V_L", ["U9_DIV", "U9_FB"]), ("5V_S_BOOST", 0.6, "5V_S_BOOST", ["U10_DIV", "U10_FB"]), ("3V3_BUCK", 0.791, "3V3_BUCK", ["U8_DIV_L", "U8_DIV", "U8_FB"])):
    v = solve({top: 1.0, "GND": 0.0}, nodes)
    rail[name] = vref / v[nodes[-1]]
check("Regulator set points", [f"{k}: {v:.3f}" for k, v in rail.items() if abs(v - {"+5V_L": 4.98, "5V_S_BOOST": 4.98, "3V3_BUCK": 3.263}[k]) > 0.005], ", ".join(f"{k} {v:.2f} V" for k, v in rail.items()))
v = solve({"VIN5": 1.0, "GND": 0.0}, ["VIN5_SENSE", "VIN5_DIV"])["VIN5_SENSE"]
check("VIN5_SENSE reads high from 4.3 V and stays below 3.56 V at 5.2 V", [] if 4.3 * v > 2.445 and 5.2 * v < 3.56 else [v], f"{4.3 * v:.2f} to {5.2 * v:.2f} V")

print(f"\n{sum(results)} passed, {len(results) - sum(results)} failed")
sys.exit(0 if all(results) else 1)

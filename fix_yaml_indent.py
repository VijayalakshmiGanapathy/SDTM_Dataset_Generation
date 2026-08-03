"""
Fix YAML indentation for SDTM domain metadata files to match TU.yaml structure:

  DOMAIN:        # col 0
    VARIABLE:    # col 2 — direct child of domain
      prop: val  # col 4 — property of variable
"""

import re
from pathlib import Path

BASE = Path(r"e:\Care2Data\Dataset_Generation\metadata\variables")
FILES = ["MI.yaml", "MK.yaml", "MS.yaml", "NV.yaml",
         "OE.yaml", "PC.yaml", "PE.yaml", "PP.yaml"]

# SDTM variable name: 2–8 uppercase letters/digits
VARIABLE_KEY = re.compile(r"^[A-Z][A-Z0-9]{1,7}:\s*$")
# Domain key: 2 uppercase letters followed by colon only
DOMAIN_KEY = re.compile(r"^[A-Z]{2}:\s*$")


def fix_file(path: Path) -> None:
    # Read with universal newlines so \r\n → \n
    text = path.read_text(encoding="utf-8-sig", newline="")
    # Normalise line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")

    fixed: list[str] = []
    for line in lines:
        stripped = line.strip()

        if not stripped:
            fixed.append("")
            continue

        if DOMAIN_KEY.match(stripped):
            # e.g. "MI:" — top-level domain key, col 0
            fixed.append(stripped)
        elif VARIABLE_KEY.match(stripped):
            # e.g. "STUDYID:" — variable key, col 2
            fixed.append("  " + stripped)
        else:
            # Property line — col 4
            fixed.append("    " + stripped)

    # Write back with CRLF to match original Windows line endings
    path.write_text("\r\n".join(fixed) + "\r\n", encoding="utf-8")
    print(f"Fixed: {path.name}")


for fname in FILES:
    fix_file(BASE / fname)

print("Done.")

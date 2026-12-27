# Contributing to Aero

Thank you for helping improve **Aero** for the CachyOS and Arch Linux community!

## How you can help
- **Hardware support**: Share your laptop or desktop `hwmon` / ACPI sensor layout via a Hardware Support issue so we can refine fan naming and thermal profile mapping.
- **Translations & UI polish**: Help refine Spanish/English strings in `aero/i18n.py` or add new languages.
- **Pull Requests**:
  1. Fork the repository and create a feature branch.
  2. Run the test suite before submitting:
     ```bash
     python3 -m unittest discover -s tests -v
     ```
  3. Keep `scripts/aero-helper` strictly allowlisted—never relax path validation.

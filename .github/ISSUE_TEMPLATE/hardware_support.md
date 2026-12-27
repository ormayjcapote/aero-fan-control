---
name: Hardware / Fan Support Request
about: Report a laptop or motherboard hwmon controller to add or improve support in Aero
title: "[Hardware]: "
labels: enhancement
---

### Device / Distro
- Distro & Kernel (`uname -r`):
- Laptop / Motherboard model:

### Output of `hwmon` sensors
Please paste the output of:
```bash
for d in /sys/class/hwmon/hwmon*; do echo "=== $d ($(cat $d/name 2>/dev/null)) ==="; ls "$d" | grep -E '^(fan|pwm|temp)'; done
```

### Additional notes
Describe what Aero currently detects and what fan/thermal controls you expect.

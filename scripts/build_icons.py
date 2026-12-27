#!/usr/bin/env python3
"""Generate Apple macOS Sequoia-style squircle SVG & multi-res PNG icons for Aero."""

from __future__ import annotations

import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS_DIR = ROOT / "assets" / "icons"
ICONS_DIR.mkdir(parents=True, exist_ok=True)


def squircle_path(cx: float, cy: float, half_size: float, n: float = 4.6, steps: int = 160) -> str:
    """Compute an authentic Apple continuous-curvature superellipse (squircle) SVG path."""
    pts = []
    for i in range(steps):
        theta = 2.0 * math.pi * i / steps
        ct = math.cos(theta)
        st = math.sin(theta)
        x = cx + half_size * math.copysign(abs(ct) ** (2.0 / n), ct)
        y = cy + half_size * math.copysign(abs(st) ** (2.0 / n), st)
        cmd = "M" if i == 0 else "L"
        pts.append(f"{cmd} {x:.2f} {y:.2f}")
    pts.append("Z")
    return " ".join(pts)


def build_turbine_blades(cx: float, cy: float, count: int = 9) -> str:
    """Build precision-sculpted curved aerodynamic fan blades with dual-tone metallic shading."""
    # Single aerodynamic swept blade centered at origin, extending upward/clockwise
    # Root radius ~48, tip radius ~255
    blade_main = (
        "M -14,-44 "
        "C -46,-102 -62,-176 -36,-244 "
        "C -24,-257 18,-260 44,-248 "
        "C 58,-240 62,-220 50,-196 "
        "C 32,-158 26,-102 22,-44 Z"
    )
    blade_highlight = (
        "M -10,-52 "
        "C -36,-106 -49,-170 -28,-236 "
        "C -20,-245 -2,-248 14,-244 "
        "C -8,-182 -6,-116 8,-52 Z"
    )
    blade_edge = (
        "M -34,-241 "
        "C -22,-254 17,-257 42,-245 "
        "C 54,-238 57,-222 47,-202"
    )

    parts = []
    for i in range(count):
        angle = i * (360.0 / count)
        parts.append(
            f'    <g transform="translate({cx},{cy}) rotate({angle:.3f})">\n'
            f'      <path d="{blade_main}" fill="url(#bladeGrad)" stroke="#111622" stroke-opacity="0.45" stroke-width="2.2"/>\n'
            f'      <path d="{blade_highlight}" fill="url(#bladeSpec)" opacity="0.68"/>\n'
            f'      <path d="{blade_edge}" fill="none" stroke="#9AD8FF" stroke-opacity="0.28" stroke-width="2.2" stroke-linecap="round"/>\n'
            f"    </g>"
        )
    return "\n".join(parts)


def build_svg() -> str:
    outer_sq = squircle_path(512, 512, 434, n=4.7)
    inner_sq = squircle_path(512, 512, 424, n=4.7)
    rim_sq = squircle_path(512, 512, 431, n=4.7)
    blades = build_turbine_blades(512, 512, count=9)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">
  <defs>
    <!-- Soft Apple macOS icon ambient shadow -->
    <filter id="iconShadow" x="-15%" y="-12%" width="130%" height="134%">
      <feDropShadow dx="0" dy="26" stdDeviation="28" flood-color="#050811" flood-opacity="0.34"/>
      <feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#050811" flood-opacity="0.20"/>
    </filter>

    <!-- Recessed chamber shadow -->
    <filter id="chamberGlow" x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="16" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>

    <filter id="bladeShadow" x="-15%" y="-15%" width="130%" height="130%">
      <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#000000" flood-opacity="0.55"/>
    </filter>

    <filter id="hubShadow" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="0" dy="6" stdDeviation="10" flood-color="#000000" flood-opacity="0.50"/>
    </filter>

    <!-- Space-silver / anodized titanium macOS squircle housing -->
    <linearGradient id="bodyGrad" x1="18%" y1="4%" x2="82%" y2="96%">
      <stop offset="0%" stop-color="#F7F8FA"/>
      <stop offset="32%" stop-color="#E4E7EE"/>
      <stop offset="68%" stop-color="#CFD4DF"/>
      <stop offset="100%" stop-color="#B8C0CF"/>
    </linearGradient>

    <!-- Subtle top satin reflection -->
    <linearGradient id="topGloss" x1="50%" y1="0%" x2="50%" y2="48%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.88"/>
      <stop offset="35%" stop-color="#FFFFFF" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.0"/>
    </linearGradient>

    <!-- Chamfered metallic outer bevel -->
    <linearGradient id="outerBevel" x1="50%" y1="0%" x2="50%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.95"/>
      <stop offset="45%" stop-color="#D8DDE7" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#7B8498" stop-opacity="0.65"/>
    </linearGradient>

    <!-- Machined circular aluminum bezel ring -->
    <linearGradient id="bezelRing" x1="25%" y1="8%" x2="75%" y2="92%">
      <stop offset="0%" stop-color="#8B94A6"/>
      <stop offset="30%" stop-color="#D5DBE6"/>
      <stop offset="55%" stop-color="#FFFFFF"/>
      <stop offset="80%" stop-color="#C2C9D8"/>
      <stop offset="100%" stop-color="#7D879B"/>
    </linearGradient>

    <!-- Deep obsidian sapphire chamber cavity -->
    <radialGradient id="cavityGrad" cx="50%" cy="44%" r="54%">
      <stop offset="0%" stop-color="#1D2638"/>
      <stop offset="55%" stop-color="#111622"/>
      <stop offset="86%" stop-color="#090C14"/>
      <stop offset="100%" stop-color="#04060B"/>
    </radialGradient>

    <!-- Apple System Blue / Cyan luminous airflow halo -->
    <linearGradient id="appleBlueRing" x1="15%" y1="10%" x2="85%" y2="90%">
      <stop offset="0%" stop-color="#5AC8FA"/>
      <stop offset="45%" stop-color="#0A84FF"/>
      <stop offset="80%" stop-color="#30B0FF"/>
      <stop offset="100%" stop-color="#64D2FF"/>
    </linearGradient>

    <radialGradient id="coolAmbient" cx="50%" cy="50%" r="50%">
      <stop offset="68%" stop-color="#0A84FF" stop-opacity="0.0"/>
      <stop offset="88%" stop-color="#0A84FF" stop-opacity="0.30"/>
      <stop offset="96%" stop-color="#64D2FF" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#5AC8FA" stop-opacity="0.0"/>
    </radialGradient>

    <!-- Sculpted gunmetal / titanium fan blade shading -->
    <linearGradient id="bladeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6C7689"/>
      <stop offset="35%" stop-color="#434C5E"/>
      <stop offset="72%" stop-color="#272E3D"/>
      <stop offset="100%" stop-color="#191E29"/>
    </linearGradient>

    <linearGradient id="bladeSpec" x1="0%" y1="0%" x2="100%" y2="80%">
      <stop offset="0%" stop-color="#E5F1FF" stop-opacity="0.82"/>
      <stop offset="48%" stop-color="#9CB4D4" stop-opacity="0.25"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.0"/>
    </linearGradient>

    <!-- Center CNC aluminum hub -->
    <radialGradient id="hubOuter" cx="38%" cy="32%" r="65%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="35%" stop-color="#DCE2EC"/>
      <stop offset="75%" stop-color="#9CA6B8"/>
      <stop offset="100%" stop-color="#646D80"/>
    </radialGradient>

    <radialGradient id="hubCore" cx="40%" cy="34%" r="60%">
      <stop offset="0%" stop-color="#64D2FF"/>
      <stop offset="45%" stop-color="#0A84FF"/>
      <stop offset="100%" stop-color="#0055C4"/>
    </radialGradient>

    <!-- Sapphire glass dome reflection -->
    <linearGradient id="glassReflection" x1="35%" y1="0%" x2="60%" y2="62%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.30"/>
      <stop offset="45%" stop-color="#FFFFFF" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.0"/>
    </linearGradient>

    <clipPath id="squircleClip">
      <path d="{outer_sq}"/>
    </clipPath>

    <clipPath id="chamberClip">
      <circle cx="512" cy="512" r="290"/>
    </clipPath>
  </defs>

  <!-- Main macOS Squircle Housing -->
  <g filter="url(#iconShadow)">
    <path d="{outer_sq}" fill="url(#bodyGrad)"/>
    <g clip-path="url(#squircleClip)">
      <!-- Satin top sheen -->
      <path d="{inner_sq}" fill="url(#topGloss)"/>
      <!-- Subtle machined micro-highlights in corners -->
      <circle cx="512" cy="120" r="460" fill="#FFFFFF" opacity="0.16"/>
    </g>
    <!-- Crisp chamfered border -->
    <path d="{rim_sq}" fill="none" stroke="url(#outerBevel)" stroke-width="6"/>
  </g>

  <!-- Precision Corner Fastener Micro-Accents (subtle Apple Pro hardware nod) -->
  <g opacity="0.32">
    <circle cx="190" cy="190" r="10" fill="#7D8699"/>
    <circle cx="188" cy="188" r="4" fill="#FFFFFF" opacity="0.7"/>
    <circle cx="834" cy="190" r="10" fill="#7D8699"/>
    <circle cx="832" cy="188" r="4" fill="#FFFFFF" opacity="0.7"/>
    <circle cx="190" cy="834" r="10" fill="#7D8699"/>
    <circle cx="188" cy="832" r="4" fill="#FFFFFF" opacity="0.7"/>
    <circle cx="834" cy="834" r="10" fill="#7D8699"/>
    <circle cx="832" cy="832" r="4" fill="#FFFFFF" opacity="0.7"/>
  </g>

  <!-- Machined Outer Turbine Bezel -->
  <circle cx="512" cy="512" r="332" fill="url(#bezelRing)"/>
  <circle cx="512" cy="512" r="332" fill="none" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="3"/>
  <circle cx="512" cy="512" r="306" fill="#0B0F18"/>

  <!-- Luminous Apple Blue Cool-Air Ring Glow -->
  <circle cx="512" cy="512" r="298" fill="none" stroke="url(#appleBlueRing)" stroke-width="11" opacity="0.92" filter="url(#chamberGlow)"/>

  <!-- Recessed Turbine Chamber -->
  <circle cx="512" cy="512" r="290" fill="url(#cavityGrad)"/>
  <circle cx="512" cy="512" r="290" fill="url(#coolAmbient)"/>

  <!-- Precision Aerodynamic 9-Blade Turbine -->
  <g clip-path="url(#chamberClip)" filter="url(#bladeShadow)">
{blades}
  </g>

  <!-- Inner Chamfer Shadow of Chamber -->
  <circle cx="512" cy="512" r="289" fill="none" stroke="#000000" stroke-opacity="0.58" stroke-width="14"/>
  <circle cx="512" cy="512" r="294" fill="none" stroke="url(#appleBlueRing)" stroke-opacity="0.88" stroke-width="4.5"/>

  <!-- Central Machined Hub + Glowing Apple Core Dot -->
  <g filter="url(#hubShadow)">
    <circle cx="512" cy="512" r="92" fill="url(#hubOuter)"/>
    <circle cx="512" cy="512" r="92" fill="none" stroke="#FFFFFF" stroke-opacity="0.75" stroke-width="2.5"/>
    <circle cx="512" cy="512" r="64" fill="#1C2331"/>
    <circle cx="512" cy="512" r="56" fill="url(#hubCore)"/>
    <!-- Glass specular glint on center core -->
    <ellipse cx="496" cy="492" rx="22" ry="13" transform="rotate(-25 496 492)" fill="#FFFFFF" opacity="0.46"/>
  </g>

  <!-- Subtle Sapphire Glass Top Specular Arc -->
  <g clip-path="url(#chamberClip)">
    <ellipse cx="512" cy="272" rx="260" ry="140" fill="url(#glassReflection)"/>
  </g>
</svg>
"""


def main() -> None:
    svg_path = ICONS_DIR / "org.cachyos.aero.svg"
    svg_path.write_text(build_svg(), encoding="utf-8")
    print(f"Wrote {svg_path}")

    for size in (512, 256, 128, 64, 48, 32):
        png_path = ICONS_DIR / f"org.cachyos.aero-{size}.png"
        subprocess.run(
            ["rsvg-convert", "-w", str(size), "-h", str(size), str(svg_path), "-o", str(png_path)],
            check=True,
        )
        print(f"Rendered {png_path}")


if __name__ == "__main__":
    main()

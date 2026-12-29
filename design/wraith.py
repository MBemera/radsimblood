"""Render the terminal Wraith poses with librsvg. No runtime dependencies."""

import subprocess
from pathlib import Path

out = Path(__file__).resolve().parents[1] / "blood/assets/wraith"
out.mkdir(parents=True, exist_ok=True)


def ease(t):
    x = max(0, min(1, t))
    return x * x * (3 - 2 * x)


def pose(n):
    tap = ease((n - 3) / 5) - ease((n - 9) / 5)
    lean = 1.04 * ease((n - 13) / 10) - 0.04 * ease((n - 23) / 3)
    back = ease(n / 3) - ease((n - 3) / 4)
    dx = 46 * lean + 17 * tap - 5 * back
    x = 176 + 64 * tap + 31 * lean - 8 * back
    y = 210 - 28 * tap - 3 * lean - 7 * back
    blink = 1 - 0.93 * (ease((n - 17) / 2) - ease((n - 19) / 2))
    hit = ease((n - 7) / 1) - ease((n - 8) / 4)
    tilt = lean * 9 + tap * 3 - back * 3
    sway = 10 * ease((n - 16) / 9)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300" viewBox="0 0 1200 300">
<defs>
 <radialGradient id="hood" cx=".27" cy=".22" r=".8">
 <stop stop-color="#ff4460"/><stop offset=".33" stop-color="#d0002c"/><stop offset=".76" stop-color="#620017"/><stop offset=".93" stop-color="#92001c"/><stop offset="1" stop-color="#fa1641"/></radialGradient>
 <radialGradient id="face"><stop stop-color="#400013"/><stop offset="1" stop-color="#0e0007"/></radialGradient>
 <radialGradient id="pink" cx=".35" cy=".23" r=".8"><stop stop-color="#fff3f3"/><stop offset="1" stop-color="#ff889f"/></radialGradient>
 <linearGradient id="robe"><stop stop-color="#fa153f"/><stop offset=".18" stop-color="#880017"/><stop offset=".46" stop-color="#da002c"/><stop offset=".84" stop-color="#640016"/><stop offset="1" stop-color="#ff1943"/></linearGradient>
</defs>
<g fill="#ff143f" fill-rule="evenodd" transform="translate(254 13)">
 <path transform="translate({hit * 3} 0)" d="M0 274V0H112L144 32V134L110 168H85L148 274H89L49 193V274ZM49 49V119H88L95 112V56L88 49Z"/>
 <path d="M157 274L223 0H259L325 274H273L262 224H220L209 274ZM225 175H257L241 96Z"/>
 <path d="M340 0H443L487 44V230L443 274H340ZM390 49V225H423L437 211V63L423 49Z"/>
 <path d="M649 0V49H567L561 55V112H621L652 143V242L620 274H511V225H596L602 219V161H542L511 130V32L543 0Z"/>
 <path d="M673 0H723V274H673Z M745 274V0H794L832 96L870 0H919V274H870V121L832 211L794 121V274Z"/>
</g>
<path fill="url(#robe)" stroke="#ff3152" stroke-width="2" d="M{84 + dx} 153 Q{69 + dx} 217 32 253 C4 279 34 289 49 276 Q63 264 76 280 Q95 298 {116 + sway} 277 Q{131 + sway} 264 148 279 Q168 297 182 277 C197 260 208 292 213 272 Q216 263 198 247 Q{170 + dx} 218 {155 + dx} 153Z"/>
<g transform="translate({dx * 0.68} 0)">
 <circle cx="59" cy="199" r="24" fill="url(#hood)"/><circle cx="63" cy="211" r="16" fill="url(#hood)"/>
 <path d="M119 189Q94 216 109 226Q119 235 129 226Q144 216 119 189" fill="url(#pink)" stroke="#ffccd6" stroke-width="2"/>
</g>
<path d="M{150 + dx * 0.65} 194 Q{x - 25} {y + 3} {x} {y}" stroke="#740017" stroke-width="39" stroke-linecap="round" fill="none"/>
<path d="M{150 + dx * 0.65} 189 Q{x - 25} {y - 7} {x} {y - 4}" stroke="#c9002b" stroke-width="22" stroke-linecap="round" fill="none"/>
<circle cx="{x}" cy="{y}" r="19" fill="url(#hood)" stroke="#ff3152" stroke-width="1.5"/>
<g transform="translate({dx} 0) rotate({tilt} 118 132)">
 <path d="M26 133C24 93 108 7 156 10C184 11 195 31 187 45Q181 52 179 41C175 24 146 33 177 63C247 158 199 181 119 181C67 181 28 171 26 133Z" fill="url(#hood)" stroke="#ff4664" stroke-width="2.5"/>
 <path d="M56 86 Q90 35 147 18Q109 38 86 64Q66 84 56 86" fill="#ffb3c2"/>
 <path d="M40 139C40 103 78 83 117 83C159 83 190 111 190 138C190 164 151 166 116 176C78 170 40 165 40 139" fill="url(#face)" stroke="#ce002b" stroke-width="3"/>
 <path d="M82 128L83 157M149 128L148 157" stroke="#ff1239" stroke-width="6" stroke-linecap="round"/>
 <g fill="url(#pink)"><ellipse cx="{82 + tap * 4}" cy="123" rx="16" ry="{13 * blink}"/><ellipse cx="{149 + tap * 4}" cy="123" rx="16" ry="{13 * blink}"/></g>
 <path d="M103 142Q115 152 127 142" fill="none" stroke="#ffbaca" stroke-width="3.5" stroke-linecap="round"/>
 <path fill="#ffe2e5" d="M104 144L108 152L111 146M120 146L124 152L126 144"/>
</g>
<path opacity="{hit}" d="M244 158l-5 -9M254 155v-11M265 158l5 -9" stroke="#ffbac9" stroke-width="4" stroke-linecap="round"/>
</svg>"""


for frame in range(27):
    subprocess.run(
        ["rsvg-convert", "-o", out / f"{frame:03}.png"],
        input=pose(frame).encode(),
        check=True,
    )

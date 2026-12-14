"""`flutter create` sonrası Android manifestine uygulamanın ihtiyaç duyduklarını ekler.

- INTERNET izni (Flutter şablonu yalnızca debug manifestinde verir)
- Uygulama adı "OyunRadar"
- https bağlantılarını açabilmek için <queries> (Android 11+)

İdempotenttir; tekrar çalıştırmak dosyayı değiştirmez.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "android/app/src/main/AndroidManifest.xml"

PERMISSION = '<uses-permission android:name="android.permission.INTERNET"/>'
QUERY = (
    "<intent>"
    '<action android:name="android.intent.action.VIEW"/>'
    '<data android:scheme="https"/>'
    "</intent>"
)


def patch(text: str) -> str:
    if PERMISSION not in text:
        text = re.sub(r"(<manifest[^>]*>)", r"\1\n    " + PERMISSION, text, count=1)
    text = re.sub(r'android:label="[^"]*"', 'android:label="OyunRadar"', text, count=1)
    if 'android:scheme="https"' not in text:
        if "<queries>" in text:
            text = text.replace("<queries>", "<queries>\n        " + QUERY, 1)
        else:
            text = text.replace("</manifest>", f"    <queries>\n        {QUERY}\n    </queries>\n</manifest>", 1)
    return text


def main() -> int:
    if not MANIFEST.exists():
        print(f"Manifest bulunamadı: {MANIFEST}", file=sys.stderr)
        return 1
    original = MANIFEST.read_text(encoding="utf-8")
    patched = patch(original)
    MANIFEST.write_text(patched, encoding="utf-8")
    for needle in (PERMISSION, 'android:label="OyunRadar"', 'android:scheme="https"'):
        if needle not in patched:
            print(f"Manifest yaması başarısız: {needle}", file=sys.stderr)
            return 1
    print("AndroidManifest.xml güncellendi")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

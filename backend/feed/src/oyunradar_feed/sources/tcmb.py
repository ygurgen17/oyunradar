"""TCMB günlük döviz kurları (``today.xml``)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal, InvalidOperation

import httpx

from oyunradar_feed.http import get
from oyunradar_feed.models import FxRate
from oyunradar_feed.sources._util import ParseError

URL = "https://www.tcmb.gov.tr/kurlar/today.xml"


def parse(xml_text: str, currency: str = "USD") -> FxRate:
    if "<!DOCTYPE" in xml_text or "<!ENTITY" in xml_text:
        raise ParseError("tcmb: DTD/entity içeren yanıt reddedildi")
    try:
        root = ET.fromstring(xml_text)  # noqa: S314 - DTD yukarıda reddedildi
    except ET.ParseError as exc:
        raise ParseError("tcmb: geçersiz XML") from exc

    raw_date = root.get("Tarih")
    try:
        rate_date = datetime.strptime(raw_date or "", "%d.%m.%Y").date().isoformat()  # noqa: DTZ007
    except ValueError as exc:
        raise ParseError(f"tcmb: geçersiz tarih {raw_date!r}") from exc

    for node in root.findall("Currency"):
        if node.get("CurrencyCode") != currency:
            continue
        unit_text = (node.findtext("Unit") or "1").strip()
        selling_text = (node.findtext("ForexSelling") or "").strip()
        try:
            unit = Decimal(unit_text)
            selling = Decimal(selling_text)
        except InvalidOperation as exc:
            raise ParseError(f"tcmb: {currency} kuru okunamadı") from exc
        if unit <= 0 or selling <= 0:
            raise ParseError(f"tcmb: {currency} kuru geçersiz")
        return FxRate(currency=currency, try_rate=selling / unit, rate_date=rate_date)
    raise ParseError(f"tcmb: {currency} bulunamadı")


def fetch(client: httpx.Client, currency: str = "USD") -> FxRate:
    return parse(get(client, URL).text, currency)

"""Recheck reviewed course pages only. Never accept URLs from users or models."""

import json
import logging
import re
from datetime import date
from urllib.robotparser import RobotFileParser

import httpx

AGENT = "AIStudyAssist"
KEY = "study:offer:v1:"
HOSTS = {"www.guvi.in", "www.simplilearn.com"}


def parse_price(html, name):
    prices = set()

    def visit(node):
        if isinstance(node, list):
            for child in node:
                visit(child)
        elif isinstance(node, dict):
            if node.get("@type") == "Offer" and node.get("priceCurrency") == "INR":
                amount = node.get("price")
                if str(amount).isdigit() and "OutOfStock" not in str(
                    node.get("availability")
                ):
                    prices.add(int(amount))
            for key in ("offers", "hasCourseInstance"):
                visit(node.get(key))

    for body in re.findall(
        r"<script[^>]+ld\+json[^>]*>(.*?)</script>", html, re.S | re.I
    ):
        try:
            obj = json.loads(body)
        except ValueError:
            continue
        if (
            isinstance(obj, dict)
            and obj.get("@type") == "Course"
            and obj.get("name") == name
        ):
            visit(obj)
    if len(prices) != 1:
        raise ValueError("Missing or ambiguous price")
    return prices.pop()


def fetch(client, url):
    data = bytearray()
    with client.stream("GET", url) as res:
        res.raise_for_status()
        for part in res.iter_bytes(65536):
            data.extend(part)
            if len(data) > 2_000_000:
                raise ValueError("Page too large")
    return data.decode("utf-8", errors="replace")


def refresh(entries, cache, stop):
    rules = {}
    with httpx.Client(
        headers={"User-Agent": AGENT}, timeout=10, follow_redirects=False
    ) as client:
        for entry in entries:
            host = entry.source.host
            url = str(entry.source)
            if (
                not entry.merchant_name
                or host not in HOSTS
                or entry.source.scheme != "https"
            ):
                continue
            try:
                if not cache.set(KEY + "lock:" + url, "1", nx=True, ex=86400):
                    continue
                if host not in rules:
                    policy = RobotFileParser()
                    policy.parse(
                        fetch(client, "https://" + host + "/robots.txt").splitlines()
                    )
                    rules[host] = policy
                if not rules[host].can_fetch(AGENT, url):
                    continue
                if stop.wait(max(2, rules[host].crawl_delay(AGENT) or 0)):
                    return
                price = parse_price(fetch(client, url), entry.merchant_name)
                cache.set(
                    KEY + url,
                    json.dumps([price, date.today().isoformat()]),
                    ex=30 * 86400,
                )
            except Exception:
                logging.warning("Merchant update unavailable for %s", host)


def updated(entries, cache):
    try:
        values = cache.mget([KEY + str(x.source) for x in entries])
        for i, value in enumerate(values):
            if value:
                price, stamp = json.loads(value)
                verified = date.fromisoformat(stamp)
                if (
                    entries[i].verified <= verified <= date.today()
                    and type(price) is int
                    and price >= 0
                ):
                    entries[i] = entries[i].model_copy(
                        update={"price": price, "verified": verified, "refreshed": True}
                    )
    except Exception:
        logging.warning("Using dated catalog snapshot")
    return entries

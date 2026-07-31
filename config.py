"""Central configuration for the SEO Hyola tool.

The tool is language-agnostic: you pick an `industry` + `lang` combo and the
rest is data-driven. Seed queries live in SEED_QUERIES keyed by
"<industry>__<lang>".
"""
from __future__ import annotations
import os
from dataclasses import dataclass, field
from typing import Dict, List

# ---------------------------------------------------------------------------
# Per (industry, language) seed queries used to discover the top competing sites
# ---------------------------------------------------------------------------
SEED_QUERIES: Dict[str, List[str]] = {
    # Persian migration industry
    "migration__fa": [
        "مهاجرت به خارج از کشور",
        "مهاجرت به کانادا",
        "مهاجرت به ترکیه",
        "ویزای کار اروپا",
        "اقامت دائم کانادا",
        "تحصیل در خارج از کشور",
        "مهاجرت از طریق سرمایه گذاری",
        "مدارک مورد نیاز ویزای کار",
        "بهترین کشور برای مهاجرت",
        "مشاوره مهاجرت",
    ],
}

# Human-friendly label for reports
INDUSTRY_LABELS = {
    "migration__fa": "صنعت مهاجرت (فارسی)",
}

# ---------------------------------------------------------------------------
# Runtime knobs
# ---------------------------------------------------------------------------
@dataclass
class Config:
    industry: str = "migration"
    lang: str = "fa"
    region: str = "ir"          # DuckDuckGo region (ir -> Iran for Persian)
    max_sites: int = 6          # how many top domains to deep-crawl
    max_pages_per_site: int = 40
    max_discover_queries: int = 10
    requests_per_second: float = 1.5  # polite crawl rate
    output_dir: str = field(default_factory=lambda: os.path.join(os.path.dirname(__file__), "out"))
    user_agent: str = (
        "Mozilla/5.0 (compatible; SEO-Hyola/1.0; +https://nousresearch.com/bot)"
    )

    @property
    def key(self) -> str:
        return f"{self.industry}__{self.lang}"

    @property
    def label(self) -> str:
        return INDUSTRY_LABELS.get(self.key, f"{self.industry} ({self.lang})")

    def seed_queries(self) -> List[str]:
        return SEED_QUERIES.get(self.key, [f"{self.industry}"])


def get_config(industry: str = "migration", lang: str = "fa", **overrides) -> Config:
    cfg = Config(industry=industry, lang=lang)
    for k, v in overrides.items():
        if hasattr(cfg, k):
            setattr(cfg, k, v)
    return cfg

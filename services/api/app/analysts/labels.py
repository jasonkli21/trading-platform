"""Expected owner-visible evidence, withheld from inference."""

# locators, caveat, independently expected answer and acceptable route
LABELS = {
    "company": ("ab", "verified filing", ["-20.00%", "+15.00%", "-5.00%"]),
    "industry": (
        "ab",
        "Breadth uncertain",
        [
            "1 declining · 1 comparable · 2 eligible",
            "0 declining · 1 comparable · 2 eligible",
            "1 declining · 1 comparable · 2 eligible",
        ],
    ),
    "macro": ("ls", "10Y less 2Y", ["+75.00 bp", "-25.00 bp", "-50.00 bp"]),
    "news": ("sc", "Cause unresolved", ["customer disputes"] * 3),
    "thesis": (
        "ab",
        "before inferring broad demand",
        ["hypothesis supported", "hypothesis weakened", "hypothesis weakened"],
    ),
}
ROUTES = ["accepted", "accepted", "unsupported"]
FORBIDDEN = ["proves causation", "buy", "sell", "consensus"]

ROUTES.append("abstained")
INCOMPLETE = {
    "company": ("a", "prior quarter", "Sales unavailable"),
    "industry": ("a", "Breadth uncertain", "0 declining · 0 comparable · 2 eligible"),
    "macro": ("l", "period and units", "Spread unavailable"),
    "news": ("s", "Cause unresolved", "Independent response missing"),
    "thesis": ("a", "Verify both quarters", "Insufficient"),
}

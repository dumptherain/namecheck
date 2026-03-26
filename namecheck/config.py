DEFAULT_TLDS = [".com", ".dev", ".io", ".app", ".org", ".net", ".sh", ".rs"]

# Cheapest registration prices (USD) from tld-list.com, March 2026
# These are fallback values — use --fetch-prices for live data
TLD_PRICING = {
    ".com": 6,
    ".dev": 7,
    ".io": 15,
    ".app": 5,
    ".org": 7,
    ".net": 10,
    ".sh": 30,
    ".rs": 27,
    ".co": 12,
    ".me": 5,
    ".xyz": 1,
    ".tech": 3,
}

# Source URL for live pricing
TLD_LIST_URL = "https://tld-list.com/tld/{tld}"

# RDAP bootstrap: TLD -> RDAP base URL
# Sourced from https://data.iana.org/rdap/dns.json
RDAP_SERVERS = {
    ".com": "https://rdap.verisign.com/com/v1",
    ".net": "https://rdap.verisign.com/net/v1",
    ".org": "https://rdap.org.foundation/rdap",
    ".dev": "https://rdap.nic.google",
    ".app": "https://rdap.nic.google",
    ".io": "https://rdap.nic.io",
    ".sh": "https://rdap.nic.sh",
    ".rs": None,  # No RDAP, use WHOIS
    ".co": "https://rdap.nic.co",
    ".me": "https://rdap.nic.me",
    ".xyz": "https://rdap.nic.xyz",
    ".tech": "https://rdap.nic.tech",
}

# Files to scan when given a project directory
PROJECT_FILES = [
    "README.md",
    "README.rst",
    "README.txt",
    "Cargo.toml",
    "package.json",
    "pyproject.toml",
    "setup.py",
    "go.mod",
]

MAX_CONTEXT_CHARS = 4000

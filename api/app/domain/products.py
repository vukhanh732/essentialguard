"""Fictional app releases and a lab Windows build floor."""

PRODUCTS = {
    "papertrail-reader": ("Papertrail Reader", "LAB-APP-01 v1", "4.8.2", "4.9.0", "4.9.1"),
    "wattle-archive": ("Wattle Archive", "LAB-APP-02 v1", "2.6.1", "2.7.0", "2.7.2"),
    "tideline-connect": ("Tideline Connect", "LAB-APP-03 v1", "6.1.0", "6.2.0", "6.2.3"),
    "windows-11-24h2": (
        "Windows 11 24H2",
        "LAB-OS-01 v1",
        "26100.1000",
        "26100.2000",
        "26100.2005",
    ),
}


def product_name(product_id):
    return PRODUCTS[product_id][0] if product_id in PRODUCTS else product_id


def sample_version(policy):
    # Honour older or local policy thresholds even when a product has a demo release.
    example = PRODUCTS.get(policy.product_id)
    return example[4] if example and example[3] == policy.minimum else policy.minimum

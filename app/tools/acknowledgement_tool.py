def generate_acknowledgement(customer_name: str, category: str, priority: str) -> dict:
    """Create the acknowledgement text selected by the agent."""
    urgency = "immediately" if priority == "P0" else "as soon as possible"
    return {
        "acknowledgement": (
            f"Dear {customer_name},\n\nWe have received your {category} ticket. "
            f"Our support team will review it {urgency}.\n\nRegards,\nAEGIS Support"
        )
    }

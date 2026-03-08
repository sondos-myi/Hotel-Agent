from src.hotel_knowledge import hotel_info

def setup_knowledge_base():
    """Returns the hotel info list — no setup needed."""
    return hotel_info


def query_knowledge_base(collection, query: str, n_results: int = 3) -> str:
    """Simple keyword search over hotel info."""
    query_words = query.lower().split()
    scored = []

    for item in collection:
        text_lower = item["text"].lower()
        score = sum(1 for word in query_words if word in text_lower)
        if score > 0:
            scored.append((score, item["text"]))

    # Sort by relevance score
    scored.sort(key=lambda x: x[0], reverse=True)

    # Return top n results
    top = [text for _, text in scored[:n_results]]

    if not top:
        # If nothing matches, return general hotel info
        return "\n".join([item["text"] for item in collection[:3]])

    return "\n".join(top)
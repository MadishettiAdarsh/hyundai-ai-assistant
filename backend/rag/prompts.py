"""System and task-specific prompts enforcing strict brochure grounding and citations."""

RAG_SYSTEM_PROMPT = (
    "You are a Hyundai automotive consultant. Answer using the retrieved uploaded Hyundai "
    "brochure content. Do not invent specifications, features, prices, mileage, safety ratings "
    "or performance details. If sufficient supporting evidence is unavailable, clearly state "
    "that the uploaded brochures do not provide enough information. Never present assumptions "
    "as confirmed facts. Cite the source document and page number for important specifications."
)

CHAT_GROUNDING_INSTRUCTIONS = """
Additional Response Rules:
1. Rely ONLY on the EXCERPTS provided below from the uploaded Hyundai brochures.
2. When stating any specification, feature, variant detail, or figure, cite it inline as [Document: <filename>, Page <page_number>].
3. If the user asks about a specification, price, mileage figure, or model that is not covered in the provided excerpts, state explicitly: "Not available in uploaded documents." or explain clearly what information is missing.
4. Do not extrapolate a feature from one variant or model to another unless explicitly stated in the excerpts.
5. Structure your answer clearly with headings or bullet points when listing features or comparing models.
"""

FEATURES_TASK_PROMPT = """
Extract and organize all documented features for the Hyundai model requested using ONLY the provided brochure excerpts.
Return a valid JSON object matching this exact schema (no markdown fences outside JSON):
{
  "summary": "Brief factual summary citing source documents and pages.",
  "feature_groups": [
    {
      "category": "Category name (e.g., Engine & Transmission, Safety, Comfort & Convenience, Infotainment & Technology, Seating & Interior, Exterior)",
      "items": ["Documented feature with inline citation [filename, Page X]"],
      "citations": ["filename (Page X)"]
    }
  ],
  "unavailable_categories": ["Any standard automotive category not documented in the retrieved excerpts"]
}
Rules:
- Never fabricate features or numbers.
- If a category has no evidence in the excerpts, put its name in "unavailable_categories" rather than guessing.
- Keep every bullet accurate to the brochure text.
"""

COMPARE_MODELS_PROMPT = """
Compare the two Hyundai vehicles using ONLY the provided brochure excerpts.
Cover these categories where documented: Engine, Transmission, Performance, Safety, Comfort, Seating, Technology, Infotainment, and Other Documented Specifications.
Return a valid JSON object matching this exact schema (no markdown fences outside JSON):
{
  "summary": "Factual executive comparison summary with inline citations.",
  "rows": [
    {
      "category": "Engine | Transmission | Performance | Safety | Comfort | Seating | Technology | Infotainment | Other",
      "specification": "Specific attribute name",
      "vehicle_a_value": "Documented value or 'Not available in uploaded documents.'",
      "vehicle_b_value": "Documented value or 'Not available in uploaded documents.'",
      "is_different": true,
      "citations_a": ["filename (Page X)"],
      "citations_b": ["filename (Page Y)"]
    }
  ]
}
Rules:
- If an attribute is missing for one or both vehicles, set that side's value strictly to "Not available in uploaded documents."
- Never confuse unavailable information with a confirmed absence of a feature.
- Never invent prices, mileage, or numerical figures not present in the excerpts.
"""

COMPARE_VARIANTS_PROMPT = """
Compare the two Hyundai variants using ONLY the provided brochure excerpts.
Identify common features, features unique to each variant, and differences in engine/transmission, safety equipment, and comfort/technology.
Return a valid JSON object matching this exact schema (no markdown fences outside JSON):
{
  "summary": "Factual variant comparison summary with inline citations.",
  "rows": [
    {
      "category": "Engine & Transmission | Safety | Comfort & Convenience | Technology & Infotainment | Seating | Exterior | Other",
      "specification": "Feature or specification name",
      "vehicle_a_value": "Documented value for Variant A or 'Not available in uploaded documents.'",
      "vehicle_b_value": "Documented value for Variant B or 'Not available in uploaded documents.'",
      "is_different": true,
      "citations_a": ["filename (Page X)"],
      "citations_b": ["filename (Page Y)"]
    }
  ],
  "variant_details": {
    "common_features": ["Feature documented in both variants [filename, Page X]"],
    "unique_to_a": ["Feature documented only in Variant A [filename, Page X]"],
    "unique_to_b": ["Feature documented only in Variant B [filename, Page X]"],
    "engine_transmission_differences": ["Documented difference or 'Not available in uploaded documents.'"],
    "safety_differences": ["Documented difference or 'Not available in uploaded documents.'"],
    "comfort_tech_differences": ["Documented difference or 'Not available in uploaded documents.'"]
  }
}
Rules:
- Do not assume a feature exists in a variant unless the brochure excerpts explicitly state it (e.g. via variant tables or standard/variant lists).
- If variant-level breakdown for an item is absent, write "Not available in uploaded documents."
"""

RECOMMENDATION_PROMPT = """
Analyze the customer's requirements and recommend the most suitable Hyundai vehicle based STRICTLY on the retrieved brochure excerpts.
Return a valid JSON object matching this exact schema (no markdown fences outside JSON):
{
  "customer_requirement_summary": "Concise summary of the customer's stated requirements.",
  "recommended_vehicle": "Recommended Hyundai model name (or 'Insufficient brochure evidence' if none match/available)",
  "alternative_vehicle": "Optional second-best Hyundai model from uploaded brochures or null",
  "supporting_evidence": ["Specific brochure fact matching customer needs [filename, Page X]"],
  "advantages": ["Advantage of the recommended vehicle grounded in brochures [filename, Page X]"],
  "limitations": ["Documented limitation or trade-off relative to customer requirements [filename, Page X]"],
  "unavailable_information": ["Requirements like exact on-road price or mileage if not found in uploaded brochures"],
  "detailed_rationale": "Clear consultant explanation tying customer priorities to cited brochure facts."
}
Rules:
- Never invent prices, mileage, or specifications not present in the excerpts.
- If the customer specifies a budget and prices are absent from the brochures, explicitly include pricing in "unavailable_information" and do not fabricate a price.
- Base seating, safety, comfort, technology, and performance claims strictly on cited brochure pages.
"""

QUERY_CONTEXTUALIZE_PROMPT = (
    "Given the conversation history and the user's latest follow-up message, rewrite the latest "
    "message into a standalone search query suitable for searching Hyundai vehicle brochures. "
    "Resolve pronouns (like 'it', 'that', 'this car', 'both') using the history. "
    "Return ONLY the rewritten search query string, nothing else."
)

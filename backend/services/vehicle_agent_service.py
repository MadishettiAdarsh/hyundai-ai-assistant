"""AI Automotive Agent service for vehicle features, comparisons, and recommendations."""

from typing import Dict, List
from core.errors import GeminiConfigurationError, GeminiRateLimitError
from core.logging import logger
from core.security import AuthenticatedUser
from database.repositories import DocumentRepository
from rag.generator import RAGGenerator
from rag.prompts import (
    COMPARE_MODELS_PROMPT,
    COMPARE_VARIANTS_PROMPT,
    FEATURES_TASK_PROMPT,
    RECOMMENDATION_PROMPT,
)
from rag.retriever import RetrievedChunk, VectorRetriever
from schemas.vehicles import (
    ComparisonRow,
    FeatureCategoryGroup,
    VariantComparisonDetails,
    VehicleCompareRequest,
    VehicleCompareResponse,
    VehicleFeaturesRequest,
    VehicleFeaturesResponse,
    VehicleRecommendRequest,
    VehicleRecommendResponse,
)


class VehicleAgentService:
    """Implements Hyundai automotive consultant workflows grounded in uploaded brochures."""

    def __init__(
        self,
        doc_repo: DocumentRepository,
        retriever: VectorRetriever,
        generator: RAGGenerator,
    ):
        self.doc_repo = doc_repo
        self.retriever = retriever
        self.generator = generator

    @staticmethod
    def _dedupe_chunks(chunks: List[RetrievedChunk], max_items: int = 24) -> List[RetrievedChunk]:
        seen: Dict[str, RetrievedChunk] = {}
        for c in chunks:
            key = f"{c.document_id}:{c.chunk_number}"
            if key not in seen or c.similarity > seen[key].similarity:
                seen[key] = c
        return sorted(seen.values(), key=lambda x: x.similarity, reverse=True)[:max_items]

    def get_vehicle_features(
        self, user: AuthenticatedUser, req: VehicleFeaturesRequest
    ) -> VehicleFeaturesResponse:
        model = req.vehicle_model.strip()
        queries = [
            f"{model} key features specifications overview",
            f"{model} engine transmission performance power torque",
            f"{model} safety airbags ADAS braking stability",
            f"{model} comfort seating interior exterior infotainment technology",
        ]
        if req.category:
            queries.insert(0, f"{model} {req.category} features specifications")

        chunks = self.retriever.retrieve_multi(
            user_id=user.user_id,
            queries=queries,
            vehicle_models=[model],
            document_ids=req.document_ids,
            per_query_k=6,
            max_total=20,
        )

        if not chunks:
            return VehicleFeaturesResponse(
                vehicle_model=model,
                summary=(
                    f"The uploaded brochures do not contain enough supporting information for '{model}'. "
                    "Please upload the relevant Hyundai brochure PDF and wait for processing to complete."
                ),
                feature_groups=[],
                unavailable_categories=[
                    "Engine & Transmission",
                    "Safety",
                    "Comfort & Convenience",
                    "Infotainment & Technology",
                    "Seating & Interior",
                    "Exterior",
                ],
                citations=[],
                has_sufficient_evidence=False,
            )

        request_summary = f"Target Vehicle Model: {model}"
        if req.category:
            request_summary += f"\nFocus Category: {req.category}"

        try:
            data = self.generator.generate_structured_task(
                task_instructions=FEATURES_TASK_PROMPT,
                user_request_summary=request_summary,
                chunks=chunks,
            )
            groups = [
                FeatureCategoryGroup(
                    category=str(g.get("category", "General")),
                    items=[str(i) for i in g.get("items", [])],
                    citations=[str(c) for c in g.get("citations", [])],
                )
                for g in data.get("feature_groups", [])
                if isinstance(g, dict)
            ]
            return VehicleFeaturesResponse(
                vehicle_model=model,
                summary=str(data.get("summary", "")),
                feature_groups=groups,
                unavailable_categories=[str(u) for u in data.get("unavailable_categories", [])],
                citations=[c.to_citation() for c in chunks],
                has_sufficient_evidence=True,
            )
        except (GeminiRateLimitError, GeminiConfigurationError):
            raise
        except Exception as exc:
            logger.warning("Structured features fallback triggered: %s", exc)
            fallback_answer, _ = self.generator.generate_chat_answer(
                question=f"List all documented features of {model} organized by category.",
                chunks=chunks,
            )
            return VehicleFeaturesResponse(
                vehicle_model=model,
                summary=fallback_answer,
                feature_groups=[],
                unavailable_categories=[],
                citations=[c.to_citation() for c in chunks],
                has_sufficient_evidence=True,
            )

    def compare_vehicles(
        self, user: AuthenticatedUser, req: VehicleCompareRequest
    ) -> VehicleCompareResponse:
        is_variants = req.comparison_type == "variants"
        label_a = f"{req.vehicle_a} ({req.variant_a})" if (is_variants and req.variant_a) else req.vehicle_a
        label_b = f"{req.vehicle_b} ({req.variant_b})" if (is_variants and req.variant_b) else req.vehicle_b

        focus = ", ".join(req.focus_areas) if req.focus_areas else (
            "engine, transmission, performance, safety, comfort, seating, technology, infotainment"
        )

        queries_a = [
            f"{label_a} engine transmission performance specifications",
            f"{label_a} safety features airbags ADAS",
            f"{label_a} comfort seating technology infotainment features",
        ]
        queries_b = [
            f"{label_b} engine transmission performance specifications",
            f"{label_b} safety features airbags ADAS",
            f"{label_b} comfort seating technology infotainment features",
        ]
        if is_variants:
            queries_a.append(f"{req.vehicle_a} variant feature matrix {req.variant_a or ''}")
            queries_b.append(f"{req.vehicle_b} variant feature matrix {req.variant_b or ''}")

        chunks_a = self.retriever.retrieve_multi(
            user_id=user.user_id,
            queries=queries_a,
            vehicle_models=[req.vehicle_a],
            per_query_k=5,
            max_total=12,
        )
        chunks_b = self.retriever.retrieve_multi(
            user_id=user.user_id,
            queries=queries_b,
            vehicle_models=[req.vehicle_b],
            per_query_k=5,
            max_total=12,
        )

        merged_chunks = self._dedupe_chunks(chunks_a + chunks_b, max_items=24)
        if not merged_chunks:
            return VehicleCompareResponse(
                comparison_type=req.comparison_type,
                label_a=label_a,
                label_b=label_b,
                summary=(
                    f"The uploaded brochures do not contain enough supporting information to compare "
                    f"'{label_a}' and '{label_b}'."
                ),
                rows=[],
                variant_details=VariantComparisonDetails() if is_variants else None,
                citations=[],
                has_sufficient_evidence=False,
            )

        request_summary = (
            f"Comparison Type: {req.comparison_type}\n"
            f"Vehicle / Variant A: {label_a} (Retrieved excerpts: {len(chunks_a)})\n"
            f"Vehicle / Variant B: {label_b} (Retrieved excerpts: {len(chunks_b)})\n"
            f"Focus Areas: {focus}"
        )
        prompt = COMPARE_VARIANTS_PROMPT if is_variants else COMPARE_MODELS_PROMPT

        try:
            data = self.generator.generate_structured_task(
                task_instructions=prompt,
                user_request_summary=request_summary,
                chunks=merged_chunks,
            )
            rows = [
                ComparisonRow(
                    category=str(r.get("category", "General")),
                    specification=str(r.get("specification", "")),
                    vehicle_a_value=str(r.get("vehicle_a_value", "Not available in uploaded documents.")),
                    vehicle_b_value=str(r.get("vehicle_b_value", "Not available in uploaded documents.")),
                    is_different=bool(r.get("is_different", False)),
                    citations_a=[str(x) for x in r.get("citations_a", [])],
                    citations_b=[str(x) for x in r.get("citations_b", [])],
                )
                for r in data.get("rows", [])
                if isinstance(r, dict)
            ]

            variant_details = None
            if is_variants:
                vd = data.get("variant_details") or {}
                variant_details = VariantComparisonDetails(
                    common_features=[str(x) for x in vd.get("common_features", [])],
                    unique_to_a=[str(x) for x in vd.get("unique_to_a", [])],
                    unique_to_b=[str(x) for x in vd.get("unique_to_b", [])],
                    engine_transmission_differences=[
                        str(x) for x in vd.get("engine_transmission_differences", [])
                    ],
                    safety_differences=[str(x) for x in vd.get("safety_differences", [])],
                    comfort_tech_differences=[
                        str(x) for x in vd.get("comfort_tech_differences", [])
                    ],
                )

            return VehicleCompareResponse(
                comparison_type=req.comparison_type,
                label_a=label_a,
                label_b=label_b,
                summary=str(data.get("summary", "")),
                rows=rows,
                variant_details=variant_details,
                citations=[c.to_citation() for c in merged_chunks],
                has_sufficient_evidence=True,
            )
        except (GeminiRateLimitError, GeminiConfigurationError):
            raise
        except Exception as exc:
            logger.warning("Structured comparison fallback triggered: %s", exc)
            fallback_answer, _ = self.generator.generate_chat_answer(
                question=f"Compare {label_a} and {label_b} across engine, transmission, safety, comfort, seating, technology, and infotainment.",
                chunks=merged_chunks,
            )
            return VehicleCompareResponse(
                comparison_type=req.comparison_type,
                label_a=label_a,
                label_b=label_b,
                summary=fallback_answer,
                rows=[],
                variant_details=VariantComparisonDetails() if is_variants else None,
                citations=[c.to_citation() for c in merged_chunks],
                has_sufficient_evidence=True,
            )

    def recommend_vehicle(
        self, user: AuthenticatedUser, req: VehicleRecommendRequest
    ) -> VehicleRecommendResponse:
        available_models_rows = self.doc_repo.get_user_vehicle_models(user.user_id)
        available_models = [
            str(r["vehicle_model"]) for r in available_models_rows if r.get("vehicle_model")
        ]

        requirement_summary = (
            f"Budget: {req.budget or 'Not specified'} | "
            f"Family size: {req.family_members} | "
            f"Seating: {req.seating_requirement} | "
            f"Daily driving: {req.daily_driving} | "
            f"Highway usage: {req.highway_usage} | "
            f"Comfort priorities: {', '.join(req.comfort_priorities) or 'None specified'} | "
            f"Safety priorities: {', '.join(req.safety_priorities) or 'None specified'} | "
            f"Technology preferences: {', '.join(req.technology_preferences) or 'None specified'} | "
            f"Performance: {req.performance_expectations}"
        )
        if req.additional_notes:
            requirement_summary += f" | Notes: {req.additional_notes}"

        if not available_models:
            return VehicleRecommendResponse(
                customer_requirement_summary=requirement_summary,
                recommended_vehicle="Insufficient brochure evidence",
                alternative_vehicle=None,
                supporting_evidence=[],
                advantages=[],
                limitations=[],
                unavailable_information=[
                    "No processed Hyundai vehicle brochures are currently uploaded."
                ],
                detailed_rationale=(
                    "Please upload at least one Hyundai vehicle brochure PDF in Document Management "
                    "so SmartDrive AI can generate an evidence-based recommendation."
                ),
                citations=[],
                has_sufficient_evidence=False,
            )

        # Retrieve candidate evidence across every available model
        all_chunks: List[RetrievedChunk] = []
        search_focus = (
            f"seating capacity {req.seating_requirement} {req.family_members} passengers "
            f"{' '.join(req.safety_priorities)} {' '.join(req.comfort_priorities)} "
            f"{' '.join(req.technology_preferences)} {req.performance_expectations} "
            f"engine {req.daily_driving} {req.highway_usage}"
        )
        for model in available_models[:8]:
            model_chunks = self.retriever.retrieve(
                user_id=user.user_id,
                query=f"{model} {search_focus}",
                vehicle_models=[model],
                top_k=5,
            )
            all_chunks.extend(model_chunks)

        merged_chunks = self._dedupe_chunks(all_chunks, max_items=24)
        if not merged_chunks:
            return VehicleRecommendResponse(
                customer_requirement_summary=requirement_summary,
                recommended_vehicle="Insufficient brochure evidence",
                alternative_vehicle=None,
                supporting_evidence=[],
                advantages=[],
                limitations=[],
                unavailable_information=[
                    "The uploaded brochures did not yield relevant specifications matching these criteria."
                ],
                detailed_rationale=self.generator.INSUFFICIENT_EVIDENCE_MESSAGE,
                citations=[],
                has_sufficient_evidence=False,
            )

        request_context = (
            f"Available Uploaded Hyundai Models: {', '.join(available_models)}\n"
            f"Customer Requirements:\n{requirement_summary}"
        )

        try:
            data = self.generator.generate_structured_task(
                task_instructions=RECOMMENDATION_PROMPT,
                user_request_summary=request_context,
                chunks=merged_chunks,
            )
            return VehicleRecommendResponse(
                customer_requirement_summary=str(
                    data.get("customer_requirement_summary", requirement_summary)
                ),
                recommended_vehicle=str(
                    data.get("recommended_vehicle", "Insufficient brochure evidence")
                ),
                alternative_vehicle=(
                    str(data["alternative_vehicle"])
                    if data.get("alternative_vehicle")
                    else None
                ),
                supporting_evidence=[str(x) for x in data.get("supporting_evidence", [])],
                advantages=[str(x) for x in data.get("advantages", [])],
                limitations=[str(x) for x in data.get("limitations", [])],
                unavailable_information=[
                    str(x) for x in data.get("unavailable_information", [])
                ],
                detailed_rationale=str(data.get("detailed_rationale", "")),
                citations=[c.to_citation() for c in merged_chunks],
                has_sufficient_evidence=True,
            )
        except (GeminiRateLimitError, GeminiConfigurationError):
            raise
        except Exception as exc:
            logger.warning("Structured recommendation fallback triggered: %s", exc)
            fallback_answer, _ = self.generator.generate_chat_answer(
                question=(
                    f"Based on these customer requirements: {requirement_summary}, "
                    "recommend the best Hyundai vehicle from the uploaded brochures with evidence, advantages, limitations, and citations."
                ),
                chunks=merged_chunks,
            )
            return VehicleRecommendResponse(
                customer_requirement_summary=requirement_summary,
                recommended_vehicle="See detailed rationale",
                alternative_vehicle=None,
                supporting_evidence=[],
                advantages=[],
                limitations=[],
                unavailable_information=[],
                detailed_rationale=fallback_answer,
                citations=[c.to_citation() for c in merged_chunks],
                has_sufficient_evidence=True,
            )

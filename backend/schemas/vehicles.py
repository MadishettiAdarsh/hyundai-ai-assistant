"""Schemas for Hyundai AI Automotive Agent endpoints (features, comparisons, recommendations)."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from schemas.chat import SourceCitation


class VehicleFeaturesRequest(BaseModel):
    vehicle_model: str = Field(..., min_length=1, max_length=100)
    category: Optional[str] = Field(default=None, max_length=100)
    document_ids: Optional[List[str]] = None


class FeatureCategoryGroup(BaseModel):
    category: str
    items: List[str]
    citations: List[str] = Field(default_factory=list)


class VehicleFeaturesResponse(BaseModel):
    vehicle_model: str
    summary: str
    feature_groups: List[FeatureCategoryGroup] = Field(default_factory=list)
    unavailable_categories: List[str] = Field(default_factory=list)
    citations: List[SourceCitation] = Field(default_factory=list)
    has_sufficient_evidence: bool = True


class VehicleCompareRequest(BaseModel):
    comparison_type: Literal["models", "variants"] = "models"
    vehicle_a: str = Field(..., min_length=1, max_length=100)
    vehicle_b: str = Field(..., min_length=1, max_length=100)
    variant_a: Optional[str] = Field(default=None, max_length=100)
    variant_b: Optional[str] = Field(default=None, max_length=100)
    focus_areas: Optional[List[str]] = None


class ComparisonRow(BaseModel):
    category: str
    specification: str
    vehicle_a_value: str
    vehicle_b_value: str
    is_different: bool = False
    citations_a: List[str] = Field(default_factory=list)
    citations_b: List[str] = Field(default_factory=list)


class VariantComparisonDetails(BaseModel):
    common_features: List[str] = Field(default_factory=list)
    unique_to_a: List[str] = Field(default_factory=list)
    unique_to_b: List[str] = Field(default_factory=list)
    engine_transmission_differences: List[str] = Field(default_factory=list)
    safety_differences: List[str] = Field(default_factory=list)
    comfort_tech_differences: List[str] = Field(default_factory=list)


class VehicleCompareResponse(BaseModel):
    comparison_type: Literal["models", "variants"]
    label_a: str
    label_b: str
    summary: str
    rows: List[ComparisonRow] = Field(default_factory=list)
    variant_details: Optional[VariantComparisonDetails] = None
    citations: List[SourceCitation] = Field(default_factory=list)
    has_sufficient_evidence: bool = True


class VehicleRecommendRequest(BaseModel):
    budget: Optional[str] = Field(default="", max_length=150)
    family_members: int = Field(default=4, ge=1, le=12)
    seating_requirement: str = Field(default="5-seater", max_length=100)
    daily_driving: str = Field(default="City commute", max_length=300)
    highway_usage: str = Field(default="Occasional highway trips", max_length=300)
    comfort_priorities: List[str] = Field(default_factory=list)
    safety_priorities: List[str] = Field(default_factory=list)
    technology_preferences: List[str] = Field(default_factory=list)
    performance_expectations: str = Field(default="Balanced", max_length=300)
    additional_notes: Optional[str] = Field(default="", max_length=1000)


class VehicleRecommendResponse(BaseModel):
    customer_requirement_summary: str
    recommended_vehicle: str
    alternative_vehicle: Optional[str] = None
    supporting_evidence: List[str] = Field(default_factory=list)
    advantages: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    unavailable_information: List[str] = Field(default_factory=list)
    detailed_rationale: str
    citations: List[SourceCitation] = Field(default_factory=list)
    has_sufficient_evidence: bool = True

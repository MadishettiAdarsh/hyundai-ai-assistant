"""AI Automotive Agent endpoints for features, comparisons, and recommendations."""

from fastapi import APIRouter, Depends

from core.dependencies import get_vehicle_agent_service
from core.security import AuthenticatedUser, get_current_user
from schemas.vehicles import (
    VehicleCompareRequest,
    VehicleCompareResponse,
    VehicleFeaturesRequest,
    VehicleFeaturesResponse,
    VehicleRecommendRequest,
    VehicleRecommendResponse,
)
from services.vehicle_agent_service import VehicleAgentService

router = APIRouter(prefix="/api/vehicles", tags=["Automotive Agent"])


@router.post("/features", response_model=VehicleFeaturesResponse)
async def get_vehicle_features(
    request: VehicleFeaturesRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: VehicleAgentService = Depends(get_vehicle_agent_service),
):
    """Retrieve structured features and specifications for a Hyundai model from brochures."""
    return service.get_vehicle_features(user=current_user, req=request)


@router.post("/compare", response_model=VehicleCompareResponse)
async def compare_vehicles(
    request: VehicleCompareRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: VehicleAgentService = Depends(get_vehicle_agent_service),
):
    """Compare two Hyundai models or two variants of a model using brochure evidence."""
    return service.compare_vehicles(user=current_user, req=request)


@router.post("/recommend", response_model=VehicleRecommendResponse)
async def recommend_vehicle(
    request: VehicleRecommendRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: VehicleAgentService = Depends(get_vehicle_agent_service),
):
    """Generate an evidence-based Hyundai vehicle recommendation from customer requirements."""
    return service.recommend_vehicle(user=current_user, req=request)

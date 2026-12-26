from fastapi import APIRouter, Depends, Query, Request, status

from shiftsaver_voice_api.database.connection import Database
from shiftsaver_voice_api.schemas.caretaker import (
    CaretakerProfileResponse,
    CaretakerWrite,
    DeactivationResponse,
)
from shiftsaver_voice_api.security.dependencies import (
    require_administrator,
    require_service_or_administrator,
)
from shiftsaver_voice_api.services.caretakers import (
    create_caretaker,
    deactivate_caretaker,
    lookup_caretaker,
    update_caretaker,
)

router = APIRouter(prefix="/caretaker", tags=["Caretaker"])


@router.post(
    "",
    response_model=CaretakerProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_caretaker(
    caretaker: CaretakerWrite,
    request: Request,
    actor_role: str = Depends(require_administrator),
) -> CaretakerProfileResponse:
    database: Database = request.app.state.database
    return create_caretaker(database, caretaker, actor_role=actor_role)


@router.get("", response_model=CaretakerProfileResponse)
def get_caretaker(
    request: Request,
    staff_mobile_number: str = Query(..., min_length=1),
    actor_role: str = Depends(require_service_or_administrator),
) -> CaretakerProfileResponse:
    database: Database = request.app.state.database
    return lookup_caretaker(
        database,
        staff_mobile_number,
        actor_role=actor_role,
    )


@router.put("/{staff_id}", response_model=CaretakerProfileResponse)
def put_caretaker(
    staff_id: str,
    caretaker: CaretakerWrite,
    request: Request,
    actor_role: str = Depends(require_administrator),
) -> CaretakerProfileResponse:
    database: Database = request.app.state.database
    return update_caretaker(
        database,
        staff_id,
        caretaker,
        actor_role=actor_role,
    )


@router.delete("/{staff_id}", response_model=DeactivationResponse)
def delete_caretaker(
    staff_id: str,
    request: Request,
    actor_role: str = Depends(require_administrator),
) -> DeactivationResponse:
    database: Database = request.app.state.database
    return deactivate_caretaker(database, staff_id, actor_role=actor_role)
